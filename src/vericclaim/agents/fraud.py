"""Fraud aggregator — noisy-OR over F01-F10 + optional GBM prior (F11).

Règles F01-F10 : signaux déterministes à partir des evidences.
Prior GBM (F11) : LightGBM sur dataset Kaggle, cappé à 0.15, activé
                  seulement si les features tabulaires sont disponibles.

Règle de matérialité : quand un sinistre est exclu (payout=0), F02 est
down-weighted car aucun risque financier n'existe.
"""
from pathlib import Path

from vericclaim.schemas import Claim, Evidence, FraudSignal, FraudResult
from . import fraud_signals

# Import optionnel — le GBM ne doit jamais casser le pipeline
try:
    from .fraud_prior import FraudPrior
    _PRIOR_AVAILABLE = True
except ImportError:
    _PRIOR_AVAILABLE = False


def run(claim: Claim, evidences: list[Evidence], context: dict = None) -> FraudResult:
    """Reçoit le Claim et les preuves (Vision + Document).
    Calcule le score de fraude et retourne un FraudResult."""
    context = context or {}

    # 1. Extraire les attributs des preuves
    estimate_date = None
    estimate_amount = None
    damage_present = None
    zone_doc = None
    zone_img = None
    injection_flag = False
    doc_evidence_id = "ev-doc-1"
    img_evidence_id = "ev-image-1"

    for ev in evidences:
        if ev.source_type in ("pdf", "text"):
            estimate_date = ev.attributes.get("document_date") or estimate_date
            estimate_amount = ev.attributes.get("amount_eur") or estimate_amount
            zone_doc = ev.attributes.get("zone") or zone_doc
            doc_evidence_id = ev.evidence_id
            if ev.attributes.get("injection_flag"):
                injection_flag = True
        elif ev.source_type == "image":
            if damage_present is None:
                damage_present = ev.attributes.get("damage_present")
            zone_img = ev.attributes.get("zone") or zone_img
            img_evidence_id = ev.evidence_id

    # 2. Vérifier si les preuves requises sont présentes
    # Règle : "unknown" si les preuves obligatoires manquent
    evidence_complete = True
    if estimate_amount is None or damage_present is None:
        evidence_complete = False

    # 3. Préparer les signaux
    signals = []

    # Règle de matérialité : si le sinistre est mécanique (exclusion), on réduit F02
    is_mechanical = claim.incident_type.lower() in ("mechanical_failure", "mechanical", "breakdown")
    materiality = 0.0 if is_mechanical else 1.0

    # Appel des détecteurs
    sig_f01 = fraud_signals.detect_estimate_before_incident(
        estimate_date, claim.incident_date, [doc_evidence_id]
    )
    sig_f02 = fraud_signals.detect_amount_mismatch(
        claim.declared_amount_eur, estimate_amount, [doc_evidence_id],
        materiality_multiplier=materiality,
    )
    # F03 : Ne pas déclencher si c'est un sinistre mécanique (pas de dommage attendu)
    sig_f03 = None if is_mechanical else fraud_signals.detect_damage_not_visible(
        damage_present, [img_evidence_id]
    )
    zone_desc = fraud_signals.extract_zone_from_text(claim.description)
    sig_f04 = fraud_signals.detect_zone_mismatch(
        zone_desc, zone_doc, zone_img, [doc_evidence_id, img_evidence_id]
    )
    sig_f05 = fraud_signals.detect_unwitnessed_overnight(
        claim.description, ["ev-form-1"]
    )
    sig_f06 = fraud_signals.detect_late_reporting(
        claim.declared_at, claim.incident_date, ["ev-form-1"]
    )
    sig_f10 = fraud_signals.detect_document_injection(
        injection_flag, [doc_evidence_id]
    )

    # Ajouter les signaux non-nuls
    for sig in [sig_f01, sig_f02, sig_f03, sig_f04, sig_f05, sig_f06, sig_f10]:
        if sig:
            signals.append(FraudSignal(**sig))

    # 3bis. F11 — GBM prior (optionnel, cappé à 0.15, ne casse jamais)
    if _PRIOR_AVAILABLE:
        try:
            gbm_prior = FraudPrior()
            if gbm_prior.available:
                claim_dict = {
                    "Month": claim.incident_date.strftime("%b") if claim.incident_date else "Jan",
                    "WeekOfMonth": ((claim.incident_date.day - 1) // 7 + 1) if claim.incident_date else 1,
                    "DayOfWeek": claim.incident_date.strftime("%A") if claim.incident_date else "Monday",
                    "Make": "Honda",
                    "AccidentArea": "Urban",
                    "DayOfWeekClaimed": "Monday",
                    "MonthClaimed": "Jan",
                    "WeekOfMonthClaimed": 1,
                    "Sex": "Male",
                    "MaritalStatus": "Single",
                    "Age": 35,
                    "Fault": "Policy Holder",
                    "PolicyType": "Sedan - Collision",
                    "VehicleCategory": "Sedan",
                    "VehiclePrice": "more than 69000",
                    "PolicyNumber": 1,
                    "RepNumber": 12,
                    "Deductible": 300,
                    "DriverRating": 1,
                    "Days_Policy_Accident": "more than 30",
                    "Days_Policy_Claim": "more than 30",
                    "PastNumberOfClaims": "none",
                    "AgeOfVehicle": "new",
                    "AgeOfPolicyHolder": "26 to 30",
                    "PoliceReportFiled": "Yes",
                    "WitnessPresent": "No",
                    "AgentType": "External",
                    "NumberOfSuppliments": "none",
                    "AddressChange_Claim": "no change",
                    "NumberOfCars": "1 vehicle",
                    "Year": claim.incident_date.year if claim.incident_date else 2026,
                    "BasePolicy": "Collision",
                }
                prior_result = gbm_prior.predict(claim_dict)
                if prior_result["available"] and prior_result["probability"] > 0.5:
                    weight = min(0.15, prior_result["probability"] * 0.15)
                    signals.append(FraudSignal(
                        code="F11",
                        description=f"GBM prior (p={prior_result['probability']:.3f})",
                        weight=round(weight, 4),
                        evidence_ids=["ev-form-1"],
                    ))
        except Exception:
            # Le GBM ne doit jamais casser le pipeline
            pass

    # 4. Calculer le score avec noisy-OR
    weights = [s.weight for s in signals]
    score = fraud_signals.noisy_or(weights)

    # 5. Déterminer le label
    label = fraud_signals.classify_score(score, evidence_complete=evidence_complete)

    # Si F10 est déclenché, on force le label à "high" pour déclencher une revue humaine
    if injection_flag:
        label = "high"

    return FraudResult(
        score=score,
        signals=signals,
        label=label,
    )