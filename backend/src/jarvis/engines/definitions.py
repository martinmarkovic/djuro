"""The engine definitions: the schema of ``engines.toml`` and its loader.

An engine is one ``[[engine]]`` table. It has seven required string keys,
``id``, ``provider``, ``engine_type``, ``location``, ``adapter``, ``model``
and ``base_url``, and two optional ones: ``secret_name``, the name of the
variable that holds the engine's key, and ``timeout_seconds``, a positive
number that defaults to 120. Any fault, from an unknown key to an unreadable
file, raises :class:`EngineConfigError`.

An engine without its key is a valid definition. Whether the key is set is
known only when the engine's availability is probed, which then answers
``credential_missing``.
"""

import math
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

_DEFAULT_TIMEOUT_SECONDS = 120.0
_TABLES_KEY = "engine"
_REQUIRED_KEYS = (
    "id",
    "provider",
    "engine_type",
    "location",
    "adapter",
    "model",
    "base_url",
)
_OPTIONAL_KEYS = ("secret_name", "timeout_seconds")
_KNOWN_KEYS = _REQUIRED_KEYS + _OPTIONAL_KEYS
_ENGINE_TYPES = ("llm",)
_LOCATIONS = ("local", "cloud")
_ADAPTERS = ("openai_compatible",)


class EngineConfigError(Exception):
    """Raised when engine definitions cannot be read or hold an invalid value."""


@dataclass(frozen=True)
class EngineDefinition:
    """One validated engine definition.

    ``timeout_seconds`` bounds every request to the engine, and
    ``secret_name`` is the name of the variable that holds the key, or
    ``None`` for an engine that needs no key. Create instances through
    :func:`load_engine_definitions`, which validates the values.
    """

    id: str
    provider: str
    engine_type: str
    location: str
    adapter: str
    model: str
    base_url: str
    secret_name: str | None = None
    timeout_seconds: float = _DEFAULT_TIMEOUT_SECONDS


def load_engine_definitions(
    engines_file: Path, env_file: Path | None = None
) -> list[EngineDefinition]:
    """Read ``engines_file`` and return its engine definitions, in file order.

    Raise :class:`EngineConfigError` for the first fault found. The file is
    checked before its engines: it must be readable, valid TOML and UTF-8,
    hold no key other than ``engine``, and declare at least one engine. Each
    engine is then checked in turn, in this order: an unknown key, a missing
    or empty required key, an invalid ``engine_type``, ``location`` or
    ``adapter``, an invalid ``secret_name``, an invalid ``timeout_seconds``,
    and an ``id`` that an earlier engine already uses.

    ``env_file`` is accepted so that the loader and the registry can be given
    the same paths, but it is not read: the loader reads no secret.
    """
    tables = _engine_tables_in(_parse_toml_file(engines_file), engines_file)
    definitions: list[EngineDefinition] = []
    used_ids: set[str] = set()
    for position, table in enumerate(tables, start=1):
        where = f"Engines file '{engines_file}', engine {position}"
        definition = _definition_from(table, where)
        if definition.id in used_ids:
            raise EngineConfigError(f"{where}: duplicate id {definition.id!r}")
        used_ids.add(definition.id)
        definitions.append(definition)
    return definitions


def _definition_from(table: Mapping[str, object], where: str) -> EngineDefinition:
    """Return the definition of one engine table, or raise for its first fault.

    The keyword arguments are evaluated in the order in which they are
    written, so the first fault is the one reported.
    """
    _reject_unknown_keys(table, where)
    return EngineDefinition(
        id=_required_string(table, "id", where),
        provider=_required_string(table, "provider", where),
        engine_type=_choice(table, "engine_type", _ENGINE_TYPES, where),
        location=_choice(table, "location", _LOCATIONS, where),
        adapter=_choice(table, "adapter", _ADAPTERS, where),
        model=_required_string(table, "model", where),
        base_url=_required_string(table, "base_url", where),
        secret_name=_optional_string(table, "secret_name", where),
        timeout_seconds=_timeout_seconds_from(table, where),
    )


