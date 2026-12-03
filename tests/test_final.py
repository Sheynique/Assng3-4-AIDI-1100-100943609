"""Explanations add up, and the saved A5 hand-off reproduces its own example."""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from src import final
from src.features import FEATURES, build_features
from src.model import make_model, to_frame
from tests.test_train import fake_dev

ROOT = Path(__file__).resolve().parents[1]


def test_contributions_add_up_to_the_models_log_odds():
    df = fake_dev()
    est = make_model({"model": "logreg", "features": "all", "seed": 0}).fit(to_frame(df), df["label"])
    X = to_frame(df.iloc[:5])
    contrib, base = final.explain_linear(est, X, background=to_frame(df))
    assert list(contrib.columns) == FEATURES
    logit = np.log(est.predict_proba(X)[:, 1] / est.predict_proba(X)[:, 0])
    np.testing.assert_allclose(contrib.sum(axis=1) + base, logit, rtol=1e-6)


@pytest.mark.skipif(not (ROOT / "artifacts" / "model.joblib").exists(), reason="run python -m src.final first")
def test_saved_model_reproduces_the_saved_example():
    meta = json.loads((ROOT / "artifacts" / "metadata.json").read_text(encoding="utf-8"))
    example = json.loads((ROOT / "artifacts" / "example.json").read_text(encoding="utf-8"))
    model = joblib.load(ROOT / "artifacts" / "model.joblib")
    feats = build_features(example["pluto_record"], example["sale_date"])
    assert meta["features"] == FEATURES == list(feats)
    for k, v in example["features"].items():
        assert (pd.isna(v) and pd.isna(feats[k])) or v == feats[k], k
    p = float(model.predict_proba(to_frame([feats]))[:, 1][0])
    assert p == pytest.approx(example["probability"], abs=1e-9)
    assert int(p >= meta["cut_off"]) == example["above_median"]
