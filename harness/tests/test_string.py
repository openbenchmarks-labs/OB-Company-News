from unittest.mock import patch

from harness.models import Case
from harness.registry import DEFAULT_ENDPOINTS, all_adapters, pricing


def test_string_request_and_hits():
    adapter = all_adapters()["string"]
    with patch.dict("os.environ", {"STRING_API_KEY": "test-key"}):
        method, url, headers, body, params, timeout = adapter.build(Case(id="one", question="Unchanged question?"))
    assert (method, url, body, params, timeout) == (
        "POST", "https://request.usestring.ai/v1/search", {"query": "Unchanged question?", "engine": "google"}, None, 45,
    )
    assert headers["Authorization"] == "Bearer test-key"
    hits = adapter.parse({"results": [
        {"position": 1, "url": "https://example.com/a", "title": "A", "snippet": "Relevant\n evidence"},
        {"position": 2, "title": "No destination", "snippet": "dropped"},
        "not a result",
    ]})
    assert [(row.url, row.title, row.snippet) for row in hits] == [("https://example.com/a", "A", "Relevant evidence")]
    assert adapter.parse({}) == [] and adapter.parse(None) == []
    assert "string" in DEFAULT_ENDPOINTS
    assert pricing()["string"]["list_usd"] == 0.0012
