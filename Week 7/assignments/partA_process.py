"""
partA_process.py — Week 7 Task A
Reads the four raw CSVs and regions.geojson, audits them, fixes what it
finds, and writes cleaned copies to clean/.
"""
import os, sys, json, re
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vizlib, geolib, tslib, dashlib

vizlib.style_defaults()

DATA = Path(__file__).resolve().parent / "data"
CLEAN = Path(__file__).resolve().parent / "clean"
CLEAN.mkdir(exist_ok=True)

decisions = []
def log_decision(what, detection, rule, rows):
    decisions.append({"What": what, "How detected": detection,
                      "Rule applied": rule, "Rows affected": rows})

print("=" * 72)
print("WEEK 7 — TASK A AUDIT")
print("=" * 72)

# =====================================================================
# 1. DISTRICT REGISTER
# =====================================================================
print("\n" + "=" * 72)
print("1. district_transit.csv")
print("=" * 72)

dist = pd.read_csv(DATA / "district_transit.csv")
print(f"Shape: {dist.shape}")
print(f"Dtypes:\n{dist.dtypes}\n")

# --- 1a. Check codes
print("Codes as filed:", dist["code"].tolist())
bad_codes = dist[~dist["code"].str.match(r"^D\d{2}$")]
print(f"Non-standard codes: {bad_codes['code'].tolist()}")

# Fix: 'd13' -> 'D13', 'D 20' -> 'D20', 'D00' is extra row
dist["code"] = dist["code"].str.strip().str.replace(" ", "").str.upper()
print(f"After normalising: {sorted(dist['code'].tolist())}")
log_decision("District code 'd13' lowercase", "str.match(r'^D\\d{2}$')",
             "Standardise to uppercase Dnn", 1)
log_decision("District code 'D 20' has space", "str.match(r'^D\\d{2}$')",
             "Remove internal whitespace", 1)

# --- 1b. Extra row D00 (Qilabad Capital Territory)
# Not one of the 24 districts in the geojson
geo = geolib.read_geojson(str(DATA / "regions.geojson"))
geo_codes = {f["properties"]["code"] for f in geo["features"]}
print(f"\nGeoJSON codes ({len(geo_codes)}): {sorted(geo_codes)}")
extra = dist[~dist["code"].isin(geo_codes)]
print(f"Register rows not in GeoJSON: {extra['code'].tolist()} -> {extra['district'].tolist()}")
log_decision("D00 (Qilabad Capital Territory) not in federation GeoJSON",
             "Left-anti-join on code vs regions.geojson",
             "Drop: not one of the 24 districts; keeping it inflates population to 60,747,000",
             1)
dist = dist[dist["code"].isin(geo_codes)].copy()
print(f"Rows after dropping D00: {len(dist)}")

# --- 1c. GeoJSON join before/after code repair
# Before repair: d13 and D 20 would have missed
print(f"GeoJSON features matched after repair: {dist['code'].isin(geo_codes).sum()} of {len(dist)}")

# --- 1d. Key uniqueness
print(f"Code unique: {dist['code'].is_unique}")

# --- 1e. fare_concession_pct — some are decimal fractions, not percentages
print(f"\nfare_concession_pct range: {dist['fare_concession_pct'].min()} – {dist['fare_concession_pct'].max()}")
decimal_mask = dist["fare_concession_pct"] < 1.0
print(f"Rows < 1.0 (look like fractions not %): {decimal_mask.sum()}")
print(f"  Values: {dist.loc[decimal_mask, 'fare_concession_pct'].tolist()}")
dist.loc[decimal_mask, "fare_concession_pct"] = dist.loc[decimal_mask, "fare_concession_pct"] * 100
log_decision("fare_concession_pct: 4 values < 1 (0.327, 0.326, 0.361, 0.426)",
             "Range check: all others 20-43%",
             "Multiply by 100: they are decimal fractions, not percentages", 4)
print(f"After repair: {dist['fare_concession_pct'].min():.1f} – {dist['fare_concession_pct'].max():.1f}")

