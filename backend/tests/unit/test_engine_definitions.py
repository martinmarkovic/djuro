# Tests for jarvis.engines.definitions.load_engine_definitions

import pytest
from pathlib import Path

from jarvis.engines.definitions import (
    EngineDefinition,
    load_engine_definitions,
    EngineConfigError,
)


def _write_toml(path: Path, content: str):
    path.write_text(content)


def test_load_valid_definitions(tmp_path: Path):
    toml_path = tmp_path / "engines.toml"
    content = """
[[engine]]
id = "engine1"
provider = "openai"
engine_type = "llm"
location = "cloud"
adapter = "openai_compatible"
model = "gpt-4"
base_url = "https://api.openai.com/v1"

[[engine]]
id = "engine2"
provider = "local"
engine_type = "llm"
location = "local"
adapter = "openai_compatible"
model = "local-model"
base_url = "http://localhost:8000/v1"
secret_name = "LOCAL_KEY"
timeout_seconds = 30.0
"""
    _write_toml(toml_path, content)
    defs = load_engine_definitions(toml_path, Path())
    assert len(defs) == 2
    e1 = defs[0]
    assert isinstance(e1, EngineDefinition)
    assert e1.id == "engine1"
    assert e1.secret_name is None
    assert e1.timeout_seconds == 120.0
    e2 = defs[1]
    assert e2.secret_name == "LOCAL_KEY"
    assert e2.timeout_seconds == 30.0


def test_missing_file_raises(tmp_path: Path):
    toml_path = tmp_path / "nonexistent.toml"
    with pytest.raises(EngineConfigError):
        load_engine_definitions(toml_path, Path())


def test_no_engines_raises(tmp_path: Path):
    toml_path = tmp_path / "engines.toml"
    _write_toml(toml_path, "# empty")
    with pytest.raises(EngineConfigError) as exc:
        load_engine_definitions(toml_path, Path())
    assert "no engines" in str(exc.value).lower()


def test_duplicate_ids_error(tmp_path: Path):
    toml_path = tmp_path / "engines.toml"
    content = """
[[engine]]
id = "dup"
provider = "p"
engine_type = "llm"
location = "cloud"
adapter = "openai_compatible"
model = "m"
base_url = "url"

[[engine]]
id = "dup"
provider = "p2"
engine_type = "llm"
location = "cloud"
adapter = "openai_compatible"
model = "m2"
base_url = "url2"
"""
    _write_toml(toml_path, content)
    with pytest.raises(EngineConfigError) as exc:
        load_engine_definitions(toml_path, Path())
    assert "duplicate" in str(exc.value).lower()


def test_unknown_key_error(tmp_path: Path):
    toml_path = tmp_path / "engines.toml"
    content = """
[[engine]]
id = "e1"
provider = "p"
engine_type = "llm"
location = "cloud"
adapter = "openai_compatible"
model = "m"
base_url = "url"
extra = "bad"
"""
    _write_toml(toml_path, content)
    with pytest.raises(EngineConfigError) as exc:
        load_engine_definitions(toml_path, Path())
    assert "unknown" in str(exc.value).lower()


def test_invalid_engine_type(tmp_path: Path):
    toml_path = tmp_path / "engines.toml"
    content = """
[[engine]]
id = "e1"
provider = "p"
engine_type = "not_llm"
location = "cloud"
adapter = "openai_compatible"
model = "m"
base_url = "url"
"""
    _write_toml(toml_path, content)
    with pytest.raises(EngineConfigError) as exc:
        load_engine_definitions(toml_path, Path())
    assert "engine_type" in str(exc.value).lower()


def test_invalid_location(tmp_path: Path):
    toml_path = tmp_path / "engines.toml"
    content = """
[[engine]]
id = "e1"
provider = "p"
engine_type = "llm"
location = "faraway"
adapter = "openai_compatible"
model = "m"
base_url = "url"
"""
    _write_toml(toml_path, content)
    with pytest.raises(EngineConfigError) as exc:
        load_engine_definitions(toml_path, Path())
    assert "location" in str(exc.value).lower()
