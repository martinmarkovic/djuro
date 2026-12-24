"""Integration tests for engine wiring and app lifecycle"""

import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from jarvis.secrets import SecretFileError
from jarvis.engines.types import EngineAvailability
from jarvis.api.app import create_app

# Helper to write a minimal valid settings.toml
SETTINGS_TEMPLATE = """
app_name = "testapp"
log_level = "INFO"
cors_origins = []
engines_file = "engines.toml"
{env_line}
"""

ENGINE_DEFS = """
[[engine]]
id = "e1"
provider = "p"
engine_type = "llm"
location = "local"
adapter = "openai_compatible"
model = "m"
base_url = "http://example.com"
secret_name = "API_KEY"
"""

class RecordingAdapter:
    def __init__(self):
        self.closed = False
    async def check_availability(self):
        return EngineAvailability(state="available")
    async def aclose(self):
        self.closed = True

class DummyRegistry:
    def __init__(self):
        self.adapter = RecordingAdapter()
    async def aclose(self):
        await self.adapter.aclose()

def write_settings(tmp_path: Path, env_file_name: str | None) -> Path:
    settings_path = tmp_path / "settings.toml"
    env_line = f"env_file = \"{env_file_name}\"" if env_file_name else ""
    settings_path.write_text(SETTINGS_TEMPLATE.format(env_line=env_line))
    return settings_path

def write_engines(tmp_path: Path) -> Path:
    engines_path = tmp_path / "engines.toml"
    engines_path.write_text(ENGINE_DEFS)
    return engines_path

def test_startup_malformed_env_raises(tmp_path: Path):
    # Write settings that point to .env
    settings_path = write_settings(tmp_path, ".env")
    write_engines(tmp_path)
    # malformed .env (no '=')
    (tmp_path / ".env").write_text("BAD_LINE\n")
    with pytest.raises(SecretFileError):
        # create_app will read settings and env during registry creation
        create_app(settings_path)


def test_startup_missing_env_is_ok(tmp_path: Path):
    settings_path = write_settings(tmp_path, ".env")
    write_engines(tmp_path)
    # No .env file created
    app = create_app(settings_path)
    # should not raise
    assert app is not None

def test_shutdown_closes_adapters(tmp_path: Path):
    settings_path = write_settings(tmp_path, "")  # env file not used
    write_engines(tmp_path)
    dummy_registry = DummyRegistry()
    app = create_app(settings_path, registry=dummy_registry)
    with TestClient(app) as client:
        # make a request to trigger startup
        client.get("/api/v1/health")
    # after context exit, shutdown should have run
    assert dummy_registry.adapter.closed is True
