import argparse
import json
from pathlib import Path

def parse_document(path):
    from docling.document_converter import DocumentConverter
    path = Path(path)
    if path.suffix.lower() not in {".pdf", ".png", ".jpg", ".jpeg", ".tiff"}:
        raise ValueError("Unsupported file type")
    if not path.is_file() or path.stat().st_size > 25 * 1024 * 1024:
        raise ValueError("Missing file or file exceeds 25 MiB")
    result = DocumentConverter().convert(path)
    doc = result.document
    return {"markdown": doc.export_to_markdown(), "document": doc.export_to_dict()}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    args = parser.parse_args()
    print(json.dumps(parse_document(args.path), ensure_ascii=False, default=str))
