from __future__ import annotations

import os
from typing import Any

from harness.models import Case, Hit
from harness.tool_base import WebAdapter, hit

DOCS_URL = "https://serpwiz.com/docs/google-search"
# Top stories carry a title and URL but no snippet; the news setup puts up to this many ahead of the organic results.
MAX_STORIES = 5


def _organic(payload: Any) -> list[Hit]:
    rows = (payload or {}).get("results") or []
    return [item for row in rows if (item := hit(row.get("url"), row.get("title"), row.get("description")))]


def _stories(payload: Any) -> list[Hit]:
    rows = ((payload or {}).get("top_stories") or [])[:MAX_STORIES]
    output: list[Hit] = []
    for row in rows:
        meta = " · ".join(str(v) for v in (row.get("source"), row.get("time_ago")) if v)
        item = hit(row.get("url"), row.get("title"), meta or row.get("title"))
        if item:
            output.append(item)
    return output


def _news_parse(payload: Any) -> list[Hit]:
    return _stories(payload) + _organic(payload)


def _build(case: Case):
    return (
        "GET", "https://api.serpwiz.com/v1/google/search",
        {"X-API-Key": os.environ["SERPWIZ_API_KEY"], "Accept": "application/json"},
        None, {"q": case.question}, 45,
    )


VARIANTS = {"web": _organic, "news": _news_parse}


def setup(name: str, *, variant: str = "web") -> WebAdapter:
    return WebAdapter(name, DOCS_URL, ("SERPWIZ_API_KEY",), _build, VARIANTS[variant])
