# Enterprise Multimodal Document Intelligence & Verification

A local-first document processing research prototype for evidence-backed extraction and review.

## Status
Initial implementation: Docling adapter, evidence matching, invoice arithmetic validation and unit-test fixtures. Integration tests, model benchmarks, visual interface and deployment are not yet verified.

## Design
PDF/image → Docling layout/OCR → provenance-bearing text and tables → evidence retrieval → structured extraction → validation → human review.

## Evaluation plan
Compare native PDF text extraction against layout-aware parsing and OCR on held-out documents. Consider FUNSD for form understanding and PubTables-1M for table structure, subject to dataset terms and resource limits. Report field exact match, evidence localization, abstention coverage, latency and failure cases. Do not tune on the test set. Synthetic fixtures are for software tests only.

## Run
Python 3.11 recommended.
```bash
pip install -r requirements.txt
python -m pytest
python -m docintel.parse path/to/document.pdf
```
Docling may download model weights on first use. No paid API is required by the initial adapter.

## References
- [Docling](https://github.com/docling-project/docling)
- [Table Transformer](https://github.com/microsoft/table-transformer) — candidate comparison, not integrated yet.
- [PubTables-1M](https://huggingface.co/datasets/bsmock/pubtables-1m)

Do not upload confidential documents to public repositories. This prototype does not make autonomous payment decisions.
