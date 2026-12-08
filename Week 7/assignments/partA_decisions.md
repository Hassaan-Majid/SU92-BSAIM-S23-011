# Task A — Decisions Table

| What | How detected | Rule applied | Rows affected |
|---|---|---|---|
| District code 'd13' lowercase | str.match(r'^D\d{2}$') | Standardise to uppercase Dnn | 1 |
| District code 'D 20' has space | str.match(r'^D\d{2}$') | Remove internal whitespace | 1 |
| D00 (Qilabad Capital Territory) not in federation GeoJSON | Left-anti-join on code vs regions.geojson | Drop: not one of the 24 districts; keeping it inflates population to 60,747,000 | 1 |
| fare_concession_pct: 4 values < 1 (0.327, 0.326, 0.361, 0.426) | Range check: all others 20–43% | Multiply by 100: they are decimal fractions, not percentages | 4 |
| boardings_annual: 3 districts (D05, D15, D23) show < 1 boarding per resident | boardings_annual / population < 1.0 while all others are 4.7–30.7 | Values are 14551, 14668, 20302 — multiply by 1000 to match the unit of the other rows | 3 |
| road_km: 2 districts have -1.0 | road_km < 0 | Replace with NaN: -1 is a sentinel code meaning 'not surveyed' | 2 |
| mode: 'brt' and 'Bus Rapid Transit' are BRT misspellings | value_counts() shows 6 labels instead of 4 | Map to canonical 4: Metro, BRT, Bus, Ferry | 3 |
| punctuality_pct: 3 routes have 999.0 | punctuality_pct > 100 — a percentage cannot exceed 100 | Replace with NaN: 999 is a sentinel code meaning 'not measured' | 3 |
| cost_recovery_pct: 2 routes have exactly 0.0 | A transit route cannot recover 0% of costs | Replace with NaN: 0.0 is a code meaning 'not reported' | 2 |
| date: 385 rows in DD/MM/YYYY instead of YYYY-MM-DD | str.match for ISO format; 230 fail month-first, 155 silently swapped | Parse all with dayfirst=True for DD/MM/YYYY rows, ISO for the rest | 385 |
| 30 exact re-submitted rows, all one mode, all one month | duplicated() on all columns except index | Keep first occurrence, drop duplicates | 30 |
| 7 rows where trips_on_time > trips_operated | trips_on_time > trips_operated — cannot have more on-time than operated | Drop: the row is internally inconsistent and cannot be repaired | 7 |
| fare_revenue.csv: 'All tickets' rows are summary totals mixed with parts | drilldown_check() shows sum_all_pct = 200.0% and parts reconcile exactly | Separate: use only part rows (Single/Daily/Monthly) for aggregation | 72 |
