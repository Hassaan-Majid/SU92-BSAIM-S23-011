# Part E — Written Justification

## Channel Assignments (D1)

The four variables were assigned to channels in order of perceptual precision (Cleveland & McGill, 1984):

| Channel | Variable | Reason |
|---|---|---|
| **x-position** | GDP per capita | The primary predictor; readers decode position most accurately. Log scale handles the multiplicative spread ($1k–$120k). |
| **y-position** | Healthcare access | The outcome of interest (0–100 bounded); second position axis for direct comparison. |
| **Area** | Population | Third in the channel budget. Area conveys magnitude but not precise differences — appropriate since we need relative sense of "big country" vs "small country," not exact counts. The scatter `s` parameter takes area in pt², so `s ∝ pop_m` correctly maps value to area. Floor at 15 pt² ensures every country is visible; cap at 900 pt² prevents overlap. |
| **Hue** | Region | Identity channel for a categorical variable (6 regions). Hue distinguishes groups without implying order. The Okabe–Ito palette is colour-blind safe. |

GDP per capita got x-position because the question is "does GDP predict healthcare access?" — the predictor goes on x. Population got area because it is a context variable (how many people each mark represents), not a primary comparison.

## Parallel Coordinates Decisions (D2)

**Scaling: percentile rank.** Min–max scaling is dominated by the $120k GDP outlier (Aldonia), which compresses 58 of 60 countries below 0.10. Z-score improves this but still lets outliers stretch the axis. Rank scaling maps each value to its percentile, making every axis uniformly distributed — immune to outliers and skew.

**Axis order: greedy correlation chain.** The algorithm starts at the column with the highest mean |r| and greedily attaches the column most correlated with the current end. Result: `healthcare_access → cases_per_100k → urban_pct → median_age → gdp_pc`. This places highly correlated pairs adjacent, making crossing and parallel patterns visible.

**Relationship the PCP reveals that a scatter matrix would not:** The chain reveals a **multi-step pathway** from healthcare access through case rate through urbanization to median age to GDP. In a 5×5 scatter matrix, each pair is isolated — you see that healthcare_access and gdp_pc are correlated, but not that the connection runs *through* urbanization and demographics. The PCP shows the full chain in one sweep, with the X-crossing at the first junction (r = −0.799) propagating visually across subsequent axes.

## Spatial Decisions (D3)

**Denominator: cases per 100,000 residents.** A choropleth of raw case counts is a population map (r = +0.986). Normalizing by population reveals the actual disease *risk* at each location. The denominator appears in the legend title.

**Classification: 5 natural breaks (Jenks).** Natural breaks minimizes within-class variance (GVF ≈ 0.90+), placing boundaries at gaps in the data distribution. This is preferred over quantile breaks (which force equal-count classes, masking genuine clusters) and equal-interval (which can leave classes empty). Five classes balances resolution against cognitive load.

**Projection: Lambert cylindrical equal-area.** A choropleth encodes values as colour over area, so the polygon area *is* the visual weight. On Mercator, northern districts (at ~36°N) inflate by ~1.4× relative to southern ones (at ~24°N), making them look disproportionately important. Equal-area projection ensures that colour area is proportional to real land area.

## The Counterfactual

A raw-count choropleth of these 24 districts would have pointed at **D17, D13, and D09** — the three most populous districts — as the "epicentre" of the outbreak. These three hold the most cases because they hold the most people (r(cases, population) = +0.986), not because disease risk is highest there.

The normalized map tells a different story: the highest *rates* are in **D19, D20, and D21**, with zero overlap. The raw-count map directs resources and attention toward the largest population centres regardless of actual risk, while the smaller districts where the per-capita burden is highest receive nothing.

My Part C experiment confirms this: all five readers picked the highest-count counties from Map A (Dunmere, Pellbrook, Grimsby), then picked entirely different counties from Map B (Hollowfield, Netherby, Elmsworth) — an overlap of zero. Readers act on whatever the map shows them. A raw-count map, published repeatedly, would build a reputation for the largest districts as "disease hotspots" that the data never supported.

No units were suppressed. The smallest district population is 555,000 (D04), which is large enough that rates are stable (Poisson 95% CI width < 5 per 100k). Had any unit been below ~50,000 people, its rate would have been too unstable to publish without aggregation, and the merge rule and count would have been stated on the figure.
