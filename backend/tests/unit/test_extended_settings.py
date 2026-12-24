# Tests for extended Settings with new keys (cors_origins, engines_file, env_file)

import pytest
from dataclasses import FrozenInstanceError
from typing import Mapping

from jarvis.settings import Settings, SettingsError, settings_from_mapping, load_settings

# Default values for new keys
DEFAULT_CORS_ORIGINS = ["http://tauri.localhost", "tauri://localhost", "http://localhost:1430"]
DEFAULT_ENGINES_FILE = "engines.toml"
DEFAULT_ENV_FILE = ".env"

def test_extended_defaults_for_empty_mapping() -> None:
    """All new keys should have defaults when mapping is empty."""
    s = settings_from_mapping({})
    # Existing defaults are still valid
    assert s.app_name == "jarvis"
    assert s.log_level == "INFO"
    # New defaults – these attributes do not exist yet, causing AttributeError (expected failure)
    assert getattr(s, "cors_origins") == DEFAULT_CORS_ORIGINS
    assert getattr(s, "engines_file") == DEFAULT_ENGINES_FILE
    assert getattr(s, "env_file") == DEFAULT_ENV_FILE

@pytest.mark.parametrize(
    "values,expected",
    [
        ({"cors_origins": ["https://example.com"]}, ["https://example.com"]),
        ({"engines_file": "my_engines.toml"}, "my_engines.toml"),
        ({"env_file": "custom.env"}, "custom.env"),
    ],
)
def test_extended_accepts_valid_values(values: Mapping[str, object], expected: object) -> None:
    s = settings_from_mapping(values)
    key = next(iter(values))
    assert getattr(s, key) == expected

@pytest.mark.parametrize(
    "key,invalid_value",
    [
        ("cors_origins", "not-a-list"),
        ("cors_origins", [123]),
        ("cors_origins", ["   "]),
        ("engines_file", ""),
        ("engines_file", "   "),
        ("env_file", ""),
        ("env_file", "   "),
    ],
)
def test_extended_invalid_shapes_raise_settings_error(key: str, invalid_value: object) -> None:
    with pytest.raises(SettingsError, match=key):
        settings_from_mapping({key: invalid_value})

def test_extended_fault_order_unknown_before_new() -> None:
    with pytest.raises(SettingsError, match="Unknown settings key"):
        settings_from_mapping({"unknown_key": "x", "cors_origins": ["a"]})

def test_extended_fault_order_app_name_before_new() -> None:
    # Invalid app_name should be reported before new key validation
    # Provide another invalid new key to ensure order is based on precedence
    with pytest.raises(SettingsError, match="app_name"):
        settings_from_mapping({"app_name": "", "cors_origins": "not-a-list"})


def test_extended_frozen_behavior() -> None:
    s = settings_from_mapping({})
    with pytest.raises(FrozenInstanceError):
        s.cors_origins = []  # type: ignore
    with pytest.raises(FrozenInstanceError):
        s.engines_file = "x"  # type: ignore
    with pytest.raises(FrozenInstanceError):
        s.env_file = "x"  # type: ignore

def test_load_settings_with_new_keys(tmp_path: "Path") -> None:
    content = """
    cors_origins = ["https://example.com"]
    engines_file = "my_engines.toml"
    env_file = "custom.env"
    """
    path = tmp_path / "settings.toml"
    path.write_text(content, encoding="utf-8")
    s = load_settings(path)
    assert getattr(s, "cors_origins") == ["https://example.com"]
    assert getattr(s, "engines_file") == "my_engines.toml"
    assert getattr(s, "env_file") == "custom.env"

def test_extended_fault_order_log_level_before_cors() -> None:
    # log_level invalid and cors_origins invalid; log_level should be reported first
    with pytest.raises(SettingsError, match="log_level"):
        settings_from_mapping({"log_level": "INVALID", "cors_origins": "not-a-list"})

def test_extended_fault_order_cors_before_engines() -> None:
    # cors_origins invalid and engines_file invalid; cors_origins should be reported first
    with pytest.raises(SettingsError, match="cors_origins"):
        settings_from_mapping({"cors_origins": "not-a-list", "engines_file": 5})

def test_extended_fault_order_engines_before_env() -> None:
    # engines_file invalid and env_file invalid; engines_file should be reported first
    with pytest.raises(SettingsError, match="engines_file"):
        settings_from_mapping({"engines_file": "", "env_file": 5})

def test_extended_non_string_engine_and_env_file() -> None:
    # engines_file non-string
    with pytest.raises(SettingsError, match="engines_file"):
        settings_from_mapping({"engines_file": 5})
    # env_file non-string
    with pytest.raises(SettingsError, match="env_file"):
        settings_from_mapping({"env_file": 5})
