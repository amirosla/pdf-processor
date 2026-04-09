# PDF Processor

A containerised Python application that performs PDF operations as a single step in a workflow system (e.g. Argo Workflows).

## Operations

| Operation | Description |
|-----------|-------------|
| `merge`   | Merge two or more PDF files into one output file |
| `extract` | Extract embedded file attachments from a PDF |

Both operations support password-protected PDFs.

---

## Environment variables

| Variable       | Required | Description |
|----------------|----------|-------------|
| `OPERATION`    | yes      | `merge` or `extract` (case-insensitive) |
| `INPUT_FILES`  | yes      | Comma-separated list of input file paths (mounted into the container). `merge` needs ≥ 2; `extract` needs exactly 1. |
| `OUTPUT_PATH`  | yes      | For `merge`: path of the output PDF file. For `extract`: path of the directory where attachments are saved. |
| `PDF_PASSWORD` | no       | Password for encrypted PDFs. Applied to every input file. |

---

## Exit codes

| Code | Meaning |
|------|---------|
| 0    | Success |
| 1    | Unexpected error |
| 2    | Configuration error (invalid or missing env var) |
| 3    | Input file not found |
| 4    | Invalid or corrupted PDF |
| 5    | Wrong or missing PDF password |

---

## Usage — Docker

### Build

```bash
docker build -t pdf-processor .
```

### Merge PDFs

```bash
docker run --rm \
  -v /path/to/pdfs:/data \
  -e OPERATION=merge \
  -e INPUT_FILES=/data/a.pdf,/data/b.pdf,/data/c.pdf \
  -e OUTPUT_PATH=/data/merged.pdf \
  pdf-processor
```

### Extract attachments

```bash
docker run --rm \
  -v /path/to/pdfs:/data \
  -e OPERATION=extract \
  -e INPUT_FILES=/data/document.pdf \
  -e OUTPUT_PATH=/data/attachments \
  pdf-processor
```

### Password-protected PDF

```bash
docker run --rm \
  -v /path/to/pdfs:/data \
  -e OPERATION=merge \
  -e INPUT_FILES=/data/secret.pdf,/data/plain.pdf \
  -e OUTPUT_PATH=/data/merged.pdf \
  -e PDF_PASSWORD=mysecretpassword \
  pdf-processor
```

---

## Usage — Argo Workflows (example template)

```yaml
- name: merge-pdfs
  inputs:
    artifacts:
      - name: pdf-a
        path: /data/a.pdf
      - name: pdf-b
        path: /data/b.pdf
  outputs:
    artifacts:
      - name: merged
        path: /data/merged.pdf
  container:
    image: pdf-processor:latest
    env:
      - name: OPERATION
        value: merge
      - name: INPUT_FILES
        value: /data/a.pdf,/data/b.pdf
      - name: OUTPUT_PATH
        value: /data/merged.pdf
```

---

## Local development

### Requirements

- Python ≥ 3.14
- pip
- Docker (for container builds)

### Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

### Run tests

```bash
pytest
```

### Run with coverage

```bash
pytest --cov=pdf_processor --cov-report=term-missing
```

### Run locally (without Docker)

```bash
export OPERATION=merge
export INPUT_FILES=/tmp/a.pdf,/tmp/b.pdf
export OUTPUT_PATH=/tmp/merged.pdf
python3 -m pdf_processor
```

---

## Logs

All logs are written to stdout as JSON for easy ingestion by log aggregation systems.

Example:

```json
{"timestamp": "2026-04-09T10:00:00.123456+00:00", "level": "INFO", "logger": "pdf_processor.__main__", "message": "PDF Processor starting", "version": "1.0.0"}
{"timestamp": "2026-04-09T10:00:00.134000+00:00", "level": "INFO", "logger": "pdf_processor.operations.merge", "message": "Merge complete", "output": "/data/merged.pdf", "total_pages": 10}
{"timestamp": "2026-04-09T10:00:00.135000+00:00", "level": "INFO", "logger": "pdf_processor.__main__", "message": "PDF Processor finished successfully"}
```
