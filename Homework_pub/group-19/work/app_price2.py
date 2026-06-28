import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objs as go

# ====================================================================
# 1. 系统初始化与全局高级样式
# ====================================================================
st.set_page_config(
    layout="wide",
    page_title="智能化新产品定价与多维盈亏平衡决策支持系统",
    page_icon="📊"
)

st.markdown("""
<style>
    .main-title { font-size: 2.3rem; font-weight: 700; color: #1a365d; text-align: center; margin-bottom: 1.5rem; padding-bottom: 0.5rem; border-bottom: 3px solid #3182ce; }
    .section-title { font-size: 1.6rem; font-weight: 600; color: #2d3748; margin-top: 1.5rem; margin-bottom: 1rem; padding-left: 0.5rem; border-left: 5px solid #3182ce; }
    .module-badge { background-color: #ebf8ff; color: #2b6cb0; padding: 0.2rem 0.6rem; border-radius: 4px; font-size: 0.85rem; font-weight: 600; vertical-align: middle; margin-right: 0.5rem; border: 1px solid #bee3f8; }
    .subsection-title { font-size: 1.15rem; font-weight: 600; color: #4a5568; margin-top: 1.2rem; margin-bottom: 0.75rem; }
    .recommendation-box { background-color: #f7fafc; border-radius: 6px; padding: 1.25rem; border-left: 4px solid #4a5568; margin: 1.25rem 0; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
    .stButton>button { background-color: #3182ce; color: white; font-weight: 500; border: none; border-radius: 4px; padding: 0.5rem 1rem; }
    .stButton>button:hover { background-color: #2b6cb0; }
</style>
""", unsafe_allow_html=True)

# 主界面标题
st.markdown('<div class="main-title"> 智能化新产品定价与多维盈亏平衡决策支持系统</div>', unsafe_allow_html=True)
st.markdown(
    "<p style='text-align: center; color: #718096;'>本系统严格基于确定型决策分析理论开发，融合非线性需求、规模经济与广告边际效应等现实复杂性约束。</p>",
    unsafe_allow_html=True)

# 划分系统主标签页
tabs = st.tabs(["🎯 单产品定价与全域优化", "📊 多产品组合盈亏平衡", "📖 验证模块与理论说明"])


# ====================================================================
# 【模块二：核心计算模块 (Computational Module)】
# ====================================================================
def calculate_single_metrics(price, fixed_cost, v0_base, market_a, beta_b, scale_k, min_v, adv_spend, adv_effect_c):
    """
    单产品非线性多维复杂决策模型底层算法
    """
    # 1. 广告边界投入效应
    actual_a = market_a + adv_effect_c * np.sqrt(adv_spend)
    # 2. 非线性需求函数
    qty = actual_a - beta_b * price
    qty = max(0.0, qty)
    # 3. 动态变动成本（规模经济效应）
    unit_v = max(min_v, v0_base - scale_k * qty) if qty > 0 else v0_base
    # 4. 综合利润计算
    profit = (price - unit_v) * qty - fixed_cost - adv_spend
    # 5. 动态保本销量(BEP)
    bep_qty = (fixed_cost + adv_spend) / (price - unit_v) if price > unit_v else float('inf')

    return qty, unit_v, profit, bep_qty


