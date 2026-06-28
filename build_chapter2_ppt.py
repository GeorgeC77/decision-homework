from pathlib import Path
import re

from PIL import Image, ImageChops, ImageOps
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_AUTO_SIZE, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt


OUT_DIR = Path("output")
PAGE_DIR = OUT_DIR / "page_images"
PANEL_DIR = OUT_DIR / "chapter2_source_panels"
PPTX_PATH = OUT_DIR / "第二章_确定型决策分析_高质量课件.pptx"

CN_FONT = "楷体"
EN_FONT = "Times New Roman"

SLIDE_W = Inches(13.333333)
SLIDE_H = Inches(7.5)

NAVY = RGBColor(28, 44, 58)
TEAL = RGBColor(33, 111, 120)
TEAL_DARK = RGBColor(18, 74, 80)
GOLD = RGBColor(196, 149, 64)
RED = RGBColor(166, 75, 64)
GREEN = RGBColor(72, 129, 92)
BLUE = RGBColor(66, 101, 168)
LIGHT_BG = RGBColor(248, 249, 247)
PANEL_BG = RGBColor(255, 255, 255)
PALE_TEAL = RGBColor(226, 242, 242)
PALE_GOLD = RGBColor(250, 241, 221)
PALE_RED = RGBColor(248, 230, 225)
GRAY = RGBColor(96, 103, 110)
LIGHT_GRAY = RGBColor(225, 229, 232)
BLACK = RGBColor(24, 28, 32)


def rgb(hex_value):
    hex_value = hex_value.strip("#")
    return RGBColor(int(hex_value[:2], 16), int(hex_value[2:4], 16), int(hex_value[4:], 16))


def set_mixed_font(run, size=22, bold=False, color=BLACK, italic=False):
    run.font.name = EN_FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    for tag, face in (("a:latin", EN_FONT), ("a:ea", CN_FONT), ("a:cs", EN_FONT)):
        elem = rpr.find(qn(tag))
        if elem is None:
            elem = OxmlElement(tag)
            rpr.append(elem)
        elem.set("typeface", face)


def set_font_on_frame(text_frame, size=22, color=BLACK, bold=False):
    for paragraph in text_frame.paragraphs:
        for run in paragraph.runs:
            set_mixed_font(run, size=size, color=color, bold=bold)


def add_bg(slide):
    rect = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, SLIDE_H)
    rect.fill.solid()
    rect.fill.fore_color.rgb = LIGHT_BG
    rect.line.fill.background()
    rect.z_order = 0


def add_footer(slide, section="第二章 确定型决策分析", page_no=None):
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.45), Inches(7.12), Inches(12.45), Pt(1.2))
    line.fill.solid()
    line.fill.fore_color.rgb = LIGHT_GRAY
    line.line.fill.background()
    tx = slide.shapes.add_textbox(Inches(0.5), Inches(7.16), Inches(9.4), Inches(0.24))
    p = tx.text_frame.paragraphs[0]
    p.margin_left = 0
    r = p.add_run()
    r.text = section
    set_mixed_font(r, 9.5, color=GRAY)
    if page_no is not None:
        tx2 = slide.shapes.add_textbox(Inches(11.5), Inches(7.16), Inches(1.4), Inches(0.24))
        p2 = tx2.text_frame.paragraphs[0]
        p2.alignment = PP_ALIGN.RIGHT
        r2 = p2.add_run()
        r2.text = f"{page_no:02d}"
        set_mixed_font(r2, 9.5, color=GRAY)


def add_title(slide, title, subtitle=None, section=None, page_no=None):
    add_bg(slide)
    tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.56), Inches(0.35), Inches(2.15), Inches(0.34))
    tag.fill.solid()
    tag.fill.fore_color.rgb = TEAL
    tag.line.fill.background()
    tag.text_frame.clear()
    p = tag.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = section or "Chapter 2"
    set_mixed_font(r, 12, color=RGBColor(255, 255, 255), bold=True)
    box = slide.shapes.add_textbox(Inches(0.55), Inches(0.78), Inches(11.9), Inches(0.85))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    set_mixed_font(r, 34, bold=True, color=NAVY)
    if subtitle:
        box2 = slide.shapes.add_textbox(Inches(0.58), Inches(1.56), Inches(11.7), Inches(0.45))
        p2 = box2.text_frame.paragraphs[0]
        r2 = p2.add_run()
        r2.text = subtitle
        set_mixed_font(r2, 18, color=GRAY)
    add_footer(slide, page_no=page_no)


def add_textbox(slide, left, top, width, height, text=None, font_size=22, color=BLACK, bold=False,
                fill=None, line=None, radius=True, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, left, top, width, height)
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1.2)
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(0.16)
    tf.margin_right = Inches(0.16)
    tf.margin_top = Inches(0.08)
    tf.margin_bottom = Inches(0.08)
    tf.vertical_anchor = valign
    if text is not None:
        p = tf.paragraphs[0]
        p.alignment = align
        r = p.add_run()
        r.text = text
        set_mixed_font(r, font_size, color=color, bold=bold)
    return shape


def add_body(slide, bullets, x=0.75, y=2.0, w=11.9, h=4.75, size=23, color=BLACK, numbered=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    for idx, item in enumerate(bullets):
        if idx == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.level = 0
        p.space_after = Pt(8)
        p.line_spacing = 1.05
        r = p.add_run()
        prefix = f"{idx + 1}. " if numbered else "• "
        r.text = prefix + item
        set_mixed_font(r, size, color=color)
    return box


def add_formula(slide, text, x, y, w, h, size=23, fill=PALE_GOLD):
    box = add_textbox(slide, Inches(x), Inches(y), Inches(w), Inches(h), fill=fill, line=GOLD, radius=True)
    tf = box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.line_spacing = 1.0
    r = p.add_run()
    r.text = text
    set_mixed_font(r, size, bold=True, color=NAVY)
    return box


def add_label(slide, text, x, y, w=2.0, fill=TEAL):
    box = add_textbox(slide, Inches(x), Inches(y), Inches(w), Inches(0.36), text, font_size=14,
                      color=RGBColor(255, 255, 255), bold=True, fill=fill, line=fill, align=PP_ALIGN.CENTER)
    return box


def add_card(slide, title, body, x, y, w, h, accent=TEAL, title_size=20, body_size=18):
    card = add_textbox(slide, Inches(x), Inches(y), Inches(w), Inches(h), fill=PANEL_BG, line=LIGHT_GRAY, radius=True)
    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.08), Inches(h))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = accent
    stripe.line.fill.background()
    tf = card.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    set_mixed_font(r, title_size, bold=True, color=accent)
    if body:
        for line in body:
            p2 = tf.add_paragraph()
            p2.space_after = Pt(4)
            p2.line_spacing = 1.05
            r2 = p2.add_run()
            r2.text = "• " + line
            set_mixed_font(r2, body_size, color=BLACK)
    return card


