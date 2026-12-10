import cv2
import numpy as np
from pathlib import Path
from vericclaim.schemas import Claim, Evidence, AgentResult
from .vision_svg import analyze_svg


def check_image_quality(image_path: Path):
    """Vérifie le flou et la luminosité d'une image (PNG/JPG).
    Retourne (is_valid, blur_variance, brightness, quality_score)."""
    image = cv2.imread(str(image_path))
    if image is None:
        return False, 0.0, 0.0, 0.0

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # 1. Détection du flou (Laplacian)
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    is_sharp = variance >= 50.0

    # 2. Détection de la luminosité
    brightness = float(np.mean(gray))
    is_well_lit = 30.0 <= brightness <= 220.0

    is_valid = is_sharp and is_well_lit
    quality_score = min(1.0, max(0.0, (variance - 50.0) / 150.0 + 0.5)) if is_sharp else 0.2

    return is_valid, variance, brightness, quality_score


def run(claim: Claim, workdir: Path) -> AgentResult:
    evidences = []

    # 1. Trouver les pièces jointes de type image
    image_attachments = [att for att in claim.attachments if att.type == "image"]

    if not image_attachments:
        return AgentResult(
            agent="vision", status="skipped", evidences=[],
            error="Aucune image fournie pour ce claim", latency_ms=0.0,
        )

    # 2. Traiter chaque image
    for att in image_attachments:
        full_path = Path(workdir) / att.path

        # 3. Vérifier existence + taille
        if not full_path.exists() or full_path.stat().st_size == 0:
            return AgentResult(
                agent="vision", status="low_quality", evidences=[],
                error=f"Fichier introuvable ou vide : {att.path}", latency_ms=0.0,
            )

        # 4. SVG -> adaptateur déterministe
        if full_path.suffix.lower() == ".svg":
            svg_result = analyze_svg(full_path)
            if "error" in svg_result:
                return AgentResult(
                    agent="vision", status="low_quality", evidences=[],
                    error=f"SVG illisible : {att.path}", latency_ms=5.0,
                )
            file_stem = full_path.stem
            evidence_id = f"ev-image-{file_stem}"

            evidence = Evidence(
                evidence_id=evidence_id,
                source_type="image",
                source_ref=str(att.path),
                claim=f"Analyse SVG de {att.path}",
                confidence=0.95,
                attributes={
                    "zone": svg_result["zone"],
                    "severity": svg_result["severity"],
                    "damage_present": svg_result["damage_detected"],
                    "area_ratio": 0.0,
                    "quality": 0.95,
                },
            )
            evidences.append(evidence)

        # 5. Image raster -> contrôle qualité
                # 5. Image raster → contrôle qualité + YOLO
        elif full_path.suffix.lower() in [".png", ".jpg", ".jpeg"]:
            is_valid, blur_var, brightness, quality_score = check_image_quality(full_path)
            if not is_valid:
                return AgentResult(
                    agent="vision", status="low_quality", evidences=[],
                    error=f"Image de mauvaise qualité (flou: {blur_var:.1f}, lum: {brightness:.1f}): {att.path}",
                    latency_ms=10.0,
                )

            # Tenter YOLO (fallback si modèle absent — le plan exige que YOLO soit optionnel)
            try:
                from .vision_yolo import VehicleDamageDetector
                detector = VehicleDamageDetector()
                yolo_result = detector.predict(full_path)
                method = "yolov8n_seg_vehide"
            except (FileNotFoundError, ImportError) as e:
                # Modèle absent → on retourne une preuve minimale, jamais un crash
                yolo_result = {
                    "damage_present": False,
                    "zone": "unknown",
                    "severity": "unknown",
                    "area_ratio": 0.0,
                    "quality": quality_score,
                    "detected_classes": [],
                }
                method = "raster_no_yolo"

            evidence = Evidence(
                evidence_id=f"ev-image-{full_path.stem}",
                source_type="image",
                source_ref=str(att.path),
                claim=f"YOLO detection on {att.path}",
                confidence=float(yolo_result["quality"]),
                attributes={
                    "zone": yolo_result["zone"],
                    "severity": yolo_result["severity"],
                    "damage_present": yolo_result["damage_present"],
                    "area_ratio": yolo_result["area_ratio"],
                    "quality": quality_score,
                    "method": method,
                    "detected_classes": yolo_result.get("detected_classes", []),
                },
            )
            evidences.append(evidence)

    status = "ok" if evidences else "skipped"
    return AgentResult(
        agent="vision", status=status, evidences=evidences,
        error=None, latency_ms=10.0,
    )