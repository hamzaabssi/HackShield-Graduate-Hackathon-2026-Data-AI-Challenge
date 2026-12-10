"""Évaluation du pipeline sur le benchmark.
   Usage :
     python evaluation/run_eval.py --split dev
     python evaluation/run_eval.py --split test
     python evaluation/run_eval.py --split dev --split test
"""

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_ROOT / "src"))

from vericclaim.schemas import Claim, Attachment, FraudResult
from vericclaim.agents import vision, document, fraud
from evaluation.reference_arbiter import decide

def load_claim(claim_dir: Path) -> Claim:
    """Normalise le format nested généré par le benchmark vers le modèle plat."""
    data = json.loads((claim_dir / "claim.json").read_text(encoding="utf-8"))
    incident = data.get("incident", {})
    policy = data.get("policy") or {}
    attachments = [
        Attachment(type=a["type"], path=a["path"])
        for a in data.get("attachments", [])
    ]
    return Claim(
        claim_id=data["claim_id"],
        policy_id=data["policy_id"],
        incident_date=date.fromisoformat(incident["date"]),
        incident_type=incident.get("type", "collision"),
        description=incident.get("description", ""),
        declared_amount_eur=float(data["declared_amount_eur"]),
        declared_at=datetime.fromisoformat(data["declared_at"]) if data.get("declared_at") else None,
        attachments=attachments,
        policy=None,  # le vrai modèle Policy viendra d'A
    )


def run_pipeline(claim: Claim, workdir: Path) -> tuple[list, FraudResult, dict]:
    """Lance vision → document → fraud. Retourne (evidences, fraud_result, statuses)."""
    evidences, statuses = [], {}
    t0 = time.time()

    for name, mod in [("vision", vision), ("document", document)]:
        t = time.time()
        try:
            r = mod.run(claim, workdir)
            evidences.extend(r.evidences)
            statuses[name] = {"status": r.status, "latency_ms": r.latency_ms, "error": r.error}
        except Exception as e:
            statuses[name] = {"status": "error", "latency_ms": (time.time() - t) * 1000, "error": str(e)}

    t = time.time()
    try:
        fr = fraud.run(claim, evidences)
        statuses["fraud"] = {"status": "ok", "latency_ms": (time.time() - t) * 1000}
    except Exception as e:
        fr = FraudResult(score=0.0, signals=[], label="unknown")
        statuses["fraud"] = {"status": "error", "latency_ms": (time.time() - t) * 1000, "error": str(e)}

    statuses["total"] = {"latency_ms": (time.time() - t0) * 1000}
    return evidences, fr, statuses


def confusion_matrix(pred, true, labels):
    m = {t: {p: 0 for p in labels} for t in labels}
    for p, t in zip(pred, true):
        if t in m and p in m[t]:
            m[t][p] += 1
    return m


def per_class_prf(pred, true, labels):
    """Precision/Recall/F1 par classe."""
    out = {}
    for c in labels:
        tp = sum(1 for p, t in zip(pred, true) if p == c and t == c)
        fp = sum(1 for p, t in zip(pred, true) if p == c and t != c)
        fn = sum(1 for p, t in zip(pred, true) if p != c and t == c)
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        out[c] = {"precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
                  "support": sum(1 for t in true if t == c)}
    return out


def p95(values):
    if not values:
        return 0.0
    s = sorted(values)
    return s[int(0.95 * (len(s) - 1))]


