# Week 7 — The Dashboard

## Setup

```bash
cd week7/assignments
pip install -r requirements.txt
```

## Run order

1. **partA_process.py** — audits the four raw CSVs, prints the audit log, writes cleaned files to `clean/`.
2. **partB_charts.py** — produces four static charts (`partB_1.png` .. `partB_4.png`).
3. **partC_interactive.py** — produces the interactive view (`partC_interactive.html` if Plotly installed) and `partC_default.png`.
4. **partD_screen.py** — produces the one-screen dashboard (`partD_screen.png`).

```bash
python partA_process.py
python partB_charts.py
python partC_interactive.py
python partD_screen.py
```

## Outputs

| File | What |
|---|---|
| `clean/` | Cleaned CSVs written by partA_process.py |
| `partA_decisions.md` | Decisions table (14 defects across 4 files) |
| `partB_1.png` .. `partB_4.png` | Four static charts (trend, composition, map, comparison) |
| `partC_interactive.html` | Interactive Plotly chart (or matplotlib fallback) |
| `partC_default.png` | Static screenshot of default state |
| `partC_contract.md` | Interaction contract |
| `partD_screen.png` | Dashboard (6 panels, 300 dpi) |
| `partE_note.md` | Half-page note with counterfactual |

All charts exported at 300 dpi. Raw data files in `data/` are unmodified.
