import json

from harness.artifacts import load_cases, write_json
from harness.models import Case
from harness.orchestration import build_snapshot
from harness.verification import verify_run

def test_snapshot_manifest_round_trip(tmp_path):
    write_json(tmp_path / "run-plan.json", {
        "dataset": "/tmp/input.json", "dataset_sha256": "abc", "case_count": 1,
        "endpoints": ["exa_instant"], "case_concurrency": 1,
        "provider_calls_within_case": "parallel", "max_results": 10,
        "search_only": True, "started_at": "2026-09-04T00:00:00+00:00",
    })
    audit = {
        "method": "GET", "url": "https://example.com", "request": {"headers": {"X-Api-Key": "***REDACTED***"}},
        "response": {}, "ok": True, "status_code": 200, "error": "", "attempts": [],
        "latency_ms": 10, "started_at": "start", "ended_at": "end",
    }
    write_json(tmp_path / "audit/case/exa_instant.json", audit)
    write_json(tmp_path / "cells/case/exa_instant.json", {
        "case_id": "case", "question": "q", "endpoint": "exa_instant", "surface": "web-search",
        "ok": True, "latency_ms": 10, "ground_truth_url": "", "hits": [],
        "audit_path": "audit/case/exa_instant.json", "evaluation": None,
    })
    build_snapshot(tmp_path)
    assert verify_run(tmp_path)["cells"] == 1

def test_load_cases_reads_public_hf_jsonl(tmp_path):
    dataset = tmp_path / "eval.jsonl"
    rows = [
        {"question": "Who became CEO of Acme in 2026?", "answer": "Ada Lovelace"},
        {"question": "How much did Beta Corp raise?", "answer": "$40M Series B"},
    ]
    dataset.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

    loaded = load_cases(dataset)
    cases = [Case.from_record(row, index=idx) for idx, row in enumerate(loaded, 1)]

    assert len(cases) == 2
    assert cases[0].id == "case-1"
    assert cases[0].expected_answer == "Ada Lovelace"
    assert cases[1].id == "case-2"
    assert cases[1].expected_answer == "$40M Series B"


def test_load_cases_reads_single_line_jsonl(tmp_path):
    dataset = tmp_path / "eval.jsonl"
    dataset.write_text('{"question": "Who acquired Gamma?", "answer": "Delta Inc"}\n', encoding="utf-8")

    loaded = load_cases(dataset)
    assert len(loaded) == 1
    assert loaded[0]["question"] == "Who acquired Gamma?"