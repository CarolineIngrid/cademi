from dataclasses import dataclass

from dotenv import load_dotenv
import os


DEFAULT_GEMINI_MODEL = "gemini-3.1-flash-lite"


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    openai_api_key: str | None


@dataclass(frozen=True)
class GeminiSettings:
    api_key: str
    model: str


class ConfigurationError(ValueError):
    """Raised when required application configuration is missing."""


def load_settings() -> Settings:
    load_dotenv()
    telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not telegram_bot_token:
        raise ConfigurationError(
            "A variável de ambiente TELEGRAM_BOT_TOKEN é obrigatória."
        )

    return Settings(
        telegram_bot_token=telegram_bot_token,
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
    )


def load_gemini_settings() -> GeminiSettings:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ConfigurationError(
            "A variável de ambiente GEMINI_API_KEY é obrigatória para "
            "classificar mensagens."
        )

    return GeminiSettings(
        api_key=api_key,
        model=os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL,
    )
