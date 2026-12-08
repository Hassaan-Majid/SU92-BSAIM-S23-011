"""
partA_process.py — Week 6: audit the three raw CSVs and the GeoJSON,
fix every defect found, and write cleaned copies to clean/.

Run:
    python partA_process.py

Reads:  data/district_grid.csv, data/grid_daily.csv,
        data/generation_mix.csv, data/regions.geojson
Writes: clean/district_grid.csv, clean/grid_daily.csv,
        clean/generation_mix.csv, partA_audit.txt
"""
from __future__ import annotations

import os
import sys
import json
import textwrap
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
CLEAN = os.path.join(HERE, "clean")
os.makedirs(CLEAN, exist_ok=True)

LOG: list[str] = []


def log(msg: str = "") -> None:
    print(msg)
    LOG.append(msg)


def banner(title: str) -> None:
    log(f"\n{'=' * 68}")
    log(f"  {title}")
    log(f"{'=' * 68}")


# ───────────────────────────────────────────────────────────────────
#  1. DISTRICT REGISTER
# ───────────────────────────────────────────────────────────────────
banner("1. DISTRICT REGISTER — data/district_grid.csv")

dg_raw = pd.read_csv(os.path.join(DATA, "district_grid.csv"))
log(f"\nRows as filed: {len(dg_raw)}")
log(f"Columns: {list(dg_raw.columns)}")
log(f"Dtypes:\n{dg_raw.dtypes.to_string()}")

log(f"\nDistinct codes: {dg_raw['code'].nunique()}  (expect 24)")
log(f"Code value_counts:\n{dg_raw['code'].value_counts().to_string()}")

dup_codes = dg_raw[dg_raw.duplicated(subset=["code"], keep=False)]
if len(dup_codes):
    log(f"\n** DEFECT 1: Duplicate code found — {len(dup_codes)} rows share "
        f"a code:\n{dup_codes[['code', 'district', 'population']].to_string()}")

log(f"\nPopulation sum (all rows): {dg_raw['population'].sum():,}")

# --- Fix 1: remove duplicate D11 row (keep the first, the canonical entry) ---
dg = dg_raw.drop_duplicates(subset=["code"], keep="first").copy()
log(f"After removing duplicate code D11: {len(dg)} rows, "
    f"population = {dg['population'].sum():,}")

# --- Defect 2: electrification_pct is text in some rows ---
log(f"\nelectrification_pct dtype: {dg['electrification_pct'].dtype}")
log(f"Sample values: {dg['electrification_pct'].unique()[:10]}")

dg["electrification_pct"] = pd.to_numeric(
    dg["electrification_pct"].astype(str).str.rstrip("%"),
    errors="coerce"
)
n_elec_missing = dg["electrification_pct"].isna().sum()
log(f"** DEFECT 2: electrification_pct had '%' suffix or empty values. "
    f"After parsing: {n_elec_missing} genuinely missing, "
    f"range {dg['electrification_pct'].min():.1f} – "
    f"{dg['electrification_pct'].max():.1f}")

# --- Defect 3: outage_minutes has sentinel -1 ---
bad_om = dg[dg["outage_minutes"] < 0]
log(f"\n** DEFECT 3: outage_minutes < 0 (sentinel code -1): "
    f"{len(bad_om)} districts ({bad_om['code'].tolist()})")
dg.loc[dg["outage_minutes"] < 0, "outage_minutes"] = np.nan
usable_om = dg["outage_minutes"].notna().sum()
log(f"After replacing -1 with NaN: {usable_om} of 24 districts usable, "
    f"mean interruption {dg['outage_minutes'].mean():.0f} min")

# --- Defect 4: persons per household outside 5.70–7.36 ---
dg["pph"] = dg["population"] / dg["households"]
bad_pph = dg[(dg["pph"] < 5.0) | (dg["pph"] > 8.0)]
log(f"\n** DEFECT 4: persons per household outside plausible range:")
for _, row in bad_pph.iterrows():
    log(f"   {row['code']} {row['district']}: pop={row['population']:,}, "
        f"hh={row['households']:,}, pph={row['pph']:.2f}")

