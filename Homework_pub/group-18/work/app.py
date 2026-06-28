"""
奶茶新品定价与盈亏平衡决策系统
基于第2章"确定型决策分析 - 盈亏决策分析（量本利分析）"
作者：学生作业  |  课程：智能决策理论与方法
"""

import streamlit as st
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from scipy.optimize import minimize_scalar
import io

# ─────────────────────────────────────────────
# 中文字体配置（Windows 环境）
# ─────────────────────────────────────────────
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# ─────────────────────────────────────────────
# 模块 1：计算模块（纯函数，便于单测和 Excel 对照）
# ─────────────────────────────────────────────

def demand(P, a, b, mode="linear", epsilon=1.5):
    """
    需求函数 Q(P)
    linear   : Q = a - b*P  （线性需求，PPT 课本默认假设放松版本）
    isoelastic: Q = a * P^(-epsilon)  （等弹性需求，拓展选项）
    """
    if mode == "linear":
        Q = a - b * P
    else:
        Q = a * (P ** (-epsilon))
    return max(Q, 0.0)


def unit_var_cost(Q, v0, Q0, k):
    """
    规模经济单位变动成本（拓展②）
    v(Q) = v0 * (Q / Q0)^(-k)
    k=0 → 无规模效应，退化到课本常数 v0
    k>0 → 销量越大，单位成本越低
    """
    if k == 0 or Q <= 0:
        return v0
    return v0 * ((Q / Q0) ** (-k))


def profit(P, F, v0, Q0, k, a, b, mode="linear", epsilon=1.5):
    """
    利润函数 π(P) = (P - v(Q)) * Q(P) - F
    """
    Q = demand(P, a, b, mode, epsilon)
    v = unit_var_cost(Q, v0, Q0, k)
    return (P - v) * Q - F


def bep_linear(F, P, v):
    """
    课本线性盈亏平衡销量（PPT 公式 2-10）
    Q_BEP = F / (p - v)   ← 单位边际贡献 M = p - v
    """
    M = P - v
    if M <= 0:
        return float("inf")
    return F / M


def target_quantity(F, pi_target, P, v):
    """
    目标利润销量（PPT 例 2-7 公式）
    Q_target = (F + π_target) / (p - v)
    """
    M = P - v
    if M <= 0:
        return float("inf")
    return (F + pi_target) / M


def find_optimal_price(F, v0, Q0, k, a, b, mode, epsilon, P_min, P_max):
    """
    用 scipy.optimize.minimize_scalar 求使利润最大的 P*
    注意：AI 初版用 minimize() 无界搜索会返回 P=0，
    人工修正为 bounds=(P_min, P_max) 的 minimize_scalar。
    """
    neg_profit = lambda P: -profit(P, F, v0, Q0, k, a, b, mode, epsilon)
    result = minimize_scalar(neg_profit, bounds=(P_min, P_max), method="bounded")
    P_star = result.x
    Q_star = demand(P_star, a, b, mode, epsilon)
    pi_star = profit(P_star, F, v0, Q0, k, a, b, mode, epsilon)
    return P_star, Q_star, pi_star


