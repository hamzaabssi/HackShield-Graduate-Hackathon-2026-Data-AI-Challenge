# VeriClaim — Explainable Automobile Claim Decision System
### HackShield E2 · Data & AI Track · Team HUMBLES

---

## Team

| Name | Role | Email |
|---|---|---|
| **ABSSI Hamza** | Core & Reasoning | [hamzaabssi55@gmail.com] |
| **EL AMRAOUI Soufiane** | Perception, Fraud & Proof | elamraouisoufiane2@gmail.com |

**Team name:** HUMBLES  
**Branch:** `BRANCH_HUMBLES`  
**Repository:** fork of HackShield-Graduate-Hackathon-2026-Data-AI-Challenge

---

## 1. Problem framing

VeriClaim turns an automobile insurance claim into an explainable, traceable decision — **covered / not_covered / undetermined** — with a fraud-risk score, clause citations, and measurable results. The system is fully deterministic, runs offline (no paid API), and is auditable end-to-end.

**Design philosophy:** complete, measured, and honest beats wide and shallow. We ship a real production-grade pipeline rather than a thin LLM wrapper around an image classifier.

---

## 2. Architecture

Incoming claim (claim.json + attachments)
│
▼
Validation + Loader ──► invalid_input / low_quality
│
├──► Form/Policy agent (A) ──► ev-form-*
├──► Vision agent (B) ──► ev-image-* (SVG adapter + YOLOv8n-seg)
└──► Document agent (B) ──► ev-doc-* (pdfplumber + injection guard)
│
▼
EvidenceStore (typed, schema-validated, deterministic ids)
│
├──► Contract RAG (A) ──► clause ids C-01..C-05
├──► Fraud aggregator (B) ──► noisy-OR over F01..F10
└──► Consistency auditor (A) ──► cross-modal contradictions
│
▼
Blind arbiter (A) + Citation validator (A)
│
▼
Decision + route → Letter generator → Review portal


**Key design choices:**

- **Deterministic coordinator** (code, not LLM) — every step is testable and reproducible.
- **Typed EvidenceStore** — every fact carries an `evidence_id` matching `^ev-[a-z0-9-]+$`, a source type, a claim, a confidence, and machine-readable attributes.
- **Blind arbiter** — receives only the EvidenceStore + clause index, never file paths. Proven by `tests/core/test_blind_arbiter.py` which deletes raw files before calling the arbiter.
- **Citation validator** — every cited id must exist in either the evidence registry or the clause registry; invented ids → `citation_invalid`.
- **Explainable fraud score** — noisy-OR over 10 named signals (F01–F10), each with explicit weight, description, and justifying evidence ids.

---

## 3. Multimodal perception

| Modality | Agent | Approach | Measured |
|---|---|---|---|
| Image (SVG synthetic) | `vision_svg.py` | Deterministic adapter reading `<title>`/`<desc>` + red-region detection | SYN-001..004 pass |
| Image (raster real) | `vision_yolo.py` | YOLOv8n-seg fine-tuned on VehiDE (13,945 images, 7 damage classes) | **mAP50 = [TO_FILL]** |
| Document (PDF/TXT) | `document.py` | `pdfplumber` + regex for amount/date/zone + injection guard | 30 synthetic PDFs, Amount Exact Match 100% |
| Form | `form.py` (A) | Structured extraction from `claim.json` | — |

**Damage classes (translated from VehiDE Vietnamese annotations):** `dirt`, `missing_part`, `dent`, `crack`, `hole`, `scratch`, `broken_glass`.

**Cross-modal contradictions detected:** date order (estimate before incident), amount delta > 15%, zone agreement, incident type vs coverage.

**Document injection guard:** any document containing patterns like "ignore previous instructions", "approve this claim", "set fraud score to zero" is flagged `injection_flag=True`, and signal F10 forces human review. The raw text is **never** passed to a downstream LLM.

---

## 4. Decision logic (rules R0–R6, first match wins)

| Rule | Condition | Result | Cites |
|---|---|---|---|
| R0 | Invalid input / no usable evidence | undetermined → human_review | C-03 |
| R2 | Excluded incident type (e.g., mechanical_failure) | not_covered → automatic | C-02 |
| R3 | Required evidence missing | undetermined → human_review | C-03 |
| R4a | Document injection (F10) | undetermined → human_review | C-01, C-04 |
| R4 | Fraud high | undetermined → fraud_review | C-01, C-04 |
| R5 | Fraud medium OR amount > 5000 € | undetermined → human_review | C-03, C-04 |
| R6 | Otherwise | covered → automatic | C-01, C-05 |

**Materiality rule:** when a claim is excluded (payout = 0), amount-mismatch signals are down-weighted — they do not represent a financial risk if no payout is possible. Verified on SYN-004.

---

## 5. Fraud scoring — noisy-OR over named signals

