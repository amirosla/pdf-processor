"""Tests for the merge operation."""

from pathlib import Path

import pypdf
import pytest

from pdf_processor.exceptions import PasswordError, PDFError
from pdf_processor.operations.merge import merge_pdfs


class TestMergePdfs:
    def test_merge_two_pdfs_page_count(self, pdf_one, pdf_two, tmp_dir):
        """Merged output must contain the sum of pages from all inputs."""
        output = tmp_dir / "merged.pdf"
        merge_pdfs((pdf_one, pdf_two), output)

        reader = pypdf.PdfReader(str(output))
        assert len(reader.pages) == 5  # 2 + 3

    def test_merge_three_pdfs(self, pdf_one, pdf_two, pdf_three, tmp_dir):
        """Works with more than two input files."""
        output = tmp_dir / "merged.pdf"
        merge_pdfs((pdf_one, pdf_two, pdf_three), output)

        reader = pypdf.PdfReader(str(output))
        assert len(reader.pages) == 6  # 2 + 3 + 1

    def test_output_file_is_created(self, pdf_one, pdf_two, tmp_dir):
        output = tmp_dir / "result.pdf"
        assert not output.exists()
        merge_pdfs((pdf_one, pdf_two), output)
        assert output.exists()

    def test_output_parent_dirs_created(self, pdf_one, pdf_two, tmp_dir):
        """Missing parent directories in OUTPUT_PATH are created automatically."""
        output = tmp_dir / "deep" / "nested" / "merged.pdf"
        merge_pdfs((pdf_one, pdf_two), output)
        assert output.exists()

    def test_merge_encrypted_pdf_correct_password(self, pdf_one, password_pdf, tmp_dir):
        """A password-protected PDF is merged successfully when the correct password is given."""
        protected_path, password = password_pdf
        output = tmp_dir / "merged.pdf"
        merge_pdfs((pdf_one, protected_path), output, password=password)

        reader = pypdf.PdfReader(str(output))
        assert len(reader.pages) == 4  # 2 (plain) + 2 (protected)

    def test_merge_encrypted_pdf_wrong_password(self, pdf_one, password_pdf, tmp_dir):
        protected_path, _ = password_pdf
        output = tmp_dir / "merged.pdf"
        with pytest.raises(PasswordError):
            merge_pdfs((pdf_one, protected_path), output, password="wrongpassword")

    def test_merge_encrypted_pdf_no_password(self, pdf_one, password_pdf, tmp_dir):
        protected_path, _ = password_pdf
        output = tmp_dir / "merged.pdf"
        with pytest.raises(PasswordError):
            merge_pdfs((pdf_one, protected_path), output, password=None)

    def test_missing_input_file_raises(self, pdf_one, tmp_dir):
        missing = tmp_dir / "ghost.pdf"
        output = tmp_dir / "out.pdf"
        with pytest.raises(FileNotFoundError):
            merge_pdfs((pdf_one, missing), output)

    def test_corrupted_pdf_raises(self, pdf_one, corrupted_pdf, tmp_dir):
        """A corrupted PDF must raise PDFError, not crash with an unhandled exception."""
        output = tmp_dir / "out.pdf"
        with pytest.raises(PDFError):
            merge_pdfs((pdf_one, corrupted_pdf), output)

    # ── edge case ─────────────────────────────────────────────────────────────

    def test_merge_large_number_of_files(self, tmp_dir):
        """
        Edge case: merging many small PDFs must not exhaust file handles or
        produce an inconsistent page count.
        """
        import io
        import pypdf as _pypdf

        input_files = []
        total_expected_pages = 0
        for i in range(20):
            writer = _pypdf.PdfWriter()
            writer.add_blank_page(width=595, height=842)
            path = tmp_dir / f"part_{i:02d}.pdf"
            path.write_bytes((lambda w: (buf := io.BytesIO(), w.write(buf), buf.getvalue())[2])(writer))
            input_files.append(path)
            total_expected_pages += 1

        output = tmp_dir / "big_merge.pdf"
        merge_pdfs(tuple(input_files), output)

        reader = _pypdf.PdfReader(str(output))
        assert len(reader.pages) == total_expected_pages
