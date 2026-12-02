import re
import unicodedata
from typing import Literal
from urllib.parse import quote

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, ConfigDict, Field

from cademi.config import load_gemini_settings


CLASSIFICATION_INSTRUCTIONS = """
Classifique a mensagem do usuário em uma das intenções:
- scientific_search: o usuário quer artigos, pesquisas acadêmicas,
  estudos, publicações ou evidências científicas sobre um assunto.
- out_of_scope: qualquer pedido sem relação com pesquisas científicas.

Neste assistente, expressões como "últimas notícias sobre saudade" devem
ser interpretadas como busca por pesquisas e publicações científicas
recentes sobre saudade, não por notícias jornalísticas.

Para scientific_search, extraia o assunto principal em topic e formule
search_query sem acrescentar fatos não mencionados. Informe
time_range_days somente quando houver período explícito ou quando o
usuário pedir pesquisas recentes sem especificar período; nesse caso,
use 7. Para out_of_scope, topic e search_query devem ser nulos e
time_range_days deve ser nulo. Escreva reason em português.
""".strip()


class IntentClassification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intent: Literal["scientific_search", "out_of_scope"]
    topic: str | None = None
    search_query: str | None = None
    time_range_days: int | None = Field(default=None, gt=0)
    reason: str = Field(min_length=1)


class IntentClassificationError(RuntimeError):
    """Raised when the model cannot return a valid intent classification."""


class IntentClassifier:
    def __init__(self, model: BaseChatModel | None = None) -> None:
        self._model = model

    def classify(self, message: str) -> IntentClassification:
        settings = load_gemini_settings()

        try:
            model = self._model
            if model is None:
                model = ChatGoogleGenerativeAI(
                    model=settings.model,
                    google_api_key=settings.api_key,
                    temperature=0,
                )

            response = model.with_structured_output(
                IntentClassification
            ).invoke(
                [
                    SystemMessage(content=CLASSIFICATION_INSTRUCTIONS),
                    HumanMessage(content=message),
                ]
            )
            classification = IntentClassification.model_validate(response)
        except Exception as exc:
            detail = str(exc)
            for secret in (settings.api_key, quote(settings.api_key, safe="")):
                detail = detail.replace(secret, "[REDACTED]")
            raise IntentClassificationError(
                f"Não foi possível classificar com o Gemini "
                f"({type(exc).__name__}): {detail}"
            ) from None

        if (
            classification.intent == "scientific_search"
            and _requests_recent_research_without_period(message)
        ):
            classification = classification.model_copy(
                update={"time_range_days": 7}
            )

        return classification


def _requests_recent_research_without_period(message: str) -> bool:
    normalized = unicodedata.normalize("NFKD", message.casefold())
    normalized = "".join(
        character
        for character in normalized
        if not unicodedata.combining(character)
    )
    has_explicit_duration = re.search(
        r"\b(?:\d+|um|uma|dois|duas|tres|quatro|cinco|seis|sete|oito|"
        r"nove|dez|quinze|trinta)\s+(?:dias?|semanas?|mes(?:es)?|anos?)\b",
        normalized,
    )
    has_explicit_date = re.search(
        r"\b(?:desde|a partir de)\s+\d{4}\b|\bentre\s+\d{4}\s+(?:e|a)\s+\d{4}\b",
        normalized,
    )
    has_relative_period = re.search(
        r"\b(?:ultim[oa]s?|passad[oa]s?)\s+"
        r"(?:dias?|semanas?|mes(?:es)?|anos?)\b",
        normalized,
    )
    if has_explicit_duration or has_explicit_date or has_relative_period:
        return False

    return any(
        term in normalized
        for term in ("recent", "ultim", "nova pesquisa", "novas pesquisa")
    )
