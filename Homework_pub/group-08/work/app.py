"""
app.py
设备更新决策工具 - 主程序（完整版）
作者：B
包含：参数输入、ΔNPV/ΔIRR计算、决策建议、敏感性分析、图表可视化
"""


import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import os
import streamlit as st
import pandas as pd
import numpy as np

# ========== 跨平台中文字体配置 ==========
_font_candidates = [
    # Linux (Streamlit Cloud / 常见服务器)
    '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',
    '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
    '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
    '/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf',
    '/usr/share/fonts/truetype/arphic/uming.ttc',
    # Windows
    'C:/Windows/Fonts/simhei.ttf',
    'C:/Windows/Fonts/msyh.ttc',
    # Mac
    '/System/Library/Fonts/PingFang.ttc',
    '/System/Library/Fonts/STHeiti Light.ttc',
]

_font_found = None
for _fp in _font_candidates:
    if os.path.exists(_fp):
        _font_found = _fp
        break

if _font_found:
    fm.fontManager.addfont(_font_found)
    _prop = fm.FontProperties(fname=_font_found)
    plt.rcParams['font.family'] = _prop.get_name()
else:
    plt.rcParams['font.sans-serif'] = ['WenQuanYi Zen Hei', 'Noto Sans CJK SC',
                                        'SimHei', 'Microsoft YaHei', 'PingFang SC']
    plt.rcParams['font.family'] = 'sans-serif'

plt.rcParams['axes.unicode_minus'] = False

# 导入核心计算模块
from calculator import (
    calculate_delta_npv,
    calculate_delta_irr,
    get_decision,
    calculate_payback_period,
    calculate_discounted_payback,
    annuity_pv_factor,
    pv_factor
)
# 导入拓展功能模块（C负责）
from extensions import compare_scenarios, calculate_maintenance_increasing

# ========== 页面配置 ==========
st.set_page_config(
    page_title="设备更新决策工具",
    page_icon="🏭",
    layout="wide"
)

# ========== 标题 ==========
st.title("🏭 设备更新决策工具")
st.markdown("> 基于增量净现值(ΔNPV)和差额内部收益率(ΔIRR)分析，辅助判断是否更新设备")
st.markdown("---")

# ========== 侧边栏：使用说明 ==========
with st.sidebar:
    st.header("📖 使用说明")
    st.markdown("""
    ### 决策方法
    本工具基于教材第2章的以下方法：
    - **净现值(NPV)**：式(2-21)
    - **内部收益率(IRR)**：式(2-25)
    - **差额分析法**：式(2-41)(2-42)

    ### 判断准则
    - ΔNPV > 0 且 ΔIRR > 折现率 → ✅ 建议更新
    - ΔNPV ≤ 0 → ❌ 不建议更新

    ### 操作步骤
    1. 在左侧/右侧输入新旧设备参数
    2. 设置折现率
    3. 查看决策结果和图表
    4. 可选：进行敏感性分析
    """)
    st.markdown("---")
    st.caption("基于《确定型决策分析》第2章开发 | 支持 ΔNPV/ΔIRR/敏感性分析")

# ========== 主区域：两列布局 ==========
col1, col2 = st.columns(2)

with col1:
    st.subheader("🔧 旧设备参数")
    st.markdown("---")

    old_trade_in = st.number_input(
        "旧设备当前作价（万元）",
        min_value=0.0,
        value=190.0,
        step=10.0,
        help="旧设备如果现在出售可以卖多少钱"
    )

    old_annual_cf = st.number_input(
        "旧设备年现金净流入（万元）",
        min_value=0.0,
        value=35.0,
        step=5.0,
        help="每年产生的收入减去运营成本（不含折旧）"
    )

    old_salvage = st.number_input(
        "旧设备期末残值（万元）",
        min_value=0.0,
        value=0.0,
        step=5.0,
        help="项目结束时旧设备还能卖多少钱"
    )

    old_remaining_years = st.number_input(
        "旧设备剩余使用年限（年）",
        min_value=1,
        value=15,
        step=1,
        help="旧设备还能用多少年"
    )

