"""Charge le GBM de fraude et retourne une probabilité si les features sont dispo.
   IMPORTANT : ce module est OPTIONNEL. Si le modèle est absent, retourne 0.0
   avec un flag `available=False`. Le pipeline ne doit jamais crasher.
"""
from pathlib import Path

import joblib
import pandas as pd


class FraudPrior:
    MODEL_PATH = Path("models/fraud_gbm.joblib")

    def __init__(self):
        self.available = self.MODEL_PATH.exists()
        self.model = None
        if self.available:
            try:
                self.model = joblib.load(self.MODEL_PATH)
            except Exception:
                self.available = False

    def predict(self, claim_dict: dict) -> dict:
        """Retourne {'available': bool, 'probability': float, 'reason': str}.

        Si les features tabulaires ne sont pas disponibles, retourne probability=0.0
        et available=False — le fraud aggregator ignorera ce signal.
        """
        if not self.available:
            return {"available": False, "probability": 0.0,
                    "reason": "GBM model not found"}

        try:
            df = pd.DataFrame([claim_dict])
            # Alignement des colonnes — doit correspondre à l'entraînement
            # Pour un test réel, charger le schéma depuis un CSV de référence.
            prob = float(self.model.predict_proba(df)[0, 1])
            return {"available": True, "probability": round(prob, 4),
                    "reason": "gbm_prior"}
        except Exception as e:
            return {"available": False, "probability": 0.0,
                    "reason": f"gbm_error: {e}"}