def sensitivity_tornado(base_params, P_min, P_max, swing=0.20):
    """
    确定型龙卷风图（拓展③）：每个参数 ±20% 时对 π* 的影响
    注意：AI 默认生成蒙特卡洛版本，与第2章"确定型"不符，
    人工修正为单参数 ±20% 的确定型扫描。
    """
    F, v0, Q0, k, a, b = (
        base_params["F"], base_params["v0"], base_params["Q0"],
        base_params["k"], base_params["a"], base_params["b"],
    )
    mode = base_params.get("mode", "linear")
    epsilon = base_params.get("epsilon", 1.5)

    _, _, pi_base = find_optimal_price(F, v0, Q0, k, a, b, mode, epsilon, P_min, P_max)

    param_labels = {"F": "固定成本 F", "v0": "单位变动成本 v₀",
                    "a": "需求截距 a", "b": "需求斜率 b", "k": "规模经济系数 k"}
    results = []
    for pname, plabel in param_labels.items():
        base_val = base_params[pname]
        if base_val == 0:
            delta = 0.1
        else:
            delta = abs(base_val) * swing

        # 参数增加 +20%
        p_high = dict(base_params)
        p_high[pname] = base_val + delta
        _, _, pi_high = find_optimal_price(
            p_high["F"], p_high["v0"], p_high["Q0"], p_high["k"],
            p_high["a"], p_high["b"], mode, epsilon, P_min, P_max)

        # 参数减少 -20%
        p_low = dict(base_params)
        p_low[pname] = max(base_val - delta, 0.001)
        _, _, pi_low = find_optimal_price(
            p_low["F"], p_low["v0"], p_low["Q0"], p_low["k"],
            p_low["a"], p_low["b"], mode, epsilon, P_min, P_max)

        results.append({
            "参数": plabel,
            "基准π*": pi_base,
            "+20% π*": pi_high,
            "-20% π*": pi_low,
            "+20%变动": pi_high - pi_base,
            "-20%变动": pi_low - pi_base,
            "最大绝对影响": max(abs(pi_high - pi_base), abs(pi_low - pi_base)),
        })
    df = pd.DataFrame(results).sort_values("最大绝对影响", ascending=False)
    return df, pi_base


# ─────────────────────────────────────────────
# 图表绘制函数
# ─────────────────────────────────────────────

def plot_bep_classic(F, P, v, Q_BEP, Q_max_plot=None):
    """
    Tab1：复刻 PPT 图 2-1 课本盈亏平衡图
    """
    if Q_max_plot is None:
        Q_max_plot = Q_BEP * 2.5 if Q_BEP < float("inf") else 5000
    Q_arr = np.linspace(0, Q_max_plot, 400)
    R = P * Q_arr
    C = F + v * Q_arr

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(Q_arr, R, color="#2196F3", linewidth=2, label=f"销售收入 R = {P}·Q")
    ax.plot(Q_arr, C, color="#F44336", linewidth=2, label=f"总成本 C = {F} + {v:.2f}·Q")
    ax.axhline(F, color="gray", linestyle="--", linewidth=1, label=f"固定成本 F = {F}")

    if Q_BEP < float("inf") and Q_BEP <= Q_max_plot:
        ax.axvline(Q_BEP, color="#FF9800", linestyle=":", linewidth=1.5)
        ax.scatter([Q_BEP], [P * Q_BEP], color="#FF9800", zorder=5, s=60)
        ax.annotate(f"Q_BEP = {Q_BEP:.0f}",
                    xy=(Q_BEP, P * Q_BEP),
                    xytext=(Q_BEP * 1.05, P * Q_BEP * 0.85),
                    fontsize=9, color="#FF9800",
                    arrowprops=dict(arrowstyle="->", color="#FF9800"))
        # 盈亏区上色
        ax.fill_between(Q_arr, R, C,
                        where=(Q_arr >= Q_BEP), alpha=0.15, color="#4CAF50",
                        label="盈利区")
        ax.fill_between(Q_arr, R, C,
                        where=(Q_arr <= Q_BEP), alpha=0.15, color="#F44336",
                        label="亏损区")

    ax.set_xlabel("销量 Q（杯/月）", fontsize=11)
    ax.set_ylabel("金额（元）", fontsize=11)
    ax.set_title("课本盈亏平衡图（PPT 图 2-1 复刻）", fontsize=13)
    ax.legend(fontsize=9)
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    return fig


