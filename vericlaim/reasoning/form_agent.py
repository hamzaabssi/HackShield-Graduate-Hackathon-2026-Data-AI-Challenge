import re

from vericlaim.evidence.store import add_evidence


def safe_id(value):
    value = re.sub(r"[^a-z0-9-]", "-", value.lower())
    return re.sub(r"-+", "-", value).strip("-")


def process_form(store, claim, policy):
    claim_id = claim["claim_id"]

    return add_evidence(
        store=store,
        evidence_id=f"ev-form-{safe_id(claim_id)}",
        source_type="form",
        claim=(
            f"Claim {claim_id}: "
            f"{claim['incident']['type']} on "
            f"{claim['incident']['date']}. "
            f"{claim['incident']['description']}"
        ),
        confidence=1.0,
        source_ref=f"claims.json:{claim_id}",
        attributes={
            "policy_id": claim["policy_id"],
            "incident_date": claim["incident"]["date"],
            "incident_type": claim["incident"]["type"],
            "description": claim["incident"]["description"],
            "estimated_amount_eur": claim["estimated_amount_eur"],
            "reported_by": claim.get("reported_by"),
            "policy_effective_from": policy["effective_from"],
            "policy_effective_to": policy["effective_to"],
            "coverage": policy["coverage"],
            "deductible_eur": policy["deductible_eur"],
        },
    )