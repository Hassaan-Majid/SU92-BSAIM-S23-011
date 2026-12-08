"""
Part A — Rebuild nine charts, then take them apart.
Each case: rebuild the misleading chart, diagnose why it lies, produce the
honest redesign.  Exports: case01_bad.png … case09_bad.png and
case01_fix.png … case09_fix.png.
"""
import os, sys, math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.collections import PatchCollection

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vizlib import PALETTE, style_defaults, save_fig
from geolib import (read_geojson, choropleth, outlines, prop_symbols,
                     size_legend, breaks, gvf, class_of,
                     scale_frame, corr_chain, pcp, funnel_limits,
                     equal_area_xy, polygon_area_km2, representative_point)

style_defaults()

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

hi = pd.read_csv(os.path.join(DATA, "health_indicators.csv"))
dh = pd.read_csv(os.path.join(DATA, "district_health.csv"))
feats = read_geojson(os.path.join(DATA, "districts.geojson"))
flat = pd.read_csv(os.path.join(DATA, "case05_flat_rates.csv"))
small = pd.read_csv(os.path.join(DATA, "smallarea_cases.csv"))
profiles = pd.read_csv(os.path.join(DATA, "region_profiles.csv"))

NOTE = "Source: synthetic data, CDB601220 Week 5."


# ================================================================ CASE 1
# "Population and healthcare access are unrelated"
# BUG: s = pop_m**2 — scatter's s parameter IS area, so area ∝ pop_m^2 and
# the visual impression ∝ pop_m^4.  Small countries vanish.
fig, ax = plt.subplots(figsize=(8, 5))
ax.scatter(hi.gdp_pc, hi.healthcare_access, s=hi.pop_m**2,
           alpha=0.55, color=PALETTE["series"][0], edgecolor="white", lw=0.5)
ax.set_xscale("log")
ax.set_xlabel("GDP per capita (USD, log scale)")
ax.set_ylabel("Healthcare access index (0–100)")
ax.set_title("Published: 'Population and healthcare access are unrelated'")
save_fig(fig, os.path.join(HERE, "case01_bad.png"),
         note=f"n={len(hi)}. Mark area = pop_m². {NOTE}")
plt.close(fig)

# Self-check
area_ratio = hi.pop_m.max()**2 / hi.pop_m.min()**2
tiny = (hi.pop_m**2 < 1).sum()
print(f"Case 1 self-check: 60 marks, largest/smallest area = {area_ratio:.0f}x, "
      f"{tiny} countries < 1 pt²")

# FIX: area ∝ pop_m (the VALUE drives the AREA)
LO, HI_SZ = 15, 900
sizes = LO + (HI_SZ - LO) * hi.pop_m / hi.pop_m.max()
fig, ax = plt.subplots(figsize=(8, 5))
ax.scatter(hi.gdp_pc, hi.healthcare_access, s=sizes,
           alpha=0.55, color=PALETTE["series"][0], edgecolor="white", lw=0.5)
ax.set_xscale("log")
ax.set_xlabel("GDP per capita (USD, log scale)")
ax.set_ylabel("Healthcare access index (0–100)")
ax.set_title("Redesign: area proportional to population (not pop²)")
size_legend(ax, hi.pop_m.values, max_pt=HI_SZ, title="Population (M)",
            fmt="{:,.1f}")
save_fig(fig, os.path.join(HERE, "case01_fix.png"),
         note=f"n={len(hi)}. sizes=({LO}, {HI_SZ}), area ∝ pop_m. {NOTE}")
plt.close(fig)


# ================================================================ CASE 2
# "Outbreak concentrated around the capital"
# BUG: choropleth of RAW cases = population map (r ≈ +0.99).
vals_raw = dict(zip(dh.code, dh.cases))
fig, ax = plt.subplots(figsize=(7, 6))
edges = choropleth(ax, feats, vals_raw, scheme="natural", k=5,
                   legend_title="Cases (count)")
ax.set_title("Published: 'Outbreak concentrated around the capital'")
save_fig(fig, os.path.join(HERE, "case02_bad.png"),
         note=f"n={len(dh)} districts, {dh.cases.sum():,} cases. "
              f"Choropleth of RAW count. {NOTE}")
plt.close(fig)

# Self-check
print(f"Case 2 self-check: {len(dh)} districts, {dh.cases.sum():,} cases, "
      f"pop {dh.population.sum():,}")
