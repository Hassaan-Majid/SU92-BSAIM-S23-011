"""
Part B — The five spatial and channel decisions, computed.
Prints all answers to stdout and exports overplotting comparison PNG.
"""
import os, sys, math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats
from sklearn.decomposition import PCA

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vizlib import PALETTE, style_defaults, save_fig
from geolib import (read_geojson, polygon_area_km2, equal_area_xy,
                     mercator_xy, funnel_limits, scale_frame)

style_defaults()

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")

hi = pd.read_csv(os.path.join(DATA, "health_indicators.csv"))
scatter = pd.read_csv(os.path.join(DATA, "scatter_dense.csv"))
small = pd.read_csv(os.path.join(DATA, "smallarea_cases.csv"))
feats = read_geojson(os.path.join(DATA, "districts.geojson"))
dh = pd.read_csv(os.path.join(DATA, "district_health.csv"))

NOTE = "Source: synthetic data, CDB601220 Week 5."

# ============================================================ B1: Size range
print("=" * 60)
print("B1 — Size range")
print("=" * 60)
LO, HI_SZ = 15, 900
diam_lo = 2 * math.sqrt(LO / math.pi)
diam_hi = 2 * math.sqrt(HI_SZ / math.pi)
print(f"  Chosen sizes = ({LO}, {HI_SZ}) points²")
print(f"  Diameter range: {diam_lo:.2f} – {diam_hi:.2f} pts")
print(f"  Diameter ratio: {diam_hi / diam_lo:.2f}")
print(f"  Area ratio: {HI_SZ / LO:.1f}")
print(f"  √(area ratio) = {math.sqrt(HI_SZ / LO):.2f} = diameter ratio ✓")
print(f"  Smallest pop = {hi.pop_m.min():.1f} M → "
      f"area = {LO} pt² (readable)")
print(f"  Largest pop = {hi.pop_m.max():.1f} M → "
      f"area = {HI_SZ} pt² (doesn't swallow neighbours)")
print(f"  s = {LO} + ({HI_SZ} - {LO}) × pop_m / pop_m.max()")
print(f"  This is area ∝ pop_m because scatter's s parameter IS area.\n")


# ============================================================ B2: Overplotting
print("=" * 60)
print("B2 — Overplotting (scatter_dense.csv, n = {})".format(len(scatter)))
print("=" * 60)

ALPHA = 0.08
GRIDSIZE = 30

cluster_mask = ((scatter.x - 3.1).abs() < 0.5) & ((scatter.y - 3.0).abs() < 0.5)
n_cluster = cluster_mask.sum()
print(f"  Cluster near (3.1, 3.0): {n_cluster} points")

fig, axes = plt.subplots(2, 2, figsize=(12, 10))

# Opaque
axes[0, 0].scatter(scatter.x, scatter.y, s=4, alpha=1.0,
                   color=PALETTE["series"][0], edgecolor="none")
axes[0, 0].set_title("A) Opaque (alpha=1.0)")

# Transparent
axes[0, 1].scatter(scatter.x, scatter.y, s=4, alpha=ALPHA,
                   color=PALETTE["series"][0], edgecolor="none")
axes[0, 1].set_title(f"B) Transparent (alpha={ALPHA})")

# Hexbin
hb = axes[1, 0].hexbin(scatter.x, scatter.y, gridsize=GRIDSIZE,
                        cmap="Blues", mincnt=1)
fig.colorbar(hb, ax=axes[1, 0], shrink=0.7)
axes[1, 0].set_title(f"C) Hexbin (gridsize={GRIDSIZE})")

# KDE
from scipy.stats import gaussian_kde
xy = np.vstack([scatter.x, scatter.y])
kde = gaussian_kde(xy)
xgrid = np.linspace(scatter.x.min(), scatter.x.max(), 200)
ygrid = np.linspace(scatter.y.min(), scatter.y.max(), 200)
X, Y = np.meshgrid(xgrid, ygrid)
Z = kde(np.vstack([X.ravel(), Y.ravel()])).reshape(X.shape)
axes[1, 1].contourf(X, Y, Z, levels=20, cmap="Blues")
axes[1, 1].set_title("D) 2-D KDE contour")

