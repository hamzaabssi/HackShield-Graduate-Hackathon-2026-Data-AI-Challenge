"""Vehicle Damage Detector via YOLOv8n-seg fine-tuned on VehiDE.
   Modèle : models/vehide_best.pt (mAP50=0.3994, voir rapport §3).
   Ce module est OPTIONNEL : si le modèle est absent, vision.py fallback sur low_quality.
"""
from pathlib import Path
from ultralytics import YOLO

CLASS_NAMES = {
    0: "dirt", 1: "missing_part", 2: "dent", 3: "crack",
    4: "hole", 5: "scratch", 6: "broken_glass",
}


class VehicleDamageDetector:
    """Charge le modèle YOLOv8n-seg et retourne les attributs standardisés."""

    def __init__(self, model_path: str = "models/vehide_best.pt"):
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"YOLO model not found: {self.model_path}")
        self.model = YOLO(str(self.model_path))

    def predict(self, image_path: Path, conf: float = 0.25) -> dict:
        """Retourne les attributs attendus par vision.py (Evidence.attributes)."""
        results = self.model.predict(source=str(image_path), verbose=False, conf=conf)
        r = results[0]

        # Pas de détection → pas de dommage
        if r.masks is None or len(r.masks) == 0:
            return {
                "damage_present": False,
                "zone": "unknown",
                "severity": "none",
                "area_ratio": 0.0,
                "quality": 0.85,
                "detected_classes": [],
            }

        # Compter la surface totale des masques
        h, w = r.orig_shape
        total_area = float(h * w)
        total_damage_area = float(r.masks.data.sum().item())

        detected_classes = [
            CLASS_NAMES.get(int(c), f"class_{int(c)}")
            for c in r.boxes.cls.tolist()
        ]

        area_ratio = min(1.0, total_damage_area / total_area) if total_area > 0 else 0.0

        # Sévérité basée sur area_ratio (seuils documentés, calibrés sur validation VehiDE)
        if area_ratio < 0.02:
            severity = "minor"
        elif area_ratio < 0.10:
            severity = "moderate"
        else:
            severity = "severe"

        # Confiance moyenne
        avg_conf = float(r.boxes.conf.mean().item()) if len(r.boxes.conf) else 0.0

        return {
            "damage_present": True,
            "zone": "unknown",  # YOLO ne prédit pas la zone ; pourrait être amélioré
            "severity": severity,
            "area_ratio": round(area_ratio, 4),
            "quality": round(avg_conf, 3),
            "detected_classes": detected_classes,
        }