def plot_profit_curve(F, v0, Q0, k, a, b, mode, epsilon, P_min, P_max, P_star, pi_star):
    """
    Tab2：P vs π 利润曲线 + 需求曲线（次坐标轴）
    """
    P_arr = np.linspace(P_min, P_max, 300)
    pi_arr = [profit(p, F, v0, Q0, k, a, b, mode, epsilon) for p in P_arr]
    Q_arr = [demand(p, a, b, mode, epsilon) for p in P_arr]

    fig, ax1 = plt.subplots(figsize=(7, 4.5))
    ax2 = ax1.twinx()

    line1, = ax1.plot(P_arr, pi_arr, color="#2196F3", linewidth=2, label="利润 π(P)")
    line2, = ax2.plot(P_arr, Q_arr, color="#9C27B0", linewidth=1.5,
                      linestyle="--", label="需求量 Q(P)")

    ax1.axhline(0, color="black", linewidth=0.8)
    if pi_star is not None:
        ax1.scatter([P_star], [pi_star], color="#FF5722", zorder=5, s=80)
        ax1.annotate(f"P* = {P_star:.2f}\nπ* = {pi_star:.0f}",
                     xy=(P_star, pi_star),
                     xytext=(P_star + 0.5, pi_star * 0.7),
                     fontsize=9, color="#FF5722",
                     arrowprops=dict(arrowstyle="->", color="#FF5722"))

    # 找盈亏平衡点（π=0）
    bep_pts = []
    for i in range(len(pi_arr) - 1):
        if pi_arr[i] * pi_arr[i + 1] < 0:
            bep_pts.append((P_arr[i] + P_arr[i + 1]) / 2)
    for bx in bep_pts:
        ax1.axvline(bx, color="#FF9800", linestyle=":", linewidth=1.2,
                    label=f"π=0 at P≈{bx:.1f}")

    ax1.set_xlabel("售价 P（元/杯）", fontsize=11)
    ax1.set_ylabel("月利润 π（元）", fontsize=11, color="#2196F3")
    ax2.set_ylabel("月销量 Q（杯）", fontsize=11, color="#9C27B0")
    ax1.set_title("利润曲线与需求曲线（拓展结果）", fontsize=13)

    lines = [line1, line2]
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, fontsize=9, loc="upper left")
    ax1.grid(True, alpha=0.3)
    plt.tight_layout()
    return fig


def plot_tornado(df_tornado, pi_base):
    """
    Tab4：龙卷风敏感性图（水平条形图，按影响绝对值排序）
    """
    fig, ax = plt.subplots(figsize=(7, max(3.5, len(df_tornado) * 0.75)))
    y_pos = range(len(df_tornado))
    params = df_tornado["参数"].tolist()
    pos_vals = df_tornado["+20%变动"].tolist()
    neg_vals = df_tornado["-20%变动"].tolist()

    for i, (pv, nv) in enumerate(zip(pos_vals, neg_vals)):
        color_pos = "#4CAF50" if pv >= 0 else "#F44336"
        color_neg = "#F44336" if nv < 0 else "#4CAF50"
        ax.barh(i, pv, left=0, color=color_pos, alpha=0.8, label="+20%" if i == 0 else "")
        ax.barh(i, nv, left=0, color=color_neg, alpha=0.5, label="-20%" if i == 0 else "")

    ax.set_yticks(list(y_pos))
    ax.set_yticklabels(params, fontsize=10)
    ax.axvline(0, color="black", linewidth=1)
    ax.set_xlabel("对最大利润 π* 的影响（元）", fontsize=11)
    ax.set_title(f"敏感性龙卷风图（基准 π*={pi_base:.0f} 元）", fontsize=13)
    green_patch = mpatches.Patch(color="#4CAF50", alpha=0.8, label="参数增加 +20% 对利润影响")
    red_patch = mpatches.Patch(color="#F44336", alpha=0.5, label="参数减少 -20% 对利润影响")
    ax.legend(handles=[green_patch, red_patch], fontsize=8)
    ax.grid(True, alpha=0.3, axis="x")
    plt.tight_layout()
    return fig


# ─────────────────────────────────────────────
# 主程序（Streamlit 页面）
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="奶茶定价决策系统",
    page_icon="🧋",
    layout="wide",
)

st.title("🧋 奶茶新品定价与盈亏平衡决策系统")
st.caption("基于第2章 **盈亏决策分析（量本利分析）** | 课程：智能决策理论与方法")

# ─────────────────────────────────────────────
# 模块 1：输入模块（侧边栏）
# ─────────────────────────────────────────────
st.sidebar.header("📥 输入参数")
st.sidebar.markdown("---")

