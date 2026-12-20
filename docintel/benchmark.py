"""Read annotated FUNSD answer regions after running OCR on entire pages."""

import hashlib, json, io, zipfile, time, sys, statistics
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
from .scan import ocr
from .engines import detect
from .verification import normalize


def inside(word, box):
    x, y, r, b = word["box"]
    return box[0] <= (x + r) / 2 < box[2] and box[1] <= (y + b) / 2 < box[3]


def measure(args):
    path, key, scale = args
    with zipfile.ZipFile(path) as z:
        labels = json.loads(z.read(key))["form"]
        im = Image.open(
            io.BytesIO(
                z.read(
                    key.replace("/annotations/", "/images/").replace(".json", ".png")
                )
            )
        )
    start = time.perf_counter()
    words = ocr(im, scale) if isinstance(scale, int) else detect(im, scale)
    seconds = time.perf_counter() - start
    counts = dict(fields=0, exact=0, blank=0, errors=0)
    for item in labels:
        if item["label"] != "answer" or not normalize(item["text"]):
            continue
        text = normalize(" ".join(w["text"] for w in words if inside(w, item["box"])))
        counts["fields"] += 1
        counts[
            "blank"
            if not text
            else "exact"
            if text == normalize(item["text"])
            else "errors"
        ] += 1
    return dict(**counts, seconds=seconds)


def run(path, extra=False):
    if (
        hashlib.sha256(Path(path).read_bytes()).hexdigest()
        != "c31735649e4f441bcbb4fd0f379574f7520b42286e80b01d80b445649d54761f"
    ):
        raise ValueError("Unexpected FUNSD archive")
    with zipfile.ZipFile(path) as z:
        keys = sorted(
            k
            for k in z.namelist()
            if k.startswith("dataset/testing_data/annotations/") and k.endswith(".json")
        )
    assert len(keys) == 50
    results = {}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for scale in ["sparse", "neural"] if extra else [1, 2]:
            rows = list(pool.map(measure, [(path, k, scale) for k in keys]))
            summary = {
                k: sum(r[k] for r in rows)
                for k in ["fields", "exact", "blank", "errors"]
            }
            results[str(scale)] = dict(
                **summary,
                pages=len(rows),
                median_seconds=round(statistics.median(r["seconds"] for r in rows), 3),
            )
            print(results, flush=True)
            Path("engines.json" if extra else "benchmark.json").write_text(
                json.dumps(results, indent=2)
            )


if __name__ == "__main__":
    run(sys.argv[1], "--extra" in sys.argv)
