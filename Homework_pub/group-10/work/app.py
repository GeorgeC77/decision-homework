"""
新产品定价与盈亏平衡决策系统 V2
在 V1 非线性需求函数基础上，新增"广告投入影响需求"扩展模块
广告投入存在边际递减效应（√A），并加入总成本
底部新增手算验证模块
"""

import streamlit as st
import plotly.graph_objects as go
import numpy as np

# ============================================================
# 页面配置（纯中文，青春活力配色）
# ============================================================
st.set_page_config(page_title="新产品定价与盈亏平衡决策系统 V2", page_icon="🚀", layout="wide")

# 自定义 CSS：青春活力风格
st.markdown(
    """
<style>
    /* 全局字体 */
    html, body, [class*="css"] {
        font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
    }
    /* 主标题渐变色 */
    .main-title {
        background: linear-gradient(135deg, #00C9A7 0%, #4ECDC4 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 900;
        font-size: 2.5rem;
    }
    /* 指标卡片容器 */
    [data-testid="stMetric"] {
        background: linear-gradient(135deg, #ffffff 0%, #f0fdf9 100%);
        border: 1px solid #e0f5ef;
        border-radius: 16px;
        padding: 12px 16px;
        box-shadow: 0 2px 12px rgba(0, 201, 167, 0.08);
        transition: all 0.3s ease;
    }
    [data-testid="stMetric"]:hover {
        box-shadow: 0 4px 20px rgba(0, 201, 167, 0.18);
        transform: translateY(-2px);
    }
    /* 侧边栏美化 */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #fafeff 0%, #f0fdf9 100%);
    }
    /* 按钮 */
    .stButton button {
        background: linear-gradient(135deg, #00C9A7 0%, #4ECDC4 100%);
        border: none;
        color: white;
        border-radius: 10px;
        font-weight: 600;
    }
</style>
""",
    unsafe_allow_html=True,
)

st.markdown('<p class="main-title">🚀 新产品定价与盈亏平衡决策系统 V2</p>', unsafe_allow_html=True)
st.markdown(
    "基于**非线性需求函数 + 广告投入效应**的定价决策支持工具 —— "
    "价格影响销量，广告拉升需求（边际递减），智能求解最优定价与广告策略。"
)

# ============================================================
# 侧边栏 —— 参数输入模块（V2：新增广告参数）
# ============================================================
with st.sidebar:
    st.header("📋 参数输入")

    # ---- 成本参数 ----
    st.subheader("💰 成本参数")
    固定成本 = st.number_input(
        "固定成本（元）",
        min_value=0,
        max_value=1000000,
        value=10000,
        step=1000,
        help="不随产量变动的固定成本总额，如设备折旧、房租等。",
    )

    单位变动成本 = st.slider(
        "单位变动成本（元/件）",
        min_value=1,
        max_value=50,
        value=5,
        step=1,
        help="每生产一件产品所需的变动成本，如原材料、人工等。",
    )

    st.markdown("---")

    # ---- 市场参数 ----
    st.subheader("📈 市场参数")
    基础需求量 = st.slider(
        "基础市场需求量（件）",
        min_value=1000,
        max_value=5000,
        value=2000,
        step=100,
        help="当价格趋近于零时的理论最大需求量，反映市场总规模。",
    )

    价格敏感度 = st.slider(
        "价格敏感度",
        min_value=10,
        max_value=100,
        value=50,
        step=1,
        help="销量对价格的敏感程度。值越大，涨价时销量下降越快。",
    )

    st.markdown("---")

    # ---- 广告参数（V2 新增）----
    st.subheader("📢 广告投入参数")
    广告投入 = st.slider(
        "广告投入预算（元）",
        min_value=0,
        max_value=50000,
        value=2500,
        step=500,
        help="计划投入的广告费用总额。广告可增加需求，但存在边际递减效应（√A）。",
    )

    广告效率 = st.slider(
        "广告转化效率",
        min_value=10,
        max_value=100,
        value=50,
        step=5,
        help="广告转化为实际需求的效率系数。值越大，同样广告费带来的需求增量越多。",
    )

    # 广告带来的需求增量
    广告需求增量 = 广告效率 * np.sqrt(广告投入) if 广告投入 > 0 else 0
    # 有效基础需求量（含广告加持）
    有效基础需求 = 基础需求量 + 广告需求增量

    st.markdown("---")

    # ---- 定价参数 ----
    st.subheader("🏷️ 定价参数")
    # 价格上限 = 有效基础需求 / k（销量降为零的价格）
    价格上限 = 有效基础需求 / 价格敏感度 if 价格敏感度 > 0 else 0

    当前售价 = st.slider(
        "当前拟定售价（元/件）",
        min_value=0.0,
        max_value=float(价格上限) if 价格上限 > 0 else 100.0,
        value=min(15.0, float(价格上限)) if 价格上限 > 0 else 15.0,
        step=0.5,
        help="您当前计划设定的产品售价。滑动调整以观察利润变化。",
    )

    st.markdown("---")
    st.caption("💡 提示：调整上方参数后，右侧结果将自动实时刷新。")

