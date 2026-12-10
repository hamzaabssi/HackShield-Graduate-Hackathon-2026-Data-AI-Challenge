# src/vericclaim/agents/fraud.py
from pathlib import Path
from vericclaim.schemas import Claim, Evidence, AgentResult, FraudSignal, FraudResult
from . import fraud_signals

def run(claim: Claim, evidences: list[Evidence], context: dict = None) -> FraudResult:
    """
    Reçoit le Claim et les preuves (Vision + Document).
    Calcule le score de fraude et retourne un FraudResult.
    """
    context = context or {}
    
    # 1. Extraire les attributs des preuves
    estimate_date = None
    estimate_amount = None
    damage_present = None
    zone_doc = None
    zone_img = None
    injection_flag = False
    
    for ev in evidences:
        if ev.source_type in ["pdf", "text"]:
            estimate_date = ev.attributes.get("document_date") or estimate_date
            estimate_amount = ev.attributes.get("amount_eur") or estimate_amount
            zone_doc = ev.attributes.get("zone") or zone_doc
            if ev.attributes.get("injection_flag"):
                injection_flag = True
        elif ev.source_type == "image":
            damage_present = ev.attributes.get("damage_present") if damage_present is None else damage_present
            zone_img = ev.attributes.get("zone") or zone_img

    # 2. Vérifier si les preuves requises sont présentes
    # Selon le plan : "unknown si les preuves obligatoires manquent"
    # Obligatoire : Soit une estimation, soit une image de dommage.
    evidence_complete = True
    if estimate_amount is None or damage_present is None:
        evidence_complete = False

    # 3. Préparer les signaux
    signals = []
    
    # Règle de matérialité : si le sinistre est mécanique (exclusion), on réduit F02
    materiality = 0.0 if claim.incident_type.lower() in ["mechanical_failure", "mechanical"] else 1.0
    
    # Appel des détecteurs
    sig_f01 = fraud_signals.detect_estimate_before_incident(estimate_date, claim.incident_date, ["ev-doc-1"])
    sig_f02 = fraud_signals.detect_amount_mismatch(claim.declared_amount_eur, estimate_amount, ["ev-doc-1"], materiality_multiplier=materiality)
    is_mechanical = claim.incident_type.lower() in ["mechanical_failure", "mechanical", "breakdown"]
    sig_f03 = None if is_mechanical else fraud_signals.detect_damage_not_visible(damage_present, ["ev-image-1"])
    zone_desc = fraud_signals.extract_zone_from_text(claim.description)
    sig_f04 = fraud_signals.detect_zone_mismatch(zone_desc, zone_doc, zone_img, ["ev-doc-1", "ev-image-1"])
    sig_f05 = fraud_signals.detect_unwitnessed_overnight(claim.description, ["ev-form-1"])
    sig_f06 = fraud_signals.detect_late_reporting(claim.declared_at, claim.incident_date, ["ev-form-1"])
    sig_f10 = fraud_signals.detect_document_injection(injection_flag, ["ev-doc-1"])

    # Ajouter les signaux non-nuls
    for sig in [sig_f01, sig_f02, sig_f03, sig_f04, sig_f05, sig_f06, sig_f10]:
        if sig:
            signals.append(FraudSignal(**sig))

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
        label=label
    )