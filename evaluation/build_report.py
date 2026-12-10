"""Génère les sections chiffrées du rapport à partir des JSON réels."""
import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
EVAL = ROOT / "results" / "eval"


def load(split):
    p = EVAL / f"metrics_{split}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def fmt_matrix(matrix, labels):
    header = "| True \\ Pred | " + " | ".join(labels) + " |"
    sep = "|---" * (len(labels) + 1) + "|"
    rows = [header, sep]
    for true_label in labels:
        row = [f"**{true_label}**"]
        for pred_label in labels:
            row.append(str(matrix.get(true_label, {}).get(pred_label, 0)))
        rows.append("| " + " | ".join(row) + " |")
    return "\n".join(rows)


def fmt_table(d, key_order, key_labels=None):
    key_labels = key_labels or {}
    lines = ["| Scenario | N | Decision acc | Fraud acc |", "|---|---|---|---|"]
    for k in key_order:
        if k not in d:
            continue
        v = d[k]
        lines.append(f"| {k} | {v['n']} | {v['decision_acc']:.1%} | {v['fraud_acc']:.1%} |")
    return "\n".join(lines)


def fmt_latency(lat):
    lines = ["| Agent | mean (ms) | p95 (ms) | n |", "|---|---|---|---|"]
    for agent in ["total", "vision", "document", "fraud"]:
        if agent in lat:
            v = lat[agent]
            lines.append(f"| {agent} | {v['mean']:.1f} | {v['p95']:.1f} | {v['n']} |")
    return "\n".join(lines)


def fmt_prf(d):
    lines = ["| Class | Precision | Recall | F1 | Support |", "|---|---|---|---|---|"]
    for cls in ["low", "medium", "high", "unknown"]:
        if cls in d:
            v = d[cls]
            lines.append(f"| {cls} | {v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.3f} | {v['support']} |")
    return "\n".join(lines)


def fmt_fpfn(examples, kind):
    if not examples:
        return f"_Aucun {kind} dans ce split._"
    lines = ["| Claim | Scenario | Predicted | Expected | Signals |", "|---|---|---|---|---|"]
    for e in examples:
        sigs = ", ".join(e.get("signals", [])) or "—"
        lines.append(f"| {e['claim_id']} | {e['scenario']} | {e['predicted']} | {e['expected']} | {sigs} |")
    return "\n".join(lines)


def build_section(split):
    m = load(split)
    scenarios_order = ["clean", "excluded_mechanical", "estimate_before_incident",
                       "amount_mismatch", "missing_estimate", "missing_damage_image",
                       "no_damage_visible", "late_reporting", "policy_edge",
                       "doc_injection", "high_amount", "corrupt_file",
                       "deleted_attachment", "multi_signal_fraud"]
    
    return f"""
### {split.upper()} — {m['n_claims']} claims

**Overall metrics:**

| Metric | Value |
|---|---|
| Decision accuracy | **{m['accuracy']['decision']:.2%}** |
| Route accuracy | **{m['accuracy']['route']:.2%}** |
| Fraud label accuracy | **{m['accuracy']['fraud_label']:.2%}** |
| Failures | {m['failures']} |

**Per-scenario breakdown:**

{fmt_table(m['per_scenario'], scenarios_order)}

**Fraud P/R/F1 per class:**

{fmt_prf(m['fraud_per_class'])}

**Fraud label confusion matrix:**

{fmt_matrix(m['confusion_fraud_label'], ['low', 'medium', 'high', 'unknown'])}

**Decision confusion matrix:**

{fmt_matrix(m['confusion_decision'], ['covered', 'not_covered', 'undetermined'])}

**Latency per agent:**

{fmt_latency(m['latency_ms'])}

**False positives (fraud high predicted, was not high):**

{fmt_fpfn(m['fp_examples_fraud_high'], 'FP')}

**False negatives (fraud high missed):**

{fmt_fpfn(m['fn_examples_fraud_high'], 'FN')}
"""


if __name__ == "__main__":
    parts = [build_section("dev"), build_section("test")]
    out = ROOT / "docs" / "report" / "auto_metrics.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n\n---\n\n".join(parts), encoding="utf-8")
    print(f"[OK] Écrit : {out}")
    print(f"[OK] Longueur : {len(out.read_text())} chars")