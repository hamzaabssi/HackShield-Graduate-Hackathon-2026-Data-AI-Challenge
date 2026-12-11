
import sys
from pathlib import Path

from vericlaim.documents.extract_pdf import extract_estimate
from vericlaim.evidence.store import add_evidence

# Access Person B's document-analysis functions.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

from vericclaim.agents.document import (
    extract_amount,
    extract_date,
    extract_zone,
    detect_injection,
)


def process_repair_estimate(store, file_path):
    """Extract repair estimate and enrich EvidenceStore for fraud analysis."""

    file_path = Path(file_path)
    estimate = extract_estimate(file_path)
    raw_text = estimate.get("raw_text", "")

    claim_id = store["claim_id"].lower()
    safe_claim_id = "".join(
        char if char.isalnum() or char == "-" else "-"
        for char in claim_id
    )

    evidence_id = f"ev-repair-estimate-{safe_claim_id}"

    amount = estimate.get("amount")
    reference = estimate.get("reference")
    date = estimate.get("date")

    # Person B's extracted attributes.
    amount_eur = extract_amount(raw_text)
    document_date = extract_date(raw_text)
    zone = extract_zone(raw_text)
    injection_flag = detect_injection(raw_text)

    claim = (
        f"Repair estimate {reference or 'without reference'} "
        f"reports an amount of {amount or 'unknown'}."
    )

    evidence = add_evidence(
        store=store,
        evidence_id=evidence_id,
        source_type="pdf",
        claim=claim,
        confidence=0.95 if amount and reference else 0.70,
        source_ref=str(file_path),
        attributes={
            # Person A's original attributes
            "document_type": "repair_estimate",
            "reference": reference,
            "date": date,
            "amount": amount,

            # Person B's fraud-agent attributes
            "amount_eur": amount_eur,
            "document_date": document_date,
            "zone": zone,
            "injection_flag": injection_flag,
        }
    )

    return evidence
