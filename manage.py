"""
作业门户统一管理脚本
功能：
  1. 为每个已提交的作业启动独立的 Streamlit 服务
  2. 启动 FastAPI 门户网站
  3. 保持学生原文件不动（只读）

用法：
  env_Lecture/Scripts/python.exe manage.py start   # 启动全部服务
  env_Lecture/Scripts/python.exe manage.py stop    # 停止全部服务
  env_Lecture/Scripts/python.exe manage.py status  # 查看运行状态
"""
import subprocess
import sys
import os
import signal
import time
import json

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PID_FILE = os.path.join(BASE_DIR, ".service_pids.json")
PYTHON = os.path.join(BASE_DIR, "env_Lecture", "Scripts", "python.exe")
STREAMLIT = os.path.join(BASE_DIR, "env_Lecture", "Scripts", "streamlit.exe")
UVICORN = os.path.join(BASE_DIR, "env_Lecture", "Scripts", "uvicorn.exe")

# 21 个组配置（端口 = 8500 + 组号）
GROUPS = {}
for i in range(1, 22):
    GROUPS[i] = {"port": 8500 + i, "path": None, "app_file": None}

# 已提交的组（学生原文件路径，严禁修改）
# app_file 为 None 表示不是 Streamlit，不需要启动服务

# 第1组：Streamlit
GROUPS[1]["path"]  = "Homework_pub/group-01/work"
GROUPS[1]["app_file"] = "app3.py"

# 第2组：Streamlit
GROUPS[2]["path"]  = "Homework_pub/group-02/work"
GROUPS[2]["app_file"] = "app.py"

# 第3组：HTML
GROUPS[3]["path"]  = "Homework_pub/group-03/work"
GROUPS[3]["app_file"] = None

# 第4组：Streamlit
GROUPS[4]["path"]  = "Homework_pub/group-04/work"
GROUPS[4]["app_file"] = "app主程序.py"

# 第5组：HTML
GROUPS[5]["path"]  = "Homework_pub/group-05/work"
GROUPS[5]["app_file"] = None

# 第6组：HTML
GROUPS[6]["path"]  = "Homework_pub/group-06/work"
GROUPS[6]["app_file"] = None

# 第7组：Streamlit（已更新为最新版）
GROUPS[7]["path"]  = "Homework_pub/group-07/work"
GROUPS[7]["app_file"] = "app.py"

# 第8组：Streamlit
GROUPS[8]["path"]  = "Homework_pub/group-08/work"
GROUPS[8]["app_file"] = "app.py"

# 第9组：Streamlit
GROUPS[9]["path"]  = "Homework_pub/group-09/work"
GROUPS[9]["app_file"] = "app.py"

# 第10组：Streamlit
GROUPS[10]["path"] = "Homework_pub/group-10/work"
GROUPS[10]["app_file"] = "app.py"

# 第11组：Streamlit
GROUPS[11]["path"] = "Homework_pub/group-11/work"
GROUPS[11]["app_file"] = "app.py"

# 第12组：Streamlit
GROUPS[12]["path"] = "Homework_pub/group-12/work"
GROUPS[12]["app_file"] = "decision_app.py"

# 第13组：Streamlit
GROUPS[13]["path"] = "Homework_pub/group-13/work"
GROUPS[13]["app_file"] = "app.py"

# 第14组：HTML
GROUPS[14]["path"] = "Homework_pub/group-14"
GROUPS[14]["app_file"] = None

# 第15组：Streamlit
GROUPS[15]["path"] = "Homework_pub/group-15/work"
GROUPS[15]["app_file"] = "个人理财与贷款决策助手项目.py"

# 第16组：纯Python
GROUPS[16]["path"] = "Homework_pub/group-16/work"
GROUPS[16]["app_file"] = None

# 第17组：Streamlit
GROUPS[17]["path"] = "Homework_pub/group-17/work"
GROUPS[17]["app_file"] = "决策.py"

