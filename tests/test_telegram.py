import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from cademi import config
from cademi.config import ConfigurationError, load_settings
from cademi.handlers import (
    build_welcome_message,
    handle_start,
    handle_text_message,
)


def test_build_welcome_message() -> None:
    assert build_welcome_message() == (
        "Olá! Sou o Cademi, seu assistente de pesquisa científica. "
        "Posso ajudar você a encontrar artigos, estudos e publicações "
        "científicas. O que gostaria de pesquisar?"
    )


def test_start_handler_replies_with_welcome_message() -> None:
    message = SimpleNamespace(reply_text=AsyncMock())
    update = SimpleNamespace(message=message)

    asyncio.run(handle_start(update, SimpleNamespace()))

    message.reply_text.assert_awaited_once_with(build_welcome_message())


def test_text_handler_replies_with_temporary_response() -> None:
    message = SimpleNamespace(reply_text=AsyncMock())
    update = SimpleNamespace(message=message)

    asyncio.run(handle_text_message(update, SimpleNamespace()))

    message.reply_text.assert_awaited_once_with(
        "Recebi sua mensagem! Em breve vou ajudar você a encontrar "
        "pesquisas científicas sobre esse assunto."
    )


def test_missing_telegram_token_raises_configuration_error(monkeypatch) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)

    with pytest.raises(ConfigurationError, match="TELEGRAM_BOT_TOKEN"):
        load_settings()
