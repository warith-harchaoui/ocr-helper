# syntax=docker/dockerfile:1.6
#
# ocr-helper — reproducible container image.
#
# The image installs the package with the [api] extra so the container can
# serve the HTTP surface and the GUI out of the box. It is CPU-only: there is
# no GPU in a default container, so os_helper.gpu_vendor() answers "cpu" and a
# scan goes to Kreuzberg's classic PaddleOCR (or to Mistral OCR when a request
# asks for it). To use Nemotron Parse from the container, run its vLLM server
# beside it and set NEMOTRON_PARSE_URL, then pass local=nemotron-parse.
#
# Build:
#   docker build -t ocr-helper .
#
# Run (HTTP on 0.0.0.0:8000, GUI at /gui):
#   docker run --rm -p 8000:8000 ocr-helper
#
# Run CLI one-shot:
#   docker run --rm -v $PWD:/data ocr-helper \
#     ocr-helper read /data/scan.pdf --output /data/scan.md

FROM python:3.12-slim AS base

# tini for signal handling. No compilers: Kreuzberg, pypdfium2 and ONNX
# Runtime all ship wheels.
RUN apt-get update && apt-get install --no-install-recommends -y \
        tini \
    && rm -rf /var/lib/apt/lists/*

# Non-root runtime user; the app never needs root at runtime.
RUN useradd --create-home --shell /bin/bash app
WORKDIR /app

# --- deps -------------------------------------------------------------------
# requirements.txt first (core deps only) so this layer caches independently
# of source changes; the package itself is installed once the source is in place.
COPY --chown=app:app requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir -r requirements.txt

COPY --chown=app:app pyproject.toml README.md LICENSE ./
COPY --chown=app:app ocr_helper ./ocr_helper
RUN pip install --no-cache-dir '.[api]'

# --- runtime ----------------------------------------------------------------
USER app
EXPOSE 8000
ENV PYTHONUNBUFFERED=1 \
    OCR_HELPER_HOST=0.0.0.0 \
    OCR_HELPER_PORT=8000

ENTRYPOINT ["/usr/bin/tini", "--"]
# Default: serve FastAPI. Override for one-shot CLI usage.
CMD ["uvicorn", "ocr_helper.api:app", "--host", "0.0.0.0", "--port", "8000"]
