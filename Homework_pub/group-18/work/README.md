# 奶茶新品定价与盈亏平衡决策系统

> 智能决策理论与方法 · 第 2 章作业 · 方向二
> 基于"确定型决策分析 - 盈亏决策分析（量本利分析）"
> 技术栈：Python · Streamlit · scipy · matplotlib

---

## 一、项目简介

本程序帮助奶茶店主在新品上市前确定**最优售价 P\***，并给出"接受 / 谨慎接受 / 拒绝上市"的三色决策建议。

**核心方法**：基于第 2 章盈亏决策分析（CVP），在课本线性 BEP 基础上加入 3 项现实拓展：

1. **非线性需求**：`Q(P) = a − bP`（售价升级为决策变量）
2. **规模经济**：`v(Q) = v₀·(Q/Q₀)^(−k)`（单位成本随销量下降）
3. **敏感性分析**：龙卷风图展示各参数 ±20% 对最优利润的影响排序

---

## 二、文件清单

| 文件 | 说明 |
|---|---|
| `app.py` | Streamlit 主程序（约 340 行，单文件） |
| `requirements.txt` | Python 依赖列表 |
| `verify.xlsx` | 手算验证 Excel（4 个 Sheet，与程序输出对照） |
| `README.md` | 本文件，运行说明 |

---

## 三、环境要求

- **Python ≥ 3.9**（开发环境为 3.14.2）
- **操作系统**：Windows / macOS / Linux 均可（中文字体配置针对 Windows，其他系统首次运行图表中文可能显示为方块，详见第六节）
- **网络**：首次安装依赖需联网

---

## 四、运行步骤（Windows + PowerShell）

### 方式 A：虚拟环境（推荐，最干净）

在 PowerShell 中进入解压后的`程序文件`目录，依次执行：

```powershell
# 1. 创建虚拟环境（首次运行）
python -m venv venv

# 2. 激活虚拟环境
.\venv\Scripts\Activate.ps1
# 若提示执行策略受限，先运行（仅当前会话生效）：
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

# 3. 安装依赖
pip install -r requirements.txt
# 若下载慢，使用清华镜像：
# pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 4. 启动程序
streamlit run app.py
```

启动后浏览器自动打开 `http://localhost:8501`，按 `Ctrl+C` 停止程序。

> 进入目录的快捷方法：在文件资源管理器中打开`程序文件`目录 → 地址栏输入 `powershell` 回车，即可在当前目录直接打开 PowerShell。

### 方式 B：直接用系统 Python（更快，但会装入全局环境）

```powershell
pip install -r requirements.txt
streamlit run app.py
```

---

## 五、快速验证（30 秒判断程序是否正常）

启动后在侧边栏使用**默认参数**（F=5000, v₀=4, a=4000, b=200, k=0.1, Q₀=2000, π_target=3000），主界面应显示：

| 指标 | 预期值 |
|---|---|
| 最优售价 P\* | ≈ 11.84 元/杯 |
| 对应月销量 Q\* | ≈ 1633 杯/月 |
| 最大月利润 π\* | ≈ 7661 元/月 |
| 决策建议 | 🟢 接受上市 |

**退化测试**：将 k 调整为 0、需求模式选"线性"，输入 P=12 直接读图，应看到 BEP=625 杯、π=7800 元（与课本公式手算一致）。

---

## 六、常见问题

| 问题 | 解决办法 |
|---|---|
| 提示 `streamlit: command not found` | 依赖未装好，重新运行 `pip install -r requirements.txt` |
| 浏览器没自动打开 | 手动访问终端中显示的 `http://localhost:8501` |
| 图表中文显示为方块 | macOS/Linux 用户需安装中文字体（如 `Noto Sans CJK`），或修改 `app.py` 第 20 行字体列表 |
| 端口 8501 被占用 | 改用其他端口：`streamlit run app.py --server.port 8502` |
| `ModuleNotFoundError: No module named 'scipy'` | 同上，依赖未装全，重装 requirements.txt |

---

## 七、五大模块对应

| 模块 | 实现位置 | 功能 |
|---|---|---|
| 输入模块 | `app.py` 侧边栏 `st.sidebar` | 9 个交互控件接收用户参数 |
| 计算模块 | `demand()` / `unit_var_cost()` / `profit()` / `find_optimal_price()` 等纯函数 | 求 BEP、利润、最优定价 |
| 推荐模块 | 主区两行 `st.metric` + `st.success/warning/error` | 输出关键指标 + 三色决策建议 |
| 解释模块 | 4 个 Tab（课本 BEP 图 / 利润曲线 / 对照表 / 龙卷风图） | 图表 + 文字解读 |
| 验证模块 | 底部 `st.expander("📋 手算 / Excel 验证")` | 课本例 2-7 复现 + 奶茶场景退化验证 |

---

## 八、停止与退出

- **停止程序**：在 PowerShell 窗口按 `Ctrl + C`
- **退出虚拟环境**：`deactivate`
