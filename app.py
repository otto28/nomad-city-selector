import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from city_scores import get_df_cities, get_raw_indicators, get_formula_descriptions

# 初始化session_state
if 'weight_climate' not in st.session_state:
    st.session_state.weight_climate = 20
if 'weight_infrastructure' not in st.session_state:
    st.session_state.weight_infrastructure = 20
if 'weight_cost' not in st.session_state:
    st.session_state.weight_cost = 20
if 'weight_housing' not in st.session_state:
    st.session_state.weight_housing = 20
if 'weight_scenery' not in st.session_state:
    st.session_state.weight_scenery = 20

# 设置页面配置
st.set_page_config(
    page_title="INTP游牧选址交叉比对器",
    page_icon="🗺️",
    layout="wide"
)

# 使用计算逻辑生成游牧城市数据库（五维得分由 city_scores 公式计算）
df_cities_all = get_df_cities()
df_raw_all = get_raw_indicators()  # 原始指标数据
formula_descriptions = get_formula_descriptions()  # 计算公式说明

# 主标题
st.title("🗺️ INTP游牧选址交叉比对器：反内卷生存参数推演")

# 左侧边栏：城市筛选
st.sidebar.header("🔍 城市筛选")
st.sidebar.markdown("先筛选符合条件的城市，再计算得分排名")

# 筛选条件
filter_climate_min = st.sidebar.slider(
    "气候抗熵增指数 ≥",
    min_value=0,
    max_value=100,
    value=0,
    step=5,
    help="最低气候得分要求"
)

filter_infrastructure_min = st.sidebar.slider(
    "生命兜底基建 ≥",
    min_value=0,
    max_value=100,
    value=0,
    step=5,
    help="最低基建得分要求"
)

filter_cost_min = st.sidebar.slider(
    "物价指数 ≥",
    min_value=0,
    max_value=100,
    value=0,
    step=5,
    help="最低物价指数得分要求（得分越高表示物价越低）"
)

filter_housing_min = st.sidebar.slider(
    "1500元租房防御力 ≥",
    min_value=0,
    max_value=100,
    value=0,
    step=5,
    help="最低租房得分要求"
)

filter_scenery_min = st.sidebar.slider(
    "风景指数 ≥",
    min_value=0,
    max_value=100,
    value=0,
    step=5,
    help="最低风景指数得分要求（得分越高表示风景越好）"
)

# 应用筛选条件
mask = (
    (df_cities_all['气候抗熵增指数'] >= filter_climate_min) &
    (df_cities_all['生命兜底基建'] >= filter_infrastructure_min) &
    (df_cities_all['物价指数'] >= filter_cost_min) &
    (df_cities_all['1500元租房防御力'] >= filter_housing_min) &
    (df_cities_all['风景指数'] >= filter_scenery_min)
)

df_cities = df_cities_all[mask].copy()
df_raw = df_raw_all[df_raw_all['城市'].isin(df_cities.index)].copy()

# 显示筛选结果
st.sidebar.markdown("---")
st.sidebar.metric("符合条件城市数", len(df_cities))

if len(df_cities) == 0:
    st.error("⚠️ **没有城市符合筛选条件**，请放宽筛选条件。")
    st.stop()

# 显示筛选统计
st.info(f"📊 **筛选结果**：从 {len(df_cities_all)} 个城市中筛选出 {len(df_cities)} 个符合条件的城市")

# 左侧边栏：权重设置
st.sidebar.markdown("---")
st.sidebar.header("⚖️ 权重动态调整")

# 预设权重模板
weight_presets = {
    "均衡型": {"气候": 20, "基建": 20, "物价": 20, "租房": 20, "风景": 20},
    "气候优先": {"气候": 40, "基建": 15, "物价": 15, "租房": 15, "风景": 15},
    "物价优先": {"气候": 15, "基建": 15, "物价": 40, "租房": 15, "风景": 15},
    "租房优先": {"气候": 15, "基建": 15, "物价": 15, "租房": 40, "风景": 15},
    "基建优先": {"气候": 15, "基建": 40, "物价": 15, "租房": 15, "风景": 15},
    "风景优先": {"气候": 15, "基建": 15, "物价": 15, "租房": 15, "风景": 40},
    "气候+物价": {"气候": 30, "基建": 10, "物价": 30, "租房": 15, "风景": 15},
    "租房+风景": {"气候": 10, "基建": 10, "物价": 10, "租房": 35, "风景": 35},
}

