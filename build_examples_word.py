from pathlib import Path

from PIL import Image, ImageOps
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


SRC_DIR = Path("output/page_images")
OUT_DIR = Path("output")
CROP_DIR = OUT_DIR / "example_crops"
DOCX_PATH = OUT_DIR / "第二章_确定型决策分析_例题原样汇总.docx"

CN_FONT = "楷体"
EN_FONT = "Times New Roman"


def set_run_font(run, size=None, bold=False, color=None):
    run.font.name = EN_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), CN_FONT)
    run._element.rPr.rFonts.set(qn("w:ascii"), EN_FONT)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), EN_FONT)
    run._element.rPr.rFonts.set(qn("w:cs"), EN_FONT)
    if size:
        run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color


def set_paragraph_text(paragraph, text, size=12, bold=False, color=None):
    paragraph.clear()
    run = paragraph.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)


def set_cell_text(cell, text, size=11, bold=False):
    paragraph = cell.paragraphs[0]
    set_paragraph_text(paragraph, text, size=size, bold=bold)


def set_document_defaults(doc):
    styles = doc.styles
    for style_name in ("Normal", "Title", "Heading 1", "Heading 2"):
        style = styles[style_name]
        style.font.name = EN_FONT
        style._element.rPr.rFonts.set(qn("w:eastAsia"), CN_FONT)
        style._element.rPr.rFonts.set(qn("w:ascii"), EN_FONT)
        style._element.rPr.rFonts.set(qn("w:hAnsi"), EN_FONT)
        style._element.rPr.rFonts.set(qn("w:cs"), EN_FONT)
    styles["Normal"].font.size = Pt(11)


def add_page_number(section):
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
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


def crop_page(pdf_page, top, bottom, left=120, right=1930, suffix=""):
    src = SRC_DIR / f"pdf_page_{pdf_page:03d}_image_1.jpg"
    if not src.exists():
        raise FileNotFoundError(src)
    image = Image.open(src).convert("RGB")
    left = max(0, left)
    top = max(0, top)
    right = min(image.width, right)
    bottom = min(image.height, bottom)
    crop = image.crop((left, top, right, bottom))
    crop = ImageOps.autocontrast(crop, cutoff=1)
    out_name = f"例题_{suffix}_pdf{pdf_page:03d}_{top}_{bottom}.jpg"
    out_path = CROP_DIR / out_name
    crop.save(out_path, quality=96)
    return out_path


def add_picture_fit(document, img_path, max_width_in=6.55, max_height_in=8.9):
    image = Image.open(img_path)
    w, h = image.size
    aspect = h / w
    width = min(max_width_in, max_height_in / aspect)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    run.add_picture(str(img_path), width=Inches(width))
    return paragraph


EXAMPLES = [
    ("例 2-1", "教材页 20", [(31, 1380, 2025)]),
    ("例 2-2", "教材页 20", [(31, 2460, 2870)]),
    ("例 2-3", "教材页 21", [(32, 1180, 1670)]),
    ("例 2-4", "教材页 21", [(32, 2350, 2845)]),
    ("例 2-5", "教材页 22", [(33, 720, 1135)]),
    ("例 2-6", "教材页 22", [(33, 1665, 2075)]),
    ("例 2-7", "教材页 23", [(34, 1850, 2915)]),
    ("例 2-8", "教材页 27-28", [(38, 1170, 2910), (39, 220, 1745)]),
    ("例 2-9", "教材页 28-29", [(39, 1740, 2910), (40, 220, 970)]),
    ("例 2-10", "教材页 30", [(41, 1260, 1825)]),
    ("例 2-11", "教材页 30", [(41, 1810, 2205)]),
    ("例 2-12", "教材页 33", [(44, 930, 2340)]),
    ("例 2-13", "教材页 36-37", [(47, 1740, 2920), (48, 210, 780)]),
    ("例 2-14", "教材页 38-39", [(49, 2460, 2915), (50, 210, 1850)]),
    ("例 2-15", "教材页 39-41", [(50, 2570, 2920), (51, 210, 2920), (52, 190, 700)]),
    ("例 2-16", "教材页 41", [(52, 2350, 2920)]),
    ("例 2-17", "教材页 42", [(53, 1000, 1485)]),
    ("例 2-18", "教材页 42-43", [(53, 1760, 2920), (54, 190, 2920)]),
]


def build_document():
    CROP_DIR.mkdir(parents=True, exist_ok=True)
    doc = Document()
    set_document_defaults(doc)

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.25)
    section.bottom_margin = Cm(1.25)
    section.left_margin = Cm(1.35)
    section.right_margin = Cm(1.35)
    add_page_number(section)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("第二章 确定型决策分析\n例题原样汇总")
    set_run_font(run, size=22, bold=True, color=RGBColor(31, 78, 121))

    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = note.add_run("依据 Tutorial 文件夹教材第二章整理；例题以教材扫描裁切图形式保留原样。")
    set_run_font(run, size=12)

    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    set_cell_text(table.rows[0].cells[0], "序号", size=11, bold=True)
    set_cell_text(table.rows[0].cells[1], "例题", size=11, bold=True)
    set_cell_text(table.rows[0].cells[2], "教材页", size=11, bold=True)
    for idx, (name, source, _) in enumerate(EXAMPLES, start=1):
        cells = table.add_row().cells
        set_cell_text(cells[0], str(idx))
        set_cell_text(cells[1], name)
        set_cell_text(cells[2], source)

    doc.add_page_break()

    generated = []
    for idx, (name, source, parts) in enumerate(EXAMPLES, start=1):
        heading = doc.add_paragraph()
        heading.style = doc.styles["Heading 1"]
        set_paragraph_text(heading, f"{idx}. {name}（{source}）", size=16, bold=True, color=RGBColor(31, 78, 121))

        for part_index, (pdf_page, top, bottom) in enumerate(parts, start=1):
            if len(parts) > 1:
                sub = doc.add_paragraph()
                set_paragraph_text(sub, f"原文裁切 {part_index}/{len(parts)}", size=10, color=RGBColor(100, 100, 100))
            crop = crop_page(pdf_page, top, bottom, suffix=f"{idx:02d}_{part_index}")
            generated.append(crop)
            add_picture_fit(doc, crop)
        if idx < len(EXAMPLES):
            doc.add_page_break()

    doc.save(DOCX_PATH)
    print(f"Created: {DOCX_PATH}")
    print(f"Examples: {len(EXAMPLES)}")
    print(f"Crops: {len(generated)}")


if __name__ == "__main__":
    build_document()
