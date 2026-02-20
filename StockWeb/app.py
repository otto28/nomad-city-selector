import os
import json
import time
import requests
import datetime
import threading
from flask import Flask, render_template, jsonify, request, send_from_directory
from urllib.parse import quote

app = Flask(__name__)

# === 📢 全局配置 ===
WATCH_LIST = ["600519", "00700", "300750", "09988", "002594"] 
STOCK_NAMES = {} 

DOWNLOAD_DIR = "downloads"
HISTORY_FILE = "scan_history.json"
SCAN_INTERVAL = 60 

global_logs = []
latest_announcements = []

if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

class StockScanner:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://data.eastmoney.com/",
        })
        self.history = self.load_history()
        self.init_stock_names()

    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f: return json.load(f)
            except: pass
        return {}

    def save_history(self):
        with open(HISTORY_FILE, "w", encoding="utf-8") as f: json.dump(self.history, f)

    def log(self, msg):
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {msg}"
        print(log_entry)
        global_logs.insert(0, log_entry)
        if len(global_logs) > 50: global_logs.pop()

    def init_stock_names(self):
        self.log("📋 初始化股票名称...")
        for code in WATCH_LIST:
            self.fetch_stock_name(code)

    def fetch_stock_name(self, code):
        """单独提取一个获取名字的方法，方便添加新股时调用"""
        if code in STOCK_NAMES: return
        clean_code = code.replace(".HK", "")
        try:
            prefix = "hk" if len(clean_code) == 5 else ("sh" if clean_code.startswith("6") else "sz")
            r = requests.get(f"http://qt.gtimg.cn/q={prefix}{clean_code}", timeout=2)
            if r.status_code == 200 and '="' in r.text:
                name = r.text.split('="')[1].split('~')[1]
                STOCK_NAMES[code] = name
            else:
                STOCK_NAMES[code] = code
        except:
            STOCK_NAMES[code] = code

    def format_code_for_api(self, code):
        code = code.upper()
        if len(code) == 5: return f"{code}.HK"
        return code

    def get_file_path(self, stock_name, title, ext=".pdf"):
        safe_title = "".join([c for c in title if c not in r'\/:*?"<>|'])
        safe_title = safe_title.strip()
        if len(safe_title) > 50: safe_title = safe_title[:50]
        stock_dir = os.path.join(DOWNLOAD_DIR, stock_name)
        if not os.path.exists(stock_dir): os.makedirs(stock_dir)
        return os.path.join(stock_dir, f"{safe_title}{ext}"), safe_title

    def create_shortcut(self, title, url, stock_name):
        file_path, safe_title = self.get_file_path(stock_name, title, ".url")
        content = f"[InternetShortcut]\nURL={url}"
        try:
            with open(file_path, "w") as f: f.write(content)
            return f"{stock_name}/{safe_title}.url"
        except: return None

    def process_announcement(self, title, url, stock_name, ann_id, code):
        """核心处理逻辑：优先下载PDF，失败则生成链接"""
        pdf_path, safe_title = self.get_file_path(stock_name, title, ".pdf")
        
        # 1. 如果本地已有 PDF，直接返回
        if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 1000:
            return f"{stock_name}/{safe_title}.pdf", "PDF"

        download_success = False

        # 2. 尝试下载 (A股标准地址)
        if url:
            try:
                r = self.session.get(url, timeout=15, stream=True)
                if r.status_code == 200:
                    with open(pdf_path, "wb") as f:
                        for chunk in r.iter_content(chunk_size=8192): f.write(chunk)
                    if os.path.getsize(pdf_path) > 1000:
                        self.log(f"✅ 下载成功: {safe_title}")
                        download_success = True
            except: pass

        # 3. 尝试下载 (港股猜测地址)
        if (not download_success) and (".HK" in code.upper() or len(code)==5):
            try:
                guess_url = f"https://pdf.dfcfw.com/pdf/H2_{ann_id}_1.pdf"
                r = self.session.get(guess_url, timeout=15, stream=True)
                if r.status_code == 200:
                    with open(pdf_path, "wb") as f:
                        for chunk in r.iter_content(chunk_size=8192): f.write(chunk)
                    if os.path.getsize(pdf_path) > 1000:
                        self.log(f"✅ 港股补救下载: {safe_title}")
                        download_success = True
            except: pass

        # 4. 判定结果
        if download_success:
            return f"{stock_name}/{safe_title}.pdf", "PDF"
        else:
            # 下载失败，删除空文件
            if os.path.exists(pdf_path): os.remove(pdf_path)
            
            # 💡 兜底策略：生成 .url 文件，确保一定有东西可点
            raw_code = code.replace(".HK", "")
            web_url = f"https://data.eastmoney.com/notices/detail/{raw_code}/{ann_id}.html"
            local_url_link = self.create_shortcut(title, web_url, stock_name)
            
            if local_url_link:
                return local_url_link, "LINK"
            else:
                # 最后的最后：如果连 .url 文件都生成失败，直接返回远程 Web 链接
                # 前端识别到 http 开头，会直接跳转
                return web_url, "WEB"

    def scan_once(self):
        self.log(f"🔄 扫描中 ({len(WATCH_LIST)}只)...")
        for code in WATCH_LIST:
            try:
                api_code = self.format_code_for_api(code)
                url = "https://np-anotice-stock.eastmoney.com/api/security/ann"
                params = {"page_size": "1", "page_index": "1", "ann_type": "A", "stock_list": api_code}
                
                resp = self.session.get(url, params=params, timeout=10)
                data = resp.json()
                
                if "data" in data and "list" in data["data"] and data["data"]["list"]:
                    item = data["data"]["list"][0]
                    ann_id = str(item['art_code'])
                    title = item['title']
                    date = item['notice_date']
                    attach_url = item.get('attach_url')
                    
                    # 补全名字
                    stock_name = STOCK_NAMES.get(code, code)
                    if stock_name == code and item.get('codes'):
                         stock_name = item['codes'][0]['short_name']
                         STOCK_NAMES[code] = stock_name

                    last_id = self.history.get(code)
                    
                    # 检查本地是否有 PDF
                    pdf_path, _ = self.get_file_path(stock_name, title, ".pdf")
                    file_exists = os.path.exists(pdf_path)

                    # 只要是新公告，或者本地缺文件，就处理
                    if ann_id != last_id or (not file_exists):
                        if ann_id != last_id: self.log(f"🔥 新公告: {stock_name}")
                        
                        # 获取文件链接 (PDF 或 网页链接)
                        final_link, link_type = self.process_announcement(title, attach_url, stock_name, ann_id, api_code)
                        
                        # 更新列表
                        is_duplicate = False
                        if len(latest_announcements) > 0:
                            if latest_announcements[0]['title'] == title and latest_announcements[0]['stock'] == stock_name:
                                is_duplicate = True
                        
                        if not is_duplicate:
                            # 构造前端可用的 URL
                            file_url = "#"
                            if link_type == "WEB":
                                file_url = final_link # 直接是 http 链接
                            elif final_link:
                                try:
                                    folder, fname = final_link.split('/')
                                    file_url = f"/download/{quote(folder)}/{quote(fname)}"
                                except: pass

                            latest_announcements.insert(0, {
                                "stock": stock_name, "code": code, "date": date[:10],
                                "title": title, "link_type": link_type, "file_url": file_url
                            })
                        
                        self.history[code] = ann_id
                        self.save_history()
            except Exception as e:
                pass

