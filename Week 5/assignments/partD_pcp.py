"""
Part D2 — Parallel coordinates plot with scaling, axis order and brushing.
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vizlib import PALETTE, style_defaults, save_fig
from geolib import corr_chain, pcp, scale_frame

style_defaults()

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
NOTE = "Source: synthetic data, CDB601220 Week 5."

hi = pd.read_csv(os.path.join(DATA, "health_indicators.csv"))

COLS = ["gdp_pc", "healthcare_access", "urban_pct", "median_age",
        "cases_per_100k"]

# Decisions
SCALING = "rank"
chain = corr_chain(hi, COLS)
BRUSH_REGION = hi.region.value_counts().index[0]

print(f"Scaling: {SCALING}")
print(f"Axis order (greedy correlation chain): {' → '.join(chain)}")
print(f"Brushed region: {BRUSH_REGION}")

# Correlations along the chain
for i in range(len(chain) - 1):
    r = hi[[chain[i], chain[i+1]]].corr().iloc[0, 1]
    print(f"  r({chain[i]}, {chain[i+1]}) = {r:.3f}")

# Figure with brushing
fig, ax = plt.subplots(figsize=(10, 5.5))

# Scale the data
scaled = scale_frame(hi, chain, SCALING)

# Draw grey background lines (all countries)
for idx in scaled.index:
    vals = [scaled.loc[idx, c] for c in chain]
    ax.plot(range(len(chain)), vals, color=PALETTE["muted"],
            alpha=0.15, lw=0.7, zorder=1)

# Draw brushed region in bold
mask = hi.region == BRUSH_REGION
for idx in scaled[mask].index:
    vals = [scaled.loc[idx, c] for c in chain]
    ax.plot(range(len(chain)), vals, color=PALETTE["highlight"],
            alpha=0.6, lw=1.5, zorder=5)

ax.set_xticks(range(len(chain)))
ax.set_xticklabels([c.replace("_", "\n") for c in chain], fontsize=9)
ax.set_ylabel("Percentile rank (0 = lowest, 1 = highest)")
ax.set_ylim(-0.05, 1.05)
ax.set_title(f"Parallel coordinates — {SCALING} scaling, "
             f"greedy correlation-chain order\n"
             f"Grey: all {len(hi)} countries · "
             f"Bold: {BRUSH_REGION} region ({mask.sum()} countries)")

# Annotate relationships
r_ha_cp = hi[["healthcare_access", "cases_per_100k"]].corr().iloc[0, 1]
ax.annotate(f"r = {r_ha_cp:.3f}\n(X-crossing)",
            xy=(0.5, 0.5), xycoords=("axes fraction", "axes fraction"),
            xytext=(0.15, 0.85), textcoords="axes fraction",
            fontsize=8, ha="center",
            arrowprops=dict(arrowstyle="->", color="grey", lw=0.8),
            bbox=dict(boxstyle="round,pad=0.3", fc="white", alpha=0.8))

save_fig(fig, os.path.join(HERE, "partD_pcp.png"),
         note=f"n={len(hi)}. Scaling: {SCALING}. "
              f"Axis order: {' → '.join(chain)}. "
              f"Brushed: {BRUSH_REGION} ({mask.sum()} countries). {NOTE}")
plt.close(fig)

print(f"\nExported partD_pcp.png")
print(f"\nTwo visible relationships:")
print(f"  1. healthcare_access ↔ cases_per_100k: X-crossing pattern "
      f"(r = {r_ha_cp:.3f})")
print(f"     Higher access → lower case rate. Visible as lines crossing "
      f"between axes 1 and 2.")
r_up_ma = hi[["urban_pct", "median_age"]].corr().iloc[0, 1]
print(f"  2. urban_pct ↔ median_age: parallel lines (r = {r_up_ma:.3f})")
print(f"     More urban countries tend to have higher median age. "
      f"Visible as lines running roughly parallel between axes 3 and 4.")