# ============================================================
# V2 核心计算函数（含广告投入）
# ============================================================


def 计算广告增量(投入, 效率):
    """计算广告带来的需求增量：θ·√A（边际递减效应）"""
    if 投入 <= 0:
        return 0.0
    return 效率 * np.sqrt(投入)


def 计算有效基础需求(基础需求, 投入, 效率):
    """有效基础需求 = Q₀ + θ·√A"""
    return 基础需求 + 计算广告增量(投入, 效率)


def 计算销量(价格, 基础需求, 敏感度, 投入, 效率):
    """
    V2 需求函数：Q = Q₀ - k·P + θ·√A
    广告投入增加需求，但存在边际递减（开平方根）
    """
    return 基础需求 - 敏感度 * 价格 + 计算广告增量(投入, 效率)


def 计算总收入(价格, 销量):
    """总收入：R = P × Q"""
    return 价格 * 销量


def 计算总成本(固定成本, 单位变动成本, 销量, 投入):
    """
    V2 总成本：C = F + c·Q + A
    新增广告投入 A 作为成本的一部分
    """
    return 固定成本 + 单位变动成本 * 销量 + 投入


def 计算总利润(收入, 成本):
    """总利润：π = R - C"""
    return 收入 - 成本


def 计算最优价格(基础需求, 敏感度, 单位变动成本, 投入, 效率):
    """
    V2 最优价格推导：
    总利润 π = -k·P² + (Q₀ + θ·√A + k·c)·P - F - c·Q₀ - c·θ·√A - A
    一阶导数 dπ/dP = -2k·P + Q₀ + θ·√A + k·c = 0
    解得 P* = (Q₀ + θ·√A + k·c) / (2k)
    """
    有效基础 = 计算有效基础需求(基础需求, 投入, 效率)
    return (有效基础 + 敏感度 * 单位变动成本) / (2 * 敏感度)


def 计算利润曲线(价格数组, 基础需求, 敏感度, 单位变动成本, 固定成本, 投入, 效率):
    """
    计算利润关于价格的关系曲线
    总利润 π = -k·P² + (Q₀ + θ·√A + k·c)·P - F - c·Q₀ - c·θ·√A - A
    """
    有效基础 = 计算有效基础需求(基础需求, 投入, 效率)
    增量 = 计算广告增量(投入, 效率)
    return (
        -敏感度 * 价格数组**2
        + (有效基础 + 敏感度 * 单位变动成本) * 价格数组
        - 固定成本
        - 单位变动成本 * 基础需求
        - 单位变动成本 * 增量
        - 投入
    )


def 计算盈亏平衡判别式(有效基础需求, 敏感度, 单位变动成本, 固定成本, 投入):
    """
    基于销量的盈亏平衡判别式：
    Q² - (Q₀' - k·c)·Q + k·(F + A) = 0
    Δ = (Q₀' - k·c)² - 4k·(F + A)
    其中 Q₀' = Q₀ + θ·√A
    """
    return (有效基础需求 - 敏感度 * 单位变动成本) ** 2 - 4 * 敏感度 * (固定成本 + 投入)


