"""
Part E — Reduce, select, and report an honest number.
Week 8 · CDB601220 · SU92-BSAIM-S23-011

E1: Find the 'after' column (meds_dispensed), show what it does.
E2: Selection vs extraction comparison.
E3: Reproduce the leaked 66% and the honest number on questionnaire_arm.
"""
from __future__ import annotations
import os
import numpy as np
import pandas as pd

import vizlib
import edalib

vizlib.style_defaults()

CLEAN = os.path.join(os.path.dirname(__file__), "clean")
OUT   = os.path.dirname(__file__)

assert edalib.has_sklearn(), "Part E requires scikit-learn"

from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import SelectKBest, f_classif, VarianceThreshold
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import cross_val_score, StratifiedKFold

SEED = 42
FOLDS = 5

sp = pd.read_csv(os.path.join(CLEAN, "screening_panel.csv"))
print(f"Cleaned panel: {sp.shape[0]} rows\n")

# ── Define column sets ────────────────────────────────────────────────
all_num = list(sp.select_dtypes("number").columns)
admin_binary = ["diagnosis", "meds_dispensed", "questionnaire_arm", "consent_flag"]
panel_31 = [c for c in all_num if c not in admin_binary]

# Drop derived + instrument + income for the 24 core columns
drop_cols = [
    "glucose_mmol", "ldl_calc_mgdl", "egfr",
    "plate_well_noise", "machine_drift_units", "assay_counts_raw",
    "income_household_pkr",
]
panel_24 = [c for c in panel_31 if c not in drop_cols]
print(f"Core panel: {len(panel_24)} columns")
print(f"  {panel_24}\n")

y = sp["diagnosis"].values
baseline = max(y.mean(), 1 - y.mean())
print(f"Majority-class baseline accuracy: {baseline:.4f}")

# Median-fill all numeric for complete matrix
sp_filled = sp[panel_31 + admin_binary].copy()
for c in panel_31:
    sp_filled[c] = pd.to_numeric(sp_filled[c], errors="coerce")
    sp_filled[c] = sp_filled[c].fillna(sp_filled[c].median())

X_24 = sp_filled[panel_24].values

# ══════════════════════════════════════════════════════════════════════
# E1 — The column that must not be there: meds_dispensed
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("E1 — THE 'AFTER' COLUMN: meds_dispensed")
print("=" * 70)

r_meds = sp["diagnosis"].corr(sp["meds_dispensed"])
r_arm  = sp["diagnosis"].corr(sp["questionnaire_arm"])
print(f"r(diagnosis, meds_dispensed)    = {r_meds:+.4f}")
print(f"r(diagnosis, questionnaire_arm) = {r_arm:+.4f}")
disagree = (sp["diagnosis"] != sp["meds_dispensed"]).sum()
print(f"diagnosis ≠ meds_dispensed in {disagree} of {len(sp)} rows\n")

# meds_dispensed alone
X_meds = sp_filled[["meds_dispensed"]].values
cv = StratifiedKFold(FOLDS, shuffle=True, random_state=SEED)
score_meds = cross_val_score(
    LogisticRegression(max_iter=5000), X_meds, y, cv=cv, scoring="accuracy"
).mean()
print(f"meds_dispensed alone, 5-fold CV accuracy: {score_meds:.4f}")

# 24 core columns
pipe_24 = Pipeline([
    ("scale", StandardScaler()),
    ("model", LogisticRegression(max_iter=5000))
])
score_24 = cross_val_score(pipe_24, X_24, y, cv=cv, scoring="accuracy").mean()
auc_24 = cross_val_score(pipe_24, X_24, y, cv=cv, scoring="roc_auc").mean()
print(f"24 core columns:        accuracy = {score_24:.4f}, AUC = {auc_24:.4f}")

# 24 core + meds_dispensed
X_25 = np.column_stack([X_24, sp_filled["meds_dispensed"].values])
score_25 = cross_val_score(pipe_24, X_25, y, cv=cv, scoring="accuracy").mean()
auc_25 = cross_val_score(pipe_24, X_25, y, cv=cv, scoring="roc_auc").mean()
print(f"24 + meds_dispensed:    accuracy = {score_25:.4f}, AUC = {auc_25:.4f}")

print(f"\nA single post-decision column beats the entire lab panel ({score_meds:.4f} "
      f"vs {score_24:.4f}). It was recorded AFTER the screening decision, so a model "
      f"that includes it is not predicting diagnosis — it is restating the answer.")

# ══════════════════════════════════════════════════════════════════════
# E2 — Selection vs extraction
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("E2 — SELECTION vs EXTRACTION")
print("=" * 70)

# VarianceThreshold on standardised data
X_std = StandardScaler().fit_transform(X_24)
vt_std = VarianceThreshold(0.01).fit(X_std)
print(f"\nVarianceThreshold(0.01) on STANDARDISED data: "
      f"drops {(~vt_std.get_support()).sum()} of {X_24.shape[1]} columns")

# VarianceThreshold on raw data (use all 31 for the demo)
X_31_raw = sp_filled[panel_31].values
vt_raw = VarianceThreshold(0.01).fit(X_31_raw)
dropped_raw = [panel_31[i] for i, s in enumerate(vt_raw.get_support()) if not s]
print(f"VarianceThreshold(0.01) on RAW data: drops {len(dropped_raw)} "
      f"({dropped_raw})")

