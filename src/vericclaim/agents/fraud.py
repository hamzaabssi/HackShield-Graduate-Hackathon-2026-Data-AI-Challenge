
"""Fraud aggregator — noisy-OR over deterministic fraud signals F01-F10.

F11 (GBM prior) is disabled until real claim features are available.
"""

from vericclaim.schemas import Claim, Evidence, FraudSignal, FraudResult
from . import fraud_signals


def run(
    claim: Claim,
    evidences: list[Evidence],
    context: dict = None,
) -> FraudResult:
    """Analyze claim evidence and return an explainable fraud result."""

    context = context or {}

    # 1. Extract evidence attributes
    estimate_date = None
    estimate_amount = None
    damage_present = None
    zone_doc = None
    zone_img = None
    injection_flag = False

    doc_evidence_ids = []
    img_evidence_ids = []
    form_evidence_ids = []

    for ev in evidences:
        attrs = ev.attributes or {}

        if ev.source_type in ("pdf", "text"):
            doc_evidence_ids.append(ev.evidence_id)

            estimate_date = (
                attrs.get("document_date")
                or attrs.get("date")
                or estimate_date
            )

            estimate_amount = (
                attrs.get("amount_eur")
                if attrs.get("amount_eur") is not None
                else estimate_amount
            )

            if estimate_amount is None and attrs.get("amount") is not None:
                try:
                    estimate_amount = float(attrs["amount"])
                except (TypeError, ValueError):
                    pass

            zone_doc = attrs.get("zone") or zone_doc
            injection_flag = injection_flag or bool(
                attrs.get("injection_flag", False)
            )

        elif ev.source_type == "image":
            img_evidence_ids.append(ev.evidence_id)

            if damage_present is None:
                damage_present = attrs.get("damage_present")

                # Person A stores damage_type when YOLO detects damage.
                if damage_present is None and attrs.get("damage_type"):
                    damage_present = True

                # An explicit empty detection result means no damage detected.
                if damage_present is None and attrs.get("detection_count") == 0:
                    damage_present = False

            zone_img = attrs.get("zone") or zone_img

        elif ev.source_type == "form":
            form_evidence_ids.append(ev.evidence_id)

    # 2. Check required evidence
    evidence_complete = (
        estimate_amount is not None
        and damage_present is not None
    )

    # 3. Prepare fraud signals
    signals = []

    is_mechanical = claim.incident_type.lower() in (
        "mechanical_failure",
        "mechanical",
        "breakdown",
    )

    materiality = 0.0 if is_mechanical else 1.0

    # F01: Estimate predates incident
    if doc_evidence_ids:
        sig = fraud_signals.detect_estimate_before_incident(
            estimate_date,
            claim.incident_date,
            doc_evidence_ids,
        )
        if sig:
            signals.append(FraudSignal(**sig))

    # F02: Amount mismatch
    if doc_evidence_ids:
        sig = fraud_signals.detect_amount_mismatch(
            claim.declared_amount_eur,
            estimate_amount,
            doc_evidence_ids,
            materiality_multiplier=materiality,
        )
        if sig:
            signals.append(FraudSignal(**sig))

    # F03: Damage not visible
    if img_evidence_ids and not is_mechanical:
        sig = fraud_signals.detect_damage_not_visible(
            damage_present,
            img_evidence_ids,
        )
        if sig:
            signals.append(FraudSignal(**sig))

    # F04: Damage zone mismatch
    if doc_evidence_ids or img_evidence_ids:
        zone_desc = fraud_signals.extract_zone_from_text(
            claim.description
        )

        sig = fraud_signals.detect_zone_mismatch(
            zone_desc,
            zone_doc,
            zone_img,
            doc_evidence_ids + img_evidence_ids,
        )
        if sig:
            signals.append(FraudSignal(**sig))

    # F05: Unwitnessed overnight incident
    if form_evidence_ids:
        sig = fraud_signals.detect_unwitnessed_overnight(
            claim.description,
            form_evidence_ids,
        )
        if sig:
            signals.append(FraudSignal(**sig))

    # F06: Late reporting
    if form_evidence_ids:
        sig = fraud_signals.detect_late_reporting(
            claim.declared_at,
            claim.incident_date,
            form_evidence_ids,
        )
        if sig:
            signals.append(FraudSignal(**sig))

    # F10: Document injection
    if doc_evidence_ids:
        sig = fraud_signals.detect_document_injection(
            injection_flag,
            doc_evidence_ids,
        )
        if sig:
            signals.append(FraudSignal(**sig))

    # F11 GBM prior intentionally disabled.
    # Do not use fabricated vehicle or driver information.

    # 4. Calculate noisy-OR fraud score
    score = fraud_signals.noisy_or(
        [signal.weight for signal in signals]
    )

    # 5. Determine fraud label
    label = fraud_signals.classify_score(
        score,
        evidence_complete=evidence_complete,
    )

    # Document injection always requires human review.
    if injection_flag:
        label = "high"

    return FraudResult(
        score=score,
        signals=signals,
        label=label,
    )
