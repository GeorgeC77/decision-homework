from pathlib import Path
from zipfile import ZipFile
import re

from pptx import Presentation


pptx_path = Path("output/第二章_确定型决策分析_高质量课件.pptx")
prs = Presentation(str(pptx_path))
print(f"File: {pptx_path}")
print(f"Size: {pptx_path.stat().st_size / 1024 / 1024:.2f} MB")
print(f"Slides: {len(prs.slides)}")
print(f"Width x Height: {prs.slide_width} x {prs.slide_height}")

font_hits = {"楷体": 0, "Times New Roman": 0, "Calibri": 0}
slide_xml_count = 0
with ZipFile(pptx_path) as zf:
    for name in zf.namelist():
        if name.startswith("ppt/slides/slide") and name.endswith(".xml"):
            slide_xml_count += 1
            text = zf.read(name).decode("utf-8", errors="ignore")
            for font in font_hits:
                font_hits[font] += text.count(font)
print(f"Slide XML files: {slide_xml_count}")
for font, count in font_hits.items():
    print(f"Font marker {font}: {count}")
