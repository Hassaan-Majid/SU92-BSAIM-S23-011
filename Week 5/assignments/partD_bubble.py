"""
Part D1 — Four-variable bubble chart.
Channels: x=gdp_pc (log), y=healthcare_access, area=pop_m, hue=region.
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vizlib import PALETTE, style_defaults, save_fig
from geolib import size_legend

style_defaults()

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
NOTE = "Source: synthetic data, CDB601220 Week 5."

hi = pd.read_csv(os.path.join(DATA, "health_indicators.csv"))

# Channel assignments
LO, HI_SZ = 15, 900
sizes = LO + (HI_SZ - LO) * hi.pop_m / hi.pop_m.max()

regions = hi.region.unique()
region_colors = {r: PALETTE["series"][i % len(PALETTE["series"])]
                 for i, r in enumerate(sorted(regions))}
colors = hi.region.map(region_colors)

fig, ax = plt.subplots(figsize=(10, 7))

for reg in sorted(regions):
    mask = hi.region == reg
    ax.scatter(hi.loc[mask, "gdp_pc"], hi.loc[mask, "healthcare_access"],
               s=sizes[mask], c=region_colors[reg], alpha=0.6,
               edgecolor="white", lw=0.5, label=reg, zorder=5)

ax.set_xscale("log")
ax.set_xlabel("GDP per capita (USD, log scale)")
ax.set_ylabel("Healthcare access index (0–100)")
ax.set_ylim(0, 105)
ax.set_title("Health indicators: GDP, access, population and region\n"
             "area ∝ population · 6 regions by hue · "
             f"sizes=({LO}, {HI_SZ}) pt²")

# Size legend
size_legend(ax, hi.pop_m.values, max_pt=HI_SZ, title="Population (M)",
            fmt="{:,.1f}")

# Region legend
ax.legend(loc="lower right", fontsize=8, title="Region",
          markerscale=0.5, framealpha=0.9)

# Direct-label notable countries
outlier = hi.loc[hi.gdp_pc.idxmax()]
ax.annotate(f"{outlier.country}\n(GDP ${outlier.gdp_pc:,.0f})",
            (outlier.gdp_pc, outlier.healthcare_access),
            fontsize=7, ha="right", va="bottom",
            arrowprops=dict(arrowstyle="-", color="grey", lw=0.5))

biggest = hi.loc[hi.pop_m.idxmax()]
ax.annotate(f"{biggest.country}\n({biggest.pop_m:.0f} M)",
            (biggest.gdp_pc, biggest.healthcare_access),
            fontsize=7, ha="left", va="top",
            arrowprops=dict(arrowstyle="-", color="grey", lw=0.5))

lowest_access = hi.loc[hi.healthcare_access.idxmin()]
ax.annotate(f"{lowest_access.country}",
            (lowest_access.gdp_pc, lowest_access.healthcare_access),
            fontsize=7, ha="left", va="top")

highest_access = hi.loc[hi.healthcare_access.idxmax()]
ax.annotate(f"{highest_access.country}",
            (highest_access.gdp_pc, highest_access.healthcare_access),
            fontsize=7, ha="left", va="bottom")

save_fig(fig, os.path.join(HERE, "partD_bubble.png"),
         note=f"n={len(hi)} countries, 6 regions. "
              f"sizes=({LO}, {HI_SZ}), area ∝ pop_m. "
              f"GDP outlier ({outlier.country}, ${outlier.gdp_pc:,.0f}) "
              f"kept on log scale; it compresses naturally. {NOTE}")
plt.close(fig)

print(f"Exported partD_bubble.png")
print(f"  n = {len(hi)}, regions = {len(regions)}")
print(f"  GDP outlier: {outlier.country} at ${outlier.gdp_pc:,.0f}")
print(f"  Largest country: {biggest.country} ({biggest.pop_m:.0f} M)")
