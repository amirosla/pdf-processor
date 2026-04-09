from pathlib import Path

import pypdf
import pypdf.errors

from ..exceptions import PasswordError, PDFError
from ..logger import get_logger

logger = get_logger(__name__)


def _open_reader(path: Path, password: str | None) -> pypdf.PdfReader:
    """Open a PdfReader, handling encryption. Raises on failure."""
    try:
        reader = pypdf.PdfReader(str(path), strict=False)
    except pypdf.errors.PdfReadError as exc:
        raise PDFError(f"Cannot read '{path}': {exc}") from exc
    except Exception as exc:
        raise PDFError(f"Unexpected error reading '{path}': {exc}") from exc

    if reader.is_encrypted:
        if password is None:
            raise PasswordError(
                f"'{path}' is encrypted but PDF_PASSWORD was not provided"
            )
        result = reader.decrypt(password)
        if result == pypdf.PasswordType.NOT_DECRYPTED:
            raise PasswordError(f"Incorrect password for '{path}'")
        logger.info("Decrypted PDF", extra={"file": str(path)})

    return reader


def _save_attachment(name: str, data: bytes, output_dir: Path, index: int) -> Path:
    """Write *data* to *output_dir* using a sanitised filename."""
    safe_name = Path(name).name or f"attachment_{index}"
    dest = output_dir / safe_name
    # Avoid silent overwrites when multiple attachments share the same name.
    if dest.exists():
        stem, suffix = dest.stem, dest.suffix
        dest = output_dir / f"{stem}_{index}{suffix}"
    dest.write_bytes(data)
    return dest


def extract_attachments(
    input_file: Path,
    output_dir: Path,
    password: str | None = None,
) -> int:
    """
    Extract all embedded file attachments from *input_file* into *output_dir*.

    Returns the number of attachments saved.

    Two attachment locations are handled:
    1. Document-level embedded files  (/Names /EmbeddedFiles catalog entry).
    2. Page-level FileAttachment annotations.
    """
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: '{input_file}'")
    if not input_file.is_file():
        raise FileNotFoundError(f"Path is not a file: '{input_file}'")

    reader = _open_reader(input_file, password)
    output_dir.mkdir(parents=True, exist_ok=True)

    saved = 0

    # ── 1. Document-level attachments (pypdf >= 3.2 reader.attachments) ──────
    try:
        doc_attachments: dict[str, list[bytes]] = reader.attachments
    except Exception as exc:
        logger.warning(
            "Could not read document-level attachments",
            extra={"error": str(exc)},
        )
        doc_attachments = {}

    for name, data_list in doc_attachments.items():
        for data in data_list:
            dest = _save_attachment(name, data, output_dir, saved)
            saved += 1
            logger.info(
                "Extracted document attachment",
                extra={"attachment_name": name, "dest": str(dest), "bytes": len(data)},
            )

    # ── 2. Page-level FileAttachment annotations ──────────────────────────────
    for page_num, page in enumerate(reader.pages):
        annots_ref = page.get("/Annots")
        if annots_ref is None:
            continue
        try:
            annots = annots_ref if isinstance(annots_ref, list) else annots_ref.get_object()
        except Exception:
            continue

        for annot_ref in annots:
            try:
                annot = annot_ref if isinstance(annot_ref, dict) else annot_ref.get_object()
                if annot.get("/Subtype") != "/FileAttachment":
                    continue
                fs_ref = annot.get("/FS")
                if fs_ref is None:
                    continue
                fs = fs_ref if isinstance(fs_ref, dict) else fs_ref.get_object()
                ef_ref = fs.get("/EF")
                if ef_ref is None:
                    continue
                ef = ef_ref if isinstance(ef_ref, dict) else ef_ref.get_object()
                f_ref = ef.get("/F")
                if f_ref is None:
                    continue
                f_stream = f_ref if isinstance(f_ref, dict) else f_ref.get_object()
                data = f_stream.get_data()
                raw_name = fs.get("/F", fs.get("/UF", f"page{page_num}_attachment"))
                # pypdf returns name strings as NameObject or str
                name = str(raw_name).lstrip("/")
                dest = _save_attachment(name, data, output_dir, saved)
                saved += 1
                logger.info(
                    "Extracted page annotation attachment",
                    extra={
                        "page": page_num + 1,
                        "attachment_name": name,
                        "dest": str(dest),
                        "bytes": len(data),
                    },
                )
            except Exception as exc:
                logger.warning(
                    "Skipping unreadable annotation",
                    extra={"page": page_num + 1, "error": str(exc)},
                )

    if saved == 0:
        logger.info("No attachments found", extra={"file": str(input_file)})
    else:
        logger.info(
            "Extraction complete",
            extra={"output_dir": str(output_dir), "count": saved},
        )

    return saved
