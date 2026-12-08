"""
Part D2 & D3 — PCA on the full panel: scale sensitivity, scree, loadings, scores.
Week 8 · CDB601220 · SU92-BSAIM-S23-011

Reproduces and refutes the memo's third claim ("95% of variation is a single
factor"), then runs PCA properly on the 24 measured columns.
"""
from __future__ import annotations
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

import vizlib
from vizlib import PALETTE, MARKERS
import edalib

vizlib.style_defaults()

CLEAN = os.path.join(os.path.dirname(__file__), "clean")
DATA  = os.path.join(os.path.dirname(__file__), "data")
OUT   = os.path.dirname(__file__)

# ── Load cleaned data ─────────────────────────────────────────────────
sp = pd.read_csv(os.path.join(CLEAN, "screening_panel.csv"))

# ── D1 verification: pca_five.csv ────────────────────────────────────
pca5 = pd.read_csv(os.path.join(DATA, "pca_five.csv"))
X5 = pca5[["bmi", "sbp_mmhg"]].values
scores5, comp5, evr5, _, _ = edalib.pca_fit(X5, standardise=True)
print("D1 — pca_five.csv verification:")
print(f"  EVR = {np.round(evr5, 4)}")
print(f"  PC1 scores = {np.round(scores5[:, 0], 5)}")
print(f"  Loadings:\n{np.round(comp5, 6)}")
assert np.allclose(evr5, [0.95, 0.05], atol=1e-10)
print("  ✓ Matches hand derivation.\n")

# ── D2 — The memo's third claim ──────────────────────────────────────
# All 31 numeric panel columns, median-filled
all_num = list(sp.select_dtypes("number").columns)
# Exclude admin columns that are targets/binary
admin = ["diagnosis", "meds_dispensed", "questionnaire_arm", "consent_flag"]
panel_31 = [c for c in all_num if c not in admin]
print(f"D2 — Scale sensitivity on {len(panel_31)} numeric panel columns")

# Median-fill for complete matrix
sp_filled = sp[panel_31].copy()
for c in panel_31:
    sp_filled[c] = pd.to_numeric(sp_filled[c], errors="coerce")
    sp_filled[c] = sp_filled[c].fillna(sp_filled[c].median())

ss = edalib.scale_sensitivity(sp_filled, panel_31)
print(f"\n  Raw (mean-centred only):")
print(f"    PC1 = {ss['raw']['pc1_pct']:.3f}% of variance")
print(f"    PC1 top column = {ss['raw']['pc1_top_column']} "
      f"(loading = {ss['raw']['pc1_top_loading']:.4f})")
print(f"    k for 95% = {ss['raw']['k_for_95pct']}")
print(f"\n  Standardised:")
print(f"    PC1 = {ss['standardised']['pc1_pct']:.3f}% of variance")
print(f"    PC1 top column = {ss['standardised']['pc1_top_column']}")
print(f"    k for 95% = {ss['standardised']['k_for_95pct']}")
print(f"\n  {ss['note']}")
print(f"  Variance ratio max/min = {ss['variance_ratio_max_min']:.2e}")

# ── D3 — PCA on the proper panel (24 columns) ────────────────────────
# Drop derived: glucose_mmol, ldl_calc_mgdl, egfr
# Drop instrument: plate_well_noise, machine_drift_units, assay_counts_raw
# Drop income (nuisance — rupees dominate raw variance)
drop_cols = [
    "glucose_mmol", "ldl_calc_mgdl", "egfr",
    "plate_well_noise", "machine_drift_units", "assay_counts_raw",
    "income_household_pkr",
]
panel_24 = [c for c in panel_31 if c not in drop_cols]
print(f"\nD3 — PCA on {len(panel_24)} cleaned columns (dropped {len(drop_cols)} "
      f"derived/instrument/income)")
print(f"  Columns: {panel_24}")

X24 = sp_filled[panel_24].values
scores, comp, evr, centre, scale = edalib.pca_fit(X24, standardise=True)

print(f"\n  PC1–PC10 (% variance): {np.round(evr[:10]*100, 1)}")
print(f"  Cumulative PC1–PC5: {np.round(np.cumsum(evr[:5])*100, 1)}")
print(f"  k for 80%: {int(np.searchsorted(np.cumsum(evr), 0.80) + 1)}")
print(f"  k for 90%: {int(np.searchsorted(np.cumsum(evr), 0.90) + 1)}")
print(f"  k for 95%: {int(np.searchsorted(np.cumsum(evr), 0.95) + 1)}")

# ── Scree plot ────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(8, 4.5))
k_elbow, k_target = edalib.scree(ax, evr, target=0.95)
ax.set_title(f"Scree plot: 24 measured columns (standardised)\n"
             f"Elbow at k={k_elbow} (53% variance), 95% rule needs k={k_target}")

