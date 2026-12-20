from docintel.verification import verify_field, reconcile_invoice

def test_evidence():
    blocks = [{"page":1,"text":"Invoice ID AB-123"}]
    assert verify_field("AB-123",blocks)["status"]=="supported"
    assert verify_field("AB-12",blocks)["value"] is None
    assert verify_field("missing",blocks)["status"]=="review"

def test_ambiguous():
    blocks=[{"page":1,"text":"Total 100"},{"page":2,"text":"Total 100"}]
    assert verify_field("100",blocks)["status"]=="review"

def test_arithmetic():
    assert reconcile_invoice("10.00","0.80","10.80")["status"]=="consistent"
    assert reconcile_invoice("10","1","20")["status"]=="review"
    assert reconcile_invoice("NaN","1","20")["status"]=="review"
