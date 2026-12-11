
import pytest

from vericlaim.perception.severity import estimate_severity


def make_detection(class_name, bbox):
    return {
        "class_name": class_name,
        "bbox": bbox
    }


def test_low_severity():
    detection = make_detection("tray_son", [10, 10, 50, 50])

    result = estimate_severity(detection, 640, 480)

    assert result["severity"] == "low"


def test_medium_severity():
    detection = make_detection("tray_son", [0, 0, 200, 200])

    result = estimate_severity(detection, 640, 480)

    assert result["severity"] == "medium"


def test_high_severity_by_area():
    detection = make_detection("tray_son", [0, 0, 300, 300])

    result = estimate_severity(detection, 640, 480)

    assert result["severity"] == "high"


def test_high_severity_by_damage_type():
    detection = make_detection("vo_kinh", [10, 10, 50, 50])

    result = estimate_severity(detection, 640, 480)

    assert result["severity"] == "high"


def test_invalid_image_dimensions():
    detection = make_detection("tray_son", [10, 10, 50, 50])

    with pytest.raises(ValueError):
        estimate_severity(detection, 0, 480)