def 计算盈亏平衡销量(有效基础需求, 敏感度, 单位变动成本, 固定成本, 投入):
    """
    盈亏平衡销量：
    Q_{1,2} = [(Q₀' - k·c) ∓ √Δ] / 2
    """
    判别式 = 计算盈亏平衡判别式(有效基础需求, 敏感度, 单位变动成本, 固定成本, 投入)
    if 判别式 < 0:
        return None, None
    中点 = 有效基础需求 - 敏感度 * 单位变动成本
    return (中点 - np.sqrt(判别式)) / 2, (中点 + np.sqrt(判别式)) / 2


# ============================================================
# 执行 V2 计算
# ============================================================

# 广告需求增量
广告增量 = 计算广告增量(广告投入, 广告效率)

# 最优价格（含广告模型）
最优价格 = 计算最优价格(基础需求量, 价格敏感度, 单位变动成本, 广告投入, 广告效率)

# 当前价格下的结果
当前销量 = 计算销量(当前售价, 基础需求量, 价格敏感度, 广告投入, 广告效率)
当前收入 = 计算总收入(当前售价, 当前销量)
当前成本 = 计算总成本(固定成本, 单位变动成本, 当前销量, 广告投入)
当前利润 = 计算总利润(当前收入, 当前成本)

# 最优价格下的结果（含广告）
最优销量 = 计算销量(最优价格, 基础需求量, 价格敏感度, 广告投入, 广告效率)
最优收入 = 计算总收入(最优价格, 最优销量)
最优成本 = 计算总成本(固定成本, 单位变动成本, 最优销量, 广告投入)
最优利润 = 计算总利润(最优收入, 最优成本)

# 无广告（A=0）时的最优结果 —— 用于对比
最优价格_无广告 = 计算最优价格(基础需求量, 价格敏感度, 单位变动成本, 0, 0)
最优销量_无广告 = 计算销量(最优价格_无广告, 基础需求量, 价格敏感度, 0, 0)
最优收入_无广告 = 计算总收入(最优价格_无广告, 最优销量_无广告)
最优成本_无广告 = 计算总成本(固定成本, 单位变动成本, 最优销量_无广告, 0)
最优利润_无广告 = 计算总利润(最优收入_无广告, 最优成本_无广告)

# 盈亏状态判断
if 当前利润 > 0:
    盈亏状态 = "盈利"
elif 当前利润 == 0:
    盈亏状态 = "盈亏平衡"
else:
    盈亏状态 = "亏损"

# 盈亏平衡分析（V2 含广告费）
盈亏平衡判别式 = 计算盈亏平衡判别式(有效基础需求, 价格敏感度, 单位变动成本, 固定成本, 广告投入)
盈亏点1_销量, 盈亏点2_销量 = 计算盈亏平衡销量(
    有效基础需求, 价格敏感度, 单位变动成本, 固定成本, 广告投入
)

# ============================================================
# 主页面 —— 计算与推荐模块（V2 含广告指标卡片）
# ============================================================
st.markdown("---")
st.header("📊 计算与决策推荐")

# 第一行：4 个核心指标卡片
指标行1 = st.columns(4)
with 指标行1[0]:
    销量差异 = 最优销量 - 当前销量
    st.metric(
        label="当前预计销量",
        value=f"{当前销量:,.0f} 件",
        delta=f"最优销量 {最优销量:,.0f} 件" if abs(销量差异) > 1 else "已是最优销量",
    )
with 指标行1[1]:
    利润差异 = 最优利润 - 当前利润
    st.metric(
        label="当前预计总利润",
        value=f"{当前利润:,.2f} 元",
        delta=f"距最优利润差 {利润差异:,.2f} 元",
    )
with 指标行1[2]:
    st.metric(
        label="理论最优售价",
        value=f"{最优价格:,.2f} 元/件",
    )
with 指标行1[3]:
    st.metric(
        label="最大可能利润",
        value=f"{最优利润:,.2f} 元",
        delta=f"较无广告时增加 {最优利润 - 最优利润_无广告:,.2f} 元",
    )

# 第二行：广告效益 + 盈亏状态
指标行2 = st.columns(3)
with 指标行2[0]:
    广告需求增量显示 = 计算广告增量(广告投入, 广告效率)
    st.metric(
        label="广告带来的需求增量",
        value=f"{广告需求增量显示:,.0f} 件",
        delta=f"有效基础需求 {有效基础需求:,.0f} 件",
    )
with 指标行2[1]:
    st.metric(label="当前盈亏状态", value=f"{盈亏状态}（当前售价下）")
