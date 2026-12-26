FROM node:22-slim AS web
RUN npm install --prefix /tmp/web --no-save pdfjs-dist@5.4.624 tesseract.js@5.1.1 tesseract.js-core@5.1.1 @tesseract.js-data/eng@1.0.0
RUN mkdir /out && cp /tmp/web/node_modules/pdfjs-dist/build/pdf.min.mjs /tmp/web/node_modules/pdfjs-dist/build/pdf.worker.min.mjs /out/ && cp /tmp/web/node_modules/tesseract.js/dist/tesseract.min.js /tmp/web/node_modules/tesseract.js/dist/worker.min.js /out/ && cp /tmp/web/node_modules/tesseract.js-core/*.wasm* /out/ && find /tmp/web/node_modules/@tesseract.js-data/eng -name eng.traineddata.gz -print -quit | xargs -r -I{} cp {} /out/eng.traineddata.gz && test -f /out/eng.traineddata.gz
FROM python:3.12-slim
WORKDIR /app
RUN useradd -m -u 1000 appuser
COPY --chown=appuser:appuser . /app
COPY --from=web --chown=appuser:appuser /out/ /app/web-assets/
RUN pip install --no-cache-dir -r requirements-review.txt
USER appuser
RUN python spaces/prepare_demo.py
EXPOSE 7860
CMD ["python", "app.py"]
