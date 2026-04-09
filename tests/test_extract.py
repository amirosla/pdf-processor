"""Tests for the attachment extraction operation."""

from pathlib import Path

import pytest

from pdf_processor.exceptions import PasswordError, PDFError
from pdf_processor.operations.extract import extract_attachments


class TestExtractAttachments:
    def test_extracts_document_level_attachment(self, pdf_with_attachment, tmp_dir):
        """Core: a document-level embedded file is written to the output directory."""
        pdf_path, att_name, att_data = pdf_with_attachment
        out_dir = tmp_dir / "out"

        count = extract_attachments(pdf_path, out_dir)

        assert count == 1
        saved = out_dir / att_name
        assert saved.exists()
        assert saved.read_bytes() == att_data

    def test_returns_zero_for_pdf_without_attachments(self, pdf_one, tmp_dir):
        """Core: returns 0 and creates no files when there are no attachments."""
        out_dir = tmp_dir / "out"
        count = extract_attachments(pdf_one, out_dir)
        assert count == 0

    def test_output_directory_created_automatically(self, pdf_with_attachment, tmp_dir):
        pdf_path, _, _ = pdf_with_attachment
        out_dir = tmp_dir / "new" / "nested" / "dir"
        assert not out_dir.exists()
        extract_attachments(pdf_path, out_dir)
        assert out_dir.exists()

    def test_missing_input_file_raises(self, tmp_dir):
        missing = tmp_dir / "ghost.pdf"
        with pytest.raises(FileNotFoundError):
            extract_attachments(missing, tmp_dir / "out")

    def test_corrupted_pdf_raises(self, corrupted_pdf, tmp_dir):
        """Core: corrupted PDF raises PDFError."""
        with pytest.raises(PDFError):
            extract_attachments(corrupted_pdf, tmp_dir / "out")

    def test_encrypted_pdf_correct_password(self, password_pdf, tmp_dir):
        """An encrypted PDF with no attachments and correct password returns 0."""
        protected_path, password = password_pdf
        count = extract_attachments(protected_path, tmp_dir / "out", password=password)
        assert count == 0

    def test_encrypted_pdf_wrong_password(self, password_pdf, tmp_dir):
        protected_path, _ = password_pdf
        with pytest.raises(PasswordError):
            extract_attachments(protected_path, tmp_dir / "out", password="bad")

    def test_encrypted_pdf_no_password(self, password_pdf, tmp_dir):
        protected_path, _ = password_pdf
        with pytest.raises(PasswordError):
            extract_attachments(protected_path, tmp_dir / "out", password=None)

    # ── edge case ─────────────────────────────────────────────────────────────

    def test_multiple_attachments_same_name_no_overwrite(self, tmp_dir):
        """
        Edge case: when two attachments share the same filename, both are saved
        without one silently overwriting the other.
        """
        import io
        import pypdf

        writer = pypdf.PdfWriter()
        writer.add_blank_page(width=595, height=842)
        writer.add_attachment("report.txt", b"first version")
        writer.add_attachment("report.txt", b"second version")
        pdf_path = tmp_dir / "dup_names.pdf"
        buf = io.BytesIO()
        writer.write(buf)
        pdf_path.write_bytes(buf.getvalue())

        out_dir = tmp_dir / "out"
        count = extract_attachments(pdf_path, out_dir)

        assert count == 2
        saved_files = list(out_dir.iterdir())
        assert len(saved_files) == 2
        contents = {f.read_bytes() for f in saved_files}
        assert b"first version" in contents
        assert b"second version" in contents
