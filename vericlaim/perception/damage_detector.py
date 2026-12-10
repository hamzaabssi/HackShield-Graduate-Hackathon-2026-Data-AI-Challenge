
from pathlib import Path

from ultralytics import YOLO


class DamageDetector:

    def __init__(self, model_path):
        model_path = Path(model_path)

        if not model_path.exists():
            raise FileNotFoundError(
                f"YOLO model not found: {model_path}"
            )

        self.model = YOLO(str(model_path))

    def detect(self, image_path, confidence=0.25):
        image_path = Path(image_path)

        if not image_path.exists():
            raise FileNotFoundError(
                f"Image not found: {image_path}"
            )

        results = self.model.predict(
            source=str(image_path),
            conf=confidence,
            verbose=False
        )

        detections = []

        for result in results:
            for box in result.boxes:
                class_id = int(box.cls[0])

                detections.append({
                    "class_id": class_id,
                    "class_name": self.model.names[class_id],
                    "confidence": round(float(box.conf[0]), 4),
                    "bbox": [
                        round(float(value), 2)
                        for value in box.xyxy[0].tolist()
                    ]
                })

        return {
            "image": str(image_path),
            "detection_count": len(detections),
            "detections": detections
        }
