from __future__ import annotations

import csv
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "output" / "homework2_grading"
INVENTORY = OUT_DIR / "inventory.json"


SCORES = {
    1: dict(problem=14, theory=23, extension=18, implementation=18, validation=13, ai=5),
    2: dict(problem=15, theory=24, extension=19, implementation=19, validation=15, ai=5),
    3: dict(problem=13, theory=20, extension=14, implementation=12, validation=11, ai=2),
    4: dict(problem=14, theory=23, extension=18, implementation=18, validation=13, ai=4),
    5: dict(problem=15, theory=24, extension=20, implementation=17, validation=13, ai=5),
    6: dict(problem=13, theory=20, extension=16, implementation=17, validation=11, ai=1),
    7: dict(problem=15, theory=24, extension=18, implementation=18, validation=13, ai=5),
    8: dict(problem=14, theory=23, extension=18, implementation=19, validation=13, ai=1),
    9: dict(problem=13, theory=18, extension=14, implementation=16, validation=11, ai=1),
    10: dict(problem=14, theory=21, extension=17, implementation=18, validation=12, ai=4),
    11: dict(problem=14, theory=23, extension=18, implementation=18, validation=13, ai=4),
    12: dict(problem=14, theory=23, extension=18, implementation=17, validation=13, ai=1),
    13: dict(problem=15, theory=24, extension=19, implementation=20, validation=15, ai=5),
    14: dict(problem=13, theory=20, extension=15, implementation=18, validation=12, ai=4),
    15: dict(problem=13, theory=20, extension=15, implementation=17, validation=12, ai=4),
    16: dict(problem=14, theory=22, extension=17, implementation=19, validation=13, ai=4),
    17: dict(problem=14, theory=22, extension=18, implementation=19, validation=15, ai=5),
    18: dict(problem=15, theory=23, extension=19, implementation=18, validation=15, ai=5),
    19: dict(problem=14, theory=22, extension=18, implementation=18, validation=14, ai=4),
    20: dict(problem=15, theory=24, extension=19, implementation=19, validation=15, ai=4),
    21: dict(problem=15, theory=24, extension=20, implementation=18, validation=14, ai=4),
}


COMMENTS = {
    1: "多项目组合场景清楚，NPV/IRR/NPVR/回收期和约束枚举完整；AI和贡献说明齐全，验证以报告说明为主，缺独立验证文件。",
    2: "材料最完整，Excel验证和截图齐全；预算、互斥、依赖、贪心与穷举对比清楚。",
    3: "设备更新与自制外购场景明确，理论覆盖NPV/IRR/BEP；未交AI/贡献说明，index.py为HTML误命名导致Python语法失败，按HTML主程序给部分程序分。",
    4: "多项目投资组合较完整，PDF报告、AI说明、分工和代码齐；验证有说明但缺独立验证数据文件。",
    5: "绿色能源组合决策完成度高，多目标、约束、算法对比和敏感性突出；未见贡献度说明，验证主要在报告和AI说明中。",
    6: "个人理财贷款场景完整，HTML可交互，截图和贡献度齐；理论以货币时间价值为主，AI说明缺失，验证证据较弱。",
    7: "已使用最新版本；售货机选址场景落地，NPV/IRR/BEP/筛选规则完整，AI和贡献说明齐；可再补独立验证表。",
    8: "设备更新增量NPV场景扎实，代码和截图齐，贡献度用xls提交；缺AI使用说明，验证主要在报告中。",
    9: "投资时机方向契合作业，NPV和敏感性基本实现；理论和拓展较单薄，缺AI/贡献说明，验证材料弱。",
    10: "定价与盈亏平衡报告完整，非线性需求、规模经济、敏感性较好；缺独立验证文件，截图内嵌在文档。",
    11: "多项目组合模型较完整，DP、预算、互斥、依赖说明清楚；验证深度中等。",
    12: "设备更新报告理论和拓展较好，截图和代码齐；缺AI使用说明和贡献度说明，提交完整性扣分。",
    13: "材料完整且证据充分，代码、截图、Excel验证、AI说明和贡献说明齐；组合优化逻辑清楚。",
    14: "个人理财工具可交互，PV/FV/通胀等实现较完整；理论深度和验证强度较中等。",
    15: "个人理财贷款系统基本完整，有AI和贡献文件；理论主要集中在货币时间价值和贷款计算，截图和验证证据偏少。",
    16: "已用最终版；购车理财场景清楚，截图、视频、Excel和AI说明较好；贡献度在材料中识别但不够醒目。",
    17: "设备更新方案报告、扩展模型和手算验证材料充分；实现与敏感性较完整。",
    18: "奶茶定价方向契合，BEP、非线性需求、规模经济、敏感性、验证和AI反思都充分。",
    19: "新产品定价模型复杂度较高，多品类、广告、规模经济、网格搜索清楚；AI反思和验证较好。",
    20: "合并文档、代码、截图和手算Excel齐，DP/穷举/贪心对比完整；AI反思可更细化。",
    21: "投资时机模型和代码结构较强，含测试文件；市场窗口等拓展好，验证材料可更独立完整。",
}


