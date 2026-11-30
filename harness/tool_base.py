from __future__ import annotations

import os
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Literal
from urllib.parse import parse_qsl, urlencode, urlparse

from .http_client import request_json
from .models import Case, Hit, SearchResult

RequestBuilder = Callable[[Case], tuple[str, str, dict[str, str], dict[str, Any] | None, dict[str, Any] | None, int]]
Parser = Callable[[Any], list[Hit]]


def require_env(*names: str) -> tuple[str, ...]:
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        raise RuntimeError(f"missing credentials: {', '.join(missing)}")
    return tuple(os.environ[name] for name in names)


def hit(url: Any, title: Any = "", snippet: Any = "", **metadata: Any) -> Hit | None:
    clean_url = str(url or "").strip()
    if not clean_url:
        return None
    return Hit(
        url=clean_url,
        title=str(title or "").strip(),
        # Whitespace runs (newlines included) collapse to one space; the text is otherwise kept whole.
        snippet=re.sub(r"\s+", " ", str(snippet or "")).strip(),
        metadata=metadata,
    )


# Query parameters can identify the article (?id=101 vs ?id=202), so they are kept when deduping
# hits; only tracking parameters are ignored. Matches judge/metrics.py source matching.
TRACKING_QUERY_PARAMS = {
    "ref", "source", "fbclid", "gclid", "msclkid", "mc_cid", "mc_eid", "_ga", "_gl",
}


def _dedupe_key(url: str) -> str:
    parsed = urlparse((url or "").strip())
    pairs = sorted(
        (key.lower(), value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=False)
        if not key.lower().startswith("utm_") and key.lower() not in TRACKING_QUERY_PARAMS
    )
    query = urlencode(pairs)
    base = f"{parsed.netloc.lower().removeprefix('www.')}{parsed.path.rstrip('/')}"
    return f"{base}?{query}" if query else base


def dedupe(rows: list[Hit], limit: int = 10) -> list[Hit]:
    seen: set[str] = set()
    output: list[Hit] = []
    for row in rows:
        key = _dedupe_key(row.url)
        if not key or key in seen:
            continue
        seen.add(key)
        output.append(row)
        if len(output) == limit:
            break
    return output


class ProviderAdapter(ABC):
    name: str
    surface: Literal["web-search", "news-index", "agent", "baseline"]
    docs_url: str
    required_env: tuple[str, ...]

    def __init__(self, name: str) -> None:
        self.name = name

    def validate_credentials(self) -> None:
        require_env(*self.required_env)

    @abstractmethod
    def search(self, case: Case) -> SearchResult:
        raise NotImplementedError


@dataclass
class WebAdapter(ProviderAdapter):
    name: str
    docs_url: str
    required_env: tuple[str, ...]
    build: RequestBuilder
    parse: Parser
    surface: str = "web-search"

    def search(self, case: Case) -> SearchResult:
        self.validate_credentials()
        method, url, headers, body, params, timeout = self.build(case)
        audit = request_json(method, url, headers=headers, body=body, params=params, timeout=timeout)
        hits = dedupe(self.parse(audit.response), 10) if audit.ok else []
        return SearchResult(endpoint=self.name, surface="web-search", hits=hits, audit=audit)
