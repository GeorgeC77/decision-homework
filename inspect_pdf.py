from pathlib import Path
from pypdf import PdfReader


def normalize_space(text: str) -> str:
    return " ".join((text or "").split())


pdfs = list(Path("Tutorial").glob("*.pdf"))
if not pdfs:
    raise SystemExit("No PDF found in Tutorial")

pdf_path = pdfs[0]
reader = PdfReader(str(pdf_path))
print(f"PDF: {pdf_path.name}")
print(f"Pages: {len(reader.pages)}")

print("\nOutline:")
try:
    outlines = reader.outline

    def walk(items, level=0):
        for item in items:
            if isinstance(item, list):
                walk(item, level + 1)
            else:
                title = getattr(item, "title", str(item))
                try:
                    page_no = reader.get_destination_page_number(item) + 1
                    print(f"{'  ' * level}{page_no:>4} {title}")
                except Exception:
                    print(f"{'  ' * level}???? {title}")

    walk(outlines)
except Exception as exc:
    print(f"Outline unavailable: {exc}")

print("\nKeyword hits:")
keywords = ["第二章", "确定性决策", "确定型决策", "确定性", "风险型决策", "不确定"]
for i, page in enumerate(reader.pages, start=1):
    text = page.extract_text() or ""
    compact = normalize_space(text)
    for kw in keywords:
        if kw in compact:
            print(f"page {i}: {kw}: {compact[:220]}")
            break

print("\nFirst 20 page snippets:")
for i in range(min(20, len(reader.pages))):
    text = normalize_space(reader.pages[i].extract_text() or "")
    print(f"--- page {i+1} ---")
    print(text[:1000])