top3 = dh.nlargest(3, "cases").code.tolist()
print(f"  Top 3 by count: {top3}")

# FIX: normalize to cases per 100,000
dh["rate"] = dh.cases / dh.population * 1e5
vals_rate = dict(zip(dh.code, dh.rate))
fig, ax = plt.subplots(figsize=(7, 6))
edges = choropleth(ax, feats, vals_rate, scheme="natural", k=5,
                   legend_title="Cases per 100,000 residents",
                   fmt="{:,.1f}")
ax.set_title("Redesign: cases per 100,000 residents — natural breaks")
save_fig(fig, os.path.join(HERE, "case02_fix.png"),
         note=f"n={len(dh)} districts. Rate = cases / population × 100,000. "
              f"Breaks: {', '.join(f'{e:.1f}' for e in edges)}. {NOTE}")
plt.close(fig)


# ================================================================ CASE 3
# "GDP per capita barely varies"
# BUG: min-max scaling with the $120k outlier crushes everything to 0.
COLS5 = ["gdp_pc", "healthcare_access", "urban_pct", "median_age",
         "cases_per_100k"]
fig, ax = plt.subplots(figsize=(8, 4.5))
pcp(ax, hi, COLS5, how="minmax")
ax.set_title("Published: 'GDP per capita barely varies' — min–max scaled")
save_fig(fig, os.path.join(HERE, "case03_bad.png"),
         note=f"n={len(hi)}. Axes min–max scaled, file order. {NOTE}")
plt.close(fig)

# Self-check
mm = scale_frame(hi, COLS5, "minmax")["gdp_pc"]
below_010 = (mm < 0.10).sum()
print(f"Case 3 self-check: {below_010} of {len(mm)} below 0.10 on gdp_pc, "
      f"median = {mm.median():.3f}")

# FIX: rank scaling (immune to the outlier)
fig, ax = plt.subplots(figsize=(8, 4.5))
pcp(ax, hi, COLS5, how="rank")
ax.set_title("Redesign: percentile-rank scaling removes outlier distortion")
save_fig(fig, os.path.join(HERE, "case03_fix.png"),
         note=f"n={len(hi)}. Axes percentile-rank scaled, file order. {NOTE}")
plt.close(fig)


# ================================================================ CASE 4
# "Healthcare access and case rate are unrelated"
# BUG: file-order axes put the two 3 axes apart; pattern invisible.
fig, ax = plt.subplots(figsize=(8, 4.5))
pcp(ax, hi, COLS5, how="rank")
ax.set_title("Published: 'No crossing pattern' — file order")
save_fig(fig, os.path.join(HERE, "case04_bad.png"),
         note=f"n={len(hi)}. Rank-scaled, axes in file order. {NOTE}")
plt.close(fig)

# Self-check
ha_idx = COLS5.index("healthcare_access")
cp_idx = COLS5.index("cases_per_100k")
print(f"Case 4 self-check: healthcare_access and cases_per_100k are "
      f"{abs(ha_idx - cp_idx)} apart")

# FIX: greedy correlation chain
chain = corr_chain(hi, COLS5)
print(f"  Corr chain: {' → '.join(chain)}")
r_hc = hi[["healthcare_access", "cases_per_100k"]].corr().iloc[0, 1]
print(f"  r(healthcare_access, cases_per_100k) = {r_hc:.3f}")
fig, ax = plt.subplots(figsize=(8, 4.5))
pcp(ax, hi, chain, how="rank")
ax.set_title("Redesign: greedy correlation-chain axis order reveals X-crossing")
save_fig(fig, os.path.join(HERE, "case04_fix.png"),
         note=f"n={len(hi)}. Rank-scaled, axis order: "
              f"{' → '.join(chain)}. {NOTE}")
plt.close(fig)


# ================================================================ CASE 5
# "Clear five-level gradient in incidence"
# BUG: quantile classification forces five classes onto nearly flat data
# (spread only 7.2% of the mean).
flat["rate"] = flat.cases / flat.population * 1e5
vals_flat = dict(zip(flat.code, flat.rate))

fig, ax = plt.subplots(figsize=(7, 6))
edges_q = choropleth(ax, feats, vals_flat, scheme="quantile", k=5,
                     legend_title="Cases per 100,000 (quantile classes)",
                     fmt="{:.1f}")
