from dataclasses import dataclass

from dotenv import load_dotenv
import os


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    openai_api_key: str | None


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
