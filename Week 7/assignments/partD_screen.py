"""
partD_screen.py — Week 7 Task D
One dashboard screen, 3–6 panels, for the Authority's board.
Shows the punctuality reversal: headline improves +1.73 pts while every mode falls.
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
import vizlib, geolib, dashlib
from vizlib import PALETTE

vizlib.style_defaults()

CLEAN = Path(__file__).resolve().parent / "clean"
DATA  = Path(__file__).resolve().parent / "data"
OUT   = Path(__file__).resolve().parent

# 4 modes -> 3 palette slots + 4th
MODE_COLORS = {"Metro": PALETTE["series"][0], "BRT": PALETTE["series"][1],
               "Bus": PALETTE["series"][2], "Ferry": PALETTE["series_4th"]}
MODE_ORDER = ["Metro", "BRT", "Bus", "Ferry"]

# ── Load data ──────────────────────────────────────────────────────────
daily = pd.read_csv(CLEAN / "ridership_daily.csv", parse_dates=["date"])
fare  = pd.read_csv(CLEAN / "fare_revenue.csv")
dist  = pd.read_csv(CLEAN / "district_transit.csv")
geo   = geolib.read_geojson(str(DATA / "regions.geojson"))

# ── Punctuality decomposition: 2025 Q2 vs 2026 Q2 ─────────────────────
q2_25 = daily[(daily["date"] >= "2025-04-01") & (daily["date"] <= "2025-06-30")]
q2_26 = daily[(daily["date"] >= "2026-04-01") & (daily["date"] <= "2026-06-30")]

dec = dashlib.rate_decomposition(q2_25, q2_26, "mode",
                                  "trips_on_time", "trips_operated")
print(f"Punctuality: {dec['rate_before']:.2f}% -> {dec['rate_after']:.2f}% "
      f"({dec['change']:+.2f} pts)")
print(f"  Within: {dec['within']:+.2f}, Mix: {dec['mix']:+.2f}, "
      f"Reversal: {dec['reversal']}")
print(dec["groups"].round(2))

# ── Monthly punctuality for trend panel ────────────────────────────────
daily["month"] = daily["date"].dt.to_period("M")
mp = (daily[daily["date"] < "2026-09-01"]
      .groupby(["month", "mode"])
      .agg(on_time=("trips_on_time", "sum"), operated=("trips_operated", "sum"))
      .reset_index())
mp["punc"] = mp["on_time"] / mp["operated"] * 100
mp["month_dt"] = mp["month"].dt.to_timestamp()

# Network-level monthly
net = (daily[daily["date"] < "2026-09-01"]
       .groupby("month")
       .agg(on_time=("trips_on_time", "sum"), operated=("trips_operated", "sum"))
       .reset_index())
net["punc"] = net["on_time"] / net["operated"] * 100
net["month_dt"] = net["month"].dt.to_timestamp()

# ── Fare revenue trend ─────────────────────────────────────────────────
fare_m = (fare[(fare["month"] >= "2025-04") & (fare["month"] <= "2026-08")]
          .groupby("month")["revenue_pkr"].sum().reset_index())
fare_m["month_dt"] = pd.to_datetime(fare_m["month"] + "-01")
fare_m["rev_bn"] = fare_m["revenue_pkr"] / 1e9

# ── Map data ───────────────────────────────────────────────────────────
dist["boardings_per_1000"] = dist["boardings_annual"] / dist["population"] * 1000
geo_data = dict(zip(dist["code"], dist["boardings_per_1000"]))
brks = geolib.breaks(list(geo_data.values()), k=5)

# ── Departure share shift ─────────────────────────────────────────────
grp = dec["groups"]

# =====================================================================
# BUILD THE DASHBOARD
# =====================================================================
fig = plt.figure(figsize=(16, 10))

axd = dashlib.dashboard_grid(
    fig,
    [["kpi1",  "kpi2",   "kpi3",  "kpi3"],
     ["trend", "trend",  "decomp","decomp"],
     ["rev",   "rev",    "map",   "map"]],
    headline="Punctuality is NOT improving — the network headline rose +1.73 pts "
             "while every mode fell",
    standfirst="Federal Transit Authority · 2025 Q2 vs 2026 Q2 · "
               "Boardings from daily control-room returns · "
               "Journeys from fare system (1,300 boardings ≈ 1,000 journeys)",
    height_ratios=[0.6, 1.2, 1.2],
    hspace=0.65, wspace=0.35, top=0.88)

# ── KPI 1: Network punctuality ────────────────────────────────────────
dashlib.kpi_tile(axd["kpi1"], "Network on-time",
                 f"{dec['rate_after']:.1f}%",
                 delta=f"{dec['change']:+.2f} pts",
                 note="2025 Q2 → 2026 Q2\nBUT every mode fell ↓",
                 good="neutral",
                 series=net["punc"])

# ── KPI 2: Total boardings (12 months) ────────────────────────────────
b12 = daily[(daily["date"] >= "2025-09-01") & (daily["date"] <= "2026-08-31")]["boardings"].sum()
dashlib.kpi_tile(axd["kpi2"], "Boardings (12 mo)",
                 b12 / 1e6, fmt="{:,.0f}M",
                 delta=None,
                 note="12 months to Aug 2026\nfrom daily returns")

# ── KPI 3: Revenue (complete months) ──────────────────────────────────
rev_total = fare[(fare["month"] >= "2025-04") & (fare["month"] <= "2026-08")]["revenue_pkr"].sum()
dashlib.kpi_tile(axd["kpi3"], "Fare revenue (17 mo)",
                 rev_total / 1e9, fmt="{:,.1f}B PKR",
                 note="Complete months Apr 2025 – Aug 2026\nUnit: journeys (fare system)")

# ── TREND: Punctuality by mode + network ──────────────────────────────
ax_t = axd["trend"]
ax_t.plot(net["month_dt"], net["punc"], color=PALETTE["muted"], lw=3,
          ls="--", label="Network", zorder=2)
for mode in MODE_ORDER:
    sub = mp[mp["mode"] == mode]
    ax_t.plot(sub["month_dt"], sub["punc"],
              color=MODE_COLORS[mode], lw=1.8, label=mode, zorder=3)
ax_t.set_title("Monthly punctuality: network rises as mix shifts to Metro")
ax_t.set_ylabel("On-time %\n(trips_on_time / trips_operated)")
ax_t.set_ylim(55, 100)
ax_t.legend(loc="lower left", fontsize=8, ncol=5, frameon=False)
ax_t.tick_params(axis="x", labelrotation=30, labelsize=7)

# ── DECOMPOSITION: Within vs Mix bar ──────────────────────────────────
ax_d = axd["decomp"]
bars = ["Within\n(mode rates)", "Mix\n(mode shares)", "Total\nchange"]
vals = [dec["within"], dec["mix"], dec["change"]]
colors = [PALETTE["series"][1] if v < 0 else PALETTE["series"][2] for v in vals]
bars_x = range(len(bars))
ax_d.barh(list(bars_x), vals, color=colors, height=0.5, edgecolor=PALETTE["surface"])
for i, v in enumerate(vals):
    ax_d.text(v + (0.05 if v >= 0 else -0.05), i,
              f"{v:+.2f} pts", va="center",
              ha="left" if v >= 0 else "right",
              fontsize=10, fontweight="bold", color=PALETTE["ink"])
ax_d.set_yticks(list(bars_x))
ax_d.set_yticklabels(bars)
ax_d.axvline(0, color=PALETTE["ink_soft"], lw=0.8)
ax_d.set_title("The +1.73 is mix shift, not improvement")
ax_d.set_xlabel("Percentage points")
ax_d.invert_yaxis()

# Mode detail table as text
grp_text = "Mode details (Q2 2025 → Q2 2026):\n"
for mode in MODE_ORDER:
    r = grp.loc[mode]
    grp_text += (f"  {mode}: {r['rate_before']:.1f}% → {r['rate_after']:.1f}% "
                 f"({r['delta']:+.1f} pts), share {r['share_before']:.1f}% → "
                 f"{r['share_after']:.1f}%\n")
ax_d.text(0.02, -0.28, grp_text, transform=ax_d.transAxes,
          fontsize=7, color=PALETTE["ink_soft"], va="top", family="monospace")

# ── REVENUE: Monthly fare revenue trend ───────────────────────────────
ax_r = axd["rev"]
ax_r.fill_between(fare_m["month_dt"], 0, fare_m["rev_bn"],
                   color=PALETTE["series"][0], alpha=0.3)
ax_r.plot(fare_m["month_dt"], fare_m["rev_bn"],
          color=PALETTE["series"][0], lw=2)
ax_r.set_title("Fare revenue rising — driven by Metro's higher per-journey fare")
ax_r.set_ylabel("Revenue (billion PKR)")
ax_r.set_ylim(bottom=0)
ax_r.tick_params(axis="x", labelrotation=30, labelsize=7)

# ── MAP: Boardings per 1,000 residents ────────────────────────────────
ax_m = axd["map"]
geolib.choropleth(ax_m, geo, geo_data, breaks=brks,
                  cmap=PALETTE["sequential"],
                  title="Boardings per 1,000 residents",
                  legend_title="Annual boardings\nper 1,000 pop.")

# ── Source line ────────────────────────────────────────────────────────
vizlib.save_fig(fig, OUT / "partD_screen.png",
                note="Source: Federal Transit Authority, control-room daily returns & "
                     "fare system. All data synthetic (CDB601220). "
                     "Punctuality = sum(on_time)/sum(operated), not mean of daily %. "
                     "Revenue uses journeys (fare system); boardings from daily returns. "
                     "Cleaned by partA_process.py. 300 dpi.")
plt.close(fig)
print("Wrote partD_screen.png")

# ── Channel conflicts check ───────────────────────────────────────────
panels_spec = [
    {"panel": "kpi1", "y": "punctuality_pct"},
    {"panel": "kpi2", "y": "boardings"},
    {"panel": "kpi3", "y": "revenue_pkr"},
    {"panel": "trend", "x": "date", "y": "punctuality_pct", "hue": "mode"},
    {"panel": "decomp", "x": "pts_change", "y": "component"},
    {"panel": "rev", "x": "date", "y": "revenue_pkr"},
    {"panel": "map", "lightness": "boardings_per_1000"},
]
cc = dashlib.channel_conflicts(panels_spec)
print(f"\nChannel conflicts ok: {cc['ok']}")
print(f"Conflicts: {cc['conflicts']}")
if not cc["ok"]:
    print("WARNING: resolve channel conflicts before submission!")

# ── CVD report ─────────────────────────────────────────────────────────
print("\nCVD Report (deutan) on palette used:")
used = list(MODE_COLORS.values())
vizlib.cvd_report(used, "deutan")
wp = vizlib.worst_pair(used[:3], "deutan")
print(f"Worst deutan pair (3-slot): S{wp[0]}/S{wp[1]}, ΔE={wp[4]:.1f} -> {vizlib.verdict(wp[4])}")

print("\nDashboard complete.")
