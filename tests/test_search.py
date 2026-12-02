from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from unittest.mock import Mock
from urllib.parse import parse_qs, urlparse

import pytest
from langchain_core.documents import Document

from cademi import crossref, openalex, search
from cademi.classifier import IntentClassification
from cademi.search import SearchError, search_publications


def _intent(
    *,
    intent: str = "scientific_search",
    search_query: str | None = "pesquisas científicas sobre saudade",
    time_range_days: int | None = None,
) -> IntentClassification:
    return IntentClassification(
        intent=intent,
        topic="saudade" if intent == "scientific_search" else None,
        search_query=search_query,
        time_range_days=time_range_days,
        reason="Classificação simulada para teste.",
    )


def _openalex_record(
    *,
    title: str = "Estudo sobre saudade",
    publication_date: str | None = "2026-01-01",
    doi: str | None = "10.1234/example",
    abstract: dict[str, list[int]] | None = None,
    authorships: list[dict] | None = None,
) -> dict:
    record = {
        "display_name": title,
        "publication_date": publication_date,
        "doi": doi,
        "primary_location": {
            "landing_page_url": "https://example.org/article"
        },
        "authorships": authorships
        if authorships is not None
        else [{"author": {"display_name": "Ana Pesquisadora"}}],
        "abstract_inverted_index": abstract
        if abstract is not None
        else {"Um": [0], "resumo": [1]},
    }
    return record


def _crossref_record(
    *,
    title: str = "Pesquisa sobre saudade",
    publication_parts: list[int] | None = None,
    doi: str | None = "10.1234/other",
    abstract: str | None = "<jats:p>Resumo &amp; detalhes.</jats:p>",
) -> dict:
    record = {
        "title": [title],
        "author": [{"given": "João", "family": "Silva"}],
        "published-online": {
            "date-parts": [publication_parts or [2026, 1, 2]]
        },
        "URL": "https://example.org/crossref-article",
        "abstract": abstract,
    }
    if doi is not None:
        record["DOI"] = doi
    return record


def _mock_sources(monkeypatch, openalex_results=None, crossref_results=None):
    openalex_search = Mock(
        return_value=[] if openalex_results is None else openalex_results
    )
    crossref_search = Mock(
        return_value=[] if crossref_results is None else crossref_results
    )
    monkeypatch.setattr(search, "search_openalex", openalex_search)
    monkeypatch.setattr(search, "search_crossref", crossref_search)
    return openalex_search, crossref_search


def test_search_uses_both_sources_and_normalizes_documents(monkeypatch) -> None:
    recent_date = datetime.now(timezone.utc).date() - timedelta(days=2)
    openalex_search, crossref_search = _mock_sources(
        monkeypatch,
        [_openalex_record(publication_date=recent_date.isoformat())],
        [
            _crossref_record(
                publication_parts=[
                    recent_date.year,
                    recent_date.month,
                    recent_date.day,
                ]
            )
        ],
    )

    results = search_publications(_intent(time_range_days=7))

    assert len(results) == 2
    assert all(isinstance(result, Document) for result in results)
    assert results[0].metadata == {
        "title": "Estudo sobre saudade",
        "authors": ["Ana Pesquisadora"],
        "publication_date": recent_date.isoformat(),
        "doi": "10.1234/example",
        "url": "https://example.org/article",
        "source": ["OpenAlex"],
        "abstract": "Um resumo",
    }
    assert results[1].metadata["source"] == ["Crossref"]
    assert results[1].metadata["abstract"] == "Resumo & detalhes."
    assert openalex_search.call_args.args[0] == "pesquisas científicas sobre saudade"
    assert crossref_search.call_args.args[0] == "pesquisas científicas sobre saudade"


def test_search_returns_empty_when_sources_have_no_results(monkeypatch) -> None:
    _mock_sources(monkeypatch)

    assert search_publications(_intent()) == []


def test_search_excludes_publication_outside_requested_period(monkeypatch) -> None:
    old_date = (date.today() - timedelta(days=30)).isoformat()
    _mock_sources(monkeypatch, [_openalex_record(publication_date=old_date)], [])

    assert search_publications(_intent(time_range_days=7)) == []


def test_search_excludes_publication_without_date_when_period_is_set(
    monkeypatch,
) -> None:
    _mock_sources(
        monkeypatch,
        [_openalex_record(publication_date=None)],
        [],
    )

    assert search_publications(_intent(time_range_days=7)) == []


def test_publication_without_doi_is_preserved_and_deduplicated_by_title(
    monkeypatch,
) -> None:
    _mock_sources(
        monkeypatch,
        [_openalex_record(title="Impacto da saudade", doi=None)],
        [
            _crossref_record(
                title="IMPACTO DA SAUDADE!",
                publication_parts=[2026, 1, 2],
                doi=None,
                abstract=None,
            )
        ],
    )

    results = search_publications(_intent())

    assert len(results) == 1
    assert results[0].metadata["doi"] is None
    assert results[0].metadata["source"] == ["OpenAlex", "Crossref"]
    assert results[0].metadata["authors"] == ["Ana Pesquisadora"]


