class ConfigError(Exception):
    """Raised when environment variable configuration is invalid."""


class PDFError(Exception):
    """Raised when a PDF file cannot be read or processed."""


class PasswordError(Exception):
    """Raised when a PDF requires a password or the provided password is incorrect."""
