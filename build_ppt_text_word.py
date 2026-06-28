from collections import OrderedDict
from datetime import datetime
from pathlib import Path
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from pptx import Presentation


OUT_DIR = Path("output")
DOCX_PATH = OUT_DIR / "第二章_确定型决策分析_PPT文本整理版.docx"

CN_FONT = "楷体"
EN_FONT = "Times New Roman"

FOOTER_TEXTS = {
    "第二章 确定型决策分析",
    "Chapter 2",
}


def set_run_font(run, size=None, bold=False, italic=False, color=None):
    run.font.name = EN_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), CN_FONT)
    run._element.rPr.rFonts.set(qn("w:ascii"), EN_FONT)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), EN_FONT)
    run._element.rPr.rFonts.set(qn("w:cs"), EN_FONT)
    if size is not None:
        run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def add_text(paragraph, text, size=12, bold=False, italic=False, color=None):
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, italic=italic, color=color)
    return run


def set_style_font(style, size=None, bold=None):
    style.font.name = EN_FONT
    style._element.rPr.rFonts.set(qn("w:eastAsia"), CN_FONT)
    style._element.rPr.rFonts.set(qn("w:ascii"), EN_FONT)
    style._element.rPr.rFonts.set(qn("w:hAnsi"), EN_FONT)
    style._element.rPr.rFonts.set(qn("w:cs"), EN_FONT)
    if size is not None:
        style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold


def setup_document(doc):
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.8)
    section.bottom_margin = Cm(1.6)
    section.left_margin = Cm(1.9)
    section.right_margin = Cm(1.9)

    styles = doc.styles
    set_style_font(styles["Normal"], size=12)
    set_style_font(styles["Title"], size=24, bold=True)
    set_style_font(styles["Heading 1"], size=18, bold=True)
    set_style_font(styles["Heading 2"], size=15, bold=True)
    set_style_font(styles["Heading 3"], size=13, bold=True)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(footer, "第 ", size=9)
    run = footer.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run_font(run, size=9)
    add_text(footer, " 页", size=9)


