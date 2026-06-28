"""
校园智能售货机选址决策支持系统
基于NPV和盈亏平衡分析的确定性决策分析工具
高级可视化版本 - 包含多种图表类型
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime

from decision_model import (
    evaluate_plan,
    recommend_plan,
    sensitivity_analysis,
    calculate_monthly_profit,
    calculate_bep_sales,
    generate_cash_flows,
    calculate_npv,
    calculate_irr,
    calculate_payback_period
)
from ai_explainer import generate_ai_explanation

# ============================================================
# 页面配置
# ============================================================
st.set_page_config(
    page_title="校园智能售货机选址决策系统",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 设置matplotlib中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ============================================================
# 自定义CSS样式
# ============================================================
CUSTOM_CSS = """
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
    }
    .main-header h1 {
        color: white !important;
        margin: 0;
        font-size: 2.2rem;
    }
    .main-header p {
        color: rgba(255,255,255,0.9);
        margin: 0.5rem 0 0 0;
        font-size: 1rem;
    }
    .metric-card {
        background: white;
        padding: 1.2rem;
        border-radius: 12px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.08);
        text-align: center;
        border-top: 4px solid #667eea;
        transition: transform 0.2s;
    }
    .metric-card:hover {
        transform: translateY(-3px);
        box-shadow: 0 4px 20px rgba(0,0,0,0.12);
    }
    .metric-card .label {
        font-size: 0.85rem;
        color: #666;
        margin-bottom: 0.3rem;
    }
    .metric-card .value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #1a1a2e;
    }
    .metric-card .value.positive { color: #2ecc71; }
    .metric-card .value.negative { color: #e74c3c; }
    .recommend-card {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white;
        box-shadow: 0 4px 15px rgba(245, 87, 108, 0.3);
    }
    .recommend-card h3 {
        color: white !important;
        margin: 0 0 0.5rem 0;
    }
    .plan-card {
        background: white;
        padding: 1.2rem;
        border-radius: 12px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.06);
        border: 1px solid #f0f0f0;
        height: 100%;
    }
    .plan-card h4 {
        margin-top: 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #f0f0f0;
    }
    .section-divider {
        margin: 2rem 0;
        border: 0;
        height: 1px;
        background: linear-gradient(to right, transparent, #667eea, transparent);
    }
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
        color: white !important;
        border: none !important;
        padding: 0.6rem 2rem !important;
        font-size: 1.1rem !important;
        font-weight: 600 !important;
        border-radius: 10px !important;
        transition: all 0.3s !important;
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3) !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4) !important;
    }
    .sidebar-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 1rem;
    }
    .calc-detail-box {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        font-family: monospace;
        font-size: 0.85rem;
        border-left: 4px solid #667eea;
        margin: 0.5rem 0;
    }
    .calc-step {
        background: white;
        padding: 0.8rem;
        border-radius: 8px;
        border: 1px solid #e0e0e0;
        margin: 0.5rem 0;
    }
    .calc-step .step-title {
        font-weight: 600;
        color: #667eea;
    }