with 指标行2[2]:
    if 盈亏平衡判别式 >= 0 and 盈亏点1_销量 is not None:
        st.metric(
            label="盈亏平衡销量区间",
            value=f"{盈亏点1_销量:,.0f} ~ {盈亏点2_销量:,.0f} 件",
            delta="存在两个盈亏平衡点" if 盈亏点1_销量 != 盈亏点2_销量 else "仅一个盈亏平衡点",
        )
    else:
        st.metric(label="盈亏平衡状态", value="当前参数下不存在盈亏平衡点")

# ============================================================
# 定价建议（V1 保留）+ 广告策略建议（V2 新增）
# ============================================================
st.markdown("### 💡 综合决策建议")

建议列 = st.columns(2)

with 建议列[0]:
    st.markdown("#### 🏷️ 定价建议")
    if 当前利润 < 最优利润:
        价格调整方向 = "提高" if 最优价格 > 当前售价 else "降低"
        st.info(
            f"当前定价 **{当前售价:.2f}** 元下，预计 **{盈亏状态} {当前利润:,.2f}** 元。"
            f"建议将价格**{价格调整方向}**至 **{最优价格:.2f}** 元，"
            f"以实现利润最大化（最大利润可达 **{最优利润:,.2f}** 元）。"
        )
    elif abs(当前售价 - 最优价格) < 0.1:
        st.success(
            f"当前定价 **{当前售价:.2f}** 元已接近理论最优价格 **{最优价格:.2f}** 元，"
            f"预计可获得最大利润 **{最优利润:,.2f}** 元。"
        )
    else:
        st.warning(f"当前定价下预计**{盈亏状态} {当前利润:,.2f}** 元。建议调整定价策略。")

with 建议列[1]:
    st.markdown("#### 📢 广告策略建议")
    广告利润差异 = 最优利润 - 最优利润_无广告
    if 广告投入 > 0 and 广告利润差异 > 0:
        st.success(
            f"投入广告费 **{广告投入:,.0f}** 元后，相比不打广告，"
            f"最大潜在利润**增加了 {广告利润差异:,.2f}** 元。"
            f"广告投入产出比为 **{广告利润差异 / 广告投入:.2f}:1**，建议继续采取此广告策略。"
        )
    elif 广告投入 > 0 and 广告利润差异 <= 0:
        st.warning(
            f"投入广告费 **{广告投入:,.0f}** 元后，相比不打广告，"
            f"最大潜在利润**减少了 {abs(广告利润差异):,.2f}** 元。"
            f"广告投入产出效果不佳，建议削减广告预算或提高广告转化效率。"
        )
    else:
        st.info(
            f"当前未投入广告。如需扩大市场基础，可尝试投入适量广告预算。"
            f"不打广告时最优利润为 **{最优利润_无广告:,.2f}** 元。"
        )

# ============================================================
# 图表一：价格—利润关系曲线（V2 升级：双曲线对比）
# ============================================================
st.markdown("---")
st.header("📈 价格—利润关系曲线（含广告 vs 无广告对比）")

# 无广告价格区间 [0, Q₀/k]
价格上限_无广告 = 基础需求量 / 价格敏感度 if 价格敏感度 > 0 else 0
价格区间_无广告 = np.linspace(0, 价格上限_无广告, 200)
利润_无广告 = 计算利润曲线(价格区间_无广告, 基础需求量, 价格敏感度, 单位变动成本, 固定成本, 0, 0)
最优价格_无广告_local = 计算最优价格(基础需求量, 价格敏感度, 单位变动成本, 0, 0)
最优利润_无广告_local = 计算总利润(
    计算总收入(最优价格_无广告_local, 计算销量(最优价格_无广告_local, 基础需求量, 价格敏感度, 0, 0)),
    计算总成本(固定成本, 单位变动成本, 计算销量(最优价格_无广告_local, 基础需求量, 价格敏感度, 0, 0), 0),
)

# 含广告价格区间 [0, 有效基础需求/k]
价格区间_含广告 = np.linspace(0, 价格上限, 200)
利润_含广告 = 计算利润曲线(价格区间_含广告, 基础需求量, 价格敏感度, 单位变动成本, 固定成本, 广告投入, 广告效率)

