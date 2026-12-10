"""Référence minimale du §7 (R0-R6) pour l'évaluation.
   A possède l'arbitre de production (arbiter/). Ce fichier permet à B
   de calculer des métriques indépendamment, puis de comparer à A.
"""
from vericclaim.schemas import Claim, Evidence, FraudResult


def decide(claim: Claim, evidences: list[Evidence], fraud_result: FraudResult) -> dict:
    """Retourne {decision, route, explanation, citations}."""
    has_estimate = any(
        e.source_type in ("pdf", "text") and e.attributes.get("amount_eur") is not None
        for e in evidences
    )
    has_image = any(e.source_type == "image" for e in evidences)

    # R0 — invalid input (aucune preuve utile)
    if not has_estimate and not has_image:
        return dict(decision="undetermined", route="human_review",
                    explanation="No usable evidence (R0)", citations=["C-03"])

    # R3 — required evidence missing (preuve partielle)
    if not has_estimate or not has_image:
        return dict(decision="undetermined", route="human_review",
                    explanation="Required evidence missing (R3)", citations=["C-03"])

    # R2 — excluded type (avant fraude, cf. §3 #2)
    if claim.incident_type.lower() in ("mechanical_failure", "mechanical"):
        return dict(decision="not_covered", route="automatic",
                    explanation="Excluded incident type (R2)", citations=["C-02"])

     # R4a — F10 document injection => human_review (pas fraud_review)
    if any(s.code == "F10" for s in fraud_result.signals):
        return dict(decision="undetermined", route="human_review",
                    explanation="Document injection detected (F10 → human review)",
                    citations=["C-01", "C-04"])

    # R4 — fraud high
    if fraud_result.label == "high":
        codes = [s.code for s in fraud_result.signals]
        return dict(decision="undetermined", route="fraud_review",
                    explanation=f"Fraud indicators: {','.join(codes)} (R4)",
                    citations=["C-01", "C-04"])

     # R5 — fraud medium OR amount above cap
    AMOUNT_CAP_EUR = 5000
    if fraud_result.label == "medium" or claim.declared_amount_eur > AMOUNT_CAP_EUR:
        return dict(decision="undetermined", route="human_review",
                    explanation=f"Human review (R5): fraud={fraud_result.label}, amount={claim.declared_amount_eur}",
                    citations=["C-03", "C-04"])

    # R6 — covered
    return dict(decision="covered", route="automatic",
                explanation="Consistent evidence (R6)", citations=["C-01", "C-05"])