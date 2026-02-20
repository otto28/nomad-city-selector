import json
import csv
import os

# --- 1. 读取数据 ---
script_dir = os.path.dirname(os.path.abspath(__file__))
json_file_path = os.path.join(script_dir, 'tofu[2812706].json')

try:
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
except FileNotFoundError:
    print("❌ 错误：找不到 json 文件。")
    exit()

# --- 2. 提取 5 星专辑并写入 CSV ---
csv_file = os.path.join(script_dir, 'douban_albums.csv')

# 统计数量
count = 0

with open(csv_file, 'w', newline='', encoding='utf-8') as f:
    # 定义表头，这对于 TuneMyMusic 识别非常重要
    writer = csv.writer(f)
    writer.writerow(['Album', 'Artist']) 
    
    items = data.get('interest', [])
    for item in items:
        # 筛选：音乐 + 5星
        if item.get('type') == 'music' and item.get('interest', {}).get('rating'):
            rating = item['interest']['rating'].get('value')
            if rating == 5:
                subject = item['interest'].get('subject', {})
                title = subject.get('title')
                singers = subject.get('singer', [])
                artist = singers[0].get('name') if singers else ""
                
                if title:
                    writer.writerow([title, artist])
                    count += 1

print(f"✅ 已生成 CSV 文件：{csv_file}")
print(f"共包含 {count} 张专辑。")