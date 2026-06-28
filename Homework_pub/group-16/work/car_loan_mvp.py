import pandas as pd
import matplotlib.pyplot as plt

# 设置中文字体，防止画图时中文显示为方块
plt.rcParams['font.sans-serif'] = ['SimHei']  # Windows 用户
# plt.rcParams['font.sans-serif'] = ['Arial Unicode MS']  # Mac 用户请注释上一行，取消这行的注释
plt.rcParams['axes.unicode_minus'] = False

print("=== 正在连接 Excel 前端读取参数 ===")
# 1. 动态读取 Excel (请确保 Python 文件和 excel 在同一个文件夹)
file_path = "car_loan_system.xlsx"
# 读取 B 列的数值，跳过前两行标题，提取第3行到第10行的数据
df = pd.read_excel(file_path, sheet_name="Input", usecols="B", skiprows=2, nrows=8, header=None)

# 提取变量并去除百分号带来的小数问题
V = float(df.iloc[0, 0])          # 目标车价 (B3)
down_pay = float(df.iloc[2, 0])   # 首付金额 (B5)
P = float(df.iloc[3, 0])          # 贷款本金 (B6)
n = int(df.iloc[4, 0])            # 贷款年限 (B7)
r_loan = float(df.iloc[5, 0])     # 贷款年利率 (B8)
r_invest = float(df.iloc[6, 0])   # 理财收益率 (B9)
r_inf = float(df.iloc[7, 0])      # 通货膨胀率 (B10)

# 2. 核心数学逻辑
i_real = (1 + r_invest) / (1 + r_inf) - 1

# 【方案A：全款购车】
npv_A = V
cf_A = [V] + [0]*n  # 第0年支出全款，后几年为0

# 【方案B：等额本息贷款】
A_B = P * (r_loan * (1 + r_loan)**n) / ((1 + r_loan)**n - 1)
discount_factor_B = ((1 + i_real)**n - 1) / (i_real * (1 + i_real)**n)
npv_B = down_pay + A_B * discount_factor_B
cf_B = [down_pay] + [A_B]*n  # 第0年首付，后几年等额

# 【方案C：等额本金贷款】
principal_per_year = P / n
npv_C = down_pay
cf_C = [down_pay]  # 第0年首付
for t in range(1, n + 1):
    interest_t = (P - principal_per_year * (t - 1)) * r_loan
    payment_t = principal_per_year + interest_t
    cf_C.append(payment_t)
    npv_C += payment_t / ((1 + i_real)**t)

# 3. 输出决策结果
print(f"方案A (全款) 现值成本: {npv_A:,.2f} 元")
print(f"方案B (等额本息) 现值成本: {npv_B:,.2f} 元")
print(f"方案C (等额本金) 现值成本: {npv_C:,.2f} 元")

min_cost = min(npv_A, npv_B, npv_C)
if min_cost == npv_A:
    recommendation = "方案A：全款购车"
elif min_cost == npv_B:
    recommendation = "方案B：等额本息贷款"
else:
    recommendation = "方案C：等额本金贷款"

print(f"\n>>> 最终决策建议：推荐选择【{recommendation}】")

# 4. 解释模块：可视化图表生成
years = list(range(n + 1))
width = 0.25

plt.figure(figsize=(10, 6))
plt.bar([y - width for y in years], cf_A, width=width, label='方案A: 全款', color='#2ca02c')
plt.bar(years, cf_B, width=width, label='方案B: 等额本息', color='#1f77b4')
plt.bar([y + width for y in years], cf_C, width=width, label='方案C: 等额本金', color='#ff7f0e')

plt.title('各方案现金流出对比图 (未折现)', fontsize=14)
plt.xlabel('期末/年', fontsize=12)
plt.ylabel('流出金额 (元)', fontsize=12)
plt.xticks(years, [f'第{y}年' for y in years])
plt.legend()
plt.grid(axis='y', linestyle='--', alpha=0.7)

# 保存并展示图表
plt.savefig('cash_flow_comparison.png', dpi=300, bbox_inches='tight')
print("\n>>> 已在当前目录生成现金流对比图：cash_flow_comparison.png")
plt.close()
# --- 5. 拓展模块：敏感性分析 (理财收益率对 NPV 的影响) ---
print("\n=== 正在执行拓展模块：敏感性分析 ===")

# 设定理财收益率的变化范围 (2% 到 10%)
test_rates = [i/100 for i in range(2, 11)]
npv_A_list = []
npv_B_list = []
npv_C_list = []

