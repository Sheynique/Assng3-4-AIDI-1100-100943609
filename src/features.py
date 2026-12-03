"""Features for one house: a PLUTO 24v2 record + a sale date -> dict.

Used by training (src/dataset.py) and by serving in A5, so both build features
the same way. Depends only on the standard library and pandas.
"""
from __future__ import annotations

import math
from collections.abc import Mapping

import pandas as pd

FEATURES = ["lotarea", "bldgarea", "age", "area_per_unit", "unitsres", "numfloors",
            "bldgclass", "zipcode", "far_used", "sale_month"]
CATEGORICAL = ["bldgclass", "zipcode"]
RAW_ONLY = ["lotarea", "bldgarea", "unitsres", "numfloors", "bldgclass", "zipcode"]
# Besides every A (one-family, except A8) and B (two-family) class:
# C0 three-family, S0-S2 one-to-three family with a store.
HOUSE_CLASSES = {"C0", "S0", "S1", "S2"}
PLUTO_COLUMNS = ["bbl", "bldgclass", "zipcode", "lotarea", "bldgarea", "yearbuilt",
                 "unitsres", "numfloors", "builtfar", "residfar"]


def _num(value) -> float:
    try:
        x = float(value)
    except (TypeError, ValueError):
        return math.nan
    return x


def _positive(value) -> float:
    """PLUTO uses 0 for 'not available' in these fields."""
    x = _num(value)
    return x if x > 0 else math.nan


def _ratio(a: float, b: float) -> float:
    return a / b if not (math.isnan(a) or math.isnan(b)) else math.nan


def in_scope(lot: Mapping) -> tuple[bool, str]:
    """Is this PLUTO lot a 1-3 family house the model covers?"""
    cls = str(lot.get("bldgclass") or "")
    if cls == "A8":
        return False, "shared lot (PLUTO class A8): many houses on one lot"
    if not (cls[:1] in ("A", "B") or cls in HOUSE_CLASSES):
        return False, f"not a 1-3 family house (PLUTO class {cls or 'missing'})"
    return True, ""


def build_features(lot: Mapping, sale_date) -> dict:
    """Features in FEATURES order for one lot sold (or to be sold) on sale_date."""
    date = pd.Timestamp(sale_date)
    bldgarea = _positive(lot.get("bldgarea"))
    yearbuilt = _positive(lot.get("yearbuilt"))
    zipcode = _num(lot.get("zipcode"))
    return {
        "lotarea": _positive(lot.get("lotarea")),
        "bldgarea": bldgarea,
        "age": date.year - yearbuilt if not math.isnan(yearbuilt) else math.nan,
        "area_per_unit": _ratio(bldgarea, _positive(lot.get("unitsres"))),
        "unitsres": _num(lot.get("unitsres")),
        "numfloors": _num(lot.get("numfloors")),
        "bldgclass": str(lot.get("bldgclass") or "missing"),
        "zipcode": str(int(zipcode)) if not math.isnan(zipcode) else "missing",
        "far_used": _ratio(_positive(lot.get("builtfar")), _positive(lot.get("residfar"))),
        "sale_month": date.month,
    }
