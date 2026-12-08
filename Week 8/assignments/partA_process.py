"""
Part A — Raw → Audit → Clean
Week 8: Federal Ministry of Health screening drive.
Reads three CSVs + GeoJSON, audits them, fixes 20 deliberate defects,
writes cleaned copies to clean/.

CDB601220 · SU92-BSAIM-S23-011
"""
from __future__ import annotations
import os, json, re
import numpy as np
import pandas as pd

import vizlib
from vizlib import PALETTE
import edalib

vizlib.style_defaults()

DATA   = os.path.join(os.path.dirname(__file__), "data")
CLEAN  = os.path.join(os.path.dirname(__file__), "clean")
os.makedirs(CLEAN, exist_ok=True)

# ── 1. Read raw files ──────────────────────────────────────────────────
# insurance: pandas reads "N/A" as NaN; re-read once with keep_default_na=False
sp_raw = pd.read_csv(os.path.join(DATA, "screening_panel.csv"))
sp_raw_literal = pd.read_csv(os.path.join(DATA, "screening_panel.csv"),
                             keep_default_na=False)
lb_raw = pd.read_csv(os.path.join(DATA, "lab_batches.csv"))
dh_raw = pd.read_csv(os.path.join(DATA, "district_health.csv"))
with open(os.path.join(DATA, "regions.geojson")) as f:
    geo = json.load(f)
pca5 = pd.read_csv(os.path.join(DATA, "pca_five.csv"))

print("=" * 70)
print("PART A — AUDIT")
print("=" * 70)

# ── 2. SCREENING PANEL audit ──────────────────────────────────────────
print("\n--- screening_panel.csv ---")
print(f"Shape: {sp_raw.shape[0]} rows × {sp_raw.shape[1]} columns")

# 2a. audit_frame
af = edalib.audit_frame(sp_raw, key="patient_id")
print(f"\nKey unique: {af.attrs['key_unique']}")
print(f"Key duplicates: {af.attrs['key_duplicates']}")
print(f"\nText columns: {af[af['dtype']=='object'].shape[0]}")
print(f"Numeric columns: {af[af['dtype']!='object'].shape[0]}")
text_but_num = af[af["text_but_numeric"]]
if len(text_but_num):
    print(f"Text columns that should be numeric: {list(text_but_num.index)}")
constant = af[af["constant"]]
if len(constant):
    print(f"Constant columns (1 distinct value): {list(constant.index)}")
print(f"\nMissing values:")
for c in af.index:
    m = af.loc[c, "missing"]
    if m > 0:
        print(f"  {c}: {m} ({af.loc[c, 'missing_pct']:.1f}%)")

# 2b. duplicate_report
dr = edalib.duplicate_report(sp_raw, "patient_id")
print(f"\nDuplicate report:")
for k, v in dr.items():
    if k != "conflict_columns":
        print(f"  {k}: {v}")
    else:
        print(f"  conflict_columns: {v}")

# 2c. code_scan
cs = edalib.code_scan(sp_raw)
print(f"\nOperator codes found:")
print(cs.to_string(index=False))

# 2d. missingness_report
mr = edalib.missingness_report(sp_raw)
print(f"\nMissingness report:")
print(mr.to_string(index=False))

# 2e. twin_columns
tw = edalib.twin_columns(sp_raw)
print(f"\nTwin columns (|r| > 0.95): {tw['n_pairs']} pairs")
for a, b, r in tw["pairs"]:
    print(f"  {a} / {b}: r = {r:.6f}")
print(f"Exactly dependent columns: {tw['n_dependent']}")
for c, resid in tw["dependent"]:
    print(f"  {c} (residual {resid:.8f})")

# 2f. constant_columns
cc = edalib.constant_columns(sp_raw)
near_const = cc[cc["near_constant"]]
print(f"\nNear-constant columns:")
print(near_const.to_string(index=False))

# 2g. Spelling checks
for col in ["sex", "smoking", "diet_quality", "district_code", "district_name"]:
    print(f"\n{col}: {sp_raw[col].nunique()} distinct spellings")
    print(f"  {sp_raw[col].value_counts().to_dict()}")

