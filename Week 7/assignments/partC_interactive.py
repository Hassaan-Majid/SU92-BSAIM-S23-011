"""
partC_interactive.py — Week 7 Task C
Interactive version of the monthly boardings trend (Chart 1).
Uses Plotly if available, otherwise matplotlib LinkedBrush.
Also exports a static PNG of the default state.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import vizlib, dashlib
from vizlib import PALETTE

vizlib.style_defaults()

CLEAN = Path(__file__).resolve().parent / "clean"
OUT   = Path(__file__).resolve().parent

MODE_COLORS = {"Metro": "#0072B2", "BRT": "#D55E00", "Bus": "#009E73", "Ferry": "#CC79A7"}

# ── Load cleaned data ──────────────────────────────────────────────────
daily = pd.read_csv(CLEAN / "ridership_daily.csv", parse_dates=["date"])

# Monthly aggregation, exclude partial 2026-09
daily["month"] = daily["date"].dt.to_period("M")
monthly = (daily[daily["date"] < "2026-09-01"]
           .groupby(["month", "mode"])
           .agg(boardings=("boardings", "sum"),
                trips_operated=("trips_operated", "sum"),
                trips_on_time=("trips_on_time", "sum"))
           .reset_index())
monthly["month_dt"] = monthly["month"].dt.to_timestamp()
monthly["punc_pct"] = monthly["trips_on_time"] / monthly["trips_operated"] * 100

if dashlib.has_plotly():
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        subplot_titles=["Monthly boardings by mode",
                                        "Monthly punctuality by mode (trips on time / trips operated)"],
                        vertical_spacing=0.12)
    for mode in ["Metro", "BRT", "Bus", "Ferry"]:
        sub = monthly[monthly["mode"] == mode]
        fig.add_trace(go.Scatter(
            x=sub["month_dt"], y=sub["boardings"] / 1e6,
            mode="lines+markers", name=mode,
            line=dict(color=MODE_COLORS[mode], width=2),
            marker=dict(size=6),
            hovertemplate=f"{mode}<br>%{{x|%b %Y}}<br>%{{y:.1f}}M boardings<extra></extra>",
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=sub["month_dt"], y=sub["punc_pct"],
            mode="lines+markers", name=mode,
            line=dict(color=MODE_COLORS[mode], width=2, dash="dot"),
            marker=dict(size=6),
            showlegend=False,
            hovertemplate=f"{mode}<br>%{{x|%b %Y}}<br>%{{y:.1f}}% on-time<extra></extra>",
        ), row=2, col=1)

    fig.update_yaxes(title_text="Boardings (millions)", row=1, col=1, rangemode="tozero")
    fig.update_yaxes(title_text="Punctuality (%)", row=2, col=1, range=[55, 100])
    fig.update_xaxes(title_text="Month", row=2, col=1)
    fig.update_layout(
        title="Metro boardings surged while punctuality fell across every mode",
        height=650, width=950,
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        hovermode="x unified",
        annotations=[dict(
            text="Source: ridership_daily.csv (cleaned). Complete months Apr 2025 – Aug 2026. "
                 "Partial Sep 2026 excluded. Hover for values; legend toggles modes; "
                 "drag to zoom date range.",
            xref="paper", yref="paper", x=0, y=-0.12,
            showarrow=False, font=dict(size=9, color="#5B6573")
        )]
    )
    fig.write_html(OUT / "partC_interactive.html")
    print("Wrote partC_interactive.html (Plotly)")
else:
    print("Plotly not installed — producing matplotlib static version.")

# ── Static PNG of default state ────────────────────────────────────────
fig_s, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True,
                                  gridspec_kw={"hspace": 0.25})
for mode in ["Metro", "BRT", "Bus", "Ferry"]:
    sub = monthly[monthly["mode"] == mode]
    ax1.plot(sub["month_dt"], sub["boardings"] / 1e6,
             color=MODE_COLORS[mode], marker="o", ms=4, label=mode, lw=2)
    ax2.plot(sub["month_dt"], sub["punc_pct"],
             color=MODE_COLORS[mode], marker="o", ms=4, label=mode, lw=2)

ax1.set_title("Metro boardings surged while punctuality fell across every mode")
ax1.set_ylabel("Boardings (millions)")
ax1.set_ylim(bottom=0)
ax1.legend(loc="upper left", frameon=False)

ax2.set_title("Punctuality (trips on time / trips operated)")
ax2.set_ylabel("On-time %")
ax2.set_ylim(55, 100)
ax2.set_xlabel("Month")

vizlib.save_fig(fig_s, OUT / "partC_default.png",
                note="Source: ridership_daily.csv (cleaned). Complete months "
                     "Apr 2025 – Aug 2026. Partial Sep 2026 excluded. "
                     "Top: monthly boardings. Bottom: punctuality rate "
                     "(sum of on-time / sum of operated, not mean of daily %).")
plt.close(fig_s)
print("Wrote partC_default.png — static default state")
