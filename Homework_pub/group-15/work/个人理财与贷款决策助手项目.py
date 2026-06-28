import streamlit as st
import pandas as pd
import plotly.express as px
import numpy as np

# ===================== 存款模块（含现值、终值、动态利率） =====================
def calculate_lump_sum_fv(principal, annual_rate, years):
    if years <= 0:
        return 0
    return principal * (1 + annual_rate) ** years

def calculate_annuity_fv(annual_payment, annual_rate, years):
    if years <= 0:
        return 0
    if annual_rate == 0:
        return annual_payment * years
    return annual_payment * ((1 + annual_rate) ** years - 1) / annual_rate

def calculate_pv(future_value, rate, years):
    if years <= 0:
        return future_value
    return future_value / (1 + rate) ** years

def calculate_with_dynamic_rates(principal, annual_payment, rates):
    fv = principal
    annual_fv = [fv]
    for rate in rates:
        fv = fv * (1 + rate) + annual_payment
        annual_fv.append(fv)
    return fv, annual_fv

# ===================== 贷款模块（等额本息/本金、通胀调整） =====================
def calc_equal_principal_interest(principal, annual_rate, years):
    month_rate = annual_rate / 12
    months = years * 12
    if month_rate == 0:
        monthly = principal / months
    else:
        monthly = principal * month_rate * (1 + month_rate) ** months / ((1 + month_rate) ** months - 1)
    total_interest = monthly * months - principal
    return round(monthly, 2), round(total_interest, 2)

def calc_equal_principal(principal, annual_rate, years):
    months = years * 12
    month_principal = principal / months
    month_rate = annual_rate / 12
    first_month = month_principal + principal * month_rate
    total_interest = month_rate * principal * (months + 1) / 2
    return round(first_month, 2), round(total_interest, 2)

def calc_real_value(future_value, inflation_rate, years):
    if years <= 0 or inflation_rate == 0:
        return future_value
    return future_value / ((1 + inflation_rate) ** years)

# ===================== 主界面（单页双列布局） =====================
st.set_page_config(page_title="个人理财与贷款决策助手", layout="wide")
st.title("💰 个人理财与贷款决策助手")
st.markdown("---")

# 左右两列布局
col_deposit, col_loan = st.columns(2)

# ------------------- 左列：存款方案计算 -------------------
with col_deposit:
    st.subheader("💵 存款收益计算")
    st.markdown("---")

    # 输入参数
    principal = st.number_input("一次性存款本金（元）", 0, 10000000, 100000, key="deposit_p")
    annual_pay = st.number_input("每年定存金额（元）", 0, 10000000, 10000, key="deposit_a")
    years = st.slider("存款年限（年）", 1, 50, 10, key="deposit_y")
    fix_rate_pct = st.number_input("固定年利率（%）", 0.0, 20.0, 3.0, key="deposit_r")
    fix_rate = fix_rate_pct / 100

    # 拓展：动态利率
    st.markdown("#### 🧩 拓展：自定义每年利率")
    use_dynamic = st.checkbox("启用动态利率模式", key="dyn_rate")
    dynamic_rates = []
    if use_dynamic:
        default_text = ", ".join([str(fix_rate_pct)] * years)
        rate_input = st.text_input(f"输入{years}个年利率（%），逗号分隔", default_text, key="dyn_input")
        try:
            rate_list = rate_input.split(",")
            rate_list = [r.strip() for r in rate_list]
            dynamic_rates = [float(r) / 100 for r in rate_list]
            if len(dynamic_rates) != years:
                st.warning(f"利率数量需等于存款年限({years})，将使用固定利率")
                use_dynamic = False
        except:
            st.warning("格式错误，将使用固定利率")
            use_dynamic = False

    st.markdown("---")

    # 核心计算
    lump_fv = calculate_lump_sum_fv(principal, fix_rate, years)
    annu_fv = calculate_annuity_fv(annual_pay, fix_rate, years)
    pv_lump = calculate_pv(lump_fv, fix_rate, years)
    pv_annu = calculate_pv(annu_fv, fix_rate, years)
    diff = annu_fv - lump_fv
    rec = "年金存款" if diff > 0 else "一次性存款"

    # 结果卡片
    st.metric("推荐方案", rec)
    st.caption(f"终值差额：{abs(diff):,.2f} 元")

    # 图表1：终值随年限变化折线图
    year_list = list(range(years + 1))
    lump_list = [calculate_lump_sum_fv(principal, fix_rate, y) for y in year_list]
    annu_list = [calculate_annuity_fv(annual_pay, fix_rate, y) for y in year_list]
    df_line = pd.DataFrame({
        "年份": year_list,
        "一次性存款终值": lump_list,
        "年金存款终值": annu_list
    })
    fig_line = px.line(df_line, x="年份", y=["一次性存款终值", "年金存款终值"],
                       title="存款终值随年限变化趋势", markers=True,
                       color_discrete_map={"一次性存款终值":"#1f77b4","年金存款终值":"#aec7e8"})
    st.plotly_chart(fig_line, use_container_width=True, height=300)

    # 图表2：方案对比柱状图
    df_bar = pd.DataFrame({
        "方案": ["一次性存款", "年金存款"],
        "期末终值": [lump_fv, annu_fv]
    })
    fig_bar = px.bar(df_bar, x="方案", y="期末终值", color="方案",
                     title="两种存款方案最终收益对比", text_auto=".2s")
    st.plotly_chart(fig_bar, use_container_width=True, height=300)

    # 动态利率结果
    if use_dynamic and len(dynamic_rates) == years:
        st.markdown("---")
        dyn_final, dyn_list = calculate_with_dynamic_rates(principal, annual_pay, dynamic_rates)
        st.success(f"✅ 动态利率最终终值：{dyn_final:,.2f} 元")
        df_dyn = pd.DataFrame({"年份": list(range(len(dyn_list))), "动态利率终值": dyn_list})
        fig_dyn = px.line(df_dyn, x="年份", y="动态利率终值", markers=True, color_discrete_sequence=["#2ca02c"])
        st.plotly_chart(fig_dyn, use_container_width=True, height=250)

