"""Local engines with a common word-box representation."""

from functools import lru_cache
import re
from .scan import ocr


@lru_cache(maxsize=1)
def engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR(intra_op_num_threads=1, inter_op_num_threads=1)


def detect(image, method="sparse", page=1):
    if method == "sparse":
        return ocr(image, 2, page, 11)
    if method != "neural":
        raise ValueError("Unknown engine")
    import numpy as np

    if image.width * image.height > 16000000:
        raise ValueError("Page too large")
    results, _ = engine()(np.asarray(image.convert("RGB"))[:, :, ::-1].copy())
    words = []
    for i, (poly, text, score) in enumerate(results or []):
        xs, ys = zip(*poly)
        left, right = min(xs), max(xs)
        # Approximate word centers from character offsets inside each OCR polygon.
        step = (right - left) / max(1, len(text))
        for m in re.finditer(r"\S+", text):
            words.append(
                dict(
                    page=page,
                    text=m.group(),
                    line=[i],
                    confidence=float(score) * 100,
                    box=[
                        left + step * m.start(),
                        min(ys),
                        left + step * m.end(),
                        max(ys),
                    ],
                )
            )
    return words