# --- 1f. boardings_annual — 3 impossibly low values
pop = dist["population"]
bpr = dist["boardings_annual"] / pop
print(f"\nBoardings per resident: {bpr.min():.4f} – {bpr.max():.2f}")
low_mask = bpr < 1.0
print(f"Districts with < 1 boarding/resident/year: {dist.loc[low_mask, 'code'].tolist()}")
print(f"  Values: {dist.loc[low_mask, 'boardings_annual'].tolist()}")
# These are sentinel / code values (14551, 14668, 20302) — clearly thousands too low
# They should be multiplied by 1000 (they're in thousands)
dist.loc[low_mask, "boardings_annual"] = dist.loc[low_mask, "boardings_annual"] * 1000
log_decision("boardings_annual: 3 districts (D05, D15, D23) show < 1 boarding per resident",
             "boardings_annual / population < 1.0 while all others are 4.7–30.7",
             "Values are 14551, 14668, 20302 — multiply by 1000 to match the unit of the other rows",
             3)
print(f"After repair, total boardings: {dist['boardings_annual'].sum():,.0f}")
print(f"Population total: {dist['population'].sum():,.0f}")
print(f"Households total: {dist['households'].sum():,.0f}")

# --- 1g. road_km — negative values are sentinel codes
print(f"\nroad_km range: {dist['road_km'].min()} – {dist['road_km'].max()}")
neg_road = dist["road_km"] < 0
print(f"Negative road_km (sentinel): {neg_road.sum()} rows")
dist.loc[neg_road, "road_km"] = np.nan
log_decision("road_km: 2 districts have -1.0",
             "road_km < 0",
             "Replace with NaN: -1 is a sentinel code meaning 'not surveyed'", 2)
print(f"Usable road_km rows: {dist['road_km'].notna().sum()} of {len(dist)}")

# --- Summary checks
print(f"\n--- District register summary ---")
print(f"Rows in=25, out={len(dist)}")
print(f"Population: {dist['population'].sum():,.0f}")
print(f"Households: {dist['households'].sum():,.0f}")
print(f"Boardings annual: {dist['boardings_annual'].sum():,.0f}")
bpr2 = dist["boardings_annual"] / dist["population"] * 1000
print(f"Boardings per 1000 residents: {bpr2.min():.0f} – {bpr2.max():.0f}, "
      f"national pooled {dist['boardings_annual'].sum()/dist['population'].sum()*1000:.0f}")
print(f"fare_concession_pct: {dist['fare_concession_pct'].min():.1f} – {dist['fare_concession_pct'].max():.1f}")

dist.to_csv(CLEAN / "district_transit.csv", index=False)
print(f"Wrote clean/district_transit.csv ({len(dist)} rows)")

# =====================================================================
# 2. ROUTE TABLE
# =====================================================================
print("\n" + "=" * 72)
print("2. routes.csv")
print("=" * 72)

routes = pd.read_csv(DATA / "routes.csv")
print(f"Shape: {routes.shape}")
print(f"Distinct modes as filed: {routes['mode'].unique().tolist()}")
print(f"Mode value counts:\n{routes['mode'].value_counts().to_string()}")

# --- 2a. Mode labels — 6 unique but should be 4
mode_map = {
    "Metro": "Metro", "BRT": "BRT", "brt": "BRT",
    "Bus Rapid Transit": "BRT", "Bus": "Bus", "Ferry": "Ferry"
}
routes["mode"] = routes["mode"].map(mode_map)
log_decision("mode: 'brt' and 'Bus Rapid Transit' are BRT misspellings",
             "value_counts() shows 6 labels instead of 4",
             "Map to canonical 4: Metro, BRT, Bus, Ferry", 3)
print(f"\nAfter repair: {routes['mode'].value_counts().to_dict()}")

# --- 2b. punctuality_pct — sentinel 999.0
print(f"\npunctuality_pct range: {routes['punctuality_pct'].min()} – {routes['punctuality_pct'].max()}")
punc_bad = routes["punctuality_pct"] > 100
print(f"Values > 100 (sentinel 999): {punc_bad.sum()}")
routes.loc[punc_bad, "punctuality_pct"] = np.nan
log_decision("punctuality_pct: 3 routes have 999.0",
             "punctuality_pct > 100 — a percentage cannot exceed 100",
             "Replace with NaN: 999 is a sentinel code meaning 'not measured'", 3)
