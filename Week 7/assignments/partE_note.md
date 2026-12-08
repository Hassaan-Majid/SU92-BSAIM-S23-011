# Task E — The Note

## The message

**The Authority's published headline — punctuality up +1.73 percentage points — is arithmetically correct but substantively misleading: every mode's on-time rate fell, and the improvement is entirely a mix shift from Bus (74%, 71.6% of departures) to Metro (95%, now 21.8% of departures).**

## The reader

The Secretary, who has thirty seconds and will read the top-left panel. The screen's headline states the reversal; the decomposition panel beside the KPI tile shows the within-group decline and the mix-shift gain.

## Parameters and reasons

| Parameter | Value | Reason |
|---|---|---|
| **Window** | 2025 Q2 vs 2026 Q2 | Complete quarters, one year apart, avoids seasonal bias. The reversal holds for any sensible window (first-3 vs last-3: +2.02 pts, all modes down; first-6 vs last-6: +1.52 pts) |
| **Unit** | Boardings (daily returns) for volume; journeys (fare system) for revenue | The two units are not interchangeable: ~1,300 boardings per 1,000 journeys because passengers transfer |
| **Denominator (map)** | Boardings per 1,000 residents | A count map of boardings is a population map (r = +0.945). The rate map reveals transit dependence, not just district size |
| **Breaks** | Jenks natural breaks, 5 classes | Minimises within-class variance; printed on the legend |
| **Projection** | Equal-area (geolib) | Districts vary 1,180–95,678 km²; Mercator would exaggerate high-latitude districts |
| **Aggregation (punctuality)** | sum(trips_on_time) / sum(trips_operated) | A mean of daily percentages weights a Sunday with 300 departures equal to a Tuesday with 3,000 |

## The counterfactual

If the board uses a **raw-count** map of boardings to decide where the next corridor goes, they will choose **D17 (Qilabad, 177M)**, **D09 (Ilyaspur, 176M)** and **D13 (Mehrabad, 97M)** — the three most populous districts.

The correlation between annual boardings and population across all 24 districts is **r = +0.945**. A count map of boardings is, for practical purposes, a population map.

The **rate** map (boardings per 1,000 residents) tells a different story. The top 3 become **D12 (Lashkar, 30,655)**, **D21 (Ushkan, 28,101)** and **D09 (Ilyaspur, 25,547)**. Only D09 appears on both lists — and the reason it does is that it is both large and genuinely transit-dependent.

The raw-count version would route the corridor to the five most populous districts (D17, D09, D13, D24, D11), which hold **59.9%** of the population on **12.6%** of the land. The rate version would point instead to smaller districts like D12 and D21, where residents rely on transit more heavily per capita — and where a new corridor would serve the most underserved demand.

## Ethics clause

Presenting the count map without normalisation would systematically direct infrastructure investment toward already-large urban centres and away from transit-dependent smaller districts, reinforcing existing inequality. The denominator — population — must be named on the figure and in any briefing note, so the reader understands that "most boardings" is not the same as "most need."
