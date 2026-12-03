"""Raw files -> labelled table. One command:  python -m src.dataset

raw sales (2024 + 2025 Queens) -> eligible sales -> PLUTO 24v2 join -> labels
-> reference-count check -> scope step (drop shared lots and non-house classes)
-> features (src.features.build_features) -> data/processed/labelled.csv

Label (course rule): 1 if the sale price is above the median of at least
MIN_COMPS eligible sales in the same PLUTO ZIP code in the WINDOW_DAYS before
the sale date (same-day and later sales never count); otherwise 0.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.drift import psi
from src.features import FEATURES, PLUTO_COLUMNS, build_features, in_scope

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "labelled.csv"
COUNTS = ROOT / "experiments" / "dataset_counts.json"

MIN_PRICE = 10_000
WINDOW_DAYS = 365
MIN_COMPS = 20
SPLIT_DATE = "2025-07-01"
HOUSES = ["01 ONE FAMILY DWELLINGS", "02 TWO FAMILY DWELLINGS", "03 THREE FAMILY DWELLINGS"]
REFERENCE = {"eligible_2025": 7908, "labelled_2025": 7894,
             "development_rows": 3750, "development_share": 0.541,
             "holdout_rows": 4144, "holdout_share": 0.531}


def load_sales() -> pd.DataFrame:
    frames = []
    for year in (2024, 2025):
        df = pd.read_excel(RAW / f"{year}_queens.xlsx", header=6)
        df.columns = [" ".join(str(c).split()).lower().replace(" ", "_") for c in df.columns]
        frames.append(df.dropna(subset=["sale_date"]))
    s = pd.concat(frames, ignore_index=True)
    s["category"] = s["building_class_category"].str.strip()
    s["bbl"] = (4_000_000_000 + s["block"] * 10_000 + s["lot"]).astype("int64")
    return s


def load_pluto() -> pd.DataFrame:
    p = pd.read_csv(RAW / "pluto_24v2" / "pluto_24v2.csv", usecols=PLUTO_COLUMNS, low_memory=False)
    p["bbl"] = p["bbl"].astype("int64")
    return p


def eligible(df: pd.DataFrame) -> pd.Series:
    """>= $10,000, a 1-3 family category, and joined to PLUTO (bldgclass present)."""
    return (df["sale_price"] >= MIN_PRICE) & df["category"].isin(HOUSES) & df["bldgclass"].notna()


def label_sales(df: pd.DataFrame, min_comps: int = MIN_COMPS, window: int = WINDOW_DAYS) -> pd.Series:
    """Label per row (NaN when fewer than min_comps comparison sales)."""
    out = pd.Series(np.nan, index=df.index)
    for _, g in df.groupby("zipcode"):
        g = g.sort_values("sale_date", kind="stable")
        dates, prices = g["sale_date"].to_numpy(), g["sale_price"].to_numpy()
        lo = np.searchsorted(dates, dates - np.timedelta64(window, "D"), side="left")
        hi = np.searchsorted(dates, dates, side="left")  # strictly before the sale date
        for idx, a, b, price in zip(g.index, lo, hi, prices):
            if b - a >= min_comps:
                out[idx] = float(price > np.median(prices[a:b]))
    return out


def build() -> tuple[pd.DataFrame, dict]:
    sales = load_sales().merge(load_pluto(), on="bbl", how="left")
    houses = sales[eligible(sales)].copy()
    houses["label"] = label_sales(houses)
    h25 = houses[houses.sale_date.dt.year == 2025]
    lab = h25.dropna(subset=["label"])
    dev, hold = lab[lab.sale_date < SPLIT_DATE], lab[lab.sale_date >= SPLIT_DATE]
    counts = {"reference_check": {
        "eligible_2025": int(len(h25)), "labelled_2025": int(len(lab)),
        "development_rows": int(len(dev)), "development_share": round(float(dev.label.mean()), 3),
        "holdout_rows": int(len(hold)), "holdout_share": round(float(hold.label.mean()), 3)}}

    scope = lab.apply(lambda r: in_scope(r)[1], axis=1)
    dropped = scope[scope != ""].str.split(":").str[0].str.split(" \\(").str[0]
    table = lab[scope == ""].copy()
    feats = pd.DataFrame([build_features(r, r["sale_date"]) for r in table.to_dict("records")],
                         index=table.index, columns=FEATURES)
    table = pd.concat([table[["bbl", "address", "sale_date", "sale_price", "label"]], feats], axis=1)
    table["label"] = table["label"].astype(int)
    table["split"] = np.where(table.sale_date < SPLIT_DATE, "development", "holdout")
    counts["scope_step"] = {
        "dropped": {k: int(v) for k, v in dropped.value_counts().items()},
        "dropped_by_split": {k: int(v) for k, v in lab[scope != ""].sale_date.lt(SPLIT_DATE)
                             .map({True: "development", False: "holdout"}).value_counts().items()}}
    counts["final_table"] = {
        sp: {"rows": int((table.split == sp).sum()),
             "share_of_1s": round(float(table.loc[table.split == sp, "label"].mean()), 3)}
        for sp in ("development", "holdout")}
    dev_f, hold_f = table[table.split == "development"], table[table.split == "holdout"]
    counts["psi_development_to_holdout"] = {
        c: round(psi(dev_f[c], hold_f[c]), 3) for c in ["bldgarea", "lotarea", "age", "zipcode", "bldgclass"]}
    return table.sort_values("sale_date").reset_index(drop=True), counts


def check_reference(counts: dict) -> list[str]:
    got = counts["reference_check"]
    return [f"{k}: expected {v}, got {got[k]}" for k, v in REFERENCE.items() if got[k] != v]


def main() -> None:
    table, counts = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT, index=False)
    COUNTS.parent.mkdir(parents=True, exist_ok=True)
    COUNTS.write_text(json.dumps(counts, indent=2), encoding="utf-8")
    print(json.dumps(counts, indent=2))
    problems = check_reference(counts)
    print("REFERENCE COUNTS:", "all match" if not problems else problems)
    print(f"Wrote {len(table)} rows to {OUT.relative_to(ROOT)}")
    if problems:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
