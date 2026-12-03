# Data

Raw files go in `data/raw/` and are never committed.

| File | Source | Put it at |
|---|---|---|
| PLUTO 24v2 (CSV) | NYC Planning, BYTES of the BIG APPLE archive, version 24v2 | `data/raw/pluto_24v2.csv` |
| 2025 sales workbook (course file) | Course site | `data/raw/sales_2025.xlsx` |

Check them with:

```powershell
python tools/verify_data.py --pluto data/raw/pluto_24v2.csv --sales data/raw/sales_2025.xlsx
```

The script prints the column check, the share of 1s overall and per split,
and the outlier counts that `A3.md` quotes. Paste its output into
`stages/02_research/output/data-check.txt`.