</style>
"""


def main():
    # 注入自定义CSS
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

    # 页面头部
    st.markdown("""
    <div class="main-header">
        <h1>🤖 校园智能售货机选址决策支持系统</h1>
        <p>基于 NPV（净现值）与 盈亏平衡分析 的确定性决策分析工具 | 智能决策 · 数据驱动</p>
    </div>
    """, unsafe_allow_html=True)

    # ============================================================
    # 侧边栏
    # ============================================================
    with st.sidebar:
        st.markdown("""
        <div class="sidebar-header">
            <h3 style="color:white; margin:0;">⚙️ 决策参数</h3>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("📐 基本参数", expanded=True):
            discount_rate = st.number_input(
                "折现率（%）",
                min_value=0.0, max_value=100.0, value=10.0, step=0.5,
                help="用于计算NPV的折现率"
            ) / 100.0

            budget = st.number_input(
                "预算上限（元）",
                min_value=0.0, value=50000.0, step=1000.0,
                help="可用于投资的最高金额"
            )

            months = st.number_input(
                "运营周期（月）",
                min_value=1, max_value=60, value=12, step=1,
                help="项目运营的总月数"
            )

        st.markdown("<hr style='margin:1rem 0;'>", unsafe_allow_html=True)

        with st.expander("🔑 AI智能分析", expanded=False):
            api_key = st.text_input(
                "OpenAI API密钥",
                type="password",
                help="输入OpenAI API密钥以获取AI智能分析（可选）"
            )
            base_url = st.text_input(
                "API Base URL（可选）",
                placeholder="https://api.openai.com/v1",
                help="用于兼容第三方API服务"
            )

        st.markdown("<hr style='margin:1rem 0;'>", unsafe_allow_html=True)

        # 系统信息
        st.markdown("""
        <div style="background:#f0f2f6; padding:0.8rem; border-radius:8px; font-size:0.8rem; color:#666;">
            <b>📌 系统信息</b><br>
            版本: v2.0<br>
            引擎: NPV + IRR + BEP<br>
            图表引擎: Plotly
        </div>
        """, unsafe_allow_html=True)

    # ============================================================
    # 主区域 - 方案输入
    # ============================================================
    st.markdown("## 📋 备选方案配置")
    st.markdown("请为每个备选位置输入相关参数，系统将自动进行多维度决策分析。")

    col1, col2, col3 = st.columns(3)

    plan_configs = [
        {
            "col": col1, "name": "方案A：宿舍区", "icon": "🏠",
            "defaults": {"inv": 30000, "sales": 1500, "price": 5.0, "var": 2.5, "fixed": 1200.0},
            "color": "#667eea"
        },
        {
            "col": col2, "name": "方案B：教学楼", "icon": "📚",
            "defaults": {"inv": 25000, "sales": 2000, "price": 4.5, "var": 2.0, "fixed": 1000.0},
            "color": "#f093fb"
        },
        {
            "col": col3, "name": "方案C：图书馆", "icon": "📖",
            "defaults": {"inv": 20000, "sales": 1000, "price": 6.0, "var": 3.0, "fixed": 800.0},
            "color": "#4facfe"
        }
    ]

    plans_input = {}

    for cfg in plan_configs:
        with cfg["col"]:
            st.markdown(f"""
            <div class="plan-card">
                <h4>{cfg['icon']} {cfg['name']}</h4>
            </div>
            """, unsafe_allow_html=True)

            d = cfg["defaults"]
            plans_input[cfg["name"]] = {
                "investment": st.number_input(
                    "💰 初始投资（元）", min_value=0, value=d["inv"], step=1000,
                    key=f"{cfg['name']}_inv"
                ),
                "monthly_sales": st.number_input(
                    "📦 月销售量（件）", min_value=0, value=d["sales"], step=50,
                    key=f"{cfg['name']}_sales"
                ),
                "price": st.number_input(
                    "🏷️ 单价（元）", min_value=0.0, value=d["price"], step=0.5,
                    key=f"{cfg['name']}_price"
                ),
                "var_cost": st.number_input(
                    "📊 单位变动成本（元）", min_value=0.0, value=d["var"], step=0.1,
                    key=f"{cfg['name']}_var"
                ),
                "fixed_cost": st.number_input(
                    "🏢 月固定成本（元）", min_value=0.0, value=d["fixed"], step=100.0,
                    key=f"{cfg['name']}_fixed"
                )
            }

    # ============================================================
    # 分析按钮
    # ============================================================
    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)

    col_btn1, col_btn2, col_btn3 = st.columns([1, 2, 1])
    with col_btn2:
        analyze_btn = st.button("🚀 重新分析（修改参数后点击）", type="primary", use_container_width=True)

    # 初始加载时自动执行分析（使用 session_state 确保只执行一次）
    if 'initial_analysis_done' not in st.session_state:
        st.session_state.initial_analysis_done = False

    if not st.session_state.initial_analysis_done:
        st.session_state.initial_analysis_done = True
        with st.spinner("🔄 正在加载初始决策分析..."):
            _run_analysis(plans_input, discount_rate, budget, months, api_key, base_url)
    elif analyze_btn:
        with st.spinner("🔄 正在重新分析计算..."):
            _run_analysis(plans_input, discount_rate, budget, months, api_key, base_url)

    # ============================================================
    # 手动计算验证模块（增强版 - 自动显示）
    # ============================================================
    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)
    st.markdown("## 🧮 手动计算验证")
    st.markdown("""
    本模块提供详细的 NPV 手动计算过程，逐期展示现金流折现计算，帮助理解 NPV 的完整计算逻辑。
    下方已使用一组**可行方案示例**自动展示完整计算过程，您也可以调整参数实时查看变化。
    """)

    # 参数输入区（直接显示，无需展开）
    col_m1, col_m2 = st.columns([1, 1])

    with col_m1:
        st.markdown("**📥 输入参数**")
        st.markdown("💡 *默认使用推荐方案（方案B：教学楼）的参数*")
        m_investment = st.number_input("初始投资（元）", min_value=0, value=25000, step=1000, key="m_inv")
        m_fixed_cost = st.number_input("月固定成本（元）", min_value=0.0, value=1000.0, step=100.0, key="m_fixed")
        m_price = st.number_input("单价（元）", min_value=0.0, value=4.5, step=0.5, key="m_price")
        m_var_cost = st.number_input("单位变动成本（元）", min_value=0.0, value=2.0, step=0.1, key="m_var")
        m_sales = st.number_input("月销售量（件）", min_value=0, value=2000, step=50, key="m_sales")
        m_discount = st.number_input("折现率（%）", min_value=0.0, value=10.0, step=0.5, key="m_discount") / 100.0
        m_months = st.number_input("运营月数", min_value=1, max_value=60, value=12, step=1, key="m_months")

    with col_m2:
        st.markdown("**📤 计算结果**")
        # ---- 基础计算（自动执行，无需按钮） ----
        m_monthly_revenue = m_sales * m_price
        m_monthly_var_total = m_sales * m_var_cost
        m_monthly_profit = calculate_monthly_profit(m_sales, m_price, m_var_cost, m_fixed_cost)
        m_bep = calculate_bep_sales(m_price, m_var_cost, m_fixed_cost)
        m_cf = generate_cash_flows(m_investment, m_sales, m_price, m_var_cost, m_fixed_cost, m_months)
        m_npv = calculate_npv(m_cf, m_discount)
        m_irr = calculate_irr(m_cf)
        m_payback = calculate_payback_period(m_cf)

        # ---- 指标卡片（使用自定义HTML避免截断） ----
        mc1, mc2, mc3, mc4, mc5 = st.columns(5)
        npv_color = "#2ecc71" if m_npv > 0 else "#e74c3c"
        npv_sign = "正" if m_npv > 0 else "负"
        irr_text = f"{m_irr*100:.2f}%" if m_irr >= 0 else "N/A"
        pb_text = f"{m_payback:.1f} 月" if m_payback != float('inf') else "无法回收"
        
        with mc1:
            st.markdown(f"""
            <div style="background:white; padding:0.6rem; border-radius:10px; box-shadow:0 2px 8px rgba(0,0,0,0.06); text-align:center; border-top:3px solid #667eea; overflow:hidden;">
                <div style="font-size:0.75rem; color:#888; margin-bottom:0.2rem;">月利润</div>
                <div style="font-size:1rem; font-weight:700; color:#1a1a2e; overflow:hidden; text-overflow:ellipsis;">{m_monthly_profit:.2f} 元</div>
            </div>
            """, unsafe_allow_html=True)
        with mc2:
            st.markdown(f"""
            <div style="background:white; padding:0.6rem; border-radius:10px; box-shadow:0 2px 8px rgba(0,0,0,0.06); text-align:center; border-top:3px solid #667eea; overflow:hidden;">
                <div style="font-size:0.75rem; color:#888; margin-bottom:0.2rem;">BEP</div>
                <div style="font-size:1rem; font-weight:700; color:#1a1a2e; overflow:hidden; text-overflow:ellipsis;">{m_bep:.0f} 件/月</div>
            </div>
            """, unsafe_allow_html=True)
        with mc3:
            st.markdown(f"""
            <div style="background:white; padding:0.6rem; border-radius:10px; box-shadow:0 2px 8px rgba(0,0,0,0.06); text-align:center; border-top:3px solid {npv_color}; overflow:hidden;">
                <div style="font-size:0.75rem; color:#888; margin-bottom:0.2rem;">NPV</div>
                <div style="font-size:1rem; font-weight:700; color:{npv_color}; overflow:hidden; text-overflow:ellipsis;">{m_npv:.2f} 元</div>
                <div style="font-size:0.65rem; color:#999;">{npv_sign}</div>
            </div>
            """, unsafe_allow_html=True)
        with mc4:
            st.markdown(f"""
            <div style="background:white; padding:0.6rem; border-radius:10px; box-shadow:0 2px 8px rgba(0,0,0,0.06); text-align:center; border-top:3px solid #667eea; overflow:hidden;">
                <div style="font-size:0.75rem; color:#888; margin-bottom:0.2rem;">IRR</div>
                <div style="font-size:1rem; font-weight:700; color:#1a1a2e; overflow:hidden; text-overflow:ellipsis;">{irr_text}</div>
            </div>
            """, unsafe_allow_html=True)
        with mc5:
            st.markdown(f"""
            <div style="background:white; padding:0.6rem; border-radius:10px; box-shadow:0 2px 8px rgba(0,0,0,0.06); text-align:center; border-top:3px solid #667eea; overflow:hidden;">
                <div style="font-size:0.75rem; color:#888; margin-bottom:0.2rem;">回收期</div>
                <div style="font-size:1rem; font-weight:700; color:#1a1a2e; overflow:hidden; text-overflow:ellipsis;">{pb_text}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("---")

        # ---- 详细计算步骤 ----
        st.markdown("### 📝 详细计算过程")

        # 步骤1：月利润计算
        st.markdown("""
        <div class="calc-step">
            <div class="step-title">步骤1：月利润计算</div>
        </div>
        """, unsafe_allow_html=True)

        col_s1, col_s2 = st.columns(2)
        with col_s1:
            st.markdown(f"""
            <div class="calc-detail-box">
                <b>月收入</b> = 月销售量 × 单价<br>
                = {m_sales} × {m_price:.2f}<br>
                = <b>{m_monthly_revenue:.2f} 元</b>
            </div>
            """, unsafe_allow_html=True)
        with col_s2:
            st.markdown(f"""
            <div class="calc-detail-box">
                <b>月变动成本</b> = 月销售量 × 单位变动成本<br>
                = {m_sales} × {m_var_cost:.2f}<br>
                = <b>{m_monthly_var_total:.2f} 元</b>
            </div>
            """, unsafe_allow_html=True)

        st.markdown(f"""
        <div class="calc-detail-box">
            <b>月利润</b> = 月收入 - 月变动成本 - 月固定成本<br>
            = {m_monthly_revenue:.2f} - {m_monthly_var_total:.2f} - {m_fixed_cost:.2f}<br>
            = <b>{m_monthly_profit:.2f} 元</b>
        </div>
        """, unsafe_allow_html=True)

        # 步骤2：盈亏平衡点
        st.markdown("""
        <div class="calc-step">
            <div class="step-title">步骤2：盈亏平衡点计算</div>
        </div>
        """, unsafe_allow_html=True)

        m_contribution_margin = m_price - m_var_cost
        st.markdown(f"""
        <div class="calc-detail-box">
            <b>单位边际贡献</b> = 单价 - 单位变动成本 = {m_price:.2f} - {m_var_cost:.2f} = <b>{m_contribution_margin:.2f} 元</b><br><br>
            <b>盈亏平衡点销售量（BEP）</b> = 月固定成本 ÷ 单位边际贡献<br>
            = {m_fixed_cost:.2f} ÷ {m_contribution_margin:.2f}<br>
            = <b>{m_bep:.0f} 件/月</b><br><br>
            <b>盈亏平衡点销售额</b> = BEP × 单价 = {m_bep:.0f} × {m_price:.2f} = <b>{m_bep * m_price:.2f} 元/月</b><br><br>
            <b>安全边际率</b> = (当前销量 - BEP) ÷ 当前销量 × 100%<br>
            = ({m_sales} - {m_bep:.0f}) ÷ {m_sales} × 100% = <b>{(m_sales - m_bep) / m_sales * 100:.1f}%</b>
        </div>
        """, unsafe_allow_html=True)

        # 步骤3：逐期现金流与NPV计算
        st.markdown("""
        <div class="calc-step">
            <div class="step-title">步骤3：逐期现金流与NPV计算</div>
        </div>
        """, unsafe_allow_html=True)

        # 构建现金流表格
        cf_data = []
        for t in range(m_months + 1):
            cf = m_cf[t]
            if t == 0:
                desc = "初始投资"
            else:
                desc = f"第{t}月运营"

            discount_factor = 1 / ((1 + m_discount) ** t)
            pv = cf * discount_factor

            cf_data.append({
                "期数": f"第{t}期" if t > 0 else "第0期（初始）",
                "说明": desc,
                "现金流（元）": f"{cf:+.2f}",
                "折现因子": f"{discount_factor:.6f}",
                "现值（元）": f"{pv:+.2f}"
            })

        cf_df = pd.DataFrame(cf_data)
        st.dataframe(cf_df, hide_index=True, use_container_width=True)

        # NPV公式展示
        st.markdown("**NPV计算公式：**")
        formula_parts = []
        for t in range(m_months + 1):
            cf = m_cf[t]
            if t == 0:
                formula_parts.append(f"({cf:.2f})")
            else:
                formula_parts.append(f"{cf:.2f}/(1+{m_discount:.2f})^{t}")

        st.markdown(f"""
        <div class="calc-detail-box">
            NPV = {' + '.join(formula_parts)}<br><br>
            <b>NPV = {m_npv:.2f} 元</b>
        </div>
        """, unsafe_allow_html=True)

        # 步骤4：IRR计算
        st.markdown("""
        <div class="calc-step">
            <div class="step-title">步骤4：内部收益率（IRR）</div>
        </div>
        """, unsafe_allow_html=True)

        if m_irr >= 0:
            irr_ok = m_irr > m_discount
            irr_status = "✅" if irr_ok else "❌"
            st.markdown(f"""
            <div class="calc-detail-box">
                IRR 是使 NPV = 0 的折现率，通过迭代求解：<br>
                NPV = Σ(CF_t / (1+IRR)^t) = 0<br><br>
                <b>IRR = {m_irr*100:.2f}%</b><br><br>
                {irr_status} IRR ({m_irr*100:.2f}%) {'>' if irr_ok else '≤'} 折现率 ({m_discount*100:.1f}%)，项目{'可行' if irr_ok else '不可行'}
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="calc-detail-box">
                IRR 无法计算（现金流符号变化不符合要求）
            </div>
            """, unsafe_allow_html=True)

        # 步骤5：投资回收期
        st.markdown("""
        <div class="calc-step">
            <div class="step-title">步骤5：投资回收期</div>
        </div>
        """, unsafe_allow_html=True)

        cumulative_cf = np.cumsum(m_cf)
        payback_data = []
        for t in range(m_months + 1):
            payback_data.append({
                "期数": f"第{t}期" if t > 0 else "第0期（初始）",
                "现金流（元）": f"{m_cf[t]:+.2f}",
                "累计现金流（元）": f"{cumulative_cf[t]:+.2f}"
            })

        payback_df = pd.DataFrame(payback_data)
        st.dataframe(payback_df, hide_index=True, use_container_width=True)

        if m_payback != float('inf'):
            st.markdown(f"""
            <div class="calc-detail-box">
                <b>静态投资回收期 = {m_payback:.2f} 个月</b><br>
                （即累计现金流首次由负转正的时间点）
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="calc-detail-box">
                ❌ 项目在运营期内无法回收初始投资
            </div>
            """, unsafe_allow_html=True)

        # 步骤6：综合判断
        st.markdown("""
        <div class="calc-step">
            <div class="step-title">步骤6：综合决策判断</div>
        </div>
        """, unsafe_allow_html=True)

        checks = []
        checks.append(("NPV > 0", m_npv > 0, f"NPV = {m_npv:.2f} 元"))
        irr_check = m_irr > m_discount if m_irr >= 0 else False
        checks.append(("IRR > 折现率", irr_check, f"IRR = {m_irr*100:.2f}%, 折现率 = {m_discount*100:.1f}%"))
        checks.append(("销量 > 盈亏平衡点", m_sales >= m_bep, f"销量 = {m_sales}件, BEP = {m_bep:.0f}件"))

        for name, passed, detail in checks:
            icon = "✅" if passed else "❌"
            border_color = "#2ecc71" if passed else "#e74c3c"
            st.markdown(f"""
            <div class="calc-detail-box" style="border-left-color: {border_color};">
                {icon} <b>{name}</b>：{detail}
            </div>
            """, unsafe_allow_html=True)

        all_passed = all(c[1] for c in checks)
        if all_passed:
            st.success("✅ **综合判断：项目可行，建议投资！**")
        else:
            st.error("❌ **综合判断：项目不可行，请调整参数或重新考虑。**")

        # ---- 现金流图表 ----
        st.markdown("---")
        st.markdown("**📈 现金流趋势图：**")
        cf_fig = go.Figure()
        bar_colors = ['#e74c3c' if cf < 0 else '#2ecc71' for cf in m_cf]
        cf_fig.add_trace(go.Bar(
            x=list(range(m_months + 1)),
            y=m_cf,
            marker_color=bar_colors,
            text=[f"{cf:.0f}" for cf in m_cf],
            textposition='outside',
            name='现金流'
        ))
        cf_fig.add_trace(go.Scatter(
            x=list(range(m_months + 1)),
            y=np.cumsum(m_cf),
            mode='lines+markers',
            name='累计现金流',
            line=dict(color='#3498db', width=2),
            yaxis='y2'
        ))
        cf_fig.update_layout(
            title="现金流与累计现金流",
            xaxis_title="期数（月）",
            yaxis_title="现金流（元）",
            yaxis2=dict(
                title="累计现金流（元）",
                overlaying='y',
                side='right'
            ),
            height=400,
            hovermode='x unified',
            legend=dict(orientation='h', yanchor='bottom', y=1.02)
        )
        st.plotly_chart(cf_fig, use_container_width=True)

        # ---- 盈亏平衡图 ----
        st.markdown("**📉 盈亏平衡分析图：**")
        max_x = max(m_sales * 1.5, m_bep * 1.5)
        if max_x <= 0:
            max_x = 1000
        sales_range = np.linspace(0, max_x, 100)
        revenue_line = sales_range * m_price
        cost_line = m_fixed_cost + sales_range * m_var_cost

        bep_fig = go.Figure()
        bep_fig.add_trace(go.Scatter(
            x=sales_range, y=revenue_line,
            mode='lines', name='总收入',
            line=dict(color='#2ecc71', width=2)
        ))
        bep_fig.add_trace(go.Scatter(
            x=sales_range, y=cost_line,
            mode='lines', name='总成本',
            line=dict(color='#e74c3c', width=2)
        ))
        # 标注BEP点
        bep_revenue = m_bep * m_price
        bep_fig.add_trace(go.Scatter(
            x=[m_bep], y=[bep_revenue],
            mode='markers+text',
            name=f'BEP ({m_bep:.0f}件, {bep_revenue:.0f}元)',
            marker=dict(color='#f39c12', size=12),
            text=['BEP'],
            textposition='top center'
        ))
        # 标注当前销量
        current_revenue = m_sales * m_price
        bep_fig.add_trace(go.Scatter(
            x=[m_sales], y=[current_revenue],
            mode='markers+text',
            name=f'当前 ({m_sales}件, {current_revenue:.0f}元)',
            marker=dict(color='#3498db', size=12),
            text=['当前'],
            textposition='top center'
        ))
        bep_fig.update_layout(
            title=dict(text="盈亏平衡分析图", y=0.97),
            xaxis_title="销售量（件）",
            yaxis_title="金额（元）",
            height=420,
            hovermode='x unified',
            legend=dict(orientation='h', yanchor='top', y=1.15, xanchor='center', x=0.5),
            margin=dict(t=80, b=30)
        )
        st.plotly_chart(bep_fig, use_container_width=True)


def _run_analysis(plans_input, discount_rate, budget, months, api_key, base_url):
    """执行决策分析"""

    # 1. 评估各方案
    results = []
    for plan_name, params in plans_input.items():
        result = evaluate_plan(
            plan_name=plan_name,
            investment=params["investment"],
            monthly_sales=params["monthly_sales"],
            price=params["price"],
            var_cost=params["var_cost"],
            fixed_cost=params["fixed_cost"],
            discount_rate=discount_rate,
            months=months
        )
        results.append(result)

    # 2. 推荐方案
    recommendation = recommend_plan(results, budget=budget, discount_rate=discount_rate)

    # 3. 显示结果
    _display_results(results, recommendation, budget, discount_rate, months)

    # 4. 多维度图表
    _display_multi_charts(results, discount_rate, months)

    # 5. 敏感性分析
    _display_sensitivity_analysis(results, discount_rate, months)

    # 6. AI分析
    if api_key:
        with st.spinner("🤖 正在生成AI智能分析..."):
            _display_ai_analysis(api_key, results, recommendation, budget, discount_rate, base_url)
    else:
        st.info("💡 如需AI智能分析，请在侧边栏配置OpenAI API密钥。")


def _display_results(results, recommendation, budget, discount_rate, months):
    """显示决策分析结果"""

    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)
    st.markdown("## 📊 决策分析结果")

    # ---- 推荐方案横幅 ----
    if recommendation:
        st.markdown(f"""
        <div class="recommend-card">
            <h3>🏆 推荐方案：{recommendation['plan_name']}</h3>
            <p style="margin:0.5rem 0; opacity:0.9;">
                NPV = {recommendation['npv']:.2f} 元 | IRR = {recommendation['irr']*100:.2f}% |
                回收期 = {recommendation['payback_period']:.1f} 个月
            </p>
            <p style="margin:0; font-size:0.9rem; opacity:0.8;">
                💡 在满足预算约束（≤{budget:.0f}元）、NPV>0、IRR>{discount_rate*100:.1f}%、销售量超过盈亏平衡点的所有方案中，NPV最大
            </p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.warning("⚠️ 当前没有符合条件的推荐方案。请检查参数设置或调整预算/折现率。")

    # ---- 指标卡片 ----
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("**📈 各方案核心指标一览**")

    for r in results:
        cols = st.columns(6)
        npv_class = "positive" if r['npv'] > 0 else "negative"
        npv_border = "#2ecc71" if r['npv'] > 0 else "#e74c3c"

        with cols[0]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="label">{r['plan_name']}</div>
                <div class="value">{r['investment']:.0f}</div>
                <div style="font-size:0.7rem; color:#999;">投资（元）</div>
            </div>
            """, unsafe_allow_html=True)
        with cols[1]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="label">月利润</div>
                <div class="value">{r['monthly_profit']:.0f}</div>
                <div style="font-size:0.7rem; color:#999;">元</div>
            </div>
            """, unsafe_allow_html=True)
        with cols[2]:
            st.markdown(f"""
            <div class="metric-card" style="border-top-color: {npv_border};">
                <div class="label">NPV</div>
                <div class="value {npv_class}">{r['npv']:.0f}</div>
                <div style="font-size:0.7rem; color:#999;">元</div>
            </div>
            """, unsafe_allow_html=True)
        with cols[3]:
            irr_text = f"{r['irr']*100:.1f}%" if r['irr'] >= 0 else "N/A"
            st.markdown(f"""
            <div class="metric-card">
                <div class="label">IRR</div>
                <div class="value">{irr_text}</div>
                <div style="font-size:0.7rem; color:#999;">百分比</div>
            </div>
            """, unsafe_allow_html=True)
        with cols[4]:
            pb_text = f"{r['payback_period']:.1f}" if r['payback_period'] != float('inf') else "∞"
            st.markdown(f"""
            <div class="metric-card">
                <div class="label">回收期</div>
                <div class="value">{pb_text}</div>
                <div style="font-size:0.7rem; color:#999;">月</div>
            </div>
            """, unsafe_allow_html=True)
        with cols[5]:
            bep_status = "✅ 达标" if r['is_bep_reached'] else "❌ 未达标"
            st.markdown(f"""
            <div class="metric-card">
                <div class="label">盈亏平衡</div>
                <div class="value" style="font-size:1rem;">{bep_status}</div>
                <div style="font-size:0.7rem; color:#999;">BEP={r['bep_sales']:.0f}件</div>
            </div>
            """, unsafe_allow_html=True)

    # ---- 详细对比表格 ----
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("**📋 各方案详细对比**")

    table_data = []
    for r in results:
        table_data.append({
            "方案": r['plan_name'],
            "初始投资（元）": f"{r['investment']:.0f}",
            "月销售量（件）": f"{r['monthly_sales']:.0f}",
            "单价（元）": f"{r['price']:.2f}",
            "月固定成本（元）": f"{r['fixed_cost']:.2f}",
            "月利润（元）": f"{r['monthly_profit']:.2f}",
            "年利润（元）": f"{r['annual_profit']:.2f}",
            "NPV（元）": f"{r['npv']:.2f}",
            "IRR": f"{r['irr']*100:.2f}%" if r['irr'] >= 0 else "N/A",
            "回收期（月）": f"{r['payback_period']:.1f}" if r['payback_period'] != float('inf') else "∞",
            "BEP（件/月）": f"{r['bep_sales']:.0f}",
            "BEP达标": "✅" if r['is_bep_reached'] else "❌",
            "NPV>0": "✅" if r['is_npv_positive'] else "❌"
        })

    df = pd.DataFrame(table_data)
    st.dataframe(df, hide_index=True, use_container_width=True)


