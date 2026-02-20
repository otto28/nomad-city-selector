import os
import time
import json
import requests
import datetime
import webbrowser
from threading import Thread

# === 📢 配置区域 ===
# 填写你的自选股代码
# A股格式：直接写代码 (如 "600519")
# 港股格式：5位代码 (如 "00700", "09988")
WATCH_LIST = [
    "600519",  # 贵州茅台
    "00700",   # 腾讯控股
    "300750",  # 宁德时代
    "09988",   # 阿里巴巴-SW
]

# 扫描间隔 (秒)
SCAN_INTERVAL = 60 

# PDF 保存路径
DOWNLOAD_DIR = "公告下载"

# 历史记录文件 (防止重复提醒)
HISTORY_FILE = "scan_history.json"

class StockWatcher:
    def __init__(self):
        self.session = requests.Session()
        # 伪装浏览器头
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        })
        self.history = self.load_history()
        
        if not os.path.exists(DOWNLOAD_DIR):
            os.makedirs(DOWNLOAD_DIR)

    def load_history(self):
        """加载历史记录，记录每个股票最新的一条公告ID"""
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return {}
        return {}

    def save_history(self):
        """保存历史记录"""
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(self.history, f)

    def format_code(self, code):
        """将简单代码转换为东方财富API需要的格式"""
        # 简单判断：5位是港股，6位是A股
        if len(code) == 5:
            return f"{code}.HK" # 港股
        else:
            # A股稍微复杂一点，通常API能自动识别，
            # 但为了严谨，这里简单处理，东方财富接口对纯数字支持较好
            # 如果需要更精准，可以根据 6/0/3 开头判断 .SH 或 .SZ
            # 这里先直接返回代码，API 的 stock_list 参数支持
            return code 

    def get_announcements(self, code):
        """核心：请求东方财富接口获取公告"""
        # 东方财富通用公告接口
        api_url = "https://np-anotice-stock.eastmoney.com/api/security/ann"
        
        # 处理代码格式，例如 00700 -> 00700.HK
        formatted_code = self.format_code(code)

        params = {
            "sr": "-1",       # 排序：倒序
            "page_size": "10",# 只看最新的10条
            "page_index": "1",
            "ann_type": "A",  # A代表所有类型
            "stock_list": formatted_code, 
            "f_node": "0",    # 节点
            "s_node": "0"     # 节点
        }

        try:
            resp = self.session.get(api_url, params=params, timeout=5)
            data = resp.json()
            if "data" in data and "list" in data["data"]:
                return data["data"]["list"]
        except Exception as e:
            print(f"❌ 获取 {code} 失败: {e}")
        return []

    def download_pdf(self, title, url, stock_name):
        """下载 PDF"""
        # 清理文件名中的非法字符
        safe_title = "".join([c for c in title if c not in r'\/:*?"<>|'])
        stock_dir = os.path.join(DOWNLOAD_DIR, stock_name)
        
        if not os.path.exists(stock_dir):
            os.makedirs(stock_dir)

        file_path = os.path.join(stock_dir, f"{safe_title}.pdf")

        if os.path.exists(file_path):
            return # 已存在就不下了

        print(f"⬇️ 正在下载 PDF: {safe_title}...")
        try:
            r = self.session.get(url)
            with open(file_path, "wb") as f:
                f.write(r.content)
            print(f"✅ 下载完成: {file_path}")
        except Exception as e:
            print(f"⚠️ 下载失败: {e}")

    def scan(self):
        """执行一次全扫描"""
        current_time = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{current_time}] 正在扫描 {len(WATCH_LIST)} 只自选股...")

        for code in WATCH_LIST:
            ann_list = self.get_announcements(code)
            
            if not ann_list:
                continue

            # 获取最新的公告
            latest_ann = ann_list[0]
            stock_name = latest_ann['codes'][0]['short_name']
            ann_id = str(latest_ann['art_code']) # 公告唯一ID
            ann_title = latest_ann['title']
            ann_date = latest_ann['notice_date']
            attach_url = latest_ann.get('attach_url') # PDF 链接

            # 检查是否是新的
            last_seen_id = self.history.get(code)
            
            # 如果 ID 不一样，或者是第一次运行，视为新公告
            # 注意：这里简化逻辑，只要最新的ID变了就提醒。
            # 严谨做法是遍历 list 里的所有 ID，直到遇到 last_seen_id
            if ann_id != last_seen_id:
                # === 🚨 发现新公告 ===
                print("\n" + "="*40)
                print(f"🔥 【新公告提醒】 {stock_name} ({code})")
                print(f"📅 日期: {ann_date}")
                print(f"📄 标题: {ann_title}")
                print("="*40 + "\n")
                
                # 播放系统提示音 (Windows)
                import winsound
                winsound.Beep(1000, 500) 

                # 如果有 PDF 链接，下载
                if attach_url:
                    self.download_pdf(ann_title, attach_url, stock_name)
                
                # 更新历史记录
                self.history[code] = ann_id
                self.save_history()
            
            time.sleep(1) # 稍微歇一下，防止请求太快被封IP

    def start(self):
        print("🚀 自选股公告哨兵已启动...")
        print(f"📂 PDF将保存至: {os.path.abspath(DOWNLOAD_DIR)}")
        
        while True:
            try:
                self.scan()
            except Exception as e:
                print(f"❌ 扫描循环出错: {e}")
            
            # 倒计时显示
            for i in range(SCAN_INTERVAL, 0, -1):
                print(f"\r⏳ 下次扫描: {i}秒后...", end="")
                time.sleep(1)
            print("\r" + " "*20 + "\r", end="") # 清除倒计时行

if __name__ == "__main__":
    watcher = StockWatcher()
    watcher.start()