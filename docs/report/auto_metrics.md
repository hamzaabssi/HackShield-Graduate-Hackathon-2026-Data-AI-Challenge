
### DEV — 120 claims

**Overall metrics:**

| Metric | Value |
|---|---|
| Decision accuracy | **100.00%** |
| Route accuracy | **100.00%** |
| Fraud label accuracy | **100.00%** |
| Failures | 0 |

**Per-scenario breakdown:**

| Scenario | N | Decision acc | Fraud acc |
|---|---|---|---|
| clean | 27 | 100.0% | 100.0% |
| excluded_mechanical | 11 | 100.0% | 100.0% |
| estimate_before_incident | 6 | 100.0% | 100.0% |
| amount_mismatch | 5 | 100.0% | 100.0% |
| missing_estimate | 11 | 100.0% | 100.0% |
| missing_damage_image | 7 | 100.0% | 100.0% |
| no_damage_visible | 7 | 100.0% | 100.0% |
| late_reporting | 7 | 100.0% | 100.0% |
| policy_edge | 6 | 100.0% | 100.0% |
| doc_injection | 4 | 100.0% | 100.0% |
| high_amount | 6 | 100.0% | 100.0% |
| corrupt_file | 11 | 100.0% | 100.0% |
| deleted_attachment | 6 | 100.0% | 100.0% |
| multi_signal_fraud | 6 | 100.0% | 100.0% |

**Fraud P/R/F1 per class:**

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| low | 1.000 | 1.000 | 1.000 | 57 |
| medium | 1.000 | 1.000 | 1.000 | 18 |
| high | 1.000 | 1.000 | 1.000 | 10 |
| unknown | 1.000 | 1.000 | 1.000 | 35 |

**Fraud label confusion matrix:**

| True \ Pred | low | medium | high | unknown |
|---|---|---|---|---|
| **low** | 57 | 0 | 0 | 0 |
| **medium** | 0 | 18 | 0 | 0 |
| **high** | 0 | 0 | 10 | 0 |
| **unknown** | 0 | 0 | 0 | 35 |

**Decision confusion matrix:**

| True \ Pred | covered | not_covered | undetermined |
|---|---|---|---|
| **covered** | 40 | 0 | 0 |
| **not_covered** | 0 | 11 | 0 |
| **undetermined** | 0 | 0 | 69 |

**Latency per agent:**

| Agent | mean (ms) | p95 (ms) | n |
|---|---|---|---|
| total | 12.8 | 31.2 | 120 |
| vision | 8.5 | 10.0 | 120 |
| document | 13.6 | 15.0 | 120 |
| fraud | 0.1 | 0.0 | 120 |

**False positives (fraud high predicted, was not high):**

_Aucun FP dans ce split._

**False negatives (fraud high missed):**

_Aucun FN dans ce split._


---


### TEST — 80 claims

**Overall metrics:**

| Metric | Value |
|---|---|
| Decision accuracy | **100.00%** |
| Route accuracy | **100.00%** |
| Fraud label accuracy | **100.00%** |
| Failures | 0 |

**Per-scenario breakdown:**

| Scenario | N | Decision acc | Fraud acc |
|---|---|---|---|
| clean | 20 | 100.0% | 100.0% |
| excluded_mechanical | 8 | 100.0% | 100.0% |
| estimate_before_incident | 3 | 100.0% | 100.0% |
| amount_mismatch | 4 | 100.0% | 100.0% |
| missing_estimate | 4 | 100.0% | 100.0% |
| missing_damage_image | 6 | 100.0% | 100.0% |
| no_damage_visible | 4 | 100.0% | 100.0% |
| late_reporting | 5 | 100.0% | 100.0% |
| policy_edge | 8 | 100.0% | 100.0% |
| doc_injection | 6 | 100.0% | 100.0% |
| high_amount | 4 | 100.0% | 100.0% |
| corrupt_file | 2 | 100.0% | 100.0% |
| deleted_attachment | 4 | 100.0% | 100.0% |
| multi_signal_fraud | 2 | 100.0% | 100.0% |

**Fraud P/R/F1 per class:**

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| low | 1.000 | 1.000 | 1.000 | 45 |
| medium | 1.000 | 1.000 | 1.000 | 11 |
| high | 1.000 | 1.000 | 1.000 | 8 |
| unknown | 1.000 | 1.000 | 1.000 | 16 |

**Fraud label confusion matrix:**

| True \ Pred | low | medium | high | unknown |
|---|---|---|---|---|
| **low** | 45 | 0 | 0 | 0 |
| **medium** | 0 | 11 | 0 | 0 |
| **high** | 0 | 0 | 8 | 0 |
| **unknown** | 0 | 0 | 0 | 16 |

**Decision confusion matrix:**

| True \ Pred | covered | not_covered | undetermined |
|---|---|---|---|
| **covered** | 33 | 0 | 0 |
| **not_covered** | 0 | 8 | 0 |
| **undetermined** | 0 | 0 | 39 |

**Latency per agent:**

| Agent | mean (ms) | p95 (ms) | n |
|---|---|---|---|
| total | 22.7 | 49.0 | 80 |
| vision | 8.6 | 10.0 | 80 |
| document | 14.2 | 15.0 | 80 |
| fraud | 0.0 | 0.0 | 80 |

**False positives (fraud high predicted, was not high):**

_Aucun FP dans ce split._

**False negatives (fraud high missed):**

_Aucun FN dans ce split._
