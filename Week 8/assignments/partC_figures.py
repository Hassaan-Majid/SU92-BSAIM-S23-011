"""
Part C — Four EDA figures, including the reversal scatter.
Week 8 · CDB601220 · SU92-BSAIM-S23-011

Four figures, each answering a different kind of question:
  1. Distribution — histogram of crp_mgl (right-skewed, skew=3.36)
  2. Relationship/Reversal — activity_score vs chol_total_mgdl, by urban_rural
  3. Correlation structure — heatmap (excluding derived twins)
  4. Map — positive rate by district (normalized, denominator named)
"""
from __future__ import annotations
import os, json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

import vizlib
from vizlib import PALETTE, MARKERS
import geolib
import edalib

vizlib.style_defaults()

CLEAN = os.path.join(os.path.dirname(__file__), "clean")
DATA  = os.path.join(os.path.dirname(__file__), "data")
OUT   = os.path.dirname(__file__)

sp = pd.read_csv(os.path.join(CLEAN, "screening_panel.csv"))
dh = pd.read_csv(os.path.join(CLEAN, "district_health.csv"))

# ══════════════════════════════════════════════════════════════════════
# Figure 1 — Distribution: CRP histogram (right-skewed)
# ══════════════════════════════════════════════════════════════════════
crp = sp["crp_mgl"].dropna()
print(f"crp_mgl: n={len(crp)}, mean={crp.mean():.2f}, median={crp.median():.2f}, "
      f"skew={crp.skew():.2f}")

of = edalib.outlier_fences(crp)
print(f"Outlier fences: IQR flags {of['iqr_flagged']}, z flags {of['z_flagged']}, "
      f"agree on {of['both']}, IQR only {of['iqr_only']}, z only {of['z_only']}")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.5),
                                gridspec_kw={"width_ratios": [3, 1]})

ax1.hist(crp, bins=60, color=PALETTE["series"][0], edgecolor="white", linewidth=0.3)
ax1.axvline(crp.mean(), color=PALETTE["series"][1], ls="--", lw=1.2,
            label=f"mean = {crp.mean():.2f}")
ax1.axvline(crp.median(), color=PALETTE["series"][2], ls="-", lw=1.2,
            label=f"median = {crp.median():.2f}")
ax1.set_xlabel("CRP (mg/L)")
ax1.set_ylabel("count")
ax1.set_title("CRP is right-skewed (3.36): quote the median, not the mean")
ax1.legend(fontsize=8)

ax2.boxplot(crp, vert=True, widths=0.5,
            boxprops=dict(color=PALETTE["series"][0]),
            medianprops=dict(color=PALETTE["series"][1]),
            flierprops=dict(marker=".", markersize=2, alpha=0.3,
                            color=PALETTE["muted"]))
ax2.set_ylabel("CRP (mg/L)")
ax2.set_title("Box plot hides\nthe bimodal shape")
ax2.set_xticks([])

fig.text(0.5, -0.02,
         "Source: Federal Ministry of Health screening drive (synthetic data, CDB601220). "
         f"n = {len(crp):,}; 60 bins chosen; IQR fence flags {of['iqr_flagged']}, "
         f"z-rule flags {of['z_flagged']}.",
         ha="center", fontsize=7, color=PALETTE["ink_soft"])
fig.tight_layout()
vizlib.save_fig(fig, os.path.join(OUT, "partC_1.png"),
                note="CDB601220 Week 8 — CRP distribution")
plt.close(fig)
print("partC_1.png saved.\n")

# ══════════════════════════════════════════════════════════════════════
# Figure 2 — Reversal: activity_score vs chol_total_mgdl by urban_rural
# ══════════════════════════════════════════════════════════════════════
pw = edalib.pooled_vs_within(sp, "activity_score", "chol_total_mgdl", "urban_rural")
print(f"Pooled r = {pw['pooled_r']:+.4f}")
print(f"Within r = {pw['within_r_weighted']:+.4f}")
print(f"Reversal = {pw['reversal']}")
print(pw["groups"].to_string(index=False))

