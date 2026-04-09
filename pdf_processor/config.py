import os
from dataclasses import dataclass
from pathlib import Path

from .exceptions import ConfigError

VALID_OPERATIONS = frozenset({"merge", "extract"})


@dataclass(frozen=True)
class Config:
    operation: str
    input_files: tuple[Path, ...]
    output_path: Path
    password: str | None

    @classmethod
    def from_env(cls) -> "Config":
        operation = os.environ.get("OPERATION", "").strip().lower()
        if not operation:
            raise ConfigError("OPERATION environment variable is required")
        if operation not in VALID_OPERATIONS:
            raise ConfigError(
                f"Invalid OPERATION '{operation}'. "
                f"Must be one of: {', '.join(sorted(VALID_OPERATIONS))}"
            )

        raw_inputs = os.environ.get("INPUT_FILES", "").strip()
        if not raw_inputs:
            raise ConfigError("INPUT_FILES environment variable is required")

        input_files = tuple(
            Path(p.strip()) for p in raw_inputs.split(",") if p.strip()
        )
        if not input_files:
            raise ConfigError("INPUT_FILES must contain at least one non-empty path")

        if operation == "merge" and len(input_files) < 2:
            raise ConfigError("MERGE operation requires at least 2 input files")

        if operation == "extract" and len(input_files) != 1:
            raise ConfigError("EXTRACT operation requires exactly 1 input file")

        raw_output = os.environ.get("OUTPUT_PATH", "").strip()
        if not raw_output:
            raise ConfigError("OUTPUT_PATH environment variable is required")
        output_path = Path(raw_output)

        password: str | None = os.environ.get("PDF_PASSWORD") or None

        return cls(
            operation=operation,
            input_files=input_files,
            output_path=output_path,
            password=password,
        )
