
from unittest.mock import patch

from vericlaim.evidence.store import create_store, validate_store
from vericlaim.perception.processor import process_damage_image


def test_unusable_image_is_rejected(tmp_path):
    image = tmp_path / "car.jpg"
    image.touch()

    store = create_store("CLM-TEST-001")

    bad_quality = {
        "is_usable": False,
        "issues": ["Image may be blurry"]
    }

    with patch(
        "vericlaim.perception.processor.check_image_quality",
        return_value=bad_quality
    ), patch(
        "vericlaim.perception.processor.DamageDetector"
    ) as mock_detector:

        result = process_damage_image(
            store, image, "fake_model.pt"
        )

    assert result["status"] == "rejected"
    assert result["detections"] == []
    assert store["evidences"] == []
    mock_detector.assert_not_called()


def test_successful_image_processing(tmp_path):
    image = tmp_path / "car.jpg"
    image.touch()

    store = create_store("CLM-TEST-001")

    good_quality = {
    "is_usable": True,
    "issues": [],
    "width": 640,
    "height": 480
}
    fake_detections = [
        {
            "class_id": 2,
            "class_name": "mop_lom",
            "confidence": 0.92,
            "bbox": [10, 20, 150, 200]
        }
    ]

    with patch(
        "vericlaim.perception.processor.check_image_quality",
        return_value=good_quality
    ), patch(
        "vericlaim.perception.processor.DamageDetector"
    ) as mock_detector:

        mock_detector.return_value.detect.return_value = {
            "image": str(image),
            "detection_count": 1,
            "detections": fake_detections
        }

        result = process_damage_image(
            store, image, "fake_model.pt"
        )

    assert result["status"] == "processed"
    assert result["detection_count"] == 1
    assert len(store["evidences"]) == 1

    evidence = store["evidences"][0]

    assert evidence["source_type"] == "image"
    assert evidence["confidence"] == 0.92
    assert evidence["attributes"]["damage_type"] == "mop_lom"

    assert validate_store(store) is True


def test_multiple_detections_create_multiple_evidences(tmp_path):
    image = tmp_path / "car.jpg"
    image.touch()

    store = create_store("CLM-TEST-002")

    detections = [
        {
            "class_id": 2,
            "class_name": "mop_lom",
            "confidence": 0.92,
            "bbox": [10, 20, 150, 200]
        },
        {
            "class_id": 5,
            "class_name": "tray_son",
            "confidence": 0.87,
            "bbox": [30, 40, 180, 220]
        }
    ]

    with patch(
        "vericlaim.perception.processor.check_image_quality",
        return_value={
    "is_usable": True,
    "issues": [],
    "width": 640,
    "height": 480
}
    ), patch(
        "vericlaim.perception.processor.DamageDetector"
    ) as mock_detector:

        mock_detector.return_value.detect.return_value = {
            "image": str(image),
            "detection_count": 2,
            "detections": detections
        }

        result = process_damage_image(
            store, image, "fake_model.pt"
        )

    assert result["detection_count"] == 2
    assert len(store["evidences"]) == 2

    assert store["evidences"][0]["evidence_id"] == (
        "ev-image-clm-test-002-1"
    )
    assert store["evidences"][1]["evidence_id"] == (
        "ev-image-clm-test-002-2"
    )

    assert validate_store(store) is True



def test_no_damage_detected(tmp_path):
    image = tmp_path / "car.jpg"
    image.touch()

    store = create_store("CLM-TEST-003")

    with patch(
        "vericlaim.perception.processor.check_image_quality",
        return_value={"is_usable": True, "issues": []}
    ), patch(
        "vericlaim.perception.processor.DamageDetector"
    ) as mock_detector:

        mock_detector.return_value.detect.return_value = {
            "image": str(image),
            "detection_count": 0,
            "detections": []
        }

        result = process_damage_image(
            store, image, "fake_model.pt"
        )

    assert result["status"] == "processed"
    assert result["detection_count"] == 0

    # An image-analysis record must still be created.
    assert len(store["evidences"]) == 1

    evidence = store["evidences"][0]

    assert evidence["source_type"] == "image"
    assert evidence["attributes"]["analysis_status"] == "completed"
    assert evidence["attributes"]["damage_detected"] is False
    assert evidence["attributes"]["detection_count"] == 0
