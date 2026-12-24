"""Process settings for the Jarvis backend.

Settings are read from a mapping with five optional keys. ``app_name``
defaults to ``"jarvis"`` and is stored exactly as written; it is the name of
the service. ``log_level`` defaults to ``"INFO"`` and is stored in uppercase.
``cors_origins`` defaults to the three origins of the desktop application and
is stored as given. ``engines_file`` defaults to ``"engines.toml"`` and
``env_file`` to ``".env"``, both stored as given. Any fault, from an unknown
key to an unreadable file, raises :class:`SettingsError`.
"""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

_DEFAULT_APP_NAME = "jarvis"
_DEFAULT_LOG_LEVEL = "INFO"
_DEFAULT_CORS_ORIGINS = (
    "http://tauri.localhost",
    "tauri://localhost",
    "http://localhost:1430",
)
_DEFAULT_ENGINES_FILE = "engines.toml"
_DEFAULT_ENV_FILE = ".env"
_KNOWN_KEYS = ("app_name", "log_level", "cors_origins", "engines_file", "env_file")
_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


class SettingsError(Exception):
    """Raised when settings cannot be read or hold an invalid value."""


@dataclass(frozen=True)
class Settings:
    """Validated settings.

    ``app_name``, ``engines_file`` and ``env_file`` are strings with a
    non-whitespace character, ``log_level`` is one of the names accepted by
    :func:`settings_from_mapping`, and ``cors_origins`` is a list of such
    strings. Create instances through that function or :func:`load_settings`,
    which validate the values.
    """

    app_name: str
    log_level: str
    cors_origins: list[str]
    engines_file: str
    env_file: str


def settings_from_mapping(values: Mapping[str, object]) -> Settings:
    """Build settings from a mapping, filling in defaults for absent keys.

    Raise :class:`SettingsError` for the first fault found, checked in this
    order: an unknown key, an invalid ``app_name``, an invalid ``log_level``,
    an invalid ``cors_origins``, an invalid ``engines_file``, an invalid
    ``env_file``. The function reads no file.
    """
    _reject_unknown_keys(values)
    # One value is checked at a time, so the first fault is the one reported.
    app_name = _non_empty_string_from(values, "app_name", _DEFAULT_APP_NAME)
    log_level = _log_level_from(values)
    cors_origins = _cors_origins_from(values)
    engines_file = _non_empty_string_from(values, "engines_file", _DEFAULT_ENGINES_FILE)
    env_file = _non_empty_string_from(values, "env_file", _DEFAULT_ENV_FILE)
    return Settings(
        app_name=app_name,
        log_level=log_level,
        cors_origins=cors_origins,
        engines_file=engines_file,
        env_file=env_file,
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


def _non_empty_string_from(values: Mapping[str, object], key: str, default: str) -> str:
    """Return ``key`` as written, or ``default`` when the key is absent."""
    if key not in values:
        return default
    value = values[key]
    if not isinstance(value, str) or not value.strip():
        raise SettingsError(
            f"Settings key {key!r} must be a string with at least one "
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


def _cors_origins_from(values: Mapping[str, object]) -> list[str]:
    """Return ``cors_origins`` as written in a new list, or its default when absent."""
    if "cors_origins" not in values:
        return list(_DEFAULT_CORS_ORIGINS)
    value = values["cors_origins"]
    if not isinstance(value, list):
        raise SettingsError(
            f"Settings key 'cors_origins' must be a list of strings; got {value!r}"
        )
    origins: list[str] = []
    for index, origin in enumerate(value):
        if not isinstance(origin, str) or not origin.strip():
            raise SettingsError(
                "Settings key 'cors_origins' must contain only strings, each "
                f"with at least one non-whitespace character; got {origin!r} "
                f"at index {index}"
            )
        origins.append(origin)
    return origins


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
