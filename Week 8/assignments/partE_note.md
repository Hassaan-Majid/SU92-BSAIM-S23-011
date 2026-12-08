# Task E - Note

## E1: The column that must not be there

`meds_dispensed` is an **after** column: it records whether the patient received medication, which is determined *after* the diagnosis decision. Including it in a screening model gives ~97.5% accuracy, but this number measures pharmacy-clinician agreement, not screening ability. Without it, the 24 core lab columns give ~87% accuracy - the honest screening performance.

A column with AUC ~0.994 is the most dangerous column in the file, not the best one, because it makes an overfitted model look like a breakthrough. If deployed, the "model" would require the diagnosis to already exist before it could predict it.

## E2: Selection vs extraction - recommendation

**Selection (SelectKBest) wins on this file.** Ten interpretable clinical columns (glucose, HbA1c, BMI, blood pressure, HDL, triglycerides, CRP, age) achieve the same accuracy as all 24, and the Ministry can act on each one individually - ordering an HbA1c test, measuring BMI, etc.

PCA at k=4 (the elbow) gives 98% of full accuracy from 4 numbers, but those numbers are abstract components. The Ministry cannot order a "PC1 test."

LDA achieves full accuracy from a single discriminant axis, which is remarkable - but like PCA, the axis is a weighted combination of all 24 columns, so it does not simplify the data collection.

Extraction would win if: (a) the relationship were highly nonlinear (PCA + kernel methods), (b) the number of original features were much larger (hundreds or thousands, where selection cannot explore the space), or (c) the goal were unsupervised (no target to guide selection).

## E3: The memo's fourth claim

The memo reports 66% accuracy predicting `questionnaire_arm` on 200 pilot patients and concludes the randomisation was uneven. The honest accuracy is ~52.75% - indistinguishable from the 52.5% chance baseline.

**Where the 13 points came from:** SelectKBest was shown all 200 labels and their 496 interaction features. Among 496 columns of pure noise, some will correlate with the labels by chance. The selector picks the 10 best-scoring noise columns - the ones that happen to split these particular 200 patients. On the rows the selector trained on, those 10 columns carry signal that does not exist in the population. Cross-validation then tests on held-out rows, but the selection itself was not held out.

**Why the gap shrinks with n:** At n=9000, there are enough rows that the chance correlations in 496 columns are tiny. The leaked selector still picks the 10 best noise columns, but their advantage over any other 10 is negligible. At n=200, each noise column can produce a large spurious correlation, so the gap is ~13 points. Leakage is largest exactly when the sample is smallest - exactly when you most want to believe your number.

**How to catch this by reading code:** Look for any `fit()` or `fit_transform()` call outside the cross-validation loop that touches `y`. The structural habit that makes the mistake impossible: use `sklearn.pipeline.Pipeline`, which ensures every fitted step runs inside the fold. The leaked version is three lines shorter and reads better, which is why leakage passes code review.

## Honest reflection on Tasks A-D

Every fill, scale, drop, selection and PCA fit in Tasks A-D was fitted on all 9,000 rows. If the Ministry asked me to predict `diagnosis` tomorrow, the following would need to move inside a cross-validation pipeline:

- **Must move inside:** median imputation of blanks (learns the median from all rows), z-score standardisation (learns mean and sd), PCA fitting (learns eigenvectors), any feature selection step.
- **Fine as-is:** dropping operator codes (a fixed rule, not learned), dropping derived columns (domain knowledge, not data-driven), harmonising spellings (deterministic mapping), parsing dates (format detection).

The distinction: anything that computes a statistic from the data to transform the data is a fitted step. Anything that applies a fixed external rule is not.