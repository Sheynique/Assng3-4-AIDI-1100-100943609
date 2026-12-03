"""Profile the Queens 2024/2025 sales against PLUTO 24v2.

    python tools/profile_queens.py

Reads data/raw/2024_queens.xlsx, data/raw/2025_queens.xlsx and
data/raw/pluto_24v2/pluto_24v2.csv. Prints the numbers A3.md quotes.

The label uses the glossary definitions confirmed 2026-12-03 (see GLOSSARY.md):
  eligible sale     = sale price > $10,000 and the BBL joins to PLUTO 24v2
  in-scope house    = eligible 1-3 family sale whose PLUTO lot is not class A8
                      (one lot shared by many houses, e.g. Breezy Point); exact
                      duplicates (same lot, date, address, price) are removed
  comparison sales  = eligible sales in the same NEIGHBORHOOD and BUILDING CLASS
                      CATEGORY in the WINDOW days *before* the sale date (2024 included)
  label             = 1 if price > median of comparison sales (needs >= MIN_COMPS)
The confirmed window is 365 days; 90 and 180 are printed only for comparison.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
WINDOWS = [90, 180, 365]
MIN_COMPS = 5
HOUSES = ["01 ONE FAMILY DWELLINGS", "02 TWO FAMILY DWELLINGS", "03 THREE FAMILY DWELLINGS"]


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
    cols = ["bbl", "borough", "address", "zipcode", "bldgclass", "lotarea", "bldgarea",
            "unitsres", "unitstotal", "numfloors", "yearbuilt", "builtfar", "residfar", "version"]
    p = pd.read_csv(RAW / "pluto_24v2" / "pluto_24v2.csv", usecols=cols, low_memory=False)
    p["bbl"] = p["bbl"].astype("int64")
    return p


def high_corr_pairs(df: pd.DataFrame, limit: float) -> list[tuple[str, str, float]]:
    """Pairs of columns whose absolute correlation is above `limit`."""
    c = df.corr()
    cols = list(c.columns)
    return [(a, b, round(float(c.loc[a, b]), 2))
            for i, a in enumerate(cols) for b in cols[i + 1:] if abs(c.loc[a, b]) > limit]


def vif(df: pd.DataFrame) -> pd.Series:
    """Variance inflation factor per column (diagonal of the inverse correlation matrix)."""
    c = df.dropna().corr().to_numpy()
    return pd.Series(np.diag(np.linalg.pinv(c)), index=df.columns)


def add_label(df: pd.DataFrame, window: int) -> pd.Series:
    """Median of prior eligible sales in the same neighbourhood + category, per sale."""
    out = pd.Series(np.nan, index=df.index)
    for _, g in df.groupby(["neighborhood", "category"]):
        g = g.sort_values("sale_date")
        dates, prices = g["sale_date"].to_numpy(), g["sale_price"].to_numpy()
        for idx, d, p in zip(g.index, dates, prices):
            lo = np.searchsorted(dates, d - np.timedelta64(window, "D"), side="left")
            hi = np.searchsorted(dates, d, side="left")  # strictly before this date
            if hi - lo >= MIN_COMPS:
                out[idx] = float(p > np.median(prices[lo:hi]))
    return out


def main() -> None:
    s, p = load_sales(), load_pluto()
    print("PLUTO_COLUMNS:", ", ".join(pd.read_csv(RAW / "pluto_24v2" / "pluto_24v2.csv", nrows=0).columns))
    print("PLUTO version:", p["version"].unique().tolist(), "| rows:", len(p),
          "| Queens rows:", int((p["borough"] == "QN").sum()))
    qn = p[p["borough"] == "QN"]
    print(f"PLUTO Queens yearbuilt=0: {(qn.yearbuilt == 0).sum()} ({(qn.yearbuilt == 0).mean():.1%})"
          f" | lotarea=0: {(qn.lotarea == 0).sum()} | lotarea>1M sqft: {(qn.lotarea > 1e6).sum()}"
          f" | lotarea skew: {qn.lotarea.skew():.1f}")

    print("\nSales rows per year:", s.groupby(s.sale_date.dt.year).size().to_dict())
    s25 = s[s.sale_date.dt.year == 2025]
    nominal = s25.sale_price <= 10_000
    print(f"2025 sales <= $10,000: {nominal.sum()} of {len(s25)} ({nominal.mean():.1%})")

    s["in_pluto"] = s["bbl"].isin(set(p["bbl"]))
    s["eligible"] = (s.sale_price > 10_000) & s.in_pluto
    e25 = s[(s.sale_date.dt.year == 2025) & (s.sale_price > 10_000)]
    print(f"2025 real-price sales: {len(e25)} | BBL found in PLUTO 24v2: {e25.in_pluto.mean():.1%}")

    print("\n2025 real-price sales by category (top 12) and PLUTO match:")
    t = e25.groupby("category").agg(n=("bbl", "size"), median_price=("sale_price", "median"),
                                   pluto_match=("in_pluto", "mean"),
                                   gross_sqft_zero=("gross_square_feet", lambda x: (x.fillna(0) == 0).mean()))
    print(t.sort_values("n", ascending=False).head(12).round(2).to_string())
    houses = e25[e25.category.isin(HOUSES)]
    condo_coop = e25[e25.category.str.contains("CONDO|COOP")]
    print(f"\n1-3 family: {len(houses)} ({len(houses) / len(e25):.1%}) | condo/coop units: "
          f"{len(condo_coop)} ({len(condo_coop) / len(e25):.1%})")
    print(f"1-3 family PLUTO match: {houses.in_pluto.mean():.1%} | condo/coop match: {condo_coop.in_pluto.mean():.1%}")
    print("Top neighbourhoods for 1-3 family:", houses.neighborhood.value_counts().head(8).to_dict())

    el = s[s.eligible].copy()
    h = el[el.category.isin(HOUSES)].merge(p[["bbl", "bldgclass"]], on="bbl", how="left")
    h25_all = h[h.sale_date.dt.year == 2025]
    a8 = h25_all[h25_all.bldgclass == "A8"]
    print(f"\n1-3 family eligible 2025: {len(h25_all)} | on shared A8 lots: {len(a8)} "
          f"{a8.neighborhood.unique().tolist()} | exact duplicates: "
          f"{h25_all.duplicated(['bbl', 'sale_date', 'address', 'sale_price']).sum()}")
    h = h[(h.bldgclass != "A8") & ~h.duplicated(["bbl", "sale_date", "address", "sale_price"])].copy()
    h25 = h[h.sale_date.dt.year == 2025]
    rep = h25.bbl.value_counts()
    print(f"In-scope houses 2025: {len(h25)} | development (Jan-Jun): {(h25.sale_date < '2025-07-01').sum()}"
          f" | holdout (Jul-Dec): {(h25.sale_date >= '2025-07-01').sum()}")
    print(f"Houses sold >1 time: {(rep > 1).sum()} ({rep[rep > 1].sum()} rows) | "
          f"same lot + same date left: {h25.duplicated(['bbl', 'sale_date']).sum()}")

    print("\nLabel (confirmed window: 365 days), in-scope houses, comparison = same neighbourhood + category, prior N days:")
    for w in WINDOWS:
        h[f"label_{w}"] = add_label(h, w)
        x = h[h.sale_date.dt.year == 2025]
        lab = x[f"label_{w}"]
        dev = x[x.sale_date < "2025-07-01"][f"label_{w}"]
        hold = x[x.sale_date >= "2025-07-01"][f"label_{w}"]
        print(f"  {w:>3} days: labelled {lab.notna().mean():.1%} of rows | share of 1s {lab.mean():.3f}"
              f" | development {dev.mean():.3f} (n={dev.notna().sum()}) | holdout {hold.mean():.3f} (n={hold.notna().sum()})")
    x = h[h.sale_date.dt.year == 2025]
    print("  365-day share of 1s by month:",
          x.groupby(x.sale_date.dt.month)["label_365"].mean().round(3).to_dict())
    house_report(x, p)


def house_report(x: pd.DataFrame, p: pd.DataFrame) -> None:
    """PLUTO facts for in-scope 2025 house sales: outliers, skew, overlap, drift."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from verify_data import psi

    f = x.drop(columns=["bldgclass"]).merge(p, on="bbl", how="left")
    f["age"] = np.where(f.yearbuilt > 0, f.sale_date.dt.year - f.yearbuilt, np.nan)
    f["area_per_unit"] = f.bldgarea / f.unitstotal.where(f.unitstotal > 0)
    f["far_used"] = f.builtfar / f.residfar.where(f.residfar > 0)
    n = len(f)
    print(f"\nIn-scope houses, PLUTO 24v2 facts (n={n}):")
    for name, mask in [("yearbuilt=0", f.yearbuilt == 0), ("lotarea=0", f.lotarea == 0),
                       ("lotarea>1M sqft", f.lotarea > 1e6), ("bldgarea=0", f.bldgarea == 0),
                       ("unitstotal=0", f.unitstotal == 0), ("numfloors=0", f.numfloors == 0)]:
        print(f"  {name}: {int(mask.sum())} ({mask.mean():.2%})")
    print(f"  lotarea median {f.lotarea.median():.0f}, 99th pct {f.lotarea.quantile(.99):.0f}, max {f.lotarea.max():.0f}"
          f" | skew {f.lotarea.skew():.1f}, skew of log1p {np.log1p(f.lotarea).skew():.1f}")
    print(f"  bldgarea skew {f.bldgarea.skew():.1f}, skew of log1p {np.log1p(f.bldgarea).skew():.1f}")
    print(f"  building classes: {f.bldgclass.nunique()} values, top {f.bldgclass.value_counts().head(6).to_dict()}")
    print(f"  ZIP codes: {f.zipcode.nunique()} | neighbourhoods: {f.neighborhood.nunique()}")
    price = f.sale_price
    print(f"  sale price median {price.median():.0f}, 99th pct {price.quantile(.99):.0f},"
          f" 99.9th pct {price.quantile(.999):.0f}, max {price.max():.0f}")

    num = f[["lotarea", "bldgarea", "unitsres", "unitstotal", "numfloors", "age",
             "area_per_unit", "far_used"]]
    print("  pairs with |r| > 0.8:", high_corr_pairs(num, 0.8) or "none")
    print("  VIF:", vif(num).round(1).to_dict())

    dev, hold = f[f.sale_date < "2025-07-01"], f[f.sale_date >= "2025-07-01"]
    print("PSI development -> holdout:")
    for col in ["lotarea", "bldgarea", "age", "unitsres", "numfloors", "bldgclass", "zipcode"]:
        e, a = dev[col], hold[col]
        if col in ("bldgclass", "zipcode"):
            e, a = e.astype(str), a.astype(str)
        print(f"  {col}: {psi(e, a):.3f}")


if __name__ == "__main__":
    main()
