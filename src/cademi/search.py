import html
import re
import unicodedata
import warnings
from datetime import date, datetime, timedelta, timezone
from typing import Any

from langchain_core.documents import Document

from cademi.classifier import IntentClassification
from cademi.crossref import search_crossref
from cademi.openalex import search_openalex


class SearchError(RuntimeError):
    """Raised when all scientific publication sources are unavailable."""


def search_publications(
    classification: IntentClassification,
) -> list[Document]:
    if classification.intent != "scientific_search" or not classification.search_query:
        return []

    today = datetime.now(timezone.utc).date()
    start_date = (
        today - timedelta(days=classification.time_range_days)
        if classification.time_range_days is not None
        else None
    )

    records: list[dict[str, Any]] = []
    failures: list[tuple[str, str]] = []
    for source, search in (
        ("OpenAlex", search_openalex),
        ("Crossref", search_crossref),
    ):
        try:
            results = search(classification.search_query, start_date, today)
        except Exception as error:
            failures.append((source, type(error).__name__))
            continue
        records.extend(
            _normalize_record(record, source)
            for record in results
        )

    if len(failures) == 2:
        details = ", ".join(f"{source} ({error_type})" for source, error_type in failures)
        raise SearchError(f"As fontes científicas estão indisponíveis: {details}.")
    if failures:
        source, error_type = failures[0]
        warnings.warn(
            f"{source} indisponível ({error_type}); usando os resultados "
            "da outra fonte.",
            RuntimeWarning,
            stacklevel=2,
        )

    documents: list[Document] = []
    for record in records:
        if start_date is not None and not _is_within_period(
            record["publication_date"], start_date, today
        ):
            continue

        page_content = record["abstract"] or record["title"]
        if not page_content:
            continue

        documents.append(
            Document(
                page_content=page_content,
                metadata={
                    "title": record["title"],
                    "authors": record["authors"],
                    "publication_date": record["publication_date"],
                    "doi": record["doi"],
                    "url": record["url"],
                    "source": [record["source"]],
                    "abstract": record["abstract"],
                },
            )
        )

    return _deduplicate_documents(documents)


def _normalize_record(
    record: dict[str, Any], source: str
) -> dict[str, Any]:
    if source == "OpenAlex":
        publication = _normalize_openalex_record(record)
    else:
        publication = _normalize_crossref_record(record)

    publication["source"] = source
    return publication


def _normalize_openalex_record(record: dict[str, Any]) -> dict[str, Any]:
    location = record.get("primary_location")
    location = location if isinstance(location, dict) else {}
    authorships = record.get("authorships")
    authors = []
    if isinstance(authorships, list):
        for authorship in authorships:
            if not isinstance(authorship, dict):
                continue
            author = authorship.get("author")
            name = _text(author.get("display_name")) if isinstance(author, dict) else None
            if name:
                authors.append(name)

    return {
        "title": _text(record.get("display_name")),
        "authors": authors,
        "publication_date": _text(record.get("publication_date")),
        "doi": _normalize_doi(record.get("doi")),
        "url": _text(location.get("landing_page_url")),
        "abstract": _decode_openalex_abstract(
            record.get("abstract_inverted_index")
        ),
    }


def _normalize_crossref_record(record: dict[str, Any]) -> dict[str, Any]:
    titles = record.get("title")
    title = _text(titles[0]) if isinstance(titles, list) and titles else None

    authors = []
    raw_authors = record.get("author")
    if isinstance(raw_authors, list):
        for author in raw_authors:
            if not isinstance(author, dict):
                continue
            name = _text(author.get("name"))
            if not name:
                name = " ".join(
                    part
                    for part in (
                        _text(author.get("given")),
                        _text(author.get("family")),
                    )
                    if part
                )
            if name:
                authors.append(name)

    return {
        "title": title,
        "authors": authors,
        "publication_date": _crossref_publication_date(record),
        "doi": _normalize_doi(record.get("DOI")),
        "url": _text(record.get("URL")),
        "abstract": _clean_crossref_abstract(record.get("abstract")),
    }


def _crossref_publication_date(record: dict[str, Any]) -> str | None:
    for field in ("published-online", "published-print", "issued"):
        date_container = record.get(field)
        if not isinstance(date_container, dict):
            continue
        date_parts = date_container.get("date-parts")
        if not isinstance(date_parts, list) or not date_parts:
            continue
        parts = date_parts[0]
        if not isinstance(parts, list) or not parts:
            continue
        if any(not isinstance(part, int) or isinstance(part, bool) for part in parts):
            continue

        year = parts[0]
        if len(parts) >= 3:
            try:
                return date(year, parts[1], parts[2]).isoformat()
            except ValueError:
                continue
        if len(parts) == 2 and 1 <= parts[1] <= 12:
            return f"{year:04d}-{parts[1]:02d}"
        if len(parts) == 1 and year > 0:
            return f"{year:04d}"
    return None


def _decode_openalex_abstract(value: Any) -> str | None:
    if not isinstance(value, dict):
        return None
    words: dict[int, str] = {}
    for word, positions in value.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        for position in positions:
            if isinstance(position, int) and not isinstance(position, bool):
                words[position] = word
    if not words:
        return None
    return " ".join(words[position] for position in sorted(words)) or None


def _clean_crossref_abstract(value: Any) -> str | None:
    abstract = _text(value)
    if abstract is None:
        return None
    cleaned = html.unescape(re.sub(r"<[^>]*>", " ", abstract))
    return re.sub(r"\s+", " ", cleaned).strip() or None


def _text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip()
    return normalized or None


def _normalize_doi(value: Any) -> str | None:
    doi = _text(value)
    if doi is None:
        return None
    doi = re.sub(r"^(?:https?://)?(?:dx\.)?doi\.org/", "", doi, flags=re.I)
    doi = re.sub(r"^doi:\s*", "", doi, flags=re.I)
    return doi.strip().rstrip("/") or None


def _is_within_period(
    publication_date: str | None,
    start_date: date,
    end_date: date,
) -> bool:
    if publication_date is None:
        return False
    try:
        parsed_date = date.fromisoformat(publication_date)
    except ValueError:
        return False
    return start_date <= parsed_date <= end_date


def _deduplicate_documents(documents: list[Document]) -> list[Document]:
    result: list[Document] = []
    indexes: dict[tuple[str, str], int] = {}

    for document in documents:
        key = _document_key(document)
        if key is None or key not in indexes:
            if key is not None:
                indexes[key] = len(result)
            result.append(document)
            continue

        index = indexes[key]
        existing = result[index]
        metadata = dict(existing.metadata)
        for field in ("title", "authors", "publication_date", "doi", "url", "abstract"):
            if not metadata.get(field) and document.metadata.get(field):
                metadata[field] = document.metadata[field]
        metadata["source"] = list(
            dict.fromkeys(metadata["source"] + document.metadata["source"])
        )
        result[index] = Document(
            page_content=metadata["abstract"] or metadata["title"] or "",
            metadata=metadata,
        )

    return result


def _document_key(document: Document) -> tuple[str, str] | None:
    doi = _normalize_doi(document.metadata.get("doi"))
    if doi:
        return "doi", doi.casefold()

    title = document.metadata.get("title")
    if not isinstance(title, str) or not title.strip():
        return None
    normalized = unicodedata.normalize("NFKD", title.casefold())
    normalized = "".join(character for character in normalized if character.isalnum())
    return ("title", normalized) if normalized else None
