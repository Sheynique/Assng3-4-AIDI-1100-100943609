# Data

Raw files go in `data/raw/` and are never committed.

| File | Source | Put it at |
|---|---|---|
| PLUTO 24v2 (CSV) | NYC Planning, BYTES of the BIG APPLE archive, `nyc_pluto_24v2_csv.zip` | unzip to `data/raw/pluto_24v2/pluto_24v2.csv` |
| Queens annual sales 2024 and 2025 | NYC Department of Finance (course files) | `data/raw/2024_queens.xlsx`, `data/raw/2025_queens.xlsx` |

Check them with (run from the repo root):

```powershell
python tools/verify_data.py --pluto data/raw/pluto_24v2/pluto_24v2.csv --address "47-14 211 STREET" --borough QN
python tools/profile_queens.py
```

The first checks PLUTO 24v2 (columns, version, outliers, the example address).
The second builds BBLs for the Queens sales, joins them to PLUTO, applies the
scope rules, builds the DRAFT label, and prints the share of 1s, VIF and PSI.
Their combined output is `stages/02_research/output/data-check.txt`.
