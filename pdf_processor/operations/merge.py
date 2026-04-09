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


def merge_pdfs(
    input_files: tuple[Path, ...] | list[Path],
    output_path: Path,
    password: str | None = None,
) -> None:
    """Merge *input_files* into a single PDF written to *output_path*."""
    writer = pypdf.PdfWriter()
    total_pages = 0

    for pdf_path in input_files:
        if not pdf_path.exists():
            raise FileNotFoundError(f"Input file not found: '{pdf_path}'")
        if not pdf_path.is_file():
            raise FileNotFoundError(f"Path is not a file: '{pdf_path}'")

        logger.info("Reading input file", extra={"file": str(pdf_path)})
        reader = _open_reader(pdf_path, password)

        # append() is more efficient than adding pages one-by-one for large files
        # because it reuses existing PDF objects rather than copying them.
        writer.append(reader)
        pages = len(reader.pages)
        total_pages += pages
        logger.info(
            "Appended file",
            extra={"file": str(pdf_path), "pages": pages},
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as fh:
        writer.write(fh)

    logger.info(
        "Merge complete",
        extra={"output": str(output_path), "total_pages": total_pages},
    )
