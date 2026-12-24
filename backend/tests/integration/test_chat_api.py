"""Integration tests for the chat API endpoint (milestone M4).
The endpoint does not exist yet, so these tests will currently fail.
"""

import pytest
import json
from pathlib import Path
from fastapi.testclient import TestClient
from jarvis.api.app import create_app
from jarvis.engines.registry import EngineRegistry
from jarvis.engines.types import EngineAvailability, ChatResult

# Minimal fake engine similar to existing tests
class SimpleEngine:
    def __init__(self, id, provider, model, location, avail_state="available", response_text="hi"):
        self.definition = type('Def', (), {
            'id': id,
            'provider': provider,
            'model': model,
            'location': location,
        })()
        self._response_text = response_text
        self.adapter = self
        self._availability = EngineAvailability(state=avail_state, detail=None)
    async def check_availability(self):
        return self._availability
    async def chat(self, messages):
        return ChatResult(text=self._response_text)

class SimpleRegistry:
    def __init__(self, engines):
        self._engines = {e.definition.id: e for e in engines}
        self._order = [e.definition.id for e in engines]
    def ids(self):
        return self._order
    def get(self, eid):
        return self._engines.get(eid)
    async def availability(self):
        return {eid: await e.check_availability() for eid, e in self._engines.items()}

def test_chat_successful_response(tmp_path: Path):
    settings_path = tmp_path / "settings.toml"
    settings_path.write_text("""\
app_name = \"test\"
log_level = \"INFO\"
engines_file = \"engines.toml\"
env_file = \".env\"
""")
    engine = SimpleEngine(
        id="e1",
        provider="prov",
        model="model",
        location="cloud",
        response_text="hello world",
    )
    registry = SimpleRegistry([engine])
    app = create_app(settings_path, registry)  # type: ignore[arg-type]
    client = TestClient(app)
    payload = {
        "engine_id": "e1",
        "messages": [
            {"role": "user", "content": "hi"}
        ]
    }
    resp = client.post("/api/v1/chat", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["message"]["role"] == "assistant"
    assert data["message"]["content"] == "hello world"
    assert data["engine"]["id"] == "e1"

def test_chat_invalid_request_returns_422(tmp_path: Path):
    settings_path = tmp_path / "settings.toml"
    settings_path.write_text("""\
app_name = \"test\"
log_level = \"INFO\"
engines_file = \"engines.toml\"
env_file = \".env\"
""")
    engine = SimpleEngine("e1", "prov", "model", "cloud")
    registry = SimpleRegistry([engine])
    app = create_app(settings_path, registry)  # type: ignore[arg-type]
    client = TestClient(app)
    # Missing messages field
    payload = {"engine_id": "e1"}
    resp = client.post("/api/v1/chat", json=payload)
    assert resp.status_code == 422
    # The wrapper error code should be "invalid_request"
    body = resp.json()
    assert body.get("error", {}).get("code") == "invalid_request"

def test_chat_unknown_engine_returns_404(tmp_path: Path):
    settings_path = tmp_path / "settings.toml"
    settings_path.write_text("""\
app_name = \"test\"
log_level = \"INFO\"
engines_file = \"engines.toml\"
env_file = \".env\"
""")
    registry = SimpleRegistry([])
    app = create_app(settings_path, registry)  # type: ignore[arg-type]
    client = TestClient(app)
    payload = {"engine_id": "missing", "messages": [{"role": "user", "content": "hi"}]}
    resp = client.post("/api/v1/chat", json=payload)
    assert resp.status_code == 404
    assert resp.json().get("error", {}).get("code") == "engine_not_found"
