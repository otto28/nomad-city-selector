import jieba
import re
from collections import Counter

# ==========================================
# 第一步：数据获取 (The Fieldwork)
# ==========================================
def get_text_data():
    """
    这里模拟从网络抓取到的关于“FIRE/离职”的讨论。
    如果你有自己的爬虫，可以将这些字符串替换为你爬取到的 CSV 内容。
    """
    raw_comments = [
        "终于离职了，受够了每天996，虽然存款只有50万，但我想回老家种地，寻找生活的意义。",
        "现在大环境不好，不敢裸辞，还是得苟在系统里赚钱，房贷压力太大了。",
        "FIRE生活第100天：每天看书、晒太阳，感觉灵魂自由了，不再被绩效考核定义。",
        "只有200万不够FIRE吧？通胀这么厉害，以后生病了怎么办？还是再攒攒。",
        "拒绝内卷，拒绝精神内耗，我要去大理做义工，虽然没钱但很开心。",
        "系统的异化太严重了，不管是大厂还是国企，人都变成了螺丝钉，想逃离。",
        "理财收益率一直跌，在这个充满不确定性的时代，存够多少钱才有安全感？",
        "辞职后才发现，不工作也能活得很好，以前是被消费主义洗脑了。",
        "只要物欲够低，其实不需要那么多钱，精神富足才是真正的自由。",
        "害怕社保断缴，害怕被社会抛弃，这种焦虑感让我不敢停下来。"
    ]
    return raw_comments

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
    system_keywords = ["房贷", "存款", "钱", "理财", "社保", "通胀", "收益率", "绩效", "大厂"] # 代表系统/工具理性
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
if __name__ == "__main__":
    # 1. 获取数据
    data = get_text_data()
    print(f"成功获取 {len(data)} 条样本数据...")
    
    # 2. 清洗分词
    tokens = clean_and_tokenize(data)
    
    # 3. 分析输出
    analyze_sociological_meaning(tokens)