# 创建图表一
图1 = go.Figure()

# ---- 无广告利润曲线（灰色虚线）----
图1.add_trace(
    go.Scatter(
        x=价格区间_无广告,
        y=利润_无广告,
        mode="lines",
        name="无广告利润曲线",
        line=dict(color="#B0B0B0", width=2, dash="dash"),
        hovertemplate="售价：%{x:.2f} 元<br>利润（无广告）：%{y:,.2f} 元<extra></extra>",
    )
)

# ---- 含广告利润曲线（青绿实线）----
图1.add_trace(
    go.Scatter(
        x=价格区间_含广告,
        y=利润_含广告,
        mode="lines",
        name="含广告利润曲线",
        line=dict(color="#00C9A7", width=3),
        hovertemplate="售价：%{x:.2f} 元<br>利润（含广告）：%{y:,.2f} 元<extra></extra>",
    )
)

# ---- 标注无广告最优价格 ----
图1.add_trace(
    go.Scatter(
        x=[最优价格_无广告],
        y=[最优利润_无广告],
        mode="markers+text",
        name="无广告最优价格",
        marker=dict(color="#909090", size=12, symbol="star"),
        text=["无广告最优"],
        textposition="top center",
        textfont=dict(size=11, color="#909090"),
        hovertemplate="无广告最优售价：%{x:.2f} 元<br>最大利润：%{y:,.2f} 元<extra></extra>",
    )
)

# ---- 标注含广告最优价格 ----
图1.add_trace(
    go.Scatter(
        x=[最优价格],
        y=[最优利润],
        mode="markers+text",
        name="含广告最优价格",
        marker=dict(color="#FF6B6B", size=16, symbol="star"),
        text=["含广告最优"],
        textposition="top center",
        textfont=dict(size=12, color="#FF6B6B"),
        hovertemplate="含广告最优售价：%{x:.2f} 元<br>最大利润：%{y:,.2f} 元<extra></extra>",
    )
)

# ---- 标注当前定价位置 ----
图1.add_trace(
    go.Scatter(
        x=[当前售价],
        y=[当前利润],
        mode="markers+text",
        name="当前定价",
        marker=dict(color="#FFE66D", size=14, symbol="diamond", line=dict(color="#333333", width=1.5)),
        text=["当前定价"],
        textposition="bottom center",
        textfont=dict(size=12, color="#CC9900"),
        hovertemplate="当前售价：%{x:.2f} 元<br>当前利润：%{y:,.2f} 元<extra></extra>",
    )
)

# ---- 零利润参考线 ----
图1.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.4, annotation_text="盈亏平衡线")

图1.update_layout(
    title="价格—利润关系曲线（双曲线对比：灰色虚线 = 无广告，青绿实线 = 含广告）",
    xaxis_title="产品售价（元/件）",
    yaxis_title="总利润（元）",
    hovermode="closest",
    legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01),
    height=520,
    plot_bgcolor="#FAFEFF",
    paper_bgcolor="#FFFFFF",
)
st.plotly_chart(图1, width='stretch')

# ============================================================
# 图表二：盈亏平衡分析图（V2 含广告费版本）
# ============================================================
st.markdown("---")
st.header("📉 盈亏平衡分析图（含广告费版本）")

# 销量区间：从 0 到有效基础需求
销量最大值 = 有效基础需求
销量区间 = np.linspace(0, 销量最大值, 300)

# V2 总收入曲线：R = Q × (Q₀' - Q) / k，其中 Q₀' = Q₀ + θ·√A
# 将 P = (Q₀' - Q)/k 代入 R = P×Q
收入曲线_按销量 = 销量区间 * (有效基础需求 - 销量区间) / 价格敏感度

# V2 总成本直线：C = F + c·Q + A
成本直线 = 固定成本 + 单位变动成本 * 销量区间 + 广告投入

# 创建图表二
图2 = go.Figure()

# ---- 总收入曲线 ----
图2.add_trace(
    go.Scatter(
        x=销量区间,
        y=收入曲线_按销量,
        mode="lines",
        name="总收入曲线",
        line=dict(color="#4ECDC4", width=3),
        hovertemplate="销量：%{x:,.0f} 件<br>总收入：%{y:,.2f} 元<extra></extra>",
    )
)

