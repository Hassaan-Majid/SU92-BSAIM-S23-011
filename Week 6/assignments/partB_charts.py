"""
partB_charts.py — Week 6, Task B: three charts, three different question types.

Chart 1 (Trend):       Monthly energy delivered by zone, from grid_daily.csv
Chart 2 (Composition): Generation mix stacked area, from generation_mix.csv
Chart 3 (Comparison):  Outage rate per 1,000 households by district

Run:
    python partB_charts.py

Reads:  clean/district_grid.csv, clean/grid_daily.csv, clean/generation_mix.csv
Writes: partB_1.png, partB_2.png, partB_3.png
"""
from __future__ import annotations

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from vizlib import PALETTE, style_defaults, save_fig

style_defaults()

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.join(HERE, "clean")

# ─────────────────────────────────────────────────────────────
#  Load cleaned data
# ─────────────────────────────────────────────────────────────
dg = pd.read_csv(os.path.join(CLEAN, "district_grid.csv"))
gd = pd.read_csv(os.path.join(CLEAN, "grid_daily.csv"), parse_dates=["date"])
gm = pd.read_csv(os.path.join(CLEAN, "generation_mix.csv"))


# ═════════════════════════════════════════════════════════════
#  CHART 1 — TREND: Monthly energy delivered by zone
#  Question type: Trend (how does X change over time?)
# ═════════════════════════════════════════════════════════════
gd_monthly = (
    gd.dropna(subset=["energy_mwh"])
    .assign(month=lambda d: d["date"].dt.to_period("M"))
    .groupby(["month", "zone"])["energy_mwh"]
    .sum()
    .reset_index()
)
gd_monthly["month_dt"] = gd_monthly["month"].dt.to_timestamp()

# Flag partial first / last months
span_start = gd["date"].min()
span_end = gd["date"].max()
first_month = span_start.to_period("M")
last_month = span_end.to_period("M")

# Drop partial first and last months (incomplete data → misleading dip)
gd_monthly = gd_monthly[
    (gd_monthly["month"] > first_month) & (gd_monthly["month"] < last_month)
]

zones = sorted(gd_monthly["zone"].unique())
colors = PALETTE["series"] + [PALETTE["series_4th"], PALETTE["muted"], PALETTE["ink_soft"]]

fig1, ax1 = plt.subplots(figsize=(10, 5))
for i, z in enumerate(zones):
    zd = gd_monthly[gd_monthly["zone"] == z].sort_values("month_dt")
    ax1.plot(zd["month_dt"], zd["energy_mwh"] / 1e6, label=z,
             color=colors[i], linewidth=2)

ax1.set_title("Energy delivered stays flat across all six zones\n"
              "despite seasonal variation in peak months",
              fontsize=12, fontweight="bold", loc="left")
ax1.set_ylabel("Energy delivered (million MWh per month)")
ax1.set_xlabel("")
ax1.legend(title="Supply zone", ncol=3, loc="upper right")
ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.1f}"))

save_fig(fig1, os.path.join(HERE, "partB_1.png"),
         note="Source: grid_daily.csv (cleaned). energy_mwh = diff(cumulative_mwh) "
              "per zone. Partial first/last months excluded. "
              f"Period: {(first_month + 1).start_time.date()} – "
              f"{(last_month - 1).end_time.date()}. "
              f"n = {len(gd_monthly)} zone-months from {len(gd)} zone-days.")
plt.close(fig1)
print("→ partB_1.png written (Trend)")


# ═════════════════════════════════════════════════════════════
#  CHART 2 — COMPOSITION: Generation mix (stacked area)
#  Question type: Composition (what are the parts of X?)
# ═════════════════════════════════════════════════════════════
gm["month_dt"] = pd.to_datetime(gm["month"])

# Group by parent source for the stacked area
source_order = ["Gas", "Coal", "Furnace oil", "Dam", "Run-of-river",
                "Solar", "Wind", "Imported"]

pivot = gm.pivot_table(index="month_dt", columns="subsource",
                       values="mwh", aggfunc="sum")
pivot = pivot.reindex(columns=source_order).fillna(0)

# Compute shares
shares = pivot.div(pivot.sum(axis=1), axis=0) * 100

