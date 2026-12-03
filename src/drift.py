"""Population Stability Index: how far a feature's distribution moved.

< 0.1 stable · 0.1-0.25 worth a look · > 0.25 real shift. Bins come from the
reference (expected) sample; categories are compared level by level.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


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
        ep, ap = e.astype(str).value_counts(normalize=True), a.astype(str).value_counts(normalize=True)
        ep, ap = ep.align(ap, fill_value=0)
    ep, ap = ep.clip(lower=1e-4), ap.clip(lower=1e-4)
    return float(((ap - ep) * np.log(ap / ep)).sum())
