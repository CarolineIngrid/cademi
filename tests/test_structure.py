import os

from cademi import __version__
from cademi.config import load_settings
from cademi.main import main


def test_package_imports() -> None:
    assert __version__ == "0.1.0"


def test_settings_read_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    settings = load_settings()

    assert settings.telegram_bot_token == "test-token"
    assert settings.openai_api_key == "test-key"


def test_main_runs(capsys) -> None:
    main()

    assert "Cademi iniciado." in capsys.readouterr().out
