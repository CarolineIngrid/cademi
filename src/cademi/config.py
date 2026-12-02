from dataclasses import dataclass

from dotenv import load_dotenv
import os


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str | None
    openai_api_key: str | None


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN") or None,
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
    )