# Correlation filter |r| > 0.95
corr = pd.DataFrame(X_std, columns=panel_24).corr().abs()
high_corr = set()
for i, a in enumerate(panel_24):
    for j, b in enumerate(panel_24):
        if i < j and corr.iloc[i, j] > 0.95:
            high_corr.add(a)
            high_corr.add(b)
print(f"Correlation filter |r| > 0.95: {sorted(high_corr)}")

# SelectKBest(k=10)
skb = SelectKBest(f_classif, k=10).fit(X_24, y)
kept = [panel_24[i] for i in np.argsort(-skb.scores_)[:10]]
print(f"SelectKBest(k=10): {kept}")

# Comparison table
print(f"\n--- Model comparison (5-fold stratified CV, 24 core columns) ---")
cv = StratifiedKFold(FOLDS, shuffle=True, random_state=SEED)

results = []

# All 24
acc = cross_val_score(pipe_24, X_24, y, cv=cv, scoring="accuracy").mean()
auc = cross_val_score(pipe_24, X_24, y, cv=cv, scoring="roc_auc").mean()
results.append(("All 24 columns", acc, auc))

# SelectKBest k=10
pipe_sel = Pipeline([
    ("scale", StandardScaler()),
    ("select", SelectKBest(f_classif, k=10)),
    ("model", LogisticRegression(max_iter=5000))
])
acc = cross_val_score(pipe_sel, X_24, y, cv=cv, scoring="accuracy").mean()
auc = cross_val_score(pipe_sel, X_24, y, cv=cv, scoring="roc_auc").mean()
results.append(("SelectKBest(k=10)", acc, auc))

# LDA 1 component
pipe_lda = Pipeline([
    ("scale", StandardScaler()),
    ("lda", LDA(n_components=1)),
    ("model", LogisticRegression(max_iter=5000))
])
acc = cross_val_score(pipe_lda, X_24, y, cv=cv, scoring="accuracy").mean()
auc = cross_val_score(pipe_lda, X_24, y, cv=cv, scoring="roc_auc").mean()
results.append(("LDA, 1 component", acc, auc))

# PCA at various k
for k in [2, 4, 6, 10, 19, 24]:
    pipe_pca = Pipeline([
        ("scale", StandardScaler()),
        ("pca", PCA(n_components=k)),
        ("model", LogisticRegression(max_iter=5000))
    ])
    acc = cross_val_score(pipe_pca, X_24, y, cv=cv, scoring="accuracy").mean()
    auc = cross_val_score(pipe_pca, X_24, y, cv=cv, scoring="roc_auc").mean()
    results.append((f"PCA, k={k}", acc, auc))

print(f"\n{'Method':<25} {'Accuracy':>10} {'AUC':>10}")
print("-" * 47)
for name, acc, auc in results:
    print(f"{name:<25} {acc:>10.4f} {auc:>10.4f}")

# ══════════════════════════════════════════════════════════════════════
# E3 — The memo's fourth claim: data leakage on questionnaire_arm
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("E3 — DATA LEAKAGE: questionnaire_arm prediction")
print("=" * 70)

pilot = sp_filled[sp_filled["cohort"] == "pilot"].copy() if "cohort" in sp_filled.columns else None
if pilot is None:
    # cohort might be in original sp
    sp_full = pd.read_csv(os.path.join(CLEAN, "screening_panel.csv"))
    sp_merged = sp_full.copy()
    for c in panel_31:
        sp_merged[c] = pd.to_numeric(sp_merged[c], errors="coerce")
        sp_merged[c] = sp_merged[c].fillna(sp_merged[c].median())
    pilot = sp_merged[sp_merged["cohort"] == "pilot"]

X_pilot = pilot[panel_31].values
y_pilot = pilot["questionnaire_arm"].values

n_pilot = len(pilot)
arm_counts = pd.Series(y_pilot).value_counts()
print(f"\nPilot cohort: {n_pilot} rows")
print(f"  Arm balance: {arm_counts.to_dict()}")
print(f"  Majority-class (chance): {max(arm_counts) / n_pilot:.4f}")

# Median-fill pilot for complete matrix (already done above in sp_filled/sp_merged)

# Using edalib.honest_vs_leaked()
print(f"\n  Columns in: {X_pilot.shape[1]}")
hl = edalib.honest_vs_leaked(X_pilot, y_pilot, k=10, seeds=range(10),
                              interactions=True)
print(f"  Expanded to: {hl['p_expanded']} pairwise products")
print(f"\n  Honest (pipeline):  {hl['honest_mean']:.4f} (sd {hl['honest_sd']:.4f})")
print(f"  Leaked (all rows):  {hl['leaked_mean']:.4f} (sd {hl['leaked_sd']:.4f})")
print(f"  Gap:                {hl['gap']:+.4f}")
print(f"  Chance:             {hl['chance']:.4f}")
print(f"\n  {hl['note']}")

# Also run without interactions for comparison
print(f"\n  --- Without interaction expansion ---")
hl_no_int = edalib.honest_vs_leaked(X_pilot, y_pilot, k=8, seeds=range(10),
                                     interactions=False)
print(f"  Honest: {hl_no_int['honest_mean']:.4f} (sd {hl_no_int['honest_sd']:.4f})")
print(f"  Leaked: {hl_no_int['leaked_mean']:.4f} (sd {hl_no_int['leaked_sd']:.4f})")
print(f"  Gap:    {hl_no_int['gap']:+.4f}")

print("\nDone.")
