from __future__ import annotations

import ast
import csv
import json
import re
import sys
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

from docx import Document

try:
    import pandas as pd
except Exception:  # pragma: no cover - diagnostics are printed in main
    pd = None


ROOT = Path(__file__).resolve().parent
HOMEWORK = ROOT / "Homework"
OUT_DIR = ROOT / "output" / "homework2_grading"

# PyMuPDF is present in another local environment. Keep the runtime interpreter as
# env_Lecture, but use the pure import path when the package is available there.
PYMUPDF_FALLBACK = Path(r"C:\Users\admin\.conda\envs\env_Part\Lib\site-packages")
if PYMUPDF_FALLBACK.exists():
    sys.path.insert(0, str(PYMUPDF_FALLBACK))

try:
    import pymupdf
except Exception:
    pymupdf = None


CHINESE_NUM = {
    "一": 1,
    "二": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
    "十": 10,
    "十一": 11,
    "十二": 12,
    "十三": 13,
    "十四": 14,
    "十五": 15,
    "十六": 16,
    "十七": 17,
    "十八": 18,
    "十九": 19,
    "二十": 20,
    "二十一": 21,
}

DOC_EXTS = {".docx", ".doc", ".pdf"}
CODE_EXTS = {".py", ".html", ".js", ".ipynb"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".gif"}
DATA_EXTS = {".xlsx", ".xls", ".csv", ".json"}
ARCHIVE_EXTS = {".zip", ".rar", ".7z"}

THEORY_TERMS = [
    "NPV",
    "IRR",
    "BEP",
    "NAV",
    "回收期",
    "现值",
    "终值",
    "净现值",
    "内部收益率",
    "盈亏平衡",
    "差额",
    "货币时间价值",
    "NPVR",
    "PI",
]
EXTENSION_TERMS = [
    "敏感性",
    "动态",
    "非线性",
    "预算约束",
    "多目标",
    "组合优化",
    "互斥",
    "依赖",
    "通胀",
    "提前还款",
    "规模经济",
    "维护成本",
    "残值",
    "市场窗口",
]
VERIFY_TERMS = ["验证", "手算", "Excel", "误差", "校验", "测试", "案例"]
AI_TERMS = ["AI", "ChatGPT", "DeepSeek", "豆包", "文心", "Kimi", "人工修正", "提示词"]


@dataclass
class GroupProfile:
    group: int
    selected_dir: str
    candidate_dirs: str
    docs: str
    reports: str
    ai_docs: str
    contribution_docs: str
    code_files: str
    data_files: str
    image_count: int
    doc_media_count: int
    video_count: int
    archive_count: int
    py_syntax_ok: int
    py_syntax_fail: int
    text_chars: int
    theory_hits: str
    extension_hits: str
    verify_hits: str
    ai_hits: str
    has_report: bool
    has_ai_doc: bool
    has_contribution_doc: bool
    has_code: bool
    has_requirements: bool
    has_validation_file: bool
    duplicate_note: str
    extraction_errors: str
    summary: str


def parse_group_number(name: str) -> int | None:
    lower = name.lower()
    if "作业说明" in name or "花名册" in name:
        return None
    m = re.search(r"第([一二三四五六七八九十]+)小?组", name)
    if m:
        return CHINESE_NUM.get(m.group(1))
    m = re.search(r"(?<!\d)0?(\d{1,2})\s*组", name)
    if m:
        return int(m.group(1))
    m = re.match(r"0?(\d{1,2})(?:[-_\s]|$)", name)
    if m:
        return int(m.group(1))
    return None


def finality_score(path: Path) -> tuple[int, float]:
    name = path.name
    score = 0
    if any(k in name for k in ["最终", "最终版", "最新", "最新版"]):
        score += 100
    if "完整" in name:
        score += 10
    if "(1)" in name:
        score += 2
    return score, path.stat().st_mtime


