"""Extract English invoice amounts from aligned word boxes."""
import json
import re
import sys
from .verification import reconcile_invoice

LABELS = {"subtotal": "subtotal", "sub total": "subtotal", "tax": "tax",
          "sales tax": "tax", "total": "total", "total due": "total",
          "grand total": "total", "amount due": "total"}
MONEY = re.compile(r"\$?(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{2}")


def center(word):
    return (word["box"][1] + word["box"][3]) / 2


def rows(words):
    # Merge OCR fragments split across columns, without crossing pages.
    row = []
    for w in sorted(words, key=lambda x: (x["page"], center(x))):
        if row:
            first = row[0]
            tolerance = 0.55 * (first["box"][3] - first["box"][1])
            if w["page"] != first["page"] or center(w) - center(first) > tolerance:
                yield sorted(row, key=lambda x: x["box"][0])
                row = []
        row.append(w)
    if row:
        yield sorted(row, key=lambda x: x["box"][0])


def extract_invoice(words, cutoff=85):
    evidence = {key: [] for key in ("subtotal", "tax", "total")}
    for row in rows(words):
        text = " ".join(w["text"] for w in row)
        label = " ".join(w["text"] for w in row[:-1]).casefold().rstrip(" :$")
        key = LABELS.get(label)
        if not key:
            continue
        raw = row[-1]["text"]
        value = raw.strip("$").replace(",", "") if MONEY.fullmatch(raw) else None
        scores = [w["confidence"] for w in row if w["confidence"] is not None]
        confidence = min(scores, default=None)
        evidence[key].append(dict(value=value, page=row[-1]["page"], text=text,
                                  box=row[-1]["box"], confidence=confidence))
    fields = {}
    reasons = []
    for key, matches in evidence.items():
        value = matches[0]["value"] if len(matches) == 1 else None
        if value is None:
            reasons.append(f"{key}: missing, ambiguous or malformed")
        elif matches[0]["confidence"] is not None and matches[0]["confidence"] < cutoff:
            reasons.append(f"{key}: low confidence")
        fields[key] = dict(value=value, evidence=matches)
    check = reconcile_invoice(*(fields[k]["value"] for k in ("subtotal", "tax", "total")))
    if check["status"] != "consistent":
        reasons.append("Totals could not be reconciled")
    return dict(status="review" if reasons else "consistent", reasons=reasons,
                fields=fields, reconciliation=check)


if __name__ == "__main__":
    from .scan import extract
    print(json.dumps(extract_invoice(extract(sys.argv[1], *sys.argv[2:])), indent=2))
