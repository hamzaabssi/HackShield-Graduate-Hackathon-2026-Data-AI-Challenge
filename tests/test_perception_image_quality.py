
import numpy as np
import pytest
from PIL import Image

from vericlaim.perception.image_quality import check_image_quality


def create_image(path, width=800, height=600, pattern="sharp"):
    """Create a synthetic image for testing."""

    if pattern == "blurred":
        image = Image.new("RGB", (width, height), (120, 120, 120))

    elif pattern == "sharp":
        rng = np.random.default_rng(42)
        pixels = rng.integers(
            0, 256, (height, width, 3), dtype=np.uint8
        )
        image = Image.fromarray(pixels)

    elif pattern == "dark":
        image = Image.new("RGB", (width, height), (10, 10, 10))

    elif pattern == "bright":
        image = Image.new("RGB", (width, height), (250, 250, 250))

    image.save(path)


def test_missing_image():
    with pytest.raises(FileNotFoundError):
        check_image_quality("missing.jpg")


def test_unsupported_format(tmp_path):
    image_path = tmp_path / "document.txt"
    image_path.write_text("not an image")

    with pytest.raises(ValueError, match="Unsupported image format"):
        check_image_quality(image_path)


def test_low_resolution(tmp_path):
    image_path = tmp_path / "small.png"
    create_image(image_path, 320, 240)

    result = check_image_quality(image_path)

    assert result["is_usable"] is False
    assert "Low image resolution" in result["issues"]


def test_blurry_image(tmp_path):
    image_path = tmp_path / "blurred.png"
    create_image(image_path, pattern="blurred")

    result = check_image_quality(image_path)

    assert result["is_usable"] is False
    assert "Image may be blurry" in result["issues"]


def test_dark_image(tmp_path):
    image_path = tmp_path / "dark.png"
    create_image(image_path, pattern="dark")

    result = check_image_quality(image_path)

    assert "Image may be too dark" in result["issues"]


def test_overexposed_image(tmp_path):
    image_path = tmp_path / "bright.png"
    create_image(image_path, pattern="bright")

    result = check_image_quality(image_path)

    assert "Image may be overexposed" in result["issues"]


def test_good_quality_image(tmp_path):
    image_path = tmp_path / "good.png"
    create_image(image_path, pattern="sharp")

    result = check_image_quality(image_path)

    assert result["is_usable"] is True
    assert result["issues"] == []
    assert result["width"] == 800
    assert result["height"] == 600
    assert result["file_name"] == "good.png"