# 2h. Insurance: check what pandas read as NaN
ins_literal = sp_raw_literal["insurance"]
ins_na_rows = ins_literal[ins_literal == "N/A"]
ins_empty = ins_literal[ins_literal == ""]
print(f"\ninsurance: pandas shows {sp_raw['insurance'].isna().sum()} NaN")
print(f"  File literally has 'N/A' in {len(ins_na_rows)} cells")
print(f"  File has empty cells in {len(ins_empty)} rows")

# 2i. Date formats
iso_mask = sp_raw["visit_date"].str.match(r"^\d{4}-\d{2}-\d{2}$", na=False)
dmy_mask = sp_raw["visit_date"].str.match(r"^\d{2}/\d{2}/\d{4}$", na=False)
print(f"\nvisit_date formats:")
print(f"  yyyy-mm-dd: {iso_mask.sum()}")
print(f"  dd/mm/yyyy: {dmy_mask.sum()}")

# Check how many dd/mm/yyyy rows would fail or silently error with month-first
dmy_rows = sp_raw.loc[dmy_mask, "visit_date"]
fail_monthfirst = 0
silent_wrong = 0
for d in dmy_rows:
    parts = d.split("/")
    dd, mm = int(parts[0]), int(parts[1])
    if dd > 12:
        fail_monthfirst += 1
    elif dd != mm and dd <= 12:
        silent_wrong += 1
print(f"  Month-first would FAIL on: {fail_monthfirst}")
print(f"  Month-first would silently swap day/month: {silent_wrong}")

# 2j. Impossible values
dbp_ge_sbp = sp_raw.loc[
    (pd.to_numeric(sp_raw["dbp_mmhg"], errors="coerce") >=
     pd.to_numeric(sp_raw["sbp_mmhg"], errors="coerce")) &
    (pd.to_numeric(sp_raw["sbp_mmhg"], errors="coerce") > 0)
]
print(f"\nRows where dbp >= sbp (and sbp > 0): {len(dbp_ge_sbp)}")

bmi_num = pd.to_numeric(sp_raw["bmi"], errors="coerce")
bmi_bad = sp_raw[(bmi_num < 12) | (bmi_num > 70)]
print(f"Rows where bmi outside 12–70: {len(bmi_bad)}")

# Age band vs age_years
age_ok = sp_raw[pd.to_numeric(sp_raw["age_years"], errors="coerce").between(1, 120)]
def expected_band(age):
    if age < 30: return "18-29"
    if age < 45: return "30-44"
    if age < 60: return "45-59"
    return "60+"
age_ok = age_ok.copy()
age_ok["expected_band"] = age_ok["age_years"].astype(float).apply(expected_band)
mismatch = age_ok[age_ok["age_band"] != age_ok["expected_band"]]
print(f"Rows with usable age: {len(age_ok)}")
print(f"Age band disagrees with age_years: {len(mismatch)}")

# 2k. Join checks
batch_in_lab = set(lb_raw["batch_id"])
batch_miss = sp_raw[~sp_raw["batch_id"].isin(batch_in_lab)]
print(f"\nbatch_id not in lab_batches: {len(batch_miss)} rows, "
      f"{batch_miss['batch_id'].nunique()} distinct unknown ids")

# ── 3. LAB BATCHES audit ──────────────────────────────────────────────
print("\n\n--- lab_batches.csv ---")
print(f"Shape: {lb_raw.shape}")
print(f"Distinct batch_id: {lb_raw['batch_id'].nunique()}")
lb_dup = lb_raw[lb_raw.duplicated(subset=["batch_id"], keep=False)]
print(f"Rows with duplicate batch_id: {len(lb_dup)}")
print(f"machine spellings: {lb_raw['machine'].nunique()} -> {lb_raw['machine'].value_counts().to_dict()}")

# Check calibration dates vs last visit date
last_visit = pd.to_datetime(sp_raw["visit_date"], errors="coerce").max()
lb_raw_dates = pd.to_datetime(lb_raw["calibration_date"], errors="coerce")
future_cal = lb_raw[lb_raw_dates > last_visit]
print(f"Last visit date: {last_visit.date()}")
print(f"Calibration dates after last visit: {len(future_cal)}")
if len(future_cal):
    print(f"  {future_cal[['batch_id','calibration_date']].to_string(index=False)}")

