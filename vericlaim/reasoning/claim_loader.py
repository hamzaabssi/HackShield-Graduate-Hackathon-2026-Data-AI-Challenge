import json
from pathlib import Path
from datetime import date


def load_json(path):
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)

    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_claims(claims_path, policies_path):
    claims = load_json(claims_path)
    policies = load_json(policies_path)

    policies_by_id = {p["policy_id"]: p for p in policies}

    results = []

    for claim in claims:
        required = ["claim_id", "policy_id", "incident",
                    "estimated_amount_eur", "attachments"]

        for field in required:
            if field not in claim:
                raise ValueError(
                    f"{claim.get('claim_id', 'Unknown')}: missing {field}"
                )

        policy = policies_by_id.get(claim["policy_id"])

        if policy is None:
            raise ValueError(
                f"Policy not found: {claim['policy_id']}"
            )

        incident_date = date.fromisoformat(claim["incident"]["date"])

        if claim["estimated_amount_eur"] < 0:
            raise ValueError("Claim amount cannot be negative.")

        results.append({
            "claim": claim,
            "policy": policy,
            "incident_date": incident_date,
        })

    return results