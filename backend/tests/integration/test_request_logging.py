import logging
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jarvis.api.app import create_app


def test_startup_and_request_logging(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Verify that application startup and each request emit a structured JSON log record.

    The startup record includes the ``event`` field with value ``startup``.
    Each request record includes ``method``, ``path``, ``status_code`` and ``duration_ms`` fields.
    The test asserts that these records are present.
    """
    # Prepare minimal settings TOML
    settings_toml = """
    app_name = \"jarvis\"
    log_level = \"INFO\"
    """
    settings_path = tmp_path / "settings.toml"
    settings_path.write_text(settings_toml, encoding="utf-8")
    # Write minimal engines.toml required by create_app
    (tmp_path / "engines.toml").write_text(
        """[[engine]]\nid = \"fake-local\"\nprovider = \"fake\"\nengine_type = \"llm\"\nlocation = \"local\"\nadapter = \"openai_compatible\"\nmodel = \"fake-model\"\nbase_url = \"http://127.0.0.1:9/v1\"\n"""
    )

    # Capture logs at INFO level (the configured level)
    with caplog.at_level(logging.INFO):
        app = create_app(settings_path)
        # After creation, expect a startup log record
        startup_records = [r for r in caplog.records if "startup" in r.getMessage().lower()]
        assert len(startup_records) >= 1, "No startup log record emitted"

        client = TestClient(app)
        client.get("/api/v1/health")
        # Find a request log record containing required fields
        request_records = [r for r in caplog.records if getattr(r, "method", None) == "GET"]
        assert request_records, "No request log record with method GET captured"
        rec = request_records[-1]
        # The record may store additional attributes; fallback to message parsing if needed
        assert getattr(rec, "path", None) == "/api/v1/health"
        assert getattr(rec, "status_code", None) == 200
        duration = getattr(rec, "duration_ms", None)
        assert isinstance(duration, (int, float)) and duration >= 0

def test_request_logging_500_on_handler_error(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """A handler that raises should be logged with status_code=500 and not be swallowed."""
    settings_toml = """
    app_name = \"jarvis\"
    log_level = \"INFO\"
    """
    settings_path = tmp_path / "settings.toml"
    settings_path.write_text(settings_toml, encoding="utf-8")
    # Write minimal engines.toml required by create_app
    (tmp_path / "engines.toml").write_text(
        """[[engine]]\nid = \"fake-local\"\nprovider = \"fake\"\nengine_type = \"llm\"\nlocation = \"local\"\nadapter = \"openai_compatible\"\nmodel = \"fake-model\"\nbase_url = \"http://127.0.0.1:9/v1\"\n"""
    )
    with caplog.at_level(logging.INFO):
        app = create_app(settings_path)
        @app.get("/error")
        async def error_route():
            raise RuntimeError("boom")
        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/error")
        assert response.status_code == 500
        records = [r for r in caplog.records if getattr(r, "path", None) == "/error"]
        assert records, "No request log record for /error"
        rec = records[-1]
        assert getattr(rec, "status_code", None) == 500