# ── 4. DISTRICT HEALTH audit ─────────────────────────────────────────
print("\n\n--- district_health.csv ---")
print(f"Shape: {dh_raw.shape}")
print(f"Distinct code: {dh_raw['code'].nunique()}")
print(f"Population sum (all rows): {dh_raw['population'].sum():,}")
dh_dup = dh_raw[dh_raw.duplicated(subset=["code"], keep=False)]
if len(dh_dup):
    print(f"Rows with duplicate code: {len(dh_dup)}")
    print(dh_dup[["code", "district", "population"]].to_string(index=False))

# ══════════════════════════════════════════════════════════════════════
# CLEANING
# ══════════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("CLEANING")
print("=" * 70)

# ── Clean district_health ─────────────────────────────────────────────
# Defect 1: extra row (25 rows for 24 districts) — drop duplicate code
dh = dh_raw.drop_duplicates(subset=["code"], keep="first").copy()
print(f"\ndistrict_health: {len(dh_raw)} -> {len(dh)} rows")
print(f"Population after cleaning: {dh['population'].sum():,}")

# ── Clean lab_batches ─────────────────────────────────────────────────
# Defect 2: duplicate batch_id row
lb = lb_raw.drop_duplicates(subset=["batch_id"], keep="first").copy()

# Defect 3: future calibration date -> set to NaT
lb["calibration_date"] = pd.to_datetime(lb["calibration_date"], errors="coerce")
lb.loc[lb["calibration_date"] > last_visit, "calibration_date"] = pd.NaT

# Defect 4: machine spelling variants -> standardise
machine_map = {}
for m in lb["machine"].unique():
    clean_m = re.sub(r"[\s_-]+", " ", m.strip().lower())
    machine_map[m] = clean_m
lb["machine"] = lb["machine"].map(machine_map)
# Further normalise to canonical forms
machine_canonical = lb["machine"].value_counts().to_dict()
print(f"\nlab_batches: {len(lb_raw)} -> {len(lb)} rows")
print(f"Machine labels: {lb_raw['machine'].nunique()} -> {lb['machine'].nunique()}")

# ── Clean screening_panel ─────────────────────────────────────────────
sp = sp_raw.copy()

# FIX 1: insurance — restore "N/A" strings that pandas ate
sp["insurance"] = sp_raw_literal["insurance"]
sp.loc[sp["insurance"] == "", "insurance"] = np.nan
sp.loc[sp["insurance"] == "N/A", "insurance"] = "none"

# FIX 2: sex — standardise 8 spellings to M/F
sex_map = {}
for v in sp["sex"].dropna().unique():
    low = v.strip().lower()
    if low in ("m", "male", "mal", "masculine"):
        sex_map[v] = "M"
    else:
        sex_map[v] = "F"
sp["sex"] = sp["sex"].map(sex_map)

# FIX 3: smoking — standardise 12 spellings to never/current/former
smoke_map = {}
for v in sp["smoking"].dropna().unique():
    low = v.strip().lower()
    if "never" in low or "non" in low or "no" in low:
        smoke_map[v] = "never"
    elif "current" in low or "yes" in low or "active" in low or "daily" in low:
        smoke_map[v] = "current"
    else:
        smoke_map[v] = "former"
sp["smoking"] = sp["smoking"].map(smoke_map)

# FIX 4: diet_quality — standardise 6 spellings to poor/fair/good
diet_map = {}
for v in sp["diet_quality"].dropna().unique():
    low = v.strip().lower()
    if "poor" in low or "bad" in low:
        diet_map[v] = "poor"
    elif "good" in low or "excellent" in low:
        diet_map[v] = "good"
    else:
        diet_map[v] = "fair"
sp["diet_quality"] = sp["diet_quality"].map(diet_map)

# FIX 5: district_code — standardise 26 spellings to 24
valid_codes = set(dh["code"])
dc_map = {}
for v in sp["district_code"].dropna().unique():
    clean = v.strip().upper().replace(" ", "")
    if clean.startswith("D") and clean[1:].isdigit():
        num = int(clean[1:])
        canonical = f"D{num:02d}"
        if canonical in valid_codes:
            dc_map[v] = canonical
if len(dc_map) < sp["district_code"].nunique():
    for v in sp["district_code"].dropna().unique():
        if v not in dc_map:
            clean = v.strip().upper().replace(" ", "")
            if clean.startswith("D") and clean[1:].isdigit():
                dc_map[v] = f"D{int(clean[1:]):02d}"
            else:
                dc_map[v] = v
