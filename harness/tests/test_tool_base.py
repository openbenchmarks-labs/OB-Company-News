from harness import tool_base
from harness.models import Case, Hit, HttpAudit
from harness.tool_base import WebAdapter, dedupe


def test_distinct_query_ids_both_survive_dedupe():
    rows = [
        Hit(url="https://example.com/news/article.php?id=101", snippet="Ada was hired"),
        Hit(url="https://example.com/news/article.php?id=202", snippet="Beta raised $40M"),
    ]
    assert dedupe(rows) == rows


def test_tracking_variants_collapse_keeping_the_first_snippet():
    first = Hit(url="https://example.com/news/article.php?id=101", snippet="first snippet")
    variants = [
        Hit(url="https://example.com/news/article.php?id=101&utm_source=rss", snippet="drop 1"),
        Hit(url="https://example.com/news/article.php?id=101&fbclid=abc", snippet="drop 2"),
        Hit(url="https://example.com/news/article.php?id=101&gclid=xyz", snippet="drop 3"),
        Hit(url="https://example.com/news/article.php?id=101&mc_cid=tag&ref=rss", snippet="drop 4"),
    ]
    assert dedupe([first, *variants]) == [first]


def test_plain_duplicate_urls_still_collapse():
    first = Hit(url="https://www.example.com/news/", snippet="keep me")
    duplicate = Hit(url="http://example.com/news", snippet="drop me")
    assert dedupe([first, duplicate]) == [first]


def test_max_results_cap_is_enforced():
    rows = [Hit(url=f"https://example.com/news/{index}", snippet=str(index)) for index in range(12)]
    assert dedupe(rows) == rows[:10]


def test_web_adapter_search_keeps_both_distinct_snippets(monkeypatch):
    payload = {"results": [
        {"url": "https://example.com/news/article.php?id=101", "snippet": "Ada was hired as CFO"},
        {"url": "https://example.com/news/article.php?id=202", "snippet": "Beta raised $40M"},
    ]}

    def fake_request_json(method, url, *, headers, body, params, timeout):
        return HttpAudit(method=method, url=url, request={}, response=payload, ok=True,
                         latency_ms=1, started_at="t0", ended_at="t1")

    monkeypatch.setattr(tool_base, "request_json", fake_request_json)

    def build(case):
        return "POST", "https://api.example.com/search", {}, {"q": case.question}, None, 30

    def parse(response):
        return [Hit(url=row["url"], snippet=row["snippet"]) for row in (response or {}).get("results", [])]

    adapter = WebAdapter(name="example", docs_url="https://example.com", required_env=(), build=build, parse=parse)
    result = adapter.search(Case(id="one", question="Who was hired?"))

    assert result.audit.ok
    assert [row.snippet for row in result.hits] == ["Ada was hired as CFO", "Beta raised $40M"]
