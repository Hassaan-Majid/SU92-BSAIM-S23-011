# Part A — Decisions Table

CDB601220 Week 8 · SU92-BSAIM-S23-011

## screening_panel.csv (16 defects)

| # | What | How detected | Rule applied | Rows / columns affected |
|---|------|-------------|-------------|------------------------|
| 1 | **Byte-identical duplicate rows** | `duplicate_report()`: 240 exact duplicates | Drop exact duplicates (re-submissions) | 240 rows dropped |
| 2 | **Repeated `patient_id` with conflicting data** | `duplicate_report()`: 300 surplus rows, 60 keys disagree | Keep the row with the latest `visit_date` per patient — most recent visit is the most reliable | 300 surplus rows resolved; 60 had conflicts in visit_date/lab columns |
| 3 | **`insurance`: pandas reads "N/A" as NaN** | Re-read with `keep_default_na=False`; all 338 "NaN" cells literally spell "N/A" in the file | These are actual values meaning "no insurance", not missing data. Restore as `"none"` | 338 rows |
| 4 | **`sex`: 8 spellings for 2 categories** | `value_counts()`: "M", "Male", "male", "F", "Female", "female", etc. | Map all to M/F by lowercase prefix | 9,300 rows, all recoded |
| 5 | **`smoking`: 12 spellings for 3 categories** | `value_counts()`: "Never", "never", "Non-smoker", "Current", "current", "Yes", "Former", "Ex-smoker", etc. | Map to never/current/former by keyword matching | 9,300 rows, all recoded |
| 6 | **`diet_quality`: 6 spellings for 3 categories** | `value_counts()`: "poor", "Poor", "fair", "Fair", "good", "Good" etc. | Map to poor/fair/good by lowercase match | 9,300 rows, all recoded |
| 7 | **`district_code`: 26 spellings for 24 districts** | Compared unique values to district_health.csv register (24 codes). Extra spellings include whitespace/case variants | Standardise to D01–D24 format, match to register | 9,300 rows; 2 extra spellings removed |
| 8 | **`district_name`: 62 spellings for 24 districts** | Cross-referenced with district_code after repair | Rebuild from cleaned district_code using the district_health register as authority | 9,300 rows; 62 → 24 |
| 9 | **`visit_date`: two date formats** | Regex detection: 8,767 as yyyy-mm-dd, 533 as dd/mm/yyyy. Month-first parse would fail on 339 and silently swap day/month on 194 | Parse each format explicitly: yyyy-mm-dd with `%Y-%m-%d`, dd/mm/yyyy with `%d/%m/%Y` — never use a parser that guesses | 533 rows re-parsed correctly |
| 10 | **Operator codes in `hba1c_pct`** | `code_scan()`: 265 rows with value -1 (impossible for a percentage) | -1 is a "not tested" code. Replace with NaN. Combined with 2,381 blanks = 2,646 unusable (28.5%) | 265 rows |
| 11 | **Operator codes in `vitd_ngml`** | `code_scan()`: 100 rows with value 9999 (vitamin D cannot be 9999 ng/mL) | Replace 9999 with NaN | 100 rows |
| 12 | **Operator codes in `ferritin_ngml`** | `code_scan()`: 74 rows with value -9 (negative concentration impossible) | Replace -9 with NaN | 74 rows |
| 13 | **Operator codes in `age_years`** | `code_scan()`: 42 rows with value 999, 15 with value 0 | Both are codes (no one is 999 years old; screening is 18+). Replace with NaN | 57 rows |
| 14 | **Operator code in `sbp_mmhg`** | `code_scan()`: 12 rows with value 0 (a living patient has non-zero blood pressure) | Replace 0 with NaN | 12 rows |
| 15 | **Impossible BP: `dbp_mmhg >= sbp_mmhg`** | Computed comparison on numeric columns: 62 rows where diastolic ≥ systolic | Both readings are unreliable when this occurs. Set both to NaN for affected rows | 62 rows (both columns) |
| 16 | **`bmi` outside 12–70** | Range check: 44 rows outside the physiologically plausible range | Set to NaN | 44 rows |
| 17 | **`age_band` disagrees with `age_years`** | Computed expected band from age_years: 159 of 9,243 usable rows mismatch | Recompute age_band from age_years (the measurement); the software-derived band was unreliable | 159 rows corrected; all 9,243 rechecked |
| 18 | **Near-constant column: `panel_version`** | `constant_columns()` and `audit_frame()`: only 1 distinct value | Column carries zero information. Drop it | 1 column dropped |
| — | **Near-constant: `consent_flag`** | Only 6 of 9,300 rows differ | Noted but kept — it is an admin flag, not a measurement. The 6 rows where consent_flag ≠ 1 are excluded from research use but remain in the dataset | 0 rows dropped; flagged |
| — | **Derived columns: `glucose_mmol`, `ldl_calc_mgdl`, `egfr`** | `twin_columns()`: glucose_mmol = glucose_mgdl / 18.0182 (r=0.999999); ldl_calc = chol_total − hdl − trig/5; egfr derived from creatinine, age, sex. 6 columns form 2 dependent sets | Kept in cleaned file for reference but excluded from PCA and correlation analyses (Tasks C, D). Noted which column was kept from each pair | 3 derived columns flagged |
| — | **Instrument columns: `plate_well_noise`, `machine_drift_units`, `assay_counts_raw`** | Data dictionary: these measure the analyser, not the patient | Kept in file, excluded from clinical analyses (Tasks C, D, E) | 3 columns flagged for exclusion |
| — | **`income_household_pkr`** | `scale_sensitivity()`: raw variance is 5.1×10¹¹, ratio to smallest is ~1.1×10¹³. Dominates unstandardised PCA as 99.997% of PC1 | Kept in file, excluded from PCA panel to avoid unit domination | 1 column flagged for PCA exclusion |