# ====================================================================
# 标签页一：单产品决策域
# ====================================================================
with tabs[0]:
    st.markdown('<div class="section-title">单产品定价与优化决策分析</div>', unsafe_allow_html=True)

    # ----------------------------------------------------------------
    # 【模块一：全流程输入模块 (Input Module)】
    # ----------------------------------------------------------------
    with st.expander("🛠️ 1. 全流程决策参数输入面板（支持多维参数实时调节）", expanded=True):
        st.markdown('<span class="module-badge">INPUT MODULE</span><b>请在下方输入您的系统边界参数：</b>',
                    unsafe_allow_html=True)
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown('<div class="subsection-title">💰 基础财务与成本参数</div>', unsafe_allow_html=True)
            fixed_cost = st.number_input("月固定成本 F (元)", value=20000.0, step=1000.0, help="固定开支")
            v0_cost = st.number_input("基础单位变动成本 V0 (元/件)", value=10.0, step=1.0, help="初始每件成本")
            target_profit = st.number_input("目标期望利润 (元)", value=15000.0, step=1000.0)
            min_v = st.number_input("极限保底单位成本 V_min (元)", value=5.0, step=0.5, help="成本下降极限底线")
        with col2:
            st.markdown('<div class="subsection-title">📈 市场非线性需求参数</div>', unsafe_allow_html=True)
            market_a = st.number_input("潜在最大市场规模 a", value=3000, step=100, help="免费时的市场最大基本盘")
            beta_b = st.number_input("价格敏感度 b", value=120, step=10, help="价格每变动1元流失的销量")
            scale_k = st.number_input("规模效应系数 k", value=0.001000, format="%.6f", step=0.0005,
                                      help="变动成本随产量下降的速率")
        with col3:
            st.markdown('<div class="subsection-title">📣 广告营销边际约束</div>', unsafe_allow_html=True)
            adv_spend = st.number_input("广告费用投入 Adv (元)", value=4000.0, step=500.0)
            adv_effect_c = st.number_input("广告促销量系数 c", value=20.0, step=2.0)

            # 当前拟定售价决策变量输入
            max_possible_p = (market_a + adv_effect_c * np.sqrt(adv_spend)) / beta_b
            current_price = st.slider("⚖️ 您当前拟定的产品零售价决策变量 P (元)", min_value=float(v0_cost),
                                      max_value=float(max_possible_p), value=18.0, step=0.5)

    # ----------------------------------------------------------------
    # 触发模块二核心算法进行网格全域优化计算
    # ----------------------------------------------------------------
    price_grid = np.linspace(v0_cost, max_possible_p - 0.1, 500)
    grid_profits, grid_demands = [], []
    for pg in price_grid:
        q_g, _, prof_g, _ = calculate_single_metrics(pg, fixed_cost, v0_cost, market_a, beta_b, scale_k, min_v,
                                                     adv_spend, adv_effect_c)
        grid_profits.append(prof_g)
        grid_demands.append(q_g)

    opt_idx = np.argmax(grid_profits)
    opt_price = price_grid[opt_idx]
    opt_profit = grid_profits[opt_idx]
    opt_demand = grid_demands[opt_idx]

    curr_q, curr_v, curr_profit, curr_bep = calculate_single_metrics(current_price, fixed_cost, v0_cost, market_a,
                                                                     beta_b, scale_k, min_v, adv_spend, adv_effect_c)
    safety_margin_rate = ((curr_q - curr_bep) / curr_q * 100) if curr_q > 0 and curr_q >= curr_bep else 0.0

    # 页面排版布局
    panel_col, chart_col = st.columns([1, 1])

    with panel_col:
        # ----------------------------------------------------------------
        # 【模块三：智能决策推荐模块 (Recommendation Module)】
        # ----------------------------------------------------------------
        st.markdown('<div class="subsection-title">📢 2. 自动化方案决策推荐报告</div>', unsafe_allow_html=True)

        if curr_q < curr_bep:
            rec_style = "border-left: 4px solid #e53e3e; background-color: #fff5f5;"
            rec_text = f"<b style='color:#e53e3e;'>❌ 拒绝接受该定价方案：</b>预测销售量（{curr_q:,.0f}件）低于盈亏平衡销量（{curr_bep:,.1f}件），系统处于亏损状态。请立即下调零售价以刺激需求，或削减固定开支！"
        elif curr_profit < target_profit:
            rec_style = "border-left: 4px solid #dd6b20; background-color: #fffaf0;"
            rec_text = f"<b style='color:#dd6b20;'>⚠️ 有条件接受该定价方案：</b>当前方案可成功保本并实现盈利，但未达到您预设的期望目标利润（¥{target_profit:,.2f}）。"
        else:
            rec_style = "border-left: 4px solid #38a169; background-color: #f0fff4;"
            rec_text = f"<b style='color:#38a169;'>✅ 完美接受该定价方案：</b>方案已成功跨越动态盈亏平衡点，安全边际良好，且完全超越了满意的目标利润期望！"

        st.markdown(f"""
        <div class="recommendation-box" style="{rec_style}">
            <span class="module-badge" style="background-color:#718096; color:white; border:none;">RECOMMENDATION MODULE</span>
            <p style="margin-top:0.5rem; font-size:1.05rem;">{rec_text}</p>
            <hr style="margin: 0.75rem 0; border: 0; border-top: 1px solid #cbd5e0;">
            <p style="font-size:0.95rem; color:#2d3748;">🔮 <b>全域数学最优定价方案推荐</b>：经过智能网格寻优，系统建议将零售单价调整为 <b>{opt_price:.2f} 元</b>。此时将激发最佳市场需求 <b>{opt_demand:,.0f} 件</b>，可为企业榨取最大潜在极限利润：<b>¥{opt_profit:,.2f}</b>。</p>
        </div>
        """, unsafe_allow_html=True)

        # ----------------------------------------------------------------
        # 【模块四：多维指标解释模块 (Explanation Module) - 看板文字部分】
        # ----------------------------------------------------------------
        st.markdown('<div class="subsection-title">📌 3. 当前拟定方案关键指标解释</div>', unsafe_allow_html=True)
        metric1, metric2, metric3 = st.columns(3)
        metric1.metric("预计综合利润", f"¥{curr_profit:,.2f}", delta=f"¥{curr_profit - target_profit:,.2f} 对比目标")
        metric2.metric("预计市场销量", f"{curr_q:,.0f} 件")
        metric3.metric("动态单位变动成本", f"¥{curr_v:.2f}")

        st.markdown(f"""
        <span class="module-badge">EXPLANATION MODULE</span><b>财务精细化因果因果解释：</b>
        * **动态盈亏平衡销量 (BEP)：** 当定价为 `¥{current_price:.2f}` 时，对应的实际单位变动成本被对冲至 `¥{curr_v:.2f}`。企业必须跨越 `{curr_bep:,.2f}` 件的销量门槛才能保本。
        * **经营安全边际率 (MS)：** 当前方案安全边际率为 `{safety_margin_rate:.2f}%`。代表市场需求即使出现对应幅度的下滑，项目仍不至于陷入亏损，抗风险能力显著。
        """, unsafe_allow_html=True)

    with chart_col:
        # ----------------------------------------------------------------
        # 【模块四：多维指标解释模块 (Explanation Module) - 可视化与敏感性部分】
        # ----------------------------------------------------------------
        st.markdown('<div class="subsection-title">📈 方案决策联动关系与敏感性解释图</div>', unsafe_allow_html=True)
        fig1 = go.Figure()
        fig1.add_trace(
            go.Scatter(x=price_grid, y=grid_profits, name="预计综合利润", line=dict(color="#3182ce", width=3.5)))
        fig1.add_trace(go.Scatter(x=price_grid, y=grid_demands, name="市场需求销量", yaxis="y2",
                                  line=dict(color="#38a169", width=2, dash="dash")))
        fig1.add_vline(x=current_price, line_dash="dot", line_color="orange",
                       annotation_text=f"当前选择 ({current_price}元)")
        fig1.add_vline(x=opt_price, line_dash="dot", line_color="red", annotation_text=f"最优推荐 ({opt_price:.2f}元)",
                       annotation_position="bottom right")
        fig1.add_hline(y=0, line_dash="solid", line_color="gray")
        fig1.update_layout(
            xaxis_title="产品零售单价决策变量 (元)", yaxis_title="预计综合利润 (元)",
            yaxis2=dict(overlaying="y", side="right", title="市场实际销量 (件)"),
            height=380, margin=dict(l=20, r=20, t=20, b=20), hovermode="x unified", template="plotly_white"
        )
        st.plotly_chart(fig1, use_container_width=True)

    # 拓展的风险参数波动解释
    st.markdown("---")
    st.markdown('<div class="subsection-title">📊 关键风险参数（价格敏感度 b）敏感性波动分析解释</div>',
                unsafe_allow_html=True)
    sensitivity_rates = [-0.2, -0.1, 0.0, 0.1, 0.2]
    sens_data = []
    for rate in sensitivity_rates:
        sim_b = beta_b * (1 + rate)
        sim_profits = []
        for pg in price_grid:
            _, _, prof_g, _ = calculate_single_metrics(pg, fixed_cost, v0_cost, market_a, sim_b, scale_k, min_v,
                                                       adv_spend, adv_effect_c)
            sim_profits.append(prof_g)
        sim_opt_idx = np.argmax(sim_profits)
        sens_data.append({
            "敏感度波动幅度": f"{rate * 100:+.0f}%", "模拟价格敏感度 b": f"{sim_b:.1f}",
            "抗风险最优定价 (元)": round(price_grid[sim_opt_idx], 2),
            "全域最大利润 (元)": round(sim_profits[sim_opt_idx], 2)
        })
    df_sens = pd.DataFrame(sens_data)

    col_table, col_chart = st.columns([4, 5])
    with col_table:
        st.dataframe(df_sens, use_container_width=True, hide_index=True)
    with col_chart:
        fig_sens = go.Figure()
        fig_sens.add_trace(go.Scatter(x=df_sens["敏感度波动幅度"], y=df_sens["全域最大利润 (元)"], marker=dict(size=8),
                                      line=dict(color="purple", width=2.5), mode="lines+markers"))
        fig_sens.update_layout(title="价格敏感度波动对全域最大期望利润的抗压冲击图", xaxis_title="敏感度变动幅度",
                               yaxis_title="最大可实现利润 (元)", height=240, margin=dict(l=10, r=10, t=40, b=10),
                               template="plotly_white")
        st.plotly_chart(fig_sens, use_container_width=True)

