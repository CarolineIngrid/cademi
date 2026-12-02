import json
from datetime import date
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen


_API_URL = "https://api.openalex.org/works"
_RESULT_LIMIT = 25


def search_openalex(
    search_query: str,
    start_date: date | None,
    end_date: date,
) -> list[dict[str, Any]]:
    params: dict[str, str | int] = {
        "search": search_query,
        "per-page": _RESULT_LIMIT,
    }
    if start_date is not None:
        params["filter"] = (
            f"from_publication_date:{start_date.isoformat()},"
            f"to_publication_date:{end_date.isoformat()}"
        )

    request = Request(f"{_API_URL}?{urlencode(params)}")
    with urlopen(request, timeout=15) as response:
        payload = json.load(response)

    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list):
        raise ValueError("Resposta inválida recebida do OpenAlex.")
    return [result for result in results if isinstance(result, dict)]