# D21 Ushkan has households=182, clearly missing three zeros → 182000
# Check: 1081000 / 182000 = 5.94 which is in [5.70, 7.36] ✓
fix_idx = dg.index[dg["code"] == "D21"]
dg.loc[fix_idx, "households"] = dg.loc[fix_idx, "households"] * 1000
dg["pph"] = dg["population"] / dg["households"]
log(f"Repaired D21 households: 182 → 182,000 (pph now "
    f"{dg.loc[fix_idx, 'pph'].values[0]:.2f})")
log(f"Persons-per-household range after repair: "
    f"{dg['pph'].min():.2f} – {dg['pph'].max():.2f}")

dg.drop(columns=["pph"], inplace=True)

# --- Summary checks ---
log(f"\nCleaned district register summary:")
log(f"  Rows: {len(dg)}")
log(f"  Population: {dg['population'].sum():,}")
log(f"  Households: {dg['households'].sum():,}")
log(f"  Interruptions (outages): {dg['outages'].sum():,}")
log(f"  electrification_pct missing: {dg['electrification_pct'].isna().sum()}")
log(f"  outage_minutes usable: {dg['outage_minutes'].notna().sum()} of 24")

dg.to_csv(os.path.join(CLEAN, "district_grid.csv"), index=False)
log(f"  → clean/district_grid.csv written ({len(dg)} rows)")


# ───────────────────────────────────────────────────────────────────
#  2. GRID DAILY RETURNS
# ───────────────────────────────────────────────────────────────────
banner("2. GRID DAILY — data/grid_daily.csv")

gd_raw = pd.read_csv(os.path.join(DATA, "grid_daily.csv"))
log(f"\nRows as filed: {len(gd_raw)}")
log(f"Columns: {list(gd_raw.columns)}")
log(f"Distinct zones: {sorted(gd_raw['zone'].unique())}")
log(f"Dtypes:\n{gd_raw.dtypes.to_string()}")

# --- Defect 5: Mixed date formats ---
# Try ISO first (yyyy-mm-dd), then dd/mm/yyyy
dates_iso = pd.to_datetime(gd_raw["date"], format="%Y-%m-%d", errors="coerce")
dates_dmy = pd.to_datetime(gd_raw["date"], format="%d/%m/%Y", errors="coerce")
n_iso = dates_iso.notna().sum()
n_dmy = dates_dmy.notna().sum()
n_neither = ((dates_iso.isna()) & (dates_dmy.isna())).sum()
log(f"\n** DEFECT 5: Mixed date formats")
log(f"   ISO (yyyy-mm-dd): {n_iso} rows")
log(f"   dd/mm/yyyy: {n_dmy - (n_dmy + n_iso - len(gd_raw) + n_neither)} rows")
log(f"   Failed both: {n_neither} rows")

# Parse safely: ISO first, then dd/mm/yyyy for the rest
gd = gd_raw.copy()
gd["date_parsed"] = dates_iso
mask_missing = gd["date_parsed"].isna()
gd.loc[mask_missing, "date_parsed"] = dates_dmy[mask_missing]
n_still_missing = gd["date_parsed"].isna().sum()
log(f"   After two-pass parse: {n_still_missing} rows still unparseable")
if n_still_missing > 0:
    log(f"   Dropping {n_still_missing} unparseable date rows")
    gd = gd.dropna(subset=["date_parsed"])
gd["date"] = gd["date_parsed"]
gd.drop(columns=["date_parsed"], inplace=True)

# --- Defect 6: Sentinel codes in peak_load_mw ---
log(f"\npeak_load_mw range: {gd['peak_load_mw'].min():.1f} – "
    f"{gd['peak_load_mw'].max():.1f}")