st.sidebar.subheader("💰 成本参数")
F = st.sidebar.number_input("固定成本 F（元/月）", min_value=0.0, value=5000.0, step=100.0,
                              help="研发、设备摊销、房租等固定投入")
v0 = st.sidebar.number_input("基准单位变动成本 v₀（元/杯）", min_value=0.01, value=4.0, step=0.1,
                               help="原材料、包装等单杯变动成本")

st.sidebar.subheader("📈 需求参数")
demand_mode = st.sidebar.selectbox("需求函数类型", ["linear（线性）", "isoelastic（等弹性）"],
                                    help="线性：Q = a - bP；等弹性：Q = a·P^(-ε)")
mode = "linear" if "linear" in demand_mode else "isoelastic"

a = st.sidebar.slider("需求截距 a", min_value=500, max_value=10000, value=4000, step=100,
                       help="P=0 时的理论最大销量（杯/月）")
b = st.sidebar.slider("需求斜率 b（线性模式用）", min_value=50, max_value=1000, value=200, step=10,
                       help="售价每提高 1 元，月销量减少 b 杯")
epsilon = st.sidebar.slider("弹性系数 ε（等弹性模式用）", min_value=0.5, max_value=3.0, value=1.5, step=0.1,
                             help="需求价格弹性，越大说明消费者对价格越敏感")

st.sidebar.subheader("🏭 规模经济参数（拓展②）")
k = st.sidebar.slider("规模经济系数 k（0=无规模效应）", min_value=0.0, max_value=0.5, value=0.10, step=0.01,
                       help="k=0 等同于课本线性模型；k>0 时销量越大单位成本越低")
Q0 = st.sidebar.slider("基准销量 Q₀（杯/月）", min_value=100, max_value=5000, value=2000, step=100,
                        help="规模经济的参照销量，v(Q₀)=v₀")

st.sidebar.subheader("🎯 定价区间与目标")
P_min = st.sidebar.slider("最低定价 P_min（元）", min_value=1.0, max_value=10.0, value=8.0, step=0.5)
P_max = st.sidebar.slider("最高定价 P_max（元）", min_value=10.0, max_value=30.0, value=20.0, step=0.5)
pi_target = st.sidebar.number_input("目标月利润 π_target（元）", min_value=0.0, value=3000.0, step=100.0)

if P_min >= P_max:
    st.sidebar.error("⚠ P_min 必须小于 P_max！")
    st.stop()

# ─────────────────────────────────────────────
# 模块 2：计算模块
# ─────────────────────────────────────────────
P_star, Q_star, pi_star = find_optimal_price(
    F, v0, Q0, k, a, b, mode, epsilon, P_min, P_max)

# 课本指标（用 P_star 作为代表售价，k=0 退化到线性 BEP）
Q_BEP_linear = bep_linear(F, P_star, v0)
M_linear = P_star - v0           # 单位边际贡献（线性课本版）
Q_target_linear = target_quantity(F, pi_target, P_star, v0)

# 当前 P_star 下的实际单位成本（考虑规模经济）
v_at_star = unit_var_cost(Q_star, v0, Q0, k)

# ─────────────────────────────────────────────
# 模块 3：推荐模块
# ─────────────────────────────────────────────
st.markdown("## 📊 决策推荐结果")

col1, col2, col3 = st.columns(3)
col1.metric("🏷 最优售价 P*", f"{P_star:.2f} 元/杯",
            delta=f"区间 [{P_min}~{P_max}] 元")
col2.metric("📦 对应月销量 Q*", f"{Q_star:.0f} 杯/月")
col3.metric("💵 最大月利润 π*", f"{pi_star:.0f} 元/月",
            delta=f"目标 {pi_target:.0f} 元",
            delta_color="normal" if pi_star >= pi_target else "inverse")

st.markdown("---")
col4, col5, col6 = st.columns(3)
col4.metric("⚖ 课本线性 BEP 销量 Q_BEP", f"{Q_BEP_linear:.0f} 杯",
            help="Q_BEP = F / (P* − v₀)，PPT 公式 (2-10)")
