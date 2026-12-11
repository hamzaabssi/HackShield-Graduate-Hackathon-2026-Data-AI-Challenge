import re
from pathlib import Path


def load_contract(path):
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(path)

    text = path.read_text(encoding="utf-8")

    pattern = r"## Clause (C-\d+) - ([^\n]+)\n(.*?)(?=\n## Clause |\Z)"

    clauses = {}

    for match in re.finditer(pattern, text, re.DOTALL):
        clause_id, title, body = match.groups()

        clauses[clause_id] = {
            "clause_id": clause_id,
            "title": title.strip(),
            "text": body.strip(),
        }

    return clauses


def retrieve_clauses(clause_ids, contract_path):
    all_clauses = load_contract(contract_path)

    return [
        all_clauses[clause_id]
        for clause_id in clause_ids
        if clause_id in all_clauses
    ]


def add_contract_evidence(store, clauses):
    from vericlaim.evidence.store import add_evidence

    added = []

    for clause in clauses:
        clause_id = clause["clause_id"]

        evidence_id = f"ev-contract-{clause_id.lower()}"

        evidence = add_evidence(
            store=store,
            evidence_id=evidence_id,
            source_type="contract",
            claim=f"{clause['title']}: {clause['text']}",
            confidence=1.0,
            source_ref=f"auto-policy-synthetic.md:{clause_id}",
            attributes={
                "clause_id": clause_id,
                "title": clause["title"],
                "text": clause["text"],
            },
        )

        added.append(evidence)

    return added