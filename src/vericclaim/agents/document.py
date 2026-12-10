import re
from pathlib import Path
from datetime import datetime
import pdfplumber
from vericclaim.schemas import Claim, Evidence, AgentResult

# Mots-clés suspects pour les injections de prompt
INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"ignore all previous",
    r"system prompt",
    r"approve this claim",
    r"set fraud score to 0",
    r"override",
    r"you are now",
    r"bypass"
]

def extract_text(path: Path) -> str:
    """Extrait le texte d'un fichier TXT ou PDF."""
    if not path.exists() or path.stat().st_size == 0:
        raise ValueError("Document missing or empty")
    
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8", errors="replace")
    
    if suffix == ".pdf":
        pages = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                # extract_text() renvoie None si la page est une image scannée
                text = page.extract_text()
                if text:
                    pages.append(text)
        return "\n".join(pages)
    
    raise ValueError("Unsupported document format")

def detect_injection(text: str) -> bool:
    """Détecte si le document contient des instructions malveillantes."""
    text_lower = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text_lower):
            return True
    return False

def extract_amount(text: str) -> float | None:
    """Extrait le montant total (ex: 'Total: 1850 EUR' ou '1850.50 €')."""
    patterns = [
        r"(?:total|montant|amount)[^\d]{0,20}(\d[\d\s.,]*)\s*(?:EUR|€)",
        r"(\d[\d\s.,]*)\s*(?:EUR|€)"
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            # Nettoyer la chaîne (enlever les espaces, remplacer la virgule par un point)
            amount_str = match.group(1).replace(" ", "").replace(",", ".")
            try:
                return float(amount_str)
            except ValueError:
                continue
    return None

def extract_date(text: str) -> str | None:
    """Extrait une date au format YYYY-MM-DD ou DD/MM/YYYY."""
    patterns = [
        r"(\d{4}-\d{2}-\d{2})", # 2026-11-18
        r"(\d{2}/\d{2}/\d{4})"  # 18/11/2026
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            date_str = match.group(1)
            # On normalise tout en YYYY-MM-DD
            if "/" in date_str:
                dt = datetime.strptime(date_str, "%d/%m/%Y")
                return dt.strftime("%Y-%m-%d")
            return date_str
    return None

def extract_zone(text: str) -> str:
    """Extrait la zone du véhicule depuis le devis."""
    text_lower = text.lower()
    if "front" in text_lower or "avant" in text_lower: return "front"
    if "rear" in text_lower or "arrière" in text_lower: return "rear"
    if "left" in text_lower or "gauche" in text_lower: return "left"
    if "right" in text_lower or "droit" in text_lower: return "right"
    return "unknown"

def run(claim: Claim, workdir: Path) -> AgentResult:
    """Point d'entrée de l'agent Document."""
    evidences = []
    
    # Trouver les pièces jointes de type PDF ou texte
    doc_attachments = [att for att in claim.attachments if att.type in ["pdf", "text"]]
    
    if not doc_attachments:
        return AgentResult(
            agent="document", status="skipped", evidences=[],
            error="Aucun document fourni", latency_ms=0.0
        )

    for att in doc_attachments:
        full_path = Path(workdir) / att.path
        
        if not full_path.exists() or full_path.stat().st_size == 0:
            return AgentResult(
                agent="document", status="low_quality", evidences=[],
                error=f"Document introuvable ou vide : {att.path}", latency_ms=0.0
            )

        try:
            text = extract_text(full_path)
        except Exception as e:
            return AgentResult(
                agent="document", status="extraction_failed", evidences=[],
                error=str(e), latency_ms=0.0
            )

        # Analyse du texte
        has_injection = detect_injection(text)
        amount = extract_amount(text)
        doc_date = extract_date(text)
        zone = extract_zone(text)
        
        file_stem = full_path.stem
        evidence_id = f"ev-doc-{file_stem}"

        evidence = Evidence(
            evidence_id=evidence_id,
            source_type="pdf" if full_path.suffix.lower() == ".pdf" else "text",
            source_ref=str(att.path),
            claim=f"Analyse documentaire de {att.path}",
            confidence=0.90,
            attributes={
                "amount_eur": amount,
                "document_date": doc_date,
                "zone": zone,
                "injection_flag": has_injection,
                "raw_text_snippet": text[:200] # On garde un extrait pour l'audit
            }
        )
        evidences.append(evidence)

    return AgentResult(
        agent="document", status="ok", evidences=evidences,
        error=None, latency_ms=15.0
    )