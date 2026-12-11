import sys
import importlib.util
from datetime import date, datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = PROJECT_ROOT / "models" / "fraud_gbm.joblib"

# Load Person B fraud signals directly
FRAUD_SIGNALS_PATH = (
    PROJECT_ROOT / "src" / "vericclaim" / "agents" / "fraud_signals.py"
)

spec = importlib.util.spec_from_file_location(
    "fraud_signals",
    FRAUD_SIGNALS_PATH
)

if spec is None or spec.loader is None:
    raise ImportError(f"Cannot load fraud signals: {FRAUD_SIGNALS_PATH}")

fraud_signals = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fraud_signals)

def process_fraud(
    store,
    incident_date,
    incident_type,
    description,
    declared_amount_eur,
    declared_at=None,
    tabular_features=None,
):
    """Run Person B fraud rules F01-F10 and optional LightGBM F11."""

    if isinstance(incident_date, str):
        incident_date = date.fromisoformat(incident_date)

    if isinstance(declared_at, str):
        declared_at = datetime.fromisoformat(declared_at)

    evidences = store["evidences"]

    estimate_date = None
    estimate_amount = None
    zone_doc = None
    zone_img = None
    damage_present = None
    injection_flag = False

    doc_ids = []
    img_ids = []

    for ev in evidences:
        attrs = ev.get("attributes", {})
        source_type = ev.get("source_type")

        if source_type == "pdf":
            doc_ids.append(ev["evidence_id"])
            estimate_date = attrs.get("document_date") or attrs.get("date")
            estimate_amount = attrs.get("amount_eur")

            if estimate_amount is None:
                try:
                    estimate_amount = float(attrs.get("amount"))
                except (TypeError, ValueError):
                    pass

            zone_doc = attrs.get("zone")
            injection_flag |= bool(attrs.get("injection_flag", False))

        elif source_type == "image":
            img_ids.append(ev["evidence_id"])
            zone_img = attrs.get("zone") or zone_img

            if "damage_present" in attrs:
                damage_present = attrs["damage_present"]
            elif attrs.get("damage_type"):
                damage_present = True

    evidence_complete = (
        estimate_amount is not None and damage_present is not None
    )

    signals = []

    def add_signal(signal):
        if signal:
            signals.append(signal)

    mechanical = incident_type.lower() in (
        "mechanical_failure", "mechanical", "breakdown"
    )

    # F01-F10: Person B explainable fraud rules
    if doc_ids:
        add_signal(
            fraud_signals.detect_estimate_before_incident(
                estimate_date, incident_date, doc_ids
            )
        )

        add_signal(
            fraud_signals.detect_amount_mismatch(
                declared_amount_eur,
                estimate_amount,
                doc_ids,
                materiality_multiplier=0.0 if mechanical else 1.0,
            )
        )

        add_signal(
            fraud_signals.detect_document_injection(
                injection_flag, doc_ids
            )
        )

    if img_ids and not mechanical:
        add_signal(
            fraud_signals.detect_damage_not_visible(
                damage_present, img_ids
            )
        )

    if doc_ids or img_ids:
        zone_desc = fraud_signals.extract_zone_from_text(description)
        add_signal(
            fraud_signals.detect_zone_mismatch(
                zone_desc, zone_doc, zone_img, doc_ids + img_ids
            )
        )

    add_signal(
        fraud_signals.detect_unwitnessed_overnight(description, [])
    )

    add_signal(
        fraud_signals.detect_late_reporting(
            declared_at, incident_date, []
        )
    )

    # F11: Optional trained LightGBM model.
    # Never fabricate missing tabular information.
    f11_used = False

    if tabular_features is not None and MODEL_PATH.exists():
        try:
            import joblib
            import pandas as pd

            model = joblib.load(MODEL_PATH)

            if isinstance(tabular_features, dict):
                features = pd.DataFrame([tabular_features])
            elif isinstance(tabular_features, pd.DataFrame):
                features = tabular_features.copy()
            else:
                raise TypeError(
                    "tabular_features must be a dict or DataFrame"
                )

            expected = list(model.feature_names_in_)
            missing = [name for name in expected if name not in features.columns]

            if missing:
                raise ValueError(
                    f"Missing LightGBM features: {missing}"
                )

            features = features[expected]
            probabilities = model.predict_proba(features)[0]

            classes = list(model.named_steps["clf"].classes_)
            fraud_class_index = classes.index(1)
            fraud_probability = float(probabilities[fraud_class_index])

            # Documented maximum F11 contribution: 0.15
            f11_weight = min(max(fraud_probability, 0.0), 0.15)

            signals.append({
                "code": "F11",
                "description": (
                    "LightGBM fraud probability: "
                    f"{fraud_probability:.4f}"
                ),
                "weight": f11_weight,
                "evidence_ids": [],
            })

            f11_used = True

        except Exception as exc:
            print(f"[WARNING] LightGBM F11 skipped: {exc}")

    score = fraud_signals.noisy_or(
        [signal["weight"] for signal in signals]
    )

    label = fraud_signals.classify_score(score, evidence_complete)

    store["fraud"]["score"] = score
    store["fraud"]["signals"] = [
        f'{signal["code"]}: {signal["description"]}'
        for signal in signals
    ]

    return {
        "score": score,
        "label": label,
        "evidence_complete": evidence_complete,
        "signals": signals,
        "f11_used": f11_used,
    }
