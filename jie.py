import jieba
import re
from collections import Counter

# ==========================================
# 第一步：数据获取 (The Fieldwork)
# ==========================================
import pandas as pd  # 引入 pandas 库

# ... (上面的 import jieba 等保持不变) ...

# ==========================================
# 新的第一步：读取真实 CSV 数据
# ==========================================
def load_data_from_csv(file_path):
    """
    读取本地的 CSV 文件，自动处理 Windows/Mac 不同的编码问题。
    """
    try:
        # 方案 A：先尝试标准的 UTF-8 格式
        df = pd.read_csv(file_path, encoding='utf-8-sig')
        print(">> 成功使用 UTF-8 格式读取文件。")
        
    except UnicodeDecodeError:
        # 方案 B：如果报错，尝试 Windows 默认的 GBK/GB18030 格式
        print(">> UTF-8 读取失败，检测到 Windows 编码，正在尝试 GBK 格式...")
        try:
            df = pd.read_csv(file_path, encoding='gb18030')
            print(">> 成功使用 GBK 格式读取文件。")
        except Exception as e:
            print(f"!! GBK 也读取失败，请检查文件内容。错误: {e}")
            return []
            
    except FileNotFoundError:
        print(f"!! 错误：找不到文件 {file_path}")
        return []
        
    # --- 以下逻辑不变 ---
    print(f"文件共有 {len(df)} 行数据。")
    print("前 3 行数据预览：")
    print(df.head(3))

    # 提取列 (请确保你的 Excel 第一行写的是 content)
    column_name = 'content' 
    
    if column_name not in df.columns:
        print(f"!! 错误：在表格里找不到叫 '{column_name}' 的列！")
        print(f"机器看到的列名是：{df.columns}")
        print("请回到 Excel，把存文字的那一列的第一行改成 content")
        return []

    text_list = df[column_name].dropna().astype(str).tolist()
    return text_list

# ... (中间的 clean_and_tokenize 和 analyze 保持不变) ...

# ==========================================
# 主程序入口 (修改版)
# ==========================================
if __name__ == "__main__":
    # 【这里换成你真实文件的路径】
    # 比如你把 csv 放在桌面上: r"C:\Users\LC\Desktop\cyber\weibo_fire.csv"
    # 注意：字符串前面加 r 是为了防止路径里的斜杠被转义
    csv_file_path = "data.csv" 
    
    # 1. 获取数据 (换成了从 CSV 读取)
    data = load_data_from_csv(csv_file_path)
    
    if len(data) > 0:
        # 2. 清洗分词
        tokens = clean_and_tokenize(data)
        
        # 3. 分析输出
        analyze_sociological_meaning(tokens)
    else:
        print("没有获取到有效数据，程序结束。")
# ==========================================
# 第二步：社会学清洗 (The Filtering)
# ==========================================
def clean_and_tokenize(text_list):
    """
    清洗文本，去除无意义的助词，提取核心概念。
    """
    # 1. 定义停用词 (Stop Words)：这些词在社会学分析中通常被视为噪音
    # 就像我们刚才说的，我们要透过现象（虚词）看本质（实词）
    stop_words = {
        "了", "的", "我", "在", "但", "是", "不", "有", "也", "去", "被", 
        "吧", "才", "让", "给", "都", "这", "那", "其实", "虽然", "还是"
    }
    
    all_words = []
    
    for text in text_list:
        # A. 简单的正则清洗：只保留中文，去除标点符号
        # 这就像把复杂的现实环境简化，只看核心变量
        clean_text = re.sub(r'[^\u4e00-\u9fa5]', '', text)
        
        # B. Jieba 分词：把句子切开
        # 精确模式：试图将句子最精确地切开，适合文本分析
        words = jieba.lcut(clean_text)
        
        # C. 过滤噪音
        for word in words:
            if word not in stop_words and len(word) > 1: # 通常单个字意义不大
                all_words.append(word)
                
    return all_words

# ==========================================
# 第三步：统计与透视 (The Analysis)
# ==========================================
def analyze_sociological_meaning(words):
    """
    统计词频，并尝试进行简单的分类解读
    """
    # 统计前 20 个高频词
    word_counts = Counter(words)
    top_words = word_counts.most_common(20)
    
    print(f"【分析报告】共提取有效关键词 {len(words)} 个\n")
    print(f"{'排名':<5} {'关键词':<10} {'出现次数':<5}")
    print("-" * 30)
    
    # 定义简单的分类字典（这是最基础的社会学编码 Coding）
    system_keywords = ["房贷", "存款", "钱", "理财", "社保", "通胀", "收益率", "绩效", "大厂","工作", "投资"] # 代表系统/工具理性
    lifeworld_keywords = ["自由", "意义", "生活", "看书", "开心", "灵魂", "种地", "义工"] # 代表生活世界/价值理性
    
    system_score = 0
    lifeworld_score = 0
    
    for index, (word, count) in enumerate(top_words):
        print(f"{index+1:<5} {word:<10} {count:<5}")
        
        if word in system_keywords:
            system_score += count
        elif word in lifeworld_keywords:
            lifeworld_score += count
            
    print("-" * 30)
    print("\n【初步社会学诊断】")
    print(f"系统(焦虑/金钱) 强度: {system_score}")
    print(f"生活世界(意义/自由) 强度: {lifeworld_score}")
    
    if system_score > lifeworld_score:
        print("结论：这是一个被'工具理性'主导的讨论场，大家虽然想走，但依然被系统逻辑深深困扰。")
    else:
        print("结论：这是一个'价值理性'回归的讨论场，主体性正在觉醒。")

# ==========================================
# 主程序入口
# ==========================================
# ==========================================
# 主程序入口 (修正版)
# ==========================================
if __name__ == "__main__":
    # 确保这里的名字和你刚才保存的文件名一致
    # 这里的 r 是为了防止路径转义，非常重要
    csv_file_path = r"c:\Users\LC\Desktop\cyber\data.csv" 
    
    print(f"正在尝试读取文件：{csv_file_path}")

    # 1. 获取数据
    # 注意：这里调用的是 load_data_from_csv，而不是 get_text_data
    data = load_data_from_csv(csv_file_path)
    
    # 只有当成功获取到数据（列表长度大于0）时，才进行分析
    if len(data) > 0:
        # 2. 清洗分词
        tokens = clean_and_tokenize(data)
        
        # 3. 分析输出
        analyze_sociological_meaning(tokens)
    else:
        print("程序未获取到有效数据，请检查 CSV 文件是否创建成功。")