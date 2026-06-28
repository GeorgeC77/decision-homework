import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# 定义参数（固定成本大，区域面积大）
F = 350   # 固定成本
P = 10    # 单价（收入线斜率）
V = 6     # 单位变动成本（总成本线斜率）

# 计算盈亏平衡点
Q_E = F / (P - V)
S_E = P * Q_E

# 产量范围
Q_max = Q_E * 2.0
Q = np.linspace(0, Q_max, 500)

# 计算各线
TC = F + V * Q
S = P * Q

# 创建图形（扁平比例）
fig, ax = plt.subplots(figsize=(16, 6), dpi=150)

# 绘制固定成本F（红色虚线）
ax.axhline(y=F, color='#C0504D', linestyle='--', linewidth=2.0, label=r'固定成本$F$')

# 绘制总成本C（深蓝色实线）
ax.plot(Q, TC, color='#1F4E79', linewidth=2.2, label=r'总成本$C$')

# 绘制销售收入S（绿色实线）
ax.plot(Q, S, color='#2E8B57', linewidth=2.2, label=r'收入$S$')

# 绘制盈亏平衡点BEP
ax.plot(Q_E, S_E, 'o', color='#B8860B', markersize=10, zorder=5)
ax.annotate(r'$\mathrm{BEP}\ (Q_E)$', xy=(Q_E, S_E), xytext=(Q_E, S_E + 120),
            fontsize=28, ha='center', color='#B8860B', fontweight='bold',
            arrowprops=dict(arrowstyle='-', color='#B8860B', lw=1.2))

# 从BEP向坐标轴画虚线
ax.plot([Q_E, Q_E], [0, S_E], color='#B8860B', linestyle=':', linewidth=1.5)
ax.plot([0, Q_E], [S_E, S_E], color='#B8860B', linestyle=':', linewidth=1.5)

# 填充亏损区（BEP左侧，S < TC）
ax.fill_between(Q, TC, S, where=(Q < Q_E), color='#C0504D', alpha=0.12)
# 填充利润区（BEP右侧，S > TC）
ax.fill_between(Q, TC, S, where=(Q > Q_E), color='#2E8B57', alpha=0.12)

# 亏损区文字：放在图左侧偏上，箭头指向区域内部
q_loss_arr = Q_E * 0.35
tc_loss_arr = F + V * q_loss_arr
s_loss_arr = P * q_loss_arr
y_loss_arr = s_loss_arr * 0.55 + tc_loss_arr * 0.45
ax.annotate(r'亏损区', xy=(q_loss_arr, y_loss_arr),
            xytext=(0.08, 0.58), textcoords='axes fraction',
            fontsize=36, color='#C0504D', fontweight='bold',
            ha='center', va='center',
            arrowprops=dict(arrowstyle='->', color='#C0504D', lw=2.0,
                           connectionstyle='arc3,rad=0.1'))

# 利润区文字：放在图右侧偏上，箭头指向区域内部
q_profit_arr = Q_E * 1.4
tc_profit_arr = F + V * q_profit_arr
s_profit_arr = P * q_profit_arr
y_profit_arr = s_profit_arr * 0.55 + tc_profit_arr * 0.45
ax.annotate(r'利润区', xy=(q_profit_arr, y_profit_arr),
            xytext=(0.85, 0.90), textcoords='axes fraction',
            fontsize=36, color='#2E8B57', fontweight='bold',
            ha='center', va='center',
            arrowprops=dict(arrowstyle='->', color='#2E8B57', lw=2.0,
                           connectionstyle='arc3,rad=0.1'))

# 坐标轴范围（确保利润区填充完整显示）
y_max = P * Q_max * 1.05
ax.set_xlim(0, Q_max)
ax.set_ylim(0, y_max)

# 隐藏刻度数字
ax.set_xticks([])
ax.set_yticks([])

# 坐标轴标签放在箭头末端
ax.set_xlabel(r'$Q$', fontsize=28, loc='right')
ax.set_ylabel(r'金额', fontsize=28, loc='top')

ax.set_title(r'盈亏平衡图示', fontsize=36, color='#B8860B', fontweight='bold', pad=18)

# 图例
ax.legend(loc='upper left', fontsize=22, frameon=False, ncol=3)

# 添加箭头（在原点）
ax.annotate('', xy=(Q_max, 0), xytext=(0, 0),
            arrowprops=dict(arrowstyle='->', color='black', lw=2.0))
ax.annotate('', xy=(0, y_max), xytext=(0, 0),
            arrowprops=dict(arrowstyle='->', color='black', lw=2.0))

# 隐藏顶部和右侧边框
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)

# 将底部和左侧 spine 移到原点，并限制范围避免箭头外出线段
ax.spines['bottom'].set_position(('data', 0))
ax.spines['left'].set_position(('data', 0))
ax.spines['bottom'].set_bounds(0, Q_max)
ax.spines['left'].set_bounds(0, y_max)

plt.tight_layout()
plt.savefig('breakeven_chart.png', dpi=300, bbox_inches='tight', facecolor='white')
print("图表已保存为 breakeven_chart.png")
