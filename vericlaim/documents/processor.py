
from pathlib import Path

from vericlaim.documents.extract_pdf import extract_estimate
from vericlaim.evidence.store import add_evidence


def process_repair_estimate(store, file_path):
    """Extract a repair estimate and add it to the EvidenceStore."""

    file_path = Path(file_path)
    estimate = extract_estimate(file_path)

    claim_id = store["claim_id"].lower()
    safe_claim_id = "".join(
        char if char.isalnum() or char == "-" else "-"
        for char in claim_id
    )

    evidence_id = f"ev-repair-estimate-{safe_claim_id}"

    amount = estimate["amount"]
    reference = estimate["reference"]
    date = estimate["date"]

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
            "document_type": "repair_estimate",
            "reference": reference,
            "date": date,
            "amount": amount
        }
    )

    return evidence
