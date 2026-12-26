"""Build a browser-only demo from the existing fictional invoice viewer."""
from pathlib import Path
import subprocess, sys

root = Path(__file__).resolve().parents[1]
subprocess.run([sys.executable, "example.py"], cwd=root, check=True)
path = root / "artifacts/review.html"
html = path.read_text(encoding="utf8")
html = html.replace('<label>Text or amount', '<label>Demo PDF, PNG or JPEG (8 MB max)<input id="upload" type="file" accept="application/pdf,image/png,image/jpeg"></label><button id="read" type="button">Read page with browser OCR</button><p id="invoice" aria-live="polite"></p><label>Text or amount', 1)
html = html.replace("</script>", '</script><script src="./web-assets/tesseract.min.js"></script><script src="./browser-ocr.js"></script>', 1)
from shutil import copyfile
out = root / "public"
out.mkdir(exist_ok=True)
(out / "index.html").write_text(html, encoding="utf8")
copyfile(root / "artifacts/sample.pdf", out / "sample.pdf")
copyfile(root / "pages/browser-ocr.js", out / "browser-ocr.js")
