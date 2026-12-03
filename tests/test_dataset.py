"""The course label rule: above the median of >= MIN_COMPS earlier sales in the same ZIP."""
import numpy as np
import pandas as pd

from src.dataset import eligible, label_sales


def sales(rows):
    """rows: (zipcode, 'YYYY-MM-DD', price)."""
    df = pd.DataFrame(rows, columns=["zipcode", "sale_date", "sale_price"])
    df["sale_date"] = pd.to_datetime(df["sale_date"])
    return df


def prior(n, zipcode="11361", start="2025-01-01", price=100):
    """n earlier sales at prices price, price+1, ... (median = price + (n-1)/2)."""
    days = pd.date_range(start, periods=n, freq="D")
    return [(zipcode, d.strftime("%Y-%m-%d"), price + i) for i, d in enumerate(days)]


def test_above_the_median_of_twenty_earlier_sales_is_1():
    df = sales(prior(20) + [("11361", "2025-03-01", 200)])
    assert label_sales(df, min_comps=20).iloc[-1] == 1.0


def test_at_the_median_is_0():
    df = sales(prior(21) + [("11361", "2025-03-01", 110)])  # median of 100..120 = 110
    assert label_sales(df, min_comps=20).iloc[-1] == 0.0


def test_nineteen_comparisons_is_not_enough():
    df = sales(prior(19) + [("11361", "2025-03-01", 200)])
    assert np.isnan(label_sales(df, min_comps=20).iloc[-1])


def test_same_day_and_later_sales_do_not_count():
    rows = prior(20) + [("11361", "2025-03-01", 105)] + [("11361", "2025-03-01", 9_000_000)] * 5
    rows += [("11361", "2025-04-01", 1)] * 5
    assert label_sales(sales(rows), min_comps=20).iloc[20] == 0.0  # 105 <= median 109.5


def test_other_zips_do_not_count():
    df = sales(prior(20, zipcode="11354") + [("11361", "2025-03-01", 200)])
    assert np.isnan(label_sales(df, min_comps=20).iloc[-1])


def test_sales_older_than_365_days_do_not_count():
    df = sales(prior(20, start="2024-01-01") + [("11361", "2025-06-01", 200)])
    assert np.isnan(label_sales(df, min_comps=20).iloc[-1])


def test_eligible_keeps_houses_from_10000_dollars_that_join_to_pluto():
    df = pd.DataFrame({
        "sale_price": [10_000, 9_999, 500_000, 500_000],
        "category": ["01 ONE FAMILY DWELLINGS", "01 ONE FAMILY DWELLINGS",
                     "10 COOPS - ELEVATOR APARTMENTS", "02 TWO FAMILY DWELLINGS"],
        "bldgclass": ["A1", "A1", "D4", None],  # None = no PLUTO match
    })
    assert eligible(df).tolist() == [True, False, False, False]