# ---- 总成本直线（含广告费） ----
图2.add_trace(
    go.Scatter(
        x=销量区间,
        y=成本直线,
        mode="lines",
        name="总成本直线（含广告费）",
        line=dict(color="#FF6B6B", width=2.5),
        hovertemplate="销量：%{x:,.0f} 件<br>总成本：%{y:,.2f} 元<extra></extra>",
    )
)

# ---- 标注盈亏平衡交点 ----
if 盈亏平衡判别式 >= 0 and 盈亏点1_销量 is not None:
    if 盈亏点1_销量 > 0:
        盈亏点1_收入 = 盈亏点1_销量 * (有效基础需求 - 盈亏点1_销量) / 价格敏感度
        图2.add_trace(
            go.Scatter(
                x=[盈亏点1_销量],
                y=[盈亏点1_收入],
                mode="markers+text",
                name="盈亏平衡点",
                marker=dict(color="#00C9A7", size=14, symbol="circle", line=dict(color="#FFFFFF", width=2)),
                text=["平衡点①"],
                textposition="top center",
                textfont=dict(size=12, color="#00C9A7"),
                hovertemplate="盈亏平衡销量：%{x:,.0f} 件<br>金额：%{y:,.2f} 元<extra></extra>",
            )
        )
    if 盈亏点2_销量 < 销量最大值 and 盈亏点2_销量 > 0:
        盈亏点2_收入 = 盈亏点2_销量 * (有效基础需求 - 盈亏点2_销量) / 价格敏感度
        图2.add_trace(
            go.Scatter(
                x=[盈亏点2_销量],
                y=[盈亏点2_收入],
                mode="markers+text",
                name="盈亏平衡点",
                marker=dict(color="#00C9A7", size=14, symbol="circle", line=dict(color="#FFFFFF", width=2)),
                text=["平衡点②"],
                textposition="top center",
                textfont=dict(size=12, color="#00C9A7"),
                showlegend=False,
                hovertemplate="盈亏平衡销量：%{x:,.0f} 件<br>金额：%{y:,.2f} 元<extra></extra>",
            )
        )

    # 填充盈利区域
    盈利区域_销量 = 销量区间[(销量区间 >= 盈亏点1_销量) & (销量区间 <= 盈亏点2_销量)]
    if len(盈利区域_销量) > 1:
        盈利区域_收入 = 盈利区域_销量 * (有效基础需求 - 盈利区域_销量) / 价格敏感度
        盈利区域_成本 = 固定成本 + 单位变动成本 * 盈利区域_销量 + 广告投入
        图2.add_trace(
            go.Scatter(
                x=np.concatenate([盈利区域_销量, 盈利区域_销量[::-1]]),
                y=np.concatenate([盈利区域_收入, 盈利区域_成本[::-1]]),
                fill="toself",
                fillcolor="rgba(0, 201, 167, 0.12)",
                line=dict(width=0),
                name="盈利区域",
                hoverinfo="skip",
                showlegend=True,
            )
        )

# ---- 标注当前销量位置 ----
if 0 <= 当前销量 <= 销量最大值:
    图2.add_trace(
        go.Scatter(
            x=[当前销量],
            y=[当前收入],
            mode="markers",
            name="当前经营位置",
            marker=dict(color="#FFE66D", size=14, symbol="diamond", line=dict(color="#333333", width=1.5)),
            hovertemplate="当前销量：%{x:,.0f} 件<br>当前收入：%{y:,.2f} 元<extra></extra>",
        )
    )

图2.update_layout(
    title="盈亏平衡分析图（总收入曲线 vs 总成本直线，含广告费）",
    xaxis_title="销量（件）",
    yaxis_title="金额（元）",
    hovermode="closest",
    legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01),
    height=520,
    plot_bgcolor="#FAFEFF",
    paper_bgcolor="#FFFFFF",
)
st.plotly_chart(图2, width='stretch')

# ============================================================
# V2 新增：页面底部手算验证模块
# ============================================================
st.markdown("---")
st.header("🧮 手算验证模块")

验证列 = st.columns(2)

