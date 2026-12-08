# Week 6 — Integration Checkpoint

## What to run, in what order

```bash
pip install -r requirements.txt
python partA_process.py          # reads raw data/, audits, writes clean/
python partB_charts.py           # reads clean/, writes partB_1.png partB_2.png partB_3.png
python partC_figure.py           # reads clean/, writes partC_figure.png
```

## What it writes

- `clean/district_grid.csv` — 24 rows, one per district, all columns numeric where they should be
- `clean/grid_daily.csv` — daily returns with parsed dates, sentinel codes marked NaN, energy column derived from meter diffs
- `clean/generation_mix.csv` — parts only (summary/total rows removed), 144 rows
- `partA_audit.txt` — printed audit of all three raw files plus the GeoJSON join
- `partB_1.png` .. `partB_3.png` — three charts, three different question types
- `partC_figure.png` — the board figure: where is supply least reliable?
- `partC_note.md` — half-page note with parameters, message, and counterfactual

All data is synthetic, generated for CDB601220.
