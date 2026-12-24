"""Tests for jarvis.secrets.get_secret"""

import os
from pathlib import Path

import pytest

from jarvis.secrets import get_secret


def test_get_secret_prefers_env_var(tmp_path: Path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("API_KEY=from_file\n")
    # Set env var
    monkeypatch.setenv("API_KEY", "from_env")
    assert get_secret("API_KEY", env_file) == "from_env"


def test_get_secret_reads_env_file_when_no_env_var(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text("API_KEY=from_file\n")
    # Ensure env var not set
    if "API_KEY" in os.environ:
        del os.environ["API_KEY"]
    assert get_secret("API_KEY", env_file) == "from_file"


def test_get_secret_returns_none_when_missing(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text("OTHER=val\n")
    if "MISSING" in os.environ:
        del os.environ["MISSING"]
    assert get_secret("MISSING", env_file) is None


def test_get_secret_reads_file_each_call(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text("KEY=first\n")
    assert get_secret("KEY", env_file) == "first"
    # modify file
    env_file.write_text("KEY=second\n")
    # env var not set
    if "KEY" in os.environ:
        del os.environ["KEY"]
    assert get_secret("KEY", env_file) == "second"
