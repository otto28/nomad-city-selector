import networkx as nx
import matplotlib.pyplot as plt

# 1. 设置字体：SimHei 是 Windows 自带的“黑体”，通用性最强
plt.rcParams['font.sans-serif'] = ['SimHei'] 

# 2. 解决负号显示问题：不加这一行，坐标轴上的负数会显示成方块
plt.rcParams['axes.unicode_minus'] = False
# ==========================================
# 1. 模拟数据：一场关于“躺平”的混战
# ==========================================
# 格式：(谁, 回复了谁)
# 这就是社会学里的“边” (Edge)，代表一次互动
# ==========================================
# 你的前司复盘数据 (记忆重构)
# ==========================================
# 请根据回忆，修改下面的关系对：
interactions = [
    # 1. 核心权力圈 (谁是老板的心腹？)
    ("大老板", "马屁精A"), ("马屁精A", "大老板"),
    ("大老板", "部门经理"), 
    
    # 2. 内卷小分队 (你的竞争对手们，表面笑嘻嘻，互相有连接)
    ("卷王A", "卷王B"), ("卷王B", "卷王A"),
    ("卷王A", "部门经理"), ("卷王B", "部门经理"),
    
    # 3. 摸鱼/边缘小组 (可能包括你？)
    ("老实人", "你"), ("你", "老实人"), # 你们可能互吐苦水
    ("你", "部门经理"), # 你只跟经理单线汇报
    
    # 4. 跨部门的“结构洞” (那个消息灵通的人)
    ("八卦王", "马屁精A"), 
    ("八卦王", "行政小妹"),
    ("八卦王", "你"), # 偶尔他会告诉你一些小道消息
]

# ==========================================
# 2. 构建网络 (The Structure)
# ==========================================
# 创建一个有向图 (DiGraph)，因为“回复”是有方向的
G = nx.DiGraph()
G.add_edges_from(interactions)

# ==========================================
# 3. 社会学计算 (The Calculation)
# ==========================================
print("【社会网络分析报告】\n")

# A. 度中心性 (Degree Centrality) - 谁是话题中心？
# 入度 (In-degree)：有多少人回复你？ -> 衡量“受关注度/被攻击度”
in_degree = dict(G.in_degree())
top_target = max(in_degree, key=in_degree.get)
print(f"1. 舆论风暴眼 (被回复最多): {top_target} (收到 {in_degree[top_target]} 条回复)")

# B. 中介中心性 (Betweenness Centrality) - 谁是桥梁？
# 衡量谁连接了不同的圈子。如果拿掉这个人，网络会不会断开？
betweenness = nx.betweenness_centrality(G)
top_bridge = max(betweenness, key=betweenness.get)
print(f"2. 关键连接者 (中介分数最高): {top_bridge}")
print("   (社会学解读：此人可能在试图沟通两个对立阵营，或者在两头挑事)")

# ==========================================
# 4. 可视化 (The Visualization)
# ==========================================
plt.figure(figsize=(10, 8))

# 设置布局算法 (Spring Layout 模拟弹簧，让紧密联系的人靠得更近)
pos = nx.spring_layout(G, k=0.8) 

# 画节点
nx.draw_networkx_nodes(G, pos, node_size=2000, node_color='lightblue')

# 画边 (箭头)
nx.draw_networkx_edges(G, pos, width=2, alpha=0.6, arrowstyle='-|>', arrowsize=20)

# 画名字 (为了防止中文乱码，这里如果不显示中文，请看代码下方的说明)
# 如果你在 Windows 上运行，中文可能会显示方框，这不影响计算，只影响看图
nx.draw_networkx_labels(G, pos, font_size=12, font_family='sans-serif')

plt.title("Discussion Network Structure", fontsize=15)
plt.axis('off') #哪怕不显示坐标轴
plt.show()