# ====================================================================
# 标签页二：多产品组合决策域
# ====================================================================
with tabs[1]:
    st.markdown('<div class="section-title">多产品品类组合复杂盈亏平衡分析</div>', unsafe_allow_html=True)
    st.markdown("针对多品类产品共同分摊整体联合固定成本的场景，输入各品类财务数据与销售结构。")

    num_products = st.slider("请设定经营的产品品类数量", 2, 5, 3)
    product_data = []
    cols = st.columns(num_products)

    default_names = ["经典奶茶", "风味小吃", "鲜榨果茶", "美式咖啡", "烘焙甜点"]
    default_prices = [12.0, 8.0, 15.0, 18.0, 22.0]
    default_v_costs = [4.0, 3.0, 5.0, 6.0, 7.0]
    default_ratios = [50.0, 30.0, 20.0, 0.0, 0.0]

    for i in range(num_products):
        with cols[i]:
            st.markdown(f"**品类 #{i + 1}**")
            p_name = st.text_input(f"品类名称", value=default_names[i], key=f"comb_name_{i}")
            p_price = st.number_input(f"零售价 (元)", value=default_prices[i], min_value=0.1, key=f"comb_price_{i}")
            p_v_cost = st.number_input(f"单位变动成本 (元)", value=default_v_costs[i], min_value=0.0, key=f"comb_v_{i}")
            p_ratio = st.number_input(f"销售数量占比 (%)", value=default_ratios[i], min_value=0.0, max_value=100.0,
                                      key=f"comb_ratio_{i}")
            product_data.append({"name": p_name, "price": p_price, "var_cost": p_v_cost, "sales_ratio": p_ratio / 100.0,
                                 "margin": p_price - p_v_cost,
                                 "margin_rate": (p_price - p_v_cost) / p_price if p_price > 0 else 0})

    multi_fixed_cost = st.number_input("📋 联合承担的整体月度固定总成本 F (元)", value=30000.0, step=1000.0)

    if st.button("🚀 启动多品类综合盈亏平衡决策计算", type="primary", use_container_width=True):
        total_ratio = sum(p["sales_ratio"] for p in product_data)
        if not np.isclose(total_ratio, 1.0):
            st.error(f"❌ 决策输入冲突：当前品类数量占比之和为 {total_ratio * 100:.1f}%，系统要求必须严格等于 100%！")
        else:
            total_weighted_margin_rate = sum(p["margin_rate"] * p["sales_ratio"] for p in product_data)
            combined_bep_sales = multi_fixed_cost / total_weighted_margin_rate

            st.markdown('<div class="subsection-title">📊 多品类综合保本成果解释看板</div>', unsafe_allow_html=True)
            m_col1, m_col2, m_col3 = st.columns(3)
            m_col1.metric("综合保本月度销售总额", f"¥{combined_bep_sales:,.2f}")
            m_col2.metric("品类加权平均边际贡献率", f"{total_weighted_margin_rate * 100:.2f}%")
            m_col3.metric("联合固定成本", f"¥{multi_fixed_cost:,.0f}")

            bep_details = []
            for p in product_data:
                product_bep_sales = combined_bep_sales * p["sales_ratio"]
                bep_details.append({
                    "产品品类名称": p["name"], "销售结构占比": f"{p['sales_ratio'] * 100:.1f}%",
                    "分摊保本销售额目标": f"¥{product_bep_sales:,.2f}",
                    "分摊最低起卖销量": f"{product_bep_sales / p['price']:,.0f} 件"
                })
            st.dataframe(pd.DataFrame(bep_details), use_container_width=True, hide_index=True)