def _reject_unknown_keys(table: Mapping[str, object], where: str) -> None:
    """Raise for the first key of ``table`` that is not one of ``_KNOWN_KEYS``."""
    for key in table:
        if key not in _KNOWN_KEYS:
            raise EngineConfigError(
                f"{where}: unknown key {key!r}. Known keys: {', '.join(_KNOWN_KEYS)}."
            )


def _required_string(table: Mapping[str, object], key: str, where: str) -> str:
    """Return the value of the required ``key`` as written."""
    if key not in table:
        raise EngineConfigError(f"{where}: key {key!r} is missing")
    return _non_empty_string(table[key], key, where)


def _non_empty_string(value: object, key: str, where: str) -> str:
    """Return ``value`` when it is a string with a non-whitespace character."""
    if not isinstance(value, str) or not value.strip():
        raise EngineConfigError(
            f"{where}: key {key!r} must be a string with at least one "
            f"non-whitespace character; got {value!r}"
        )
    return value


def _choice(
    table: Mapping[str, object], key: str, allowed: tuple[str, ...], where: str
) -> str:
    """Return the value of ``key`` when it is one of ``allowed``."""
    value = _required_string(table, key, where)
    if value not in allowed:
        raise EngineConfigError(
            f"{where}: key {key!r} must be one of {', '.join(allowed)}; got {value!r}"
        )
    return value


def _optional_string(table: Mapping[str, object], key: str, where: str) -> str | None:
    """Return the value of the optional ``key``, or ``None`` when it is absent."""
    if key not in table:
        return None
    return _non_empty_string(table[key], key, where)


def _timeout_seconds_from(table: Mapping[str, object], where: str) -> float:
    """Return ``timeout_seconds`` as a float, or its default when the key is absent."""
    if "timeout_seconds" not in table:
        return _DEFAULT_TIMEOUT_SECONDS
    value = table["timeout_seconds"]
    # A TOML boolean is read as a bool, which is also an int, so it is excluded first.
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise EngineConfigError(
            f"{where}: key 'timeout_seconds' must be a positive finite number; "
            f"got {value!r}"
        )
    return float(value)


def _engine_tables_in(
    document: Mapping[str, object], engines_file: Path
) -> list[Mapping[str, object]]:
    """Return the engine tables of a parsed file, or raise when there are none."""
    for key in document:
        if key != _TABLES_KEY:
            raise EngineConfigError(
                f"Engines file '{engines_file}' holds an unknown key {key!r}. "
                f"Engines are declared in [[{_TABLES_KEY}]] tables."
            )
    tables = document.get(_TABLES_KEY)
    if tables is None or (isinstance(tables, list) and not tables):
        raise EngineConfigError(
            f"Engines file '{engines_file}' declares no engines. "
            f"Add at least one [[{_TABLES_KEY}]] table."
        )
    if not isinstance(tables, list):
        raise EngineConfigError(
            f"Engines file '{engines_file}': key {_TABLES_KEY!r} must be a list of "
            f"tables written as [[{_TABLES_KEY}]]; got {tables!r}"
        )
    return tables


def _parse_toml_file(path: Path) -> Mapping[str, object]:
    """Return the parsed content of a TOML file, or raise an EngineConfigError."""
    try:
        with path.open("rb") as file:
            return tomllib.load(file)
    except OSError as error:
        # The full OSError text repeats the file name, which is named here already.
        _raise_file_error(
            f"Could not read engines file '{path}': {error.strerror or error}", error
        )
    except tomllib.TOMLDecodeError as error:
        _raise_file_error(f"Engines file '{path}' is not valid TOML: {error}", error)
    except UnicodeDecodeError as error:
        _raise_file_error(f"Engines file '{path}' is not valid UTF-8: {error}", error)


def _raise_file_error(message: str, cause: BaseException) -> NoReturn:
    """Raise an EngineConfigError with ``message`` and ``cause`` as its
    explicit cause."""
    raise EngineConfigError(message) from cause