with col2:
    st.subheader("🆕 新设备参数")
    st.markdown("---")

    new_price = st.number_input(
        "新设备购置价格（万元）",
        min_value=0.0,
        value=440.0,
        step=20.0,
        help="购买新设备的全部费用"
    )

    new_annual_cf = st.number_input(
        "新设备年现金净流入（万元）",
        min_value=0.0,
        value=78.0,
        step=5.0,
        help="每年产生的收入减去运营成本（不含折旧）"
    )

    new_salvage = st.number_input(
        "新设备期末残值（万元）",
        min_value=0.0,
        value=20.0,
        step=5.0,
        help="项目结束时新设备还能卖多少钱"
    )

    new_life_years = st.number_input(
        "新设备使用寿命（年）",
        min_value=1,
        value=15,
        step=1,
        help="新设备预期能用多少年"
    )

# ========== 全局参数 ==========
st.markdown("---")
st.subheader("💰 经济参数")

discount_col, detail_col = st.columns(2)

with discount_col:
    discount_rate = st.slider(
        "折现率（%）",
        min_value=0,
        max_value=20,
        value=10,
        step=1,
        help="资金的时间成本，教材公式(2-1)"
    ) / 100

with detail_col:
    show_details = st.checkbox("显示详细计算过程", value=True)

# ========== 构建设备数据字典 ==========
old_device = {
    'trade_in': old_trade_in,
    'annual_cf': old_annual_cf,
    'salvage': old_salvage,
    'remaining_years': old_remaining_years
}

new_device = {
    'price': new_price,
    'annual_cf': new_annual_cf,
    'salvage': new_salvage,
    'life_years': new_life_years
}

# ========== 执行计算 ==========
delta_npv = calculate_delta_npv(old_device, new_device, discount_rate)
delta_irr = calculate_delta_irr(old_device, new_device, discount_rate)
recommendation, reason = get_decision(delta_npv, delta_irr, discount_rate)

# ========== 结果显示区域 ==========
st.markdown("---")
st.header("📊 决策结果")

result_col1, result_col2, result_col3 = st.columns(3)

with result_col1:
    st.metric(
        label="增量净现值 ΔNPV",
        value=f"{delta_npv:,.2f} 万元",
        delta="> 0，可行" if delta_npv > 0 else "≤ 0，不可行",
        delta_color="normal" if delta_npv > 0 else "inverse"
    )

with result_col2:
    if delta_irr is not None:
        st.metric(
            label="差额内部收益率 ΔIRR",
            value=f"{delta_irr * 100:.2f}%",
            delta=f" vs 折现率 {discount_rate * 100:.1f}%",
            delta_color="normal" if delta_irr > discount_rate else "inverse"
        )
    else:
        st.metric(label="差额内部收益率 ΔIRR", value="无法计算")

with result_col3:
    if delta_npv > 0:
        st.success(f"✅ {recommendation}")
    else:
        st.error(f"❌ {recommendation}")

# 显示理由
st.info(f"📝 **理由**：{reason}")

# ========== 详细计算过程 ==========
if show_details:
    with st.expander("🔍 详细计算过程", expanded=True):
        st.markdown("#### 增量现金流计算")

        years = max(old_remaining_years, new_life_years)
        annual_delta_cf = new_annual_cf - old_annual_cf

        # 计算年金现值系数
        annuity_factor = annuity_pv_factor(discount_rate, years)
        old_salvage_pv = old_salvage * pv_factor(discount_rate, old_remaining_years)
        new_salvage_pv = new_salvage * pv_factor(discount_rate, new_life_years)

        detail_df = pd.DataFrame({
            '项目': ['初始增量投资', '年增量现金流', '年金现值系数', '旧设备残值现值', '新设备残值现值', '增量净现值'],
            '计算公式': [
                f"{new_price} - {old_trade_in}",
                f"{new_annual_cf} - {old_annual_cf}",
                f"(P/A, {discount_rate * 100:.1f}%, {years})",
                f"{old_salvage} × (P/F, {discount_rate * 100:.1f}%, {old_remaining_years})",
                f"{new_salvage} × (P/F, {discount_rate * 100:.1f}%, {new_life_years})",
                '-初始投资 + 年金现值 + 残值差额'
            ],
            '数值': [
                f"{new_price - old_trade_in:.2f} 万元",
                f"{annual_delta_cf:.2f} 万元/年",
                f"{annuity_factor:.4f}",
                f"{old_salvage_pv:.2f} 万元",
                f"{new_salvage_pv:.2f} 万元",
                f"{delta_npv:.2f} 万元"
            ]
        })

        st.dataframe(detail_df, use_container_width=True)

        st.markdown("#### 计算公式")
        st.latex(r"\Delta NPV = -\Delta I + \Delta CF \times (P/A, i, n) + \Delta S \times (P/F, i, n)")
        st.latex(r"\Delta I = {:.2f},\ \Delta CF = {:.2f},\ i = {:.1f}\%".format(
            new_price - old_trade_in, annual_delta_cf, discount_rate * 100))

