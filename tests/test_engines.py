from PIL import Image
from docintel import engines
import pytest


def test_bounds(monkeypatch):
    result = [([[10, 5], [110, 5], [110, 15], [10, 15]], "one two", 0.95)]
    monkeypatch.setattr(engines, "engine", lambda: lambda im: (result, None))
    words = engines.detect(Image.new("RGB", (120, 20)), "neural", 3)
    assert words[1]["text"] == "two" and words[1]["page"] == 3
    assert words[0]["box"][2] < words[1]["box"][0]
    assert words[1]["box"][2] == pytest.approx(110)


def test_invalid():
    with pytest.raises(ValueError):
        engines.detect(None, "unknown")