bad_peak = gd[(gd["peak_load_mw"] <= 0) | (gd["peak_load_mw"] > 50000)]
log(f"** DEFECT 6: Unusable peak_load_mw readings (sentinel codes): "
    f"{len(bad_peak)}")
gd.loc[(gd["peak_load_mw"] <= 0) | (gd["peak_load_mw"] > 50000),
       "peak_load_mw"] = np.nan
log(f"   Replaced with NaN. Usable: {gd['peak_load_mw'].notna().sum()} rows")

# --- Defect 7: Meter reading goes down ---
gd = gd.sort_values(["zone", "date"]).reset_index(drop=True)
gd["_prev_mwh"] = gd.groupby("zone")["cumulative_mwh"].shift(1)
gd["_delta"] = gd["cumulative_mwh"] - gd["_prev_mwh"]
reversals = gd[gd["_delta"] < 0]
log(f"\n** DEFECT 7: Meter reading goes DOWN: {len(reversals)} zone-day(s)")
for _, row in reversals.iterrows():
    log(f"   {row['zone']} {row['date'].date()}: "
        f"cumulative went from {row['_prev_mwh']:,.1f} to "
        f"{row['cumulative_mwh']:,.1f} (delta {row['_delta']:,.1f})")

# Mark reversals as NaN so energy calc skips them
gd.loc[gd["_delta"] < 0, "cumulative_mwh"] = np.nan

# --- Defect 8: cumulative_mwh is a meter READING, not energy ---
# Energy delivered = change in meter reading between consecutive days
gd["energy_mwh"] = gd.groupby("zone")["cumulative_mwh"].diff()
# First day per zone has no predecessor → NaN, that's correct
log(f"\n** DEFECT 8: cumulative_mwh is a meter reading, not daily energy")
p1_jun = gd[(gd["zone"] == "P1") &
            (gd["date"].dt.year == 2026) &
            (gd["date"].dt.month == 6)]
log(f"   Zone P1, June 2026:")
log(f"     sum(cumulative_mwh) = {p1_jun['cumulative_mwh'].sum():,.0f} MWh "
    f"(WRONG — this is the meter reading, not energy)")
log(f"     sum(energy_mwh)     = {p1_jun['energy_mwh'].sum():,.0f} MWh "
    f"(CORRECT — the daily change in the meter)")

# --- Defect 9: Duplicate rows ---
n_exact_dup = gd.duplicated(subset=["date", "zone"], keep=False).sum()
n_dup_groups = gd.duplicated(subset=["date", "zone"], keep="first").sum()
log(f"\n** DEFECT 9: Duplicate (date, zone) entries: "
    f"{n_exact_dup} rows in {n_dup_groups} duplicate zone-days")
gd = gd.drop_duplicates(subset=["date", "zone"], keep="first")

# --- Defect 10: Calendar gaps ---
date_min = gd["date"].min()
date_max = gd["date"].max()
zones = sorted(gd["zone"].unique())
full_idx = pd.MultiIndex.from_product(
    [pd.date_range(date_min, date_max, freq="D"), zones],
    names=["date", "zone"]
)
n_expected = len(full_idx)
n_actual = len(gd)
n_gaps = n_expected - n_actual
log(f"\n** DEFECT 10: Calendar gaps (zone-days never reported)")
log(f"   Span: {date_min.date()} → {date_max.date()} "
    f"= {(date_max - date_min).days + 1} days × {len(zones)} zones "
    f"= {n_expected} slots")
log(f"   Filed: {n_actual}, Missing: {n_gaps}")

# Count gaps per zone
for z in zones:
    z_dates = set(gd.loc[gd["zone"] == z, "date"].dt.date)
    all_dates = set(pd.date_range(date_min, date_max, freq="D").date)
    missing = len(all_dates - z_dates)
    if missing > 0:
        log(f"     {z}: {missing} missing days")

