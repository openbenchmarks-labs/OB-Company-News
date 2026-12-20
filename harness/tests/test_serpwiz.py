from unittest.mock import patch

import pytest

from harness.models import Case
from harness.registry import DEFAULT_ENDPOINTS, all_adapters, pricing

PAYLOAD = {
    "top_stories": [{"title": "Acme raises $20M", "url": "https://news.example.com/acme", "source": "Example News", "time_ago": "2 hours ago"}],
    "results": [
        {"position": 1, "url": "https://acme.com/press", "title": "Acme press", "description": "Acme today announced", "date": "Dec 1, 2026"},
        {"position": 2, "url": "https://www.acme.com/press/", "title": "Duplicate", "description": "same page"},
    ],
}


@pytest.mark.parametrize("name", ["serpwiz", "serpwiz_news"])
def test_serpwiz_request(name):
    adapter = all_adapters()[name]
    with patch.dict("os.environ", {"SERPWIZ_API_KEY": "test-key"}):
        method, url, headers, body, params, timeout = adapter.build(Case(id="one", question="Unchanged question?"))
    assert (method, url, body, params, timeout) == ("GET", "https://api.serpwiz.com/v1/google/search", None, {"q": "Unchanged question?"}, 45)
    assert headers["X-API-Key"] == "test-key"
    assert name in DEFAULT_ENDPOINTS
    assert pricing()[name]["list_usd"] == 0.00015


def test_serpwiz_hits():
    adapters = all_adapters()
    web = adapters["serpwiz"].parse(PAYLOAD)
    assert [h.url for h in web] == ["https://acme.com/press", "https://www.acme.com/press/"]
    assert web[0].snippet == "Acme today announced"
    news = adapters["serpwiz_news"].parse(PAYLOAD)
    assert news[0].url == "https://news.example.com/acme"
    assert news[0].snippet == "Example News · 2 hours ago"
    assert news[1].url == "https://acme.com/press"
    assert adapters["serpwiz"].parse({}) == []
