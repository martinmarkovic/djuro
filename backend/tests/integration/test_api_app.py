import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jarvis.api.app import create_app
from jarvis.settings import SettingsError

def write_toml(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")

def _write_minimal_engines(tmp_path: Path) -> None:
    (tmp_path / "engines.toml").write_text(
        """[[engine]]\nid = \"fake-local\"\nprovider = \"fake\"\nengine_type = \"llm\"\nlocation = \"local\"\nadapter = \"openai_compatible\"\nmodel = \"fake-model\"\nbase_url = \"http://127.0.0.1:9/v1\"\n"""
    )

def test_create_app_minimal_settings(tmp_path: Path) -> None:
    # Minimal TOML with only app_name, defaults for others
    toml = """
    app_name = \"jarvis\"
    """
    settings_path = tmp_path / "settings.toml"
    write_toml(settings_path, toml)
    _write_minimal_engines(tmp_path)
    app = create_app(settings_path)
    client = TestClient(app)
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "service": "jarvis"}

def test_create_app_cors_allowed_origin(tmp_path: Path) -> None:
    toml = """
    app_name = \"jarvis\"
    cors_origins = [\"http://tauri.localhost\", \"https://example.com\"]
    """
    settings_path = tmp_path / "settings.toml"
    write_toml(settings_path, toml)
    _write_minimal_engines(tmp_path)
    app = create_app(settings_path)
    client = TestClient(app)
    resp = client.get(
        "/api/v1/health",
        headers={"Origin": "http://tauri.localhost"},
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://tauri.localhost"

def test_create_app_cors_disallowed_origin(tmp_path: Path) -> None:
    toml = """
    app_name = \"jarvis\"
    cors_origins = [\"http://tauri.localhost\"]
    """
    settings_path = tmp_path / "settings.toml"
    write_toml(settings_path, toml)
    _write_minimal_engines(tmp_path)
    app = create_app(settings_path)
    client = TestClient(app)
    resp = client.get(
        "/api/v1/health",
        headers={"Origin": "http://example.com"},
    )
    assert resp.status_code == 200
    assert "access-control-allow-origin" not in resp.headers

def test_create_app_invalid_settings_raises(tmp_path: Path) -> None:
    toml = """
    app_name = 123
    """
    settings_path = tmp_path / "settings.toml"
    write_toml(settings_path, toml)
    _write_minimal_engines(tmp_path)
    with pytest.raises(SettingsError) as excinfo:
        create_app(settings_path)
    assert "app_name" in str(excinfo.value)

def test_create_app_missing_file_raises(tmp_path: Path) -> None:
    missing = tmp_path / "does_not_exist.toml"
    with pytest.raises(SettingsError) as excinfo:
        create_app(missing)
    assert isinstance(excinfo.value.__cause__, FileNotFoundError)



