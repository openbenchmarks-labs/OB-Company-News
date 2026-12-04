from __future__ import annotations

import os
from typing import Any

from harness.models import Case, Hit
from harness.tool_base import WebAdapter, hit


def _parse(payload: Any) -> list[Hit]:
    # A result has no url when Google linked it only through a redirect whose destination is not known.
    return [item for row in (payload or {}).get("results") or [] if isinstance(row, dict)
            if (item := hit(row.get("url"), row.get("title"), row.get("snippet")))]


def _build(case: Case):
    # No searchCount: one Google results page, about eight to ten results, billed as one search.
    return (
        "POST", "https://request.usestring.ai/v1/search",
        {"Authorization": f"Bearer {os.environ['STRING_API_KEY']}", "Content-Type": "application/json"},
        {"query": case.question, "engine": "google"},
        None, 45,
    )


def setup(name: str) -> WebAdapter:
    return WebAdapter(name, "https://docs.usestring.ai/api-reference/search", ("STRING_API_KEY",), _build, _parse)