stack_colors = [
    "#555555",    # Gas — dark grey (fossil)
    "#888888",    # Coal — mid grey
    "#BBBBBB",    # Furnace oil — light grey
    "#0072B2",    # Dam — blue
    "#56B4E9",    # Run-of-river — light blue
    "#D55E00",    # Solar — orange (highlight)
    "#009E73",    # Wind — green
    "#CC79A7",    # Imported — pink
]

fig2, ax2 = plt.subplots(figsize=(10, 5))
ax2.stackplot(shares.index, [shares[c] for c in source_order],
              labels=source_order, colors=stack_colors)

# Annotate solar share at start and end
solar_first = shares["Solar"].iloc[0]
solar_last = shares["Solar"].iloc[-1]
ax2.annotate(f"Solar: {solar_first:.1f}%",
             xy=(shares.index[0], shares[source_order[:6]].iloc[0].sum()),
             fontsize=8, color=PALETTE["ink_soft"],
             xytext=(10, 10), textcoords="offset points")
ax2.annotate(f"Solar: {solar_last:.1f}%",
             xy=(shares.index[-1], shares[source_order[:6]].iloc[-1].sum()),
             fontsize=8, color=PALETTE["ink_soft"],
             xytext=(-60, 10), textcoords="offset points")

ax2.set_title("Solar's share of the mix nearly doubled (4.1% → 7.9%)\n"
              "while total generation fell 5.0%",
              fontsize=12, fontweight="bold", loc="left")
ax2.set_ylabel("Share of monthly generation (%)")
ax2.set_xlabel("")
ax2.set_ylim(0, 100)
ax2.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), fontsize=8)

save_fig(fig2, os.path.join(HERE, "partB_2.png"),
         note="Source: generation_mix.csv (cleaned, parts only — 144 rows, "
              "18 months × 8 subsources). Summary/total rows removed. "
              "Solar MWh grew +82.1%; total generation fell −5.0%. "
              "Shares sum to 100% per month.")
plt.close(fig2)
print("→ partB_2.png written (Composition)")


# ═════════════════════════════════════════════════════════════
#  CHART 3 — COMPARISON: Outage rate per 1,000 households
#  Question type: Comparison (how does X compare across Y?)
# ═════════════════════════════════════════════════════════════
dg["rate_per_1k_hh"] = dg["outages"] / dg["households"] * 1000
dg_sorted = dg.sort_values("rate_per_1k_hh", ascending=True)

national_rate = dg["outages"].sum() / dg["households"].sum() * 1000

fig3, ax3 = plt.subplots(figsize=(8, 8))
bar_colors = [PALETTE["highlight"] if r > national_rate
              else PALETTE["series"][0]
              for r in dg_sorted["rate_per_1k_hh"]]
ax3.barh(range(len(dg_sorted)), dg_sorted["rate_per_1k_hh"],
         color=bar_colors)
ax3.set_yticks(range(len(dg_sorted)))
ax3.set_yticklabels([f"{row['code']} {row['district']}"
                     for _, row in dg_sorted.iterrows()], fontsize=8)

# National rate reference line
ax3.axvline(national_rate, color=PALETTE["ink_soft"], linestyle="--",
            linewidth=1.5)
ax3.text(national_rate + 0.5, len(dg_sorted) - 1,
         f"National rate: {national_rate:.1f}",
         fontsize=8, color=PALETTE["ink_soft"], va="top")

ax3.set_title("Lashkar, Kotla and Mehrabad have the highest outage rates\n"
              "per 1,000 households — not the most outages",
              fontsize=12, fontweight="bold", loc="left")
ax3.set_xlabel("Interruptions per 1,000 households")
ax3.set_xlim(left=0)

save_fig(fig3, os.path.join(HERE, "partB_3.png"),
         note="Source: district_grid.csv (cleaned, 24 districts). "
              f"Rate = outages / households × 1,000. National pooled rate = {national_rate:.1f}. "
              "Orange bars exceed the national rate. "
              "D09 and D20 excluded from outage_minutes (sentinel −1) but outage "
              "counts are usable for all 24.")
plt.close(fig3)
print("→ partB_3.png written (Comparison)")

print("\nAll three charts written.")
