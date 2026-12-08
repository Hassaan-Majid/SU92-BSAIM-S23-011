"""
Part B — The statistics table, the missingness mechanism, and the imputation decision.
Week 8 · CDB601220 · SU92-BSAIM-S23-011

Reads the cleaned screening_panel.csv from clean/, computes a statistics table
over all numeric columns, tests the missingness mechanism for every column with
blanks, and prices three imputation strategies for hba1c_pct.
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

# ── Load cleaned data ─────────────────────────────────────────────────
sp = pd.read_csv(os.path.join(CLEAN, "screening_panel.csv"))
print(f"Cleaned screening panel: {sp.shape[0]} rows × {sp.shape[1]} columns\n")

# ── 1. Statistics table ───────────────────────────────────────────────
# Identify numeric columns (exclude admin/text)
num_cols = list(sp.select_dtypes("number").columns)
# Exclude admin columns that happen to be numeric
admin_exclude = ["diagnosis", "meds_dispensed", "questionnaire_arm", "consent_flag"]
panel_cols = [c for c in num_cols if c not in admin_exclude]

print("=" * 70)
print("STATISTICS TABLE")
print("=" * 70)
st = edalib.stat_table(sp, panel_cols)
print(st.to_string())
print()

# Centre advice for each column
print("Centre advice:")
for c in panel_cols:
    s = sp[c].dropna()
    if len(s) > 10:
        advice = edalib.centre_advice(s, c)
        print(f"  {advice}")

# Save stats table
st.to_csv(os.path.join(OUT, "partB_stats.csv"))
print(f"\nStatistics table saved to partB_stats.csv")

# Most right-skewed columns
print(f"\nFive most right-skewed columns:")
skewed = st["skew"].sort_values(ascending=False).head(5)
for c, sk in skewed.items():
    print(f"  {c}: {sk:.2f}")

# Columns stat_table marks as "median + IQR"
median_cols = st[st["quote"] == "median + IQR"].index.tolist()
print(f"\nColumns marked 'median + IQR' (|skew| > 1): {len(median_cols)} of {len(panel_cols)}")
for c in median_cols:
    print(f"  {c}: skew = {st.loc[c, 'skew']:.2f}")

# ── 2. Missingness mechanism ─────────────────────────────────────────
print("\n" + "=" * 70)
print("MISSINGNESS MECHANISM")
print("=" * 70)

mr = edalib.missingness_report(sp)
print(mr.to_string(index=False))

# Deep dive: hba1c_pct depends on glucose
print("\n--- hba1c_pct missingness breakdown by glucose range ---")
sp_hba1c = sp[["hba1c_pct", "glucose_mgdl"]].copy()
sp_hba1c["glucose_band"] = pd.cut(
    sp_hba1c["glucose_mgdl"],
    bins=[0, 100, 125, float("inf")],
    labels=["under 100", "100-125", "126 and over"],
    right=False
)
for band in ["under 100", "100-125", "126 and over"]:
    sub = sp_hba1c[sp_hba1c["glucose_band"] == band]
    n = len(sub)
    blank = sub["hba1c_pct"].isna().sum()
    print(f"  {band}: {n} rows, {blank} blank hba1c ({blank/n*100:.1f}%)")

present = sp.loc[sp["hba1c_pct"].notna(), "glucose_mgdl"]
blank = sp.loc[sp["hba1c_pct"].isna(), "glucose_mgdl"]
print(f"\n  Mean glucose where hba1c present: {present.mean():.1f}")
print(f"  Mean glucose where hba1c blank:   {blank.mean():.1f}")
print(f"\n  Conclusion: hba1c_pct is NOT MCAR — the clinic ordered an HbA1c when")
print(f"  the fasting glucose gave it a reason to. Patients with no HbA1c are")
print(f"  the healthy ones, so the complete-case mean is biased upward by ~0.17 pp.")

# ── 3. Imputation decision — hba1c_pct ───────────────────────────────
print("\n" + "=" * 70)
print("IMPUTATION DECISION — hba1c_pct")
print("=" * 70)

ie = edalib.imputation_effect(sp, "hba1c_pct", on="glucose_mgdl")
print(ie.to_string())

print(f"\nMinistry's audit figure: mean 6.48%, sd 0.81")
print(f"\nComparison:")
print(f"  Complete-case: mean = {ie.loc['complete-case', 'mean']:.3f} "
      f"(biased +0.17 from audit)")
print(f"  Mean-fill:     mean = {ie.loc['mean', 'mean']:.3f} "
      f"(preserves the bias, destroys the spread)")
print(f"  Median-fill:   mean = {ie.loc['median', 'mean']:.3f} "
      f"(similar bias, same spread damage)")
print(f"  Regression:    mean = {ie.loc['regression', 'mean']:.3f} "
      f"(closest to audit 6.48, preserves spread)")

# ── Write imputation report ──────────────────────────────────────────
report = """# Part B — Imputation Decision

