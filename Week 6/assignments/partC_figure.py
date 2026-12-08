"""
partC_figure.py — Week 6, Task C: one figure for the board.

Question: Where is supply least reliable?
Figure:   Sorted horizontal bar chart of interruptions per 1,000 households,
          with district labels and population context.

Run:
    python partC_figure.py

Reads:  clean/district_grid.csv, data/regions.geojson
Writes: partC_figure.png
"""
from __future__ import annotations

import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.patches as mpatches

from vizlib import PALETTE, style_defaults, save_fig
from geolib import read_geojson, choropleth, breaks, equal_area_xy, scale_frame

style_defaults()

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.join(HERE, "clean")

# ─────────────────────────────────────────────────────────────
#  Load data
# ─────────────────────────────────────────────────────────────
dg = pd.read_csv(os.path.join(CLEAN, "district_grid.csv"))
feats = read_geojson(os.path.join(HERE, "data", "regions.geojson"))

# ─────────────────────────────────────────────────────────────
#  Compute the rate
# ─────────────────────────────────────────────────────────────
dg["rate_per_1k_hh"] = dg["outages"] / dg["households"] * 1000
national_rate = dg["outages"].sum() / dg["households"].sum() * 1000

# ─────────────────────────────────────────────────────────────
#  Correlations (for the note)
# ─────────────────────────────────────────────────────────────
r_count_hh = np.corrcoef(dg["outages"], dg["households"])[0, 1]
r_rate_hh = np.corrcoef(dg["rate_per_1k_hh"], dg["households"])[0, 1]
print(f"r(outages, households) = {r_count_hh:+.3f}")
print(f"r(rate_per_1k_hh, households) = {r_rate_hh:+.3f}")

# Top 3 by count vs by rate
top3_count = dg.nlargest(3, "outages")[["code", "district", "outages"]].values
top3_rate = dg.nlargest(3, "rate_per_1k_hh")[["code", "district", "rate_per_1k_hh"]].values
print(f"Top 3 by COUNT: {', '.join(r[0] for r in top3_count)}")
print(f"Top 3 by RATE:  {', '.join(r[0] for r in top3_rate)}")

# ─────────────────────────────────────────────────────────────
#  Figure: choropleth + sorted bar chart side by side
# ─────────────────────────────────────────────────────────────
dg_sorted = dg.sort_values("rate_per_1k_hh", ascending=True).reset_index(drop=True)

# Assign the rate to GeoJSON features for the choropleth
rate_lookup = dict(zip(dg["code"], dg["rate_per_1k_hh"]))
values = [rate_lookup.get(f["code"], np.nan) for f in feats]

# Compute class breaks (quantile, 5 classes)
edges = breaks(values, scheme="quantile", k=5)

fig, (ax_map, ax_bar) = plt.subplots(1, 2, figsize=(14, 7),
                                      gridspec_kw={"width_ratios": [1, 1.2]})

# --- LEFT: Choropleth ---
choropleth(ax_map, feats, values, scheme="quantile", k=5,
           cmap="OrRd", edgecolor=PALETTE["ink_soft"], linewidth=0.5)

# Add district labels on the map
for f in feats:
    ring = f["ring"]
    cx = np.mean([p[0] for p in ring])
    cy = np.mean([p[1] for p in ring])
    xy = equal_area_xy(cx, cy)
    ax_map.text(xy[0], xy[1], f["code"], fontsize=5.5, ha="center", va="center",
                color=PALETTE["ink"], fontweight="bold")

ax_map.set_title("Outage rate by district\n(interruptions per 1,000 households)",
                 fontsize=11, fontweight="bold", loc="left")
scale_frame(ax_map)
ax_map.set_aspect("equal")

# --- RIGHT: Sorted bar chart ---
bar_colors = [PALETTE["highlight"] if r > national_rate
              else PALETTE["series"][0]
              for r in dg_sorted["rate_per_1k_hh"]]

ax_bar.barh(range(len(dg_sorted)), dg_sorted["rate_per_1k_hh"],
            color=bar_colors, height=0.7)
ax_bar.set_yticks(range(len(dg_sorted)))
ax_bar.set_yticklabels([f"{row['code']} {row['district']}"
                        for _, row in dg_sorted.iterrows()], fontsize=7.5)

# National rate reference line
ax_bar.axvline(national_rate, color=PALETTE["ink_soft"], linestyle="--",
               linewidth=1.5, zorder=5)
ax_bar.text(national_rate + 0.3, 23.5,
            f"National pooled rate: {national_rate:.1f}",
            fontsize=7.5, color=PALETTE["ink_soft"], va="top")

ax_bar.set_title("Lashkar (D12), Kotla (D11) and Mehrabad (D13) are\n"
                 "the least reliable per household",
                 fontsize=11, fontweight="bold", loc="left")
ax_bar.set_xlabel("Interruptions per 1,000 households")
ax_bar.set_xlim(left=0)

# Legend for color meaning
above_patch = mpatches.Patch(color=PALETTE["highlight"], label="Above national rate")
below_patch = mpatches.Patch(color=PALETTE["series"][0], label="At or below national rate")
ax_bar.legend(handles=[above_patch, below_patch], loc="lower right", fontsize=7.5)

fig.suptitle("Where is supply least reliable?",
             fontsize=14, fontweight="bold", x=0.01, ha="left", y=0.98)

fig.tight_layout(rect=[0, 0.03, 1, 0.95])

save_fig(fig, os.path.join(HERE, "partC_figure.png"),
         note="Source: district_grid.csv (cleaned, 24 districts). "
              f"Rate = outages / households × 1,000. "
              f"National pooled rate = {national_rate:.1f}. "
              f"r(count, households) = {r_count_hh:+.3f}; "
              f"r(rate, households) = {r_rate_hh:+.3f}. "
              "Choropleth: quantile breaks, 5 classes, OrRd sequential palette. "
              "Equal-area projection (geolib).")
plt.close(fig)
print("→ partC_figure.png written")
