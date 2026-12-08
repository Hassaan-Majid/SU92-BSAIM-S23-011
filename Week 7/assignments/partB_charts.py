"""
partB_charts.py — Week 7 Task B
Four static charts, each answering a different question type:
  1. Trend    — monthly boardings by mode (ridership_daily.csv)
  2. Composition — fare revenue share by mode (fare_revenue.csv, hierarchy)
  3. Map      — boardings per 1,000 residents by district (normalized)
  4. Comparison — punctuality by mode (routes.csv)
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vizlib, geolib
from vizlib import PALETTE, MARKERS

vizlib.style_defaults()

CLEAN = Path(__file__).resolve().parent / "clean"
DATA  = Path(__file__).resolve().parent / "data"
OUT   = Path(__file__).resolve().parent

MODE_COLORS = dict(zip(["Metro", "BRT", "Bus", "Ferry"], PALETTE["series"] + [PALETTE["series_4th"]]))
MODE_MARKERS = dict(zip(["Metro", "BRT", "Bus", "Ferry"], MARKERS))

# ── Load cleaned data ──────────────────────────────────────────────────
daily = pd.read_csv(CLEAN / "ridership_daily.csv", parse_dates=["date"])
fare  = pd.read_csv(CLEAN / "fare_revenue.csv")
dist  = pd.read_csv(CLEAN / "district_transit.csv")
routes = pd.read_csv(CLEAN / "routes.csv")
geo   = geolib.read_geojson(str(DATA / "regions.geojson"))

# =====================================================================
# CHART 1 — TREND: Monthly boardings by mode
# Question type: trend (time-series)
# =====================================================================
daily["month"] = daily["date"].dt.to_period("M")
# Exclude partial final month (2026-09 has gaps)
monthly = (daily[daily["date"] < "2026-09-01"]
           .groupby(["month", "mode"])["boardings"].sum()
           .reset_index())
monthly["month_dt"] = monthly["month"].dt.to_timestamp()

fig1, ax1 = plt.subplots(figsize=(10, 5))
for mode in ["Metro", "BRT", "Bus", "Ferry"]:
    sub = monthly[monthly["mode"] == mode]
    ax1.plot(sub["month_dt"], sub["boardings"] / 1e6,
             color=MODE_COLORS[mode], marker=MODE_MARKERS[mode],
             ms=5, label=mode, lw=2)
ax1.set_title("Metro boardings overtook Bus by mid-2026")
ax1.set_xlabel("Month")
ax1.set_ylabel("Boardings (millions)")
ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:.0f}M"))
ax1.legend(loc="upper left", frameon=False)
ax1.set_ylim(bottom=0)
vizlib.save_fig(fig1, OUT / "partB_1.png",
                note="Source: ridership_daily.csv (cleaned). Monthly boardings, "
                     "2025-04 to 2026-08. Partial 2026-09 excluded. n=2,092 filed days.")
plt.close(fig1)
print("Wrote partB_1.png — trend (monthly boardings by mode)")

# =====================================================================
# CHART 2 — COMPOSITION: Fare revenue share by mode (stacked area)
# Question type: composition / hierarchy
# =====================================================================
fare["month_dt"] = pd.to_datetime(fare["month"] + "-01")
# Complete months only: 2025-04 to 2026-08
fare_complete = fare[(fare["month"] >= "2025-04") & (fare["month"] <= "2026-08")]
mode_month = (fare_complete.groupby(["month", "mode"])["revenue_pkr"].sum()
              .unstack(fill_value=0))
mode_month_pct = mode_month.div(mode_month.sum(axis=1), axis=0) * 100
months_dt = pd.to_datetime(mode_month_pct.index.astype(str) + "-01")

fig2, ax2 = plt.subplots(figsize=(10, 5))
bottom = np.zeros(len(months_dt))
for mode in ["Metro", "BRT", "Bus", "Ferry"]:
    vals = mode_month_pct[mode].values
    ax2.fill_between(months_dt, bottom, bottom + vals,
                     color=MODE_COLORS[mode], alpha=0.85, label=mode)
    ax2.plot(months_dt, bottom + vals, color=MODE_COLORS[mode], lw=0.5)
    mid_y = bottom[-1] + vals[-1] / 2
    ax2.text(months_dt[-1] + pd.Timedelta(days=5), mid_y,
             f"{mode} {vals[-1]:.1f}%", fontsize=8, va="center",
             color=MODE_COLORS[mode], fontweight="bold")
    bottom += vals
ax2.set_title("Metro now earns 59% of fare revenue — up from 37% in Apr 2025")
ax2.set_xlabel("Month")
ax2.set_ylabel("Share of fare revenue (%)")
ax2.set_ylim(0, 100)
ax2.legend(loc="center left", bbox_to_anchor=(0.0, 0.5), frameon=False)
vizlib.save_fig(fig2, OUT / "partB_2.png",
                note="Source: fare_revenue.csv (parts only, 'All tickets' summary rows excluded). "
                     "Complete months 2025-04 to 2026-08. Unit: journeys (not boardings). "
                     "Revenue drawn, not journey share, because modes earn different fares "
                     "(Metro 48.3 PKR vs Bus 26.1 PKR per journey).")
plt.close(fig2)
print("Wrote partB_2.png — composition (fare revenue share by mode)")

# =====================================================================
# CHART 3 — MAP: Boardings per 1,000 residents (normalized choropleth)
# Question type: relationship / spatial
# =====================================================================
dist["boardings_per_1000"] = dist["boardings_annual"] / dist["population"] * 1000
geo_data = {}
for _, row in dist.iterrows():
    geo_data[row["code"]] = row["boardings_per_1000"]

vals = list(geo_data.values())
brks = geolib.breaks(vals, k=5)

fig3, ax3 = plt.subplots(figsize=(9, 7))
geolib.choropleth(ax3, geo, geo_data, breaks=brks,
                  cmap=PALETTE["sequential"],
                  title="Lashkar (D12) leads boardings per capita — "
                        "not the largest district, but the most transit-dependent",
                  legend_title="Annual boardings\nper 1,000 residents")
vizlib.save_fig(fig3, OUT / "partB_3.png",
                note="Source: district_transit.csv (cleaned). Denominator: resident population. "
                     "Jenks natural breaks, 5 classes. 24 districts. "
                     "A count map would show D17/D09/D13 (the largest); "
                     "the rate map shows D12/D21/D09 instead.")
plt.close(fig3)
print("Wrote partB_3.png — map (boardings per 1,000 residents)")

# =====================================================================
# CHART 4 — COMPARISON: Punctuality distribution by mode (box + strip)
# Question type: comparison / distribution
# =====================================================================
daily_clean = daily[(daily["date"] >= "2025-04-01") &
                    (daily["date"] <= "2026-08-31")].copy()
daily_clean["punc_pct"] = daily_clean["trips_on_time"] / daily_clean["trips_operated"] * 100

fig4, ax4 = plt.subplots(figsize=(9, 5))
mode_order = ["Metro", "BRT", "Bus", "Ferry"]
positions = list(range(len(mode_order)))
bp_data = [daily_clean.loc[daily_clean["mode"] == m, "punc_pct"].dropna().values
           for m in mode_order]

bp = ax4.boxplot(bp_data, positions=positions, widths=0.5, patch_artist=True,
                 showfliers=False, medianprops=dict(color=PALETTE["ink"], lw=1.5))
for patch, mode in zip(bp["boxes"], mode_order):
    patch.set_facecolor(MODE_COLORS[mode])
    patch.set_alpha(0.6)

for i, mode in enumerate(mode_order):
    vals = daily_clean.loc[daily_clean["mode"] == mode, "punc_pct"].dropna()
    jitter = np.random.default_rng(42).uniform(-0.12, 0.12, len(vals))
    ax4.scatter(i + jitter, vals, s=6, alpha=0.25,
                color=MODE_COLORS[mode], edgecolor="none", zorder=3)

ax4.set_xticks(positions)
ax4.set_xticklabels(mode_order)
ax4.set_title("Metro runs on time 93% of days; Bus barely reaches 75%")
ax4.set_ylabel("Daily punctuality (trips on time / trips operated, %)")
ax4.set_ylim(50, 100)
vizlib.save_fig(fig4, OUT / "partB_4.png",
                note="Source: ridership_daily.csv (cleaned). Period: 2025-04 to 2026-08. "
                     "Punctuality = trips_on_time / trips_operated per day per mode. "
                     "Box: IQR, whiskers 1.5×IQR. Strips show individual days. "
                     "n per mode: Metro {}, BRT {}, Bus {}, Ferry {}.".format(
                         *(len(d) for d in bp_data)))
plt.close(fig4)
print("Wrote partB_4.png — comparison (daily punctuality by mode)")
print("\nAll Task B charts complete.")