print(f"Usable: {routes['punctuality_pct'].notna().sum()} of {len(routes)}, "
      f"range {routes['punctuality_pct'].min():.1f} – {routes['punctuality_pct'].max():.1f}")

# --- 2c. cost_recovery_pct — 0.0 values are sentinel codes
print(f"\ncost_recovery_pct range: {routes['cost_recovery_pct'].min()} – {routes['cost_recovery_pct'].max()}")
zero_cr = routes["cost_recovery_pct"] == 0.0
print(f"Exactly 0.0 (sentinel): {zero_cr.sum()}")
routes.loc[zero_cr, "cost_recovery_pct"] = np.nan
log_decision("cost_recovery_pct: 2 routes have exactly 0.0",
             "A transit route cannot recover 0% of costs (it has fare revenue)",
             "Replace with NaN: 0.0 is a code meaning 'not reported'", 2)

# --- Route summary
print(f"\n--- Route table summary ---")
print(f"Rows: {len(routes)}, modes: {sorted(routes['mode'].unique())}")
print(f"Routes per mode: {routes.groupby('mode').size().to_dict()}")
print(f"Boardings summed over routes: {routes['boardings_annual'].sum():,.0f}")

# Overlap factor
ov = dashlib.overlap_factor(routes, "route_id", "districts_served",
                            "boardings_annual")
print(f"\nOverlap factor (districts_served): {ov['factor']:.3f}x")
print(f"  True total: {ov['true_total']:,.0f}")
print(f"  Attributed total: {ov['attributed_total']:,.0f}")
print(f"  Multi-district routes: {ov['units_multi']} of {ov['units']}")
print(f"  Mean districts per route: {ov['mean_parts']:.2f}, max: {ov['max_parts']}")

routes.to_csv(CLEAN / "routes.csv", index=False)
print(f"\nWrote clean/routes.csv ({len(routes)} rows)")

# =====================================================================
# 3. DAILY RETURNS
# =====================================================================
print("\n" + "=" * 72)
print("3. ridership_daily.csv")
print("=" * 72)

daily_raw = pd.read_csv(DATA / "ridership_daily.csv")
print(f"Rows as filed: {len(daily_raw)}")
print(f"Dtypes:\n{daily_raw.dtypes}\n")

# --- 3a. Date parsing
# Main format: YYYY-MM-DD. Some rows are DD/MM/YYYY.
iso_mask = daily_raw["date"].str.match(r"^\d{4}-\d{2}-\d{2}$")
other_mask = ~iso_mask
print(f"ISO format (YYYY-MM-DD): {iso_mask.sum()}")
print(f"Other format: {other_mask.sum()}")

# Parse: for ISO dates, use standard. For DD/MM/YYYY, parse as dayfirst.
dates_parsed = pd.to_datetime(daily_raw["date"], format="mixed", dayfirst=True)
daily_raw["date_parsed"] = dates_parsed

# Check: how many of the DD/MM/YYYY rows would be silently wrong with month-first?
other_dates = daily_raw.loc[other_mask, "date"]
would_fail = 0
would_swap = 0
for d in other_dates:
    parts = d.split("/")
    day, month = int(parts[0]), int(parts[1])
    if month > 12:
        would_fail += 1
    elif day != month and day <= 12:
        would_swap += 1
print(f"  Month-first would fail (day>12 in month slot): {would_fail}")
print(f"  Month-first would silently swap day/month: {would_swap}")
log_decision("date: 385 rows in DD/MM/YYYY instead of YYYY-MM-DD",
             "str.match for ISO format; 230 fail month-first, 155 silently swapped",
             "Parse all with dayfirst=True for DD/MM/YYYY rows, ISO for the rest", 385)

daily = daily_raw.copy()
daily["date"] = daily["date_parsed"]
daily = daily.drop(columns=["date_parsed"])

