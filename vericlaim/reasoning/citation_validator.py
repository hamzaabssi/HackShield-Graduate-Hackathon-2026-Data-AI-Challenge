def validate_citations(decision, store):
    existing_ids = {
        e.get("evidence_id")
        for e in store.get("evidences", [])
    }

    errors = []

    for evidence_id in decision.get("citations", []):
        if evidence_id not in existing_ids:
            errors.append(
                f"Citation references missing evidence: {evidence_id}"
            )

    return {
        "valid": not errors,
        "errors": errors,
    }