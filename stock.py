import numpy as np
import pandas as pd
import networkx as nx
import matplotlib.pyplot as plt
import seaborn as sns # 用于生成模拟数据

# ==========================================
# 0. 设置中文字体 (Standard Setup)
# ==========================================
plt.rcParams['font.sans-serif'] = ['SimHei']
plt.rcParams['axes.unicode_minus'] = False

# ==========================================
# 1. 生成模拟的 A 股市场数据
# ==========================================
# 假设我们有 3 个板块，每个板块 5 只股票
sectors = ['白酒', '新能源', '银行']
stocks_per_sector = 5
days = 200

data = {}

# 制造一点"板块效应" (Sector Effect)
# 只要是同板块的，涨跌走势就很像
for sector in sectors:
    # 板块的基础走势 (Random Walk)
    base_trend = np.cumsum(np.random.randn(days)) 
    
    for i in range(stocks_per_sector):
        stock_name = f"{sector}_{i+1}"
        # 个股走势 = 板块基础 + 个股噪音
        stock_price = base_trend + np.cumsum(np.random.randn(days) * 0.5)
        data[stock_name] = stock_price

df_price = pd.DataFrame(data)

# 计算日收益率 (Daily Returns)
df_returns = df_price.pct_change().dropna()

# ==========================================
# 2. 计算相关性矩阵 (The Math)
# ==========================================
# 这就是量化里的 "Correlation Matrix"
corr_matrix = df_returns.corr()

print("相关性矩阵前3行：")
print(corr_matrix.iloc[:3, :3])

# ==========================================
# 3. 构建网络 (The Sociology)
# ==========================================
G = nx.Graph()

# 遍历矩阵，只有相关性够高(>0.8)的才连线
threshold = 0.8 

stocks = corr_matrix.columns
for i in range(len(stocks)):
    for j in range(i + 1, len(stocks)):
        stock_a = stocks[i]
        stock_b = stocks[j]
        correlation = corr_matrix.iloc[i, j]
        
        if correlation > threshold:
            # 边的粗细可以代表相关性的强弱
            G.add_edge(stock_a, stock_b, weight=correlation)

# ==========================================
# 4. 可视化资金网络
# ==========================================
plt.figure(figsize=(12, 10))

# 使用 Fruchterman-Reingold 布局算法
# 这个算法会把联系紧密的节点吸在一起，像磁铁一样
pos = nx.spring_layout(G, k=0.5, seed=42)

# 画节点
nx.draw_networkx_nodes(G, pos, node_size=1000, node_color='#ffcc99')

# 画边 (粗细代表相关性强弱)
edges = G.edges(data=True)
weights = [d['weight'] * 2 for (u, v, d) in edges] # 放大一点好看着
nx.draw_networkx_edges(G, pos, width=weights, alpha=0.5, edge_color='grey')

# 画标签
nx.draw_networkx_labels(G, pos, font_size=10, font_family='SimHei')

plt.title(f"A股板块联动网络图 (相关性阈值 > {threshold})", fontsize=15)
plt.axis('off')
plt.show()