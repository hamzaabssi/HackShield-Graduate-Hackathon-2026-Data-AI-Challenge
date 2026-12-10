# src/vericclaim/agents/fraud_signals.py

def noisy_or(weights):
    """Calcule le score global selon la formule du noisy-OR."""
    if not weights:
        return 0.0
    remaining = 1.0
    for weight in weights:
        weight = max(0.0, min(1.0, float(weight)))
        remaining *= (1.0 - weight)
    return round(1.0 - remaining, 6)

def classify_score(score, evidence_complete=True):
    """Détermine le label en fonction du score et de la complétude des preuves."""
    if not evidence_complete:
        return "unknown"
    if score < 0.25:
        return "low"
    if score < 0.50:
        return "medium"
    return "high"

# --- Signaux de fraude (F01 à F10) ---

def detect_estimate_before_incident(estimate_date, incident_date, evidence_ids):
    if estimate_date and incident_date:
        if str(estimate_date) < str(incident_date):
            return {"code": "F01", "description": "Estimate predates incident", "weight": 0.35, "evidence_ids": evidence_ids}
    return None

def detect_amount_mismatch(declared, estimated, evidence_ids, materiality_multiplier=1.0):
    if estimated is None or declared is None or estimated <= 0:
        return None
    ratio = abs(declared - estimated) / estimated
    if ratio > 0.15:
        # La règle de matérialité s'applique ici
        weight = 0.30 * materiality_multiplier
        if weight > 0:
            return {"code": "F02", "description": "Amount mismatch", "weight": weight, "evidence_ids": evidence_ids}
    return None

def detect_damage_not_visible(damage_present, evidence_ids):
    if damage_present is False:
        return {"code": "F03", "description": "Damage not visible", "weight": 0.25, "evidence_ids": evidence_ids}
    return None

def detect_zone_mismatch(zone_desc, zone_doc, zone_img, evidence_ids):
    zones = [z for z in [zone_desc, zone_doc, zone_img] if z and z != "unknown"]
    if len(set(zones)) > 1:
        return {"code": "F04", "description": "Zone mismatch", "weight": 0.20, "evidence_ids": evidence_ids}
    return None

def detect_unwitnessed_overnight(description, evidence_ids):
    if not description: return None
    desc = description.lower()
    keywords = ["overnight", "alleged", "unknown party", "no witness", "nuit", "sans témoin"]
    if any(k in desc for k in keywords):
        return {"code": "F05", "description": "Unwitnessed overnight", "weight": 0.10, "evidence_ids": evidence_ids}
    return None

def detect_late_reporting(declared_at, incident_date, evidence_ids):
    if declared_at and incident_date:
        delta = (declared_at.date() - incident_date).days if hasattr(declared_at, 'date') else (declared_at - incident_date).days
        if delta > 7:
            return {"code": "F06", "description": "Late reporting", "weight": 0.10, "evidence_ids": evidence_ids}
    return None

def detect_policy_edge(incident_date, effective_from, evidence_ids):
    if incident_date and effective_from:
        delta = (incident_date - effective_from).days
        if 0 <= delta <= 14:
            return {"code": "F07", "description": "Policy edge", "weight": 0.15, "evidence_ids": evidence_ids}
    return None

# F08 (Duplicate image) et F09 (High amount) nécessitent un contexte global. 
# On les laisse en placeholder pour l'instant, ou on les gère dans fraud.py si le contexte est fourni.

def detect_document_injection(injection_flag, evidence_ids):
    if injection_flag:
        # F10 : force la revue humaine, on met un poids de 1.0 pour être sûr
        return {"code": "F10", "description": "Document injection detected", "weight": 1.0, "evidence_ids": evidence_ids}
    return None

def extract_zone_from_text(text: str) -> str:
    """Extrait une zone depuis du texte libre."""
    if not text: return "unknown"
    t = text.lower()
    if "front" in t or "avant" in t: return "front"
    if "rear" in t or "arrière" in t: return "rear"
    if "left" in t or "gauche" in t: return "left"
    if "right" in t or "droit" in t: return "right"
    return "unknown"