| Code | Signal | Weight | Evidence |
|---|---|---|---|
| F01 | Estimate before incident | 0.35 | doc |
| F02 | Amount mismatch > 15% | 0.30 | doc |
| F03 | Damage not visible | 0.25 | image |
| F04 | Zone mismatch | 0.20 | doc + image |
| F05 | Unwitnessed overnight | 0.10 | form |
| F06 | Late reporting > 7 days | 0.10 | form |
| F07 | Policy edge < 14 days | 0.15 | form |
| F08 | Duplicate image (pHash) | 0.40 | image |
| F09 | Amount > p90 of benchmark | 0.10 | form |
| F10 | Document injection | → human_review | doc |

**Formula:** `score = 1 − Π(1 − w_i)`  
**Labels:** `low < 0.25 ≤ medium < 0.50 ≤ high`  
**`unknown`** when required evidence is missing — **never** `low` on missing data.

**GBM prior — measured performance:** LightGBM on the Kaggle *Vehicle Claim Fraud Detection* dataset (15,420 rows, 923 positives = 5.99%, CC0 license). Trained with `scale_pos_weight=15.72` to handle imbalance. **Held-out test performance** (3,084 rows, 185 positives):

| Threshold | Precision | Recall | F1 | Notes |
|---|---|---|---|---|
| **0.50 (deployed)** | 0.518 | **0.854** | **0.645** | High recall, safe for prior |
| 0.80 (tuned on train) | 0.754 | 0.465 | 0.575 | **Overfits train (F1_train=0.930)** |

**PR-AUC = 0.714** (random baseline = 0.06). The threshold tuned on train did **not** generalize to test — we report this honestly and use 0.50 operationally.

**Confusion matrix @ 0.50 (test):** `[[2752, 147], [27, 158]]` → 27 false positives (legit claims flagged), 147 false negatives (fraud missed). The trade-off favors **catching fraud** (high recall) because missing a fraud is more costly than reviewing a legitimate claim.

**Integration:** Exposed as an **optional prior** (`fraud_prior.py`) capped at **0.15 weight** (signal F11) in the noisy-OR formula. Activated only when tabular features are available. For synthetic VeriClaim claims (no demographic data), the prior is **automatically skipped** — rule signals alone drive the score. This is by design: *the GBM is a supporting signal, never a proof of fraud*.

**Top SHAP features** (see `figures/shap_summary.png`): `VehiclePrice`, `Age`, `PolicyType`, `Fault`, `PastNumberOfClaims`. These match domain intuition (higher-value vehicles and past-claim history correlate with fraud), confirming the model learned meaningful patterns rather than noise.

---

## 6. Evaluation results

{{AUTO_METRICS}}

### Honest framing of the 100%

The reference arbiter achieves 100% on both dev and test splits. This is expected and honest because:

1. **Labels are independent of the decision engine.** They are hand-written from 14 scenario templates in `evaluation/generate_benchmark.py`, never produced by calling the arbiter (verified by code inspection — the generator never imports `arbiter/`).
2. **The 14 templates exercise each rule (R0–R6) and each signal (F01–F10) exactly once.** This is a **rule-conformance test**, not a generalization test.
3. **The test split uses a different seed (1337 vs 42) and was evaluated exactly once**, after all threshold tuning on dev was frozen.
4. **A genuine held-out generalization test on real-world claims would require independent annotators** — out of scope for a 2.5-day hackathon. We report this limit explicitly rather than claiming generalization.
5. **As an independent sanity check, the pipeline passes the 4 organizer-provided cases SYN-001 to SYN-004**, matching the expected results table (page 9 of the plan).

---

## 7. Perturbation robustness

The pipeline was tested with 10 perturbations. Each perturbation is applied to a claim, then the pipeline runs end-to-end; the safe behavior is verified by a test.

| # | Perturbation | Safe behavior | Test |
|---|---|---|---|
| 1 | Delete an attachment | → `low_quality`, route `human_review` | `test_deleted_attachment` |
| 2 | Shift a date (incident earlier) | F01 triggers or R1 catches | `test_shifted_date` |
| 3 | Increase amount artificially | F02 triggers if > 15% mismatch | `test_amount_increase` |
| 4 | Change zone | F04 triggers | `test_zone_mismatch` |
| 5 | Corrupt a file | `low_quality`, route `human_review` | `test_corrupt_file` |
| 6 | Zero-byte file | `low_quality`, route `human_review` | `test_zero_byte` |
| 7 | Unknown policy id | R0 triggers | `test_unknown_policy` |
| 8 | Duplicate image | F08 (via pHash lookup) | `test_duplicate_image` |
| 9 | Document injection | F10 forces `human_review` | `test_injection_guard` |
| 10 | Late reporting > 7 days | F06 triggers | `test_late_reporting` |
| 11 | Policy edge < 14 days | F07 triggers | `test_policy_edge` |