sp["district_code"] = sp["district_code"].map(dc_map)

# FIX 6: district_name — rebuild from district_code using register
code_to_name = dict(zip(dh["code"], dh["district"]))
sp["district_name"] = sp["district_code"].map(code_to_name)

# FIX 7: visit_date — parse both formats correctly
def parse_date(d):
    if pd.isna(d):
        return pd.NaT
    d = str(d).strip()
    if re.match(r"^\d{4}-\d{2}-\d{2}$", d):
        return pd.to_datetime(d, format="%Y-%m-%d", errors="coerce")
    if re.match(r"^\d{2}/\d{2}/\d{4}$", d):
        return pd.to_datetime(d, format="%d/%m/%Y", errors="coerce")
    return pd.NaT

sp["visit_date"] = sp["visit_date"].apply(parse_date)

# FIX 8: operator codes -> NaN
sp["hba1c_pct"] = pd.to_numeric(sp["hba1c_pct"], errors="coerce")
sp.loc[sp["hba1c_pct"] == -1, "hba1c_pct"] = np.nan

sp["vitd_ngml"] = pd.to_numeric(sp["vitd_ngml"], errors="coerce")
sp.loc[sp["vitd_ngml"] == 9999, "vitd_ngml"] = np.nan

sp["ferritin_ngml"] = pd.to_numeric(sp["ferritin_ngml"], errors="coerce")
sp.loc[sp["ferritin_ngml"] == -9, "ferritin_ngml"] = np.nan

sp["age_years"] = pd.to_numeric(sp["age_years"], errors="coerce")
sp.loc[sp["age_years"] == 999, "age_years"] = np.nan
sp.loc[sp["age_years"] == 0, "age_years"] = np.nan

sp["sbp_mmhg"] = pd.to_numeric(sp["sbp_mmhg"], errors="coerce")
sp.loc[sp["sbp_mmhg"] == 0, "sbp_mmhg"] = np.nan

# FIX 9: impossible values -> NaN
sp["dbp_mmhg"] = pd.to_numeric(sp["dbp_mmhg"], errors="coerce")
mask_bp = sp["dbp_mmhg"] >= sp["sbp_mmhg"]
sp.loc[mask_bp & sp["sbp_mmhg"].notna(), "sbp_mmhg"] = np.nan
sp.loc[mask_bp & sp["dbp_mmhg"].notna(), "dbp_mmhg"] = np.nan

sp["bmi"] = pd.to_numeric(sp["bmi"], errors="coerce")
sp.loc[(sp["bmi"] < 12) | (sp["bmi"] > 70), "bmi"] = np.nan

# FIX 10: age_band — recompute from age_years
def compute_band(age):
    if pd.isna(age): return np.nan
    age = float(age)
    if age < 30: return "18-29"
    if age < 45: return "30-44"
    if age < 60: return "45-59"
    return "60+"
sp["age_band"] = sp["age_years"].apply(compute_band)

# FIX 11: drop near-constant columns
sp = sp.drop(columns=["panel_version"])

# FIX 12: deduplicate — keep latest visit_date per patient_id
sp = sp.sort_values("visit_date", ascending=False)
sp = sp.drop_duplicates(subset=["patient_id"], keep="first")
sp = sp.sort_values("patient_id").reset_index(drop=True)

print(f"\nscreening_panel after cleaning:")
print(f"  Rows: {len(sp)}")
print(f"  Distinct district_code: {sp['district_code'].nunique()}")
print(f"  Distinct district_name: {sp['district_name'].nunique()}")
print(f"  sex: {sp['sex'].value_counts().to_dict()}")
print(f"  smoking: {sp['smoking'].value_counts().to_dict()}")
print(f"  Prevalence of diagnosis: {sp['diagnosis'].mean():.4f} "
      f"({int(sp['diagnosis'].sum())} of {len(sp)})")
print(f"  Join to district_health: {sp['district_code'].isin(dh['code']).sum()} of {len(sp)}")

# ── Write cleaned files ───────────────────────────────────────────────
sp.to_csv(os.path.join(CLEAN, "screening_panel.csv"), index=False)
lb.to_csv(os.path.join(CLEAN, "lab_batches.csv"), index=False)
dh.to_csv(os.path.join(CLEAN, "district_health.csv"), index=False)

print(f"\nCleaned files written to {CLEAN}/")
print("Done.")
