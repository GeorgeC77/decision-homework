@echo off
chcp 65001 >nul
echo ==============================================
echo         项目投资时机决策模拟器
echo ==============================================
echo.

:: 检查Python是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo 错误: 未找到Python，请先安装Python 3.8+版本
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)

:: 检查依赖是否安装
echo 正在检查依赖...
python -c "import streamlit, numpy, pandas, plotly" >nul 2>&1
if %errorlevel% neq 0 (
    echo 正在安装依赖包...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo 错误: 依赖安装失败
        pause
        exit /b 1
    )
)

:: 启动应用
echo 正在启动应用...
start "" http://localhost:8501
streamlit run app.py --server.port 8501

pause