sub = sp[["activity_score", "chol_total_mgdl", "urban_rural"]].dropna()
print(f"\nn used for scatter: {len(sub)} (activity_score has {sp['activity_score'].isna().sum()} blanks)")

fig, ax = plt.subplots(figsize=(8, 6))

colors = {"Urban": PALETTE["series"][0],
          "Peri-urban": PALETTE["series"][1],
          "Rural": PALETTE["series"][2]}
markers = {"Urban": "o", "Peri-urban": "s", "Rural": "^"}

for grp in ["Urban", "Peri-urban", "Rural"]:
    g = sub[sub["urban_rural"] == grp]
    r_grp = g["activity_score"].corr(g["chol_total_mgdl"])
    ax.scatter(g["activity_score"], g["chol_total_mgdl"],
               c=colors[grp], marker=markers[grp], s=6, alpha=0.25,
               label=f"{grp} (n={len(g)}, r={r_grp:+.2f})")
    # Per-group regression line
    z = np.polyfit(g["activity_score"], g["chol_total_mgdl"], 1)
    xs = np.linspace(g["activity_score"].min(), g["activity_score"].max(), 50)
    ax.plot(xs, np.polyval(z, xs), color=colors[grp], lw=2)

# Pooled regression line
z_all = np.polyfit(sub["activity_score"], sub["chol_total_mgdl"], 1)
xs_all = np.linspace(sub["activity_score"].min(), sub["activity_score"].max(), 50)
ax.plot(xs_all, np.polyval(z_all, xs_all), color=PALETTE["ink"],
        lw=2.5, ls="--",
        label=f"Pooled (n={len(sub)}, r={pw['pooled_r']:+.2f})")

ax.set_xlabel("Activity score (0–100, self-reported)")
ax.set_ylabel("Total cholesterol (mg/dL)")
ax.set_title("Simpson's paradox: pooled r = +0.25, every group r ≈ −0.74")
ax.legend(fontsize=8, loc="upper left")

fig.text(0.5, -0.02,
         "Source: Federal Ministry of Health screening drive (synthetic, CDB601220). "
         f"n = {len(sub):,} (430 rows dropped: activity_score blanks). "
         "The pooled positive slope measures urban_rural, not activity → cholesterol. "
         "Within each group, more activity correlates with LOWER cholesterol.",
         ha="center", fontsize=7, color=PALETTE["ink_soft"], wrap=True)
fig.tight_layout()
vizlib.save_fig(fig, os.path.join(OUT, "partC_2.png"),
                note="CDB601220 Week 8 — reversal scatter")
plt.close(fig)
print("partC_2.png saved.\n")

# ══════════════════════════════════════════════════════════════════════
# Figure 3 — Correlation heatmap (excluding derived twins)
# ══════════════════════════════════════════════════════════════════════
# Drop derived: glucose_mmol, ldl_calc_mgdl, egfr
# Drop instrument: plate_well_noise, machine_drift_units, assay_counts_raw
# Drop admin numeric: consent_flag, questionnaire_arm, meds_dispensed, diagnosis
# Drop income (nuisance for heatmap readability)
heatmap_exclude = [
    "glucose_mmol", "ldl_calc_mgdl", "egfr",
    "plate_well_noise", "machine_drift_units", "assay_counts_raw",
    "consent_flag", "questionnaire_arm", "meds_dispensed", "diagnosis",
    "income_household_pkr",
]
hm_cols = [c for c in sp.select_dtypes("number").columns if c not in heatmap_exclude]
print(f"Heatmap columns: {len(hm_cols)}")
print(f"  Kept: {hm_cols}")
print(f"  Excluded derived twins: glucose_mmol (r=0.999999 with glucose_mgdl), "
      "ldl_calc_mgdl (= chol - hdl - trig/5), egfr (from creatinine/age/sex)")

corr = sp[hm_cols].corr()

fig, ax = plt.subplots(figsize=(12, 10))
mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
sns.heatmap(corr, mask=mask, ax=ax, cmap=PALETTE["diverging"],
            vmin=-1, vmax=1, center=0, linewidths=0.3,
            annot=True, fmt=".2f", annot_kws={"fontsize": 6},
            cbar_kws={"shrink": 0.7, "label": "Pearson r"})