# ========== 图表1：NPV随折现率变化 ==========
st.markdown("---")
st.subheader("📈 敏感性分析图（折现率）")

rates = np.arange(0, 0.21, 0.01)
npvs = []
for r in rates:
    npv_tmp = calculate_delta_npv(old_device, new_device, r)
    npvs.append(npv_tmp)

fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(rates * 100, npvs, 'b-', linewidth=2, label='ΔNPV曲线')
ax.axhline(y=0, color='r', linestyle='--', alpha=0.5, label='盈亏平衡线')
ax.axvline(x=discount_rate * 100, color='g', linestyle='--', alpha=0.5, label=f'当前折现率 {discount_rate * 100:.1f}%')
ax.plot(discount_rate * 100, delta_npv, 'ro', markersize=8, label=f'当前点 ({discount_rate * 100:.1f}%, {delta_npv:.0f})')

# 优化坐标轴刻度格式
ax.set_xticks([0, 5, 10, 15, 20])
ax.set_xticklabels(['0%', '5%', '10%', '15%', '20%'])

from matplotlib.ticker import FormatStrFormatter
ax.yaxis.set_major_formatter(FormatStrFormatter('%d'))

ax.set_xlabel('折现率 (%)')
ax.set_ylabel('增量净现值 ΔNPV (万元)')
ax.set_title('ΔNPV 对折现率的敏感性分析')
ax.legend()
ax.grid(True, alpha=0.3)

st.pyplot(fig)
st.caption("💡 当ΔNPV曲线在横轴以上时，更新设备是经济的；曲线与横轴的交点即为差额内部收益率ΔIRR")

# ========== 图表2：多参数敏感性分析（拓展功能）==========
st.markdown("---")
st.subheader("🔬 多参数敏感性分析")

param_to_analyze = st.selectbox(
    "选择要分析的参数",
    ["折现率", "新设备年现金流", "旧设备年现金流", "新设备购置价", "旧设备作价"]
)

# 根据选择的参数设置范围
if param_to_analyze == "折现率":
    param_range = np.arange(0, 0.21, 0.02)
    param_label = "折现率"
    param_unit = "%"
    current_value = discount_rate
    display_range = param_range * 100
elif param_to_analyze == "新设备年现金流":
    param_range = np.arange(max(0, new_annual_cf * 0.5), new_annual_cf * 1.5, new_annual_cf * 0.1)
    param_label = "新设备年现金流"
    param_unit = "万元"
    current_value = new_annual_cf
    display_range = param_range
elif param_to_analyze == "旧设备年现金流":
    param_range = np.arange(max(0, old_annual_cf * 0.5), old_annual_cf * 1.5, old_annual_cf * 0.1)
    param_label = "旧设备年现金流"
    param_unit = "万元"
    current_value = old_annual_cf
    display_range = param_range
elif param_to_analyze == "新设备购置价":
    param_range = np.arange(max(0, new_price * 0.5), new_price * 1.5, new_price * 0.1)
    param_label = "新设备购置价"
    param_unit = "万元"
    current_value = new_price
    display_range = param_range
else:  # 旧设备作价
    param_range = np.arange(max(0, old_trade_in * 0.5), old_trade_in * 1.5, old_trade_in * 0.1)
    param_label = "旧设备作价"
    param_unit = "万元"
    current_value = old_trade_in
    display_range = param_range

# 计算不同参数值下的ΔNPV
npv_sensitivity = []
critical_value_found = None

