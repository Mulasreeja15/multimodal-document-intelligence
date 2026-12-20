from docintel.report import build
from docintel.scan import extract, group
from docintel.benchmark import inside
from reportlab.pdfgen.canvas import Canvas
from PIL import Image, ImageDraw, ImageFont
import pytest, shutil


def test_native(tmp_path):
    p = tmp_path / "fixture.pdf"
    c = Canvas(str(p))
    c.drawString(40, 700, "Invoice 245")
    c.showPage()
    c.drawString(40, 600, "Total 108.00 </script>")
    c.save()
    lines = group(extract(p))
    assert [r["page"] for r in lines] == [1, 2]
    html = build(p)
    assert "Total 108.00" in html and html.count("</script>") == 1


def test_region():
    assert inside({"box": [0, 0, 20, 20]}, [5, 5, 11, 11])
    assert not inside({"box": [0, 0, 20, 20]}, [15, 15, 20, 20])


@pytest.mark.skipif(not shutil.which("tesseract"), reason="OCR binary unavailable")
def test_scan_pdf(tmp_path):
    from reportlab.lib.utils import ImageReader

    im = Image.new("RGB", (800, 240), "white")
    ImageDraw.Draw(im).text(
        (60, 70), "Invoice 245", font=ImageFont.load_default(size=62), fill="black"
    )
    p = tmp_path / "scan.pdf"
    c = Canvas(str(p), pagesize=(400, 120))
    c.drawImage(ImageReader(im), 0, 0, 400, 120)
    c.save()
    assert "245" in " ".join(w["text"] for w in extract(p))
