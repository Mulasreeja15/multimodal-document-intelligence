"""Local OCR and native PDF word extraction with page-relative coordinates."""

import csv, io, os, subprocess, sys, json
from pathlib import Path
from PIL import Image
from .verification import verify_field


def ocr(image, scale=1, page=1, psm=3):
    if scale not in (1, 2):
        raise ValueError("Expected scale 1 or 2")
    w, h = image.size
    if w * h * scale**2 > 32000000:
        raise ValueError("Page too large")
    buf = io.BytesIO()
    image.convert("L").resize((w * scale, h * scale), Image.Resampling.LANCZOS).save(
        buf, "PNG"
    )
    raw = subprocess.run(
        ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", str(psm), "tsv"],
        input=buf.getvalue(),
        capture_output=True,
        env=dict(os.environ, OMP_THREAD_LIMIT="1"),
        check=True,
        timeout=90,
    ).stdout.decode()
    words = []
    for r in csv.DictReader(io.StringIO(raw), delimiter="\t", quoting=csv.QUOTE_NONE):
        if not r["text"] or not r["text"].strip():
            continue
        x, y, a, b = [int(r[k]) / scale for k in ["left", "top", "width", "height"]]
        words.append(
            dict(
                page=page,
                text=r["text"],
                box=[x, y, x + a, y + b],
                line=[r["block_num"], r["par_num"], r["line_num"]],
                confidence=float(r["conf"]),
            )
        )
    return words


def extract(path, method="standard"):
    def read(im, page=1, scale=1):
        if method == "standard":
            return ocr(im, scale, page)
        from .engines import detect

        words = detect(im, method, page)
        for word in words:
            word["box"] = [v / scale for v in word["box"]]
        return words

    path = Path(path)
    if path.stat().st_size > 25 * 1024**2:
        raise ValueError("File over 25 MiB")
    if path.suffix.lower() != ".pdf":
        with Image.open(path) as im:
            return read(im)
    import pdfplumber, pypdfium2 as pdfium

    words = []
    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) > 30:
            raise ValueError("Maximum 30 pages")
        for i, p in enumerate(pdf.pages, 1):
            native = p.extract_words()
            if native:
                words.extend(
                    dict(
                        page=i,
                        text=r["text"],
                        box=[r["x0"], r["top"], r["x1"], r["bottom"]],
                        line=[round(r["top"] / 4)],
                        confidence=None,
                    )
                    for r in native
                )
            else:
                if p.width * p.height * 4 > 32000000:
                    raise ValueError("Page too large")
                with pdfium.PdfDocument(path) as doc:
                    words.extend(
                        read(doc[i - 1].render(scale=2).to_pil(), page=i, scale=2)
                    )
    return words


def group(words):
    lines = {}
    for w in words:
        key = (w["page"], *w["line"])
        lines.setdefault(key, []).append(w)
    out = []
    for line in lines.values():
        boxes = [w["box"] for w in line]
        out.append(
            dict(
                page=line[0]["page"],
                text=" ".join(w["text"] for w in line),
                box=[
                    fn(b[j] for b in boxes) for j, fn in enumerate([min, min, max, max])
                ],
            )
        )
    return out


if __name__ == "__main__":
    blocks = group(extract(sys.argv[1]))
    print(
        json.dumps(
            verify_field(sys.argv[2], blocks) if len(sys.argv) > 2 else blocks, indent=2
        )
    )
