import json
from pathlib import Path


def test_expected_results_file():
    expected = json.loads(
        Path("data/synthetic-dataset/expected-results.json")
        .read_text(encoding="utf-8")
    )

    assert len(expected) == 4

    expected_routes = {
        "CLM-SYN-001": "automatic",
        "CLM-SYN-002": "human_review",
        "CLM-SYN-003": "fraud_review",
        "CLM-SYN-004": "automatic",
    }

    for case in expected:
        assert case["route"] == expected_routes[case["claim_id"]]