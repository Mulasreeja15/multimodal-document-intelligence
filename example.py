"""Create a fictional invoice and its HTML review copy."""

from reportlab.pdfgen.canvas import Canvas
from pathlib import Path
from docintel.report import build

root = Path("artifacts")
root.mkdir(exist_ok=True)
pdf = root / "sample.pdf"
c = Canvas(str(pdf), pagesize=(600, 680))


def label(x, y, s, size=14, font="Helvetica"):
    c.setFont(font, size)
    c.drawString(x, y, s)


c.setFillColorRGB(0.16, 0.17, 0.26)
label(42, 618, "Willow Studio", 28, "Times-Bold")
label(410, 618, "SAMPLE INVOICE", 14, "Helvetica-Bold")
label(42, 558, "Bill to")
label(42, 529, "Fieldwork Design", 18)
label(410, 558, "Invoice  WS-042")
label(410, 529, "10 April 2026")
c.setFillColorRGB(0.94, 0.93, 0.97)
c.rect(40, 423, 520, 44, fill=1, stroke=0)
c.setFillColorRGB(0.16, 0.17, 0.26)
for y, a, b in [
    (439, "Description", "Amount"),
    (385, "Document scanning", "80.00"),
    (348, "Index preparation", "20.00"),
    (266, "Subtotal", "100.00"),
    (226, "Tax", "8.00"),
    (176, "Total due", "108.00"),
]:
    label(55, y, a, 15, "Helvetica-Bold" if y in [439, 176] else "Helvetica")
    label(470, y, b, 15)
c.line(42, 310, 558, 310)
label(42, 55, "Fictional document for software testing only.", 12)
c.save()
(root / "review.html").write_text(build(pdf), encoding="utf8")
