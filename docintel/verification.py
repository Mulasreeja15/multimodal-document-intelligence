from decimal import Decimal, InvalidOperation
import re

def normalize(text):
    return " ".join(str(text).casefold().split())

def evidence_matches(value, blocks):
    needle = normalize(value)
    if not needle:
        return []
    pattern = re.compile(r"(?<!\w)" + re.escape(needle) + r"(?!\w)")
    return [block for block in blocks if pattern.search(normalize(block["text"]))]

def verify_field(value, blocks):
    matches = evidence_matches(value, blocks)
    return {"value": value if matches else None,
            "status": "supported" if len(matches) == 1 else "review",
            "evidence": matches}

def reconcile_invoice(subtotal, tax, total, tolerance="0.01"):
    try:
        s,t,g,tol = map(lambda x: Decimal(str(x)), (subtotal,tax,total,tolerance))
        if not all(x.is_finite() for x in (s,t,g,tol)) or tol < 0:
            raise ValueError("Invalid amount")
        difference = g-s-t
        return {"status":"consistent" if abs(difference)<=tol else "review",
                "difference":str(difference)}
    except (InvalidOperation, ValueError, TypeError):
        return {"status":"review","difference":None}
