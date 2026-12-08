# Part D1 — PCA by hand on pca_five.csv

CDB601220 Week 8 · SU92-BSAIM-S23-011

## The data

| patient_id | bmi | sbp_mmhg |
|------------|-----|----------|
| PH-00001   | 24  | 118      |
| PH-00002   | 26  | 126      |
| PH-00003   | 28  | 122      |
| PH-00004   | 30  | 130      |
| PH-00005   | 32  | 134      |

---

## Step 1 — Compute means and standard deviations

**bmi:**
- mean = (24 + 26 + 28 + 30 + 32) / 5 = 140 / 5 = **28.0**
- variance (ddof=1) = [(24−28)² + (26−28)² + (28−28)² + (30−28)² + (32−28)²] / 4
  = [16 + 4 + 0 + 4 + 16] / 4 = 40 / 4 = **10**
- sd = √10 = **3.162278**

**sbp_mmhg:**
- mean = (118 + 126 + 122 + 130 + 134) / 5 = 630 / 5 = **126.0**
- variance (ddof=1) = [(118−126)² + (126−126)² + (122−126)² + (130−126)² + (134−126)²] / 4
  = [64 + 0 + 16 + 16 + 64] / 4 = 160 / 4 = **40**
- sd = √40 = **6.324555**

## Step 2 — Standardise (z-scores)

z = (x − mean) / sd

**z(bmi):**
- (24 − 28) / √10 = −4 / 3.16228 = **−1.26491**
- (26 − 28) / √10 = −2 / 3.16228 = **−0.63246**
- (28 − 28) / √10 = 0 / 3.16228 = **0.00000**
- (30 − 28) / √10 = +2 / 3.16228 = **+0.63246**
- (32 − 28) / √10 = +4 / 3.16228 = **+1.26491**

**z(sbp):**
- (118 − 126) / √40 = −8 / 6.32456 = **−1.26491**
- (126 − 126) / √40 = 0 / 6.32456 = **0.00000**
- (122 − 126) / √40 = −4 / 6.32456 = **−0.63246**
- (130 − 126) / √40 = +4 / 6.32456 = **+0.63246**
- (134 − 126) / √40 = +8 / 6.32456 = **+1.26491**

## Step 3 — Compute the covariance matrix S of the standardised columns

S = (Z^T Z) / (n − 1) where Z is the 5×2 matrix of z-scores.

Z^T Z:
- (1,1): Σ z_bmi² = 1.26491² + 0.63246² + 0² + 0.63246² + 1.26491²
  = 1.6 + 0.4 + 0 + 0.4 + 1.6 = **4.0**
- (2,2): Σ z_sbp² = 1.26491² + 0² + 0.63246² + 0.63246² + 1.26491²
  = 1.6 + 0 + 0.4 + 0.4 + 1.6 = **4.0**
- (1,2) = (2,1): Σ z_bmi × z_sbp
  = (−1.26491)(−1.26491) + (−0.63246)(0) + (0)(−0.63246) + (0.63246)(0.63246) + (1.26491)(1.26491)
  = 1.6 + 0 + 0 + 0.4 + 1.6 = **3.6**

S = Z^T Z / (5 − 1) = Z^T Z / 4

**S = [[4.0/4, 3.6/4], [3.6/4, 4.0/4]] = [[1.0, 0.9], [0.9, 1.0]]**

This is exactly the **correlation matrix**, because the columns have been standardised to unit variance. The covariance matrix of standardised data equals the correlation matrix — this is always true when each column has mean 0 and sd 1.

## Step 4 — Compute eigenvalues

det(S − λI) = 0

| 1−λ  0.9 |
| 0.9  1−λ | = 0

(1 − λ)² − 0.81 = 0
1 − 2λ + λ² − 0.81 = 0
λ² − 2λ + 0.19 = 0

Using the quadratic formula:
λ = (2 ± √(4 − 0.76)) / 2 = (2 ± √3.24) / 2 = (2 ± 1.8) / 2

**λ₁ = (2 + 1.8) / 2 = 1.9**
**λ₂ = (2 − 1.8) / 2 = 0.1**

## Step 5 — Verify: λ₁ + λ₂ = 1.9 + 0.1 = 2.0

This equals the number of columns (p = 2). **Why:** Each standardised column has variance 1, so the total variance is p = 2. PCA decomposes this total variance into eigenvalues, so they must sum to p. In general, the eigenvalues of the covariance matrix sum to the trace (sum of diagonal entries), which for a correlation matrix is p.

## Step 6 — Eigenvalues are non-negative

Both λ₁ = 1.9 > 0 and λ₂ = 0.1 > 0. ✓

The covariance matrix is positive semi-definite, so all eigenvalues are ≥ 0.

## Step 7 — Compute eigenvectors

**For λ₁ = 1.9:**
(S − 1.9I)w = 0
[−0.9  0.9] [w₁]   [0]
[ 0.9 −0.9] [w₂] = [0]

−0.9w₁ + 0.9w₂ = 0 → w₁ = w₂

Normalised: w₁ = **(1/√2, 1/√2) = (0.707107, 0.707107)**

**For λ₂ = 0.1:**
(S − 0.1I)w = 0
[0.9  0.9] [w₁]   [0]
[0.9  0.9] [w₂] = [0]