for ax in axes.flat:
    ax.axvline(3.1, color="red", ls="--", lw=0.7, alpha=0.5)
    ax.axhline(3.0, color="red", ls="--", lw=0.7, alpha=0.5)
    ax.set_xlabel("x")
    ax.set_ylabel("y")

fig.suptitle("B2 — Four overplotting strategies, 9,000 points",
             fontsize=12, fontweight="bold")
fig.tight_layout()
save_fig(fig, os.path.join(HERE, "partB2_overplotting.png"),
         note=f"n={len(scatter)}. Cluster at (3.1, 3.0): {n_cluster} pts. "
              f"alpha={ALPHA}, gridsize={GRIDSIZE}. {NOTE}")
plt.close(fig)

print(f"  A) Opaque:      cluster NOT visible (overplotting hides it)")
print(f"  B) Transparent: cluster visible (density buildup reveals it)")
print(f"  C) Hexbin:      cluster visible (count-encoded cells)")
print(f"  D) 2-D KDE:     cluster visible (secondary density peak)")
print(f"  → Publish: hexbin. Gridsize={GRIDSIZE} resolves both "
      f"the main cloud and the 800-point cluster.")
print(f"    Alpha={ALPHA} also works but is harder to read quantitatively.")
print(f"  Parameters: alpha={ALPHA}, gridsize={GRIDSIZE}.\n")


# ============================================================ B3: Scaling + PCA
print("=" * 60)
print("B3 — Scaling and PCA")
print("=" * 60)
COLS = ["gdp_pc", "healthcare_access", "urban_pct", "median_age",
        "cases_per_100k"]

for how in ["minmax", "zscore", "rank"]:
    scaled = scale_frame(hi, COLS, how)
    gdp = scaled["gdp_pc"]
    print(f"  {how:8s}: gdp_pc  min={gdp.min():.4f}  "
          f"max={gdp.max():.4f}  median={gdp.median():.4f}  "
          f"mean={gdp.mean():.4f}")

print()
z = scale_frame(hi, COLS, "zscore")
pca = PCA()
pca.fit(z[COLS])
evr = pca.explained_variance_ratio_
print("  PCA on z-scored columns:")
for i, v in enumerate(evr):
    print(f"    PC{i+1}: {v:.4f} ({v*100:.1f}%)")
print(f"  First two components: {evr[0]+evr[1]:.4f} "
      f"({(evr[0]+evr[1])*100:.1f}%)")
print(f"  A 2-axis picture misses {(1 - evr[0] - evr[1])*100:.1f}% "
      f"of the variance.\n")


# ============================================================ B4: Projection
print("=" * 60)
print("B4 — Project before you measure")
print("=" * 60)

areas_sphere = {}
areas_degree = {}
for f in feats:
    code = f["code"]
    ring = f["ring"]
    areas_sphere[code] = polygon_area_km2(ring)
    # Shoelace on raw lon/lat (degrees² — meaningless but that's the point)
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    n = len(xs)
    area_deg = abs(sum(xs[i]*ys[(i+1)%n] - xs[(i+1)%n]*ys[i]
                       for i in range(n))) / 2
    areas_degree[code] = area_deg

total_sphere = sum(areas_sphere.values())
total_degree = sum(areas_degree.values())

# Merge with district data for lat
dh_areas = dh.copy()
dh_areas["area_sphere"] = dh_areas.code.map(areas_sphere)
dh_areas["area_degree"] = dh_areas.code.map(areas_degree)
dh_areas["share_sphere"] = dh_areas.area_sphere / total_sphere * 100
dh_areas["share_degree"] = dh_areas.area_degree / total_degree * 100