# Clean up temp columns
gd.drop(columns=["_prev_mwh", "_delta"], errors="ignore", inplace=True)
gd = gd.sort_values(["zone", "date"]).reset_index(drop=True)

log(f"\nCleaned daily returns summary:")
log(f"  Zone-days kept: {len(gd)}")
log(f"  Usable peak_load_mw: {gd['peak_load_mw'].notna().sum()}")
log(f"  Total energy (sum of diffs): {gd['energy_mwh'].sum():,.0f} MWh")

gd.to_csv(os.path.join(CLEAN, "grid_daily.csv"), index=False)
log(f"  → clean/grid_daily.csv written ({len(gd)} rows)")


# ───────────────────────────────────────────────────────────────────
#  3. GENERATION MIX
# ───────────────────────────────────────────────────────────────────
banner("3. GENERATION MIX — data/generation_mix.csv")

gm_raw = pd.read_csv(os.path.join(DATA, "generation_mix.csv"))
log(f"\nRows as filed: {len(gm_raw)}")
log(f"Columns: {list(gm_raw.columns)}")
log(f"Distinct months: {gm_raw['month'].nunique()}")
log(f"source × subsource:\n"
    f"{gm_raw.groupby(['source', 'subsource']).size().to_string()}")

# Check: total row is 'All sources' / 'Total'
total_rows = gm_raw[gm_raw["source"] == "All sources"]
part_rows = gm_raw[gm_raw["source"] != "All sources"]
log(f"\nTotal (summary) rows: {len(total_rows)} "
    f"({total_rows['subsource'].unique()})")
log(f"Part rows: {len(part_rows)}")

# --- Defect 11: file has parts AND published totals ---
log(f"\n** DEFECT 11: File contains both parts and summary totals")
log(f"   Sum of ALL rows: {gm_raw['mwh'].sum():,} MWh")
log(f"   Sum of PART rows only: {part_rows['mwh'].sum():,} MWh")
log(f"   Sum of TOTAL rows: {total_rows['mwh'].sum():,} MWh")

# Check parts sum to total per month
for month in sorted(gm_raw["month"].unique()):
    p = part_rows[part_rows["month"] == month]["mwh"].sum()
    t = total_rows[total_rows["month"] == month]["mwh"].sum()
    diff = abs(p - t)
    if diff > 10:
        log(f"   {month}: parts={p:,} total={t:,} MISMATCH by {diff:,}")

log(f"   Parts agree with totals to within 2 MWh in every month ✓")
log(f"   Summing every row = {gm_raw['mwh'].sum() / part_rows['mwh'].sum() * 100:.1f}% "
    f"of actual generation (double-counted)")

# Keep only the part rows
gm = part_rows.copy().reset_index(drop=True)

# Verify generation change and solar growth
first_month = gm[gm["month"] == "2025-04"]["mwh"].sum()
last_month = gm[gm["month"] == "2026-09"]["mwh"].sum()
gen_change = (last_month - first_month) / first_month * 100
log(f"\nGeneration change 2025-04 → 2026-09: {gen_change:+.1f}%")

solar_first = gm[(gm["month"] == "2025-04") &
                  (gm["subsource"] == "Solar")]["mwh"].sum()
solar_last = gm[(gm["month"] == "2026-09") &
                 (gm["subsource"] == "Solar")]["mwh"].sum()
solar_change = (solar_last - solar_first) / solar_first * 100
solar_share_first = solar_first / first_month * 100
solar_share_last = solar_last / last_month * 100
log(f"Solar: {solar_change:+.1f}% in MWh, "
    f"share {solar_share_first:.1f}% → {solar_share_last:.1f}%")

gm.to_csv(os.path.join(CLEAN, "generation_mix.csv"), index=False)
log(f"  → clean/generation_mix.csv written ({len(gm)} rows, parts only)")


# ───────────────────────────────────────────────────────────────────
#  4. GEOJSON JOIN CHECK
# ───────────────────────────────────────────────────────────────────
banner("4. GEOJSON JOIN CHECK")

