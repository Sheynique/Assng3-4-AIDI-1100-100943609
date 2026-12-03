"""Drift measure (PSI), column guessing, and the PLUTO checks."""
import numpy as np
import pandas as pd

import verify_data as vd


def test_psi_is_near_zero_for_the_same_distribution():
    rng = np.random.default_rng(0)
    x = pd.Series(rng.normal(size=5000))
    assert vd.psi(x, x.sample(frac=1, random_state=1)) < 0.01


def test_psi_flags_a_big_shift():
    rng = np.random.default_rng(0)
    before = pd.Series(rng.normal(0, 1, 5000))
    after = pd.Series(rng.normal(2, 1, 5000))
    assert vd.psi(before, after) > 0.25


def test_psi_works_on_categories_with_a_new_value():
    before = pd.Series(["A1"] * 50 + ["B1"] * 50)
    after = pd.Series(["A1"] * 50 + ["C0"] * 50)
    assert vd.psi(before, after) > 0.25


def test_psi_is_nan_when_one_side_is_empty():
    assert np.isnan(vd.psi(pd.Series([1.0, 2.0]), pd.Series([], dtype=float)))


def test_find_matches_workbook_spellings():
    cols = ["BOROUGH", "SALE DATE", "SALE PRICE"]
    assert vd.find(cols, None, ["saledate", "date"]) == "SALE DATE"
    assert vd.find(cols, None, ["saleprice", "price"]) == "SALE PRICE"
    assert vd.find(cols, None, ["label"]) is None


def test_find_prefers_the_column_the_user_named():
    assert vd.find(["a", "b"], "b", ["a"]) == "b"


def test_check_pluto_reports_missing_columns_and_unknown_years(tmp_path, capsys):
    path = tmp_path / "pluto.csv"
    pd.DataFrame({"BBL": [1, 2, 3, 4], "YearBuilt": [0, 1920, 0, 1950],
                  "LotArea": [100, 0, 2_000_000, 300], "Version": "24v2"}).to_csv(path, index=False)
    vd.check_pluto(str(path))
    out = capsys.readouterr().out
    assert "PLUTO_COLUMNS: bbl, yearbuilt, lotarea, version" in out
    assert "'zipcode'" in out  # listed as missing
    assert "PLUTO yearbuilt rule count: 2 (50.00%)" in out
    assert "PLUTO version values: ['24v2']" in out
