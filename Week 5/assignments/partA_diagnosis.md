# Part A — Nine Diagnoses

## Case 1: "Population and healthcare access are unrelated"

**Conclusion the chart invites:** Large countries span the full range of healthcare access, so population is unrelated to access.

**First objection and why it doesn't hold:** One might suspect the log scale distorts the x-axis — but the log scale is correct for multiplicative GDP spread. The x-axis is fine.

**Mechanism:** The `s=pop_m**2` parameter is the lie. `ax.scatter(s=...)` already interprets `s` as **area** in points², so passing `pop_m²` makes visual area ∝ pop_m² and perceived size ∝ pop_m⁴. The largest/smallest area ratio is 589×, and 9 countries under 2M collapse below 1 pt². Small countries vanish, making it look like only large countries exist.

**Redesign:** Set `s` proportional to `pop_m` directly (area ∝ population), with a floor of ~15 pt² so every country is visible. Add a size legend with `geolib.size_legend()`.

---

## Case 2: "The outbreak is concentrated around the capital"

**Conclusion the chart invites:** Three districts near the capital hold the most cases, so the outbreak is centered there.

**First objection and why it doesn't hold:** One might wonder if the classification scheme is hiding variation — but five natural breaks on a count is a valid choice. The scheme isn't the problem.

**Mechanism:** The choropleth maps **raw case counts**, not rates. With r(cases, population) ≈ +0.986, this is a population map. The three "hotspot" districts (D17, D13, D09) are simply the most populous. Normalize to cases per 100,000 and the top-three by rate (D19, D20, D21) have **zero overlap** with the top-three by count.

**Redesign:** Choropleth of cases per 100,000 residents with five natural breaks. The denominator appears in the legend title.

---

## Case 3: "GDP per capita barely varies"

**Conclusion the chart invites:** All countries cluster near zero on the GDP axis, so there's almost no variation.

**First objection and why it doesn't hold:** Perhaps the data genuinely has low variance — but the raw GDP ranges from ~$1,000 to $120,000, a 120× spread.

**Mechanism:** Min–max scaling with the $120k outlier (Aldonia). The outlier claims the [0, 1] range; 58 of 60 countries fall below 0.10 and the median is 0.017. The scaling crushes the real variation.

**Redesign:** Percentile-rank scaling. Each value becomes its rank / (n − 1). The outlier gets rank 1.0, and the rest spread evenly across [0, 1].

---

## Case 4: "Healthcare access and case rate are unrelated"

**Conclusion the chart invites:** No visible crossing pattern between healthcare_access and cases_per_100k, so they're independent.

**First objection and why it doesn't hold:** Perhaps the correlation is genuinely weak — but r(healthcare_access, cases_per_100k) = −0.799, strongly negative.

**Mechanism:** The axes are in **file order**, which puts healthcare_access and cases_per_100k **three axes apart**. The X-crossing pattern that signals a negative correlation is invisible across non-adjacent axes. The greedy correlation chain (`corr_chain`) puts them next to each other.

**Redesign:** Reorder axes by greedy correlation chain: healthcare_access → cases_per_100k → urban_pct → median_age → gdp_pc. The strong negative correlation appears as a clear X-shaped waist.

---

## Case 5: "Clear five-level gradient in incidence"

**Conclusion the chart invites:** There are five distinct levels of disease incidence across the federation.

**First objection and why it doesn't hold:** Perhaps the colour ramp exaggerates small differences — but the ramp is a standard sequential blue. The colours are fine.

**Mechanism:** **Quantile classification** forces k = 5 equal-count bins onto data with a total spread of only 7.2% of the mean (31.07–33.40 per 100k). The rates are essentially flat, but quantiles guarantee five visually distinct classes regardless. Equal-interval breaks reveal that all 24 districts fall within a narrow band.

**Redesign:** Equal-interval classification on the same data. All districts land in one or two classes, showing the "gradient" is noise.

---

## Case 6: "Unit U32 is a hotspot at 5× the national rate"

**Conclusion the chart invites:** U32 is a disease hotspot running at 4.7× the national rate.

**First objection and why it doesn't hold:** Perhaps 9 cases sounds small but the rate is still high — however, with only 22,000 people, the Poisson confidence interval is enormous.

**Mechanism:** **Small-area rate instability.** U32 has 9 cases in 22,000 people. At the national pooled rate of 8.72/100k, the expected count is ~1.9, so 9 is within the range of Poisson fluctuation for a small population. Meanwhile, all 10 units with populations over 100,000 sit between 5.5 and 12.0 — close to the national rate.

**Redesign:** Funnel plot with 95% Poisson limits. Units with small populations have wide funnels; U32 falls within (or barely outside) the expected range. Only units outside the funnel at large populations would be real hotspots.

---

## Case 7: "Income and case rate only weakly related (r ≈ −0.31)"

**Conclusion the chart invites:** District income barely predicts disease rates.

**First objection and why it doesn't hold:** Perhaps the relationship is genuinely weak — but this depends entirely on which boundaries you aggregate to.

**Mechanism:** **MAUP (Modifiable Areal Unit Problem).** The correlation r = −0.308 at the 24-district level changes when the same data is aggregated to 6 zones. The correlation at the zone level differs substantially. The choice of administrative boundary changes the statistical result — the data didn't change, only the boundaries did.

**Redesign:** Side-by-side scatter plots at two aggregation levels (24 districts and 6 zones) showing how r changes with the boundary choice.

---

## Case 8: "This is a rural outbreak — most of the map is dark"

**Conclusion the chart invites:** The outbreak is concentrated in rural (large-area) districts, since most of the map's area is dark-coloured.

**First objection and why it doesn't hold:** Perhaps the rural districts really do have higher rates — but the five most populous districts hold 59.9% of the population in just 12.6% of the land area.

**Mechanism:** **Area-as-encoding bias.** Large, sparse rural districts dominate the visual field of a choropleth. The eye reads "how much ink" as "how much disease." A single large rural district at a moderate rate covers more map area than five small urban districts combined, even if those urban districts hold most of the population and cases.

**Redesign:** Proportional symbol map (circle area ∝ case count) with a sorted bar chart of rate alongside. The symbols show where the cases actually are; the bars show the rate without area bias.

---

## Case 9: "Region A encloses more area on the radar chart"

**Conclusion the chart invites:** Region A is stronger overall because its radar polygon is larger.

**First objection and why it doesn't hold:** Perhaps A really does have higher scores — but the means are 62.3 vs 62.0, a difference of 0.33 on a 0–100 scale.

**Mechanism:** **Radar chart area depends on axis order.** The enclosed area of a radar polygon changes when you reorder the axes, because area depends on the angles between adjacent vertices. The means are nearly identical, but specific axis orderings can make one polygon look dramatically larger. Additionally, area in a radar chart scales quadratically with the values, amplifying small differences.

**Redesign:** Grouped bar chart showing each indicator side by side. The means are nearly identical; the profiles differ on individual indicators (e.g., A leads in funding, B leads in coverage and training).
