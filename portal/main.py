"""
作业门户主应用
提供 21 个组的作业列表与详情入口
"""
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader
import os
import json

app = FastAPI(title="决策理论与方法作业门户")
app.mount("/static", StaticFiles(directory="portal/static"), name="static")

# 直接使用 jinja2 绕过 Python 3.14 下 Starlette Jinja2Templates 的缓存兼容问题
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Environment(loader=FileSystemLoader(os.path.join(BASE_DIR, "templates")), cache_size=0)

# 备用服务器地址（当无法从请求头获取 host 时使用）
FALLBACK_HOST = os.environ.get("SERVER_HOST", "180.201.138.37")

# 从花名册读取分组信息（每组只取姓名，不取学号）
GROUP_MEMBERS = {}
roster_path = os.path.join(os.path.dirname(BASE_DIR), "group_members.json")
if os.path.exists(roster_path):
    with open(roster_path, encoding="utf-8") as f:
        GROUP_MEMBERS = {int(k): v for k, v in json.load(f).items()}

# 学生作业详细配置（严禁修改学生原文件）
HOMEWORK_CONFIG = {
    1: {
        "status": "已提交",
        "title": "决策分析系统",
        "desc": "基于 Streamlit 的决策分析应用",
        "view_type": "streamlit",
    },
    2: {
        "status": "已提交",
        "title": "投资决策支持系统",
        "desc": "基于 Streamlit 的投资决策模型",
        "view_type": "streamlit",
    },
    3: {
        "status": "已提交",
        "title": "决策支持系统",
        "desc": "基于 HTML 的静态决策页面",
        "view_type": "html",
        "html_file": "index.html",
    },
    4: {
        "status": "已提交",
        "title": "多项目投资组合选择系统",
        "desc": "基于 Streamlit 的多项目投资组合选择决策模型",
        "view_type": "streamlit",
    },
    5: {
        "status": "已提交",
        "title": "绿色能源项目智能投资组合决策支持系统",
        "desc": "基于 HTML 的静态决策页面",
        "view_type": "html",
        "html_file": "绿色能源项目智能投资组合决策支持系统.html",
    },
    6: {
        "status": "已提交",
        "title": "个人理财与贷款决策系统",
        "desc": "基于 HTML 的静态决策支持页面",
        "view_type": "html",
        "html_file": "个人理财与贷款决策系统.html",
    },
    7: {
        "status": "已提交",
        "title": "投资决策支持系统",
        "desc": "基于 Streamlit 的投资决策模型（最新版）",
        "view_type": "streamlit",
    },
    8: {
        "status": "已提交",
        "title": "设备更新决策工具",
        "desc": "基于 Streamlit 的设备更新决策分析",
        "view_type": "streamlit",
    },
    9: {
        "status": "已提交",
        "title": "新产品定价决策系统",
        "desc": "基于 Streamlit 的定价决策模型",
        "view_type": "streamlit",
    },
    10: {
        "status": "已提交",
        "title": "新产品定价与盈亏平衡决策系统",
        "desc": "基于 Streamlit 的定价与盈亏平衡分析",
        "view_type": "streamlit",
    },
    11: {
        "status": "已提交",
        "title": "多项目投资组合选择决策支持系统",
        "desc": "基于 Streamlit 的投资组合选择模型",
        "view_type": "streamlit",
    },
    12: {
        "status": "已提交",
        "title": "物流仓储设备更新决策系统",
        "desc": "基于 Streamlit 的设备更新决策模型",
        "view_type": "streamlit",
    },
    13: {
        "status": "已提交",
        "title": "企业投资组合决策支持系统",
        "desc": "基于 NPV、NPVR 和预算约束的投资组合优化模型（Streamlit）",
        "view_type": "streamlit",
    },
    14: {
        "status": "已提交",
        "title": "决策分析系统",
        "desc": "基于 HTML 的静态决策分析页面",
        "view_type": "html",
        "html_file": "decision.html",
    },
    15: {
        "status": "已提交",
        "title": "个人理财与贷款决策助手",
        "desc": "基于 Streamlit 的个人理财决策模型",
        "view_type": "streamlit",
    },
    16: {
        "status": "已提交",
        "title": "个人购车理财决策支持系统",
        "desc": "基于 Python + Excel 的购车贷款决策分析（无 Web 界面，提供文件下载）",
        "view_type": "files",
    },
    17: {
        "status": "已提交",
        "title": "设备更新决策支持工具",
        "desc": "基于 Streamlit 的设备更新决策分析",
        "view_type": "streamlit",
    },
    18: {
        "status": "已提交",
        "title": "决策作业",
        "desc": "基于 Streamlit 的决策分析应用",
        "view_type": "streamlit",
    },
    19: {
        "status": "已提交",
        "title": "定价决策支持系统",
        "desc": "基于 Streamlit 的产品定价决策模型",
        "view_type": "streamlit",
    },
    20: {
        "status": "已提交",
        "title": "项目投资组合决策系统",
        "desc": "基于 Streamlit 的投资组合决策模型",
        "view_type": "streamlit",
    },
    21: {
        "status": "已提交",
        "title": "投资决策系统",
        "desc": "基于 Streamlit 的投资决策应用",
        "view_type": "streamlit",
    },
}

