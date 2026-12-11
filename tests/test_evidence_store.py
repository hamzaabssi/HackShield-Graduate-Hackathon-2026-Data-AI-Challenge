
import json
import pytest

from vericlaim.evidence.store import (
    create_store,
    validate_store,
    add_evidence,
    save_store,
    load_store
)


def test_create_empty_store():
    store = create_store("CLM-001")

    assert store["claim_id"] == "CLM-001"
    assert store["domain"] == "auto"
    assert store["evidences"] == []
    assert validate_store(store) is True


def test_add_valid_evidence():
    store = create_store("CLM-002")

    evidence = add_evidence(
        store,
        "ev-image-001",
        "image",
        "Damage detected on the left door",
        0.92
    )

    assert len(store["evidences"]) == 1
    assert evidence["evidence_id"] == "ev-image-001"
    assert evidence["confidence"] == 0.92
    assert validate_store(store) is True


def test_reject_invalid_evidence():
    store = create_store("CLM-003")

    with pytest.raises(Exception):
        add_evidence(
            store,
            "invalid-id",
            "image",
            "Damage detected",
            0.92
        )

    assert len(store["evidences"]) == 0


def test_reject_invalid_confidence():
    store = create_store("CLM-004")

    with pytest.raises(Exception):
        add_evidence(
            store,
            "ev-image-002",
            "image",
            "Damage detected",
            1.5
        )

    assert len(store["evidences"]) == 0


def test_save_and_load_store(tmp_path):
    store = create_store("CLM-005")

    add_evidence(
        store,
        "ev-pdf-001",
        "pdf",
        "Repair estimate amount is 1850",
        0.95,
        attributes={"amount": "1850"}
    )

    output_path = tmp_path / "output" / "evidence.json"

    save_store(store, output_path)

    loaded_store = load_store(output_path)

    assert loaded_store == store
    assert validate_store(loaded_store) is True


def test_load_invalid_store(tmp_path):
    file_path = tmp_path / "invalid.json"

    file_path.write_text(
        json.dumps({"claim_id": "CLM-006"}),
        encoding="utf-8"
    )

    with pytest.raises(Exception):
        load_store(file_path)
