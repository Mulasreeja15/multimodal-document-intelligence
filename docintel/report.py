"""Generate a self-contained local review file. It includes the full document."""

import base64, io, json, sys
from pathlib import Path
from PIL import Image
from .scan import extract, group


def thumbnail(image):
    image = image.convert("RGB")
    image.thumbnail((1100, 1600))
    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def build(path, method="standard"):
    path = Path(path)
    blocks = group(extract(path, method))
    pages = []

    def add(im, w, h):
        lines = []
        for b in blocks:
            if b["page"] != len(pages) + 1:
                continue
            x, y, r, d = b["box"]
            lines.append(
                dict(
                    text=b["text"],
                    box=[
                        100 * x / w,
                        100 * y / h,
                        100 * (r - x) / w,
                        100 * (d - y) / h,
                    ],
                )
            )
        pages.append(dict(image=thumbnail(im), lines=lines))

    if path.suffix.lower() == ".pdf":
        import pypdfium2 as pdfium

        with pdfium.PdfDocument(path) as doc:
            for page in doc:
                w, h = page.get_size()
                add(page.render(scale=min(2, 1600 / max(w, h))).to_pil(), w, h)
    else:
        with Image.open(path) as im:
            add(im, *im.size)
    template = Path(__file__).with_name("review.html").read_text()
    return template.replace("/*PAGES*/", json.dumps(pages).replace("<", "\\u003c"))


if __name__ == "__main__":
    dest = Path("artifacts/review.html")
    dest.parent.mkdir(exist_ok=True)
    dest.write_text(
        build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "standard"),
        encoding="utf8",
    )
    print(dest)
