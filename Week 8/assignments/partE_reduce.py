"""
Task E - Reduce, select, and report an honest number.
E1: Find the 'after' column (meds_dispensed).
E2: Selection vs extraction comparison.
E3: Honest vs leaked on questionnaire_arm.
"""
import os, sys, warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edalib import pca_fit, has_sklearn

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.join(HERE, "clean")
NOTE = "Source: synthetic data, CDB601220 Week 8."

if not has_sklearn():
    print("ERROR: scikit-learn required for Task E.")
    sys.exit(1)

from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, PolynomialFeatures
from sklearn.feature_selection import SelectKBest, f_classif, VarianceThreshold
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis

np.random.seed(42)

df = pd.read_csv(os.path.join(CLEAN, "screening_panel.csv"))
print(f"Cleaned panel: {df.shape}")

num_cols_all = df.select_dtypes("number").columns.tolist()
num_cols = [c for c in num_cols_all if c not in []]
print(f"Numeric columns: {len(num_cols)}")

derived = ["glucose_mmol", "ldl_calc_mgdl", "egfr"]
nuisance = ["plate_well_noise", "machine_drift_units",
            "assay_counts_raw", "income_household_pkr"]
after_col = "meds_dispensed"

core_cols = [c for c in num_cols
             if c not in derived + nuisance + [after_col, "diagnosis"]]
print(f"Core columns: {len(core_cols)}")

X_all = df[num_cols].copy()
for c in num_cols:
    if X_all[c].isna().any():
        X_all[c] = X_all[c].fillna(X_all[c].median())

y = df["diagnosis"].values
cv = StratifiedKFold(5, shuffle=True, random_state=42)

# E1: The column that must not be there
print("=" * 60)
print("E1 - The after column: meds_dispensed")
print("=" * 60)

majority = max(y.mean(), 1 - y.mean())
print(f"Majority-class baseline: {majority:.4f}")

X_meds = X_all[[after_col]].values
pipe_meds = Pipeline([("scaler", StandardScaler()),
                      ("lr", LogisticRegression(max_iter=1000))])
scores_meds = cross_val_score(pipe_meds, X_meds, y, cv=cv, scoring="accuracy")
print(f"meds_dispensed alone, 5-fold CV accuracy: {scores_meds.mean():.4f}")

X_core = X_all[core_cols].values
pipe_core = Pipeline([("scaler", StandardScaler()),
                      ("lr", LogisticRegression(max_iter=1000))])
scores_core = cross_val_score(pipe_core, X_core, y, cv=cv, scoring="accuracy")
auc_core = cross_val_score(pipe_core, X_core, y, cv=cv, scoring="roc_auc")
print(f"24 core columns: accuracy {scores_core.mean():.4f}, AUC {auc_core.mean():.4f}")

X_plus = X_all[core_cols + [after_col]].values
pipe_plus = Pipeline([("scaler", StandardScaler()),
                      ("lr", LogisticRegression(max_iter=1000))])
scores_plus = cross_val_score(pipe_plus, X_plus, y, cv=cv, scoring="accuracy")
auc_plus = cross_val_score(pipe_plus, X_plus, y, cv=cv, scoring="roc_auc")
print(f"24 core + meds: accuracy {scores_plus.mean():.4f}, AUC {auc_plus.mean():.4f}")

# E2: Selection vs extraction
print(f"\n{'=' * 60}")
print("E2 - Selection vs extraction")
print("=" * 60)

X_core_arr = X_all[core_cols].values
X_core_std = StandardScaler().fit_transform(X_core_arr)

vt_std = VarianceThreshold(threshold=0.01)
vt_std.fit(X_core_std)
dropped_std = sum(~vt_std.get_support())
print(f"VarianceThreshold(0.01) on standardised: {dropped_std} dropped")

vt_raw = VarianceThreshold(threshold=0.01)
vt_raw.fit(X_core_arr)
dropped_raw = sum(~vt_raw.get_support())
dropped_names = [core_cols[i] for i in range(len(core_cols))
                 if not vt_raw.get_support()[i]]
print(f"VarianceThreshold(0.01) on raw: {dropped_raw} dropped: {dropped_names}")

corr = pd.DataFrame(X_core_arr, columns=core_cols).corr()
print(f"\nCorrelation filter |r| > 0.95:")
for i in range(len(core_cols)):
    for j in range(i+1, len(core_cols)):
        if abs(corr.iloc[i, j]) > 0.95:
            print(f"  {core_cols[i]} <-> {core_cols[j]}: r = {corr.iloc[i, j]:.6f}")

