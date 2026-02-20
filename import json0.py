import json
import pandas as pd
import os

# --- 1. 自动寻找文件路径 ---
script_dir = os.path.dirname(os.path.abspath(__file__))
file_path = os.path.join(script_dir, 'tofu[2812706].json')

print(f"正在读取文件: {file_path}")

try:
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
except FileNotFoundError:
    print("❌ 错误：找不到文件。请确认 'tofu[2812706].json' 和脚本在同一个文件夹里。")
    exit()

# --- 2. 提取并清洗数据 ---
rows = []
items = data.get('interest', [])
print(f"找到 {len(items)} 条记录，正在处理...")

for item in items:
    # 基础信息
    raw_type = item.get('type', 'unknown')
    raw_status = item.get('status', 'unknown')
    
    # 获取 interest 和 subject
    interest_data = item.get('interest')
    if not interest_data: continue
    
    subject_detail = interest_data.get('subject')
    if not subject_detail: continue

    # --- 修复点：更安全的获取评分 ---
    # 先获取 rating 对象，如果是 None 就给一个空字典，防止报错
    rating_obj = interest_data.get('rating') or {}
    my_rating = rating_obj.get('value')
    
    # 获取豆瓣均分 (这里是之前报错的地方)
    subject_rating_obj = subject_detail.get('rating') or {}
    # 确保 subject_rating_obj 是字典（有些数据可能是 null）
    if not isinstance(subject_rating_obj, dict):
        subject_rating_obj = {}
    douban_score = subject_rating_obj.get('value')

    # 状态翻译
    status_map = {
        'done': '已看/读',
        'mark': '想看/读',
        'doing': '在看/读',
        'ng': '在看/读' 
    }
    status_cn = status_map.get(raw_status, raw_status)

    # 类型翻译
    type_map = {
        'book': '图书',
        'movie': '电影',
        'tv': '剧集',
        'music': '音乐',
        'game': '游戏'
    }
    type_cn = type_map.get(raw_type, raw_type)
    
    # 处理发布日期
    pubdates = subject_detail.get('pubdate', [])
    pubdate = pubdates[0] if pubdates and isinstance(pubdates, list) else None

    # 构建数据行
    row = {
        '标题': subject_detail.get('title'),
        '类型': type_cn,
        '状态': status_cn,
        '我的评分': my_rating,
        '我的评语': interest_data.get('comment'),
        '标签': ', '.join(interest_data.get('tags') or []), # 防止 tags 为空
        '标记日期': interest_data.get('create_time'),
        '豆瓣链接': subject_detail.get('url'),
        '发布日期': pubdate,
        '豆瓣均分': douban_score
    }
    rows.append(row)

# --- 3. 生成 DataFrame 并导出 ---
if rows:
    df = pd.DataFrame(rows)
    
    # 按标记时间降序排列
    df['标记日期'] = pd.to_datetime(df['标记日期'], errors='coerce')
    df = df.sort_values(by='标记日期', ascending=False)
    
    output_file = os.path.join(script_dir, 'douban_export.xlsx')
    df.to_excel(output_file, index=False)
    
    print(f"✅ 成功！已导出 {len(df)} 条数据。")
    print(f"文件保存在: {output_file}")
else:
    print("⚠️ 没有提取到有效数据，请检查 JSON 内容。")