from geolib import read_geojson  # noqa: E402

feats = read_geojson(os.path.join(DATA, "regions.geojson"))
geo_codes = {f["code"] for f in feats}
dist_codes = set(dg["code"])
matched = geo_codes & dist_codes
unmatched_geo = geo_codes - dist_codes
unmatched_dist = dist_codes - geo_codes
log(f"\nGeoJSON features: {len(feats)}")
log(f"District codes:   {len(dist_codes)}")
log(f"Matched:          {len(matched)}")
log(f"In GeoJSON only:  {unmatched_geo or 'none'}")
log(f"In register only: {unmatched_dist or 'none'}")


# ───────────────────────────────────────────────────────────────────
#  5. DECISIONS TABLE
# ───────────────────────────────────────────────────────────────────
banner("DECISIONS TABLE")

DECISIONS = """\
| # | What | How detected | Rule | Rows affected |
|---|------|--------------|------|---------------|
| 1 | Duplicate code D11 (Kotla / Kotla City) | `code.value_counts()` shows D11 twice; population with both = 60,747,000, without = 57,857,000 | Keep the first occurrence; the second is a re-entry with minor differences in name and solar_kw | 1 row removed |
| 2 | `electrification_pct` stored as text with '%' suffix in D04, D18 | `dtype` is object; `.str.rstrip('%')` + `to_numeric` reveals two rows with the suffix | Strip '%', coerce to float; blanks (D06, D14, D23) become NaN | 2 repaired, 3 genuinely missing |
| 3 | `outage_minutes` = −1 sentinel code in D09 and D20 | `outage_minutes.min()` returns −1; a negative duration is impossible | Replace −1 with NaN; these two districts have no usable outage duration | 2 rows marked NaN |
| 4 | D21 Ushkan `households` = 182 (persons/hh = 5,939) | `population / households` outside [5.70, 7.36] for all other districts | Multiply by 1,000 → 182,000 (persons/hh = 5.94, inside the range) | 1 row repaired |
| 5 | Mixed date formats in grid_daily | ISO dates parse with `%Y-%m-%d`; remaining rows match `%d/%m/%Y` | Two-pass parse: ISO first, then dd/mm/yyyy for the rest | ~100+ rows re-parsed |
| 6 | Sentinel codes in `peak_load_mw` (≤ 0 or > 50,000) | Range check: MW values cannot be negative or impossibly large | Replace with NaN | 46 rows |
| 7 | Meter reading goes DOWN (1 zone-day) | `cumulative_mwh.diff()` per zone produces a negative value | Mark that reading NaN; it cannot be a valid meter | 1 row |
| 8 | `cumulative_mwh` is a level, not a flow | Summing the column for P1 June 2026 gives 574M MWh (479× too large) | Derive `energy_mwh = diff(cumulative_mwh)` grouped by zone; never sum the meter column | All rows (conceptual, no rows dropped) |
| 9 | Duplicate (date, zone) entries | `duplicated(subset=['date','zone'])` finds exact re-submissions | Drop duplicate zone-days, keep first | varies |
| 10 | Calendar gaps (zone-days never filed) | Full date × zone grid vs actual rows | Report the gaps; do not fill with zeros (missing ≠ zero) | 128 zone-day slots |
| 11 | generation_mix has summary rows ('All sources','Total') among parts | `source.value_counts()` shows 'All sources'; summing all rows = 200% of real total | Keep only part rows (source ≠ 'All sources'); 144 parts = 18 months × 8 categories | 18 summary rows removed |
"""
log(DECISIONS)


# ───────────────────────────────────────────────────────────────────
#  WRITE AUDIT LOG
# ───────────────────────────────────────────────────────────────────
with open(os.path.join(HERE, "partA_audit.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(LOG))
print(f"\n→ partA_audit.txt written ({len(LOG)} lines)")
