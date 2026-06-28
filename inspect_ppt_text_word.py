from pathlib import Path
from zipfile import ZipFile

from docx import Document


docx = Path("output/第二章_确定型决策分析_PPT文本整理版.docx")
doc = Document(str(docx))
paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
example_lines = [p for p in paragraphs if "例 2-" in p or "例2-" in p]
slide_lines = [p for p in paragraphs if p.startswith("幻灯片 ")]
joined = "\n".join(paragraphs)
missing_examples = [
    f"例 2-{idx}"
    for idx in range(1, 19)
    if f"例 2-{idx}" not in joined and f"例2-{idx}" not in joined
]

with ZipFile(docx) as zf:
    xml = "\n".join(
        zf.read(name).decode("utf-8", errors="ignore")
        for name in zf.namelist()
        if name.startswith("word/") and name.endswith(".xml")
    )

print(f"File: {docx}")
print(f"Size: {docx.stat().st_size / 1024:.1f} KB")
print(f"Paragraphs: {len(paragraphs)}")
print(f"Slide headings: {len(slide_lines)}")
print(f"Example lines: {len(example_lines)}")
print(f"Missing examples: {', '.join(missing_examples) if missing_examples else 'None'}")
print(f"Font marker 楷体: {xml.count('楷体')}")
print(f"Font marker Times New Roman: {xml.count('Times New Roman')}")
print("Preview:")
for line in paragraphs[:12]:
    print(line)
