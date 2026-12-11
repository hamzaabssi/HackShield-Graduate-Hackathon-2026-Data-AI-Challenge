
from pathlib import Path

from vericlaim.perception.image_quality import check_image_quality
from vericlaim.perception.damage_detector import DamageDetector
from vericlaim.perception.severity import estimate_severity
from vericlaim.evidence.store import add_evidence


def process_damage_image(
    store,
    image_path,
    model_path,
    confidence=0.25
):
    image_path = Path(image_path)

    if not image_path.exists():
        return {
            "status": "failed",
            "error": f"Image not found: {image_path}",
            "detections": []
        }

    # Step 1: Check image quality.
    quality = check_image_quality(image_path)

    if not quality["is_usable"]:
        return {
            "status": "rejected",
            "quality": quality,
            "detections": []
        }

    # Step 2: Run YOLO detection.
    detector = DamageDetector(model_path)

    result = detector.detect(
        image_path,
        confidence=confidence
    )

    detections = result.get("detections", [])
    enriched_detections = []

    # Step 3: Process detected damage.
    for index, detection in enumerate(detections, start=1):

        class_name = detection["class_name"]
        confidence_score = detection["confidence"]
        bbox = detection["bbox"]

        severity_info = estimate_severity(
            detection,
            quality["width"],
            quality["height"]
        )

        enriched_detection = {
            **detection,
            **severity_info
        }

        enriched_detections.append(enriched_detection)

        claim = (
            f"Vehicle damage detected: {class_name}. "
            f"Confidence: {confidence_score}. "
            f"Estimated severity: {severity_info['severity']}."
        )

        add_evidence(
            store=store,
            evidence_id=(
                f"ev-image-{store['claim_id'].lower()}-{index}"
            ),
            source_type="image",
            claim=claim,
            confidence=confidence_score,
            source_ref=str(image_path),
            attributes={
                "analysis_status": "completed",
                "damage_detected": True,
                "damage_type": class_name,
                "class_id": detection["class_id"],
                "bbox": bbox,
                "severity": severity_info["severity"],
                "damage_area": severity_info["damage_area"],
                "area_ratio": severity_info["area_ratio"]
            }
        )

    # Step 4: Record image analysis even when YOLO finds no damage.
    if not detections:
        add_evidence(
            store=store,
            evidence_id=f"ev-image-{store['claim_id'].lower()}-analysis",
            source_type="image",
            claim=(
                "Image quality is acceptable, but YOLO did not detect "
                "any vehicle damage."
            ),
            confidence=1.0,
            source_ref=str(image_path),
            attributes={
                "analysis_status": "completed",
                "damage_detected": False,
                "detection_count": 0,
                "model_confidence_threshold": confidence
            }
        )

    return {
        "status": "processed",
        "quality": quality,
        "detection_count": len(detections),
        "detections": enriched_detections
    }
