
import json
from pathlib import Path

from jsonschema import Draft202012Validator


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = PROJECT_ROOT / "contracts" / "evidence-store.schema.json"

with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
    SCHEMA = json.load(file)


def create_store(claim_id):
    """Create an empty EvidenceStore."""

    return {
        "claim_id": claim_id,
        "domain": "auto",
        "evidences": [],
        "fraud": {
            "score": 0.0,
            "signals": []
        },
        "consistency": {
            "status": "consistent",
            "issues": []
        }
    }


def validate_store(store):
    """Validate the store using the official schema."""

    validator = Draft202012Validator(SCHEMA)
    validator.validate(store)
    return True


def add_evidence(
    store,
    evidence_id,
    source_type,
    claim,
    confidence,
    source_ref=None,
    attributes=None
):
    """Add evidence and reject invalid records."""

    evidence = {
        "evidence_id": evidence_id,
        "source_type": source_type,
        "claim": claim,
        "confidence": confidence
    }

    if source_ref is not None:
        evidence["source_ref"] = source_ref

    if attributes is not None:
        evidence["attributes"] = attributes

    store["evidences"].append(evidence)

    try:
        validate_store(store)
    except Exception:
        store["evidences"].pop()
        raise

    return evidence


def save_store(store, output_path):
    """Validate and save the store as JSON."""

    validate_store(store)

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(store, file, indent=4, ensure_ascii=False)

    print(f"EvidenceStore saved: {output_path}")


def load_store(input_path):
    """Load and validate an existing EvidenceStore."""

    with open(input_path, "r", encoding="utf-8") as file:
        store = json.load(file)

    validate_store(store)
    return store
