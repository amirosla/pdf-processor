"""
Shared pytest fixtures.

All PDF fixtures are generated programmatically with pypdf so the test suite
has no binary file dependencies and works on any machine that can install the
project's requirements.
"""

from __future__ import annotations

import io
from pathlib import Path

import pypdf
import pypdf.generic
import pytest


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_pdf(num_pages: int = 1) -> bytes:
    """Return the bytes of a minimal valid PDF with *num_pages* blank pages."""
    writer = pypdf.PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=595, height=842)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _make_password_pdf(password: str, num_pages: int = 1) -> bytes:
    """Return bytes of a password-protected PDF."""
    writer = pypdf.PdfWriter()
    for _ in range(num_pages):
        writer.add_blank_page(width=595, height=842)
    writer.encrypt(password)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _make_pdf_with_attachment(attachment_name: str, attachment_data: bytes) -> bytes:
    """Return bytes of a PDF that embeds one document-level attachment."""
    writer = pypdf.PdfWriter()
    writer.add_blank_page(width=595, height=842)
    writer.add_attachment(attachment_name, attachment_data)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


# ── fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture()
def tmp_dir(tmp_path: Path) -> Path:
    return tmp_path


@pytest.fixture()
def pdf_one(tmp_path: Path) -> Path:
    path = tmp_path / "one.pdf"
    path.write_bytes(_make_pdf(num_pages=2))
    return path


@pytest.fixture()
def pdf_two(tmp_path: Path) -> Path:
    path = tmp_path / "two.pdf"
    path.write_bytes(_make_pdf(num_pages=3))
    return path


@pytest.fixture()
def pdf_three(tmp_path: Path) -> Path:
    path = tmp_path / "three.pdf"
    path.write_bytes(_make_pdf(num_pages=1))
    return path


@pytest.fixture()
def password_pdf(tmp_path: Path) -> tuple[Path, str]:
    password = "s3cr3t"
    path = tmp_path / "protected.pdf"
    path.write_bytes(_make_password_pdf(password, num_pages=2))
    return path, password


@pytest.fixture()
def pdf_with_attachment(tmp_path: Path) -> tuple[Path, str, bytes]:
    name = "hello.txt"
    data = b"Hello, attachment!"
    path = tmp_path / "with_attachment.pdf"
    path.write_bytes(_make_pdf_with_attachment(name, data))
    return path, name, data


@pytest.fixture()
def corrupted_pdf(tmp_path: Path) -> Path:
    path = tmp_path / "corrupted.pdf"
    path.write_bytes(b"%PDF-1.4\nthis is not a valid pdf\x00\xff\xfe")
    return path
