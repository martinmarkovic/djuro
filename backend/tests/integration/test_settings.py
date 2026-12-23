# Integration tests for jarvis.settings.load_settings

import pytest
from pathlib import Path
from jarvis.settings import SettingsError, load_settings

DEFAULT_APP_NAME = "jarvis"
DEFAULT_LOG_LEVEL = "INFO"


def write_toml(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def test_load_settings_returns_defaults_for_empty_file(tmp_path: Path) -> None:
    file_path = tmp_path / "settings.toml"
    file_path.touch()
    result = load_settings(file_path)
    assert result.app_name == DEFAULT_APP_NAME
    assert result.log_level == DEFAULT_LOG_LEVEL


def test_load_settings_returns_values_when_all_valid(tmp_path: Path) -> None:
    toml = """
app_name = \"MyApp\"
log_level = \"warning\"
"""
    file_path = tmp_path / "settings.toml"
    write_toml(file_path, toml)
    result = load_settings(file_path)
    assert result.app_name == "MyApp"
    assert result.log_level == "WARNING"


def test_load_settings_only_app_name_defaults_log_level(tmp_path: Path) -> None:
    toml = """
app_name = \"SoloApp\"
"""
    file_path = tmp_path / "settings.toml"
    write_toml(file_path, toml)
    result = load_settings(file_path)
    assert result.app_name == "SoloApp"
    assert result.log_level == DEFAULT_LOG_LEVEL


def test_load_settings_only_log_level_defaults_app_name(tmp_path: Path) -> None:
    toml = """
log_level = \"debug\"
"""
    file_path = tmp_path / "settings.toml"
    write_toml(file_path, toml)
    result = load_settings(file_path)
    assert result.app_name == DEFAULT_APP_NAME
    assert result.log_level == "DEBUG"


def test_load_settings_invalid_log_level_raises_settings_error(tmp_path: Path) -> None:
    toml = """
log_level = \"VERBOSE\"
"""
    file_path = tmp_path / "settings.toml"
    write_toml(file_path, toml)
    with pytest.raises(SettingsError, match="log_level"):
        load_settings(file_path)


def test_load_settings_invalid_app_name_raises_settings_error(tmp_path: Path) -> None:
    toml = """
app_name = 123
"""
    file_path = tmp_path / "settings.toml"
    write_toml(file_path, toml)
    with pytest.raises(SettingsError, match="app_name"):
        load_settings(file_path)


def test_load_settings_unrecognized_key_raises_settings_error(tmp_path: Path) -> None:
    toml = """
unknown_key = \"value\"
"""
    file_path = tmp_path / "settings.toml"
    write_toml(file_path, toml)
    with pytest.raises(SettingsError, match="unknown_key"):
        load_settings(file_path)


def test_load_settings_missing_file_raises_settings_error(tmp_path: Path) -> None:
    file_path = tmp_path / "nonexistent.toml"
    with pytest.raises(SettingsError, match="nonexistent.toml") as excinfo:
        load_settings(file_path)
    assert isinstance(excinfo.value.__cause__, FileNotFoundError)


def test_load_settings_path_is_directory_raises_settings_error(tmp_path: Path) -> None:
    # Passing a directory instead of a file should raise a SettingsError with an OSError cause
    with pytest.raises(SettingsError) as excinfo:
        load_settings(tmp_path)
    assert isinstance(excinfo.value.__cause__, OSError)


def test_load_settings_invalid_toml_raises_settings_error(tmp_path: Path) -> None:
    file_path = tmp_path / "bad.toml"
    file_path.write_text("[invalid", encoding="utf-8")
    with pytest.raises(SettingsError) as excinfo:
        load_settings(file_path)
    import tomllib
    assert isinstance(excinfo.value.__cause__, tomllib.TOMLDecodeError)


def test_load_settings_invalid_utf8_raises_settings_error(tmp_path: Path) -> None:
    file_path = tmp_path / "binary.toml"
    file_path.write_bytes(b"\xff\xfe\xfa")
    with pytest.raises(SettingsError) as excinfo:
        load_settings(file_path)
    assert isinstance(excinfo.value.__cause__, UnicodeDecodeError)


def test_load_settings_nested_table_app_name_raises_settings_error(tmp_path: Path) -> None:
    toml = """
[app_name]
name = \"nested\"
"""
    file_path = tmp_path / "settings.toml"
    write_toml(file_path, toml)
    with pytest.raises(SettingsError, match="app_name"):
        load_settings(file_path)


def test_load_settings_invalid_value_has_no_cause(tmp_path: Path) -> None:
    # Invalid log_level value should raise SettingsError without a chained cause
    toml = """
log_level = \"VERBOSE\"
"""
    file_path = tmp_path / "settings.toml"
    write_toml(file_path, toml)
    with pytest.raises(SettingsError) as excinfo:
        load_settings(file_path)
    assert excinfo.value.__cause__ is None
