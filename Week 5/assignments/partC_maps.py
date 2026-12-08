"""
Part C — The two-map reader experiment.
Map A: counties coloured by raw crimes_reported.
Map B: counties coloured by crimes per 100,000 residents.
Both use districts.geojson for geometry (D01-D20 only).
"""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vizlib import PALETTE, style_defaults, save_fig
from geolib import read_geojson, choropleth

style_defaults()

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

crime = pd.read_csv(os.path.join(DATA, "county_crime.csv"))
feats = read_geojson(os.path.join(DATA, "districts.geojson"))

NOTE = "Source: synthetic data, CDB601220 Week 5."

# Join check: counties use D01–D20, geojson has D01–D24
feat_codes = {f["code"] for f in feats}
crime_codes = set(crime.code)
unmatched = crime_codes - feat_codes
matched = crime_codes & feat_codes
print(f"Counties: {len(crime)}, GeoJSON features: {len(feats)}")
print(f"Matched: {len(matched)}, Unmatched county codes: {unmatched}")
extra_geo = feat_codes - crime_codes
print(f"GeoJSON features with no county data (left out): {extra_geo}")
print(f"→ {len(extra_geo)} polygons (D21-D24) will appear as outlines only.\n")

# Self-checks
r_corr = crime[["crimes_reported", "population"]].corr().iloc[0, 1]
print(f"r(crimes_reported, population) = {r_corr:.3f}")

crime_sorted = crime.sort_values("crimes_reported", ascending=False)
print(f"Top 3 by count: {crime_sorted.head(3).county.tolist()}")

crime["rate"] = crime.crimes_reported / crime.population * 1e5
rate_sorted = crime.sort_values("rate", ascending=False)
print(f"Top 3 by rate:  {rate_sorted.head(3).county.tolist()}")

# Overlap check
top3_count = set(crime_sorted.head(3).county)
top3_rate = set(rate_sorted.head(3).county)
overlap = top3_count & top3_rate
print(f"Overlap: {len(overlap)} counties\n")

# Rank change
crime["rank_count"] = crime.crimes_reported.rank(ascending=False).astype(int)
crime["rank_rate"] = crime.rate.rank(ascending=False).astype(int)
crime["rank_change"] = abs(crime.rank_count - crime.rank_rate)
big_movers = crime[crime.rank_change >= 3].sort_values("rank_change",
                                                        ascending=False)
print(f"Counties moving ≥3 rank places: {len(big_movers)}")
for _, row in big_movers.head(5).iterrows():
    print(f"  {row.county}: count rank {row.rank_count} → rate rank "
          f"{row.rank_rate} (change {row.rank_change})")


# ============================================================ Map A: raw count
vals_count = dict(zip(crime.code, crime.crimes_reported))
fig, ax = plt.subplots(figsize=(7, 6))
edges_a = choropleth(ax, feats, vals_count, scheme="natural", k=5,
                     legend_title="Crimes reported (count)", fmt="{:,.0f}")
ax.set_title("Map A: Crimes reported (raw count)\n"
             "5 natural breaks · D21–D24 excluded (no data)")
save_fig(fig, os.path.join(HERE, "partC_mapA.png"),
         note=f"n=20 counties (D01-D20). r(count, pop)={r_corr:.3f}. "
              f"4 polygons (D21-D24) unmatched. {NOTE}")
plt.close(fig)


# ============================================================ Map B: rate
vals_rate = dict(zip(crime.code, crime.rate))
fig, ax = plt.subplots(figsize=(7, 6))
edges_b = choropleth(ax, feats, vals_rate, scheme="natural", k=5,
                     legend_title="Crimes per 100,000 residents",
                     fmt="{:,.0f}")
ax.set_title("Map B: Crime rate per 100,000 residents\n"
             "5 natural breaks · D21–D24 excluded (no data)")
save_fig(fig, os.path.join(HERE, "partC_mapB.png"),
         note=f"n=20 counties (D01-D20). Rate = count / pop × 100k. "
              f"4 polygons (D21-D24) unmatched. {NOTE}")
plt.close(fig)

print("\n=== Part C maps complete: partC_mapA.png, partC_mapB.png ===")
print("Run the reader experiment with these two maps.")
print("Record results in partC_reader_results.csv.")
