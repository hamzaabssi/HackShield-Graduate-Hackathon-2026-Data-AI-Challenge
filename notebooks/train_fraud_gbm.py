"""Phase 7 — Fraud GBM training on Kaggle vehicle-claim-fraud-detection.
   Produces:
     - models/fraud_gbm.joblib
     - results/figures/fraud_*.png
     - results/eval/fraud_metrics.json
   Rule: this is a PRIOR, never a proof. Capped at 0.15 weight in the aggregator.
"""
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from lightgbm import LGBMClassifier
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data" / "external" / "fraud"
MODELS = ROOT / "models"
RESULTS_FIG = ROOT / "results" / "figures"
RESULTS_EVAL = ROOT / "results" / "eval"

for d in (MODELS, RESULTS_FIG, RESULTS_EVAL):
    d.mkdir(parents=True, exist_ok=True)

# --- 1. Trouver le CSV ---
candidates = list(DATA_DIR.rglob("*.csv"))
print(f"[INFO] CSV trouvés : {[c.name for c in candidates]}")
csv_path = next((c for c in candidates if "oracle" in c.name.lower() or "fraud" in c.name.lower()), None)
if not csv_path:
    # fallback : prendre le plus gros CSV
    csv_path = max(candidates, key=lambda p: p.stat().st_size) if candidates else None
if not csv_path:
    raise SystemExit(f"[ERR] Aucun CSV dans {DATA_DIR}. Lance le download Kaggle.")

print(f"[OK] Chargement : {csv_path}")
df = pd.read_csv(csv_path)
print(f"[OK] Shape : {df.shape}")

if "FraudFound_P" not in df.columns:
    raise SystemExit(f"[ERR] Colonne 'FraudFound_P' absente. Colonnes : {list(df.columns)}")

# --- 2. Analyse exploratoire ---
print(f"\n[EDA] Distribution target :\n{df['FraudFound_P'].value_counts()}")
print(f"[EDA] Ratio : {df['FraudFound_P'].mean():.4f} (positif)")
print(f"[EDA] NaN par colonne (top 5) :\n{df.isna().sum().sort_values(ascending=False).head()}")

# Plot distribution
fig, ax = plt.subplots(figsize=(6, 4))
df["FraudFound_P"].value_counts().plot(kind="bar", ax=ax, color=["#4C72B0", "#C44E52"])
ax.set_title("Fraud distribution (FraudFound_P)")
ax.set_xlabel("Class (0=legitimate, 1=fraud)")
ax.set_ylabel("Count")
fig.tight_layout()
fig.savefig(RESULTS_FIG / "fraud_distribution.png", dpi=150)
plt.close(fig)
print(f"[OK] Plot : {RESULTS_FIG / 'fraud_distribution.png'}")

# --- 3. Préparation X / y ---
X = df.drop(columns=["FraudFound_P"])
y = df["FraudFound_P"].astype(int)

num_cols = X.select_dtypes(include="number").columns.tolist()
cat_cols = X.select_dtypes(exclude="number").columns.tolist()
print(f"\n[INFO] Num cols ({len(num_cols)}) : {num_cols[:5]}...")
print(f"[INFO] Cat cols ({len(cat_cols)}) : {cat_cols[:5]}...")

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)
print(f"[INFO] Train : {len(X_train)} | Test : {len(X_test)}")

# --- 4. Preprocessor + LightGBM ---
preprocessor = ColumnTransformer([
    ("num", Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ]), num_cols),
    ("cat", Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ]), cat_cols),
])

# scale_pos_weight gère le déséquilibre (plus simple que SMOTE, plus fiable)
pos_weight = (y_train == 0).sum() / max((y_train == 1).sum(), 1)
print(f"[INFO] scale_pos_weight : {pos_weight:.2f}")

model = Pipeline([
    ("prep", preprocessor),
    ("clf", LGBMClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        scale_pos_weight=pos_weight,
        random_state=42,
        n_jobs=-1,
        verbose=-1,
    )),
])

print("[RUN] Entraînement LightGBM...")
model.fit(X_train, y_train)

