
def make_decision(store):
    evidences = store.get("evidences", [])

    def find_evidence(source_type):
        return [
            e for e in evidences
            if e.get("source_type") == source_type
        ]

    forms = find_evidence("form")
    contracts = find_evidence("contract")
    images = find_evidence("image")
    pdfs = find_evidence("pdf")

    # Claim form is mandatory.
    if not forms:
        return result(
            "undetermined",
            "human_review",
            ["Claim form evidence is missing."],
            []
        )

    form = forms[0]
    attrs = form.get("attributes", {})

    incident_type = str(attrs.get("incident_type", "")).lower()
    incident_date = attrs.get("incident_date")
    effective_from = attrs.get("policy_effective_from")
    effective_to = attrs.get("policy_effective_to")
    coverage = attrs.get("coverage", [])
    deductible = float(attrs.get("deductible_eur", 0))
    declared_amount = float(attrs.get("estimated_amount_eur", 0))

    # Index contract clauses.
    clauses = {
        e.get("attributes", {}).get("clause_id"): e
        for e in contracts
    }

    def citation(clause_id):
        evidence = clauses.get(clause_id)
        return evidence.get("evidence_id") if evidence else None

    def citations(*clause_ids):
        return [
            citation(clause_id)
            for clause_id in clause_ids
            if citation(clause_id)
        ]

    # Required contract clauses.
    required_clauses = ["C-01", "C-02", "C-03", "C-04", "C-05"]

    if any(citation(cid) is None for cid in required_clauses):
        return result(
            "undetermined",
            "human_review",
            ["Required contract clauses are missing."],
            [e.get("evidence_id") for e in contracts]
        )

    # C-02: Mechanical failure exclusion.
    if incident_type == "mechanical_failure":
        if "collision_damage" not in coverage:
            return result(
                "not_covered",
                "automatic",
                ["Mechanical failure without an insured collision is excluded."],
                citations("C-02")
            )

    # C-01: Check policy effective dates.
    if incident_date and effective_from and effective_to:
        if not effective_from <= incident_date <= effective_to:
            return result(
                "not_covered",
                "automatic",
                ["Incident occurred outside policy effective dates."],
                citations("C-01")
            )

    # Read fraud and consistency results.
    fraud = store.get("fraud", {})
    fraud_score = float(fraud.get("score", 0))

    consistency = store.get("consistency", {})
    consistency_issues = consistency.get("issues", [])

    # Ignore missing-evidence issues when identifying contradictions.
    material_issues = [
        issue for issue in consistency_issues
        if not any(
            word in str(issue).lower()
            for word in ["missing", "incomplete", "not provided"]
        )
    ]

    # C-04: High fraud risk or material contradictions.
    if fraud_score >= 0.70 or material_issues:
        return result(
            "undetermined",
            "fraud_review",
            ["Material contradictions or high fraud risk require investigation."]
            + material_issues,
            citations("C-01", "C-04")
        )

    # C-03: Missing evidence requires human review.
    if not images or not pdfs:
        missing = []

        if not images:
            missing.append("Vehicle damage image evidence is missing.")

        if not pdfs:
            missing.append("Repair estimate evidence is missing.")

        return result(
            "undetermined",
            "human_review",
            missing,
            citations("C-03")
        )

    # C-01: Check collision coverage.
    if incident_type == "collision":
        if "collision_damage" not in coverage:
            return result(
                "not_covered",
                "automatic",
                ["Collision damage is not included in the policy coverage."],
                citations("C-01")
            )

    # C-01 and C-05: Calculate eligible amount.
    eligible_amount = max(
        declared_amount - deductible,
        0
    )

    return {
        "coverage_decision": "covered",
        "route": "automatic",
        "reasons": [
            "Collision damage is covered under the policy."
        ],
        "citations": citations("C-01", "C-05"),
        "eligible_amount_eur": eligible_amount,
        "deductible_eur": deductible,
    }


def result(decision, route, reasons, citations):
    return {
        "coverage_decision": decision,
        "route": route,
        "reasons": reasons,
        "citations": [
            citation for citation in citations if citation
        ],
        "eligible_amount_eur": None,
        "deductible_eur": None,
    }
