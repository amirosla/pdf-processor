"""Tests for environment-variable configuration parsing."""

import os
import pytest

from pdf_processor.config import Config
from pdf_processor.exceptions import ConfigError


def _set_env(**kwargs):
    """Context manager: temporarily set environment variables."""
    return pytest.MonkeyPatch.context()


# ── valid configurations ───────────────────────────────────────────────────────

class TestValidConfig:
    def test_merge_two_files(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "merge")
        monkeypatch.setenv("INPUT_FILES", "/a/one.pdf,/a/two.pdf")
        monkeypatch.setenv("OUTPUT_PATH", "/out/merged.pdf")
        monkeypatch.delenv("PDF_PASSWORD", raising=False)

        cfg = Config.from_env()
        assert cfg.operation == "merge"
        assert len(cfg.input_files) == 2
        assert cfg.password is None

    def test_extract_single_file(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "extract")
        monkeypatch.setenv("INPUT_FILES", "/a/file.pdf")
        monkeypatch.setenv("OUTPUT_PATH", "/out/attachments")
        monkeypatch.delenv("PDF_PASSWORD", raising=False)

        cfg = Config.from_env()
        assert cfg.operation == "extract"
        assert len(cfg.input_files) == 1

    def test_password_is_parsed(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "merge")
        monkeypatch.setenv("INPUT_FILES", "/a.pdf,/b.pdf")
        monkeypatch.setenv("OUTPUT_PATH", "/out.pdf")
        monkeypatch.setenv("PDF_PASSWORD", "topsecret")

        cfg = Config.from_env()
        assert cfg.password == "topsecret"

    def test_operation_is_case_insensitive(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "MERGE")
        monkeypatch.setenv("INPUT_FILES", "/a.pdf,/b.pdf")
        monkeypatch.setenv("OUTPUT_PATH", "/out.pdf")

        cfg = Config.from_env()
        assert cfg.operation == "merge"

    def test_input_files_whitespace_trimmed(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "merge")
        monkeypatch.setenv("INPUT_FILES", " /a.pdf , /b.pdf ")
        monkeypatch.setenv("OUTPUT_PATH", "/out.pdf")

        cfg = Config.from_env()
        assert str(cfg.input_files[0]) == "/a.pdf"
        assert str(cfg.input_files[1]) == "/b.pdf"


# ── invalid configurations ────────────────────────────────────────────────────

class TestInvalidConfig:
    def test_missing_operation(self, monkeypatch):
        monkeypatch.delenv("OPERATION", raising=False)
        monkeypatch.setenv("INPUT_FILES", "/a.pdf,/b.pdf")
        monkeypatch.setenv("OUTPUT_PATH", "/out.pdf")

        with pytest.raises(ConfigError, match="OPERATION"):
            Config.from_env()

    def test_unknown_operation(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "compress")
        monkeypatch.setenv("INPUT_FILES", "/a.pdf")
        monkeypatch.setenv("OUTPUT_PATH", "/out.pdf")

        with pytest.raises(ConfigError, match="Invalid OPERATION"):
            Config.from_env()

    def test_missing_input_files(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "merge")
        monkeypatch.delenv("INPUT_FILES", raising=False)
        monkeypatch.setenv("OUTPUT_PATH", "/out.pdf")

        with pytest.raises(ConfigError, match="INPUT_FILES"):
            Config.from_env()

    def test_merge_requires_at_least_two_files(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "merge")
        monkeypatch.setenv("INPUT_FILES", "/only_one.pdf")
        monkeypatch.setenv("OUTPUT_PATH", "/out.pdf")

        with pytest.raises(ConfigError, match="at least 2"):
            Config.from_env()

    def test_extract_requires_exactly_one_file(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "extract")
        monkeypatch.setenv("INPUT_FILES", "/a.pdf,/b.pdf")
        monkeypatch.setenv("OUTPUT_PATH", "/out")

        with pytest.raises(ConfigError, match="exactly 1"):
            Config.from_env()

    def test_missing_output_path(self, monkeypatch):
        monkeypatch.setenv("OPERATION", "merge")
        monkeypatch.setenv("INPUT_FILES", "/a.pdf,/b.pdf")
        monkeypatch.delenv("OUTPUT_PATH", raising=False)

        with pytest.raises(ConfigError, match="OUTPUT_PATH"):
            Config.from_env()
