"""
启动器：启动投资组合选择系统并自动打开浏览器
双击此文件或在终端中运行: python run_app.py
"""
import subprocess
import time
import webbrowser
import socket
import sys
import os

def wait_for_port(host, port, timeout=30):
    """等待服务器端口就绪"""
    start = time.time()
    while time.time() - start < timeout:
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except (socket.timeout, ConnectionRefusedError, OSError):
            time.sleep(0.5)
    return False

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    app_path = os.path.join(script_dir, "app_enhanced.py")
    host = "localhost"
    port = 8501

    print("=" * 44)
    print("  多项目投资组合智能选择系统")
    print("  启动中...")
    print("=" * 44)
    print()

    # 启动 Streamlit 服务器
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", app_path,
         "--server.port", str(port),
         "--server.headless", "true"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        cwd=script_dir,
    )

    try:
        print("等待服务器启动...", end="", flush=True)
        if wait_for_port(host, port, timeout=30):
            print(" 就绪!")
            url = f"http://{host}:{port}"
            print(f"正在打开浏览器: {url}")
            webbrowser.open(url)
            print()
            print("浏览器已打开。按 Ctrl+C 停止服务器。")
            print("=" * 44)
            # 保持运行直到用户中断
            proc.wait()
        else:
            print(" 超时!")
            print("请手动在浏览器中打开: http://localhost:8501")
            proc.wait()
    except KeyboardInterrupt:
        print("\n正在停止服务器...")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        print("已停止。")

if __name__ == "__main__":
    main()
