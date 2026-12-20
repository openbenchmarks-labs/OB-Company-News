from unittest.mock import patch

from harness.adapters import parallel
from harness.models import Case, HttpAudit
from harness.registry import DEFAULT_ENDPOINTS, all_adapters


def test_tinyfish_sends_shared_query_plan_objective_as_purpose():
    parallel._CACHE.clear()
    plan = {
        "objective": "Find the latest funding announcement and amount for Acme Corp.",
        "search_queries": ["Acme Corp funding round"],
        "model": "gpt-5.6-terra",
        "tokens": {"input_tokens": 20, "output_tokens": 12},
    }
    case = Case(id="c1", question="Did Acme Corp raise a new round recently?")
    adapter = all_adapters()["tinyfish"]

    with (
        patch.dict("os.environ", {"TINYFISH_API_KEY": "test-key"}),
        patch("harness.adapters.tinyfish.plan_queries", return_value=(plan, plan["tokens"])) as planner,
    ):
        method, url, headers, body, params, timeout = adapter.build(case)

    planner.assert_called_once_with(case.question)
    assert (method, url, body, timeout) == ("GET", "https://api.search.tinyfish.ai", None, 30)
    assert headers["X-API-Key"] == "test-key"
    assert params == {
        "query": case.question,
        "purpose": "Find the latest funding announcement and amount for Acme Corp.",
    }
    assert "tinyfish" in DEFAULT_ENDPOINTS


def test_tinyfish_search_records_query_plan_and_caps_purpose():
    long_plan = {
        "objective": "x" * 2500,
        "search_queries": ["Acme Corp news"],
        "model": "gpt-5.6-terra",
        "tokens": {"input_tokens": 15, "output_tokens": 10},
    }
    fake_audit = HttpAudit(
        method="GET",
        url="https://api.search.tinyfish.ai",
        request={"headers": {"X-API-Key": "***REDACTED***"}},
        response={"results": [{"url": "https://news.example/acme", "title": "Acme", "snippet": "Raised Series A"}]},
        ok=True,
        status_code=200,
        latency_ms=12,
        started_at="2026-12-20T00:00:00Z",
        ended_at="2026-12-20T00:00:01Z",
    )
    case = Case(id="c2", question="What happened with Acme Corp?")
    adapter = all_adapters()["tinyfish"]

    with (
        patch.dict("os.environ", {"TINYFISH_API_KEY": "test-key"}),
        patch("harness.adapters.tinyfish.plan_queries", return_value=(long_plan, long_plan["tokens"])),
        patch("harness.tool_base.request_json", return_value=fake_audit) as req_mock,
    ):
        result = adapter.search(case)

    sent_params = req_mock.call_args.kwargs["params"]
    assert sent_params["query"] == case.question
    assert len(sent_params["purpose"]) == 2000
    assert result.audit.request["query_plan"] == long_plan
    assert result.hits[0].url == "https://news.example/acme"
