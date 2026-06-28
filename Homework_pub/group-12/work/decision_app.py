import streamlit as st
import pandas as pd
import numpy_financial as npf

# ==========================================
# 1. 页面基本设置
# ==========================================
st.set_page_config(page_title="物流设备更新决策系统 V2", layout="wide")

st.title("📦 物流仓储数字化设备更新决策系统 (V2)")
st.markdown("### 基于增量现金流与系统韧性的动态决策模型")
st.info(
    "💡 **理论拓展**：本模型不仅计算显性成本节约，还引入了**数字经济**赋能视角。针对物流供应链，我们将老旧设备的动态劣化成本，以及新设备应对外部冲击的系统韧性（可参考压力-状态-响应 PSR 框架）量化为了具体的财务指标。")

# ==========================================
# 2. 侧边栏：用户输入模块
# ==========================================
st.sidebar.header("⚙️ 请输入评估参数")

st.sidebar.subheader("💰 初始投资")
new_invest = st.sidebar.number_input("新设备初始投资额 (万元)", min_value=0.0, value=700.0, step=10.0)
old_salvage = st.sidebar.number_input("旧设备目前可变现残值 (万元)", min_value=0.0, value=50.0, step=5.0)

st.sidebar.subheader("📉 动态运营成本与收益")
base_annual_savings = st.sidebar.number_input("基准年节约运行成本 (万元)", min_value=0.0, value=120.0, step=5.0)
maintenance_growth_rate = st.sidebar.number_input("旧设备维护成本逐年递增率 (%)", min_value=0.0, value=10.0,
                                                  step=1.0) / 100.0
digital_resilience_benefit = st.sidebar.number_input("数字化赋能年度隐性收益 (万元)", min_value=0.0, value=20.0,
                                                     step=5.0, help="代表降低货损、提高系统抗风险能力的量化价值")

st.sidebar.subheader("⏱️ 评估基准")
discount_rate = st.sidebar.number_input("企业基准折现率 (%)", min_value=0.0, value=10.0, step=1.0) / 100.0
years = int(st.sidebar.number_input("项目评估年限 (年)", min_value=1, value=5, step=1))

# ==========================================
# 3. 后台计算模块：构建动态增量现金流
# ==========================================
cf_0 = old_salvage - new_invest

cash_flows = [cf_0]
discounted_cfs = [cf_0]
cumulative_dcf = [cf_0]

for t in range(1, years + 1):
    current_savings = base_annual_savings * ((1 + maintenance_growth_rate) ** (t - 1))

    cf_t = current_savings + digital_resilience_benefit
    cash_flows.append(cf_t)

    dcf_t = cf_t / ((1 + discount_rate) ** t)
    discounted_cfs.append(dcf_t)

    cumulative_dcf.append(cumulative_dcf[-1] + dcf_t)

# ==========================================
# 4. 主界面：图表展示与核心指标计算
# ==========================================
st.subheader("📊 1. 动态现金流与投资回收趋势")

chart_df = pd.DataFrame({
    "年份": [f"第{i}年" for i in range(1, years + 1)],
    "单年折现现金流入 (万元)": discounted_cfs[1:],
    "累计折现现金流 (万元)": cumulative_dcf[1:]
}).set_index("年份")

st.line_chart(chart_df)

st.subheader("🧮 2. 核心指标计算")

delta_npv = npf.npv(discount_rate, cash_flows)

try:
    delta_irr = npf.irr(cash_flows)
    irr_display = f"{delta_irr * 100:.2f}%"
    irr_valid = True
except:
    irr_display = "无法计算"
    irr_valid = False

payback_period = None
for t in range(1, years + 1):
    if cumulative_dcf[t] >= 0:
        payback_period = (t - 1) + abs(cumulative_dcf[t - 1]) / discounted_cfs[t]
        break

if payback_period is not None:
    payback_display = f"{payback_period:.2f} 年"
else:
    payback_display = "评估期内未收回投资"

col1, col2, col3 = st.columns(3)
with col1:
    st.metric(label="差额净现值 (ΔNPV)", value=f"{delta_npv:.2f} 万元")
with col2:
    st.metric(label="差额内部收益率 (ΔIRR)", value=irr_display)
with col3:
    st.metric(label="动态投资回收期", value=payback_display)

# ==========================================
# 5. 推荐模块与解释
# ==========================================
st.subheader("💡 3. 最终决策建议")

if delta_npv > 0 and (irr_valid and delta_irr > discount_rate):
    st.success(f"""
    **✅ 建议：立即启动数字化设备更新！**

    **决策解释：**
    1. **价值创造**：考虑了货币时间价值后，该项目的差额净现值 (ΔNPV) 达到 **{delta_npv:.2f} 万元**。
    2. **超额回报**：差额内部收益率 ({irr_display}) 跑赢了企业的基准折现率 ({discount_rate * 100:.0f}%)。
    3. **风险覆盖**：考虑到旧设备逐年 {maintenance_growth_rate * 100:.0f}% 递增的维护成本，以及每年 {digital_resilience_benefit} 万元的韧性收益，系统预计在 **{payback_display}** 即可完全收回初始增量投资。拖延更新将导致隐性成本持续放大。
    """)
else:
    st.warning(f"""
    **⏸️ 建议：暂缓更新，继续观望或寻找更低成本的替代方案。**

    **决策解释：**
    即使计入了数字化带来的系统韧性收益和老旧设备的动态维护成本，项目的差额净现值 (ΔNPV) 依然为负数 ({delta_npv:.2f} 万元)。这意味着当前的增量投资过于庞大，在 {years} 年内**{payback_display}**，不具备财务可行性。建议重新评估新设备的采购议价，或延长现有设备使用周期。
    """)