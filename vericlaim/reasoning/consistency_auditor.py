def audit_consistency(store):
    evidences = store.get("evidences", [])
    issues = []

    forms = [e for e in evidences if e["source_type"] == "form"]
    images = [e for e in evidences if e["source_type"] == "image"]
    pdfs = [e for e in evidences if e["source_type"] == "pdf"]

    if not forms:
        issues.append("Claim form evidence is missing.")

    if not images:
        issues.append("Vehicle damage image evidence is missing.")

    if not pdfs:
        issues.append("Repair estimate evidence is missing.")

    form_attrs = forms[0].get("attributes", {}) if forms else {}

    incident_date = form_attrs.get("incident_date")
    effective_from = form_attrs.get("policy_effective_from")
    effective_to = form_attrs.get("policy_effective_to")

    if incident_date and effective_from and effective_to:
        if not effective_from <= incident_date <= effective_to:
            issues.append("Incident occurred outside policy effective dates.")

    declared_amount = form_attrs.get("estimated_amount_eur")

    for pdf in pdfs:
        attrs = pdf.get("attributes", {})
        estimate_amount = attrs.get("amount_eur")

        if estimate_amount is None:
            estimate_amount = attrs.get("amount")

        if estimate_amount is not None and declared_amount is not None:
            try:
                if abs(float(estimate_amount) - float(declared_amount)) > 0.01:
                    issues.append(
                        "Repair estimate amount contradicts declared amount."
                    )
            except (TypeError, ValueError):
                issues.append("Repair estimate amount is invalid.")

    # Preserve issues added by other components.
    existing = store.get("consistency", {}).get("issues", [])
    issues = list(dict.fromkeys(existing + issues))

    store["consistency"] = {
        "status": "inconsistent" if issues else "consistent",
        "issues": issues,
    }

    return store["consistency"]