def evaluate_split(split_name: str, manifest_path: Path, workdir: Path, benchmark_root: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    print(f"\n=== {split_name.upper()} ({len(manifest)} claims) ===")

    pred_labels = {"decision": [], "route": [], "fraud_label": []}
    true_labels = {"decision": [], "route": [], "fraud_label": []}
    per_scenario = defaultdict(lambda: {"n": 0, "decision_ok": 0, "fraud_ok": 0})
    fp_examples, fn_examples = [], []
    per_agent_latency = defaultdict(list)
    per_agent_status = defaultdict(Counter)
    failures = []

    for entry in manifest:
        claim_dir = benchmark_root / split_name / f"claim-{int(entry['claim_id'].split('-')[1]):04d}"
        try:
            claim = load_claim(claim_dir)
            evidences, fraud_result, statuses = run_pipeline(claim, workdir)
            decision = decide(claim, evidences, fraud_result)

            for agent, st in statuses.items():
                if "latency_ms" in st:
                    per_agent_latency[agent].append(st["latency_ms"])
                if "status" in st:
                    per_agent_status[agent][st["status"]] += 1

            pred_labels["decision"].append(decision["decision"])
            pred_labels["route"].append(decision["route"])
            pred_labels["fraud_label"].append(fraud_result.label)

            exp = entry["expected"]
            true_labels["decision"].append(exp["decision"])
            true_labels["route"].append(exp["route"])
            true_labels["fraud_label"].append(exp["fraud_label"])

            sc = entry["scenario"]
            per_scenario[sc]["n"] += 1
            per_scenario[sc]["decision_ok"] += int(decision["decision"] == exp["decision"])
            per_scenario[sc]["fraud_ok"] += int(fraud_result.label == exp["fraud_label"])

            # FP/FN pour "fraud_label == high" (le signal qui compte)
            if fraud_result.label == "high" and exp["fraud_label"] != "high":
                fp_examples.append({"claim_id": claim.claim_id, "scenario": sc,
                                    "predicted": fraud_result.label, "expected": exp["fraud_label"],
                                    "signals": [s.code for s in fraud_result.signals]})
            if fraud_result.label != "high" and exp["fraud_label"] == "high":
                fn_examples.append({"claim_id": claim.claim_id, "scenario": sc,
                                    "predicted": fraud_result.label, "expected": exp["fraud_label"],
                                    "signals": [s.code for s in fraud_result.signals]})
        except Exception as e:
            failures.append({"claim_id": entry["claim_id"], "error": str(e)})

    n = len(pred_labels["decision"])
    fraud_classes = ["low", "medium", "high", "unknown"]

    return {
        "split": split_name,
        "n_claims": n,
        "failures": len(failures),
        "failure_examples": failures[:5],
        "accuracy": {
            "decision": round(sum(p == t for p, t in zip(pred_labels["decision"], true_labels["decision"])) / n, 4) if n else 0.0,
            "route": round(sum(p == t for p, t in zip(pred_labels["route"], true_labels["route"])) / n, 4) if n else 0.0,
            "fraud_label": round(sum(p == t for p, t in zip(pred_labels["fraud_label"], true_labels["fraud_label"])) / n, 4) if n else 0.0,
        },
        "fraud_per_class": per_class_prf(pred_labels["fraud_label"], true_labels["fraud_label"], fraud_classes),
        "confusion_fraud_label": confusion_matrix(pred_labels["fraud_label"], true_labels["fraud_label"], fraud_classes),
        "confusion_decision": confusion_matrix(pred_labels["decision"], true_labels["decision"],
                                                ["covered", "not_covered", "undetermined"]),
        "per_scenario": {k: {**v, "decision_acc": round(v["decision_ok"] / v["n"], 3),
                             "fraud_acc": round(v["fraud_ok"] / v["n"], 3)}
                         for k, v in per_scenario.items()},
        "latency_ms": {
            agent: {"mean": round(sum(v) / len(v), 1) if v else 0.0, "p95": round(p95(v), 1), "n": len(v)}
            for agent, v in per_agent_latency.items()
        },
        "agent_status_counts": {a: dict(c) for a, c in per_agent_status.items()},
        "fp_examples_fraud_high": fp_examples[:5],
        "fn_examples_fraud_high": fn_examples[:5],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--split", action="append", default=None, choices=["dev", "test"])
    p.add_argument("--benchmark-root", type=Path, default=Path("data/benchmark"))
    p.add_argument("--workdir", type=Path, default=Path("data/benchmark"))
    p.add_argument("--out", type=Path, default=Path("results/eval"))
    args = p.parse_args()

    splits = args.split or ["dev"]
    args.out.mkdir(parents=True, exist_ok=True)

    for split in splits:
        split_workdir = args.benchmark_root / split
        result = evaluate_split(split, args.benchmark_root / f"manifest_{split}.json",
                                split_workdir, args.benchmark_root)
        out_path = args.out / f"metrics_{split}.json"
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

        print(f"\n[{split.upper()}] Résultats :")
        print(f"  Decision accuracy : {result['accuracy']['decision']:.2%}")
        print(f"  Route accuracy    : {result['accuracy']['route']:.2%}")
        print(f"  Fraud accuracy    : {result['accuracy']['fraud_label']:.2%}")
        print(f"  Latence totale    : mean={result['latency_ms'].get('total', {}).get('mean', 0):.0f}ms "
              f"p95={result['latency_ms'].get('total', {}).get('p95', 0):.0f}ms")
        print(f"  Failures          : {result['failures']}")
        print(f"  Écrit dans        : {out_path}")


if __name__ == "__main__":
    main()