def choose_group_dirs() -> dict[int, list[Path]]:
    candidates: dict[int, list[Path]] = {}
    for path in HOMEWORK.iterdir():
        if not path.is_dir():
            continue
        group = parse_group_number(path.name)
        if group is None:
            continue
        candidates.setdefault(group, []).append(path)
    return candidates


def selected_dir_for(candidates: list[Path]) -> Path:
    return sorted(candidates, key=finality_score, reverse=True)[0]


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT))


def iter_files(path: Path) -> Iterable[Path]:
    ignored_parts = {"__pycache__", "__MACOSX", ".venv", "venv", "env", "site-packages"}
    for file in path.rglob("*"):
        if not file.is_file():
            continue
        if any(part in ignored_parts for part in file.parts):
            continue
        yield file


def read_docx(path: Path) -> str:
    doc = Document(str(path))
    pieces: list[str] = []
    for p in doc.paragraphs:
        if p.text.strip():
            pieces.append(p.text.strip())
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " / ") for cell in row.cells]
            line = " | ".join(c for c in cells if c)
            if line:
                pieces.append(line)
    return "\n".join(pieces)


def read_pdf(path: Path) -> str:
    if pymupdf is None:
        raise RuntimeError("pymupdf is unavailable")
    doc = pymupdf.open(str(path))
    pieces = []
    for page in doc:
        text = page.get_text("text")
        if text.strip():
            pieces.append(text.strip())
    return "\n".join(pieces)


def count_doc_media(path: Path) -> int:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        try:
            with zipfile.ZipFile(path) as zf:
                return sum(1 for name in zf.namelist() if name.startswith("word/media/"))
        except Exception:
            return 0
    if suffix == ".pdf" and pymupdf is not None:
        try:
            doc = pymupdf.open(str(path))
            return sum(len(page.get_images(full=True)) for page in doc)
        except Exception:
            return 0
    return 0


def read_text_file(path: Path, limit: int = 100_000) -> str:
    for enc in ["utf-8", "gb18030", "utf-16", "latin1"]:
        try:
            return path.read_text(encoding=enc, errors="ignore")[:limit]
        except Exception:
            continue
    return ""


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".docx":
        return read_docx(path)
    if suffix == ".pdf":
        return read_pdf(path)
    if suffix in {".py", ".html", ".js", ".md", ".txt", ".csv", ".json"}:
        return read_text_file(path)
    return ""


def classify_docs(docs: list[Path]) -> tuple[list[Path], list[Path], list[Path]]:
    reports: list[Path] = []
    ai_docs: list[Path] = []
    contribution_docs: list[Path] = []
    for path in docs:
        name = path.name.lower()
        if "ai" in name or "使用说明" in name or "人工修正" in name:
            ai_docs.append(path)
        if "贡献" in name or "分工" in name or "成员" in name:
            contribution_docs.append(path)
        if "报告" in name or "项目" in name:
            reports.append(path)
    if not reports:
        for path in docs:
            if path not in ai_docs and path not in contribution_docs:
                reports.append(path)
    return reports, ai_docs, contribution_docs


def term_hits(text: str, terms: list[str]) -> list[str]:
    hits = []
    lower = text.lower()
    for term in terms:
        if term.lower() in lower:
            hits.append(term)
    return hits


def sentence_context(text: str, terms: list[str], limit: int = 1200) -> str:
    chunks: list[str] = []
    compact = re.sub(r"\s+", " ", text)
    for term in terms:
        idx = compact.lower().find(term.lower())
        if idx == -1:
            continue
        start = max(0, idx - 90)
        end = min(len(compact), idx + 220)
        chunk = compact[start:end].strip()
        if chunk and chunk not in chunks:
            chunks.append(chunk)
        if sum(len(c) for c in chunks) >= limit:
            break
    return "\n".join(chunks)[:limit]