def add_table(slide, data, x, y, w, h, header_fill=TEAL, font_size=14):
    rows, cols = len(data), len(data[0])
    table_shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    table = table_shape.table
    for row_idx, row in enumerate(data):
        for col_idx, value in enumerate(row):
            cell = table.cell(row_idx, col_idx)
            cell.text = str(value)
            cell.margin_left = Inches(0.05)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER
                for r in p.runs:
                    set_mixed_font(r, font_size, color=RGBColor(255, 255, 255) if row_idx == 0 else BLACK,
                                   bold=row_idx == 0)
            cell.fill.solid()
            cell.fill.fore_color.rgb = header_fill if row_idx == 0 else RGBColor(255, 255, 255)
    return table_shape


def add_connector(slide, x1, y1, x2, y2, color=TEAL, width=2.2):
    line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    line.line.color.rgb = color
    line.line.width = Pt(width)
    return line


def fit_picture(slide, image_path, x, y, w, h):
    img = Image.open(image_path)
    iw, ih = img.size
    box_w, box_h = Inches(w), Inches(h)
    scale = min(box_w / iw, box_h / ih)
    pic_w, pic_h = int(iw * scale), int(ih * scale)
    pic_x = Inches(x) + (box_w - pic_w) / 2
    pic_y = Inches(y) + (box_h - pic_h) / 2
    return slide.shapes.add_picture(str(image_path), pic_x, pic_y, width=pic_w, height=pic_h)


def trim_image(img, threshold=246, padding=24):
    gray = img.convert("L")
    mask = gray.point(lambda p: 0 if p > threshold else 255)
    bbox = mask.getbbox()
    if bbox is None:
        return img
    left = max(0, bbox[0] - padding)
    top = max(0, bbox[1] - padding)
    right = min(img.width, bbox[2] + padding)
    bottom = min(img.height, bbox[3] + padding)
    return img.crop((left, top, right, bottom))


