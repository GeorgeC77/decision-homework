import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# 构造现金流：初始投资 I0=1000，第10年末一次性回收5000
# 使 NPV 曲线有明显的向下凸形状（类似教材示意图）
I0 = 1000
CF_final = 5000
n = 10

def npv(i):
    if i == 0:
        return -I0 + CF_final
    return -I0 + CF_final / ((1 + i) ** n)

# 求 IRR
irr = (CF_final / I0) ** (1 / n) - 1
print(f"IRR ≈ {irr:.2%}")

# 生成曲线数据（x 范围更大，让横轴下方部分更长）
x_max = irr * 3.0
i_vals = np.linspace(0, x_max, 800)
npv_vals = np.array([npv(i) for i in i_vals])

# 创建图形
fig, ax = plt.subplots(figsize=(16, 6), dpi=150)

# 绘制 NPV 曲线（黑色，稍粗）
ax.plot(i_vals, npv_vals, color='black', linewidth=2.0)

# 绘制横轴参考线（y=0）
ax.axhline(y=0, color='black', linewidth=1.0)

# 坐标轴范围（扁平比例，压缩上下边距）
y_max = npv_vals.max() * 1.05
y_min = npv_vals.min() * 1.15
ax.set_xlim(-0.01, x_max)
ax.set_ylim(y_min, y_max)

# 隐藏刻度
ax.set_xticks([])
ax.set_yticks([])

# 添加箭头
ax.annotate('', xy=(x_max, 0), xytext=(0, 0),
            arrowprops=dict(arrowstyle='->', color='black', lw=1.5))
ax.annotate('', xy=(0, y_max), xytext=(0, y_min),
            arrowprops=dict(arrowstyle='->', color='black', lw=1.5))

# 隐藏边框并限制 spine 范围
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['bottom'].set_position(('data', 0))
ax.spines['left'].set_position(('data', 0))
ax.spines['bottom'].set_bounds(0, x_max)
ax.spines['left'].set_bounds(y_min, y_max)

# 坐标轴标签（字号大）
ax.set_xlabel(r'$i_0$', fontsize=40, loc='right')
ax.set_ylabel(r'$NPV$', fontsize=40, loc='top')

# 原点标注 O（横轴下方，避免重叠）
ax.text(-0.01, y_min * 0.35, r'$O$', fontsize=36, ha='center', va='center')

# IRR 交点标注 i_0^*（横轴下方，避免重叠）
ax.text(irr, y_min * 0.35, r'$i_0^*$', fontsize=36, ha='center', va='center')

# 标题
ax.set_title(r'净现值与折现率的关系图', fontsize=44, pad=15)

plt.tight_layout()
plt.savefig('npv_irr_chart.png', dpi=300, bbox_inches='tight', facecolor='white')
print("图表已保存为 npv_irr_chart.png")
