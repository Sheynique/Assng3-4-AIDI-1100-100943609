"""Check the real data against the decisions in A3.md.

    python tools/verify_data.py --pluto data/raw/pluto_24v2.csv --sales data/raw/sales_2025.xlsx
    python tools/verify_data.py --pluto data/raw/pluto_24v2.csv --address "1714 72 STREET" --borough BK

Prints lines that A3.md quotes. Save the output to
stages/02_research/output/data-check.txt. Column names in the sales workbook
are guessed from common spellings; pass --label/--date/--bbl/--price if they differ.
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

PLUTO_NEEDED = [
    "borough", "block", "lot", "bbl", "address", "zipcode", "bldgclass", "landuse",
    "lotarea", "bldgarea", "resarea", "unitsres", "unitstotal", "numfloors",
    "lotfront", "lotdepth", "yearbuilt", "yearalter1", "builtfar", "residfar",
    "assesstot", "latitude", "longitude", "histdist", "landmark", "version",
]


def find(cols, wanted, guesses):
    if wanted:
        return wanted
    norm = {c.lower().replace(" ", "").replace("_", ""): c for c in cols}
    for g in guesses:
        if g in norm:
            return norm[g]
    return None


def psi(expected: pd.Series, actual: pd.Series, bins: int = 10) -> float:
    e, a = expected.dropna(), actual.dropna()
    if e.empty or a.empty:
        return float("nan")
    if pd.api.types.is_numeric_dtype(e):
        edges = np.unique(np.quantile(e, np.linspace(0, 1, bins + 1)))
        if len(edges) < 3:
            return float("nan")
        edges[0], edges[-1] = -np.inf, np.inf
        ep = pd.cut(e, edges).value_counts(normalize=True, sort=False)
        ap = pd.cut(a, edges).value_counts(normalize=True, sort=False)
    else:
        ep, ap = e.value_counts(normalize=True), a.value_counts(normalize=True)
        ep, ap = ep.align(ap, fill_value=0)
    ep, ap = ep.clip(lower=1e-4), ap.clip(lower=1e-4)
    return float(((ap - ep) * np.log(ap / ep)).sum())


def check_pluto(path: str) -> pd.DataFrame:
    pluto = pd.read_csv(path, low_memory=False)
    pluto.columns = [c.lower() for c in pluto.columns]
    print("PLUTO_COLUMNS:", ", ".join(pluto.columns))
    print("PLUTO rows:", len(pluto))
    missing = [c for c in PLUTO_NEEDED if c not in pluto.columns]
    print("PLUTO needed columns missing:", missing or "none")
    if "version" in pluto:
        print("PLUTO version values:", pluto["version"].astype(str).unique()[:5].tolist())
    for col, test in [("yearbuilt", lambda s: s == 0), ("lotarea", lambda s: s == 0),
                      ("lotarea", lambda s: s > 1_000_000), ("unitsres", lambda s: s == 0),
                      ("numfloors", lambda s: s == 0), ("bldgarea", lambda s: s == 0)]:
        if col in pluto:
            n = int(test(pluto[col]).sum())
            print(f"PLUTO {col} rule count: {n} ({n / len(pluto):.2%})")
    if "lotarea" in pluto:
        print("PLUTO lotarea quantiles:",
              pluto["lotarea"].quantile([0.01, 0.5, 0.99]).round(0).to_dict(),
              "skew:", round(float(pluto["lotarea"].skew()), 1))
    return pluto


def check_sales(path: str, pluto: pd.DataFrame | None, args) -> None:
    sales = pd.read_excel(path) if path.endswith((".xlsx", ".xls")) else pd.read_csv(path)
    print("SALES_COLUMNS:", ", ".join(map(str, sales.columns)))
    print("SALES rows:", len(sales))
    label = find(sales.columns, args.label, ["label", "target", "abovemedian", "y", "class"])
    date = find(sales.columns, args.date, ["saledate", "date"])
    bbl = find(sales.columns, args.bbl, ["bbl"])
    price = find(sales.columns, args.price, ["saleprice", "price"])
    print("Using columns -> label:", label, "| date:", date, "| bbl:", bbl, "| price:", price)
    if date:
        sales[date] = pd.to_datetime(sales[date], errors="coerce")
        print("Sale date range:", sales[date].min(), "to", sales[date].max())
        sales["split"] = np.where(sales[date] < "2025-07-01", "development", "holdout")
        print("Rows per split:", sales["split"].value_counts().to_dict())
    if label:
        print(f"Share of 1s overall: {sales[label].mean():.3f}")
        if date:
            print("Share of 1s per split:", sales.groupby("split")[label].mean().round(3).to_dict())
            print("Share of 1s per month:",
                  sales.groupby(sales[date].dt.month)[label].mean().round(3).to_dict())
    if price:
        p = pd.to_numeric(sales[price], errors="coerce")
        print("Price <= $10,000:", int((p <= 10_000).sum()),
              "| price quantiles:", p.quantile([0.01, 0.5, 0.99, 0.999]).round(0).to_dict())
    if bbl:
        counts = sales[bbl].value_counts()
        print("Lots with >1 sale:", int((counts > 1).sum()), "| rows on those lots:",
              int(counts[counts > 1].sum()))
        if date:
            print("Same lot + same date duplicates:", int(sales.duplicated([bbl, date]).sum()))
        if pluto is not None and "bbl" in pluto:
            key = pd.to_numeric(sales[bbl], errors="coerce").astype("Int64")
            have = set(pd.to_numeric(pluto["bbl"], errors="coerce").dropna().astype("int64"))
            print(f"Sales whose BBL is in PLUTO 24v2: {key.isin(have).mean():.2%}")
            if date:
                merged = sales.assign(_bbl=key).merge(
                    pluto.assign(_bbl=pd.to_numeric(pluto["bbl"], errors="coerce").astype("Int64")),
                    on="_bbl", how="inner")
                dev, hold = merged[merged["split"] == "development"], merged[merged["split"] == "holdout"]
                for col in ["lotarea", "bldgarea", "yearbuilt", "unitsres", "numfloors", "bldgclass", "zipcode"]:
                    if col in merged:
                        e, a = dev[col], hold[col]
                        if col in ("bldgclass", "zipcode"):
                            e, a = e.astype(str), a.astype(str)
                        print(f"PSI development->holdout {col}: {psi(e, a):.3f}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pluto")
    ap.add_argument("--sales")
    ap.add_argument("--address")
    ap.add_argument("--borough")
    ap.add_argument("--label")
    ap.add_argument("--date")
    ap.add_argument("--bbl")
    ap.add_argument("--price")
    args = ap.parse_args()
    pluto = check_pluto(args.pluto) if args.pluto else None
    if args.address and pluto is not None:
        hit = pluto[pluto["address"].str.upper().str.strip() == args.address.upper().strip()]
        if args.borough:
            hit = hit[hit["borough"].str.upper() == args.borough.upper()]
        print(f"Address matches: {len(hit)}")
        print(hit[[c for c in PLUTO_NEEDED if c in hit]].head().to_string())
    if args.sales:
        check_sales(args.sales, pluto, args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