def test_missing_authors_doi_and_abstract_are_not_invented(
    monkeypatch,
) -> None:
    _mock_sources(
        monkeypatch,
        [
            _openalex_record(
                doi=None,
                abstract={},
                authorships=[],
            )
        ],
        [],
    )

    results = search_publications(_intent())

    assert len(results) == 1
    assert results[0].page_content == "Estudo sobre saudade"
    assert results[0].metadata["authors"] == []
    assert results[0].metadata["doi"] is None
    assert results[0].metadata["abstract"] is None


def test_crossref_indexed_date_is_not_used_as_publication_date(
    monkeypatch,
) -> None:
    record = _crossref_record()
    record.pop("published-online")
    record["indexed"] = {"date-parts": [[date.today().year, 1, 1]]}
    record["deposited"] = {"date-parts": [[date.today().year, 1, 1]]}
    _mock_sources(monkeypatch, [], [record])

    results = search_publications(_intent())

    assert len(results) == 1
    assert results[0].metadata["publication_date"] is None


def test_search_deduplicates_by_doi_and_merges_available_metadata(
    monkeypatch,
) -> None:
    _mock_sources(
        monkeypatch,
        [_openalex_record(abstract={})],
        [
            _crossref_record(
                title="Estudo sobre saudade",
                publication_parts=[2026, 1, 2],
                doi="https://doi.org/10.1234/EXAMPLE",
            )
        ],
    )

    results = search_publications(_intent())

    assert len(results) == 1
    assert results[0].metadata["doi"] == "10.1234/example"
    assert results[0].metadata["source"] == ["OpenAlex", "Crossref"]
    assert results[0].metadata["abstract"] == "Resumo & detalhes."
    assert results[0].page_content == "Resumo & detalhes."


def test_openalex_failure_uses_crossref_results(monkeypatch) -> None:
    openalex_search, _ = _mock_sources(
        monkeypatch, [], [_crossref_record()]
    )
    openalex_search.side_effect = TimeoutError("OpenAlex timeout")

    with pytest.warns(RuntimeWarning, match="OpenAlex indisponível"):
        results = search_publications(_intent())

    assert len(results) == 1
    assert results[0].metadata["source"] == ["Crossref"]


def test_crossref_failure_uses_openalex_results(monkeypatch) -> None:
    _, crossref_search = _mock_sources(
        monkeypatch, [_openalex_record()], []
    )
    crossref_search.side_effect = TimeoutError("Crossref timeout")

    with pytest.warns(RuntimeWarning, match="Crossref indisponível"):
        results = search_publications(_intent())

    assert len(results) == 1
    assert results[0].metadata["source"] == ["OpenAlex"]


def test_search_raises_when_both_sources_fail(monkeypatch) -> None:
    openalex_search, crossref_search = _mock_sources(monkeypatch)
    openalex_search.side_effect = TimeoutError
    crossref_search.side_effect = ConnectionError

    with pytest.raises(SearchError, match="OpenAlex.*Crossref"):
        search_publications(_intent())


def test_out_of_scope_intent_does_not_query_sources(monkeypatch) -> None:
    openalex_search, crossref_search = _mock_sources(monkeypatch)

    assert search_publications(
        _intent(intent="out_of_scope", search_query=None)
    ) == []
    openalex_search.assert_not_called()
    crossref_search.assert_not_called()


def test_openalex_client_encodes_query_and_date_filter(monkeypatch) -> None:
    response = BytesIO(b'{"results": [{"display_name": "Study"}]}')
    urlopen = Mock(return_value=response)
    monkeypatch.setattr(openalex, "urlopen", urlopen)

    results = openalex.search_openalex(
        "pesquisas sobre saudade",
        date(2026, 1, 1),
        date(2026, 1, 8),
    )

    params = parse_qs(urlparse(urlopen.call_args.args[0].full_url).query)
    assert params["search"] == ["pesquisas sobre saudade"]
    assert params["filter"] == [
        "from_publication_date:2026-01-01,to_publication_date:2026-01-08"
    ]
    assert results == [{"display_name": "Study"}]


def test_crossref_client_encodes_query_and_date_filter(monkeypatch) -> None:
    response = BytesIO(b'{"message": {"items": [{"title": ["Study"]}]}}')
    urlopen = Mock(return_value=response)
    monkeypatch.setattr(crossref, "urlopen", urlopen)

    results = crossref.search_crossref(
        "pesquisas sobre saudade",
        date(2026, 1, 1),
        date(2026, 1, 8),
    )

    params = parse_qs(urlparse(urlopen.call_args.args[0].full_url).query)
    assert params["query.bibliographic"] == ["pesquisas sobre saudade"]
    assert params["filter"] == [
        "from-pub-date:2026-01-01,until-pub-date:2026-01-08"
    ]
    assert results == [{"title": ["Study"]}]