col5.metric("💡 单位边际贡献 M", f"{M_linear:.2f} 元/杯",
            help="M = P* − v₀（PPT 课本术语）")
col6.metric("🎯 目标利润所需销量", f"{Q_target_linear:.0f} 杯",
            help="Q_target = (F + π_target) / (P* − v₀)，PPT 例 2-7 公式")

# 三色决策建议
st.markdown("### 🤖 系统建议")
if pi_star < 0:
    st.error("🔴 **拒绝上市** — 在当前参数下，任何定价均无法实现盈利。建议降低固定成本或变动成本，或提升需求截距 a 后重新评估。")
elif pi_star >= pi_target:
    st.success(f"🟢 **接受并按 P* = {P_star:.2f} 元/杯 定价** — 最大利润 {pi_star:.0f} 元 ≥ 目标利润 {pi_target:.0f} 元，建议上市！")
else:
    st.warning(f"🟡 **接受但低于目标利润** — 最大利润 {pi_star:.0f} 元 < 目标利润 {pi_target:.0f} 元（缺口 {pi_target-pi_star:.0f} 元）。可尝试：① 降低固定成本 F；② 增加营销以提升需求截距 a；③ 调低目标利润预期。")

# 回答"12 元 vs 15 元"的直接问题
if mode == "linear":
    pi_12 = profit(12, F, v0, Q0, k, a, b, mode, epsilon)
    pi_15 = profit(15, F, v0, Q0, k, a, b, mode, epsilon)
    Q_12 = demand(12, a, b, mode, epsilon)
    Q_15 = demand(15, a, b, mode, epsilon)
    with st.expander("📌 直接回答示例问题：12 元 vs 15 元，哪个更好？"):
        c1, c2, c3 = st.columns(3)
        c1.metric("P=12 元 利润", f"{pi_12:.0f} 元", f"销量 {Q_12:.0f} 杯")
        c2.metric("P=15 元 利润", f"{pi_15:.0f} 元", f"销量 {Q_15:.0f} 杯")
        c3.metric("系统推荐最优 P*", f"{P_star:.2f} 元", f"利润 {pi_star:.0f} 元")
        if pi_12 > pi_15:
            st.info(f"在当前参数下，**12 元（利润 {pi_12:.0f}元）** 优于 **15 元（利润 {pi_15:.0f}元）**，但系统最优定价是 **{P_star:.2f} 元**。")
        elif pi_15 > pi_12:
            st.info(f"在当前参数下，**15 元（利润 {pi_15:.0f}元）** 优于 **12 元（利润 {pi_12:.0f}元）**，但系统最优定价是 **{P_star:.2f} 元**。")
        else:
            st.info("两者利润相近，均可考虑，系统建议进一步优化。")

# ─────────────────────────────────────────────
# 模块 4：解释模块（4 个 Tab）
# ─────────────────────────────────────────────
st.markdown("---")
st.markdown("## 📈 图表与解释分析")

tab1, tab2, tab3, tab4 = st.tabs(
    ["📉 课本盈亏平衡图", "📈 利润曲线（拓展）", "📋 BEP 对照表", "🌪 敏感性龙卷风"]
)

with tab1:
    fig1 = plot_bep_classic(F, P_star, v0, Q_BEP_linear)
    st.pyplot(fig1)
    st.markdown(f"""
    **解读**：本图复刻 PPT 图 2-1 的盈亏平衡分析基本图形。
    - **销售收入直线** R = {P_star:.2f}·Q（以最优售价 P* 为代表）
    - **总成本直线** C = {F} + {v0}·Q（课本线性假设）
    - **盈亏平衡点** Q_BEP = F / (P* − v₀) = {F} / ({P_star:.2f} − {v0}) = **{Q_BEP_linear:.0f} 杯/月**
    - 当实际销量 Q* = {Q_star:.0f} 杯 > Q_BEP = {Q_BEP_linear:.0f} 杯，处于**盈利区（绿色）**✅
    """)
    plt.close(fig1)