# --- 3b. Duplicates
print(f"\nChecking for exact re-submissions...")
dup_mask = daily.duplicated(subset=["date", "mode", "trips_scheduled",
                                     "trips_operated", "trips_on_time",
                                     "boardings", "delay_minutes"], keep="first")
n_dup = dup_mask.sum()
print(f"Exact duplicate rows: {n_dup}")
dup_rows = daily[dup_mask]
print(f"  All one mode: {dup_rows['mode'].unique().tolist()}")
print(f"  Month(s): {sorted(dup_rows['date'].dt.to_period('M').unique().astype(str))}")
log_decision("30 exact re-submitted rows, all one mode, all one month",
             "duplicated() on all columns except index",
             "Keep first occurrence, drop duplicates", 30)
daily = daily[~dup_mask].copy()
print(f"Rows after de-duplication: {len(daily)}")

# --- 3c. Impossible values: trips_on_time > trips_operated
impossible = daily["trips_on_time"] > daily["trips_operated"]
print(f"\nImpossible rows (trips_on_time > trips_operated): {impossible.sum()}")
if impossible.sum() > 0:
    print(daily.loc[impossible, ["date", "mode", "trips_operated", "trips_on_time"]].to_string())
log_decision("7 rows where trips_on_time > trips_operated",
             "trips_on_time > trips_operated — cannot have more on-time than operated",
             "Drop: the row is internally inconsistent and cannot be repaired", 7)
daily = daily[~impossible].copy()

# --- 3d. Calendar analysis
daily = daily.sort_values(["mode", "date"]).reset_index(drop=True)
modes = sorted(daily["mode"].unique())
date_min = daily["date"].min()
date_max = daily["date"].max()
print(f"\nReporting span: {date_min.date()} -> {date_max.date()}")
n_days = (date_max - date_min).days + 1
print(f"Days: {n_days}, x {len(modes)} modes = {n_days * len(modes)} slots")

full_idx = pd.MultiIndex.from_product(
    [pd.date_range(date_min, date_max, freq="D"), modes],
    names=["date", "mode"])
filed = daily.set_index(["date", "mode"]).index
missing_slots = full_idx.difference(filed)
print(f"Slots nobody filed: {len(missing_slots)}")

missing_df = pd.DataFrame(missing_slots.tolist(), columns=["date", "mode"])
print(f"Missing by mode: {missing_df.groupby('mode').size().to_dict()}")

# Longest gap
for m in modes:
    m_dates = sorted(daily.loc[daily["mode"] == m, "date"].unique())
    if len(m_dates) < 2:
        continue
    gaps = [(m_dates[i+1] - m_dates[i]).days for i in range(len(m_dates)-1)]
    max_gap = max(gaps)
    if max_gap > 5:
        idx = gaps.index(max_gap)
        print(f"  {m}: longest gap = {max_gap} days, "
              f"{m_dates[idx].date()} -> {m_dates[idx+1].date()}")

# Partial final period
cutoff = pd.Timestamp("2026-09-22")
late = daily[daily["date"] >= cutoff]
print(f"\nSlots from 2026-09-22 onward: {len(late)} of {(date_max - cutoff).days * len(modes) + len(modes)}")
print(f"Modes still filing: {sorted(late['mode'].unique())}")

# --- 3e. 12-month boardings
twelve_start = pd.Timestamp("2025-09-01")
twelve_end = pd.Timestamp("2026-08-31")
twelve = daily[(daily["date"] >= twelve_start) & (daily["date"] <= twelve_end)]
print(f"\nBoardings, 12 months to 2026-08-31: {twelve['boardings'].sum():,.0f}")

daily.to_csv(CLEAN / "ridership_daily.csv", index=False)
print(f"\nWrote clean/ridership_daily.csv ({len(daily)} rows)")

# =====================================================================
# 4. FARE TABLE
# =====================================================================
print("\n" + "=" * 72)
print("4. fare_revenue.csv")
print("=" * 72)

fare = pd.read_csv(DATA / "fare_revenue.csv")
print(f"Shape: {fare.shape}")
print(f"ticket_type values: {sorted(fare['ticket_type'].unique())}")