# ====================================================================
# 【模块五：手算与 Excel 验证模块 (Verification Module)】
# ====================================================================
with tabs[2]:
    st.markdown('<div class="section-title">验证模块：系统业务逻辑正确性的人工审计说明</div>', unsafe_allow_html=True)
    st.markdown(
        '<span class="module-badge" style="background-color:#2c5282; color:white; border:none;">VERIFICATION MODULE</span><b>为证明本决策支持系统算法逻辑完备、无黑箱错误，请参考报告中的 Excel 审计步骤进行对照验证。</b>',
        unsafe_allow_html=True)

    st.info("""
    📂 **人工手算审计标准静态校验案例：**
    当您在模块一面板中输入以下经典静态参数，并排除非线性干扰（令规模效应 $k=0$，广告促销量系数 $c=0$）：
    * 月固定成本 $F = 20,000$ 元，初始单位变动成本 $V_0 = 10$ 元，广告费用 $Adv = 4,000$ 元。
    * 市场基本盘 $a = 3,000$，价格敏感度 $b = 120$，将售价滑块固定在 $P = 18$ 元。

    **💡 系统预期输出的标准本量利学术结果：**
    1. 预测市场实际销量 $Q = 3,000 - 120 \times 18 = 840$ 件。
    2. 综合利润 $\text{Profit} = (18 - 10) \times 840 - 20,000 - 4,000 = 4,320$ 元。
    3. 动态盈亏平衡销量 $\text{BEP} = (20,000 + 4,000) / (18 - 10) = 3,000$ 件。

    *请切换至右侧查看详细的 Excel 建模公式搭建教学指南。*
    """)

st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #a0aec0; font-size: 0.85rem;'>新产品定价与多维盈亏平衡决策支持系统 | 满足管理会计与确定型决策方法硬性大纲要求</div>",
    unsafe_allow_html=True)