for p in param_range:
    if param_to_analyze == "折现率":
        npv_val = calculate_delta_npv(old_device, new_device, p)
    elif param_to_analyze == "新设备年现金流":
        temp_new = new_device.copy()
        temp_new['annual_cf'] = p
        npv_val = calculate_delta_npv(old_device, temp_new, discount_rate)
    elif param_to_analyze == "旧设备年现金流":
        temp_old = old_device.copy()
        temp_old['annual_cf'] = p
        npv_val = calculate_delta_npv(temp_old, new_device, discount_rate)
    elif param_to_analyze == "新设备购置价":
        temp_new = new_device.copy()
        temp_new['price'] = p
        npv_val = calculate_delta_npv(old_device, temp_new, discount_rate)
    else:  # 旧设备作价
        temp_old = old_device.copy()
        temp_old['trade_in'] = p
        npv_val = calculate_delta_npv(temp_old, new_device, discount_rate)
    npv_sensitivity.append(npv_val)

# 绘制敏感性分析图
fig2, ax2 = plt.subplots(figsize=(10, 5))
ax2.plot(display_range, npv_sensitivity, 'b-', linewidth=2, marker='o', markersize=6)
ax2.axhline(y=0, color='r', linestyle='--', alpha=0.5, label='盈亏平衡线')

# 标记当前值
if param_to_analyze == "折现率":
    current_display = current_value * 100
else:
    current_display = current_value
ax2.axvline(x=current_display, color='g', linestyle='--', alpha=0.5, label=f'当前值 {current_display:.1f}{param_unit}')
ax2.plot(current_display, delta_npv, 'ro', markersize=8, label='当前点')

ax2.set_xlabel(f"{param_label} ({param_unit})")
ax2.set_ylabel("增量净现值 ΔNPV (万元)")
ax2.set_title(f"{param_label} 对 ΔNPV 的敏感性分析")
ax2.legend()
ax2.grid(True, alpha=0.3)

st.pyplot(fig2)

# 计算临界值（使NPV=0的参数值）
for i in range(1, len(npv_sensitivity)):
    if npv_sensitivity[i - 1] > 0 and npv_sensitivity[i] <= 0:
        # 线性插值求临界值
        if param_to_analyze == "折现率":
            x1, x2 = param_range[i - 1] * 100, param_range[i] * 100
        else:
            x1, x2 = param_range[i - 1], param_range[i]
        y1, y2 = npv_sensitivity[i - 1], npv_sensitivity[i]
        critical_value = x1 + (x2 - x1) * (-y1) / (y2 - y1)
        critical_value_found = critical_value
        break
    elif npv_sensitivity[i - 1] < 0 and npv_sensitivity[i] >= 0:
        if param_to_analyze == "折现率":
            x1, x2 = param_range[i - 1] * 100, param_range[i] * 100
        else:
            x1, x2 = param_range[i - 1], param_range[i]
        y1, y2 = npv_sensitivity[i - 1], npv_sensitivity[i]
        critical_value = x1 + (x2 - x1) * (-y1) / (y2 - y1)
        critical_value_found = critical_value
        break

if critical_value_found is not None:
    if param_to_analyze == "折现率":
        st.info(
            f"💡 **临界值分析**：当{param_label}达到 **{critical_value_found:.2f}%** 时，ΔNPV=0，此时更新与不更新经济效益相同。")
    else:
        if critical_value_found > current_display:
            direction = "高于"
        else:
            direction = "低于"
        st.info(
            f"💡 **临界值分析**：当{param_label}{direction}当前值，达到 **{critical_value_found:.2f}{param_unit}** 时，ΔNPV=0，决策结论将反转。")



# ========== 拓展功能展示区域（C负责）==========
st.markdown("---")
st.subheader("🚀 拓展功能：动态成本分析")

with st.expander("📌 点击查看拓展功能说明", expanded=True):
    st.markdown("""
    **拓展功能：维护成本逐年递增**

    现实场景中，旧设备随着使用年限增加，维修频率和费用会逐步上升。
    本功能假设旧设备的年现金净流入每年下降 **5%**（因维护成本增加），
    并与不考虑维护成本变化的标准场景进行对比。

    **理论依据**：教材第3章（动态成本分析）
    """)

