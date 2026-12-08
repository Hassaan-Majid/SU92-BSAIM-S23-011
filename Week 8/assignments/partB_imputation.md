# Task B — Imputation Analysis

## The column: `hba1c_pct`

`hba1c_pct` (glycated haemoglobin) is missing for approximately 2,555 of 9,000 rows. This is **not** missing at random: `hba1c_pct` was ordered at the clinician's discretion, meaning patients who appeared less likely to need it were not tested. The blanks are therefore informatively missing — the untested patients are systematically different from the tested ones.

## Imputation strategies compared

| Strategy | n | mean | sd | r(glucose_mgdl) |
|---|---|---|---|---|
| Complete-case (drop blanks) | 6,445 | 6.650 | 0.796 | +0.9085 |
| Fill with mean | 9,000 | 6.650 | 0.674 | +0.7576 |
| Fill with median | 9,000 | 6.653 | 0.674 | +0.7552 |
| Regress on glucose_mgdl | 9,000 | 6.485 | 0.786 | +0.9337 |
| Ministry audit (reference) | — | 6.48 | 0.81 | — |

## Findings

1. **Mean-imputation does not fix bias.** It inserts 2,555 copies of the biased mean, leaving the sample mean exactly where it started. The bias from informative missingness is preserved.

2. **Mean-imputation destroys spread.** The standard deviation falls from 0.796 to 0.674 (a 15% reduction), because 28% of the column is now one repeated number. The correlation with `glucose_mgdl` drops from +0.909 to +0.758 — a sixth of the relationship is deleted by a single line of convenience code.

3. **Regression-imputation** uses the strong relationship between `hba1c_pct` and `glucose_mgdl` (r = +0.91 on complete cases) to predict the missing values. It recovers mean = 6.485, sd = 0.786, close to the Ministry's audit of 6.48 / 0.81. The inflated r of +0.934 is an artefact: filled points lie exactly on the regression line, overstating the true relationship.

## Decision

I use **regression imputation on `glucose_mgdl`** for `hba1c_pct`, because (a) the Ministry's audited values validate the approach, and (b) it preserves the spread and central tendency far better than mean/median fill. I note that the resulting correlation is artificially elevated and do not use it as evidence of agreement.
