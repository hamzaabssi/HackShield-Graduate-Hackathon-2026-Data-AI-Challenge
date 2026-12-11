
def estimate_severity(detection, image_width, image_height):
    """
    Estimate damage severity using damage type and
    the relative area occupied by its bounding box.

    This is a preliminary rule-based estimate,
    not a trained severity prediction.
    """

    class_name = detection["class_name"]
    x1, y1, x2, y2 = detection["bbox"]

    # Calculate damage bounding-box area
    damage_area = max(0, x2 - x1) * max(0, y2 - y1)

    # Calculate percentage of the image occupied by damage
    image_area = image_width * image_height

    if image_area <= 0:
        raise ValueError("Image dimensions must be positive.")

    area_ratio = damage_area / image_area

    # Damage types considered potentially serious
    serious_damage_types = {
        "be_den",
        "mat_bo_phan",
        "thung",
        "vo_kinh"
    }

    # Preliminary severity rules
    if class_name in serious_damage_types or area_ratio >= 0.15:
        severity = "high"

    elif area_ratio >= 0.05:
        severity = "medium"

    else:
        severity = "low"

    return {
        "severity": severity,
        "damage_area": round(damage_area, 2),
        "area_ratio": round(area_ratio, 4)
    }