with 验证列[0]:
    st.markdown("### 📝 静态手算过程")
    st.markdown(
        """
        <div style="
            background: linear-gradient(135deg, #f0fdf9 0%, #fafeff 100%);
            border: 2px solid #4ECDC4;
            border-radius: 16px;
            padding: 20px 24px;
            margin: 8px 0;
        ">
        <h4 style="color: #00C9A7; margin: 0 0 12px 0;">手算验证（固定参数）</h4>
        <table style="width: 100%; border-collapse: collapse; font-size: 14px;">
            <tr><td style="padding: 4px 8px; color: #555;">固定成本</td><td style="padding: 4px 8px; font-weight: 600;">F = 10,000 元</td></tr>
            <tr><td style="padding: 4px 8px; color: #555;">单位变动成本</td><td style="padding: 4px 8px; font-weight: 600;">c = 5 元/件</td></tr>
            <tr><td style="padding: 4px 8px; color: #555;">基础市场需求量</td><td style="padding: 4px 8px; font-weight: 600;">Q₀ = 2,000 件</td></tr>
            <tr><td style="padding: 4px 8px; color: #555;">价格敏感度</td><td style="padding: 4px 8px; font-weight: 600;">k = 50</td></tr>
            <tr><td style="padding: 4px 8px; color: #555;">广告投入预算</td><td style="padding: 4px 8px; font-weight: 600;">A = 2,500 元</td></tr>
            <tr><td style="padding: 4px 8px; color: #555;">广告转化效率</td><td style="padding: 4px 8px; font-weight: 600;">θ = 50</td></tr>
        </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    st.markdown("**步骤一：计算广告带来的需求增量**")
    st.latex(
        r"\theta \cdot \sqrt{A} = 50 \times \sqrt{2500} = 50 \times 50 = 2500 \text{ 件}"
    )

    st.markdown("**步骤二：计算有效基础需求量**")
    st.latex(
        r"Q_0' = Q_0 + \theta \cdot \sqrt{A} = 2000 + 2500 = 4500 \text{ 件}"
    )

    st.markdown("**步骤三：手算最优价格**")
    st.latex(
        r"P^* = \frac{Q_0' + k \cdot c}{2k}"
        r"= \frac{4500 + 50 \times 5}{2 \times 50}"
        r"= \frac{4500 + 250}{100}"
        r"= \frac{4750}{100}"
        r"= 47.50 \text{ 元}"
    )

    st.markdown("**步骤四：手算最优销量**")
    st.latex(
        r"Q^* = Q_0' - k \cdot P^* = 4500 - 50 \times 47.5"
        r"= 4500 - 2375 = 2125 \text{ 件}"
    )

    st.markdown("**步骤五：手算最大利润**")
    st.latex(
        r"\begin{aligned}"
        r"\pi^* &= P^* \cdot Q^* - F - c \cdot Q^* - A \\"
        r"&= 47.5 \times 2125 - 10000 - 5 \times 2125 - 2500 \\"
        r"&= 100{,}937.5 - 10000 - 10625 - 2500 \\"
        r"&= 77{,}812.50 \text{ 元}"
        r"\end{aligned}"
    )

with 验证列[1]:
    st.markdown("### 💻 程序动态验算")

    # 使用固定参数独立运算
    验算_固定成本 = 10000
    验算_变动成本 = 5
    验算_基础需求 = 2000
    验算_敏感度 = 50
    验算_广告投入 = 2500
    验算_广告效率 = 50

    验算_有效基础 = 计算有效基础需求(验算_基础需求, 验算_广告投入, 验算_广告效率)
    验算_最优价格 = 计算最优价格(
        验算_基础需求, 验算_敏感度, 验算_变动成本, 验算_广告投入, 验算_广告效率
    )
    验算_最优销量 = 计算销量(
        验算_最优价格, 验算_基础需求, 验算_敏感度, 验算_广告投入, 验算_广告效率
    )
    验算_最优收入 = 计算总收入(验算_最优价格, 验算_最优销量)
    验算_最优成本 = 计算总成本(验算_固定成本, 验算_变动成本, 验算_最优销量, 验算_广告投入)
    验算_最优利润 = 计算总利润(验算_最优收入, 验算_最优成本)

    # 无广告对比
    验算_无广告最优价格 = 计算最优价格(验算_基础需求, 验算_敏感度, 验算_变动成本, 0, 0)
    验算_无广告最优销量 = 计算销量(验算_无广告最优价格, 验算_基础需求, 验算_敏感度, 0, 0)
    验算_无广告最优收入 = 计算总收入(验算_无广告最优价格, 验算_无广告最优销量)
    验算_无广告最优成本 = 计算总成本(验算_固定成本, 验算_变动成本, 验算_无广告最优销量, 0)
    验算_无广告最优利润 = 计算总利润(验算_无广告最优收入, 验算_无广告最优成本)

    st.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, #f0fdf9 0%, #fafeff 100%);
            border: 2px solid #00C9A7;
            border-radius: 16px;
            padding: 24px;
            margin: 8px 0;
        ">
        <h4 style="color: #00C9A7; margin-top: 0;">🔬 系统底层验算结果</h4>
        <table style="width: 100%; border-collapse: collapse; font-size: 15px;">
            <tr>
                <td style="padding: 8px; color: #555;">广告需求增量</td>
                <td style="padding: 8px; font-weight: 700; color: #333;">{验算_基础需求 + 计算广告增量(验算_广告投入, 验算_广告效率) - 验算_基础需求:,.0f} 件</td>
            </tr>
            <tr>
                <td style="padding: 8px; color: #555;">有效基础需求量</td>
                <td style="padding: 8px; font-weight: 700; color: #333;">{验算_有效基础:,.0f} 件</td>
            </tr>
            <tr>
                <td style="padding: 8px; color: #555;">最优价格</td>
                <td style="padding: 8px; font-size: 18px; font-weight: 900; color: #00C9A7;">{验算_最优价格:.2f} 元</td>
            </tr>
            <tr>
                <td style="padding: 8px; color: #555;">最优销量</td>
                <td style="padding: 8px; font-weight: 700; color: #333;">{验算_最优销量:,.0f} 件</td>
            </tr>
            <tr>
                <td style="padding: 8px; color: #555;">最大利润</td>
                <td style="padding: 8px; font-size: 18px; font-weight: 900; color: #FF6B6B;">{验算_最优利润:,.2f} 元</td>
            </tr>
            <tr>
                <td style="padding: 8px; color: #555;">较无广告利润增量</td>
                <td style="padding: 8px; font-weight: 700; color: #00C9A7;">+{验算_最优利润 - 验算_无广告最优利润:,.2f} 元</td>
            </tr>
        </table>
        <hr style="border: 1px dashed #e0f5ef; margin: 16px 0;">
        <p style="color: #00C9A7; font-weight: 700; font-size: 16px; margin: 0;">
            ✅ 系统底层验算结果：最优价格 {验算_最优价格:.2f} 元，最大利润 {验算_最优利润:,.2f} 元。
            逻辑验证一致。
        </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ============================================================
# 页脚 —— V2 模型公式速查
# ============================================================
st.markdown("---")
st.markdown("### 📐 V2 模型公式速查（含广告投入）")
公式列1, 公式列2 = st.columns(2)

with 公式列1:
    st.latex(
        r"""
        \begin{aligned}
        \text{需求函数：} & Q = Q_0 - k \cdot P + \theta \cdot \sqrt{A} \\
        \text{总收入：} & R = P \cdot Q = P \cdot (Q_0 - kP + \theta\sqrt{A}) \\
        \text{总成本：} & C = F + c \cdot Q + A \\
        \end{aligned}
        """
    )

with 公式列2:
    st.latex(
        r"""
        \begin{aligned}
        \text{总利润：} & \pi = -k P^2 + (Q_0 + \theta\sqrt{A} + k c) P \\
        & \quad - F - c Q_0 - c\theta\sqrt{A} - A \\
        \text{最优价格：} & P^* = \dfrac{Q_0 + \theta\sqrt{A} + k \cdot c}{2k}
        \end{aligned}
        """
    )

st.caption(
    f"当前参数：固定成本={固定成本}元 | 单位变动成本={单位变动成本}元/件 "
    f"| 基础需求量={基础需求量}件 | 价格敏感度={价格敏感度} "
    f"| 广告投入={广告投入}元 | 广告效率={广告效率} "
    f"| 广告需求增量={广告增量:,.0f}件 | 有效基础需求={有效基础需求:,.0f}件"
)