preset_selected = st.sidebar.selectbox(
    "🎯 快速选择预设权重",
    ["自定义"] + list(weight_presets.keys()),
    help="选择预设模板后点击应用按钮"
)

# 应用预设按钮和重置按钮
col1, col2 = st.sidebar.columns(2)
if preset_selected != "自定义":
    if col1.button("✅ 应用", use_container_width=True):
        preset = weight_presets[preset_selected]
        st.session_state.weight_climate = preset["气候"]
        st.session_state.weight_infrastructure = preset["基建"]
        st.session_state.weight_cost = preset["物价"]
        st.session_state.weight_housing = preset["租房"]
        st.session_state.weight_scenery = preset["风景"]
        st.rerun()

if col2.button("🔄 重置", use_container_width=True):
    st.session_state.weight_climate = 20
    st.session_state.weight_infrastructure = 20
    st.session_state.weight_cost = 20
    st.session_state.weight_housing = 20
    st.session_state.weight_scenery = 20
    st.rerun()

# 使用session_state的值作为默认值
default_climate = st.session_state.weight_climate
default_infrastructure = st.session_state.weight_infrastructure
default_cost = st.session_state.weight_cost
default_housing = st.session_state.weight_housing
default_scenery = st.session_state.weight_scenery

st.sidebar.markdown("---")
st.sidebar.markdown("**手动调整权重**（总和必须为100）")

# 5个滑动条
weight_climate = st.sidebar.slider(
    "🌡️ 气候抗熵增指数",
    min_value=0,
    max_value=100,
    value=default_climate,
    step=1,
    help="恒温、不潮湿得分高",
    key="slider_climate"
)

weight_infrastructure = st.sidebar.slider(
    "🏥 生命兜底基建",
    min_value=0,
    max_value=100,
    value=default_infrastructure,
    step=1,
    help="离三甲近、物流快得分高",
    key="slider_infrastructure"
)

weight_cost = st.sidebar.slider(
    "💰 物价指数",
    min_value=0,
    max_value=100,
    value=default_cost,
    step=1,
    help="物价越低得分越高",
    key="slider_cost"
)

weight_housing = st.sidebar.slider(
    "🏠 1500元租房防御力",
    min_value=0,
    max_value=100,
    value=default_housing,
    step=1,
    help="1500元能租到优质高层江景/山景的概率",
    key="slider_housing"
)

weight_scenery = st.sidebar.slider(
    "🏔️ 风景指数",
    min_value=0,
    max_value=100,
    value=default_scenery,
    step=1,
    help="风景越美得分越高",
    key="slider_scenery"
)

# 更新session_state
st.session_state.weight_climate = weight_climate
st.session_state.weight_infrastructure = weight_infrastructure
st.session_state.weight_cost = weight_cost
st.session_state.weight_housing = weight_housing
st.session_state.weight_scenery = weight_scenery

# 计算权重总和
total_weight = weight_climate + weight_infrastructure + weight_cost + weight_housing + weight_scenery

# 显示权重总和和可视化
st.sidebar.markdown("---")
st.sidebar.metric("权重总和", f"{total_weight}", delta=f"{total_weight-100}" if total_weight != 100 else None)

# 权重可视化
if total_weight == 100:
    weights_dict = {
        "气候抗熵增指数": weight_climate,
        "生命兜底基建": weight_infrastructure,
        "物价指数": weight_cost,
        "1500元租房防御力": weight_housing,
        "风景指数": weight_scenery
    }
    
    # 创建权重条形图
    fig_weights = go.Figure(data=[
        go.Bar(
            x=list(weights_dict.keys()),
            y=list(weights_dict.values()),
            marker_color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd'],
            text=[f"{v}%" for v in weights_dict.values()],
            textposition='outside'
        )
    ])
    fig_weights.update_layout(
        title="权重分布",
        yaxis=dict(range=[0, 100], title="权重 (%)"),
        height=300,
        showlegend=False
    )
    st.sidebar.plotly_chart(fig_weights, use_container_width=True)

# 检查权重总和
if total_weight != 100:
    st.error(f"⚠️ **权重总和必须为100**，当前总和为：{total_weight}")
    st.info("请调整左侧边栏的滑动条，使权重总和等于100后再进行计算。")
    st.stop()