# --- 4a. Identify summary rows ("All tickets")
is_summary = fare["ticket_type"] == "All tickets"
parts = fare[~is_summary]
summaries = fare[is_summary]
print(f"Part rows: {len(parts)}, Summary rows ('All tickets'): {len(summaries)}")
print(f"Total rows: {len(fare)} = {len(parts)} + {len(summaries)}")

# Check: drilldown
dd = dashlib.drilldown_check(fare, "ticket_type", "trips",
                              within=["month", "mode"],
                              total_label="All tickets")
print(f"\nDrilldown check (trips):")
print(f"  sum_all_pct: {dd['sum_all_pct']:.1f}%")
print(f"  reconciles: {dd['reconciles']}")
print(f"  worst_abs: {dd['worst_abs']:.0f}")

dd_rev = dashlib.drilldown_check(fare, "ticket_type", "revenue_pkr",
                                  within=["month", "mode"],
                                  total_label="All tickets")
print(f"\nDrilldown check (revenue):")
print(f"  sum_all_pct: {dd_rev['sum_all_pct']:.1f}%")
print(f"  reconciles: {dd_rev['reconciles']}")

log_decision("fare_revenue.csv: 'All tickets' rows are summary totals mixed with parts",
             "drilldown_check() shows sum_all_pct = 200.0% and parts reconcile exactly",
             "Separate: use only part rows (Single/Daily/Monthly) for aggregation", 72)

# Use parts only for analysis
fare_clean = parts.copy()

# --- Summary
total_j = fare_clean["trips"].sum()
total_r = fare_clean["revenue_pkr"].sum()
print(f"\nJourneys (18 months, parts only): {total_j:,.0f}")
print(f"Revenue (18 months, parts only): {total_r:,.0f}")
print(f"Mean fare per journey: {total_r / total_j:.1f} PKR")

fare_clean.to_csv(CLEAN / "fare_revenue.csv", index=False)
print(f"\nWrote clean/fare_revenue.csv ({len(fare_clean)} rows)")

# =====================================================================
# 5. CHANNEL CONFLICTS and CVD REPORT
# =====================================================================
print("\n" + "=" * 72)
print("5. CHANNEL CONFLICTS & CVD REPORT")
print("=" * 72)

panels = [
    {"panel": "kpi_punctuality", "y": "punctuality_pct"},
    {"panel": "trend", "x": "date", "y": "boardings", "hue": "mode"},
    {"panel": "composition", "x": "month", "y": "share", "hue": "mode"},
    {"panel": "map", "lightness": "boardings_per_1000"},
    {"panel": "comparison", "x": "metric", "y": "mode", "hue": "mode"},
]
cc = dashlib.channel_conflicts(panels)
print(f"Channel conflicts ok: {cc['ok']}")
print(f"Conflicts: {cc['conflicts']}")
print(f"Positional: {cc['positional']}")
print(f"Redundant coding: {cc['redundant']}")

print(f"\nCVD Report (deutan):")
vizlib.cvd_report(vizlib.PALETTE["series"] + [vizlib.PALETTE["series_4th"]], "deutan")

print(f"\nPalette worst pair (deutan):")
wp = vizlib.worst_pair(vizlib.PALETTE["series"], "deutan")
print(f"  Slots {wp[0]}/{wp[1]}: {wp[2]} vs {wp[3]}, ΔE = {wp[4]:.1f} -> {vizlib.verdict(wp[4])}")

# =====================================================================
# DECISIONS TABLE
# =====================================================================
print("\n" + "=" * 72)
print("DECISIONS TABLE")
print("=" * 72)
dec_df = pd.DataFrame(decisions)
print(dec_df.to_markdown(index=False))

# Write decisions
with open(Path(__file__).resolve().parent / "partA_decisions.md", "w", encoding="utf-8") as f:
    f.write("# Task A — Decisions Table\n\n")
    f.write("| What | How detected | Rule applied | Rows affected |\n")
    f.write("|---|---|---|---|\n")
    for d in decisions:
        f.write(f"| {d['What']} | {d['How detected']} | {d['Rule applied']} | {d['Rows affected']} |\n")
    f.write("\n")

print("\nAll files written to clean/")
print("Done.")
