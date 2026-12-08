# Task C — Interaction Contract

## The default state

Before anyone touches it, the chart shows monthly boardings and punctuality for all four modes from April 2025 to August 2026 — Metro's boardings doubling while every mode's punctuality drifted down — so the reader sees the volume story and the quality story together.

## The controls

| Control | What it changes | What it does NOT change | Reset |
|---|---|---|---|
| **Legend toggle** (click a mode name) | Hides/shows that mode's lines in both panels | The axes, the other modes' lines, the aggregation | Click again to restore |
| **Hover / crosshair** | Shows exact values at that month for all visible modes | Nothing — read-only | Automatic on mouse-out |
| **Drag-to-zoom** (date range) | Zooms the x-axis to the selected window; both panels share the range | The y-axis auto-rescales to the visible data | Double-click resets to full range |

## The thing the control must not invite

**The drag-to-zoom lets the reader select a window ending inside the partial final period or sitting on a 14-day Ferry gap in February 2026.** Partial September 2026 is excluded from the data entirely, so the reader cannot land there. The February gap is visible as a missing data point — the line drops to the adjacent months — and the hover shows no value for the missing period. If the reader zooms to a window containing only the gap, they see an empty stretch, not a fabricated zero.

**The legend toggle invites the reader to look at one mode at a time and mentally sum.** Since this chart shows boardings (not journeys), and the same boarding cannot belong to two modes, the filtered views are exclusive — the parts sum to the whole. This is safe. However, the chart does NOT show district-level filters, because routes serve multiple districts and a district filter would double-count (overlap factor 3.096x per dashlib.overlap_factor()).