ax.set_title("Correlation structure: 24 measured columns\n"
             "(derived twins glucose_mmol, ldl_calc, egfr excluded — "
             "they would show r ≈ 1 with their parents)")
ax.tick_params(axis="both", labelsize=7)

fig.text(0.5, -0.01,
         "Source: Federal Ministry of Health screening drive (synthetic, CDB601220). "
         f"n varies by column (pairwise complete cases). "
         "Derived columns excluded: glucose_mmol = glucose_mgdl/18.018, "
         "ldl_calc = chol − hdl − trig/5, egfr from creatinine/age/sex. "
         "Heatmap uses un-imputed data; r(glucose, hba1c) = +0.909 (complete-case).",
         ha="center", fontsize=7, color=PALETTE["ink_soft"], wrap=True)
fig.tight_layout()
vizlib.save_fig(fig, os.path.join(OUT, "partC_3.png"),
                note="CDB601220 Week 8 — correlation heatmap")
plt.close(fig)
print("partC_3.png saved.\n")

# ══════════════════════════════════════════════════════════════════════
# Figure 4 — Choropleth: positive rate by district (normalized)
# ══════════════════════════════════════════════════════════════════════
print("--- Map: positive rate by district ---")
print(f"screened total: {dh['screened'].sum():,}")
print(f"diagnosed total: {dh['diagnosed'].sum():,}")
dh["positive_rate"] = dh["diagnosed"] / dh["screened"]
print(f"Pooled positive rate: {dh['diagnosed'].sum() / dh['screened'].sum():.4f}")
print(f"District rate range: {dh['positive_rate'].min():.4f} – {dh['positive_rate'].max():.4f}")

r_count_pop = dh["diagnosed"].corr(dh["population"])
r_rate_pop = dh["positive_rate"].corr(dh["population"])
print(f"r(diagnosed count, population) = {r_count_pop:+.4f}")
print(f"r(positive rate, population) = {r_rate_pop:+.4f}")

top3_count = dh.nlargest(3, "diagnosed")["code"].tolist()
top3_rate = dh.nlargest(3, "positive_rate")["code"].tolist()
overlap = set(top3_count) & set(top3_rate)
print(f"Top 3 by count: {top3_count}")
print(f"Top 3 by rate: {top3_rate}")
print(f"Overlap: {len(overlap)}")

# Read GeoJSON
features = geolib.read_geojson(os.path.join(DATA, "regions.geojson"))
rate_dict = dict(zip(dh["code"], dh["positive_rate"]))

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

# Left: normalized (rate)
geolib.choropleth(ax1, features, rate_dict,
                  cmap=PALETTE["sequential"], label="Positive rate\n(diagnosed / screened)")
ax1.set_title("Positive screening rate by district\n(denominator: people screened)")

# Right: raw count for comparison
count_dict = dict(zip(dh["code"], dh["diagnosed"]))
geolib.choropleth(ax2, features, count_dict,
                  cmap=PALETTE["sequential"], label="Diagnosed (count)")
ax2.set_title(f"Raw count of diagnoses\n(r with population = +{r_count_pop:.3f})")

fig.text(0.5, -0.02,
         "Source: Federal Ministry of Health district register (synthetic, CDB601220). "
         f"24 districts, {dh['screened'].sum():,} screened, {dh['diagnosed'].sum():,} diagnosed. "
         f"Pooled rate = {dh['diagnosed'].sum()/dh['screened'].sum()*100:.2f}%. "
         f"Top 3 by count: {', '.join(top3_count)} — "
         f"Top 3 by rate: {', '.join(top3_rate)} — overlap: 0. "
         "The count map is a population map (r = +0.977); "
         "the rate map is what the Ministry should use for clinic placement.",
         ha="center", fontsize=7, color=PALETTE["ink_soft"], wrap=True)
fig.tight_layout()
vizlib.save_fig(fig, os.path.join(OUT, "partC_4.png"),
                note="CDB601220 Week 8 — positive rate choropleth")
plt.close(fig)
print("partC_4.png saved.\n")

print("All four figures complete.")