def background_task():
    scanner = StockScanner()
    scanner.scan_once()
    while True:
        time.sleep(SCAN_INTERVAL)
        scanner.scan_once()

# === Flask 路由 ===
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status')
def get_status():
    w_list = []
    for code in WATCH_LIST:
        w_list.append({"code": code, "name": STOCK_NAMES.get(code, "加载中...")})
    return jsonify({"logs": global_logs, "announcements": latest_announcements, "watching": w_list})

@app.route('/api/add_stock', methods=['POST'])
def add_stock():
    code = request.json.get('code')
    if code and code not in WATCH_LIST:
        WATCH_LIST.append(code)
        # 立即尝试获取名字
        scanner = StockScanner() # 借用一下方法
        scanner.fetch_stock_name(code)
        global_logs.insert(0, f"✅ 添加: {STOCK_NAMES.get(code, code)}")
    return jsonify({"status": "ok"})

# 🟢 新增：删除自选股接口
@app.route('/api/remove_stock', methods=['POST'])
def remove_stock():
    code = request.json.get('code')
    if code in WATCH_LIST:
        WATCH_LIST.remove(code)
        global_logs.insert(0, f"🗑️ 已移除: {STOCK_NAMES.get(code, code)}")
    return jsonify({"status": "ok"})

@app.route('/download/<stock_name>/<filename>')
def download_file(stock_name, filename):
    directory = os.path.join(app.root_path, DOWNLOAD_DIR, stock_name)
    try:
        return send_from_directory(directory, filename, as_attachment=True)
    except:
        return "文件不存在", 404

if __name__ == '__main__':
    t = threading.Thread(target=background_task, daemon=True)
    t.start()
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)