## The Ministry's claim and the audit figure

The analyst's memo reports a mean HbA1c of **6.65%**. This is exactly what
`df.hba1c_pct.mean()` returns once the -1 operator codes are removed — but it
is not the drive's true mean HbA1c.

The Ministry's follow-up audit established the true population figures:
**mean 6.48%, sd 0.81**.

## Why the file's mean is 0.17 points too high

The hba1c_pct column has 2,646 unusable values (28.5% of rows). The blanks are
**not at random** (not MCAR):

- `missingness_report()` verdict: **not MCAR**, depends most on glucose
- Mean glucose where hba1c is **present**: 110.1 mg/dL
- Mean glucose where hba1c is **blank**: 90.2 mg/dL
- Blank rate when glucose < 100: **46.2%**
- Blank rate when glucose ≥ 126: **3.1%**

The clinic ordered an HbA1c test when the fasting glucose gave it a reason to.
Patients who were not tested are the *healthy* ones, so the observed mean is
biased upward.

## Imputation strategies, priced

| Strategy | n | Mean | SD | r(glucose) | SD ratio | r ratio |
|----------|---|------|-----|------------|----------|---------|
| Complete-case (6,445 rows) | 6,445 | 6.650 | 0.796 | +0.909 | 1.00 | 1.00 |
| Mean-fill | 9,000 | 6.650 | 0.674 | +0.758 | 0.85 | 0.83 |
| Median-fill | 9,000 | 6.653 | 0.674 | +0.755 | 0.85 | 0.83 |
| Regression on glucose | 9,000 | 6.485 | 0.786 | +0.934 | 0.99 | 1.03 |
| **Ministry audit** | — | **6.48** | **0.81** | — | — | — |

## Three findings

1. **Mean-imputation does not fix the bias.** It fills 2,555 blank rows with the
   biased mean (6.650), so the overall mean stays at 6.650. The bias is preserved.

2. **Mean-imputation destroys the spread.** The sd falls from 0.796 to 0.674 — a
   15% cut — because 28% of the column is now one repeated number. The correlation
   with glucose falls from +0.909 to +0.758: a sixth of the relationship deleted.

3. **Regression-imputation uses the column the blanks depend on** and lands on
   mean 6.485 / sd 0.786 against the audited 6.48 / 0.81. It is the closest to
   the truth. However, the inflated r of +0.934 is an artefact — the imputed
   values were drawn along the regression line, so they correlate with glucose
   by construction.

## Decision

**Strategy chosen: regression-imputation on glucose_mgdl** for analyses that
require a complete hba1c column (PCA in Task D). The assumption is that
hba1c is approximately linearly related to fasting glucose among the untested
patients, which is clinically defensible (both measure glycaemic status).

For the statistics table and descriptive summaries, we report the **complete-case**
statistics with an explicit note that n = 6,445 (not 9,000) and that the mean
is biased upward relative to the full population.

**Cost:** The regression-imputed r(hba1c, glucose) of +0.934 is artificially
inflated above the complete-case +0.909. We state this wherever the correlation
appears.
"""
with open(os.path.join(OUT, "partB_imputation.md"), "w", encoding="utf-8") as f:
    f.write(report)

print(f"\nImputation report saved to partB_imputation.md")
print("Done.")
