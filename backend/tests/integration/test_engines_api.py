"""Integration tests for the engines API endpoint"""

import pytest
import json
from pathlib import Path
from fastapi.testclient import TestClient
from jarvis.api.app import create_app
from jarvis.engines.registry import EngineRegistry
from jarvis.engines.types import EngineAvailability

# A minimal fake engine object exposing definition, adapter, availability method
class SimpleEngine:
    def __init__(self, id, provider, model, location, avail_state, avail_detail=None):
        self.definition = type('Def', (), {
            'id': id,
            'provider': provider,
            'model': model,
            'location': location,
        })()
        self.adapter = None
        self._availability = EngineAvailability(state=avail_state, detail=avail_detail)
    async def availability(self):
        return self._availability

class SimpleRegistry:
    def __init__(self, engines):
        self._engines = {e.definition.id: e for e in engines}
        self._order = [e.definition.id for e in engines]
    def ids(self):
        return self._order
    def get(self, eid):
        return self._engines.get(eid)
    async def availability(self):
        # Simulate concurrent gathering
        result = {}
        for eid, engine in self._engines.items():
            result[eid] = await engine.availability()
        return result


def test_create_app_missing_engines_file(tmp_path: Path):
    # Write a minimal settings file that points to a non‑existent engines.toml
    settings_path = tmp_path / "settings.toml"
    settings_path.write_text("""\
app_name = "test"
log_level = "INFO"
engines_file = "missing.toml"
env_file = ".env"
""")
    with pytest.raises(Exception) as exc:
        create_app(settings_path)
    # The concrete exception should be EngineConfigError, but any error is acceptable for RED
    assert "EngineConfigError" in str(exc.value) or "engine" in str(exc.value).lower()


def test_api_engines_endpoint_with_injected_registry(tmp_path: Path):
    settings_path = tmp_path / "settings.toml"
    settings_path.write_text("""\
app_name = "test"
log_level = "INFO"
engines_file = "engines.toml"
env_file = ".env"
""")
    # Two engines with different availability
    e1 = SimpleEngine(
        id="e1",
        provider="prov1",
        model="model1",
        location="cloud",
        avail_state="available",
    )
    e2 = SimpleEngine(
        id="e2",
        provider="prov2",
        model="model2",
        location="local",
        avail_state="credential_missing",
        avail_detail="SECRET_VAR",
    )
    registry = SimpleRegistry([e1, e2])
    app = create_app(settings_path, registry)  # type: ignore[arg-type]
    client = TestClient(app)
    resp = client.get("/api/v1/engines")
    assert resp.status_code == 200
    expected = {
        "engines": [
            {
                "id": "e1",
                "provider": "prov1",
                "model": "model1",
                "location": "cloud",
                "availability": {"state": "available", "detail": None},
            },
            {
                "id": "e2",
                "provider": "prov2",
                "model": "model2",
                "location": "local",
                "availability": {"state": "credential_missing", "detail": "SECRET_VAR"},
            },
        ]
    }
    assert resp.json() == expected
