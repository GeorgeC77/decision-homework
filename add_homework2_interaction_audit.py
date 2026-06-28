from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "output" / "homework2_grading"

INTERACTION = {
    1: "达标：Streamlit，含侧边栏、输入框、滑块等交互控件。",
    2: "达标：Streamlit，含输入控件、滑块、侧边栏和结果展示。",
    3: "达标：HTML/JavaScript，含输入框、按钮、表单和图表；但 index.py 为HTML误命名，提交规范较差。",
    4: "达标：Streamlit，含输入控件、滑块、侧边栏和结果展示。",
    5: "达标：HTML/JavaScript，含输入框、下拉框、按钮、滑块和图表。",
    6: "达标：HTML/JavaScript，含输入框、下拉框、按钮和表单。",
    7: "达标：Streamlit，含输入控件、表单、侧边栏和推荐输出。",
    8: "达标：Streamlit/HTML均有，含输入控件、表单和结果展示。",
    9: "达标：Streamlit，含滑块、数字输入、侧边栏和结果图表。",
    10: "达标：Streamlit，含滑块、数字输入、表单和结果展示。",
    11: "达标：Streamlit/HTML均有，含输入控件、滑块和结果展示。",
    12: "达标：Streamlit，含数字输入、侧边栏和结果展示。",
    13: "达标：Streamlit，含数字输入、侧边栏、Plotly图表和结果展示。",
    14: "达标：HTML/JavaScript，含输入框、下拉框、按钮、滑块和表单。",
    15: "达标：Streamlit，含滑块、数字/文本输入和Plotly图表。",
    16: "基本达标：Word推荐工具包含Excel+Python，本组用Excel作为参数输入前端，Python读取参数并输出结果和图表；但不是独立Web/Streamlit界面。",
    17: "达标：Streamlit，含数字输入、表单、侧边栏和结果展示。",
    18: "达标：Streamlit，含滑块、数字输入、侧边栏和结果展示。",
    19: "达标：Streamlit，含滑块、数字/文本输入、表单和结果展示。",
    20: "达标：Streamlit/HTML均有，含输入控件、滑块、表单和结果展示。",
    21: "达标：Streamlit，含数字输入、表单、侧边栏和可视化模块。",
}

WORD_CRITERION = (
    "依据《智能决策理论与方法_第二次作业说明v2.docx》：推荐工具包含"
    " Streamlit / Gradio / Dash / HTML+JavaScript / Excel+Python；程序要求为"
    " 能运行且具有基本交互功能，例如输入框、滑块、下拉菜单、上传数据文件或结果图表。"
)


def add_column(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    group_col = "组号"
    audit_col = "交互式界面核查（按Word要求）"
    df[audit_col] = df[group_col].map(INTERACTION)
    cols = list(df.columns)
    if audit_col in cols:
        cols.remove(audit_col)
    insert_after = "评语" if "评语" in cols else "等级"
    idx = cols.index(insert_after) + 1
    cols.insert(idx, audit_col)
    return df[cols]


def main() -> None:
    csv_path = OUT_DIR / "第二次作业评分结果.csv"
    xlsx_path = OUT_DIR / "第二次作业评分结果.xlsx"
    md_path = OUT_DIR / "第二次作业交互式界面核查.md"

    df = pd.read_csv(csv_path)
    df = add_column(df)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="评分结果")
        ws = writer.sheets["评分结果"]
        ws.freeze_panes = "A2"
        for col in range(1, ws.max_column + 1):
            letter = ws.cell(1, col).column_letter
            header = str(ws.cell(1, col).value)
            if "评语" in header or "交互式" in header:
                ws.column_dimensions[letter].width = 70
            elif "路径" in header or "文件" in header or "说明" in header:
                ws.column_dimensions[letter].width = 45
            else:
                ws.column_dimensions[letter].width = 14

    lines = [
        "# 第二次作业交互式界面核查",
        "",
        WORD_CRITERION,
        "",
        "| 组号 | 结论 |",
        "|---:|---|",
    ]
    for group in sorted(INTERACTION):
        lines.append(f"| {group} | {INTERACTION[group]} |")
    md_path.write_text("\n".join(lines), encoding="utf-8-sig")

    print(f"updated {xlsx_path}")
    print(f"updated {csv_path}")
    print(f"wrote {md_path}")


if __name__ == "__main__":
    main()
