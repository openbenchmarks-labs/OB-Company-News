from __future__ import annotations

import os
from typing import Any

from harness.adapters.parallel import plan_queries
from harness.models import Case, Hit, SearchResult
from harness.tool_base import WebAdapter, hit

_MAX_PURPOSE_CHARS = 2000


def _parse(payload: Any) -> list[Hit]:
    return [
        item
        for row in (payload or {}).get("results") or []
        if (item := hit(row.get("url"), row.get("title"), row.get("snippet") or row.get("description")))
    ]


class TinyFishAdapter(WebAdapter):
    def search(self, case: Case) -> SearchResult:
        result = super().search(case)
        plan, _ = plan_queries(case.question)
        result.audit.request["query_plan"] = plan
        return result


def _build(case: Case):
    plan, _ = plan_queries(case.question)
    purpose = ((plan.get("objective") or "").strip() or case.question)[:_MAX_PURPOSE_CHARS]
    params: dict[str, Any] = {"query": case.question}
    if purpose:
        params["purpose"] = purpose
    return (
        "GET",
        "https://api.search.tinyfish.ai",
        {"X-API-Key": os.environ["TINYFISH_API_KEY"], "Accept": "application/json"},
        None,
        params,
        30,
    )


def setup(name: str) -> WebAdapter:
    return TinyFishAdapter(name, "https://docs.tinyfish.ai", ("TINYFISH_API_KEY",), _build, _parse)
