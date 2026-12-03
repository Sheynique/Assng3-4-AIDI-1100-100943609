"""The DRAFT label rule: above the median of prior comparison sales."""
import numpy as np
import pandas as pd
import pytest

import profile_queens as pq


def sales(rows):
    """rows: (neighborhood, category, 'YYYY-MM-DD', price)."""
    df = pd.DataFrame(rows, columns=["neighborhood", "category", "sale_date", "sale_price"])
    df["sale_date"] = pd.to_datetime(df["sale_date"])
    return df


@pytest.fixture(autouse=True)
def three_comps(monkeypatch):
    monkeypatch.setattr(pq, "MIN_COMPS", 3)


def five_prior_sales(neighborhood="BAYSIDE", category="01 ONE FAMILY DWELLINGS"):
    # median of these five is 300
    return [(neighborhood, category, f"2025-01-0{d}", p)
            for d, p in zip(range(1, 6), [100, 200, 300, 400, 500])]


def test_label_is_1_above_the_median_of_prior_sales():
    df = sales(five_prior_sales() + [("BAYSIDE", "01 ONE FAMILY DWELLINGS", "2025-02-01", 350)])
    assert pq.add_label(df, window=90).iloc[-1] == 1.0


def test_label_is_0_at_or_below_the_median():
    df = sales(five_prior_sales() + [("BAYSIDE", "01 ONE FAMILY DWELLINGS", "2025-02-01", 300)])
    assert pq.add_label(df, window=90).iloc[-1] == 0.0


def test_sales_on_the_same_day_are_not_comparisons():
    # A huge sale on the same day must not move the median for that day.
    rows = five_prior_sales() + [
        ("BAYSIDE", "01 ONE FAMILY DWELLINGS", "2025-02-01", 350),
        ("BAYSIDE", "01 ONE FAMILY DWELLINGS", "2025-02-01", 9_000_000),
    ]
    labels = pq.add_label(sales(rows), window=90)
    assert labels.iloc[-2] == 1.0  # 350 > 300, the median of the five earlier sales


def test_later_sales_never_count():
    rows = [("BAYSIDE", "01 ONE FAMILY DWELLINGS", "2025-01-01", 350)] + [
        ("BAYSIDE", "01 ONE FAMILY DWELLINGS", f"2025-03-0{d}", 100) for d in range(1, 6)
    ]
    assert np.isnan(pq.add_label(sales(rows), window=90).iloc[0])


def test_other_neighbourhoods_and_categories_do_not_count():
    rows = (five_prior_sales("FLUSHING-NORTH")
            + five_prior_sales("BAYSIDE", "02 TWO FAMILY DWELLINGS")
            + [("BAYSIDE", "01 ONE FAMILY DWELLINGS", "2025-02-01", 350)])
    assert np.isnan(pq.add_label(sales(rows), window=90).iloc[-1])


def test_sales_older_than_the_window_do_not_count():
    rows = five_prior_sales() + [("BAYSIDE", "01 ONE FAMILY DWELLINGS", "2025-06-01", 350)]
    assert np.isnan(pq.add_label(sales(rows), window=90).iloc[-1])


def test_high_corr_pairs_lists_only_strong_pairs():
    rng = np.random.default_rng(0)
    a = rng.normal(size=500)
    df = pd.DataFrame({"a": a, "a_twin": a * 2 + rng.normal(0, 0.01, 500),
                       "noise": rng.normal(size=500)})
    pairs = pq.high_corr_pairs(df, 0.8)
    assert [(x, y) for x, y, _ in pairs] == [("a", "a_twin")]


def test_vif_is_about_1_for_unrelated_and_large_for_overlapping_features():
    rng = np.random.default_rng(0)
    a, b = rng.normal(size=2000), rng.normal(size=2000)
    df = pd.DataFrame({"a": a, "b": b, "a_plus_b": a + b + rng.normal(0, 0.1, 2000)})
    vif = pq.vif(df)
    assert vif["a_plus_b"] > 10
    unrelated = pq.vif(df[["a", "b"]])
    assert unrelated.between(0.9, 1.1).all()


def test_too_few_comparisons_gives_no_label():
    rows = five_prior_sales()[:2] + [("BAYSIDE", "01 ONE FAMILY DWELLINGS", "2025-02-01", 350)]
    assert np.isnan(pq.add_label(sales(rows), window=90).iloc[-1])
