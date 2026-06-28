from pathlib import Path
from pypdf import PdfReader


out_dir = Path("output/page_images")
out_dir.mkdir(parents=True, exist_ok=True)

pdf_path = next(Path("Tutorial").glob("*.pdf"))
reader = PdfReader(str(pdf_path))

pages = list(range(27, 60))  # zero-based; Chapter 2 printed pages 17-49
for page_index in pages:
    page = reader.pages[page_index]
    print(f"Page {page_index + 1}: {len(page.images)} images")
    for image_index, image in enumerate(page.images):
        suffix = Path(image.name).suffix or ".png"
        out_path = out_dir / f"pdf_page_{page_index + 1:03d}_image_{image_index + 1}{suffix}"
        out_path.write_bytes(image.data)
        print(f"  {out_path} {len(image.data)} bytes")