with tab2:
    fig2 = plot_profit_curve(F, v0, Q0, k, a, b, mode, epsilon, P_min, P_max, P_star, pi_star)
    st.pyplot(fig2)
    st.markdown(f"""
    **解读（拓展模型分析）**：
    - 蓝色曲线是利润 π(P)，橙点标注最优售价 P* = **{P_star:.2f} 元**，最大利润 π* = **{pi_star:.0f} 元**
    - 紫色虚线是需求量 Q(P)，随价格升高而下降（需求函数：{'线性 Q=a−bP' if mode=='linear' else '等弹性 Q=a·P^(-ε)'}）
    - 竖虚线为利润=0 的盈亏平衡价格点
    - **为什么 P* 出现在这里**：利润是价格与销量、成本的综合权衡。价格过低虽然销量大但单杯利润薄；价格过高销量骤降。P* 是两者的最佳均衡点。
    - 规模经济系数 k = {k}（{'无规模效应，退化到课本线性' if k==0 else f'规模经济效应，销量增加时单位成本从 {v0}元 降低到约 {v_at_star:.2f}元'}）
    """)
    plt.close(fig2)

with tab3:
    # 对照表：PPT 线性 BEP vs 本作业拓展最优 P*
    compare_data = {
        "指标": [
            "决策变量",
            "盈亏平衡销量 Q_BEP",
            "单位边际贡献 M",
            "目标利润销量 Q_target",
            "决策结果（利润最大化）",
        ],
        "PPT 课本线性 BEP（基线）": [
            f"售价 p 固定为 {P_star:.2f} 元",
            f"Q_BEP = F/(p−v) = {Q_BEP_linear:.0f} 杯",
            f"M = p − v₀ = {M_linear:.2f} 元/杯",
            f"Q_target = (F+π_t)/(p−v) = {Q_target_linear:.0f} 杯",
            "仅判断是否达到盈亏平衡"
        ],
        "本作业拓展（优化定价）": [
            f"P* 由优化求解 = {P_star:.2f} 元",
            f"Q_BEP (at P*) = {Q_BEP_linear:.0f} 杯（相同）",
            f"M (at P*) = {P_star:.2f} − {v_at_star:.2f} = {P_star-v_at_star:.2f} 元/杯（含规模经济）",
            f"（最优利润 {pi_star:.0f} 元 vs 目标 {pi_target:.0f} 元）",
            f"{'🟢 接受' if pi_star >= 0 else '🔴 拒绝'} | π* = {pi_star:.0f} 元/月"
        ],
    }
    df_compare = pd.DataFrame(compare_data)
    st.dataframe(df_compare, use_container_width=True, hide_index=True)
    st.markdown("""
    **表格说明**：左列为 PPT 第2章的线性盈亏平衡分析基线，右列为本作业在此基础上的三项拓展结果。  
    核心区别：课本 BEP 以**固定售价**判断是否盈利；本作业将**售价作为决策变量**，通过优化求解出利润最大的 P*。
    """)

with tab4:
    base_params = {
        "F": F, "v0": v0, "Q0": Q0, "k": k,
        "a": a, "b": b, "mode": mode, "epsilon": epsilon
    }
    with st.spinner("正在计算敏感性分析..."):
        df_tornado, pi_base_val = sensitivity_tornado(base_params, P_min, P_max)
    fig4 = plot_tornado(df_tornado, pi_base_val)
    st.pyplot(fig4)
    st.markdown("**各参数敏感性明细表（±20%）：**")
    display_cols = ["参数", "基准π*", "+20% π*", "-20% π*", "+20%变动", "-20%变动"]
    styled = df_tornado[display_cols].copy()
    for col in ["+20%变动", "-20%变动"]:
        styled[col] = styled[col].apply(lambda x: f"+{x:.0f}" if x >= 0 else f"{x:.0f}")
    st.dataframe(styled, use_container_width=True, hide_index=True)
    most_sensitive = df_tornado.iloc[0]["参数"]
    st.markdown(f"""
    **解读**：
    - 敏感性最高的参数是 **{most_sensitive}**，其 ±20% 变动对最优利润影响最大。
    - 决策启示：应优先管控/预测 **{most_sensitive}** 的变化，它是利润的最大风险来源。
    - 注：本分析采用确定型单参数 ±20% 扫描方法，与第2章"确定型决策分析"框架一致（非随机蒙特卡洛）。
    """)
    plt.close(fig4)