def _display_multi_charts(results, discount_rate, months):
    """显示多维度图表（高级版）"""
    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)
    st.markdown("## 📈 多维度可视化分析")
    st.markdown("通过多维度图表全面对比各方案的投资价值与风险特征。")

    # 定义各方案颜色
    plan_colors = ['#667eea', '#f093fb', '#4facfe']
    plan_color_map = {r['plan_name']: plan_colors[i] for i, r in enumerate(results)}

    tab1, tab2, tab3, tab4 = st.tabs(["💰 NPV对比", "📊 利润分析", "💵 现金流", "📉 盈亏平衡"])

    # ================================================================
    # Tab1: NPV对比 - 高级柱状图+折线组合
    # ================================================================
    with tab1:
        st.markdown("<div style='margin-top:20px;'></div>", unsafe_allow_html=True)
        plan_names = [r['plan_name'] for r in results]
        npv_values = [r['npv'] for r in results]
        inv_values = [r['investment'] for r in results]
        colors = ['#2ecc71' if v > 0 else '#e74c3c' for v in npv_values]

        fig_npv = make_subplots(specs=[[{"secondary_y": True}]])

        # 柱状图 - NPV
        fig_npv.add_trace(go.Bar(
            x=plan_names, y=npv_values,
            marker_color=colors,
            marker_line=dict(color='rgba(0,0,0,0.2)', width=1),
            text=[f"{v:+.0f} 元" for v in npv_values],
            textposition='outside',
            textfont=dict(size=13, color='#333'),
            name='NPV',
            hovertemplate='<b>%{x}</b><br>NPV: %{y:+,.0f} 元<extra></extra>'
        ), secondary_y=False)

        # 折线图 - 投资额
        fig_npv.add_trace(go.Scatter(
            x=plan_names, y=inv_values,
            mode='lines+markers',
            marker=dict(size=10, color='#f39c12', symbol='diamond'),
            line=dict(color='#f39c12', width=2, dash='dot'),
            name='初始投资',
            yaxis='y2',
            hovertemplate='<b>%{x}</b><br>投资: %{y:,.0f} 元<extra></extra>'
        ), secondary_y=True)

        fig_npv.add_hline(y=0, line_dash="dash", line_color="rgba(231,76,60,0.5)", line_width=1.5)
        fig_npv.update_layout(
            font=dict(family="Microsoft YaHei, SimHei, Arial"),
            title=dict(
                text="<b>各方案NPV与投资额对比</b>",
                font=dict(size=18),
                x=0.5
            ),
            xaxis=dict(title="", tickfont=dict(size=14)),
            yaxis=dict(title="NPV（元）", tickfont=dict(size=12)),
            yaxis2=dict(title="投资额（元）", tickfont=dict(size=12), overlaying='y', side='right'),
            height=450,
            hovermode='x unified',
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
            plot_bgcolor='rgba(240,242,246,0.3)',
            paper_bgcolor='white',
            margin=dict(l=60, r=60, t=60, b=40)
        )
        st.plotly_chart(fig_npv, use_container_width=True)

    # ================================================================
    # Tab2: 利润分析 - 雷达图+柱状图组合
    # ================================================================
    with tab2:
        # 上半部分：雷达图展示多维度指标
        st.markdown("**📊 方案综合能力雷达图**")
        categories = ['月利润', 'NPV', 'IRR', '安全边际率', '投资回报率']

        fig_radar = go.Figure()
        for r in results:
            # 归一化处理（安全处理空序列）
            profit_vals = [res['monthly_profit'] for res in results]
            npv_vals = [abs(res['npv']) for res in results]
            irr_vals = [res['irr'] for res in results if res['irr'] >= 0]
            margin_vals = [(res['monthly_sales'] - res['bep_sales']) / res['monthly_sales'] * 100 for res in results if res['monthly_sales'] > 0]
            return_vals = [res['total_return_rate'] for res in results]

            max_profit = max(profit_vals) if profit_vals else 1
            max_npv = max(npv_vals) if npv_vals else 1
            max_irr = max(irr_vals) if irr_vals else 0.01
            max_margin = max(margin_vals) if margin_vals else 1
            max_return = max(return_vals) if return_vals else 1

            values = [
                max(0, r['monthly_profit'] / max_profit * 100),
                max(0, r['npv'] / max_npv * 100),
                max(0, r['irr'] / max_irr * 100) if r['irr'] >= 0 else 0,
                max(0, (r['monthly_sales'] - r['bep_sales']) / r['monthly_sales'] * 100 / max_margin * 100) if r['monthly_sales'] > 0 else 0,
                max(0, r['total_return_rate'] / max_return * 100)
            ]
            values.append(values[0])  # 闭合

            fig_radar.add_trace(go.Scatterpolar(
                r=values,
                theta=categories + [categories[0]],
                fill='toself',
                name=r['plan_name'],
                line=dict(color=plan_color_map[r['plan_name']], width=2),
                opacity=0.7,
                hovertemplate='<b>%{theta}</b>: %{r:.1f}分<extra>%{legendtext}</extra>'
            ))

        fig_radar.update_layout(
            font=dict(family="Microsoft YaHei, SimHei, Arial"),
            polar=dict(
                radialaxis=dict(visible=True, range=[0, 100], tickfont=dict(size=10)),
                angularaxis=dict(tickfont=dict(size=12))
            ),
            title=dict(text="<b>方案综合能力评分</b>", font=dict(size=16), x=0.5),
            height=450,
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
            margin=dict(t=60, b=20)
        )
        st.plotly_chart(fig_radar, use_container_width=True)

        # 下半部分：月利润与年利润对比柱状图
        st.markdown("**📊 月利润与年利润对比**")
        fig_profit_bar = go.Figure()
        x_labels = [r['plan_name'] for r in results]
        fig_profit_bar.add_trace(go.Bar(
            x=x_labels, y=[r['monthly_profit'] for r in results],
            name='月利润',
            marker_color=[plan_color_map[r['plan_name']] for r in results],
            marker_line=dict(width=1, color='rgba(0,0,0,0.2)'),
            text=[f"{r['monthly_profit']:.0f}" for r in results],
            textposition='inside',
            textfont=dict(color='white', size=13),
            hovertemplate='<b>%{x}</b><br>月利润: %{y:,.0f} 元<extra></extra>'
        ))
        fig_profit_bar.add_trace(go.Bar(
            x=x_labels, y=[r['annual_profit'] for r in results],
            name='年利润',
            marker_color=[plan_color_map[r['plan_name']] for r in results],
            marker_line=dict(width=1, color='rgba(0,0,0,0.2)'),
            opacity=0.6,
            text=[f"{r['annual_profit']:.0f}" for r in results],
            textposition='outside',
            textfont=dict(size=12),
            hovertemplate='<b>%{x}</b><br>年利润: %{y:,.0f} 元<extra></extra>'
        ))
        fig_profit_bar.update_layout(
            font=dict(family="Microsoft YaHei, SimHei, Arial"),
            barmode='group',
            title=dict(text="<b>月利润 vs 年利润</b>", font=dict(size=16), x=0.5),
            xaxis=dict(title="", tickfont=dict(size=13)),
            yaxis=dict(title="利润（元）", tickfont=dict(size=12)),
            height=400,
            hovermode='x unified',
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
            plot_bgcolor='rgba(240,242,246,0.3)',
            paper_bgcolor='white',
            margin=dict(t=60, b=40)
        )
        st.plotly_chart(fig_profit_bar, use_container_width=True)

    # ================================================================
    # Tab3: 现金流 - 面积图+瀑布图
    # ================================================================
    with tab3:
        # 上半部分：累计现金流面积图
        st.markdown("**💵 累计现金流趋势（面积图）**")
        fig_cf_area = go.Figure()
        for r in results:
            cf = generate_cash_flows(
                r['investment'], r['monthly_sales'],
                r['price'], r['var_cost'], r['fixed_cost'], months
            )
            cum_cf = np.cumsum(cf)
            fig_cf_area.add_trace(go.Scatter(
                x=list(range(months + 1)),
                y=cum_cf,
                mode='lines',
                name=r['plan_name'],
                line=dict(color=plan_color_map[r['plan_name']], width=3),
                fill='tonexty',
                fillcolor=f'rgba({int(plan_color_map[r["plan_name"]][1:3], 16)},{int(plan_color_map[r["plan_name"]][3:5], 16)},{int(plan_color_map[r["plan_name"]][5:7], 16)},0.15)',
                hovertemplate='<b>%{x}期</b><br>%{legendtext}: %{y:+,.0f} 元<extra></extra>'
            ))

        fig_cf_area.add_hline(y=0, line_dash="dash", line_color="rgba(231,76,60,0.4)", line_width=1)
        fig_cf_area.update_layout(
            font=dict(family="Microsoft YaHei, SimHei, Arial"),
            title=dict(text="<b>各方案累计现金流走势</b>", font=dict(size=16), x=0.5),
            xaxis=dict(title="运营期数（月）", tickfont=dict(size=12), dtick=1),
            yaxis=dict(title="累计现金流（元）", tickfont=dict(size=12)),
            height=400,
            hovermode='x unified',
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='center', x=0.5),
            plot_bgcolor='rgba(240,242,246,0.3)',
            paper_bgcolor='white',
            margin=dict(t=60, b=40)
        )
        st.plotly_chart(fig_cf_area, use_container_width=True)

        # 下半部分：投资回收期对比柱状图
        st.markdown("**⏱ 投资回收期对比**")
        fig_payback = go.Figure()
        for r in results:
            pb = r['payback_period']
            pb_display = pb if pb != float('inf') else months * 1.2
            color = '#2ecc71' if pb <= months else '#e74c3c'
            fig_payback.add_trace(go.Bar(
                x=[r['plan_name']],
                y=[pb_display],
                marker_color=color,
                marker_line=dict(width=1, color='rgba(0,0,0,0.2)'),
                text=[f"{pb:.1f}月" if pb != float('inf') else "无法回收"],
                textposition='outside',
                textfont=dict(size=14, color='#333'),
                width=0.4,
                name=r['plan_name'],
                hovertemplate='<b>%{x}</b><br>回收期: %{text}<extra></extra>'
            ))

        fig_payback.add_hline(y=months, line_dash="dash", line_color="#f39c12", line_width=2,
                              annotation_text=f"运营期({months}月)", annotation_position="top left")
        fig_payback.update_layout(
            font=dict(family="Microsoft YaHei, SimHei, Arial"),
            title=dict(text="<b>静态投资回收期</b>", font=dict(size=16), x=0.5),
            xaxis=dict(title="", tickfont=dict(size=13)),
            yaxis=dict(title="回收期（月）", tickfont=dict(size=12), range=[0, max(months * 1.3, 5)]),
            height=380,
            hovermode='x unified',
            showlegend=False,
            plot_bgcolor='rgba(240,242,246,0.3)',
            paper_bgcolor='white',
            margin=dict(t=60, b=40)
        )
        st.plotly_chart(fig_payback, use_container_width=True)

    # ================================================================
    # Tab4: 盈亏平衡 - 组合分析图
    # ================================================================
    with tab4:
        # 上半部分：各方案的盈亏平衡分析图（收入vs成本）
        st.markdown("**📉 盈亏平衡分析（收入-成本交叉图）**")
        fig_bep_combined = go.Figure()

        # 为每个方案绘制收入线和成本线
        for r in results:
            color = plan_color_map[r['plan_name']]
            max_sales = max(r['monthly_sales'] * 1.8, r['bep_sales'] * 1.8)
            if max_sales <= 0:
                max_sales = 1000
            sales_x = np.linspace(0, max_sales, 50)
            revenue_y = sales_x * r['price']
            cost_y = r['fixed_cost'] + sales_x * r['var_cost']

            # 收入线（实线）
            fig_bep_combined.add_trace(go.Scatter(
                x=sales_x, y=revenue_y,
                mode='lines',
                name=f"{r['plan_name']}-收入",
                line=dict(color=color, width=2.5, dash='solid'),
                legendgroup=r['plan_name'],
                hovertemplate=f"<b>{r['plan_name']}</b><br>销量: %{{x:.0f}}件<br>收入: %{{y:,.0f}}元<extra></extra>"
            ))
            # 成本线（虚线）
            fig_bep_combined.add_trace(go.Scatter(
                x=sales_x, y=cost_y,
                mode='lines',
                name=f"{r['plan_name']}-成本",
                line=dict(color=color, width=2.5, dash='dash'),
                legendgroup=r['plan_name'],
                hovertemplate=f"<b>{r['plan_name']}</b><br>销量: %{{x:.0f}}件<br>成本: %{{y:,.0f}}元<extra></extra>"
            ))
            # BEP标注点
            bep_rev = r['bep_sales'] * r['price']
            fig_bep_combined.add_trace(go.Scatter(
                x=[r['bep_sales']], y=[bep_rev],
                mode='markers',
                name=f"{r['plan_name']}-BEP",
                marker=dict(color=color, size=10, symbol='star', line=dict(width=1, color='white')),
                legendgroup=r['plan_name'],
                showlegend=False,
                hovertemplate=f"<b>{r['plan_name']}</b><br>BEP: %{{x:.0f}}件<br>销售额: %{{y:,.0f}}元<extra></extra>"
            ))

        fig_bep_combined.update_layout(
            font=dict(family="Microsoft YaHei, SimHei, Arial"),
            title=dict(text="<b>各方案盈亏平衡分析</b>（实线=收入, 虚线=成本, ★=BEP）", font=dict(size=14), y=0.96),
            xaxis=dict(title="销售量（件）", tickfont=dict(size=12)),
            yaxis=dict(title="金额（元）", tickfont=dict(size=12)),
            height=480,
            hovermode='x unified',
            legend=dict(orientation='h', yanchor='top', y=1.2, xanchor='center', x=0.5, font=dict(size=9)),
            plot_bgcolor='rgba(240,242,246,0.3)',
            paper_bgcolor='white',
            margin=dict(t=100, b=40)
        )
        st.plotly_chart(fig_bep_combined, use_container_width=True)

        # 下半部分：安全边际率对比
        st.markdown("**🛡️ 安全边际率对比**")
        fig_margin = go.Figure()
        for r in results:
            if r['monthly_sales'] > 0:
                margin_rate = (r['monthly_sales'] - r['bep_sales']) / r['monthly_sales'] * 100
                margin_rate = max(-50, min(100, margin_rate))  # 限制范围
                color = '#2ecc71' if margin_rate > 20 else ('#f39c12' if margin_rate > 0 else '#e74c3c')
            else:
                margin_rate = 0
                color = '#e74c3c'

            fig_margin.add_trace(go.Bar(
                x=[r['plan_name']],
                y=[margin_rate],
                marker_color=color,
                marker_line=dict(width=1, color='rgba(0,0,0,0.2)'),
                text=[f"{margin_rate:.1f}%"],
                textposition='outside',
                textfont=dict(size=14, color='#333'),
                width=0.4,
                name=r['plan_name'],
                hovertemplate='<b>%{x}</b><br>安全边际率: %{y:.1f}%<extra></extra>'
            ))

        fig_margin.add_hline(y=20, line_dash="dash", line_color="#2ecc71", line_width=1.5,
                             annotation_text="安全线(20%)", annotation_position="top left")
        fig_margin.add_hline(y=0, line_dash="dash", line_color="#e74c3c", line_width=1)
        fig_margin.update_layout(
            font=dict(family="Microsoft YaHei, SimHei, Arial"),
            title=dict(text="<b>安全边际率</b>（>20%安全, 0~20%警戒, <0%危险）", font=dict(size=15), x=0.5),
            xaxis=dict(title="", tickfont=dict(size=13)),
            yaxis=dict(title="安全边际率（%）", tickfont=dict(size=12), ticksuffix="%"),
            height=380,
            hovermode='x unified',
            showlegend=False,
            plot_bgcolor='rgba(240,242,246,0.3)',
            paper_bgcolor='white',
            margin=dict(t=60, b=40)
        )
        st.plotly_chart(fig_margin, use_container_width=True)