# ------------------- 右列：贷款还款计算 -------------------
with col_loan:
    st.subheader("🏠 贷款还款计算")
    st.markdown("---")

    # 输入参数
    loan_p = st.number_input("贷款本金（元）", 1000, 10000000, 500000, key="loan_p")
    loan_years = st.slider("贷款年限（年）", 1, 30, 20, key="loan_y")
    loan_rate_pct = st.number_input("贷款年利率（%）", 0.1, 20.0, 4.2, key="loan_r")
    loan_rate = loan_rate_pct / 100
    inflation_pct = st.number_input("通胀率（%）", 0.0, 10.0, 2.0, key="inf_r")
    inflation_rate = inflation_pct / 100

    st.markdown("---")

    # 核心计算
    months = loan_years * 12
    eq_month, eq_int = calc_equal_principal_interest(loan_p, loan_rate, loan_years)
    eq_total = eq_month * months
    eq_real = calc_real_value(eq_total, inflation_rate, loan_years)

    cap_first, cap_int = calc_equal_principal(loan_p, loan_rate, loan_years)
    cap_total = loan_p + cap_int
    cap_real = calc_real_value(cap_total, inflation_rate, loan_years)

    # 结果卡片
    st.metric("推荐方案", "等额本金" if cap_int < eq_int else "等额本息")
    st.caption(f"利息差额：{abs(eq_int - cap_int):,.2f} 元")

    # 图表1：每月还款额对比折线图
    month_list = list(range(1, months + 1))
    eq_month_list = [eq_month] * months
    cap_month_list = []
    m_principal = loan_p / months
    m_rate = loan_rate / 12
    remain = loan_p
    for _ in month_list:
        cap_month_list.append(round(m_principal + remain * m_rate, 2))
        remain -= m_principal

    df_pay = pd.DataFrame({
        "月份": month_list,
        "等额本息月供": eq_month_list,
        "等额本金月供": cap_month_list
    })
    fig_pay = px.line(df_pay, x="月份", y=["等额本息月供", "等额本金月供"],
                      title="每月还款额变化对比", markers=True,
                      color_discrete_map={"等额本息月供":"#ff7f0e","等额本金月供":"#ffbb78"})
    st.plotly_chart(fig_pay, use_container_width=True, height=300)

    # 图表2：总利息对比柱状图
    df_int = pd.DataFrame({
        "方式": ["等额本息", "等额本金"],
        "总利息": [eq_int, cap_int]
    })
    fig_int = px.bar(df_int, x="方式", y="总利息", color="方式",
                     title="两种还款方式总利息对比", text_auto=".2s")
    st.plotly_chart(fig_int, use_container_width=True, height=300)

    # 通胀调整结果
    st.markdown("---")
    st.info(f"""
    **通胀调整后实际购买力**
    - 等额本息：{eq_real:,.2f} 元
    - 等额本金：{cap_real:,.2f} 元
    """)

# 底部说明
st.markdown("---")
st.caption("注：本工具仅为计算参考，不构成任何投资或借贷建议。")