def py_syntax_counts(code_files: list[Path]) -> tuple[int, int, list[str]]:
    ok = 0
    fail = 0
    errors: list[str] = []
    for path in code_files:
        if path.suffix.lower() != ".py":
            continue
        text = read_text_file(path)
        try:
            ast.parse(text)
            ok += 1
        except Exception as exc:
            fail += 1
            errors.append(f"{rel(path)}: {type(exc).__name__}: {exc}")
    return ok, fail, errors


def summarize_group(group: int, selected: Path, candidates: list[Path]) -> GroupProfile:
    files = list(iter_files(selected))
    docs = [p for p in files if p.suffix.lower() in DOC_EXTS]
    code_files = [p for p in files if p.suffix.lower() in CODE_EXTS]
    data_files = [p for p in files if p.suffix.lower() in DATA_EXTS]
    image_files = [p for p in files if p.suffix.lower() in IMAGE_EXTS]
    doc_media_count = sum(count_doc_media(p) for p in docs)
    video_files = [p for p in files if p.suffix.lower() in {".mp4", ".avi", ".mov", ".mkv"}]
    archive_files = [p for p in files if p.suffix.lower() in ARCHIVE_EXTS]

    reports, ai_docs, contribution_docs = classify_docs(docs)
    for path in data_files:
        if any(k in path.name for k in ["贡献", "分工", "成员"]):
            contribution_docs.append(path)
    extraction_errors: list[str] = []
    text_by_file: list[tuple[Path, str]] = []

    prioritized = reports + ai_docs + contribution_docs
    for path in prioritized:
        try:
            text_by_file.append((path, extract_text(path)))
        except Exception as exc:
            extraction_errors.append(f"{rel(path)}: {type(exc).__name__}: {exc}")

    for path, text in list(text_by_file):
        head = text[:1200]
        if path not in contribution_docs and (
            "贡献度" in head or ("分工" in head and "成员" in head)
        ):
            contribution_docs.append(path)
            if path in reports and "项目报告" not in head[:300]:
                reports.remove(path)
        if path not in ai_docs and ("AI使用说明" in head[:300] or "AI 使用说明" in head[:300]):
            ai_docs.append(path)

    # Add code and HTML text for implementation evidence, but keep it out of the
    # narrative summary if documents are available.
    for path in code_files[:12]:
        try:
            text_by_file.append((path, extract_text(path)[:8000]))
        except Exception as exc:
            extraction_errors.append(f"{rel(path)}: {type(exc).__name__}: {exc}")

    all_text = "\n".join(text for _, text in text_by_file if text)
    theory = term_hits(all_text, THEORY_TERMS)
    extension = term_hits(all_text, EXTENSION_TERMS)
    verify = term_hits(all_text, VERIFY_TERMS)
    ai = term_hits(all_text, AI_TERMS)
    py_ok, py_fail, py_errors = py_syntax_counts(code_files)
    extraction_errors.extend(py_errors)

    validation_files = [
        p
        for p in data_files + docs
        if any(k in p.name for k in ["验证", "手算", "校验", "测试", "verify"])
    ]
    has_requirements = any(p.name.lower() == "requirements.txt" for p in files)

    report_head = ""
    if reports:
        for path, text in text_by_file:
            if path in reports and text.strip():
                report_head = re.sub(r"\s+", " ", text.strip())[:1600]
                break
    contexts = []
    ctx = sentence_context(all_text, THEORY_TERMS + EXTENSION_TERMS + VERIFY_TERMS + AI_TERMS)
    if ctx:
        contexts.append(ctx)
    if report_head:
        contexts.append("报告开头: " + report_head)
    summary = "\n".join(contexts)[:2800]

    duplicate_note = ""
    if len(candidates) > 1:
        names = [p.name for p in sorted(candidates, key=lambda p: p.name)]
        duplicate_note = "同组多目录，已选最终版本；候选：" + "；".join(names)

    return GroupProfile(
        group=group,
        selected_dir=rel(selected),
        candidate_dirs="; ".join(rel(p) for p in sorted(candidates, key=lambda p: p.name)),
        docs="; ".join(rel(p) for p in docs),
        reports="; ".join(rel(p) for p in reports),
        ai_docs="; ".join(rel(p) for p in ai_docs),
        contribution_docs="; ".join(rel(p) for p in contribution_docs),
        code_files="; ".join(rel(p) for p in code_files),
        data_files="; ".join(rel(p) for p in data_files),
        image_count=len(image_files),
        doc_media_count=doc_media_count,
        video_count=len(video_files),
        archive_count=len(archive_files),
        py_syntax_ok=py_ok,
        py_syntax_fail=py_fail,
        text_chars=len(all_text),
        theory_hits=", ".join(theory),
        extension_hits=", ".join(extension),
        verify_hits=", ".join(verify),
        ai_hits=", ".join(ai),
        has_report=bool(reports),
        has_ai_doc=bool(ai_docs),
        has_contribution_doc=bool(contribution_docs),
        has_code=bool(code_files) or bool(archive_files),
        has_requirements=has_requirements,
        has_validation_file=bool(validation_files),
        duplicate_note=duplicate_note,
        extraction_errors="; ".join(extraction_errors),
        summary=summary,
    )


