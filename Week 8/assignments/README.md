# Week 8 — The wide file: preprocessing, EDA and dimensionality reduction

CDB601220 · SU92-BSAIM-S23-011

## What to run, in order

```bash
cd "Week 8/assignments"
pip install -r requirements.txt
python partA_process.py       # Audit + clean → clean/
python partB_stats.py         # Statistics table + missingness + imputation
python partC_figures.py       # Four EDA figures → partC_1..4.png
python partD_pca.py           # PCA: scale sensitivity, scree, loadings, scores
python partE_reduce.py        # Selection vs extraction, data leakage
```

## What each script writes

| Script | Outputs |
|--------|---------|
| `partA_process.py` | `clean/screening_panel.csv`, `clean/lab_batches.csv`, `clean/district_health.csv`, printed audit |
| `partB_stats.py` | `partB_stats.csv`, `partB_imputation.md` |
| `partC_figures.py` | `partC_1.png` (distribution), `partC_2.png` (reversal), `partC_3.png` (heatmap), `partC_4.png` (map) |
| `partD_pca.py` | `partD_scree.png`, `partD_scores.png`, `partD_loadings.md` |
| `partE_reduce.py` | printed comparison tables |

## Written deliverables

- `partA_decisions.md` — decision table (20 defects across 3 files)
- `partB_imputation.md` — imputation strategy and cost
- `partD_pca_byhand.md` — 10-step PCA derivation on pca_five.csv
- `partD_loadings.md` — PC1–PC4 loading table with component names
- `partE_note.md` — after column, selection vs extraction, data leakage, honest paragraph

## Random seeds

- `partE_reduce.py`: `random_state=42` for StratifiedKFold; `seeds=range(10)` for `honest_vs_leaked()`
- All figures: deterministic (no random element in plotting)
