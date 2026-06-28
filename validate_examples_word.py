from pathlib import Path
from zipfile import ZipFile

from docx import Document


docx = Path("output/第二章_确定型决策分析_例题原样汇总.docx")
doc = Document(str(docx))
heading_count = sum(1 for p in doc.paragraphs if p.text.strip().startswith(tuple(f"{i}." for i in range(1, 19))))
with ZipFile(docx) as zf:
    images = [name for name in zf.namelist() if name.startswith("word/media/")]
    xml = "\n".join(
        zf.read(name).decode("utf-8", errors="ignore")
        for name in zf.namelist()
        if name.startswith("word/") and name.endswith(".xml")
    )
print(f"File: {docx}")
print(f"Size: {docx.stat().st_size / 1024 / 1024:.2f} MB")
print(f"Paragraphs: {len(doc.paragraphs)}")
print(f"Headings starting 1-18: {heading_count}")
print(f"Embedded media: {len(images)}")
print(f"Font marker 楷体: {xml.count('楷体')}")
print(f"Font marker Times New Roman: {xml.count('Times New Roman')}")
