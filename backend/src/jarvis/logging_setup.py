"""JSON logging for the Jarvis backend.

Every log record is written as one compact JSON object on one line, so that a
log consumer can parse each line with :func:`json.loads`.
"""

import io
import json
import logging
import sys
from datetime import datetime, timezone


class JsonFormatter(logging.Formatter):
    """Format a log record as one compact JSON object, without a line break.

    The object holds the ISO-8601 UTC ``timestamp``, the ``level`` name, the
    ``logger`` name and the ``message``. A record that carries exception
    information also holds the traceback as ``exception``.
    """

    def format(self, record: logging.LogRecord) -> str:
        """Return ``record`` as a compact JSON object."""
        # The base method merges the arguments into record.message and, when the
        # record carries exception information, caches its traceback in record.exc_text.
        super().format(record)
        created = datetime.fromtimestamp(record.created, tz=timezone.utc)
        timestamp = created.isoformat(timespec="milliseconds").replace("+00:00", "Z")
        payload: dict[str, str] = {
            "timestamp": timestamp,
            "level": record.levelname,
            "logger": record.name,
            "message": record.message,
        }
        if record.exc_text:
            payload["exception"] = record.exc_text
        return json.dumps(payload, separators=(",", ":"))


class JsonStreamHandler(logging.StreamHandler):
    """Write each log record to a text stream as one compact JSON line."""

    def __init__(self, stream: io.TextIOBase) -> None:
        """Write to ``stream``, one JSON object per record."""
        super().__init__(stream)
        self.setFormatter(JsonFormatter())


def configure_logging(level: int, stream: io.TextIOBase | None = None) -> None:
    """Configure the root logger to write one JSON line per record at ``level``.

    Records are written to ``stream``, or to :data:`sys.stdout` when no stream
    is given. A further call replaces the handler an earlier call installed,
    instead of adding one, so no record is written twice. Handlers that others
    added to the root logger, such as the log capture of a test, are left in
    place: :func:`logging.config.dictConfig` is not used because it closes
    every handler of the process and removes all handlers of the root logger.
    Loggers that exist already keep their level and stay enabled.
    """
    root = logging.getLogger()
    for handler in root.handlers[:]:
        if isinstance(handler, JsonStreamHandler):
            root.removeHandler(handler)
    root.addHandler(JsonStreamHandler(sys.stdout if stream is None else stream))
    root.setLevel(level)
