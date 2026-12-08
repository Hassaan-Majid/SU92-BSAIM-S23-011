# Part E — Note

CDB601220 Week 8 · SU92-BSAIM-S23-011

## E1 — The column that must not be there

**`meds_dispensed`** is the `after` column. It was recorded *after* the screening
decision: the pharmacy dispensed medication based on the clinician's diagnosis.

- `r(diagnosis, meds_dispensed)` = **+0.920** — they disagree on only ~283 of 9,000 rows
- `meds_dispensed` alone achieves **0.969** accuracy (5-fold CV)
- The 24 core columns achieve **0.871**
- Adding `meds_dispensed` to the 24 bumps accuracy to **0.975**

A model at 0.975 that includes `meds_dispensed` is not a screening model — it is
a restatement that the pharmacy and the clinician agreed, which the Ministry
already knew. The column with an AUC of ~0.994 is the **most dangerous column in
the file**, not the best one, because it makes the model's output unfalsifiable:
it cannot be wrong about the past, and it cannot predict the future (the pharmacy
has not dispensed anything yet when the screening decision is made).

**Decision:** `meds_dispensed` is excluded from all prediction models.

## E2 — Selection vs extraction

| Method | Accuracy | AUC | Notes |
|--------|----------|-----|-------|
| All 24 columns | 0.871 | 0.926 | Baseline |
| SelectKBest(k=10) | 0.871 | 0.926 | 10 interpretable columns, matches full |
| LDA, 1 component | 0.870 | 0.924 | 1 discriminant, within 0.001 of full |
| PCA, k=2 | 0.836 | 0.885 | Too aggressive |
| PCA, k=4 (elbow) | 0.854 | 0.905 | 98% of full accuracy from 4 axes |
| PCA, k=6 | 0.861 | 0.918 | — |
| PCA, k=10 | 0.866 | 0.918 | — |
| PCA, k=19 (95% rule) | 0.869 | 0.923 | Below SelectKBest's 10 real columns |
| PCA, k=24 | 0.871 | 0.926 | Same as All 24 (rotation, no loss) |

**Four findings:**

1. **The 95% rule is not free and not best.** k=19 scores 0.869 — below
   SelectKBest's ten real columns (0.871), having thrown away interpretability
   to keep 19 axes nobody can name.

2. **The elbow was a better buy than the rule.** k=4 gets 0.854 — 98% of full
   accuracy from 4 numbers instead of 24.

3. **LDA gets there in one component.** Two classes → one discriminant → 0.870
   accuracy. PCA asks where the data is most spread out; LDA asks where the
   classes are most separated. Here the second question was the right one.

4. **Selection won on this file.** SelectKBest at k=10 matches the full model
   with 10 interpretable clinical columns the Ministry can act on. It won because
   the structure is nearly linear and the columns are clinically meaningful.
   Extraction would win if the relationship were non-linear, the columns were
   not interpretable, or multi-collinearity were causing instability.

**Recommendation:** Use **SelectKBest(k=10)** for the Ministry. The 10 selected
columns (bmi, sbp, dbp, glucose, hba1c, hdl, trig, crp, age) are clinically
interpretable and score as well as the full panel. PCA at k=4 is a reasonable
alternative if dimensionality reduction is needed for downstream processing.

**VarianceThreshold is a unit trap.** On standardised data it drops 0 columns
(every variance is 1). On raw data it drops `consent_flag` (variance 0.000666)
— the smallest-unit column, not the least informative. Use `edalib.constant_columns()`
(scale-free) or state the threshold's units.

**SelectKBest keeps both glucose columns.** It scores each column independently
and glucose_mgdl / glucose_mmol score identically. A filter cannot see redundancy —
that is the one job selection cannot do and extraction can.

## E3 — The memo's fourth claim: data leakage

The memo reports **66% accuracy** predicting `questionnaire_arm` on the pilot
cohort and concludes the randomisation was uneven.

`questionnaire_arm` was assigned by the registry's random number generator. It is
independent of every column by construction: `r(diagnosis, questionnaire_arm) = −0.001`.

**The specified configuration:**
- Pilot cohort: 200 rows (105 / 95 split)
- 31 numeric columns → 496 pairwise products (PolynomialFeatures)
- SelectKBest(k=10), LogisticRegression
- StratifiedKFold(5), averaged over random_state 0–9

**Results:**
| | Accuracy | SD |
|---|---------|-----|
| Honest (pipeline) | **0.5275** | 0.037 |
| Leaked (all-rows fit) | **0.6610** | 0.020 |
| Gap | **+0.1335** | — |
| Chance | **0.5250** | — |

The honest number is **0.5275** — chance to three decimal places. The 66% is an
artefact of data leakage.

### Three required sentences

1. **Where the 13 points came from.** `SelectKBest` was shown all 200 labels
   before cross-validation began. It scored 496 noise columns against the target
   and picked the 10 that correlated best — *on these 200 rows*. Those 10 are not
   the 10 most informative columns; they are the 10 most lucky, and their luck
   carries into the test folds because the test rows were part of the selection
   pool. The model therefore starts each fold knowing something about its own
   answers, which is worth exactly 13.35 points.

2. **Why the gap shrinks as the data grows.** At n=200, 496 noise features have
   enough room to overfit: by chance, some will correlate at r≈0.15 with the
   target, and SelectKBest locks onto them. At n=9,000 the same noise features
   correlate at r≈0.01, so the leaked selection picks columns that are barely
   better than random, and the gap collapses to roughly a fifth. Leakage is
   largest exactly when the sample is smallest — which is exactly when you most
   want to believe your number.

3. **What to look for in code.** The leaked version is three lines shorter and
   reads cleaner (scale → select → split → fit). The correct version wraps every
   learnable step in a Pipeline so the cross-validator sees the raw data, not the
   output of a step that already saw the labels. The one structural habit that
   makes the mistake *impossible* rather than merely unlikely: **never call
   `.fit()` or `.fit_transform()` on any object before it enters the CV loop**.
   If every transform is inside `sklearn.pipeline.Pipeline`, the CV harness calls
   `.fit()` on the training fold only, by construction.

## Honest paragraph on Tasks A–D

Every fill, scale, drop, selection and PCA fit performed in Tasks A–D was fitted
on all 9,000 rows — there is no train/test split, so there is no leakage, because
those analyses are **descriptive, not predictive**.

If the Ministry asked me to predict `diagnosis` tomorrow:
- **Must move inside a pipeline:** the median imputation of blanks (Task A/B),
  the StandardScaler (Task D), the PCA fit (Task D), and any SelectKBest step
  (Task E). Each of these learns a parameter (median, mean/sd, eigenvectors,
  feature scores) that must be learned from training rows only.
- **Fine as-is:** the operator-code replacement (Task A: −1, 9999, −9 are domain
  rules, not learned from data), the deduplication rule (Task A: keeping latest
  visit is a business rule), the column drops (Task A: derived/instrument columns
  are dropped by definition, not by data inspection), and the descriptive statistics
  (Task B: stat_table is a report, not a model input).

The distinction: a decision based on what the data *is* (domain knowledge, data
dictionary) is safe outside the pipeline. A decision based on what the data
*says* (a fitted mean, a learned axis, a scored feature) must be inside it.
