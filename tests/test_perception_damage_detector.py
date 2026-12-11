
from unittest.mock import MagicMock, patch

import pytest
import numpy as np

from vericlaim.perception.damage_detector import DamageDetector


def test_missing_model():
    with pytest.raises(FileNotFoundError):
        DamageDetector("missing_model.pt")


def test_missing_image(tmp_path):
    model_file = tmp_path / "model.pt"
    model_file.touch()

    with patch("vericlaim.perception.damage_detector.YOLO"):
        detector = DamageDetector(model_file)

    with pytest.raises(FileNotFoundError):
        detector.detect(tmp_path / "missing.jpg")


def test_detect_returns_structured_results(tmp_path):
    model_file = tmp_path / "model.pt"
    image_file = tmp_path / "car.jpg"
    model_file.touch()
    image_file.touch()

    # Fake YOLO detection
    fake_box = MagicMock()
    fake_box.cls = [2]
    fake_box.conf = [0.923456]
    fake_box.xyxy = [np.array([10.123, 20.456, 150.789, 200.123])]

    fake_result = MagicMock()
    fake_result.boxes = [fake_box]

    with patch(
        "vericlaim.perception.damage_detector.YOLO"
    ) as mock_yolo:

        mock_model = mock_yolo.return_value
        mock_model.names = {2: "mop_lom"}
        mock_model.predict.return_value = [fake_result]

        detector = DamageDetector(model_file)
        result = detector.detect(image_file, confidence=0.30)

    assert result["image"] == str(image_file)
    assert result["detection_count"] == 1
    assert result["detections"][0] == {
        "class_id": 2,
        "class_name": "mop_lom",
        "confidence": 0.9235,
        "bbox": [10.12, 20.46, 150.79, 200.12]
    }

    mock_model.predict.assert_called_once_with(
        source=str(image_file),
        conf=0.30,
        verbose=False
    )


def test_detect_no_damage_found(tmp_path):
    model_file = tmp_path / "model.pt"
    image_file = tmp_path / "car.jpg"
    model_file.touch()
    image_file.touch()

    fake_result = MagicMock()
    fake_result.boxes = []

    with patch(
        "vericlaim.perception.damage_detector.YOLO"
    ) as mock_yolo:

        mock_model = mock_yolo.return_value
        mock_model.names = {}
        mock_model.predict.return_value = [fake_result]

        detector = DamageDetector(model_file)
        result = detector.detect(image_file)

    assert result["detection_count"] == 0
    assert result["detections"] == []