def prepare_source_panels():
    PANEL_DIR.mkdir(parents=True, exist_ok=True)
    panels = []
    for pdf_page in range(28, 61):
        src = PAGE_DIR / f"pdf_page_{pdf_page:03d}_image_1.jpg"
        if not src.exists():
            raise FileNotFoundError(f"Missing extracted page image: {src}")
        printed = pdf_page - 11
        img = Image.open(src).convert("RGB")
        img = ImageOps.autocontrast(img, cutoff=1)
        img = trim_image(img, threshold=245, padding=28)
        # Split each textbook page into two overlapping panels for readable appendix slides.
        overlap = max(60, img.height // 20)
        mid = img.height // 2
        cuts = [
            ("上半页", (0, 0, img.width, min(img.height, mid + overlap))),
            ("下半页", (0, max(0, mid - overlap), img.width, img.height)),
        ]
        for suffix, box in cuts:
            panel = img.crop(box)
            out = PANEL_DIR / f"教材页_{printed:03d}_{suffix}.jpg"
            panel.save(out, quality=95)
            panels.append((printed, suffix, out))
    return panels


def add_process(slide, items, y=3.0, x0=0.8, box_w=2.1, gap=0.42, colors=None):
    colors = colors or [TEAL, GOLD, BLUE, GREEN, RED]
    for i, text in enumerate(items):
        x = x0 + i * (box_w + gap)
        add_textbox(slide, Inches(x), Inches(y), Inches(box_w), Inches(0.86), text, font_size=18,
                    color=RGBColor(255, 255, 255), bold=True, fill=colors[i % len(colors)], line=colors[i % len(colors)],
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        if i < len(items) - 1:
            add_connector(slide, x + box_w + 0.05, y + 0.43, x + box_w + gap - 0.08, y + 0.43, color=GRAY, width=2.0)


def add_break_even_chart(slide, x=7.1, y=2.08, w=5.2, h=3.8):
    # Axes
    add_connector(slide, x + 0.3, y + h - 0.35, x + w - 0.25, y + h - 0.35, color=BLACK, width=1.6)
    add_connector(slide, x + 0.45, y + h - 0.2, x + 0.45, y + 0.25, color=BLACK, width=1.6)
    # Revenue and cost lines
    add_connector(slide, x + 0.45, y + h - 0.35, x + w - 0.35, y + 0.35, color=BLUE, width=2.6)
    add_connector(slide, x + 0.45, y + h - 1.0, x + w - 0.35, y + 0.75, color=RED, width=2.6)
    add_connector(slide, x + 0.45, y + h - 1.0, x + w - 0.35, y + h - 1.0, color=GOLD, width=1.8)
    # Break-even guide
    add_connector(slide, x + 2.65, y + h - 0.35, x + 2.65, y + 1.65, color=GRAY, width=1.2)
    add_connector(slide, x + 0.45, y + 1.65, x + 2.65, y + 1.65, color=GRAY, width=1.2)
    for text, tx, ty, color in [
        ("S=PQ", x + 4.15, y + 0.45, BLUE),
        ("C=F+VQ", x + 3.55, y + 1.08, RED),
        ("F", x + 4.6, y + h - 1.25, GOLD),
        ("Q_E", x + 2.45, y + h - 0.12, NAVY),
        ("亏损区", x + 1.0, y + 2.35, RED),
        ("利润区", x + 3.25, y + 1.35, GREEN),
    ]:
        tb = slide.shapes.add_textbox(Inches(tx), Inches(ty), Inches(0.92), Inches(0.3))
        p = tb.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = text
        set_mixed_font(r, 13, bold=True, color=color)
    xlab = slide.shapes.add_textbox(Inches(x + w - 0.35), Inches(y + h - 0.12), Inches(0.4), Inches(0.25))
    r = xlab.text_frame.paragraphs[0].add_run()
    r.text = "Q"
    set_mixed_font(r, 13, bold=True)
    ylab = slide.shapes.add_textbox(Inches(x + 0.18), Inches(y + 0.05), Inches(0.4), Inches(0.25))
    r = ylab.text_frame.paragraphs[0].add_run()
    r.text = "S"
    set_mixed_font(r, 13, bold=True)


def add_npv_curve(slide, x=7.0, y=2.05, w=5.2, h=3.7):
    add_connector(slide, x + 0.4, y + h - 0.55, x + w - 0.2, y + h - 0.55, color=BLACK, width=1.5)
    add_connector(slide, x + 0.55, y + h - 0.22, x + 0.55, y + 0.22, color=BLACK, width=1.5)
    pts = [
        (x + 0.6, y + 0.55),
        (x + 1.0, y + 0.9),
        (x + 1.55, y + 1.45),
        (x + 2.25, y + 2.15),
        (x + 3.1, y + 2.75),
        (x + 4.4, y + 3.02),
    ]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        add_connector(slide, x1, y1, x2, y2, color=TEAL, width=2.7)
    add_connector(slide, x + 2.45, y + h - 0.55, x + 2.45, y + 2.32, color=GRAY, width=1.2)
    for text, tx, ty in [("NPV", x + 0.05, y + 0.15), ("i0", x + w - 0.35, y + h - 0.38), ("IRR", x + 2.26, y + h - 0.33)]:
        tb = slide.shapes.add_textbox(Inches(tx), Inches(ty), Inches(0.65), Inches(0.28))
        r = tb.text_frame.paragraphs[0].add_run()
        r.text = text
        set_mixed_font(r, 13, bold=True, color=NAVY)


def create_presentation():
    panels = prepare_source_panels()
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]
    slide_no = 1

    def new_slide(title, subtitle=None, section=None):
        nonlocal slide_no
        slide = prs.slides.add_slide(blank)
        add_title(slide, title, subtitle, section=section, page_no=slide_no)
        slide_no += 1
        return slide

    # 1 Cover
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    band = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(1.55))
    band.fill.solid()
    band.fill.fore_color.rgb = NAVY
    band.line.fill.background()
    tx = slide.shapes.add_textbox(Inches(0.75), Inches(0.55), Inches(11.8), Inches(0.65))
    r = tx.text_frame.paragraphs[0].add_run()
    r.text = "决策理论与方法"
    set_mixed_font(r, 28, bold=True, color=RGBColor(255, 255, 255))
    title = slide.shapes.add_textbox(Inches(0.75), Inches(2.05), Inches(11.4), Inches(1.0))
    p = title.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = "第二章  确定型决策分析"
    set_mixed_font(r, 44, bold=True, color=NAVY)
    subtitle = slide.shapes.add_textbox(Inches(0.78), Inches(3.18), Inches(10.8), Inches(0.48))
    r = subtitle.text_frame.paragraphs[0].add_run()
    r.text = "高质量课程建设版：知识点、公式、例题、案例与教材原文备查"
    set_mixed_font(r, 20, color=GRAY)
    add_process(slide, ["概念", "现金流", "盈亏平衡", "投资评价", "方案选择"], y=4.35, x0=0.95, box_w=2.15, gap=0.36)
    add_footer(slide, page_no=slide_no)
    slide_no += 1

    # 2 Objectives
    slide = new_slide("学习目标与授课重点", "从确定状态下的方案评价，过渡到投资项目的经济效果比较。")
    add_card(slide, "学完能够说明", [
        "确定型决策的适用条件与运筹学联系",
        "现金流量、货币时间价值及七类等值换算",
        "盈亏平衡点与边际贡献的决策含义",
    ], 0.72, 2.15, 3.85, 3.55, TEAL)
    add_card(slide, "学完能够计算", [
        "NPV、NAV、IRR、ERR、NPVR、R",
        "静态与动态投资回收期",
        "差额净现值、差额内部收益率、差额投资回收期",
    ], 4.78, 2.15, 3.95, 3.55, BLUE)
    add_card(slide, "学完能够决策", [
        "独立型与互斥型投资方案取舍",
        "设备更新、自制或外购、投资时机、资本限量",
        "Excel 中 NPV、IRR 函数的规范使用",
    ], 8.95, 2.15, 3.6, 3.55, GOLD)

    # 3 Roadmap
    slide = new_slide("章节结构", "教材第二章共七节，最后含小结、关键词和习题。")
    add_process(slide, ["一 概述", "二 时间价值", "三 盈亏决策", "四 投资决策", "五 多方案"], y=2.4, x0=0.75, box_w=2.2, gap=0.32)
    add_process(slide, ["六 软件", "七 案例", "本章小结", "关键词", "习题"], y=4.15, x0=0.75, box_w=2.2, gap=0.32,
                colors=[BLUE, GREEN, TEAL, GOLD, RED])

    # 4 Deterministic concept
    slide = new_slide("确定型决策分析概述", "确定型决策是在唯一且完全确定的自然状态下进行方案选择。")
    add_body(slide, [
        "构成问题的 4 个条件：明确的决策目标、明确的自然状态、可供选择的多个行动方案、各方案在确定状态下的损益值。",
        "决策者只需要通过分析和比较各方案结果，就能选出最优方案。",
        "适用场合：方案实施中遇到的客观情况只有一种，即环境和自然状态是确定的。",
        "教材例示：市场需求明确时可直接比较生产方案；出门是否带伞只有在天气状态已知时才属于确定型决策。",
    ], y=2.0, size=22)

    # 5 OR relationship
    slide = new_slide("确定型决策与运筹学", "运筹学为确定型决策提供定量化工具。")
    add_card(slide, "基本定位", [
        "决策理论吸收运筹学、管理科学、系统科学、计算机科学、控制论等内容发展而来。",
        "运筹学是辅助决策的工具，强调以数量化方法支持决策机制。",
    ], 0.72, 2.1, 5.1, 3.9, TEAL)
    add_card(slide, "本章范围", [
        "线性规划、非线性规划、动态规划、图与网络等方法可解决不同确定型问题。",
        "本章重点介绍确定型投资决策分析方法。",
    ], 6.25, 2.1, 5.95, 3.9, BLUE)

    # 6 Cash flow
    slide = new_slide("现金流量：投资决策的基础数据", "现金流量反映项目引起的现金收支增量，而不是会计利润。")
    add_card(slide, "三个概念", [
        "现金流出量：方案引起的企业现金支出增加额。",
        "现金流入量：方案引起的企业现金收入增加额。",
        "现金净流量：一定期间现金流入量与现金流出量的差额。",
    ], 0.72, 2.0, 5.2, 4.2, TEAL)
    add_card(slide, "估计作用", [
        "揭示现金状况变化的原因和结果。",
        "帮助企业保持变现能力和偿债能力。",
        "为经济效果评价提供可比口径。",
    ], 6.25, 2.0, 5.95, 4.2, GOLD)

    # 7 Estimation principles
    slide = new_slide("现金流量估计：难点与原则", "现金流估计涉及市场、价格、成本、竞争、消费趋势等多因素。")
    add_body(slide, [
        "估计难点：未来销售、价格、广告效益、竞争强度、消费趋势、研发与生产费用均存在不确定估计误差。",
        "原则 1：与相关部门协调，保证口径一致。",
        "原则 2：全寿命周期比较，不只看某一时点或某一年度。",
        "原则 3：以实际收付现金流量衡量，而不是以会计利润衡量。",
        "原则 4：只计入与项目有关的增量现金流量。",
    ], y=1.95, size=22)

    # 8 Time value
    slide = new_slide("货币的时间价值", "同样金额在不同时间点价值不同，需要等值换算后才能比较。")
    add_formula(slide, "现值 P  →  终值 F  →  年金 A  →  等差序列 G", 1.0, 2.15, 11.2, 0.75, size=26, fill=PALE_TEAL)
    add_body(slide, [
        "货币时间价值：货币经过一定时期投资和再投资所增加的价值，也称资金的时间价值。",
        "企业资金循环和周转会带来增值，投入生产经营的货币通常随时间延伸而增长。",
        "不同时间点的金额必须折算到同一时间点，常用复利计算及各类复利系数表。",
    ], y=3.25, size=23)

    # 9 Compound future value
    slide = new_slide("复利终值：已知 P 求 F", "将现在的一次投入折算为 n 年末的终值。")
    add_formula(slide, "F = P(1+i)^n = P(F/P, i, n)", 0.9, 2.0, 5.6, 0.78, size=26)
    add_card(slide, "例 2-1", [
        "油田开发：现在投入 100 亿元，平均年获利 12%，求 5 年终值。",
        "F = 100 × (F/P, 12%, 5) = 100 × 1.762 = 176.2 亿元。",
        "176.2 亿元 > 160 亿元，按终值角度判断开发有利。",
    ], 0.9, 3.15, 11.2, 2.75, TEAL, body_size=19)

    # 10 Present value
    slide = new_slide("复利现值：已知 F 求 P", "将未来的一次金额折算为现在价值。")
    add_formula(slide, "P = F / (1+i)^n = F(P/F, i, n)", 0.9, 2.0, 5.6, 0.78, size=26)
    add_card(slide, "例 2-2", [
        "同一油田开发问题：求 5 年后 160 亿元在当前的现值。",
        "P = 160 × (P/F, 12%, 5) = 160 × 0.5674 = 90.784 亿元。",
        "100 亿元 > 90.784 亿元，按现值角度判断现在开发不利。",
    ], 0.9, 3.15, 11.2, 2.75, BLUE, body_size=19)

    # 11 Annuity future value
    slide = new_slide("年金终值：已知 A 求 F", "将每期等额收付折算为期末终值。")
    add_formula(slide, "F = A[(1+i)^n - 1] / i = A(F/A, i, n)", 0.9, 2.0, 7.0, 0.78, size=24)
    add_card(slide, "例 2-3", [
        "某工程 4 年中每年末向银行借款 30 万元，年利率 10%。",
        "第 4 年末本利和：F = 30 × (F/A, 10%, 4) = 30 × 4.641。",
        "F = 139.23 万元。",
    ], 0.9, 3.15, 11.2, 2.75, TEAL, body_size=20)

    # 12 Annuity present value
    slide = new_slide("年金现值：已知 A 求 P", "将未来每年等额收支折算到期初。")
    add_formula(slide, "P = A[(1+i)^n - 1] / [i(1+i)^n] = A(P/A, i, n)", 0.9, 2.0, 8.4, 0.78, size=22)
    add_card(slide, "例 2-4", [
        "某技改项目未来 5 年每年新增收入 20 万元，全部用于还款，利率 8%。",
        "最多可借：P = 20 × (P/A, 8%, 5) = 20 × 3.9926。",
        "P = 79.854 万元。",
    ], 0.9, 3.15, 11.2, 2.75, GOLD, body_size=20)

    # 13 Capital recovery and sinking fund
    slide = new_slide("资金回收数与资金存储数", "二者都是把一次金额折算为每年等额金额。")
    add_card(slide, "资金回收数：已知 P 求 A", [
        "A = P[i(1+i)^n / ((1+i)^n - 1)] = P(A/P, i, n)",
        "例 2-5：贷款 1000 万元，10 年均匀偿还，12%。",
        "A = 1000 × 0.17698 = 176.98 万元。",
    ], 0.75, 2.0, 5.65, 3.8, TEAL, body_size=17)
    add_card(slide, "资金存储数：已知 F 求 A", [
        "A = F[i / ((1+i)^n - 1)] = F(A/F, i, n)",
        "例 2-6：5 年后还 200 万元，10%。",
        "A = 200 × 0.1638 = 32.76 万元。",
    ], 6.72, 2.0, 5.65, 3.8, BLUE, body_size=17)

    # 14 Arithmetic gradient
    slide = new_slide("差额序列终值、现值与年值", "等差序列把逐期等额增加或减少的现金流转化为可比金额。")
    add_formula(slide, "A_t = (t - 1)G；F = G(F/G, i, n)；P = G(P/G, i, n)；A = G(A/G, i, n)", 0.7, 2.0, 11.9, 0.82, size=20)
    add_card(slide, "例 2-7", [
        "设备收益第 1 年 10 万元，此后至第 8 年逐年递减 3000 元，利率 15%。",
        "等额年值的现值：P1 = 100000(P/A,15%,8)；递减部分现值 P2 = 3000(A/G,15%,8)(P/A,15%,8)。",
        "P = 411308 元；A = 91680 元。",
    ], 0.9, 3.15, 11.2, 2.75, GREEN, body_size=18)

    # 15 Formula table
    slide = new_slide("资金时间价值公式总表", "教材表 2-1 的授课化重排。")
    data = [
        ["类别", "已知", "求解", "核心公式", "系数符号"],
        ["复利终值", "P", "F", "F=P(1+i)^n", "(F/P,i,n)"],
        ["复利现值", "F", "P", "P=F/(1+i)^n", "(P/F,i,n)"],
        ["年金终值", "A", "F", "F=A[((1+i)^n-1)/i]", "(F/A,i,n)"],
        ["年金现值", "A", "P", "P=A[((1+i)^n-1)/(i(1+i)^n)]", "(P/A,i,n)"],
        ["资金回收", "P", "A", "A=P[i(1+i)^n/((1+i)^n-1)]", "(A/P,i,n)"],
        ["资金存储", "F", "A", "A=F[i/((1+i)^n-1)]", "(A/F,i,n)"],
        ["等差序列", "G", "F/P/A", "F、P、A 与 G 等值换算", "(F/G),(P/G),(A/G)"],
    ]
    add_table(slide, data, 0.55, 1.9, 12.25, 4.9, font_size=12)

    # 16 Break-even principle
    slide = new_slide("盈亏决策分析：基本原理", "也称盈亏平衡分析或量本利分析。")
    add_body(slide, [
        "研究产量、成本、利润三者关系，找出项目达到正常生产能力后的盈亏平衡点。",
        "盈亏平衡点：项目利润为零、收入等于支出的点。",
        "目的：掌握盈亏界限，规划生产发展水平，安排生产能力，了解经营状况并提高经济效益。",
        "要解决的核心问题是找到盈亏平衡点。",
    ], x=0.75, y=2.0, w=6.0, h=4.5, size=22)
    add_break_even_chart(slide)

    # 17 Break-even assumptions and formulas
    slide = new_slide("盈亏平衡：前提条件与计算公式", "模型成立依赖较强假设，使用时要先检查适用性。")
    add_card(slide, "前提条件", [
        "产量等于销售量。",
        "变动成本与销量成比例。",
        "固定成本不随产量变化。",
        "销售收入为销量的线性函数。",
        "产品结构保持不变。",
    ], 0.72, 1.95, 4.25, 4.6, TEAL, body_size=16)
    add_card(slide, "基本公式", [
        "S = P Q",
        "C = F + C_v = F + V Q",
        "L = S - C = P Q - F - V Q",
        "盈亏平衡：L = 0",
        "Q_E = F / (P - V)",
    ], 5.25, 1.95, 6.6, 4.6, GOLD, body_size=20)

    # 18 Marginal contribution
    slide = new_slide("边际贡献分析", "边际贡献先补偿固定成本，超过固定成本后形成利润。")
    add_formula(slide, "G = S - C_v = (P - V)Q = M Q", 0.9, 2.0, 6.2, 0.78, size=25)
    add_formula(slide, "L = G - F = M Q - F；Q_E = F / M；M Q_E = F", 0.9, 3.15, 8.4, 0.78, size=23, fill=PALE_TEAL)
    add_body(slide, [
        "M = P - V：单位产品边际贡献。",
        "G：总边际贡献，表示产品扣除自身变动成本后对企业的贡献。",
        "如果 G 只能补偿部分固定成本，则企业亏损；如果 G 大于固定成本，则产生利润。",
    ], y=4.35, size=22)

    # 19 Break-even examples
    slide = new_slide("例 2-8：设备更新决策", "利用盈亏平衡点比较旧设备和新设备。")
    add_card(slide, "题设", [
        "售价 15 元；旧设备单位可变成本 7 元、固定成本 3200 元。",
        "新设备单位可变成本 5 元、固定成本 3800 元。",
    ], 0.75, 2.0, 4.9, 3.8, TEAL, body_size=18)
    add_card(slide, "关键点", [
        "Q1 = F1/(P - V1) = 400 件。",
        "Q2 = F2/(P - V2) = 380 件。",
        "Q3 = (F2 - F1)/(V1 - V2) = 300 件。",
    ], 5.9, 2.0, 3.05, 3.8, BLUE, body_size=18)
    add_card(slide, "结论", [
        "Q > 380：更新设备。",
        "Q < 300：保留旧设备。",
        "300 < Q < 380：新设备成本较低但仍亏损，需结合实际慎重判断。",
    ], 9.15, 2.0, 3.35, 3.8, GOLD, body_size=17)

    slide = new_slide("例 2-9：生产规模最优决策", "从保本销售量推导目标利润所需销量。")
    add_card(slide, "题设", [
        "固定成本 4 万元。",
        "单位可变成本 4 元/瓶。",
        "售价 8 元/瓶。",
        "目标利润 6 万元。",
    ], 0.85, 2.0, 4.0, 3.7, TEAL, body_size=19)
    add_card(slide, "计算", [
        "Q_E = F/(P - V) = 40000/(8-4) = 10000 瓶。",
        "每瓶贡献 M = 8 - 4 = 4 元。",
        "目标利润新增销量 = 60000/4 = 15000 瓶。",
    ], 5.15, 2.0, 4.1, 3.7, BLUE, body_size=18)
    add_card(slide, "结论", [
        "保本销量为 10000 瓶。",
        "若要获利 6 万元，应销售 25000 瓶。",
        "估计无法销售 25000 瓶时，应提高售价或降低成本；如社会效益优先，可适当降低目标利润。",
    ], 9.52, 2.0, 2.9, 3.7, GOLD, body_size=15)

    # 21 Investment indicator framework
    slide = new_slide("无约束确定型投资决策", "投资方案经济性评价的核心是经济效果评价。")
    add_card(slide, "基本假设", [
        "投资项目独立。",
        "投资来源不受限制。",
        "投资结果是确定的。",
        "投资项目不可分割。",
    ], 0.72, 2.0, 3.9, 3.9, TEAL, body_size=19)
    add_card(slide, "评价指标分类", [
        "价值型：NPV、NAV、PC、AC。",
        "效率型：IRR、ERR、NPVR、R。",
        "时间型：静态与动态投资回收期。",
        "相对效果：ΔNPV、ΔIRR、ΔT。",
    ], 4.95, 2.0, 7.1, 3.9, BLUE, body_size=19)

    # 22 NPV
    slide = new_slide("净现值 NPV", "净现值是动态评价中最重要的指标之一。")
    add_formula(slide, "NPV = Σ[(CI - CO)_t (1 + i0)^(-t)]，t = 0...n", 0.9, 2.0, 9.7, 0.76, size=22)
    add_body(slide, [
        "CI：第 t 年现金流入额；CO：第 t 年现金流出额；i0：折现率。",
        "NPV 表示按基准折现率折到期初后，寿命期内可获得的净收益。",
        "单方案判断：NPV ≥ 0，经济上可接受；NPV < 0，应否定。",
        "多方案比较：在可比基础上，选 NPV 较大的方案。",
    ], y=3.05, size=22)

    # 23 NPV examples
    slide = new_slide("例 2-10 与例 2-11：折现率改变决策结论", "同一项目在不同基准收益率下，NPV 的符号可能改变。")
    add_card(slide, "例 2-10：i0 = 20%", [
        "投资 4 万元，年收入 1.5 万元，年运行费用 0.35 万元，4 年后残值 0.5 万元。",
        "NPV = -4 + (1.5-0.35)(P/A,20%,4) + 0.5(P/F,20%,4)",
        "NPV = -0.7818 万元 < 0，不合理。",
    ], 0.72, 2.0, 5.75, 4.0, RED, body_size=16)
    add_card(slide, "例 2-11：i0 = 5%", [
        "题设不变，仅基准收益率降为 5%。",
        "NPV = -4 + (1.5-0.35)(P/A,5%,4) + 0.5(P/F,5%,4)",
        "NPV = 0.48929 万元 > 0，值得投资。",
    ], 6.75, 2.0, 5.55, 4.0, GREEN, body_size=16)

    # 24 NPV curve
    slide = new_slide("NPV 与折现率的关系", "一般现金流结构下，NPV 会随 i0 增大而减小。")
    add_body(slide, [
        "折现率越高，未来现金流入的现值越小，现金流出的期初现值影响相对更大。",
        "在图形上，NPV 曲线与横轴的交点对应内部收益率 IRR。",
        "规定的基准折现率越高，通过评价标准的方案越少。",
        "国家或行业常制定基准收益率，用于投资调控和项目筛选。",
    ], x=0.72, y=2.0, w=5.8, h=4.6, size=21)
    add_npv_curve(slide)

    # 25 NAV, PC, AC
    slide = new_slide("净年值、费用现值与费用年值", "当需要年化比较或只比较费用时使用。")
    add_card(slide, "净年值 NAV", [
        "NAV = NPV(A/P, i0, n)。",
        "判断：NAV ≥ 0 可接受；NAV < 0 不可接受。",
        "与 NPV 等效，但以寿命期内每年等额收益表达。",
    ], 0.72, 2.0, 3.85, 3.9, TEAL, body_size=17)
    add_card(slide, "费用现值 PC", [
        "PC = Σ CO_t(P/F, i0, t)。",
        "适合收入或效用相同，只比较支出的方案。",
        "PC 越小越优。",
    ], 4.82, 2.0, 3.4, 3.9, GOLD, body_size=17)
    add_card(slide, "费用年值 AC", [
        "AC = PC(A/P, i0, n)。",
        "把费用现值年化。",
        "AC 越小越优。",
    ], 8.48, 2.0, 3.55, 3.9, BLUE, body_size=17)

    # 26 IRR
    slide = new_slide("内部收益率 IRR", "IRR 是使项目净现值等于零的折现率。")
    add_formula(slide, "NPV = Σ[(CI - CO)_t(1 + IRR)^(-t)] = 0", 0.9, 2.0, 8.8, 0.76, size=23)
    add_body(slide, [
        "判断规则：若 IRR ≥ i0，项目在经济效果上可以接受；若 IRR < i0，应否定。",
        "通常采用逐次试算并用线性内插法求近似值。",
        "内插公式：IRR = i_n + NPV(i_n) / [|NPV(i_{n+1})| + NPV(i_n)] × (i_{n+1} - i_n)。",
        "经济含义：项目寿命期内使未回收投资余额按同一收益率回收的能力。",
    ], y=3.1, size=21)

    slide = new_slide("例 2-12：用 IRR 判断项目可接受性", "教材表 2-2：净现金流量为 -100、20、30、20、40、40 万元。")
    add_card(slide, "试算", [
        "设 i1 = 10%，NPV1 = 10.16 万元。",
        "设 i2 = 15%，NPV2 = -4.02 万元。",
        "两个试算折现率分别得到一正一负的 NPV。",
    ], 0.75, 2.0, 4.0, 3.7, TEAL, body_size=18)
    add_card(slide, "内插", [
        "IRR = 10% + [(15%-10%) × 10.16/(10.16+4.02)]。",
        "IRR = 13.5%。",
    ], 5.0, 2.0, 3.3, 3.7, BLUE, body_size=18)
    add_card(slide, "决策", [
        "基准折现率 i0 = 12%。",
        "IRR = 13.5% > 12%。",
        "项目在经济效果上可以接受。",
    ], 8.55, 2.0, 3.6, 3.7, GREEN, body_size=18)

    # 28 ERR NPVR R
    slide = new_slide("效率型经济评价指标", "教材在 IRR 之外，还给出 ERR、NPVR 和投资收益率。")
    add_card(slide, "外部收益率 ERR", [
        "假定寿命期内所获得的净收益全部用于再投资。",
        "不同的是再投资收益率等于基准折现率。",
        "ERR ≥ i0 可接受，ERR < i0 不可接受。",
    ], 0.72, 2.0, 3.75, 4.1, TEAL, body_size=16)
    add_card(slide, "净现值率 NPVR", [
        "NPVR = NPV / I_p。",
        "表示单位投资现值带来的净现值。",
        "单方案评价时与 NPV 等效；多方案比较时常作为辅助指标。",
    ], 4.78, 2.0, 3.75, 4.1, GOLD, body_size=16)
    add_card(slide, "投资收益率 R", [
        "R = NB / I。",
        "常见形式包括全部投资收益率、权益投资收益率、投资利税率、投资利润率。",
        "未考虑资金时间价值和项目寿命，通常作为辅助指标。",
    ], 8.83, 2.0, 3.75, 4.1, BLUE, body_size=16)

    # 29 Payback
    slide = new_slide("时间型经济评价法", "投资回收期关注投资额被净收益补偿所需时间。")
    add_card(slide, "静态投资回收期 T", [
        "若年净收入不变：T = P / (B - C)。",
        "若年净收入不同：P = Σ(B_t - C_t)。",
        "实用公式：T = 正值出现年份 - 1 + |上年累计净现金流量| / 当年净现金流量。",
    ], 0.72, 2.0, 5.75, 4.0, TEAL, body_size=16)
    add_card(slide, "动态投资回收期 T_p", [
        "Σ(CI - CO)_t(1+i0)^(-t) = 0。",
        "实用公式同上，但使用折现后净现金流量。",
        "补充了资金时间价值，但仍忽略回收期之后的现金流。",
    ], 6.75, 2.0, 5.55, 4.0, BLUE, body_size=16)

    slide = new_slide("例 2-13：静态与动态回收期", "同一现金流用未折现和折现口径得到不同回收期。")
    add_card(slide, "静态回收期", [
        "教材表 2-3 中累计净现金流量在第 4 年由负转正。",
        "T = 3 + 3500 / 5000 = 3.7 年。",
    ], 0.75, 2.1, 5.3, 3.6, TEAL, body_size=19)
    add_card(slide, "动态回收期", [
        "折现率 i0 = 10%，按教材表 2-4 折现。",
        "第 5 年由负转正：T_p = 5 - 1 + |-1112| / 2794。",
        "T_p = 4.4 年。",
    ], 6.35, 2.1, 5.45, 3.6, BLUE, body_size=18)

    # 31 Relative effects
    slide = new_slide("相对经济效果评价法", "用于比较投资额不同的两个方案。")
    add_card(slide, "差额净现值 ΔNPV", [
        "ΔNPV = NPVA - NPVB。",
        "若 ΔNPV ≥ 0，投资额大的方案 A 经济效果好。",
        "若 ΔNPV < 0，投资额小的方案 B 经济效果好。",
    ], 0.72, 2.0, 3.75, 4.0, TEAL, body_size=16)
    add_card(slide, "差额内部收益率 ΔIRR", [
        "Σ(ΔCI - ΔCO)_t(1+ΔIRR)^(-t) = 0。",
        "若 ΔIRR ≥ i0，投资额大的方案更优。",
        "若 ΔIRR < i0，投资额小的方案更优。",
    ], 4.78, 2.0, 3.75, 4.0, GOLD, body_size=16)
    add_card(slide, "差额投资回收期 ΔT", [
        "ΔT = (I1 - I2)/(C2 - C1)。",
        "若 ΔT ≤ T_b，选择投资额大的 A。",
        "若 ΔT > T_b，选择投资额小的 B。",
    ], 8.83, 2.0, 3.75, 4.0, BLUE, body_size=16)

    # 32 Multi options
    slide = new_slide("多方案投资决策：基本思路", "单方案与多方案的关键区别在于方案之间的关系。")
    add_card(slide, "独立型方案", [
        "各方案现金流量独立，采用与否互不影响。",
        "用绝对效果检验：NPV ≥ 0、NAV ≥ 0、IRR ≥ i0 等。",
        "通过检验的方案可以接受。",
    ], 0.72, 2.0, 5.45, 4.0, TEAL, body_size=18)
    add_card(slide, "互斥型方案", [
        "各方案之间具有排他性，只能选择其中之一。",
        "先做绝对效果检验，再做相对效果检验。",
        "比较时要注意时间、计算期、收益费用、风险水平等可比性。",
    ], 6.5, 2.0, 5.7, 4.0, GOLD, body_size=18)

    slide = new_slide("例 2-14：独立型投资方案", "寿命均为 8 年，基准收益率 12%。")
    add_table(slide, [
        ["方案", "0 年", "1-8 年", "NPV", "NAV", "IRR", "结论"],
        ["A", "-100", "34", "68.912", "13.872", "29.7%", "接受"],
        ["B", "-170", "32", "-11.024", "-2.219", "10.1%", "拒绝"],
    ], 0.9, 2.1, 11.2, 1.65, font_size=15)
    add_body(slide, [
        "独立型方案只看自身是否达到最低经济要求。",
        "A 的 NPV、NAV、IRR 均满足要求，经济上可行。",
        "B 的 NPV 与 NAV 为负，IRR 低于 12%，应拒绝。",
    ], y=4.2, size=22)

    slide = new_slide("例 2-15：互斥型投资方案", "互斥方案不能只看 IRR 最大，还要看增量投资是否值得。")
    add_table(slide, [
        ["方案", "0 年", "1-10 年", "NPV", "NAV", "IRR"],
        ["X", "-20", "5.8", "12.8", "2.265", "26%"],
        ["Y", "-30", "7.8", "14.1", "2.495", "23%"],
    ], 0.85, 1.9, 11.5, 1.45, font_size=15)
    add_card(slide, "比较结论", [
        "单方案检验：X 与 Y 均可行。",
        "按 NPV、NAV：Y 优于 X；按 IRR：X 高于 Y，出现矛盾。",
        "增量检验：ΔNPV(Y-X)=1.3>0，ΔIRR=15%>12%。",
        "最终选择投资额较大的 Y，拒绝 X。",
    ], 0.95, 3.75, 11.0, 2.2, TEAL, body_size=18)

    # 35 Software
    slide = new_slide("投资决策软件：Excel 的 NPV 与 IRR", "教材使用 Excel 内建函数演示确定型投资项目评价。")
    add_card(slide, "NPV 函数", [
        "形式：NPV(rate, value1, value2, ...)。",
        "value 参数表示各期末现金流，时间间隔必须相等。",
        "若初始投资发生在第 1 期期初，不能放入 values，应在函数外相加。",
    ], 0.72, 2.0, 5.55, 4.0, TEAL, body_size=17)
    add_card(slide, "IRR 函数", [
        "形式：IRR(values, guess)。",
        "values 必须至少包含一个正值和一个负值。",
        "guess 可省略，Excel 默认 0.1；若迭代失败可能返回 #NUM!。",
    ], 6.58, 2.0, 5.55, 4.0, BLUE, body_size=17)

    slide = new_slide("例 2-16 与例 2-17：Excel 函数计算", "注意初始投资的时点处理。")
    add_card(slide, "例 2-16：NPV", [
        "服装店投资成本 $40000，前五年收入 $8000、$9200、$10000、$12000、$14500。",
        "年贴现率 8%，初始投资在期初。",
        "公式：NPV(8%, B2:B6) + B1 = $1922.06。",
    ], 0.72, 2.0, 5.65, 4.0, TEAL, body_size=16)
    add_card(slide, "例 2-17：IRR", [
        "初始投资 $70000，5 年净收益 $12000、$15000、$18000、$21000、$26000。",
        "B1:B6 分别包含上述现金流。",
        "IRR(B1:B6) = 8.66%。",
    ], 6.65, 2.0, 5.55, 4.0, GOLD, body_size=16)

    slide = new_slide("例 2-18：多个互斥项目的抉择", "不同使用寿命不能直接比较净现值，教材采用无限更新链思路。")
    add_card(slide, "题设", [
        "机器 1：安装成本 25000 元，5 年内每年贡献 7500 元。",
        "机器 2：安装成本 50000 元，9 年内每年贡献 10000 元。",
        "5 年或 9 年后残值均为 0；资本成本 10%。",
    ], 0.72, 2.0, 5.35, 4.1, TEAL, body_size=16)
    add_card(slide, "方法与结论", [
        "把每台机器视为使用寿命结束后无限重复购置。",
        "V = V_s + b^L V_s + b^(2L) V_s + ... = V_s/(1 - b^L)。",
        "资本成本 10% 时，机器 2 较优；低于 12.28% 买机器 2，12.28%-15.24% 买机器 1，高于 15.24% 均不买。",
    ], 6.35, 2.0, 5.8, 4.1, BLUE, body_size=16)

    # 38 Cases
    slide = new_slide("案例一：更新决策", "用净现值法和内部收益率法判断是否更换设备。")
    add_card(slide, "关键数据", [
        "新设备购价 440 万元，旧设备可售 190 万元，新增投资 250 万元。",
        "年销售收入增加 60 万元，材料及工资费用增加 17 万元，折旧增加 13 万元。",
        "每年新增净现金流量 43 万元，15 年后残值回收 20 万元。",
    ], 0.72, 2.0, 6.0, 4.15, TEAL, body_size=16)
    add_card(slide, "判断", [
        "ΔNPV = 430000×7.606 + 200000×0.239 - 2500000 = 818380 元。",
        "用内插法求得 IRR = 15.55%。",
        "IRR 高于规定贴现率 10%，置换方案可取。",
    ], 7.0, 2.0, 5.35, 4.15, GREEN, body_size=16)

    slide = new_slide("案例二：自制还是外购决策", "先计算自制相对外购的增量现金流，再算增量净现值。")
    add_card(slide, "题设要点", [
        "年需零件 80000 件，外购价 10 元/件。",
        "自制需专用设备 380000 元，寿命 4 年，残值 20000 元；流动资本 100000 元。",
        "自制单位变动成本 6 元，年新增固定成本 150000 元，税率 40%，资本成本 12%。",
    ], 0.72, 2.0, 6.0, 4.25, TEAL, body_size=15)
    add_card(slide, "结论", [
        "自制年成本：80000×6 + 150000 + 90000 = 720000 元。",
        "外购年成本：80000×10 = 800000 元。",
        "Δ 年经营现金流 = [(-720000)-(-800000)]×(1-40%) + 90000 = 138000 元。",
        "ΔNPV = 15407 元 > 0，自制优于外购。",
    ], 7.0, 2.0, 5.35, 4.25, GOLD, body_size=15)

    slide = new_slide("案例三：投资时机决策", "当投资收益会随等待而增加时，需要比较开采年度的净现值。")
    add_card(slide, "教材数据", [
        "开采年度可选 0-5 年。",
        "净收益随推迟开采而上升，但增长率逐年下降。",
        "净现值序列：7000、8196、8967、9403、9562、9510 万元。",
    ], 0.72, 2.0, 5.6, 4.0, TEAL, body_size=17)
    add_card(slide, "决策含义", [
        "第四年以前，收入增长率大于资本成本，应继续等待。",
        "第四年后，收入增长率低于资本成本。",
        "第四年开采净现值最大，最佳投资时机为第 4 年。",
    ], 6.65, 2.0, 5.55, 4.0, BLUE, body_size=17)

    slide = new_slide("案例四：资本限量决策", "资本受限时要从多个项目中选组合，而不是只看单个项目指标。")
    add_table(slide, [
        ["方案", "投资额", "净现值", "现值指数"],
        ["A", "2000000", "1200000", "0.60"],
        ["B", "1200000", "540000", "0.45"],
        ["H", "1500000", "570000", "0.38"],
        ["D", "900000", "225000", "0.25"],
        ["C", "400000", "50000", "0.13"],
        ["E", "1300000", "286000", "0.22"],
    ], 0.72, 1.92, 6.25, 3.2, font_size=13)
    add_card(slide, "教材结论", [
        "按现值指数初筛：A、B、H、D、C，总投资 6000000 元，总 NPV = 2585000 元。",
        "若用 E 替代 D、C，投资额不变，NPV 可提高到 2596000 元。",
        "资本限量决策中，现值指数法只可作为筛选工具，最终仍要验证组合净现值最大。",
    ], 7.25, 2.0, 5.1, 4.0, GOLD, body_size=15)

    # 42 Summary and keywords
    slide = new_slide("本章小结", "确定型决策分析是在完全确定自然状态下进行的经济效果评价。")
    add_body(slide, [
        "确定型决策要求目标、自然状态、行动方案和损益结果明确。",
        "现金流量与货币时间价值是投资决策评价的共同基础。",
        "盈亏平衡分析用量本利关系找出保本边界和目标利润所需销量。",
        "无约束投资评价可用价值型、效率型、时间型和相对经济效果指标。",
        "独立型方案重在绝对效果检验，互斥型方案还必须进行相对效果检验。",
        "Excel 中 NPV、IRR 等函数可用于快速计算，但必须注意现金流发生时点。",
    ], y=1.95, size=21)

    slide = new_slide("关键词", "教材关键词的授课化呈现。")
    add_table(slide, [
        ["中文关键词", "英文对照", "授课提示"],
        ["确定型", "determination", "自然状态唯一且已知"],
        ["无约束", "no stipulation", "资金等约束暂不限制"],
        ["现金流", "the cash flow", "以实际收付为口径"],
        ["时间价值", "time value", "不同时间金额需等值换算"],
        ["盈亏平衡", "the balance of profit and loss", "收入等于成本、利润为零"],
        ["边际贡献", "the limit contribute", "先补偿固定成本，再形成利润"],
    ], 0.65, 1.95, 12.05, 4.5, font_size=14)

    # Exercises overview
    slide = new_slide("习题与课堂训练", "教材习题覆盖时间价值、盈亏平衡、回收期、IRR、设备更新和互斥方案。")
    add_card(slide, "基础计算", [
        "习题 1：递增年金现值。",
        "习题 2：降价与广告费变化下的盈亏平衡点。",
        "习题 3：设备投资 IRR 与最高可接受购价。",
        "习题 4：两方案投资回收期。",
    ], 0.72, 2.0, 3.75, 4.0, TEAL, body_size=17)
    add_card(slide, "投资评价", [
        "习题 5：用 IRR 评价配件厂投资。",
        "习题 6：四种还款方式的总金额与现值比较。",
        "习题 8：两个独立方案的经济可行性。",
    ], 4.78, 2.0, 3.75, 4.0, GOLD, body_size=17)
    add_card(slide, "综合决策", [
        "习题 7：技术革新新旧方案比较。",
        "习题 9：分期投资项目可行性。",
        "习题 10：折现率 10% 与 20% 下互斥方案取舍。",
    ], 8.83, 2.0, 3.75, 4.0, BLUE, body_size=17)

    # Appendix divider
    slide = prs.slides.add_slide(blank)
    add_bg(slide)
    divider = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.0), Inches(2.45), SLIDE_W, Inches(1.7))
    divider.fill.solid()
    divider.fill.fore_color.rgb = NAVY
    divider.line.fill.background()
    t = slide.shapes.add_textbox(Inches(0.75), Inches(2.75), Inches(11.8), Inches(0.8))
    r = t.text_frame.paragraphs[0].add_run()
    r.text = "附录：教材第二章逐页放大校对图"
    set_mixed_font(r, 34, bold=True, color=RGBColor(255, 255, 255))
    st = slide.shapes.add_textbox(Inches(0.78), Inches(4.35), Inches(11.2), Inches(0.5))
    r = st.text_frame.paragraphs[0].add_run()
    r.text = "每页教材拆分为上半页与下半页，便于课堂追溯原文、表格、公式和例题。"
    set_mixed_font(r, 20, color=NAVY)
    add_footer(slide, section="附录 教材原文校对", page_no=slide_no)
    slide_no += 1

    # Appendix source panels
    for printed, suffix, img_path in panels:
        slide = prs.slides.add_slide(blank)
        add_bg(slide)
        header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, Inches(0.52))
        header.fill.solid()
        header.fill.fore_color.rgb = TEAL_DARK
        header.line.fill.background()
        tx = slide.shapes.add_textbox(Inches(0.55), Inches(0.11), Inches(8.8), Inches(0.3))
        r = tx.text_frame.paragraphs[0].add_run()
        r.text = f"教材页 {printed} · {suffix}"
        set_mixed_font(r, 14, bold=True, color=RGBColor(255, 255, 255))
        fit_picture(slide, img_path, 0.35, 0.7, 12.65, 6.2)
        add_footer(slide, section="附录 教材原文校对", page_no=slide_no)
        slide_no += 1

    prs.save(PPTX_PATH)
    return PPTX_PATH, len(prs.slides)


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pptx, slide_count = create_presentation()
    print(f"Created: {pptx}")
    print(f"Slides: {slide_count}")
