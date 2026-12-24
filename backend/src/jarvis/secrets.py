"""Named secrets for the Jarvis backend.

A secret is read by the name that an engine definition gives it, never from a
field written in code. The process environment wins over the ``.env`` file: a
name that exists in the environment returns its value as written, and only a
name that is absent there is looked up in the file. Nothing here writes a
value to a log, and a name that is set nowhere yields ``None``.

An ``.env`` file holds simple ``KEY=VALUE`` lines and is read strictly: the
first line that is not a binding stops the read with :class:`SecretFileError`.
"""

import os
from pathlib import Path

_QUOTE_MARKS = "'\""


class SecretFileError(Exception):
    """Raised when an ``.env`` file cannot be read or holds a line that is not
    a ``KEY=VALUE`` binding."""


def load_env_file(env_file: Path) -> dict[str, str]:
    """Return the ``KEY=VALUE`` bindings of the ``.env`` file at ``env_file``.

    Blank lines, and lines whose first character other than whitespace is
    ``#``, are ignored. Every other line must hold a ``=``: the text before
    the first one is the key, and the text after it is the value, both
    without the whitespace around them. A value that a matching pair of
    ``'`` or ``"`` surrounds loses that one layer of quotes; what lies
    between them is the value as written. Nothing else in a value is
    interpreted, so an empty value is the empty string.

    Raise :class:`SecretFileError` for the first line that has no ``=``. The
    message names the file and the line's 1-based number, never the line
    itself, which may hold a secret. A file that cannot be read raises it
    with the :class:`OSError` as the explicit cause, and so does a file that
    is not valid UTF-8, with the :class:`UnicodeDecodeError`.
    """
    bindings: dict[str, str] = {}
    try:
        with env_file.open(encoding="utf-8-sig") as file:
            for number, line in enumerate(file, start=1):
                text = line.strip()
                if not text or text.startswith("#"):
                    continue
                key, separator, raw_value = text.partition("=")
                if not separator:
                    raise SecretFileError(
                        f"Env file '{env_file}', line {number}: "
                        f"the line has no '=' and is not a KEY=VALUE binding."
                    )
                bindings[key.strip()] = _value_of_binding(raw_value)
    except OSError as error:
        raise SecretFileError(
            f"Could not read env file '{env_file}': {error.strerror or error}"
        ) from error
    except UnicodeDecodeError as error:
        raise SecretFileError(
            f"Env file '{env_file}' is not valid UTF-8: {error}"
        ) from error
    return bindings


def _value_of_binding(text: str) -> str:
    """Return the value in ``text``, the part of a line that follows its ``=``.

    The whitespace around ``text`` is removed. When ``'`` or ``"`` stands at
    both ends, the same mark at each, that one layer of quotes is removed and
    what lies between them is returned as written.
    """
    value = text.strip()
    if len(value) > 1 and value[0] == value[-1] and value[0] in _QUOTE_MARKS:
        return value[1:-1]
    return value


def get_secret(name: str, env_file: Path | None) -> str | None:
    """Return the value of the secret called ``name``, or ``None`` when it is not set.

    The process environment is read first. When ``name`` is absent there, the
    ``.env`` file at ``env_file`` is read, on every call, so a change to the
    file is seen without a restart. A file that does not exist, or ``None``
    in its place, has no bindings. A file that exists but holds a line that
    is not a ``KEY=VALUE`` binding raises :class:`SecretFileError`.
    """
    if name in os.environ:
        return os.environ[name]
    if env_file is None or not env_file.exists():
        return None
    return load_env_file(env_file).get(name)
