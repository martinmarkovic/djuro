"""Example settings module.

This module is an example of the test setup, covered by unit tests and by
integration tests. It is not a Jarvis application feature.

Settings are read from a mapping with two optional keys. ``app_name``
defaults to ``"jarvis"`` and is stored exactly as written. ``log_level``
defaults to ``"INFO"`` and is stored in uppercase. Any fault, from an unknown
key to an unreadable file, raises :class:`SettingsError`.
"""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

_DEFAULT_APP_NAME = "jarvis"
_DEFAULT_LOG_LEVEL = "INFO"
_KNOWN_KEYS = ("app_name", "log_level")
_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


class SettingsError(Exception):
    """Raised when settings cannot be read or hold an invalid value."""


@dataclass(frozen=True)
class Settings:
    """Validated settings.

    ``app_name`` is a string with a non-whitespace character and ``log_level``
    is one of the names accepted by :func:`settings_from_mapping`. Create
    instances through that function or :func:`load_settings`, which validate
    the values.
    """

    app_name: str
    log_level: str


def settings_from_mapping(values: Mapping[str, object]) -> Settings:
    """Build settings from a mapping, filling in defaults for absent keys.

    Raise :class:`SettingsError` for the first fault found, checked in this
    order: an unknown key, an invalid ``app_name``, an invalid ``log_level``.
    The function reads no file.
    """
    _reject_unknown_keys(values)
    return Settings(
        app_name=_app_name_from(values),
        log_level=_log_level_from(values),
    )


def load_settings(path: Path) -> Settings:
    """Read a TOML settings file and return its validated settings.

    Raise :class:`SettingsError` when the file cannot be read, is not valid
    TOML or UTF-8, or holds an invalid value.
    """
    return settings_from_mapping(_parse_toml_file(path))


def _reject_unknown_keys(values: Mapping[str, object]) -> None:
    """Raise for the first key that is not one of ``_KNOWN_KEYS``."""
    for key in values:
        if key not in _KNOWN_KEYS:
            raise SettingsError(
                f"Unknown settings key {key!r}. Known keys: {', '.join(_KNOWN_KEYS)}."
            )


def _app_name_from(values: Mapping[str, object]) -> str:
    """Return ``app_name`` as written, or its default when the key is absent."""
    if "app_name" not in values:
        return _DEFAULT_APP_NAME
    value = values["app_name"]
    if not isinstance(value, str) or not value.strip():
        raise SettingsError(
            "Settings key 'app_name' must be a string with at least one "
            f"non-whitespace character; got {value!r}"
        )
    return value


def _log_level_from(values: Mapping[str, object]) -> str:
    """Return ``log_level`` in uppercase, or its default when the key is absent."""
    if "log_level" not in values:
        return _DEFAULT_LOG_LEVEL
    value = values["log_level"]
    if isinstance(value, str):
        level = value.upper()
        if level in _LOG_LEVELS:
            return level
    raise SettingsError(
        f"Settings key 'log_level' must be one of {', '.join(_LOG_LEVELS)} "
        f"(case-insensitive); got {value!r}"
    )


def _parse_toml_file(path: Path) -> Mapping[str, object]:
    """Return the parsed content of a TOML file, or raise a SettingsError."""
    try:
        with path.open("rb") as file:
            return tomllib.load(file)
    except OSError as error:
        # The full OSError text repeats the file name, which is named here already.
        _raise_file_error(
            f"Could not read settings file '{path}': {error.strerror or error}", error
        )
    except tomllib.TOMLDecodeError as error:
        _raise_file_error(f"Settings file '{path}' is not valid TOML: {error}", error)
    except UnicodeDecodeError as error:
        _raise_file_error(f"Settings file '{path}' is not valid UTF-8: {error}", error)


def _raise_file_error(message: str, cause: BaseException) -> NoReturn:
    """Raise a SettingsError with ``message`` and ``cause`` as its explicit cause."""
    raise SettingsError(message) from cause
