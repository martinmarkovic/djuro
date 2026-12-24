"""Tests for planned load_env_file function and SecretFileError"""

import pytest
from pathlib import Path

from jarvis.secrets import load_env_file, SecretFileError

def _write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")

def test_load_env_file_contract(tmp_path: Path):
    env_path = tmp_path / ".env"
    _write(env_path, "SPACED = spaced value \nQUOTED=\"quoted value\"\nSQ='sq value'\nEMPTY=\n")
    result = load_env_file(env_path)
    assert result == {
        "SPACED": "spaced value",
        "QUOTED": "quoted value",
        "SQ": "sq value",
        "EMPTY": "",
    }

    env_path = tmp_path / ".env"
    _write(env_path, "KEY1=val1\n# comment\nKEY2=val2\n   \nKEY3=val3")
    result = load_env_file(env_path)
    assert result == {"KEY1": "val1", "KEY2": "val2", "KEY3": "val3"}

def test_load_env_file_malformed_line(tmp_path: Path):
    env_path = tmp_path / ".env"
    _write(env_path, "GOOD=ok\nBAD_LINE\nANOTHER=good")
    with pytest.raises(SecretFileError) as exc:
        load_env_file(env_path)
    # Expect file name and line number in message
    assert str(env_path) in str(exc.value)
    assert "line 2" in str(exc.value).lower()

def test_load_env_file_missing(tmp_path: Path):
    env_path = tmp_path / "nonexistent.env"
    with pytest.raises(SecretFileError) as exc:
        load_env_file(env_path)
    assert isinstance(exc.value.__cause__, FileNotFoundError)