ax.set_title("Published: 'Clear five-level gradient' — quantile breaks")
save_fig(fig, os.path.join(HERE, "case05_bad.png"),
         note=f"n={len(flat)}. Rate range {flat.rate.min():.2f}–"
              f"{flat.rate.max():.2f}, spread = "
              f"{(flat.rate.max()-flat.rate.min())/flat.rate.mean()*100:.1f}% "
              f"of mean. {NOTE}")
plt.close(fig)

# Self-check
print(f"Case 5 self-check: rate {flat.rate.min():.2f} to {flat.rate.max():.2f}, "
      f"spread {(flat.rate.max()-flat.rate.min())/flat.rate.mean()*100:.1f}% of mean")

# FIX: equal-interval classification shows the rates are essentially flat
fig, ax = plt.subplots(figsize=(7, 6))
edges_e = choropleth(ax, feats, vals_flat, scheme="equal", k=5,
                     legend_title="Cases per 100,000 (equal-interval)",
                     fmt="{:.1f}")
ax.set_title("Redesign: equal-interval breaks — the 'gradient' is noise")
save_fig(fig, os.path.join(HERE, "case05_fix.png"),
         note=f"n={len(flat)}. Rate range {flat.rate.min():.2f}–"
              f"{flat.rate.max():.2f}. Equal-interval classes. {NOTE}")
plt.close(fig)


# ================================================================ CASE 6
# "Unit U32 is a hotspot at 5× the national rate"
# BUG: 9 cases in 22,000 people — Poisson noise, not a hotspot.
small["rate"] = small.cases / small.population * 1e5
pooled = small.cases.sum() / small.population.sum() * 1e5
worst = small.loc[small.rate.idxmax()]

fig, ax = plt.subplots(figsize=(8, 5))
colors = [PALETTE["highlight"] if u == "U32" else PALETTE["muted"]
          for u in small.unit]
ax.bar(small.unit, small.rate, color=colors, edgecolor="white", lw=0.4)
ax.axhline(pooled, color=PALETTE["ink_soft"], ls="--", lw=1)
ax.set_ylabel("Cases per 100,000")
ax.set_title(f"Published: 'U32 is a hotspot — {worst.rate/pooled:.1f}× "
             f"the national rate'")
ax.tick_params(axis="x", rotation=90, labelsize=7)
save_fig(fig, os.path.join(HERE, "case06_bad.png"),
         note=f"n={len(small)} units. Pooled rate = {pooled:.2f}/100k. "
              f"U32: {int(worst.cases)} cases in {int(worst.population):,}. {NOTE}")
plt.close(fig)

# Self-check
print(f"Case 6 self-check: pooled rate {pooled:.2f}, "
      f"U32 = {worst.rate:.1f} ({worst.rate/pooled:.1f}×), "
      f"{int(worst.cases)} cases in {int(worst.population):,}")
big = small[small.population > 100_000]
print(f"  {len(big)} units > 100k pop, rate range "
      f"{big.rate.min():.1f}–{big.rate.max():.1f}")

# FIX: funnel plot showing Poisson limits
fl = funnel_limits(small.population, pooled)
fig, ax = plt.subplots(figsize=(8, 5))
ax.fill_between(fl.population, fl.lo, fl.hi, alpha=0.18,
                color=PALETTE["series"][0], label="95% Poisson limits")
ax.scatter(small.population, small.rate, s=30,
           color=PALETTE["highlight"], edgecolor="white", zorder=5)
for _, row in small.iterrows():
    if row.rate > fl.loc[fl.population == row.population, "hi"].values[0] if len(
            fl[fl.population == row.population]) else row.rate > 20:
        pass
# label the extreme ones
outside = []
for _, row in small.iterrows():
    nearest = fl.iloc[(fl.population - row.population).abs().argsort()[:1]]
    hi_lim = nearest.hi.values[0]
    lo_lim = nearest.lo.values[0]
    if row.rate > hi_lim or row.rate < lo_lim:
        outside.append(row.unit)
        ax.annotate(row.unit, (row.population, row.rate),
                    fontsize=7, ha="left", va="bottom")
ax.axhline(pooled, color=PALETTE["ink_soft"], ls="--", lw=1,
           label=f"Pooled rate = {pooled:.1f}/100k")