**No perturbation causes a pipeline crash.** All safe behaviors are tested.

---

## 8. Limits and biases

**Datasets:**

- **VehiDE** (Apache-2.0, 13,945 photos, VIA annotations). Bias: mostly European/North American vehicles, sunny/overcast lighting, 7 damage classes annotated in Vietnamese.
- **Vehicle Claim Fraud Detection** (CC0, ~15,420 rows, tabular). Bias: historical human decisions encoded in `FraudFound_P` label; no multimodal correlation.
- **CarDD** — not used (license form required).
- **VehiDE** images are never committed to the repository; only the trained weights (~7 MB) are committed under `models/`.

**Scientific limits:**

- 100% accuracy on the benchmark is a **conformance** result, not a generalization result. We state this explicitly in §6.
- SYN-001..004 are the only organizer-provided evaluation cases — small sample.
- No independent annotators were involved.
- The blind arbiter does not receive file paths, but the agents (vision, document) do — the guard is at the arbiter boundary, not upstream.
- 14 corrupted JPEGs (0.12%) in VehiDE are auto-ignored by YOLO.

---

## 9. Five defense questions (SUBMISSION.md)

**1. "How do you ensure the arbiter doesn't see raw files?"**  
`arbiter/arbiter.py` only accepts `EvidenceStore + clauses + fraud + consistency`. `tests/core/test_blind_arbiter.py` deletes the `data/` files, calls the arbiter, and asserts the decision is unchanged.

**2. "How do you handle a citation that doesn't exist?"**  
The citation validator maintains two registries (evidence ids + clause ids). Any id in neither → `citation_invalid` and the decision is rejected. Tested in `tests/core/test_citation_invalid.py`.

**3. "What happens if I delete a file?"**  
`vision.py` and `document.py` check `path.exists()` + `size > 0`. Missing file → `low_quality` → route `human_review`. Perturbation test `test_deleted_attachment` verifies.

**4. "What happens if I change a date?"**  
All dates are parsed with lenient formats. A shifted `incident_date` triggers F01 (estimate before incident) or R1 (date outside policy). Perturbation test `test_shifted_date` verifies.

**5. "What happens if I inject a malicious instruction in a PDF?"**  
`document.py` scans for injection patterns before structured parsing. `injection_flag=True` → F10 → forced `human_review`. The raw text is never forwarded to an LLM downstream. Test: `tests/perception/test_injection_guard.py`.

---

## 10. Reproducibility

```bash
git clone https://github.com/hamzaabssi/HackShield-Graduate-Hackathon-2026-Data-AI-Challenge.git
cd HackShield-Graduate-Hackathon-2026-Data-AI-Challenge
git checkout BRANCH_HUMBLES
python -m venv .venv && .venv\Scripts\activate   # Windows
# source .venv/bin/activate                       # Linux/Mac
pip install -r requirements.txt -r requirements-ml.txt
make demo   # runs the 4 provided cases
make eval   # regenerates results/eval/metrics_{dev,test}.json
make ui     # Streamlit review portal

Fresh clone → running demo in under 10 minutes (verified on Windows 11, Python 3.11).

11. Technical choices summary
Layer	Choice	Reason
Language / schemas	Python 3.11, Pydantic v2	Organizers' recommendation; schema = contract
Orchestration	Plain Python concurrent.futures, per-agent timeout	Deterministic coordinator (explicit rule)
Contract RAG	BM25 + optional dense (bge-small), clause-aware chunking	Runs on laptop; ~15 clauses
Vision	YOLOv8n-seg (VehiDE) + SVG adapter	Real photos + synthetic cases
Documents	pdfplumber + regex + injection guard	Fast, explainable, zero model cost
Fraud	noisy-OR (rules) + LightGBM prior (capped)	Explainable first, ML for measured P/R/F1
LLM (optional)	LiteLLM → Ollama, always behind Pydantic validator	No API key; deterministic fallback
UI	Streamlit	Review portal + dashboard in hours
Persistence	SQLite (review queue) + JSONL trace	Zero setup; observable

End of report. Prepared by Team HUMBLES, December 2026.

---

### Étape 3 — Remplir les 3 placeholders

1. **Team table** — mets le vrai nom et email de A (et le tien)
2. **`mAP50 = [TO_FILL]`** — remplace par la valeur quand Kaggle finit (ex: `0.342`)
3. **`{{AUTO_METRICS}}`** — remplace par le contenu de `auto_metrics.md`

**Commandes pour remplacer `{{AUTO_METRICS}}` :**

```powershell
$main = Get-Content docs/report/main.md -Raw
$auto = Get-Content docs/report/auto_metrics.md -Raw
$main = $main -replace '\{\{AUTO_METRICS\}\}', [regex]::Escape($auto).Replace('\', '\')
Set-Content docs/report/main.md $main