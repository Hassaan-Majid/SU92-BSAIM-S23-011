# Part C — Board figure note

## The figure

A side-by-side display: a **quantile choropleth** of outage rate by district
(left) and a **sorted horizontal bar chart** of the same rate (right), so the
board can read both pattern and rank in one glance.

## The message (one sentence)

**Lashkar (D12), Kotla (D11) and Mehrabad (D13) have the highest interruption
rates per household — the reliability budget should prioritise these three,
not the three largest districts.**

The reader is the **board of the National Grid Authority**, which will use the
figure to split a reliability budget across 24 districts.

## Parameters and reasons

| Parameter | Value | Reason |
|-----------|-------|--------|
| **Denominator** | Households (×1,000) | Outage counts are almost perfectly correlated with district size (r = +0.991). Without a denominator, the figure is a population map. Per-household is the natural unit: a household is a service connection |
| **Classification** | Quantile, 5 classes | Quantile ensures each class has roughly equal count of districts, so no class is empty; with only 24 observations, 5 classes keep ≥ 4 districts per bin |
| **Colour scheme** | OrRd sequential | Passes CVD checks; a single-hue sequential scale fits a ratio that is strictly positive with no natural midpoint |
| **Projection** | Equal-area (geolib) | A choropleth must preserve area, not angle; the five most populous districts hold 59.9% of the people but only 12.6% of the land |
| **Bar sorting** | Ascending by rate | The worst districts sit at the top where the eye goes first |
| **Reference line** | National pooled rate (43.7 per 1,000 hh) | Gives every bar a benchmark: orange bars exceed the national average |

## The counterfactual

A **raw-count** figure — outages mapped without normalisation — would have
pointed the board to **D17 Qilabad (63,237 outages), D13 Mehrabad (55,879)
and D24 Zhobara (43,710)**: the three most populous districts. The correlation
between raw outage counts and households is r = +0.991 — the count map is a
population map.

Normalising to rate per 1,000 households surfaces **D12 Lashkar (50.9), D11
Kotla (50.8) and D13 Mehrabad (50.3)**. Only D13 appears on both lists, and
it appears because it is both large *and* badly served.

If the board had used the count map:

- **Lashkar** (D12) and **Kotla** (D11) — the two worst-served districts by
  rate — would have been ranked mid-table and would have received less budget
  than their service quality demands.
- **Qilabad** (D17) and **Zhobara** (D24) — large but average-rate districts
  — would have absorbed budget disproportionate to their reliability problem.

A count map of outages, like a count map of disease or crime, names the
largest city every time. This figure splits a budget; using counts would have
taken money from the districts that need it and sent it to the ones that
are simply big.
