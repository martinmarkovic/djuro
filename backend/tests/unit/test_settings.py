# Unit tests for jarvis.settings.settings_from_mapping and Settings behavior

import pytest
from dataclasses import FrozenInstanceError
from typing import Mapping

from jarvis.settings import Settings, SettingsError, settings_from_mapping

# Helper constants for defaults
DEFAULT_APP_NAME = "jarvis"
DEFAULT_LOG_LEVEL = "INFO"


def test_settings_from_mapping_returns_defaults_for_empty_mapping() -> None:
    result = settings_from_mapping({})
    assert isinstance(result, Settings)
    assert result.app_name == DEFAULT_APP_NAME
    assert result.log_level == DEFAULT_LOG_LEVEL


def test_settings_from_mapping_respects_app_name_and_defaults_log_level() -> None:
    result = settings_from_mapping({"app_name": "myapp"})
    assert result.app_name == "myapp"
    assert result.log_level == DEFAULT_LOG_LEVEL


def test_settings_from_mapping_respects_log_level_and_defaults_app_name() -> None:
    result = settings_from_mapping({"log_level": "debug"})
    assert result.app_name == DEFAULT_APP_NAME
    assert result.log_level == "DEBUG"


def test_settings_from_mapping_respects_both_keys_when_valid() -> None:
    result = settings_from_mapping({"app_name": "MyApp", "log_level": "warning"})
    assert result.app_name == "MyApp"
    assert result.log_level == "WARNING"


@pytest.mark.parametrize(
    "values",
    [
        {"log_level": "VERBOSE"},
        {"log_level": "warn"},
        {"log_level": "FATAL"},
        {"log_level": "notset"},
    ],
)
def test_settings_from_mapping_invalid_log_level_raises_settings_error(values: Mapping[str, object]) -> None:
    with pytest.raises(SettingsError, match="log_level"):
        settings_from_mapping(values)


@pytest.mark.parametrize(
    "values",
    [
        {"app_name": 123},
        {"app_name": ""},
        {"app_name": "   "},
        {"app_name": True},
        {"app_name": []},
        {"app_name": {}},
    ],
)
def test_settings_from_mapping_invalid_app_name_raises_settings_error(values: Mapping[str, object]) -> None:
    with pytest.raises(SettingsError, match="app_name"):
        settings_from_mapping(values)


def test_settings_from_mapping_unrecognized_key_raises_settings_error() -> None:
    with pytest.raises(SettingsError, match="unknown_key"):
        settings_from_mapping({"unknown_key": "value"})


def test_settings_from_mapping_case_mismatch_key_raises_settings_error() -> None:
    with pytest.raises(SettingsError, match="APP_NAME"):
        settings_from_mapping({"APP_NAME": "myapp"})


def test_settings_is_frozen() -> None:
    settings = settings_from_mapping({})
    with pytest.raises(FrozenInstanceError):
        settings.app_name = "new"


@pytest.mark.parametrize(
    "values",
    [
        {"log_level": 20},
        {"log_level": True},
        {"log_level": 3.14},
    ],
)
def test_settings_from_mapping_log_level_non_string_raises_settings_error(values: Mapping[str, object]) -> None:
    """log_level must be a string; non‑string values raise SettingsError."""
    with pytest.raises(SettingsError, match="log_level"):
        settings_from_mapping(values)


@pytest.mark.parametrize(
    "values,expected",
    [
        ({"log_level": "debug"}, "DEBUG"),
        ({"log_level": "DEBUG"}, "DEBUG"),
        ({"log_level": "DeBuG"}, "DEBUG"),
        ({"log_level": "info"}, "INFO"),
        ({"log_level": "INFO"}, "INFO"),
        ({"log_level": "InFo"}, "INFO"),
        ({"log_level": "warning"}, "WARNING"),
        ({"log_level": "WARNING"}, "WARNING"),
        ({"log_level": "WaRniNg"}, "WARNING"),
        ({"log_level": "error"}, "ERROR"),
        ({"log_level": "ERROR"}, "ERROR"),
        ({"log_level": "ErRoR"}, "ERROR"),
        ({"log_level": "critical"}, "CRITICAL"),
        ({"log_level": "CRITICAL"}, "CRITICAL"),
        ({"log_level": "CrItIcAl"}, "CRITICAL"),
    ],
)
def test_settings_from_mapping_valid_log_level_variants(values: Mapping[str, object], expected: str) -> None:
    result = settings_from_mapping(values)
    assert result.log_level == expected


def test_settings_from_mapping_app_name_preserves_whitespace() -> None:
    result = settings_from_mapping({"app_name": " MyApp "})
    assert result.app_name == " MyApp "


def test_settings_from_mapping_log_level_whitespace_raises_error() -> None:
    with pytest.raises(SettingsError, match="log_level"):
        settings_from_mapping({"log_level": " debug "})


def test_fault_order_unknown_key_before_invalid_value() -> None:
    # Contains both an unknown key and an invalid app_name; unknown key should be reported first
    with pytest.raises(SettingsError, match="Unknown settings key"):
        settings_from_mapping({"unknown_key": "value", "app_name": 123})


def test_fault_order_invalid_app_name_before_invalid_log_level() -> None:
    # Contains an invalid app_name and an invalid log_level; app_name error should be reported first
    with pytest.raises(SettingsError, match="app_name"):
        settings_from_mapping({"app_name": "", "log_level": "VERBOSE"})