# Four northernmost by latitude
north4 = dh_areas.nlargest(4, "lat")
share_s = north4.share_sphere.sum()
share_d = north4.share_degree.sum()
print(f"  4 northernmost districts: {', '.join(north4.code)}")
print(f"    Spherical share:  {share_s:.1f}%")
print(f"    Degree-square share: {share_d:.1f}%")

dh_areas["distortion"] = abs(dh_areas.share_sphere - dh_areas.share_degree)
worst = dh_areas.loc[dh_areas.distortion.idxmax()]
print(f"  Most distorted: {worst.code} ({worst.district}) — "
      f"sphere {worst.share_sphere:.1f}% vs degree {worst.share_degree:.1f}%")

# Mercator inflation
lats = [f["ring"][0][1] for f in feats]
min_lat, max_lat = min(lats), max(lats)
merc_south = 1 / math.cos(math.radians(min_lat))
merc_north = 1 / math.cos(math.radians(max_lat))
inflation = (merc_north / merc_south) ** 2
print(f"  Lat range: {min_lat:.1f}° to {max_lat:.1f}°")
print(f"  Mercator scale factor: south={merc_south:.3f}, north={merc_north:.3f}")
print(f"  Mercator area inflation (N vs S): {inflation:.2f}×")
print(f"  → A choropleth on Mercator makes northern districts appear "
      f"{inflation:.1f}× larger relative to southern ones than they are.\n")


# ============================================================ B5: Funnel
print("=" * 60)
print("B5 — Small-area stability")
print("=" * 60)

small["rate"] = small.cases / small.population * 1e5
pooled = small.cases.sum() / small.population.sum() * 1e5
fl = funnel_limits(small.population, pooled)

outside = 0
outside_units = []
for _, row in small.iterrows():
    nearest = fl.iloc[(fl.population - row.population).abs().argsort()[:1]]
    hi_lim = nearest.hi.values[0]
    lo_lim = nearest.lo.values[0]
    if row.rate > hi_lim or row.rate < lo_lim:
        outside += 1
        outside_units.append(row.unit)

print(f"  Pooled rate: {pooled:.2f} per 100k")
print(f"  Units outside 95% Poisson limits: {outside} of {len(small)}")
print(f"  Units: {', '.join(outside_units)}")
print(f"  → Most 'extreme' rates in case 6 are Poisson noise from small "
      f"populations.")

# Minimum population to distinguish 9 from 18 per 100k
# Need the 95% CI of one rate to not overlap the other
# At rate λ per 100k, expected count = λ × n / 100k
# z * sqrt(λ/n) < (18-9)/2  → n > (z * sqrt(λ))² / ((18-9)/2)²
# More precisely: at rate r, count c = r * n / 1e5
# 95% CI for rate: r ± 1.96 * sqrt(r * 1e5 / n) / sqrt(n) ...
# Using Poisson: need c such that upper limit of r=9 < lower limit of r=18
# r ± 1.96 * sqrt(r / n_pop) where r is per 100k and n_pop is population
# Actually: c = r * n / 1e5, Var(c) = c (Poisson), so Var(r) = 1e5² * c / n² = r * 1e5 / n
# SE(r) = sqrt(r * 1e5 / n)
# Need: 9 + 1.96 * sqrt(9 * 1e5 / n) < 18 - 1.96 * sqrt(18 * 1e5 / n)
# 9 = 1.96 * (sqrt(9e5/n) + sqrt(18e5/n))
# 9 = 1.96 * sqrt(1e5/n) * (3 + sqrt(18))
# sqrt(1e5/n) = 9 / (1.96 * (3 + sqrt(18)))
# 1e5/n = (9 / (1.96 * (3 + sqrt(18))))²
# n = 1e5 / (9 / (1.96 * (3 + sqrt(18))))²
denom = 9 / (1.96 * (3 + math.sqrt(18)))
n_min = 1e5 / (denom ** 2)
print(f"  Minimum population to distinguish 9 from 18 per 100k at 95%: "
      f"{n_min:,.0f}")
print(f"  → Below this, the two rates are indistinguishable from Poisson noise.")

print("\n=== Part B complete ===")
