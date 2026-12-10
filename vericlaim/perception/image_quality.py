
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageStat


SUPPORTED_FORMATS = {".jpg", ".jpeg", ".png", ".webp"}


def check_image_quality(image_path):
    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    if image_path.suffix.lower() not in SUPPORTED_FORMATS:
        raise ValueError("Unsupported image format.")

    # Load image
    image = Image.open(image_path).convert("RGB")
    width, height = image.size
    file_size_mb = image_path.stat().st_size / (1024 * 1024)

    # Convert to grayscale for image analysis
    gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)

    # Average brightness
    brightness = float(np.mean(gray))

    # Blur estimation using Laplacian variance
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    # Quality checks
    issues = []

    if width < 640 or height < 480:
        issues.append("Low image resolution")

    if brightness < 40:
        issues.append("Image may be too dark")
    elif brightness > 220:
        issues.append("Image may be overexposed")

    if blur_score < 50:
        issues.append("Image may be blurry")

    return {
        "file_name": image_path.name,
        "width": width,
        "height": height,
        "file_size_mb": round(file_size_mb, 2),
        "brightness": round(brightness, 2),
        "blur_score": round(blur_score, 2),
        "is_usable": len(issues) == 0,
        "issues": issues
    }