def _display_sensitivity_analysis(results, discount_rate, months):
    """显示敏感性分析"""
    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)
    st.markdown("## 🔄 敏感性分析")
    st.markdown("分析销售量变化对各方案NPV的影响程度，帮助评估项目风险。")

    fig_sa = go.Figure()
    for r in results:
        sa_result = sensitivity_analysis(
            r['plan_name'], r['investment'],
            r['monthly_sales'], r['price'],
            r['var_cost'], r['fixed_cost'],
            discount_rate, months
        )
        fig_sa.add_trace(go.Scatter(
            x=sa_result['ratios'],
            y=sa_result['npvs'],
            mode='lines+markers',
            name=r['plan_name'],
            line=dict(width=2)
        ))

    fig_sa.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)
    fig_sa.update_layout(
        font=dict(family="Microsoft YaHei, SimHei, Arial"),
        title="销售量变化对NPV的敏感性分析",
        xaxis_title="销售量比例（1.0 = 基准值）",
        yaxis_title="NPV（元）",
        height=450,
        hovermode='x unified'
    )
    st.plotly_chart(fig_sa, use_container_width=True)

    # 敏感性分析表格
    st.markdown("**📊 敏感性分析数据表**")
    sa_data = []
    for r in results:
        sa_result = sensitivity_analysis(
            r['plan_name'], r['investment'],
            r['monthly_sales'], r['price'],
            r['var_cost'], r['fixed_cost'],
            discount_rate, months
        )
        for i, ratio in enumerate(sa_result['ratios']):
            sa_data.append({
                "方案": r['plan_name'],
                "销售量比例": f"{ratio*100:.0f}%",
                "销售量（件）": f"{sa_result['sales_values'][i]:.0f}",
                "NPV（元）": f"{sa_result['npvs'][i]:.2f}",
                "月利润（元）": f"{sa_result['profits'][i]:.2f}"
            })

    sa_df = pd.DataFrame(sa_data)
    st.dataframe(sa_df, hide_index=True, use_container_width=True)


def _display_ai_analysis(api_key, results, recommendation, budget, discount_rate, base_url):
    """显示AI智能分析"""
    st.markdown("<hr class='section-divider'>", unsafe_allow_html=True)
    st.markdown("## 🤖 AI智能分析")

    explanation = generate_ai_explanation(
        api_key=api_key,
        results=results,
        recommendation=recommendation,
        budget=budget,
        discount_rate=discount_rate,
        base_url=base_url
    )

    st.markdown("""
    <div style="background:white; padding:1.5rem; border-radius:12px; box-shadow:0 2px 10px rgba(0,0,0,0.06);">
    """, unsafe_allow_html=True)
    st.markdown(explanation)
    st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()
