from pathlib import Path
from PIL import Image, ImageOps, ImageDraw


src = Path("output/page_images")
out = Path("output/contact_sheets")
out.mkdir(parents=True, exist_ok=True)

images = sorted(src.glob("pdf_page_0*_image_1.jpg"))
chapter = [p for p in images if 28 <= int(p.name.split("_")[2]) <= 60]

thumb_w = 760
pad = 24
cols = 2
rows_per_sheet = 3
font_h = 32

for sheet_idx in range(0, len(chapter), cols * rows_per_sheet):
    batch = chapter[sheet_idx : sheet_idx + cols * rows_per_sheet]
    thumbs = []
    for path in batch:
        img = Image.open(path).convert("RGB")
        scale = thumb_w / img.width
        resized = img.resize((thumb_w, int(img.height * scale)))
        canvas = Image.new("RGB", (thumb_w, resized.height + font_h), "white")
        canvas.paste(resized, (0, font_h))
        draw = ImageDraw.Draw(canvas)
        draw.text((8, 6), path.stem.replace("_image_1", ""), fill=(0, 0, 0))
        thumbs.append(canvas)
    cell_w = thumb_w
    cell_h = max(t.height for t in thumbs) if thumbs else 0
    sheet = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows_per_sheet * cell_h + (rows_per_sheet + 1) * pad), (245, 245, 245))
    for idx, thumb in enumerate(thumbs):
        row, col = divmod(idx, cols)
        x = pad + col * (cell_w + pad)
        y = pad + row * (cell_h + pad)
        sheet.paste(thumb, (x, y))
    out_path = out / f"chapter2_sheet_{sheet_idx // (cols * rows_per_sheet) + 1}.jpg"
    sheet.save(out_path, quality=90)
    print(out_path)
