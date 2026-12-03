"""build_features: one PLUTO record + a sale date -> the model's features."""
import math

import pandas as pd
import pytest

from src.features import FEATURES, build_features, in_scope

# The A3 example house: 47-14 211 Street, Bayside (PLUTO 24v2, BBL 4073270033).
BAYSIDE = {"bbl": 4073270033, "bldgclass": "A1", "zipcode": 11361.0, "lotarea": 3248.0,
           "bldgarea": 1400.0, "yearbuilt": 1940.0, "unitsres": 1.0, "numfloors": 2.5,
           "builtfar": 0.43, "residfar": 0.5}


def test_features_for_the_example_house():
    f = build_features(BAYSIDE, "2025-09-15")
    assert f["lotarea"] == 3248.0
    assert f["bldgarea"] == 1400.0
    assert f["age"] == 85
    assert f["area_per_unit"] == 1400.0
    assert f["unitsres"] == 1.0
    assert f["numfloors"] == 2.5
    assert f["bldgclass"] == "A1"
    assert f["zipcode"] == "11361"
    assert f["far_used"] == pytest.approx(0.86)
    assert f["sale_month"] == 9


def test_returns_exactly_the_feature_list_in_order():
    assert list(build_features(BAYSIDE, "2025-01-02")) == FEATURES


def test_accepts_a_pandas_row_and_a_timestamp():
    f = build_features(pd.Series(BAYSIDE), pd.Timestamp("2025-03-01"))
    assert f["age"] == 85 and f["sale_month"] == 3


@pytest.mark.parametrize("field,value,feature", [
    ("yearbuilt", 0, "age"),            # PLUTO: 0 = unknown year
    ("bldgarea", 0, "bldgarea"),        # PLUTO: 0 = not available
    ("bldgarea", 0, "area_per_unit"),
    ("unitsres", 0, "area_per_unit"),
    ("residfar", 0, "far_used"),
])
def test_zero_codes_become_missing(field, value, feature):
    f = build_features({**BAYSIDE, field: value}, "2025-09-15")
    assert math.isnan(f[feature])


@pytest.mark.parametrize("bldgclass", ["A1", "A5", "B3", "C0", "S1"])
def test_in_scope_accepts_one_to_three_family_houses(bldgclass):
    assert in_scope({**BAYSIDE, "bldgclass": bldgclass}) == (True, "")


@pytest.mark.parametrize("bldgclass,reason", [
    ("A8", "shared lot"),        # Breezy Point: many houses on one lot
    ("V0", "not a 1-3 family house"),   # vacant land
    ("C3", "not a 1-3 family house"),   # four-family walk-up
    ("R4", "not a 1-3 family house"),
    ("D4", "not a 1-3 family house"),
])
def test_in_scope_rejects_other_lots(bldgclass, reason):
    ok, why = in_scope({**BAYSIDE, "bldgclass": bldgclass})
    assert not ok and reason in why