ax.set_xlabel("Population")
ax.set_ylabel("Cases per 100,000")
ax.set_title("Redesign: funnel plot — most 'extreme' rates are Poisson noise")
ax.legend(fontsize=8, loc="upper right")
save_fig(fig, os.path.join(HERE, "case06_fix.png"),
         note=f"n={len(small)}. {len(outside)} units outside 95% limits. "
              f"z=1.96. {NOTE}")
plt.close(fig)
print(f"  Units outside funnel: {len(outside)}")


# ================================================================ CASE 7
# "Income and case rate only weakly related (r ≈ −0.31)"
# BUG: MAUP — the correlation at 24-district level may differ at other scales.
dh["rate"] = dh.cases / dh.population * 1e5
r_24 = dh[["income_pc_usd", "rate"]].corr().iloc[0, 1]

fig, ax = plt.subplots(figsize=(6, 5))
ax.scatter(dh.income_pc_usd, dh.rate, s=50, color=PALETTE["series"][0],
           edgecolor="white", zorder=5)
z = np.polyfit(dh.income_pc_usd, dh.rate, 1)
xs = np.linspace(dh.income_pc_usd.min(), dh.income_pc_usd.max(), 50)
ax.plot(xs, np.polyval(z, xs), color=PALETTE["highlight"], ls="--")
ax.set_xlabel("Income per capita (USD)")
ax.set_ylabel("Cases per 100,000")
ax.set_title(f"Published: 'Only weakly related — r = {r_24:.3f}'")
save_fig(fig, os.path.join(HERE, "case07_bad.png"),
         note=f"n={len(dh)} districts. r = {r_24:.3f}. {NOTE}")
plt.close(fig)

print(f"Case 7 self-check: r = {r_24:.3f}")

# FIX: aggregate to 6-zone level to show MAUP effect
zone_agg = dh.groupby("zone").agg(
    cases=("cases", "sum"), population=("population", "sum"),
    income_pc_usd=("income_pc_usd", "mean")).reset_index()
zone_agg["rate"] = zone_agg.cases / zone_agg.population * 1e5
r_6 = zone_agg[["income_pc_usd", "rate"]].corr().iloc[0, 1]

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
axes[0].scatter(dh.income_pc_usd, dh.rate, s=50,
                color=PALETTE["series"][0], edgecolor="white", zorder=5)
axes[0].set_title(f"24 districts: r = {r_24:.3f}")
axes[0].set_xlabel("Income per capita (USD)")
axes[0].set_ylabel("Cases per 100,000")

axes[1].scatter(zone_agg.income_pc_usd, zone_agg.rate, s=80,
                color=PALETTE["series"][1], edgecolor="white", zorder=5)
for _, row in zone_agg.iterrows():
    axes[1].annotate(row.zone, (row.income_pc_usd, row.rate),
                     fontsize=8, ha="left")
axes[1].set_title(f"6 zones: r = {r_6:.3f}")
axes[1].set_xlabel("Income per capita (USD)")
axes[1].set_ylabel("Cases per 100,000")
fig.suptitle("Redesign: MAUP — correlation changes with boundary choice",
             fontsize=12, fontweight="bold", x=0.02, ha="left")
fig.tight_layout()
save_fig(fig, os.path.join(HERE, "case07_fix.png"),
         note=f"24 districts r={r_24:.3f}, 6 zones r={r_6:.3f}. "
              f"Modifiable Areal Unit Problem. {NOTE}")
plt.close(fig)


# ================================================================ CASE 8
# "This is a rural outbreak — look how much of the map is dark"
# BUG: large-area, low-density rural districts dominate the visual area of
# the map, but hold little of the population.
dh["rate"] = dh.cases / dh.population * 1e5
vals_rate8 = dict(zip(dh.code, dh.rate))

fig, ax = plt.subplots(figsize=(7, 6))
edges8 = choropleth(ax, feats, vals_rate8, scheme="natural", k=5,
                    legend_title="Cases per 100,000")
ax.set_title("Published: 'A rural outbreak — most of the map is dark'")
save_fig(fig, os.path.join(HERE, "case08_bad.png"),
         note=f"n={len(dh)} districts. Choropleth of rate. {NOTE}")
plt.close(fig)

# Self-check
top5_pop = dh.nlargest(5, "population")
print(f"Case 8 self-check: 5 most populous districts = "
      f"{top5_pop.area_km2.sum()/dh.area_km2.sum()*100:.1f}% of land, "
      f"{top5_pop.population.sum()/dh.population.sum()*100:.1f}% of people")