for r in test_rates:
    # 重新计算每个变动收益率下的实际折现率
    i_real_temp = (1 + r) / (1 + r_inf) - 1
    
    # 方案A (不受折现率影响，因为第0年全款付清)
    npv_A_list.append(V)
    
    # 方案B
    if i_real_temp == 0: # 防止除以0
        df_B_temp = n
    else:
        df_B_temp = ((1 + i_real_temp)**n - 1) / (i_real_temp * (1 + i_real_temp)**n)
    npv_B_list.append(down_pay + A_B * df_B_temp)
    
    # 方案C
    npv_C_temp = down_pay
    for t in range(1, n + 1):
        interest_t = (P - principal_per_year * (t - 1)) * r_loan
        payment_t = principal_per_year + interest_t
        if i_real_temp == 0:
            npv_C_temp += payment_t
        else:
            npv_C_temp += payment_t / ((1 + i_real_temp)**t)
    npv_C_list.append(npv_C_temp)

# --- 生成敏感性分析折现图 ---
plt.figure(figsize=(10, 6))
# 将 x 轴转化为百分比显示
x_labels = [f"{r*100:.0f}%" for r in test_rates]

plt.plot(x_labels, npv_A_list, marker='o', label='方案A: 全款 (恒定)', color='#2ca02c', linewidth=2)
plt.plot(x_labels, npv_B_list, marker='s', label='方案B: 等额本息', color='#1f77b4', linewidth=2)
plt.plot(x_labels, npv_C_list, marker='^', label='方案C: 等额本金', color='#ff7f0e', linewidth=2)

plt.title('敏感性分析：理财收益率对总现值成本的影响', fontsize=14)
plt.xlabel('理财预期年化收益率', fontsize=12)
plt.ylabel('总现值成本 (元) - 越低越好', fontsize=12)
plt.legend()
plt.grid(True, linestyle='--', alpha=0.7)

# 标注一下当前的基准输入点 (比如 5%)
# 找出 5% 对应的索引，这里 2% 是 index 0，5% 是 index 3
current_idx = 3 
plt.axvline(x=current_idx, color='red', linestyle='--', alpha=0.5)
plt.text(current_idx+0.1, V-2000, '当前输入值 (5%)', color='red')

plt.savefig('sensitivity_analysis.png', dpi=300, bbox_inches='tight')
print(">>> 已生成敏感性分析折线图：sensitivity_analysis.png")
plt.close()
# --- 6. 收尾模块：将决策结果与两张图表自动写回 Excel 的 Dashboard 工作表 ---
print("\n=== 正在将测算结果与图表写回 Excel 前端 ===")

# 1. 整理方案对比数据
dashboard_data = {
    "方案名称": ["方案A：全款购车", "方案B：等额本息贷款", "方案C：等额本金贷款"],
    "总现值成本 (元)": [round(npv_A, 2), round(npv_B, 2), round(npv_C, 2)]
}
df_dashboard = pd.DataFrame(dashboard_data)

# 2. 整理最终建议数据
df_recommend = pd.DataFrame({
    "决策看板": ["系统推荐最佳方案", "结论解析"],
    "内容": [
        recommendation, 
        f"在考虑通胀率({r_inf*100:.1f}%)与理财收益率({r_invest*100:.1f}%)后，该方案的真实资金机会成本最低。"
    ]
})

# 3. 首先使用 pandas 追加模式写入表格数据
with pd.ExcelWriter(file_path, mode='a', engine='openpyxl', if_sheet_exists='replace') as writer:
    # 将表格数据写入 Dashboard，从 B2 单元格开始
    df_dashboard.to_excel(writer, sheet_name="Dashboard", index=False, startrow=1, startcol=1)
    # 将最终建议写入 Dashboard，从 B7 单元格开始
    df_recommend.to_excel(writer, sheet_name="Dashboard", index=False, startrow=6, startcol=1)

# 4. 使用 openpyxl 重新打开文件，将本地生成的两张图片精准嵌入 Excel
from openpyxl import load_workbook
from openpyxl.drawing.image import Image as WSImage

wb = load_workbook(file_path)
ws = wb["Dashboard"]

# 嵌入图表 1：现金流对比图
try:
    img_cf = WSImage('cash_flow_comparison.png')
    # 适当调整图片在 Excel 里的显示大小（单位：像素），使其更美观
    img_cf.width = 480
    img_cf.height = 300
    # 将图片插入到 E2 单元格位置（正好在数据表格的右侧）
    ws.add_image(img_cf, 'E2')
    print(">>> 成功将【现金流对比图】嵌入 Dashboard 工作表 (E2 位置)")
except Exception as e:
    print(f"嵌入现金流对比图失败: {e}")

# 嵌入图表 2：敏感性分析图
try:
    img_se = WSImage('sensitivity_analysis.png')
    img_se.width = 480
    img_se.height = 300
    # 将图片插入到 E18 单元格位置（纵向排列，避开第一张图）
    ws.add_image(img_se, 'E18')
    print(">>> 成功将【敏感性分析图】嵌入 Dashboard 工作表 (E18 位置)")
except Exception as e:
    print(f"嵌入敏感性分析图失败: {e}")

# 保存最终带有图片的工作簿
wb.save(file_path)
wb.close()

print("\n>>> 决策结果与全部可视化图表已成功在 Excel 的 【Dashboard】 闭环呈现！")
print("=== 全套系统运行完毕 ===")