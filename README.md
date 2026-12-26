---
title: Document Intelligence
sdk: docker
app_port: 7860
colorFrom: purple
colorTo: gray
---

# Document Intelligence · Tracing an invoice total back to the page

The invoice says **108.00**. A smaller rendering fed to SmolVLM came back as **“100.”** That looks plausible because 100.00 is also on the page. It's the subtotal.

[Open the sample invoice](https://sreeja-applied-ml.lustroustrout2049.chatgpt.site/documents)

1. Run browser OCR and search for `108.00`.
2. Select the match to highlight the line it came from.
3. Check the arithmetic against the page. The 100.00 subtotal plus 8.00 tax accounts for the full 108.00. Export the selected line to keep its location with the value.

![Local viewer highlighting an invoice total and its source](review.jpg)

The browser uses Tesseract.js 5.1.1 on an image or the first page of a PDF. The SmolVLM experiment and multi-page review run locally in Python.

## Try a document

Use Python 3.12 with Tesseract and its English language data installed. The review path runs locally and does not require model downloads.

    pip install -r requirements-review.txt
    python example.py
    python -m docintel.report path/to/document.pdf
    python -m docintel.scan path/to/document.pdf "108.00"
    python -m pytest -q

Open artifacts/review.html after either report command. The next report replaces it. This HTML contains the full document as images and extracted text. Keep it private. Exported JSON gives the one-based page, line text and [left, top, width, height] as percentages of the displayed page.

Native PDF pages use pdfplumber. Pages without a text layer render at twice the PDF dimensions and pass through Tesseract. Image inputs use Tesseract directly. Pages with a partial text layer can miss text embedded in pictures. The local review path supports up to 30 PDF pages and 25 MiB per file. Use trusted files.

## Reading a field when its location is known

The [FUNSD](https://guillaumejaume.github.io/FUNSD/) evaluation used the 50 test scans and 809 nonempty annotated answers. OCR ran on whole pages. A word counted toward an answer if its center fell inside the annotated box. Text comparisons ignore case and whitespace differences and preserve punctuation.

| OCR setting | Exact | Wrong nonempty | Blank | Median OCR time per page |
| --- | ---: | ---: | ---: | ---: |
| Original grayscale | 161 (19.9%) | 509 | 139 | 0.450 s |
| 2× Lanczos grayscale | 239 (29.5%) | 348 | 222 | 0.663 s |
| 2× sparse text | 239 (29.5%) | 437 | 133 | 0.768 s |
| RapidOCR on original scans | 270 (33.4%) | 472 | 67 | 3.923 s |

Enlargement recovered 78 more exact answers in aggregate but produced 83 additional blanks. Neither setting is reliable enough for unattended extraction. This benchmark measures reading within known answer locations. It does not evaluate independent field discovery or key-value pairing. All four settings share the same test set. A future selection needs a separate development split.

Download the [official archive](https://guillaumejaume.github.io/FUNSD/dataset.zip) and run the following command. The script verifies the archive and writes [aggregate results](benchmark.json). No benchmark documents are redistributed.

    python -m docintel.benchmark dataset.zip

## Verification and optional layout parsing

The verification module routes missing or ambiguous evidence to review and uses decimal arithmetic for subtotal, tax and total checks. The invoice check is a Python function, separate from the source viewer.

    from docintel.verification import reconcile_invoice
    print(reconcile_invoice("100", "8", "108"))

For a separate [Docling](https://github.com/docling-project/docling) layout and table extraction path, install requirements.txt and run the following. Initial use may download weights. Docling was excluded from the comparison.

    python -m docintel.parse path/to/document.pdf

## When to use neural OCR

[RapidOCR](https://github.com/RapidAI/RapidOCR) recovered 31 more exact answers than automatic 2× Tesseract 5.5.0. It also returned 124 more wrong nonempty answers and took nearly six times as long per page at the median. Keep a human review step. The neural path estimates word positions from character spacing inside detected lines, which can misplace words in tight columns. The [extra runs](engines.json) measure Python engines only.

    pip install -r requirements-neural.txt
    python -m docintel.report path/to/document.pdf neural
    python -m docintel.report path/to/document.pdf sparse
    python -m docintel.benchmark dataset.zip --extra

The report still prefers embedded PDF text. Choose sparse for scattered labels or neural to try a second reading of a difficult scan.

## Extract invoice amounts with evidence

    python example.py
    python -m docintel.invoice artifacts/sample.pdf
    python -m docintel.invoice path/to/scan.png neural

The extractor groups words by vertical position, then matches English labels to amounts on the same row. JSON includes the amount box in source coordinates, page, row text and minimum word confidence. Native PDF text has no OCR confidence. A score below 85, ambiguous or missing values, or a failed arithmetic check sends the invoice to review. The cutoff is a heuristic. The sample yields 100.00 + 8.00 = 108.00. This narrow invoice parser has no measured FUNSD accuracy.

## Finding answer words when the text is known

[LayoutLMv3](https://huggingface.co/microsoft/layoutlmv3-base) tagged answer words with **76.44% F1** (77.53% precision, 75.39% recall) on 50 FUNSD test forms. The experiment used the image plus annotated words and boxes, so this measures classification with clean inputs. OCR exact match remains a separate result.

One CPU epoch updated the final transformer block and binary classifier on 149 training forms, with the earlier layers frozen. The 512-token cap left 8,413 of 8,707 nonempty words for scoring on first subtokens. See [counts and metrics](layout.json). Unzip FUNSD first. The training command saves updated parameters under artifacts.

    pip install -r requirements-models.txt
    python -m docintel.layout path/to/dataset
    python -m docintel.second_read path/to/invoice.png

The second command for images runs [SmolVLM](https://huggingface.co/HuggingFaceTB/SmolVLM-256M-Instruct) locally and compares the generated total with OCR. The full image processor read 108.00 on the fictional sample. A 512-pixel experiment with splitting disabled returned “100.”, so the default keeps the full processor. Agreement alone cannot clear a failed invoice check. This is a single example and both models require initial downloads.

The public demo uses PDF.js 5.4.624 and Tesseract.js. Its amount check expects English labels and values on the same line. Use the original page to confirm readings.


## Hugging Face Spaces (prepared, not deployed)

Use a Docker Space, CPU Basic. Copy this branch into the Space repository (not Git metadata). Copy spaces/Dockerfile to Dockerfile at the Space root; existing local Docker workflows remain unchanged. No API keys required. Never upload .env, credentials, private datasets or untrusted artifacts.

Local check: `docker build -f spaces/Dockerfile -t demo-space .` then `docker run --rm -p 7860:7860 demo-space`. Open http://localhost:7860/. Test before updating the portfolio link. Evaluation results are not production measurements.

The container builds the fictional invoice review from example.py and serves the browser-only OCR logic with locally hosted PDF.js and Tesseract.js. Uploads stay in the browser. Check the sample subtotal, tax and total; then use a non-sensitive PDF or PNG, click Read page with browser OCR, search lines, inspect the source highlight and export evidence. The Python multi-page and neural OCR paths remain local workflows.
