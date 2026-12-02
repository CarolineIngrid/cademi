import json
from datetime import date
from typing import Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen


_API_URL = "https://api.crossref.org/works"
_RESULT_LIMIT = 25


def search_crossref(
    search_query: str,
    start_date: date | None,
    end_date: date,
) -> list[dict[str, Any]]:
    params: dict[str, str | int] = {
        "query.bibliographic": search_query,
        "rows": _RESULT_LIMIT,
    }
    if start_date is not None:
        params["filter"] = (
            f"from-pub-date:{start_date.isoformat()},"
            f"until-pub-date:{end_date.isoformat()}"
        )

    request = Request(
        f"{_API_URL}?{urlencode(params)}",
        headers={"User-Agent": "Cademi/0.1.0"},
    )
    with urlopen(request, timeout=15) as response:
        payload = json.load(response)

    message = payload.get("message") if isinstance(payload, dict) else None
    items = message.get("items") if isinstance(message, dict) else None
    if not isinstance(items, list):
        raise ValueError("Resposta inválida recebida do Crossref.")
    return [item for item in items if isinstance(item, dict)]
