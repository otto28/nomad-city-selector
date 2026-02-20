import pandas as pd
import akshare as ak
import math

def calculate_sh_one_hand_strategy(stock_code, issue_amount_yi, total_share_yi):
    """
    计算沪市(6开头)埋伏配债的'一手党'理论最少股数
    :param stock_code: 股票代码 (如 '600519')
    :param issue_amount_yi: 拟发行金额 (单位: 亿元)
    :param total_share_yi: 总股本 (单位: 亿股)
    :return: 打印策略建议
    """
    if not str(stock_code).startswith('6'):
        print(f"[{stock_code}] 非沪市股票，本策略仅适用于沪市(四舍五入规则)。")
        return

    # 1. 计算每股配售金额 (元/股)
    # 发行总额(元) / 总股本(股)
    per_share_ratio = (issue_amount_yi * 100_000_000) / (total_share_yi * 100_000_000)
    
    # 2. 计算获配1手(1000元)所需的最低权益 (500元)
    # 沪市规则：>= 0.5手(500元) 即可进位为 1手
    required_value = 500
    
    # 3. 计算理论最少股数
    min_shares_exact = required_value / per_share_ratio
    
    # 4. 交易单位取整 (向上取整到最近的100股)
    # 股票买卖必须是100的整数倍
    buy_shares = math.ceil(min_shares_exact / 100) * 100
    
    # 5. 安全边际 (防止股本微小变动导致被'四舍'掉，建议多买100股)
    safe_shares = buy_shares + 100 if min_shares_exact > (buy_shares - 50) else buy_shares

    print(f"--- 标的: {stock_code} 测算结果 ---")
    print(f"每股配售额: {per_share_ratio:.4f} 元")
    print(f"理论门槛股数: {min_shares_exact:.2f} 股 (对应权益 {min_shares_exact * per_share_ratio:.2f}元)")
    print(f"建议买入: {safe_shares} 股 (含安全垫)")
    print("-" * 30)

def get_pending_bonds():
    """
    尝试获取当前已核准的转债名单
    注意: 接口数据依赖源站(集思录/东方财富)，可能随时间变化
    """
    print("\n正在获取最新待发转债数据...")
    try:
        # 这里使用 akshare 的通用接口，若失效需手动查阅集思录
        # 此处仅演示逻辑，实际可以使用 ak.bond_cov_jsl_pre() 但该接口常需cookie
        # 我们用简单的逻辑说明：请在炒股软件按 '进度=已核准' 筛选
        print("提示：请在数据源(如集思录)筛选状态为【已核准】的列表。")
        print("输入下方参数即可计算。")
    except Exception as e:
        print(f"数据获取失败: {e}")

# --- 执行区 ---

# 1. 获取名单 (模拟)
get_pending_bonds()

# 2. 案例测算 
# 假设 某沪市公司(60xxxx) 
# 发行规模: 10 亿元
# 总股本: 5 亿股
calculate_sh_one_hand_strategy(stock_code="60xxxx", issue_amount_yi=10, total_share_yi=5)

# 假设 某沪市大盘股
# 发行规模: 50 亿元
# 总股本: 100 亿股
calculate_sh_one_hand_strategy(stock_code="601xxx", issue_amount_yi=50, total_share_yi=100)