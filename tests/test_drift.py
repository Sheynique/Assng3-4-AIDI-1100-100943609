"""PSI for drift checks (A4 split check, A5 monitoring)."""
import numpy as np
import pandas as pd

from src.drift import psi


def test_same_distribution_is_near_zero():
    x = pd.Series(np.random.default_rng(0).normal(size=4000))
    assert psi(x, x.sample(frac=1, random_state=1)) < 0.01


def test_big_shift_is_above_the_alert_level():
    rng = np.random.default_rng(0)
    assert psi(pd.Series(rng.normal(0, 1, 4000)), pd.Series(rng.normal(2, 1, 4000))) > 0.25


def test_categories_including_a_new_level():
    assert psi(pd.Series(["11361"] * 50 + ["11434"] * 50), pd.Series(["11361"] * 50 + ["11691"] * 50)) > 0.25
