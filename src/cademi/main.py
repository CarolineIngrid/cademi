from telegram.ext import Application, CommandHandler, MessageHandler, filters

from cademi.config import load_settings
from cademi.handlers import handle_start, handle_text_message


def create_application() -> Application:
    settings = load_settings()
    application = Application.builder().token(settings.telegram_bot_token).build()
    application.add_handler(CommandHandler("start", handle_start))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message)
    )
    return application


def main() -> None:
    create_application().run_polling()


if __name__ == "__main__":
    main()
