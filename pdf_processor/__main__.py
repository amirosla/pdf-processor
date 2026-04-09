import sys

from .config import Config, ConfigError
from .exceptions import PasswordError, PDFError
from .logger import get_logger
from .operations import extract_attachments, merge_pdfs

logger = get_logger(__name__)

# Exit codes — chosen to mirror common POSIX / workflow conventions.
EXIT_SUCCESS = 0
EXIT_GENERAL_ERROR = 1
EXIT_CONFIG_ERROR = 2
EXIT_FILE_NOT_FOUND = 3
EXIT_INVALID_PDF = 4
EXIT_WRONG_PASSWORD = 5


def main() -> None:
    logger.info("PDF Processor starting", extra={"version": "1.0.0"})

    # ── Configuration ─────────────────────────────────────────────────────────
    try:
        config = Config.from_env()
    except ConfigError as exc:
        logger.error("Configuration error", extra={"error": str(exc)})
        sys.exit(EXIT_CONFIG_ERROR)

    logger.info(
        "Configuration loaded",
        extra={
            "operation": config.operation,
            "input_files": [str(f) for f in config.input_files],
            "output_path": str(config.output_path),
            "password_provided": config.password is not None,
        },
    )

    # ── Dispatch ──────────────────────────────────────────────────────────────
    try:
        if config.operation == "merge":
            merge_pdfs(config.input_files, config.output_path, config.password)
        elif config.operation == "extract":
            extract_attachments(
                config.input_files[0], config.output_path, config.password
            )
    except FileNotFoundError as exc:
        logger.error("File not found", extra={"error": str(exc)})
        sys.exit(EXIT_FILE_NOT_FOUND)
    except PasswordError as exc:
        logger.error("Password error", extra={"error": str(exc)})
        sys.exit(EXIT_WRONG_PASSWORD)
    except PDFError as exc:
        logger.error("Invalid or corrupted PDF", extra={"error": str(exc)})
        sys.exit(EXIT_INVALID_PDF)
    except Exception as exc:
        logger.error("Unexpected error", extra={"error": str(exc)}, exc_info=True)
        sys.exit(EXIT_GENERAL_ERROR)

    logger.info("PDF Processor finished successfully")
    sys.exit(EXIT_SUCCESS)


if __name__ == "__main__":
    main()