def grade_band(score: int) -> str:
    if score >= 95:
        return "优秀+"
    if score >= 90:
        return "优秀"
    if score >= 80:
        return "良好"
    if score >= 70:
        return "中等"
    if score >= 60:
        return "及格"
    return "需重做"


def main() -> None:
    profiles = {p["group"]: p for p in json.loads(INVENTORY.read_text(encoding="utf-8"))}
    rows = []
    for group in sorted(SCORES):
        profile = profiles[group]
        score = SCORES[group]
        total = sum(score.values())
        rows.append(
            {
                "组号": group,
                "最终版本路径": profile["selected_dir"],
                "决策问题定义(15)": score["problem"],
                "课程理论应用(25)": score["theory"],
                "模型拓展性(20)": score["extension"],
                "程序实现(20)": score["implementation"],
                "结果解释与验证(15)": score["validation"],
                "AI使用反思(5)": score["ai"],
                "总分": total,
                "等级": grade_band(total),
                "评语": COMMENTS[group],
                "重复提交处理": profile["duplicate_note"],
                "报告": profile["reports"],
                "AI说明": profile["ai_docs"],
                "贡献度说明": profile["contribution_docs"],
                "代码文件": profile["code_files"],
                "外部图片数": profile["image_count"],
                "文档内嵌图片数": profile["doc_media_count"],
                "视频数": profile["video_count"],
                "验证文件": profile["data_files"],
                "Python语法检查": f"{profile['py_syntax_ok']} ok / {profile['py_syntax_fail']} fail",
                "解析备注": profile["extraction_errors"],
            }
        )

    df = pd.DataFrame(rows)
    csv_path = OUT_DIR / "第二次作业评分结果.csv"
    xlsx_path = OUT_DIR / "第二次作业评分结果.xlsx"
    md_path = OUT_DIR / "第二次作业评分结果.md"

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="评分结果")
        ws = writer.sheets["评分结果"]
        widths = {
            "A": 8,
            "B": 45,
            "C": 16,
            "D": 16,
            "E": 15,
            "F": 14,
            "G": 18,
            "H": 15,
            "I": 8,
            "J": 10,
            "K": 70,
            "L": 45,
        }
        for col, width in widths.items():
            ws.column_dimensions[col].width = width
        ws.freeze_panes = "A2"

    lines = [
        "# 智能决策理论与方法第二次作业评分结果",
        "",
        "评分标准：决策问题定义15，课程理论应用25，模型拓展性20，程序实现20，结果解释与验证15，AI使用反思5。",
        "",
        "| 组号 | 总分 | 等级 | 六项得分 | 评语 |",
        "|---:|---:|---|---|---|",
    ]
    for row in rows:
        six = (
            f"{row['决策问题定义(15)']}/"
            f"{row['课程理论应用(25)']}/"
            f"{row['模型拓展性(20)']}/"
            f"{row['程序实现(20)']}/"
            f"{row['结果解释与验证(15)']}/"
            f"{row['AI使用反思(5)']}"
        )
        lines.append(f"| {row['组号']} | {row['总分']} | {row['等级']} | {six} | {row['评语']} |")
    md_path.write_text("\n".join(lines), encoding="utf-8-sig")

    print(f"wrote {xlsx_path}")
    print(f"wrote {csv_path}")
    print(f"wrote {md_path}")


if __name__ == "__main__":
    main()
