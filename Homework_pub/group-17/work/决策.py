import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# ========== 解决 matplotlib 中文乱码 ==========
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'Arial Unicode MS']  # Windows/Mac 通用
plt.rcParams['axes.unicode_minus'] = False   # 解决负号显示问题
# ============================================

# 页面配置
st.set_page_config(page_title="设备更新决策工具", layout="wide")
st.title("📊 设备更新决策支持工具")
st.markdown("比较：**不维护旧设备** / **维护旧设备后使用** / **立即更新设备**")

# ------------------------------
# 侧边栏：参数输入（全部使用浮点数初始值，避免类型警告）
# ------------------------------
st.sidebar.header("📌 基本参数")
T = st.sidebar.number_input("项目寿命 T (年)", min_value=1, max_value=20, value=3, step=1)  # 整数，无 format
r = st.sidebar.number_input("折现率 r (%)", min_value=0.0, max_value=50.0, value=10.0, step=0.5) / 100.0

st.sidebar.header("🏭 旧设备相关")
L_old = st.sidebar.number_input("旧设备剩余寿命 (年)", min_value=0, value=5, step=1)
L_maint = st.sidebar.number_input("维护后旧设备可使用寿命 (年)", min_value=0, value=5, step=1)
S_old_0 = st.sidebar.number_input("旧设备当前残值 (万元)", value=20.0)
S_old_T = st.sidebar.number_input("不维护旧设备期末残值 (万元)", value=2.0)
S_old_T_maint = st.sidebar.number_input("维护后旧设备期末残值 (万元)", value=5.0)

st.sidebar.header("🆕 新设备相关")
I_new = st.sidebar.number_input("新设备购置成本 (万元)", value=80.0)
S_new_T = st.sidebar.number_input("新设备期末残值 (万元)", value=30.0)

st.sidebar.header("🔧 维护成本")
M_0 = st.sidebar.number_input("当前一次性维护成本 (万元)", value=10.0)
M_1 = st.sidebar.number_input("第1年维护成本 (万元)", value=6.0)
g_M = st.sidebar.number_input("维护成本年增长率 (%)", value=20.0) / 100.0

# 运行成本输入（动态生成，默认值使用浮点数）
st.sidebar.header("⚙️ 年运行成本 (逐年)")
st.sidebar.markdown("**方案A：不维护旧设备**")
C_old = []
for t in range(1, T+1):
    default = [35.0, 40.0, 46.0][t-1] if t <= 3 else 0.0
    val = st.sidebar.number_input(f"  第{t}年", value=default, key=f"C_old_{t}", format="%.2f")
    C_old.append(val)

st.sidebar.markdown("**方案B：维护后旧设备**")
C_old_maint = []
for t in range(1, T+1):
    default = [30.0, 32.0, 34.0][t-1] if t <= 3 else 0.0
    val = st.sidebar.number_input(f"  第{t}年", value=default, key=f"C_maint_{t}", format="%.2f")
    C_old_maint.append(val)

st.sidebar.markdown("**方案C：新设备**")
C_new = []
for t in range(1, T+1):
    default = [18.0, 18.0, 18.0][t-1] if t <= 3 else 0.0
    val = st.sidebar.number_input(f"  第{t}年", value=default, key=f"C_new_{t}", format="%.2f")
    C_new.append(val)

# ------------------------------
# 核心计算函数
# ------------------------------
def compute_npv(cashflows, r):
    npv = 0.0
    for t, cf in enumerate(cashflows):
        npv += cf / ((1 + r) ** t)
    return npv

def get_maintenance_costs(M1, g, T):
    costs = []
    for t in range(1, T+1):
        costs.append(M1 * ((1 + g) ** (t-1)))
    return costs

def cashflow_A(S_old_0, S_old_T, C_old, T):
    cf = [-S_old_0]
    for t in range(T):
        cf.append(-C_old[t])
    cf[-1] += S_old_T
    return cf

def cashflow_B(S_old_0, M_0, S_old_T_maint, C_old_maint, maint_costs, T):
    cf = [-S_old_0 - M_0]
    for t in range(T):
        cf.append(-(C_old_maint[t] + maint_costs[t]))
    cf[-1] += S_old_T_maint
    return cf

def cashflow_C(S_old_0, I_new, S_new_T, C_new, T):
    cf = [S_old_0 - I_new]
    for t in range(T):
        cf.append(-C_new[t])
    cf[-1] += S_new_T
    return cf