skb = SelectKBest(f_classif, k=10)
skb.fit(X_core_arr, y)
selected = [core_cols[i] for i in range(len(core_cols)) if skb.get_support()[i]]
print(f"\nSelectKBest(k=10): {selected}")

print(f"\nModel comparison (5-fold stratified CV):")

for name, pipe in [
    ("All 24", Pipeline([("scaler", StandardScaler()),
                         ("lr", LogisticRegression(max_iter=1000))])),
    ("SelectKBest(10)", Pipeline([("scaler", StandardScaler()),
                                  ("select", SelectKBest(f_classif, k=10)),
                                  ("lr", LogisticRegression(max_iter=1000))])),
    ("LDA(1)", Pipeline([("scaler", StandardScaler()),
                         ("lda", LinearDiscriminantAnalysis(n_components=1)),
                         ("lr", LogisticRegression(max_iter=1000))])),
]:
    acc = cross_val_score(pipe, X_core_arr, y, cv=cv, scoring="accuracy")
    auc = cross_val_score(pipe, X_core_arr, y, cv=cv, scoring="roc_auc")
    print(f"  {name:20s}: acc {acc.mean():.4f}, AUC {auc.mean():.4f}")

for k in [2, 4, 6, 10, 19, 24]:
    if k > len(core_cols):
        continue
    pipe_pca = Pipeline([("scaler", StandardScaler()),
                         ("pca", PCA(n_components=k)),
                         ("lr", LogisticRegression(max_iter=1000))])
    acc = cross_val_score(pipe_pca, X_core_arr, y, cv=cv, scoring="accuracy")
    auc = cross_val_score(pipe_pca, X_core_arr, y, cv=cv, scoring="roc_auc")
    print(f"  PCA(k={k:2d})           : acc {acc.mean():.4f}, AUC {auc.mean():.4f}")

# E3: Honest vs leaked
print(f"\n{'=' * 60}")
print("E3 - Honest vs leaked on questionnaire_arm")
print("=" * 60)

if "cohort" in df.columns:
    pilot = df[df.cohort == "pilot"].copy()
else:
    pilot = df.head(200).copy()

print(f"Pilot rows: {len(pilot)}")

if "questionnaire_arm" in pilot.columns:
    arm = pilot["questionnaire_arm"].values
    print(f"Arm balance: {(arm == 0).sum()} / {(arm == 1).sum()}")
    print(f"Majority-class rate: {max((arm == 0).mean(), (arm == 1).mean()):.4f}")

    pilot_num = pilot[num_cols].copy()
    for c in num_cols:
        if pilot_num[c].isna().any():
            pilot_num[c] = pilot_num[c].fillna(pilot_num[c].median())

    X_pilot = pilot_num.values
    y_pilot = arm

    honest_scores = []
    leaked_scores = []
    poly = PolynomialFeatures(2, interaction_only=True, include_bias=False)

    for rs in range(10):
        cv_inner = StratifiedKFold(5, shuffle=True, random_state=rs)

        pipe_honest = Pipeline([
            ("poly", PolynomialFeatures(2, interaction_only=True, include_bias=False)),
            ("scaler", StandardScaler()),
            ("select", SelectKBest(f_classif, k=10)),
            ("lr", LogisticRegression(max_iter=1000)),
        ])
        sc = cross_val_score(pipe_honest, X_pilot, y_pilot, cv=cv_inner, scoring="accuracy")
        honest_scores.append(sc.mean())

        X_exp = poly.fit_transform(X_pilot)
        X_scaled = StandardScaler().fit_transform(X_exp)
        X_sel = SelectKBest(f_classif, k=10).fit_transform(X_scaled, y_pilot)
        sc = cross_val_score(LogisticRegression(max_iter=1000), X_sel, y_pilot,
                            cv=cv_inner, scoring="accuracy")
        leaked_scores.append(sc.mean())

    honest_mean = np.mean(honest_scores)
    leaked_mean = np.mean(leaked_scores)
    gap = leaked_mean - honest_mean
    print(f"\nHonest: {honest_mean:.4f} (sd {np.std(honest_scores, ddof=1):.4f})")
    print(f"Leaked: {leaked_mean:.4f} (sd {np.std(leaked_scores, ddof=1):.4f})")
    print(f"Gap:    {gap:+.4f}")

print("\n=== Task E complete ===")