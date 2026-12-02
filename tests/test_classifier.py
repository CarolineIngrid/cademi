from unittest.mock import Mock

import pytest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import ValidationError

from cademi import config
from cademi.classifier import (
    CLASSIFICATION_INSTRUCTIONS,
    IntentClassification,
    IntentClassificationError,
    IntentClassifier,
)


def _mock_classifier(monkeypatch, response):
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    model = Mock(spec=BaseChatModel)
    structured_model = Mock()
    structured_model.invoke.return_value = response
    model.with_structured_output.return_value = structured_model
    return IntentClassifier(model), model, structured_model


def _scientific_result(**updates) -> IntentClassification:
    values = {
        "intent": "scientific_search",
        "topic": "ansiedade",
        "search_query": "pesquisas científicas sobre ansiedade",
        "time_range_days": None,
        "reason": "O usuário busca estudos sobre o tema.",
    }
    values.update(updates)
    return IntentClassification(**values)


def test_classifies_scientific_research_request(monkeypatch) -> None:
    expected = _scientific_result()
    classifier, model, structured_model = _mock_classifier(monkeypatch, expected)

    result = classifier.classify("Pesquisas científicas sobre ansiedade")

    assert result == expected
    model.with_structured_output.assert_called_once_with(IntentClassification)
    structured_model.invoke.assert_called_once()


def test_classifies_out_of_scope_question(monkeypatch) -> None:
    expected = IntentClassification(
        intent="out_of_scope",
        reason="A pergunta não solicita pesquisa científica.",
    )
    classifier, _, _ = _mock_classifier(monkeypatch, expected)

    result = classifier.classify("Você gosta de música?")

    assert result.intent == "out_of_scope"
    assert result.topic is None
    assert result.search_query is None


def test_last_news_phrase_is_treated_as_scientific_search(
    monkeypatch,
) -> None:
    expected = _scientific_result(
        topic="saudade",
        search_query="pesquisas científicas recentes sobre saudade",
    )
    classifier, _, structured_model = _mock_classifier(monkeypatch, expected)

    result = classifier.classify("últimas notícias sobre saudade")

    assert result.intent == "scientific_search"
    assert result.time_range_days == 7
    messages = structured_model.invoke.call_args.args[0]
    assert isinstance(messages[0], SystemMessage)
    assert "não por notícias jornalísticas" in messages[0].content
    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == "últimas notícias sobre saudade"


def test_recent_research_without_period_defaults_to_seven_days(
    monkeypatch,
) -> None:
    classifier, _, _ = _mock_classifier(
        monkeypatch, _scientific_result(time_range_days=30)
    )

    result = classifier.classify("Pesquisas recentes sobre ansiedade")

    assert result.time_range_days == 7


def test_explicit_period_is_not_replaced_by_default(monkeypatch) -> None:
    expected = _scientific_result(time_range_days=30)
    classifier, _, _ = _mock_classifier(monkeypatch, expected)

    result = classifier.classify(
        "Pesquisas recentes sobre ansiedade nos últimos 30 dias"
    )

    assert result.time_range_days == 30


def test_classifier_uses_configured_gemini_model(monkeypatch) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    model = Mock(spec=BaseChatModel)
    model.with_structured_output.return_value.invoke.return_value = (
        _scientific_result()
    )
    model_factory = Mock(return_value=model)
    monkeypatch.setattr(
        "cademi.classifier.ChatGoogleGenerativeAI", model_factory
    )

    IntentClassifier().classify("Pesquisas científicas sobre ansiedade")

    model_factory.assert_called_once_with(
        model="test-model",
        google_api_key="test-gemini-key",
        temperature=0,
    )


def test_response_uses_and_enforces_pydantic_schema() -> None:
    valid_response = _scientific_result()

    assert isinstance(valid_response, IntentClassification)
    with pytest.raises(ValidationError):
        IntentClassification(
            intent="not-an-intent",
            reason="Resposta inválida.",
        )


def test_missing_gemini_key_raises_clear_configuration_error(
    monkeypatch,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda: False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    with pytest.raises(config.ConfigurationError, match="GEMINI_API_KEY"):
        IntentClassifier().classify("Pesquisas científicas sobre ansiedade")


def test_model_failure_raises_classification_error(monkeypatch) -> None:
    classifier, _, structured_model = _mock_classifier(
        monkeypatch, _scientific_result()
    )
    structured_model.invoke.side_effect = RuntimeError("model failure")

    with pytest.raises(
        IntentClassificationError, match="RuntimeError.*model failure"
    ):
        classifier.classify("Pesquisas científicas sobre ansiedade")