# --- 5. Métriques à seuil 0.5 ---
y_prob = model.predict_proba(X_test)[:, 1]

print("\n=== Métriques @ seuil 0.5 ===")
y_pred_05 = (y_prob >= 0.5).astype(int)
metrics = {
    "threshold": 0.5,
    "precision": float(precision_score(y_test, y_pred_05, zero_division=0)),
    "recall": float(recall_score(y_test, y_pred_05, zero_division=0)),
    "f1": float(f1_score(y_test, y_pred_05, zero_division=0)),
    "pr_auc": float(average_precision_score(y_test, y_prob)),
    "n_test": int(len(y_test)),
    "n_positive": int(y_test.sum()),
    "confusion_matrix": confusion_matrix(y_test, y_pred_05).tolist(),
}
for k, v in metrics.items():
    if k != "confusion_matrix":
        print(f"  {k}: {v}")
print(f"  confusion_matrix: {metrics['confusion_matrix']}")

# --- 6. Seuil optimal (F1 max) SUR TRAIN (pas test) ---
print("\n=== Recherche du seuil optimal (sur TRAIN) ===")
y_train_prob = model.predict_proba(X_train)[:, 1]
thresholds = np.arange(0.05, 0.95, 0.05)
best_thr, best_f1_train = 0.5, 0.0
for t in thresholds:
    p = (y_train_prob >= t).astype(int)
    f = f1_score(y_train, p, zero_division=0)
    if f > best_f1_train:
        best_f1_train, best_thr = f, float(t)

print(f"[OK] Seuil optimal (train F1) : {best_thr:.2f} (train F1={best_f1_train:.3f})")

y_pred_opt = (y_prob >= best_thr).astype(int)
metrics_opt = {
    "threshold": best_thr,
    "precision": float(precision_score(y_test, y_pred_opt, zero_division=0)),
    "recall": float(recall_score(y_test, y_pred_opt, zero_division=0)),
    "f1": float(f1_score(y_test, y_pred_opt, zero_division=0)),
    "confusion_matrix": confusion_matrix(y_test, y_pred_opt).tolist(),
}
print("\n=== Métriques @ seuil optimal (test) ===")
for k, v in metrics_opt.items():
    if k != "confusion_matrix":
        print(f"  {k}: {v}")

# --- 7. Save metrics ---
(RESULTS_EVAL / "fraud_metrics.json").write_text(
    json.dumps({"threshold_0.5": metrics, "threshold_optimal": metrics_opt},
               indent=2), encoding="utf-8"
)
print(f"[OK] Metrics : {RESULTS_EVAL / 'fraud_metrics.json'}")

# --- 8. SHAP ---
print("\n[RUN] SHAP summary...")
X_test_prep = model.named_steps["prep"].transform(X_test)
# Récupérer les noms de features après one-hot
try:
    feat_names = model.named_steps["prep"].get_feature_names_out()
except Exception:
    feat_names = None

explainer = shap.TreeExplainer(model.named_steps["clf"])
sample_idx = np.random.RandomState(42).choice(len(X_test_prep), size=min(300, len(X_test_prep)), replace=False)
shap_values = explainer.shap_values(X_test_prep[sample_idx])

# Pour LightGBM binaire : shap_values peut être list[2] ou array 2D
if isinstance(shap_values, list):
    shap_values = shap_values[1]

fig, ax = plt.subplots(figsize=(8, 6))
shap.summary_plot(shap_values, X_test_prep[sample_idx],
                  feature_names=feat_names, show=False, max_display=15)
plt.tight_layout()
plt.savefig(RESULTS_FIG / "shap_summary.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print(f"[OK] SHAP : {RESULTS_FIG / 'shap_summary.png'}")

# --- 9. Save model ---
joblib.dump(model, MODELS / "fraud_gbm.joblib")
size_kb = (MODELS / "fraud_gbm.joblib").stat().st_size / 1024
print(f"\n[OK] Modèle : {MODELS / 'fraud_gbm.joblib'} ({size_kb:.0f} KB)")
print("[DONE] Phase 7 terminée.")