## lab_batches.csv (3 defects)

| # | What | How detected | Rule applied | Rows / columns affected |
|---|------|-------------|-------------|------------------------|
| 1 | **Duplicate `batch_id`** | `batch_id.nunique()` = 38 but 39 rows | Drop the duplicate row (keep first occurrence) | 1 row dropped |
| 2 | **Future calibration date** | Compared calibration_date to last visit_date in screening_panel: 1 row is after the drive ended | A calibration that hasn't happened yet didn't calibrate anything. Set to NaT | 1 row |
| 3 | **`machine`: 6 spellings for 4 analysers** | `value_counts()`: spacing, case and punctuation variants | Standardise by lowercasing, collapsing whitespace | 6 → 4 labels |

## district_health.csv (1 defect)

| # | What | How detected | Rule applied | Rows / columns affected |
|---|------|-------------|-------------|------------------------|
| 1 | **25 rows for 24 districts (extra row)** | `code.nunique()` = 24 but 25 rows; population sums to 60,747,000 instead of 57,857,000 | Drop the duplicate-code row (keep first). The extra row inflates the federation's population by ~2.9 million | 1 row dropped |

## Post-cleaning summary

| Metric | Value |
|--------|-------|
| Rows | 9,000 (one per patient) |
| `sex` | F 4,604 / M 4,396 |
| `smoking` | never 5,221, current 2,062, former 1,717 |
| `diagnosis` prevalence | 0.2590 (2,331 of 9,000) |
| Prevalence with duplicates left in | 0.2584 — a 0.06 pp difference that is negligible here but the dedup still matters for Task E |
| `district_code` join | 9,000 of 9,000 match |
| Population (24 districts) | 57,857,000 |

**Cost of deduplication:** The prevalence shifts by only 0.06 percentage points (0.2584 → 0.2590), so the duplicates happen not to bias the headline number. That does not make them harmless — in Task E's pilot cohort (200 rows), duplicate inclusion could change a model's training set composition and affect cross-validated scores.
