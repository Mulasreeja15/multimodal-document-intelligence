"""Local visual second opinion. Never overwrite the primary reading."""
import json
import re
import sys
from PIL import Image
import torch
from transformers import AutoProcessor, Idefics3ForConditionalGeneration


def compare(answer, expected):
    amounts = re.findall(r"(?<![\d.,-])\d{1,9}\.\d{2}(?!\d)", answer)
    return "agreement" if amounts == [expected] else "review"


def read(path, base):
    from .invoice import extract_invoice
    from .scan import extract
    primary = extract_invoice(extract(path))
    with Image.open(path) as im:
        image = im.convert("RGB")
    torch.set_num_threads(2)
    processor = AutoProcessor.from_pretrained(base)
    model = Idefics3ForConditionalGeneration.from_pretrained(base).eval()
    question = "What is the total due on this invoice? Return just the amount with two decimal places."
    messages = [{"role":"user","content":[{"type":"image"},{"type":"text","text":question}]}]
    prompt = processor.apply_chat_template(messages, add_generation_prompt=True)
    batch = processor(text=prompt, images=[image], return_tensors="pt")
    with torch.inference_mode():
        result = model.generate(**batch, max_new_tokens=20, do_sample=False)
    answer = processor.decode(result[0, batch.input_ids.shape[1]:], skip_special_tokens=True)
    expected = primary["fields"]["total"]["value"]
    return dict(ocr=expected, visual=answer, status=compare(answer, expected)
                if primary["status"]=="consistent" else "review")


if __name__ == "__main__":
    print(json.dumps(read(sys.argv[1], sys.argv[2] if len(sys.argv)>2
                          else "HuggingFaceTB/SmolVLM-256M-Instruct")))