# FIX: proportional symbols for count + sorted bar chart beside the map
fig, axes = plt.subplots(1, 2, figsize=(14, 6),
                         gridspec_kw={"width_ratios": [1, 0.6]})
# Left: map with proportional symbols
outlines(axes[0], feats)
prop_symbols(axes[0], feats, dict(zip(dh.code, dh.cases)), max_pt=600)
size_legend(axes[0], dh.cases.values, max_pt=600, title="Cases (count)")
axes[0].set_title("Cases: proportional symbol map")

# Right: sorted bar chart of rate
dh_sorted = dh.sort_values("rate", ascending=True)
axes[1].barh(dh_sorted.code, dh_sorted.rate,
             color=PALETTE["series"][0], edgecolor="white", lw=0.4)
axes[1].set_xlabel("Cases per 100,000")
axes[1].set_title("Rate: sorted bar chart")
fig.suptitle("Redesign: symbols show count, bars show rate — "
             "the map's 'dark area' is uninformative",
             fontsize=11, fontweight="bold", x=0.02, ha="left")
fig.tight_layout()
save_fig(fig, os.path.join(HERE, "case08_fix.png"),
         note=f"n={len(dh)} districts. Left: prop. symbols (area ∝ cases). "
              f"Right: rate per 100k. {NOTE}")
plt.close(fig)


# ================================================================ CASE 9
# "Region A is stronger — its radar encloses more area"
# BUG: radar area depends on axis order; means differ by only 0.33 on 0–100.
indicators = profiles.indicator.tolist()
va = profiles.region_a.tolist()
vb = profiles.region_b.tolist()

# Radar chart (the misleading version)
angles = np.linspace(0, 2 * np.pi, len(indicators), endpoint=False).tolist()
va_c = va + [va[0]]
vb_c = vb + [vb[0]]
angles_c = angles + [angles[0]]

fig, ax = plt.subplots(figsize=(6, 6), subplot_kw={"polar": True})
ax.fill(angles_c, va_c, alpha=0.25, color=PALETTE["series"][0], label="Region A")
ax.fill(angles_c, vb_c, alpha=0.25, color=PALETTE["series"][1], label="Region B")
ax.plot(angles_c, va_c, color=PALETTE["series"][0], lw=1.5)
ax.plot(angles_c, vb_c, color=PALETTE["series"][1], lw=1.5)
ax.set_xticks(angles)
ax.set_xticklabels(indicators, fontsize=9)
ax.set_title("Published: 'Region A encloses more area'", pad=20)
ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
save_fig(fig, os.path.join(HERE, "case09_bad.png"),
         note=f"n=6 indicators. Mean A={np.mean(va):.1f}, "
              f"B={np.mean(vb):.1f}, diff={np.mean(va)-np.mean(vb):.2f}. {NOTE}")
plt.close(fig)

# Self-check
print(f"Case 9 self-check: mean A={np.mean(va):.1f}, B={np.mean(vb):.1f}, "
      f"diff={np.mean(va)-np.mean(vb):.2f}")

# FIX: grouped bar chart — shows each indicator honestly
fig, ax = plt.subplots(figsize=(8, 5))
x = np.arange(len(indicators))
w = 0.35
ax.bar(x - w/2, va, w, label="Region A", color=PALETTE["series"][0],
       edgecolor="white")
ax.bar(x + w/2, vb, w, label="Region B", color=PALETTE["series"][1],
       edgecolor="white")
ax.set_xticks(x)
ax.set_xticklabels(indicators, rotation=30, ha="right")
ax.set_ylabel("Score (0–100)")
ax.set_ylim(0, 100)
ax.set_title("Redesign: grouped bars — means nearly identical, "
             "profiles differ on individual indicators")
ax.legend()
for i, (a, b) in enumerate(zip(va, vb)):
    ax.annotate(f"{a:.0f}", (i - w/2, a + 1), ha="center", fontsize=7)
    ax.annotate(f"{b:.0f}", (i + w/2, b + 1), ha="center", fontsize=7)
save_fig(fig, os.path.join(HERE, "case09_fix.png"),
         note=f"n=6 indicators. Mean A={np.mean(va):.1f}, "
              f"B={np.mean(vb):.1f}. Radar area depends on axis order. {NOTE}")
plt.close(fig)

print("\n=== Part A complete: 18 PNGs written ===")