def clean_text(text):
    text = text.replace("\x0b", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = text.replace("•", "").strip()
    return text


def is_noise(text):
    stripped = text.strip()
    if not stripped:
        return True
    if stripped in FOOTER_TEXTS:
        return True
    if re.fullmatch(r"\d{1,3}", stripped):
        return True
    return False


def shape_text_items(shape):
    items = []
    if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
        for paragraph in shape.text_frame.paragraphs:
            text = clean_text("".join(run.text for run in paragraph.runs) or paragraph.text)
            for line in text.split("\n"):
                line = clean_text(line)
                if not is_noise(line):
                    items.append(line)
    if getattr(shape, "has_table", False) and shape.has_table:
        table_rows = []
        for row in shape.table.rows:
            row_text = []
            for cell in row.cells:
                cell_text = clean_text(cell.text)
                row_text.append(cell_text)
            if any(row_text):
                table_rows.append(" | ".join(row_text))
        items.extend(table_rows)
    return items


def extract_ppt_text(pptx_path):
    prs = Presentation(str(pptx_path))
    slides = []
    for slide_index, slide in enumerate(prs.slides, start=1):
        positioned = []
        for shape in slide.shapes:
            for text in shape_text_items(shape):
                positioned.append((getattr(shape, "top", 0), getattr(shape, "left", 0), text))
        positioned.sort(key=lambda item: (item[0], item[1]))
        seen = OrderedDict()
        for _, _, text in positioned:
            if text not in seen:
                seen[text] = None
        lines = list(seen.keys())
        title = lines[0] if lines else f"幻灯片 {slide_index}"
        slides.append({"index": slide_index, "title": title, "lines": lines})
    return slides


def find_pptx():
    pptx_files = sorted(OUT_DIR.glob("*高质量课件.pptx"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not pptx_files:
        pptx_files = sorted(OUT_DIR.glob("*.pptx"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not pptx_files:
        raise FileNotFoundError("output 目录中没有找到 PPTX 文件")
    return pptx_files[0]


def add_title_page(doc, pptx_path, slides):
    title = doc.add_paragraph()
    title.style = doc.styles["Title"]
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(title, "第二章 确定型决策分析", size=24, bold=True, color=RGBColor(31, 78, 121))

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(subtitle, "PPT 文本整理版", size=16, bold=True, color=RGBColor(80, 80, 80))

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(meta, f"来源课件：{pptx_path.name}", size=11, color=RGBColor(90, 90, 90))
    meta2 = doc.add_paragraph()
    meta2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(meta2, f"整理时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}；幻灯片数量：{len(slides)}", size=11, color=RGBColor(90, 90, 90))

    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_text(note, "说明：本文档提取课件中的可编辑文本，去除了页脚和页码；教材原页图片附录不做 OCR。", size=11, italic=True, color=RGBColor(120, 80, 60))
    doc.add_page_break()


def add_toc_table(doc, slides):
    heading = doc.add_paragraph()
    heading.style = doc.styles["Heading 1"]
    add_text(heading, "目录", size=18, bold=True, color=RGBColor(31, 78, 121))

    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    headers = ["序号", "幻灯片", "标题"]
    for cell, header in zip(table.rows[0].cells, headers):
        p = cell.paragraphs[0]
        add_text(p, header, size=11, bold=True)

    for idx, slide in enumerate(slides, start=1):
        cells = table.add_row().cells
        add_text(cells[0].paragraphs[0], str(idx), size=10)
        add_text(cells[1].paragraphs[0], f"{slide['index']:02d}", size=10)
        add_text(cells[2].paragraphs[0], slide["title"], size=10)
    doc.add_page_break()


def add_example_summary(doc, slides):
    example_slides = []
    for slide in slides:
        joined = "\n".join(slide["lines"])
        if re.search(r"例\s*2-\d+", joined):
            example_slides.append(slide)

    heading = doc.add_paragraph()
    heading.style = doc.styles["Heading 1"]
    add_text(heading, "例题文本汇总", size=18, bold=True, color=RGBColor(31, 78, 121))

    note = doc.add_paragraph()
    add_text(note, f"共整理出 {len(example_slides)} 页含例题的课件文本。", size=12)

    for slide in example_slides:
        h2 = doc.add_paragraph()
        h2.style = doc.styles["Heading 2"]
        add_text(h2, f"幻灯片 {slide['index']:02d}：{slide['title']}", size=15, bold=True, color=RGBColor(33, 111, 120))
        for line in slide["lines"][1:]:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(4)
            add_text(p, line, size=12)
    doc.add_page_break()


def add_full_slides(doc, slides):
    heading = doc.add_paragraph()
    heading.style = doc.styles["Heading 1"]
    add_text(heading, "课件全文整理", size=18, bold=True, color=RGBColor(31, 78, 121))

    for slide in slides:
        h2 = doc.add_paragraph()
        h2.style = doc.styles["Heading 2"]
        add_text(h2, f"幻灯片 {slide['index']:02d}：{slide['title']}", size=15, bold=True, color=RGBColor(33, 111, 120))
        lines = slide["lines"][1:] if len(slide["lines"]) > 1 else []
        if not lines:
            p = doc.add_paragraph()
            add_text(p, "（本页无可编辑正文文本）", size=11, italic=True, color=RGBColor(120, 120, 120))
            continue
        for line in lines:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(3)
            add_text(p, line, size=12)


def build_document():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pptx_path = find_pptx()
    slides = extract_ppt_text(pptx_path)

    doc = Document()
    setup_document(doc)
    add_title_page(doc, pptx_path, slides)
    add_toc_table(doc, slides)
    add_example_summary(doc, slides)
    add_full_slides(doc, slides)
    doc.save(DOCX_PATH)

    example_count = sum(1 for slide in slides if re.search(r"例\s*2-\d+", "\n".join(slide["lines"])))
    print(f"Created: {DOCX_PATH}")
    print(f"Source PPTX: {pptx_path}")
    print(f"Slides: {len(slides)}")
    print(f"Example slides: {example_count}")


if __name__ == "__main__":
    build_document()