# 从 manage.py 导入 GROUPS 获取端口和路径
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from manage import GROUPS as MANAGE_GROUPS

# 构建 21 个组的数据
GROUPS = {}
for i in range(1, 22):
    names = GROUP_MEMBERS.get(i, [])
    cfg = HOMEWORK_CONFIG.get(i, {})
    manage_cfg = MANAGE_GROUPS.get(i, {})
    GROUPS[i] = {
        "id": i,
        "name": f"第{i}组",
        "status": cfg.get("status", "未提交"),
        "port": manage_cfg.get("port", 8500 + i),
        "path": manage_cfg.get("path"),
        "members": "、".join(names) if names else "",
        "member_list": names,
        "title": cfg.get("title", ""),
        "desc": cfg.get("desc", ""),
        "view_type": cfg.get("view_type", "streamlit"),
        "html_file": cfg.get("html_file", ""),
    }

# 为静态 HTML 作业挂载目录
HTML_GROUPS = {3, 5, 6, 14}
for gid in HTML_GROUPS:
    if GROUPS[gid]["path"]:
        app.mount(f"/hw/{gid}", StaticFiles(directory=os.path.join(os.path.dirname(BASE_DIR), GROUPS[gid]["path"])), name=f"hw{gid}")

# 为文件下载类型挂载目录
FILE_GROUPS = {16}
for gid in FILE_GROUPS:
    if GROUPS[gid]["path"]:
        app.mount(f"/hw/{gid}", StaticFiles(directory=os.path.join(os.path.dirname(BASE_DIR), GROUPS[gid]["path"])), name=f"hw{gid}")


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    html = templates.get_template("index.html").render(request=request, groups=GROUPS)
    return HTMLResponse(content=html)


@app.get("/group/{group_id}", response_class=HTMLResponse)
async def group_detail(request: Request, group_id: int):
    group = GROUPS.get(group_id, {"name": "未知", "status": "未提交", "members": "", "member_list": []})
    iframe_url = None
    file_list = []

    # 根据用户访问门户的地址，决定 iframe 嵌入地址
    host_header = request.headers.get("host", "")
    host = host_header.split(":")[0] if host_header else FALLBACK_HOST

    if group.get("status") == "已提交":
        if group.get("view_type") == "streamlit":
            iframe_url = f"http://{host}:{group['port']}"
        elif group.get("view_type") == "html" and group.get("html_file"):
            iframe_url = f"/hw/{group_id}/{group['html_file']}"
        elif group.get("view_type") == "files" and group.get("path"):
            # 扫描目录中的文件
            hw_dir = os.path.join(os.path.dirname(BASE_DIR), group["path"])
            if os.path.isdir(hw_dir):
                file_list = sorted([f for f in os.listdir(hw_dir) if os.path.isfile(os.path.join(hw_dir, f))])

    html = templates.get_template("detail.html").render(
        request=request, group=group, iframe_url=iframe_url, file_list=file_list
    )
    return HTMLResponse(content=html)
