import xml.etree.ElementTree as ET
from pathlib import Path

ZONE_KEYWORDS = {
    # On ajoute "pare-chocs" tout court et "face avant"
    "front_bumper": ["front bumper", "pare-chocs avant", "pare-chocs", "face avant"], 
    "rear_bumper": ["rear bumper", "pare-chocs arrière"],
    "left_front_door": ["left door", "porte gauche"],
    "left_side": ["left side", "côté gauche"],
    "right_side": ["right side", "côté droit"],
    "hood": ["hood", "capot"],
    "roof": ["roof", "toit"],
    "windshield": ["windshield", "pare-brise"],
    "lamp": ["lamp", "phare"],
}

def extract_svg_text(svg_path: Path) -> str:
    """Extrait le texte des balises <title> et <desc> du SVG."""
    try:
        tree = ET.parse(svg_path)
        root = tree.getroot()
        texts = []
        for element in root.iter():
            tag = element.tag.split("}")[-1].lower()
            if tag in ("title", "desc") and element.text:
                texts.append(element.text.strip())
        return " ".join(texts).lower()
    except Exception:
        return ""

def detect_zone(text: str) -> str:
    """Détermine la zone du véhicule en fonction du texte extrait."""
    for zone, keywords in ZONE_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text:
                return zone
    return "unknown"

def detect_damage(svg_path: Path) -> bool:
    """Cherche si le SVG contient des éléments rouges (indiquant un dommage)."""
    try:
        tree = ET.parse(svg_path)
        root = tree.getroot()
        for elem in root.iter():
            fill = elem.attrib.get('fill', '').lower()
            style = elem.attrib.get('style', '').lower()
            # Si la couleur est rouge explicite
            if fill in ['red', '#ff0000', '#f00', 'rgb(255,0,0)'] or 'fill:red' in style or 'fill:#ff0000' in style:
                return True
        return False
    except Exception:
        return False

def analyze_svg(svg_path: Path) -> dict:
    """Fonction principale qui renvoie les résultats de l'analyse."""
    text = extract_svg_text(svg_path)
    
    # Si le texte dit "no damage", on force la détection à False
    if "no damage" in text or "no notable" in text:
        damage = False
    else:
        # Sinon on vérifie la présence de rouge
        damage = detect_damage(svg_path)
        
    zone = detect_zone(text)
    
    return {
        "text": text,
        "damage_detected": damage,
        "zone": zone,
        "severity": "high" if damage else "none"
    }