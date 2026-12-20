from pathlib import Path
import json
import math


def test_counts_and_coverage():
    r = json.loads((Path(__file__).parents[1]/"layout.json").read_text())
    assert sum(r[k] for k in ["tp","tn","fp","fn"]) == r["evaluated"] <= r["words"]
    assert math.isclose(r["f1"], 2*r["tp"]/(2*r["tp"]+r["fp"]+r["fn"]))
