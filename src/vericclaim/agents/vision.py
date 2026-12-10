import cv2
import numpy as np
from pathlib import Path
from vericclaim.schemas import Claim, Evidence, AgentResult
from .vision_svg import analyze_svg

def check_image_quality(image_path: Path):
    """
    Vérifie le flou et la luminosité d'une image (PNG/JPG).
    Retourne (is_valid, blur_variance, brightness, quality_score).
    """
    image = cv2.imread(str(image_path))
    if image is None:
        return False, 0.0, 0.0, 0.0 # Impossible de lire l'image
        
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # 1. Détection du flou (Laplacian)
    variance = cv2.Laplacian(gray, cv2.CV_64F).var()
    is_sharp = variance >= 50.0  # Seuil initial à calibrer
    
    # 2. Détection de la luminosité
    brightness = np.mean(gray)
    is_well_lit = 30.0 <= brightness <= 220.0 # Évite le noir complet et la surexposition
    
    is_valid = is_sharp and is_well_lit
    
    # Calcul d'un score de qualité simple entre 0.0 et 1.0
    quality_score = min(1.0, max(0.0, (variance - 50.0) / 150.0 + 0.5)) if is_sharp else 0.2
    
    return is_valid, variance, brightness, quality_score

def run(claim: Claim, workdir: Path) -> AgentResult:
    evidences = []
    
    # 1. Trouver les pièces jointes de type image
    image_attachments = [att for att in claim.attachments if att.type == "image"]
    
    if not image_attachments:
        return AgentResult(
            agent="vision", status="skipped", evidences=[],
            error="Aucune image fournie pour ce claim", latency_ms=0.0
        )

    # 2. Traiter chaque image
    for att in image_attachments:
        full_path = Path(workdir) / att.path
        
        # Vérifier si le fichier existe (gestion des perturbations)
        if not full_path.exists() or full_path.stat().st_size == 0:
            return AgentResult(
                agent="vision", status="low_quality", evidences=[],
                error=f"Fichier introuvable ou vide : {att.path}", latency_ms=0.0
            )
            
        # 3. Traitement selon le type de fichier
        if full_path.suffix.lower() == ".svg":
            # Pour les SVG (cas synthétiques), on bypasse OpenCV
            svg_result = analyze_svg(full_path)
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
                    "quality": 0.95 # Un SVG est toujours net
                }
            )
            evidences.append(evidence)
            
        elif full_path.suffix.lower() in [".png", ".jpg", ".jpeg"]:
            # 4. Vérification de la qualité pour les images réelles
            is_valid, blur_var, brightness, quality_score = check_image_quality(full_path)
            
            if not is_valid:
                # Si l'image est floue ou sombre, on s'arrête et on signale low_quality
                return AgentResult(
                    agent="vision", 
                    status="low_quality", 
                    evidences=[],
                    error=f"Image de mauvaise qualité (flou: {blur_var:.1f}, lum: {brightness:.1f}): {att.path}",
                    latency_ms=10.0
                )
                
            # (Pour l'instant, on crée une fausse preuve pour les images réelles)
            # Plus tard, ce sera ici qu'on appellera YOLO
            file_stem = full_path.stem
            evidence = Evidence(
                evidence_id=f"ev-image-{file_stem}",
                source_type="image",
                source_ref=str(att.path),
                claim=f"Analyse raster de {att.path}",
                confidence=quality_score,
                attributes={
                    "zone": "unknown", # YOLO le remplira plus tard
                    "severity": "unknown",
                    "damage_present": False, # Valeur temporaire
                    "area_ratio": 0.0,
                    "quality": quality_score
                }
            )
            evidences.append(evidence)
        else:
            # Autres types d'images non gérés
            pass

    status = "ok" if evidences else "skipped"
    
    return AgentResult(
        agent="vision", status=status, evidences=evidences,
        error=None, latency_ms=10.0
    )