else:
    st.success("✅ 权重总和正确，开始计算...")

# 计算加权总分
weights = {
    '气候抗熵增指数': weight_climate / 100,
    '生命兜底基建': weight_infrastructure / 100,
    '物价指数': weight_cost / 100,
    '1500元租房防御力': weight_housing / 100,
    '风景指数': weight_scenery / 100
}

# 计算每个城市的加权总分
df_cities_copy = df_cities.copy()
df_cities_copy['加权总分'] = (
    df_cities_copy['气候抗熵增指数'] * weights['气候抗熵增指数'] +
    df_cities_copy['生命兜底基建'] * weights['生命兜底基建'] +
    df_cities_copy['物价指数'] * weights['物价指数'] +
    df_cities_copy['1500元租房防御力'] * weights['1500元租房防御力'] +
    df_cities_copy['风景指数'] * weights['风景指数']
)

# 按加权总分降序排序
df_ranked = df_cities_copy.sort_values('加权总分', ascending=False).reset_index()

# 显示排名前十的天选之城
st.markdown("---")
st.header("🏆 天选之城 TOP 10")

top10 = df_ranked.head(10)

rank_emojis = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]

for idx, row in top10.iterrows():
    rank_emoji = rank_emojis[idx] if idx < len(rank_emojis) else f"{idx+1}."
    st.markdown(f"""
    <div style="background-color: #f0f2f6; padding: 20px; border-radius: 10px; margin: 10px 0;">
        <h2 style="color: #1f77b4; margin: 0;">
            {rank_emoji} 第{idx+1}名：{row['城市']} 
            <span style="font-size: 0.6em; color: #666;">(总分: {row['加权总分']:.2f})</span>
        </h2>
    </div>
    """, unsafe_allow_html=True)

# 显示完整排名表格
st.markdown("---")
st.header("📊 完整排名表")
st.dataframe(
    df_ranked[['城市', '气候抗熵增指数', '生命兜底基建', '物价指数', 
               '1500元租房防御力', '风景指数', '加权总分']].style.format({
        '加权总分': '{:.2f}'
    }),
    use_container_width=True
)

