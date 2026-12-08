"""
Part D3 — Normalized choropleth with proportional symbols.
Six-step recipe from slide 50.
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vizlib import PALETTE, style_defaults, save_fig
from geolib import (read_geojson, choropleth, outlines, prop_symbols,
                     size_legend, breaks, gvf)

style_defaults()

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
NOTE = "Source: synthetic data, CDB601220 Week 5."

dh = pd.read_csv(os.path.join(DATA, "district_health.csv"))
feats = read_geojson(os.path.join(DATA, "districts.geojson"))

# Step 2: Join check
feat_codes = {f["code"] for f in feats}
data_codes = set(dh.code)
unmatched = data_codes - feat_codes
print(f"Join check: {len(data_codes)} data rows, "
      f"{len(feat_codes)} features, "
      f"{len(unmatched)} unmatched rows")

# Step 3: Normalize
dh["rate"] = dh.cases / dh.population * 1e5
pooled = dh.cases.sum() / dh.population.sum() * 1e5
print(f"National pooled rate: {pooled:.1f} per 100,000")
print(f"Total cases: {dh.cases.sum():,}, population: {dh.population.sum():,}")

# Top 3 by rate vs count
top3_rate = dh.nlargest(3, "rate")
top3_count = dh.nlargest(3, "cases")
print(f"Top 3 by rate: {top3_rate.code.tolist()}")
print(f"Top 3 by count: {top3_count.code.tolist()}")
overlap = set(top3_rate.code) & set(top3_count.code)
print(f"Overlap: {len(overlap)}")
r_cases_pop = dh[["cases", "population"]].corr().iloc[0, 1]
print(f"r(cases, population) = {r_cases_pop:.3f}")

# Step 4: Classify — natural breaks, k=5
vals_rate = dict(zip(dh.code, dh.rate))
brk = breaks(list(vals_rate.values()), k=5, scheme="natural")
gvf_score = gvf(list(vals_rate.values()), brk)
print(f"Natural breaks (k=5): {[f'{b:.1f}' for b in brk]}")
print(f"GVF = {gvf_score:.4f}")

# Figure: choropleth + proportional symbols
fig, axes = plt.subplots(1, 2, figsize=(14, 6),
                         gridspec_kw={"width_ratios": [1, 0.6]})

# Left: choropleth
edges = choropleth(axes[0], feats, vals_rate, scheme="natural", k=5,
                   legend_title="Cases per 100,000 residents",
                   fmt="{:.1f}")
axes[0].set_title("Disease rate by district\n"
                  "5 natural-break classes · equal-area projection")

# Overlay proportional symbols for case count
vals_count = dict(zip(dh.code, dh.cases))
prop_symbols(axes[0], feats, vals_count, max_pt=400, alpha=0.5,
             color="white", edgecolor=PALETTE["ink_soft"])
size_legend(axes[0], dh.cases.values, max_pt=400, title="Cases (count)",
            fmt="{:,.0f}")

# Right: sorted bar chart of rate
dh_sorted = dh.sort_values("rate", ascending=True)
bar_colors = [PALETTE["series"][0] if c in top3_rate.code.values
              else PALETTE["muted"] for c in dh_sorted.code]
axes[1].barh(dh_sorted.code, dh_sorted.rate,
             color=bar_colors, edgecolor="white", lw=0.4)
axes[1].axvline(pooled, color=PALETTE["highlight"], ls="--", lw=1,
                label=f"National rate = {pooled:.1f}")
axes[1].set_xlabel("Cases per 100,000 residents")
axes[1].set_title("Rate by district (sorted)")
axes[1].legend(fontsize=8)

fig.suptitle("District health: normalized rate (choropleth) "
             "and raw count (symbols)\n"
             "24 districts · 0 join failures · "
             f"r(cases, population) = {r_cases_pop:.3f} — "
             "the count map is a population map",
             fontsize=11, fontweight="bold", x=0.02, ha="left")
fig.tight_layout()

caption = (f"Units: 24 districts of a fictional federation "
           f"(66–74°E, 24–36°N).\n"
           f"Source: synthetic data, CDB601220 Week 5. "
           f"Projection: Lambert cylindrical equal-area.\n"
           f"Classification: 5 natural breaks "
           f"(Jenks, GVF = {gvf_score:.4f}). "
           f"Breaks: {', '.join(f'{b:.1f}' for b in edges)}.\n"
           f"Denominator: cases / population × 100,000. "
           f"No units suppressed (minimum population = "
           f"{dh.population.min():,}).")

save_fig(fig, os.path.join(HERE, "partD_choropleth.png"), note=caption)
plt.close(fig)

print(f"\nExported partD_choropleth.png")
print(f"Caption: {caption}")
