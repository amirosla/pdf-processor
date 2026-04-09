# Design Document — PDF Processor

## Architecture overview

The application is a single-shot command: it starts, reads configuration from environment variables, performs exactly one PDF operation, logs the result, and exits with a meaningful status code. There is no server, no daemon loop, and no interactive input.

```
Container startup
      │
      ▼
 __main__.py          ← entry point; reads config, dispatches, handles exit codes
      │
      ├── config.py   ← parses and validates environment variables
      │
      ├── logger.py   ← JSON formatter wired to stdout
      │
      └── operations/
            ├── merge.py    ← merges N PDFs into one
            └── extract.py  ← extracts embedded file attachments
```

Files are never written to temporary locations inside the container — they are read directly from bind-mounted paths and written to the bind-mounted output path. This avoids any disk-space overhead and keeps the container stateless.

---

## Library choices and tradeoffs

### `pypdf` (≥ 4.0)

**Chosen because:**
- Pure Python, zero native dependencies — makes the Docker image portable and the build reproducible across architectures.
- Actively maintained (formerly PyPDF2, rebranded and rewritten).
- Provides all required primitives: `PdfReader`, `PdfWriter`, `PdfWriter.append()`, `PdfReader.attachments`, encryption/decryption, and direct object access for page-level annotations.
- Small footprint — the final Docker image stays under 200 MB (Python 3.14-slim base).

**Tradeoffs / alternatives considered:**

| Alternative | Pros | Cons |
|---|---|---|
| `pymupdf` (fitz) | Faster, handles more malformed PDFs | C extension, larger image, AGPL licence |
| `pdfplumber` | Good text/table extraction | Focused on reading, not writing |
| `reportlab` | Rich PDF generation | Read-only via a separate library |

For a workflow adapter that only needs merge and attachment extraction, `pypdf` is the right size.

---

## How attachments are extracted from PDFs

The PDF specification defines two ways to embed files:

1. **Document-level embedded files** — stored in the document catalog's `/Names /EmbeddedFiles` name tree. `pypdf >= 3.2` exposes these via `PdfReader.attachments` which returns `dict[str, list[bytes]]`. This is the common case (e.g. files attached via Adobe Acrobat).

2. **Page-level FileAttachment annotations** — individual pages can carry `/Annots` arrays containing annotation dictionaries of `/Subtype /FileAttachment`. The binary stream is referenced through the annotation's `/FS /EF /F` chain. The extractor iterates every page and handles these manually via `pypdf`'s low-level object API.

Both locations are checked in every extraction run. If an attachment name collides, the second file is written with a numeric suffix to prevent silent data loss.

---

## Input parsing and validation

All configuration lives in `config.py` and is validated before any PDF operation starts:

- `OPERATION` — must be exactly `"merge"` or `"extract"` (case-insensitive). Any other value exits with code 2.
- `INPUT_FILES` — comma-separated. Whitespace around each path is stripped. `merge` requires ≥ 2 paths; `extract` requires exactly 1.
- `OUTPUT_PATH` — must be a non-empty string. For `merge` it is the output file path; for `extract` it is the output directory. The application creates missing parent directories at runtime.
- `PDF_PASSWORD` — optional. An empty string is treated as absent (same as not set).

Validation happens entirely before any file I/O, so the container exits early with a clear error message and code 2 if the environment is misconfigured.

---

## Handling password-protected PDFs

`pypdf.PdfReader` exposes `reader.is_encrypted`. If `True`:

1. If `PDF_PASSWORD` was not provided → raise `PasswordError` → exit code 5.
2. Call `reader.decrypt(password)`. The return value is a `PasswordType` enum.
   - `NOT_DECRYPTED` → wrong password → raise `PasswordError` → exit code 5.
   - `USER_PASSWORD` or `OWNER_PASSWORD` → successfully decrypted.

The password is applied per-file during merge so that a mix of plain and protected PDFs can be processed in a single run (assuming all protected files share the same password — a deliberate simplification; see Limitations).

---

## Error handling strategy

```
Exception type         Exit code  Description
─────────────────────  ─────────  ─────────────────────────────────────────
ConfigError                2      Missing or invalid env var
FileNotFoundError          3      Input path does not exist
PasswordError              5      Missing or wrong PDF password
PDFError                   4      Corrupted / unreadable PDF
Exception (unexpected)     1      Anything else (logged with stack trace)
```

All exceptions are caught exclusively in `__main__.py`. The operation modules raise typed exceptions and never call `sys.exit()` directly, which makes them straightforward to unit-test.

Every error is emitted as a structured JSON log line to stdout before the process exits, so workflow orchestrators can capture the reason without parsing human-readable text.

---

## Limitations and possible improvements

| Limitation | Possible improvement |
|---|---|
| All protected input files must share one password | Accept a JSON map `{"file.pdf": "pass"}` via an env var |
| Merge streams entire files into `PdfWriter` memory | Stream large PDFs in chunks using `writer.append()` with `pages_from` slicing |
| Only document-level and page-annotation attachments are extracted | Also traverse `/Kids` in page trees for non-standard PDF structures |
| Single password applied uniformly | Per-file password support via structured env var |
| No retry on transient I/O errors | Add configurable retry for network-mounted filesystems |
| Output directory for extract is flat | Optionally replicate source path structure when extracting from multiple files |

---

## Integration into a workflow system

The container is designed to behave like a pure function: given a set of bind-mounted input files and environment variables, it produces deterministic output and exits. This maps directly to how Argo Workflows (and similar systems) model steps:

- **Inputs** — files are mounted via `volumeMounts` or Argo artifact inputs; configuration via `env`.
- **Output** — written to a well-known path that the next step (or an Argo artifact output) can reference.
- **Status** — the exit code is the single source of truth; the workflow engine uses it to decide whether to proceed or mark the step as failed.
- **Logs** — JSON to stdout is natively consumed by Kubernetes log aggregation (Loki, CloudWatch, etc.) without any sidecar.

No sidecar, no init container, no persistent volume beyond the mounted paths is required.
