from harness.models import Case


def test_case_accepts_legacy_gold_shape():
    case = Case.from_record({
        "id": "one", "question": "What happened?", "recipe": "hires",
        "gold": {"domain": "example.com", "primary_url": "https://example.com/news",
                 "cells": [{"label": "person", "value": "Ada"}]},
        "ground_truth": "Ada was hired",
    })
    assert case.company_domain == "example.com"
    assert case.pattern == "hires"
    assert case.cells[0].value == "Ada"

def test_case_accepts_public_hf_shape():
    case = Case.from_record({"question": "Who became CEO of Acme?", "answer": "Grace Hopper"}, index=1)
    assert case.id == "case-1"
    assert case.expected_answer == "Grace Hopper"
    assert case.cells == []
    assert case.metadata == {}