# 生成维护成本序列
maint_costs = get_maintenance_costs(M_1, g_M, T)

# 可行性判断
feasible_A = (L_old >= T)
feasible_B = (L_maint >= T)
feasible_C = True

# 计算现金流和NPV
cf_A = cashflow_A(S_old_0, S_old_T, C_old, T) if feasible_A else None
cf_B = cashflow_B(S_old_0, M_0, S_old_T_maint, C_old_maint, maint_costs, T) if feasible_B else None
cf_C = cashflow_C(S_old_0, I_new, S_new_T, C_new, T)

npv_A = compute_npv(cf_A, r) if feasible_A else -float('inf')
npv_B = compute_npv(cf_B, r) if feasible_B else -float('inf')
npv_C = compute_npv(cf_C, r)

# ------------------------------
# 结果展示区
# ------------------------------
st.subheader("📈 计算结果")

col1, col2, col3 = st.columns(3)
with col1:
    if feasible_A:
        st.metric("方案A (不维护) NPV", f"{npv_A:.2f} 万元")
    else:
        st.warning("方案A不可行：旧设备剩余寿命不足")
with col2:
    if feasible_B:
        st.metric("方案B (维护) NPV", f"{npv_B:.2f} 万元")
    else:
        st.warning("方案B不可行：维护后寿命不足")
with col3:
    st.metric("方案C (更新) NPV", f"{npv_C:.2f} 万元")

# 推荐方案
results = {}
if feasible_A:
    results["不维护旧设备 (A)"] = npv_A
if feasible_B:
    results["维护旧设备后继续使用 (B)"] = npv_B
results["立即更新设备 (C)"] = npv_C

if results:
    best_name = max(results, key=results.get)
    best_value = results[best_name]
    st.success(f"✅ **推荐方案**：{best_name}，NPV = {best_value:.2f} 万元")
else:
    st.error("没有可行的方案，请调整参数（增加寿命或缩短项目寿命）")

# 辅助差额NPV
if feasible_A:
    delta_CA = npv_C - npv_A
    st.info(f"📐 立即更新 vs 不维护的差额 NPV = {delta_CA:.2f} 万元")
if feasible_B:
    delta_CB = npv_C - npv_B
    st.info(f"📐 立即更新 vs 维护的差额 NPV = {delta_CB:.2f} 万元")

# 现金流明细表
st.subheader("📋 各年现金流明细（万元）")
years = list(range(0, T+1))
df_dict = {"年份": years}
if feasible_A:
    df_dict["方案A (不维护)"] = cf_A
else:
    df_dict["方案A (不维护)"] = ["不可行"] * (T+1)
if feasible_B:
    df_dict["方案B (维护)"] = cf_B
else:
    df_dict["方案B (维护)"] = ["不可行"] * (T+1)
df_dict["方案C (更新)"] = cf_C

df = pd.DataFrame(df_dict)
# 格式化数字列
if feasible_A:
    df["方案A (不维护)"] = df["方案A (不维护)"].apply(lambda x: f"{x:.2f}" if isinstance(x, (int, float)) else x)
if feasible_B:
    df["方案B (维护)"] = df["方案B (维护)"].apply(lambda x: f"{x:.2f}" if isinstance(x, (int, float)) else x)
df["方案C (更新)"] = df["方案C (更新)"].apply(lambda x: f"{x:.2f}" if isinstance(x, (int, float)) else x)
st.dataframe(df)

# NPV 对比图（已设置中文字体）
st.subheader("📊 NPV 对比柱状图")
valid_names = []
valid_values = []
for name, val in results.items():
    valid_names.append(name)
    valid_values.append(val)

if valid_names:
    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(valid_names, valid_values, color=['#1f77b4', '#ff7f0e', '#2ca02c'])
    ax.axhline(y=0, color='red', linestyle='--', linewidth=1)
    ax.set_ylabel("NPV (万元)")
    ax.set_title("各方案净现值比较")
    for bar, val in zip(bars, valid_values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + (1 if val>0 else -5),
                f"{val:.1f}", ha='center', va='bottom' if val>0 else 'top', fontsize=9)
    plt.xticks(rotation=10)
    st.pyplot(fig)
else:
    st.write("无可行方案，无法绘图。")

st.caption("注：本工具基于 NPV 最大原则推荐方案。所有方案 NPV 为负时，依然选择成本现值最低的方案（即最大的负值）。")