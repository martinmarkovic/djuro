import json
import logging
from io import StringIO

import pytest

from jarvis.logging_setup import JsonFormatter, configure_logging

def test_json_formatter_produces_valid_json():
    record = logging.LogRecord(
        name="mylogger",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Test message",
        args=(),
        exc_info=None,
    )
    formatter = JsonFormatter()
    output = formatter.format(record)
    # Should be compact JSON without extra spaces
    parsed = json.loads(output)
    assert parsed["level"] == "INFO"
    assert parsed["message"] == "Test message"
    assert parsed["logger"] == "mylogger"
    # Timestamp should be present and ISO-8601 UTC (ends with Z)
    ts = parsed["timestamp"]
    assert isinstance(ts, str)
    assert ts.endswith("Z")
    # Ensure no whitespace between tokens in the raw string (compact)
    # Compact JSON means no spaces after commas or colons
    assert ": " not in output
    assert ", " not in output

def test_configure_logging_writes_to_stream_and_is_idempotent():
    stream = StringIO()
    configure_logging(logging.DEBUG, stream=stream)
    logger = logging.getLogger("test_logger")
    logger.debug("debug message")
    # Retrieve and parse the output
    output = stream.getvalue().strip()
    parsed = json.loads(output)
    assert parsed["level"] == "DEBUG"
    assert parsed["message"] == "debug message"
    # Call configure_logging again with same stream; should not duplicate handlers
    configure_logging(logging.ERROR, stream=stream)
    logger.error("second message")
    lines = stream.getvalue().strip().splitlines()
    # There should be exactly two lines (one per log emitted)
    assert len(lines) == 2
    second = json.loads(lines[1])
    assert second["level"] == "ERROR"
    assert second["message"] == "second message"