0.9w₁ + 0.9w₂ = 0 → w₁ = −w₂

Normalised: w₂ = **(−1/√2, 1/√2) = (−0.707107, 0.707107)**

(Sign convention: signs may be flipped; both w and −w are valid eigenvectors.)

## Step 8 — Verify perpendicularity

w₁ · w₂ = (0.707107)(−0.707107) + (0.707107)(0.707107) = −0.5 + 0.5 = **0**

The eigenvectors are perpendicular. **Why this had to be true:** S is a real symmetric matrix. The spectral theorem guarantees that eigenvectors corresponding to distinct eigenvalues of a real symmetric matrix are orthogonal.

## Step 9 — Project: compute PC scores

PC₁ score = z_bmi × 0.707107 + z_sbp × 0.707107
PC₂ score = z_bmi × (−0.707107) + z_sbp × 0.707107

| Patient | z_bmi | z_sbp | PC1 | PC2 |
|---------|-------|-------|-----|-----|
| 1 | −1.26491 | −1.26491 | −1.26491×0.70711 + (−1.26491)×0.70711 = **−1.78885** | (−1.26491)×(−0.70711) + (−1.26491)×0.70711 = **0.00000** |
| 2 | −0.63246 | 0.00000 | −0.63246×0.70711 + 0×0.70711 = **−0.44721** | (−0.63246)×(−0.70711) + 0×0.70711 = **+0.44721** |
| 3 | 0.00000 | −0.63246 | 0×0.70711 + (−0.63246)×0.70711 = **−0.44721** | 0×(−0.70711) + (−0.63246)×0.70711 = **−0.44721** |
| 4 | +0.63246 | +0.63246 | 0.63246×0.70711 + 0.63246×0.70711 = **+0.89443** | 0.63246×(−0.70711) + 0.63246×0.70711 = **0.00000** |
| 5 | +1.26491 | +1.26491 | 1.26491×0.70711 + 1.26491×0.70711 = **+1.78885** | 1.26491×(−0.70711) + 1.26491×0.70711 = **0.00000** |

**PC1 scores:** −1.78885, −0.44721, −0.44721, +0.89443, +1.78885
**PC2 scores:** 0, +0.44721, −0.44721, 0, 0

## Step 10 — Explained variance ratio

EVR₁ = λ₁ / (λ₁ + λ₂) = 1.9 / 2.0 = **0.95** (95%)
EVR₂ = λ₂ / (λ₁ + λ₂) = 0.1 / 2.0 = **0.05** (5%)

**Check:** var(PC1 scores, ddof=1) = variance of [−1.78885, −0.44721, −0.44721, +0.89443, +1.78885]
= [(−1.78885)² + (−0.44721)² + (−0.44721)² + 0.89443² + 1.78885²] / 4
= [3.2 + 0.2 + 0.2 + 0.8 + 3.2] / 4 = 7.6 / 4 = **1.9** = λ₁ ✓

var(PC2 scores, ddof=1) = [0² + 0.44721² + (−0.44721)² + 0² + 0²] / 4
= [0 + 0.2 + 0.2 + 0 + 0] / 4 = 0.4 / 4 = **0.1** = λ₂ ✓

---

## Two required statements

1. **λ₁ + λ₂ = 2 = p (the number of columns).** The eigenvalues of the covariance matrix sum to its trace (sum of diagonal entries). For the covariance of standardised data, the diagonal is all 1s, so the trace — and therefore the sum of eigenvalues — equals the number of columns. PCA partitions the total variance among its components, and there is exactly p units of variance to distribute.

2. **The standardised covariance matrix [[1, 0.9], [0.9, 1]] is exactly the correlation matrix.** The covariance matrix of standardised data always equals the correlation matrix: standardising divides by sd, which turns Cov(X,Y)/(sd_X × sd_Y) = r(X,Y) into the off-diagonal entries, and the diagonal becomes 1. Had we skipped step 2 (standardisation), the covariance matrix would have been [[10, 18], [18, 40]] (the raw sample covariances), and PC1 would have been dominated by sbp because its variance (40) is four times bmi's (10). The analysis would have answered a question about measurement units rather than about the patients.

---

## Verification with edalib.pca_fit() and sklearn

```python
import numpy as np
import pandas as pd
import edalib

pca5 = pd.read_csv("data/pca_five.csv")
X = pca5[["bmi", "sbp_mmhg"]].values

# edalib
scores, comp, evr, centre, scale = edalib.pca_fit(X, standardise=True)
print("edalib EVR:", np.round(evr, 4))       # [0.95, 0.05]
print("edalib PC1:", np.round(scores[:, 0], 5))
print("edalib loadings:", np.round(comp, 6))

# sklearn
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
Z = StandardScaler().fit_transform(X)
pca = PCA().fit(Z)
sk_scores = pca.transform(Z)
print("sklearn EVR:", np.round(pca.explained_variance_ratio_, 4))  # [0.95, 0.05]
print("sklearn PC1:", np.round(sk_scores[:, 0], 5))

# All three agree (up to sign flips on each axis)
```

All three methods produce EVR = [0.95, 0.05] exactly, confirming the hand derivation. The signs of eigenvectors may differ between implementations (w and −w are the same axis), but the variance ratios and the absolute loadings match.