def write_profiles_md(profiles: list[GroupProfile]) -> None:
    lines: list[str] = ["# 第二次作业评分档案", ""]
    for p in profiles:
        lines.extend(
            [
                f"## 第{p.group}组",
                f"- 最终版本: `{p.selected_dir}`",
                f"- 候选目录: `{p.candidate_dirs}`",
                f"- 报告: `{p.reports or '未识别'}`",
                f"- AI说明: `{p.ai_docs or '未识别'}`",
                f"- 贡献度: `{p.contribution_docs or '未识别'}`",
                f"- 代码: `{p.code_files or '未识别'}`",
                f"- 数据/验证文件: `{p.data_files or '无'}`",
                f"- 图片/视频/压缩包: {p.image_count}/{p.video_count}/{p.archive_count}",
                f"- 文档内嵌图片: {p.doc_media_count}",
                f"- Python语法: ok={p.py_syntax_ok}, fail={p.py_syntax_fail}",
                f"- 理论关键词: {p.theory_hits or '无'}",
                f"- 拓展关键词: {p.extension_hits or '无'}",
                f"- 验证关键词: {p.verify_hits or '无'}",
                f"- AI关键词: {p.ai_hits or '无'}",
            ]
        )
        if p.duplicate_note:
            lines.append(f"- 重复提交: {p.duplicate_note}")
        if p.extraction_errors:
            lines.append(f"- 解析/语法问题: {p.extraction_errors}")
        if p.summary:
            lines.extend(["", p.summary, ""])
        else:
            lines.append("")
    (OUT_DIR / "group_profiles.md").write_text("\n".join(lines), encoding="utf-8")


def write_csv(profiles: list[GroupProfile]) -> None:
    with (OUT_DIR / "inventory.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(asdict(profiles[0]).keys()))
        writer.writeheader()
        for profile in profiles:
            writer.writerow(asdict(profile))


def write_xlsx(profiles: list[GroupProfile]) -> None:
    if pd is None:
        return
    rows = [asdict(p) for p in profiles]
    df = pd.DataFrame(rows)
    with pd.ExcelWriter(OUT_DIR / "inventory.xlsx", engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="inventory")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    candidates = choose_group_dirs()
    profiles = []
    for group in sorted(candidates):
        selected = selected_dir_for(candidates[group])
        profiles.append(summarize_group(group, selected, candidates[group]))

    write_profiles_md(profiles)
    write_csv(profiles)
    write_xlsx(profiles)
    with (OUT_DIR / "inventory.json").open("w", encoding="utf-8") as f:
        json.dump([asdict(p) for p in profiles], f, ensure_ascii=False, indent=2)
    print(f"wrote {len(profiles)} group profiles to {OUT_DIR}")
    print("groups:", ", ".join(str(p.group) for p in profiles))
    print("pymupdf:", "available" if pymupdf is not None else "unavailable")


if __name__ == "__main__":
    main()
