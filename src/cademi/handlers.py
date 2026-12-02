from telegram import Update
from telegram.ext import ContextTypes


def build_welcome_message() -> str:
    return (
        "Olá! Sou o Cademi, seu assistente de pesquisa científica. "
        "Posso ajudar você a encontrar artigos, estudos e publicações "
        "científicas. O que gostaria de pesquisar?"
    )


async def handle_start(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    if update.message is not None:
        await update.message.reply_text(build_welcome_message())


async def handle_text_message(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    if update.message is not None:
        await update.message.reply_text(
            "Recebi sua mensagem! Em breve vou ajudar você a encontrar "
            "pesquisas científicas sobre esse assunto."
        )
