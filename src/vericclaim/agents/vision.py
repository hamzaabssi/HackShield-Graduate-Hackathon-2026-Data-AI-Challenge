from pathlib import Path
from vericclaim.schemas import Claim, Evidence, AgentResult
from .vision_svg import analyze_svg

def run(claim: Claim, workdir: Path) -> AgentResult:
    """
    Point d'entrée de l'agent Vision.
    Reçoit un Claim et renvoie un AgentResult contenant les Evidence.
    """
    evidences = []
    
    # 1. Trouver les pièces jointes de type image
    image_attachments = [att for att in claim.attachments if att.type == "image"]
    
    if not image_attachments:
        return AgentResult(
            agent="vision",
            status="skipped",
            evidences=[],
            error="Aucune image fournie pour ce claim",
            latency_ms=0.0
        )

    # 2. Traiter chaque image
    for idx, att in enumerate(image_attachments):
        # Résolution du chemin (on suppose que le chemin est relatif au workdir)
        full_path = Path(workdir) / att.path
        
        # 3. Vérifier si le fichier existe (gestion des perturbations)
        if not full_path.exists() or full_path.stat().st_size == 0:
            return AgentResult(
                agent="vision",
                status="low_quality",
                evidences=[],
                error=f"Fichier introuvable ou vide : {att.path}",
                latency_ms=0.0
            )
            
        # 4. Traiter le SVG (si c'est un SVG)
        if full_path.suffix.lower() == ".svg":
            svg_result = analyze_svg(full_path)
            
            # 5. Créer l'objet Evidence selon le schéma de A
            evidence = Evidence(
                evidence_id=f"ev-image-{claim.claim_id.lower()}-{idx+1:02d}",
                source_type="image",
                source_ref=str(att.path),
                claim=f"Analyse de l'image {att.path}",
                confidence=0.95 if svg_result["damage_detected"] else 0.80,
                attributes={
                    "zone": svg_result["zone"],
                    "damage_detected": svg_result["damage_detected"],
                    "severity": svg_result["severity"],
                    "method": "svg_adapter_v1",
                    "raw_text": svg_result["text"]
                }
            )
            evidences.append(evidence)
        else:
            # Si ce n'est pas un SVG, on met un statut "skipped" pour l'instant
            # (Plus tard, ce sera ici qu'on appellera YOLO)
            pass

    # 6. Retourner le résultat final
    status = "ok" if evidences else "skipped"
    
    return AgentResult(
        agent="vision",
        status=status,
        evidences=evidences,
        error=None,
        latency_ms=5.0 # Valeur factice pour l'instant
    )