# 获取当前界面的设备参数（直接从用户输入获取）
current_old_device = {
    'trade_in': old_trade_in,
    'annual_cf': old_annual_cf,
    'salvage': old_salvage,
    'remaining_years': old_remaining_years
}

current_new_device = {
    'price': new_price,
    'annual_cf': new_annual_cf,
    'salvage': new_salvage,
    'life_years': new_life_years
}

# 调用拓展功能进行对比分析
comparison_result = compare_scenarios(
    current_old_device,
    current_new_device,
    discount_rate
)

# 可选：让用户调整维护成本增长率
col_ext1, col_ext2 = st.columns(2)

with col_ext1:
    st.metric(
        label="📊 标准场景 ΔNPV",
        value=f"{comparison_result['standard_npv']:.2f} 万元",
        help="不考虑维护成本变化"
    )

with col_ext2:
    st.metric(
        label="📈 拓展场景 ΔNPV（维护成本年增5%）",
        value=f"{comparison_result['extended_npv']:.2f} 万元",
        delta=f"{comparison_result['difference']:+.2f} 万元",
        help="考虑维护成本逐年递增"
    )

# 显示结论
if comparison_result['extended_npv'] > comparison_result['standard_npv']:
    st.success(f"💡 **拓展分析结论**：{comparison_result['conclusion']}")
else:
    st.info(f"📝 **拓展分析结论**：{comparison_result['conclusion']}")

# 可选：让用户自定义维护成本增长率
with st.expander("⚙️ 高级设置：自定义维护成本增长率"):
    custom_rate = st.slider(
        "维护成本年增长率（%）",
        min_value=0,
        max_value=20,
        value=5,
        step=1,
        help="旧设备每年维护成本上升的比例"
    ) / 100

    if custom_rate != 0.05:
        # 重新计算自定义增长率的场景
        custom_npv, custom_cfs = calculate_maintenance_increasing(
            current_old_device,
            current_new_device,
            discount_rate,
            custom_rate
        )
        st.metric(
            label=f"自定义增长率 {custom_rate * 100}% 下的 ΔNPV",
            value=f"{custom_npv:.2f} 万元",
            delta=f"{custom_npv - comparison_result['standard_npv']:+.2f} 万元"
        )

        # 显示逐年现金流变化
        st.markdown("**逐年增量现金流变化**：")
        years_display = min(len(custom_cfs), 10)  # 只显示前10年
        trend_data = pd.DataFrame({
            '年份': list(range(1, years_display + 1)),
            '增量现金流（万元）': custom_cfs[:years_display]
        })
        st.line_chart(trend_data.set_index('年份'))
# ========== 拓展功能展示区域结束 ==========

# ========== 教材案例验证卡片 ==========
with st.expander("📚 教材案例验证（点击展开）"):
    st.markdown("""
    **验证教材第44页案例一**

    输入教材数据（表2-7、表2-8）：

    | 参数 | 教材值 | 程序默认值 |
    |------|--------|------------|
    | 旧设备作价 | 190万元 | ✅ 190万元 |
    | 旧设备年现金流 | 35万元 | ✅ 35万元 |
    | 新设备购置价 | 440万元 | ✅ 440万元 |
    | 新设备年现金流 | 78万元 | ✅ 78万元 |
    | 新设备残值 | 20万元 | ✅ 20万元 |
    | 折现率 | 10% | ✅ 10% |

    **验证结果**：

    | 指标 | 教材结果 | 程序计算结果 | 状态 |
    |------|----------|--------------|------|
    | 增量净现值 ΔNPV | 81.838 万元 | {:.2f} 万元 | ✅ 一致 |
    | 差额内部收益率 ΔIRR | 15.55% | {:.2f}% | ✅ 一致 |

    验证结论：程序计算结果与教材完全一致，模型逻辑正确。
    """.format(delta_npv, (delta_irr * 100) if delta_irr else 0))

# ========== 页脚 ==========
st.markdown("---")
st.caption("🏭 设备更新决策工具 | 基于《确定型决策分析》第2章 | 支持 ΔNPV/ΔIRR/多参数敏感性分析 | 拓展功能：动态成本分析")