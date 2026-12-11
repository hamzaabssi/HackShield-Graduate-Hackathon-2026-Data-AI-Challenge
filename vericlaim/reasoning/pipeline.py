
from pathlib import Path

from vericlaim.evidence.store import create_store, save_store
from vericlaim.documents.processor import process_repair_estimate
from vericlaim.perception.processor import process_damage_image
from vericlaim.evidence.fraud_adapter import process_fraud

from vericlaim.reasoning.claim_loader import load_claims
from vericlaim.reasoning.form_agent import process_form
from vericlaim.reasoning.contract_rag import (
    retrieve_clauses,
    add_contract_evidence,
)
from vericlaim.reasoning.consistency_auditor import audit_consistency
from vericlaim.reasoning.decision_engine import make_decision
from vericlaim.reasoning.citation_validator import validate_citations
from vericlaim.reasoning.letter_generator import generate_letter

import svg2png_py


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATASET_DIR = PROJECT_ROOT / "data" / "synthetic-dataset"
SAMPLE_DIR = PROJECT_ROOT / "data" / "sample-claim"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
MODEL_PATH = PROJECT_ROOT / "models" / "best.pt"

CLAIMS_PATH = DATASET_DIR / "claims.json"
POLICIES_PATH = DATASET_DIR / "policies.json"
CONTRACT_PATH = DATASET_DIR / "contracts" / "auto-policy-synthetic.md"


def convert_svg_to_png(svg_path):
    svg_path = Path(svg_path)

    font_db = svg2png_py.FontDatabase.system()
    svg_content = svg_path.read_text(encoding="utf-8")
    png_content = svg2png_py.svg_to_png(svg_content, font_db)

    png_path = OUTPUT_DIR / f"{svg_path.stem}.png"
    png_path.write_bytes(png_content)

    print(f"[INFO] SVG converted: {png_path.name}")
    return png_path


def run_pipeline():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("\n========== LOADING DATASET ==========")

    claims_data = load_claims(CLAIMS_PATH, POLICIES_PATH)
    print(f"Loaded {len(claims_data)} claims.")

    results = []

    for item in claims_data:
        claim = item["claim"]
        policy = item["policy"]
        incident_date = item["incident_date"]

        claim_id = claim["claim_id"]

        print("\n=======================================================")
        print(f"PROCESSING CLAIM: {claim_id}")
        print("=======================================================")

        store = create_store(claim_id)

        print("\n[1/7] Processing claim form...")
        process_form(store, claim, policy)

        print("\n[2/7] Processing attachments...")

        for attachment in claim.get("attachments", []):
            attachment_path = (SAMPLE_DIR / attachment).resolve()

            # Resolve dataset references such as ../sample-claim/file.svg
            if not attachment_path.exists():
                attachment_path = (DATASET_DIR / attachment).resolve()

            if not attachment_path.exists():
                print(f"[WARNING] Attachment not found: {attachment}")
                continue

            suffix = attachment_path.suffix.lower()

            try:
                if suffix in [".pdf", ".txt"]:
                    print(f"[INFO] Processing: {attachment_path.name}")
                    process_repair_estimate(store, attachment_path)

                elif suffix in [".jpg", ".jpeg", ".png"]:
                    print(f"[INFO] Processing: {attachment_path.name}")
                    process_damage_image(
                        store,
                        attachment_path,
                        MODEL_PATH
                    )

                elif suffix == ".svg":
                    print(f"[INFO] Converting SVG: {attachment_path.name}")
                    png_path = convert_svg_to_png(attachment_path)

                    process_damage_image(
                        store,
                        png_path,
                        MODEL_PATH
                    )

                else:
                    print(f"[WARNING] Unsupported attachment: {attachment_path.name}")

            except Exception as exc:
                print(f"[ERROR] Attachment processing failed: {exc}")

        print("\n[3/7] Retrieving contract clauses...")
        clauses = retrieve_clauses(
            ["C-01", "C-02", "C-03", "C-04", "C-05"],
            CONTRACT_PATH
        )
        add_contract_evidence(store, clauses)

        print("\n[4/7] Running fraud analysis...")
        process_fraud(
            store,
            incident_date=incident_date,
            incident_type=claim["incident"]["type"],
            description=claim["incident"]["description"],
            declared_amount_eur=claim["estimated_amount_eur"],
            declared_at=claim.get("declared_at")
        )

        print("\n[5/7] Checking consistency...")
        audit_consistency(store)

        print("\n[6/7] Generating decision...")
        decision = make_decision(store)

        print("\n[7/7] Validating citations...")
        citations_valid = validate_citations(decision, store)

        evidence_path = OUTPUT_DIR / f"{claim_id}-evidence.json"
        save_store(store, evidence_path)

        letter_path = generate_letter(
            claim_id,
            decision,
            output_dir=OUTPUT_DIR
        )

        print("\nClaim completed.")
        print("Decision:", decision)
        print("Citations valid:", citations_valid)
        print("Evidence:", evidence_path)
        print("Letter:", letter_path)

        results.append({
            "claim_id": claim_id,
            "decision": decision,
            "citations_valid": citations_valid
        })

    print("\n\n=======================================================")
    print("FINAL PIPELINE RESULTS")
    print("=======================================================")

    for item in results:
        print(f"\nClaim: {item['claim_id']}")
        print("Coverage:", item["decision"]["coverage_decision"])
        print("Route:", item["decision"]["route"])
        print("Citations valid:", item["citations_valid"])

    print("\nAll claims processed.")
    return results


if __name__ == "__main__":
    run_pipeline()