# 第18组：Streamlit
GROUPS[18]["path"] = "Homework_pub/group-18/work"
GROUPS[18]["app_file"] = "app.py"

# 第19组：Streamlit
GROUPS[19]["path"] = "Homework_pub/group-19/work"
GROUPS[19]["app_file"] = "app_price2.py"

# 第20组：Streamlit
GROUPS[20]["path"] = "Homework_pub/group-20"
GROUPS[20]["app_file"] = "app_enhanced.py"

# 第21组：Streamlit
GROUPS[21]["path"] = "Homework_pub/group-21/work"
GROUPS[21]["app_file"] = "app.py"

def save_pids(pids):
    with open(PID_FILE, "w") as f:
        json.dump(pids, f)

def load_pids():
    if not os.path.exists(PID_FILE):
        return {}
    with open(PID_FILE) as f:
        return json.load(f)

def start():
    pids = {}
    os.chdir(BASE_DIR)

    # 1. 启动各组 Streamlit（仅已提交且有 app_file 的组）
    for gid, cfg in GROUPS.items():
        if not cfg["path"]:
            continue
        
        app_file = cfg["app_file"]
        app_dir = os.path.join(BASE_DIR, cfg["path"])
        
        # 第1组特殊处理：子目录有乱码，动态查找 app3.py
        if gid == 1 and app_file is None:
            import glob
            candidates = glob.glob(os.path.join(app_dir, "*", "app3.py"))
            if candidates:
                app_path = candidates[0]
            else:
                print(f"[跳过] 第{gid}组未找到入口文件")
                continue
        elif app_file is None:
            continue
        else:
            app_path = os.path.join(app_dir, app_file)
        
        if not os.path.exists(app_path):
            print(f"[警告] 第{gid}组入口文件不存在: {app_path}")
            continue
        
        cmd = [
            STREAMLIT, "run", app_path,
            "--server.port", str(cfg["port"]),
            "--server.address", "0.0.0.0",
            "--server.headless", "true",
            "--server.enableCORS", "false",
            "--server.enableXsrfProtection", "false",
        ]
        print(f"[启动] 第{gid}组 Streamlit -> port {cfg['port']}")
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        pids[f"group_{gid}"] = proc.pid
        time.sleep(1)  # 避免同时启动导致端口冲突

    # 2. 启动 FastAPI 门户
    portal_cmd = [UVICORN, "portal.main:app", "--host", "0.0.0.0", "--port", "8088"]
    print("[启动] FastAPI 门户 -> http://localhost:8088")
    portal_proc = subprocess.Popen(portal_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pids["portal"] = portal_proc.pid

    save_pids(pids)
    print("\n[OK] 全部服务已启动！")
    print("   门户网站：http://localhost:8088")
    for gid, cfg in GROUPS.items():
        if cfg["path"] and cfg["app_file"]:
            print(f"   第{gid}组：http://localhost:{cfg['port']}")

def stop():
    pids = load_pids()
    if not pids:
        print("没有运行中的服务。")
        return

    for name, pid in pids.items():
        try:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/F", "/PID", str(pid), "/T"], capture_output=True)
            else:
                os.kill(pid, signal.SIGTERM)
            print(f"[停止] {name} (PID {pid})")
        except Exception as e:
            print(f"[警告] 停止 {name} 失败: {e}")

    if os.path.exists(PID_FILE):
        os.remove(PID_FILE)
    print("\n[OK] 全部服务已停止。")

def status():
    pids = load_pids()
    if not pids:
        print("没有运行中的服务。")
        return
    print("运行中的服务：")
    for name, pid in pids.items():
        print(f"  {name}: PID {pid}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python manage.py <start|stop|status>")
        sys.exit(1)

    action = sys.argv[1].lower()
    if action == "start":
        stop()  # 先清理残留
        time.sleep(0.5)
        start()
    elif action == "stop":
        stop()
    elif action == "status":
        status()
    else:
        print("用法: python manage.py <start|stop|status>")