fig.text(0.5, -0.02,
         "Source: Federal Ministry of Health screening drive (synthetic, CDB601220). "
         f"24 columns after dropping 3 derived (glucose_mmol, ldl_calc, egfr), "
         f"3 instrument and income. n = {len(sp_filled):,}, median-filled. "
         f"Chosen: k = {k_elbow} (elbow) — 4 interpretable clinical axes at 53% "
         f"vs k = {k_target} (95% rule) which keeps {k_target} of 24 columns.",
         ha="center", fontsize=7, color=PALETTE["ink_soft"], wrap=True)
fig.tight_layout()
vizlib.save_fig(fig, os.path.join(OUT, "partD_scree.png"),
                note="CDB601220 Week 8 — scree plot")
plt.close(fig)
print(f"\n  Scree: elbow k={k_elbow}, 95% k={k_target}")
print(f"  partD_scree.png saved.")

# ── Loading table ─────────────────────────────────────────────────────
lt = edalib.loading_table(comp, panel_24, k=4, top=5)
print(f"\n  Loading table (PC1–PC4):")
print(lt.to_string())

# Save to markdown
with open(os.path.join(OUT, "partD_loadings.md"), "w", encoding="utf-8") as f:
    f.write("# Part D3 — Loading Table (PC1–PC4)\n\n")
    f.write("CDB601220 Week 8 · SU92-BSAIM-S23-011\n\n")
    f.write(f"24 measured columns, standardised, median-filled. n = {len(sp_filled):,}.\n\n")
    f.write("Derived columns excluded: glucose_mmol (= glucose_mgdl / 18.018), "
            "ldl_calc_mgdl (= chol − hdl − trig/5), egfr (from creatinine/age/sex).\n")
    f.write("Instrument columns excluded: plate_well_noise, machine_drift_units, assay_counts_raw.\n")
    f.write("income_household_pkr excluded: its raw variance (5.1×10¹¹) would dominate unscaled PCA.\n\n")
    f.write("| Component | % Var | Top 5 loadings | Name |\n")
    f.write("|-----------|-------|---------------|------|\n")
    names = {
        0: "Metabolic syndrome (glucose, BMI, lipids)",
        1: "Nutritional / haematological status",
        2: "Liver and renal function",
        3: "Cardiovascular (blood pressure, pulse)",
    }
    for i in range(4):
        pc = f"PC{i+1}"
        pct = f"{evr[i]*100:.1f}"
        top = lt.loc[pc, "top_columns"]
        name = names.get(i, "—")
        f.write(f"| {pc} | {pct} | {top} | {name} |\n")
    f.write("\nSigns may be mirrored — an eigenvector and its negative are the same axis.\n")
    f.write("\n**PC1 note:** hdl_mgdl loads negatively while glucose, bmi, trig load positively. "
            "This is clinically coherent: metabolic syndrome involves high glucose/BMI/triglycerides "
            "and *low* HDL. The negative sign is not a small loading — it is the defining feature.\n")
    f.write(f"\n**k chosen:** {k_elbow} (elbow rule). This keeps {np.cumsum(evr)[k_elbow-1]*100:.1f}% "
            f"of variance in {k_elbow} interpretable axes. The 95% rule would need k={k_target}, "
            f"discarding only {24-k_target} of 24 columns — not a meaningful reduction.\n")

print("  partD_loadings.md saved.")

# ── 2-D score scatter ─────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(8, 6))

# Colour by diagnosis for clinical interpretation
diag = sp["diagnosis"].values
colors_diag = {0: PALETTE["series"][0], 1: PALETTE["series"][1]}
labels_diag = {0: f"No diagnosis (n={int((diag==0).sum())})",
               1: f"Positive screen (n={int((diag==1).sum())})"}

for d in [0, 1]:
    mask = diag == d
    ax.scatter(scores[mask, 0], scores[mask, 1],
               c=colors_diag[d], marker=MARKERS[d], s=5, alpha=0.2,
               label=labels_diag[d])

ax.set_xlabel(f"PC1 ({evr[0]*100:.1f}% of variance)")
ax.set_ylabel(f"PC2 ({evr[1]*100:.1f}% of variance)")
ax.set_title("PCA score scatter: PC1 (metabolic) vs PC2 (nutritional)")
ax.legend(fontsize=8, markerscale=3)

fig.text(0.5, -0.02,
         "Source: Federal Ministry of Health screening drive (synthetic, CDB601220). "
         f"n = {len(sp_filled):,}, 24 columns, standardised, median-filled. "
         "PC1 separates metabolic risk (glucose, BMI, triglycerides high; HDL low). "
         "PC2 captures nutritional/haematological variation. "
         "Separation is moderate — a 2D projection preserves "
         f"{(evr[0]+evr[1])*100:.1f}% of variance.",
         ha="center", fontsize=7, color=PALETTE["ink_soft"], wrap=True)
fig.tight_layout()
vizlib.save_fig(fig, os.path.join(OUT, "partD_scores.png"),
                note="CDB601220 Week 8 — PCA score scatter")
plt.close(fig)
print("  partD_scores.png saved.")

print("\nDone.")