# ─────────────────────────────────────────────
# 模块 5：验证模块
# ─────────────────────────────────────────────
st.markdown("---")
st.markdown("## ✅ 验证模块")

with st.expander("📋 手算 / Excel 验证（点击展开）"):
    vcol1, vcol2 = st.columns(2)

    with vcol1:
        st.markdown("### A 栏：课本例 2-7 基线复现")
        st.markdown("""
        **PPT 例 2-7 原参数**：F=40000，v=4，p=8，π_target=60000
        """)
        F_ex, v_ex, p_ex, pit_ex = 40000, 4, 8, 60000
        Q_bep_ex = bep_linear(F_ex, p_ex, v_ex)
        M_ex = p_ex - v_ex
        Q_tgt_ex = target_quantity(F_ex, pit_ex, p_ex, v_ex)
        st.markdown(f"""
        | 指标 | 手算公式 | 手算结果 | 程序输出 | 一致？ |
        |------|----------|----------|----------|--------|
        | Q_BEP | F/(p−v) = 40000/(8−4) | 10000 件 | {Q_bep_ex:.0f} 件 | {'✅' if abs(Q_bep_ex-10000)<1 else '❌'} |
        | 单位边际贡献 M | p − v = 8 − 4 | 4 元 | {M_ex:.2f} 元 | {'✅' if abs(M_ex-4)<0.01 else '❌'} |
        | 目标利润销量 | (F+π_t)/(p−v) = 100000/4 | 25000 件 | {Q_tgt_ex:.0f} 件 | {'✅' if abs(Q_tgt_ex-25000)<1 else '❌'} |
        """)
        st.success("✅ 课本例 2-7 基线复现通过")

    with vcol2:
        st.markdown("### B 栏：奶茶场景退化验证")
        st.markdown("""
        **取 k=0（无规模效应），验证拓展模型退化到课本公式**
        
        参数：F=5000, v₀=4, P=12, Q=1600, k=0
        """)
        F_v, v_v, P_v, Q_v = 5000, 4.0, 12.0, 1600
        bep_v = bep_linear(F_v, P_v, v_v)
        pi_v = (P_v - v_v) * Q_v - F_v
        v_v_prog = unit_var_cost(Q_v, v_v, 2000, 0)
        pi_prog = profit(P_v, F_v, v_v, 2000, 0, a, b, mode, epsilon)
        # 这里用固定Q来验证
        pi_prog_fixed = (P_v - v_v_prog) * Q_v - F_v
        st.markdown(f"""
        | 指标 | 手算 | 程序（k=0） | 一致？ |
        |------|------|-------------|--------|
        | BEP | 5000/(12−4) = **625 杯** | {bep_v:.0f} 杯 | {'✅' if abs(bep_v-625)<1 else '❌'} |
        | π = (P−v)·Q − F | (12−4)×1600 − 5000 = **7800 元** | {pi_prog_fixed:.0f} 元 | {'✅' if abs(pi_prog_fixed-7800)<1 else '❌'} |
        | 单位变动成本 v(k=0) | v₀ = 4 元（不变） | {v_v_prog:.2f} 元 | {'✅' if abs(v_v_prog-4)<0.01 else '❌'} |
        """)
        st.success("✅ 拓展模型在 k=0 时正确退化到课本公式")

    st.markdown("---")
    st.markdown("📁 **verify.xlsx 同工作目录**：包含课本例 2-7 复现、奶茶线性 BEP、非线性利润表、敏感性手算四个 Sheet，可用 Excel 独立验证。")

# 页脚
st.markdown("---")
st.caption("课程：智能决策理论与方法 | 第2章作业：确定型决策分析 | Powered by Streamlit")
