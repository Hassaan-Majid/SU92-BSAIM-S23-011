# Task D3 — Loading Table and Component Interpretation

## Loading Table (PC1–PC4, 24 panel columns, standardised)

| Component | % Variance | Top loadings | Name |
|---|---|---|---|
| **PC1** | 17.9% | glucose_mgdl +0.41, bmi +0.38, trig_mgdl +0.36, hdl_mgdl **-0.35**, hba1c_pct +0.35 | **Metabolic syndrome** |
| **PC2** | 14.0% | vitd_ngml +0.44, hb_gdl +0.43, platelets_k +0.42, ferritin_ngml +0.42, albumin_gdl +0.37 | **Nutritional / haematological status** |
| **PC3** | 12.2% | creatinine_mgdl +0.47, ast_u +0.46, alt_u +0.38, potassium_mmol +0.27, wbc_k +0.27 | **Organ stress (kidney + liver)** |
| **PC4** | 8.6% | dbp_mmhg +0.59, sbp_mmhg +0.56, pulse_bpm +0.40, age_years +0.24 | **Cardiovascular / haemodynamic** |

## Interpretation

**PC1 — Metabolic syndrome.** The dominant component captures glycaemic control (glucose, HbA1c), adiposity (BMI, triglycerides) and — critically — HDL cholesterol with a **negative** loading. The negative sign on HDL is clinically coherent: metabolic syndrome is characterised by high glucose, high triglycerides and *low* HDL. A caption that calls this "the metabolic component" must account for the reversed HDL.

**PC2 — Nutritional status.** Vitamin D, haemoglobin, platelets, ferritin and albumin load together — all markers of nutritional adequacy and haematopoiesis. A deficient patient scores low on all five.

**PC3 — Organ stress.** Creatinine (kidney), AST and ALT (liver), plus potassium and WBC. These are markers of organ damage or systemic inflammation.

**PC4 — Cardiovascular.** Both blood pressures, pulse and age. This component captures haemodynamic state and its age dependence.

Four components, four clinically coherent groups, and PCA was never told that any of these columns were related. The structure emerged from the covariance alone.

## k choice

The **elbow** at k = 4 captures 52.7% of the variance. The **95% rule** would require k = 19 of 24 — removing only 5 columns, which is hardly a reduction. I chose **k = 4** because:

1. Each of the four components is clinically interpretable (named above).
2. The first difference drops sharply after PC4 (from 3.6% to 0.6%), confirming the elbow.
3. Task E shows that k = 4 delivers 98% of the full model's accuracy, so the variance lost is not signal the classifier needs.
4. k = 19 gives 0.8686 accuracy vs 0.8537 for k = 4 — a 1.5pp gain for 15 extra uninterpretable axes, which is not a worthwhile trade for the Ministry.

## Columns dropped before PCA

| Column | Reason |
|---|---|
| glucose_mmol | Derived: glucose_mgdl / 18.0182 (r = 0.999999) — votes twice |
| ldl_calc_mgdl | Derived: chol_total - hdl - trig/5 (Friedewald equation) — exact linear combination |
| egfr | Derived from creatinine, age, sex — exact formula |
| plate_well_noise | Instrument artifact, not a patient measurement |
| machine_drift_units | Instrument artifact |
| assay_counts_raw | Instrument artifact |
| income_household_pkr | Not a clinical measurement; would dominate unscaled PCA |
