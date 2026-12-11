
import pytest

from vericlaim.documents.processor import process_repair_estimate
from vericlaim.evidence.store import create_store, validate_store


def test_process_complete_repair_estimate(tmp_path):
    file_path = tmp_path / "repair-estimate.txt"

    file_path.write_text(
        "Reference: DEV-001\n"
        "Date: 2026-11-18\n"
        "Amount: EUR 1850",
        encoding="utf-8"
    )

    store = create_store("CLM-TEST-001")

    evidence = process_repair_estimate(store, file_path)

    assert evidence["evidence_id"] == "ev-repair-estimate-clm-test-001"
    assert evidence["source_type"] == "pdf"
    assert evidence["confidence"] == 0.95

    assert evidence["attributes"]["document_type"] == "repair_estimate"
    assert evidence["attributes"]["reference"] == "DEV-001"
    assert evidence["attributes"]["date"] == "2026-11-18"
    assert evidence["attributes"]["amount"] == "1850"

    assert len(store["evidences"]) == 1
    assert validate_store(store) is True


def test_process_estimate_without_information(tmp_path):
    file_path = tmp_path / "empty-estimate.txt"
    file_path.write_text(
        "No estimate information available.",
        encoding="utf-8"
    )

    store = create_store("CLM-TEST-002")

    evidence = process_repair_estimate(store, file_path)

    assert evidence["confidence"] == 0.70
    assert evidence["attributes"]["reference"] is None
    assert evidence["attributes"]["date"] is None
    assert evidence["attributes"]["amount"] is None

    assert validate_store(store) is True


def test_process_missing_file():
    store = create_store("CLM-TEST-003")

    with pytest.raises(FileNotFoundError):
        process_repair_estimate(store, "missing-estimate.txt")

    assert len(store["evidences"]) == 0