# 展示数据来源和计算方式
st.markdown("---")
with st.expander("🔍 查看数据来源和计算方式", expanded=False):
    st.header("📋 原始指标数据")
    st.markdown("以下为各城市的原始指标数据，五维得分均基于这些数据计算得出：")
    
    # 显示原始指标表格
    st.dataframe(
        df_raw.style.format({
            '年均温': '{:.1f}',
            '年温差': '{:.1f}',
            '年均湿度': '{:.0f}',
            '三甲最近距离_km': '{:.1f}',
            '快递次日达比例': '{:.0f}',
            '物价指数': '{:.0f}',
            '月租1500面积_㎡': '{:.0f}',
            '风景指数': '{:.0f}'
        }),
        use_container_width=True
    )
    
    st.markdown("---")
    st.header("🧮 各维度计算公式")
    st.markdown("每个维度的得分（0-100分）由以下公式计算得出：")
    
    # 展示每个维度的计算公式
    dimensions = ['气候抗熵增指数', '生命兜底基建', '物价指数', '1500元租房防御力', '风景指数']
    
    for dim in dimensions:
        desc = formula_descriptions[dim]
        st.markdown(f"### {dim}")
        st.markdown(f"**说明：** {desc['说明']}")
        st.markdown(f"**原始指标：** {', '.join(desc['原始指标'])}")
        st.markdown(f"**计算公式：** `{desc['计算公式']}`")
        st.markdown(f"**归一化方式：** {desc['归一化方式']}")
        st.markdown(f"**详细说明：** {desc['详细']}")
        st.markdown("---")
    
    st.markdown("""
    **归一化说明：**
    - **「越大越好」归一化：** `分数 = (值 - 最小值) / (最大值 - 最小值) × 100`
    - **「越小越好」归一化：** `分数 = (最大值 - 值) / (最大值 - 最小值) × 100`
    - 所有分数最终限制在 0-100 范围内
    """)
    
    st.markdown("---")
    st.header("🔬 城市详细计算过程")
    st.markdown("选择城市查看其各维度得分的详细计算过程：")
    
    selected_city = st.selectbox("选择城市", df_raw['城市'].tolist())
    
    if selected_city:
        city_raw = df_raw[df_raw['城市'] == selected_city].iloc[0]
        city_scores = df_cities.loc[selected_city]
        
        st.markdown(f"### {selected_city} 的详细计算")
        
        # 展示原始数据
        st.markdown("**原始指标：**")
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"- 年均温: {city_raw['年均温']:.1f}°C")
            st.write(f"- 年温差: {city_raw['年温差']:.1f}°C")
            st.write(f"- 年均湿度: {city_raw['年均湿度']:.0f}%")
            st.write(f"- 三甲最近距离: {city_raw['三甲最近距离_km']:.1f}km")
            st.write(f"- 快递次日达比例: {city_raw['快递次日达比例']:.0f}%")
        with col2:
            st.write(f"- 物价指数: {city_raw['物价指数']:.0f}（100为基准）")
            st.write(f"- 月租1500面积: {city_raw['月租1500面积_㎡']:.0f}㎡")
            st.write(f"- 风景指数: {city_raw['风景指数']:.0f}（0-100）")
        
        st.markdown("**计算得出的五维得分：**")
        
        # 展示每个维度的计算过程
        for dim in dimensions:
            desc = formula_descriptions[dim]
            score = city_scores[dim]
            
            with st.expander(f"{dim}: {score:.2f}分", expanded=False):
                st.markdown(f"**原始指标值：**")
                
                if dim == "气候抗熵增指数":
                    st.write(f"- 年温差: {city_raw['年温差']:.1f}°C")
                    st.write(f"- 年均湿度: {city_raw['年均湿度']:.0f}%")
                    st.markdown(f"**计算方式：** {desc['计算公式']}")
                    st.markdown(f"**说明：** 温差和湿度越小越好，各占50%权重")
                    
                elif dim == "生命兜底基建":
                    st.write(f"- 三甲最近距离: {city_raw['三甲最近距离_km']:.1f}km")
                    st.write(f"- 快递次日达比例: {city_raw['快递次日达比例']:.0f}%")
                    st.markdown(f"**计算方式：** {desc['计算公式']}")
                    st.markdown(f"**说明：** 距离越近、快递比例越高越好，各占50%权重")
                    
                elif dim == "物价指数":
                    st.write(f"- 物价指数: {city_raw['物价指数']:.0f}（100为基准，越小越便宜）")
                    st.markdown(f"**计算方式：** {desc['计算公式']}")
                    st.markdown(f"**说明：** 物价指数越小越好，直接归一化")
                    
                elif dim == "1500元租房防御力":
                    st.write(f"- 月租1500面积: {city_raw['月租1500面积_㎡']:.0f}㎡")
                    st.markdown(f"**计算方式：** {desc['计算公式']}")
                    st.markdown(f"**说明：** 面积越大越好，直接归一化")
                    
                elif dim == "风景指数":
                    st.write(f"- 风景指数: {city_raw['风景指数']:.0f}（0-100，越大越美）")
                    st.markdown(f"**计算方式：** {desc['计算公式']}")
                    st.markdown(f"**说明：** 风景指数越大越好，直接归一化")
                
                st.markdown(f"**最终得分：** {score:.2f}分")

# 雷达图：对比前十名城市
st.markdown("---")
st.header("📈 前十名城市雷达图对比")

# 准备雷达图数据
categories = ['气候抗熵增指数', '生命兜底基建', '物价指数', '1500元租房防御力', '风景指数']

fig = go.Figure()

# 为前十名城市分别绘制雷达图
colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf']
for idx, row in top10.iterrows():
    values = [row[cat] for cat in categories]
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories,
        fill='toself' if idx < 3 else None,  # 只填充前3名
        name=row['城市'],
        line_color=colors[idx] if idx < len(colors) else '#000000',
        opacity=0.7 if idx >= 3 else 1.0
    ))

fig.update_layout(
    polar=dict(
        radialaxis=dict(
            visible=True,
            range=[0, 100]
        )),
    showlegend=True,
    title="前十名城市五维对比雷达图",
    font=dict(size=12)
)

st.plotly_chart(fig, use_container_width=True)

# 底部说明
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; padding: 20px;">
    <p>💡 提示：调整左侧权重滑块，实时查看不同权重下的城市排名变化</p>
</div>
""", unsafe_allow_html=True)
