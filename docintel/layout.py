"""Fine-tune the last LayoutLMv3 block on binary FUNSD answer tags."""
import json
import random
import sys
from pathlib import Path
import torch
from PIL import Image
from transformers import LayoutLMv3Processor, LayoutLMv3ForTokenClassification, set_seed


def encode(path, processor):
    image = Image.open(path.parent.parent / "images" / (path.stem + ".png")).convert("RGB")
    words, boxes, tags = [], [], []
    for field in json.loads(path.read_text())["form"]:
        for word in field["words"]:
            if word["text"].strip():
                words.append(word["text"])
                boxes.append([max(0, min(1000, int(1000*v/d))) for v,d in
                              zip(word["box"], image.size*2)])
                tags.append(int(field["label"] == "answer"))
    return processor(image, words, boxes=boxes, word_labels=tags, truncation=True,
                     max_length=512, return_tensors="pt"), len(tags)


def run(root, base):
    set_seed(42)
    torch.set_num_threads(4)
    processor = LayoutLMv3Processor.from_pretrained(base, apply_ocr=False)
    model = LayoutLMv3ForTokenClassification.from_pretrained(base, num_labels=2)
    model.requires_grad_(False)
    model.layoutlmv3.encoder.layer[-1].requires_grad_(True)
    model.classifier.requires_grad_(True)
    opt = torch.optim.AdamW([
        {"params": model.classifier.parameters(), "lr": 0.0005},
        {"params": model.layoutlmv3.encoder.layer[-1].parameters(), "lr": 0.00003}
    ])
    train, test = [sorted((root / split / "annotations").glob("*.json"))
                   for split in ("training_data", "testing_data")]
    if (len(train), len(test)) != (149, 50):
        raise ValueError("Expected the official FUNSD dataset directory")
    random.shuffle(train)
    model.train()
    model.layoutlmv3.eval()
    model.layoutlmv3.encoder.layer[-1].train()
    for i, path in enumerate(train):
        batch, _ = encode(path, processor)
        opt.zero_grad()
        loss = model(**batch).loss
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        if i % 20 == 0:
            print(i, loss.item(), flush=True)
    model.eval()
    Path("artifacts").mkdir(exist_ok=True)
    torch.save({k:v.detach() for k,v in model.named_parameters() if v.requires_grad},
               "artifacts/answer-head.pt")
    counts = torch.zeros(4, dtype=torch.long)
    total = 0
    with torch.no_grad():
        for path in test:
            batch, n = encode(path, processor)
            total += n
            gold = batch.pop("labels")
            pred = model(**batch).logits.argmax(-1)
            keep = gold != -100
            counts += torch.bincount(2*gold[keep]+pred[keep], minlength=4)
    tn, fp, fn, tp = counts.tolist()
    report = dict(train_pages=len(train), test_pages=len(test), words=total,
                  evaluated=int(counts.sum()), tp=tp, fp=fp, fn=fn, tn=tn,
                  precision=tp/max(tp+fp,1), recall=tp/max(tp+fn,1),
                  f1=2*tp/max(2*tp+fp+fn,1))
    Path("layout.json").write_text(json.dumps(report, indent=2))
    print(report)


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2] if len(sys.argv)>2 else "microsoft/layoutlmv3-base")
