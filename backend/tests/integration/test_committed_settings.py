import pathlib

from jarvis.settings import load_settings


def test_committed_settings_values():
    # Resolve the path to the committed settings.toml three levels up from this file
    settings_path = pathlib.Path(__file__).resolve().parents[2] / "settings.toml"
    settings = load_settings(settings_path)
    assert settings.app_name == "jarvis"
    assert settings.log_level == "INFO"
    assert settings.cors_origins == [
        "http://tauri.localhost",
        "tauri://localhost",
        "http://localhost:1430",
        "http://127.0.0.1:1430",
    ]
    assert settings.engines_file == "engines.toml"
    assert settings.env_file == ".env"
