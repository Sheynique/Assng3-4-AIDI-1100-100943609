"""Experiment machinery: folds, benchmark, models, cut-off, holdout guard."""
import numpy as np
import pandas as pd
import pytest

from src import model as m
from src import train


def fake_dev(n_per_month=40, seed=0):
    """Made-up development rows, Jan-Jun 2025, label driven by bldgarea."""
    rng = np.random.default_rng(seed)
    rows = []
    for month in range(1, 7):
        for _ in range(n_per_month):
            area = rng.uniform(800, 3000)
            rows.append({
                "sale_date": pd.Timestamp(2025, month, int(rng.integers(1, 28))),
                "lotarea": rng.uniform(1500, 6000), "bldgarea": area, "age": rng.uniform(10, 120),
                "area_per_unit": area, "unitsres": 1.0, "numfloors": 2.0,
                "bldgclass": rng.choice(["A1", "A5", "B2"]), "zipcode": rng.choice(["11361", "11434"]),
                "far_used": rng.uniform(0.2, 1.2), "sale_month": month,
                "label": int(area + rng.normal(0, 300) > 1900), "split": "development"})
    return pd.DataFrame(rows)


def test_folds_expand_month_by_month_and_never_look_ahead():
    df = fake_dev()
    folds = list(train.monthly_folds(df, first_valid_month=3))
    assert [vm for vm, _, _ in folds] == [3, 4, 5, 6]
    for valid_month, tr, va in folds:
        assert df.loc[tr, "sale_date"].dt.month.max() < valid_month
        assert set(df.loc[va, "sale_date"].dt.month) == {valid_month}
        assert df.loc[tr, "sale_date"].max() < df.loc[va, "sale_date"].min()


def test_monthly_folds_refuse_holdout_rows():
    df = fake_dev()
    df.loc[0, "split"] = "holdout"
    with pytest.raises(ValueError, match="holdout"):
        list(train.monthly_folds(df))


def test_benchmark_predicts_the_group_share_with_a_fallback():
    tr = pd.DataFrame({"zipcode": ["1"] * 40 + ["2"] * 5, "bldgclass": ["A1"] * 45,
                       "label": [1] * 30 + [0] * 10 + [1] * 5})
    bench = m.GroupRateBenchmark(min_group=30).fit(tr, tr["label"])
    p = bench.predict_proba(pd.DataFrame({"zipcode": ["1", "2", "9"], "bldgclass": ["A5", "A1", "B1"]}))[:, 1]
    assert p[0] == pytest.approx(0.75)        # ZIP 1, class letter A: 30 of 40
    assert p[1] == pytest.approx(35 / 45)     # ZIP 2 has only 5 sales -> overall share
    assert p[2] == pytest.approx(35 / 45)     # unseen group -> overall share


@pytest.mark.parametrize("cfg", [
    {"model": "logreg", "features": "all", "log_transform": True},
    {"model": "logreg", "features": "all", "log_transform": False},
    {"model": "xgboost", "features": "all"},
    {"model": "xgboost", "features": "raw"},
    {"model": "catboost", "features": "all", "params": {"iterations": 100}},
])
def test_models_learn_the_signal_and_handle_missing_and_unseen_values(cfg):
    df = fake_dev()
    est = m.make_model({"seed": 0, **cfg})
    X = m.to_frame(df)
    est.fit(X, df["label"])
    new = df.iloc[:3].copy()
    new.loc[new.index[0], "bldgarea"] = np.nan
    new.loc[new.index[1], "zipcode"] = "99999"
    p = est.predict_proba(m.to_frame(new))[:, 1]
    assert np.all((p >= 0) & (p <= 1))
    from sklearn.metrics import roc_auc_score
    assert roc_auc_score(df["label"], est.predict_proba(X)[:, 1]) > 0.8


def test_raw_feature_set_leaves_out_engineered_features():
    assert set(m.feature_list("raw")) == {"lotarea", "bldgarea", "unitsres", "numfloors", "bldgclass", "zipcode"}
    assert "age" in m.feature_list("all")


def test_cut_off_is_at_least_half_and_favours_precision():
    y = np.array([0] * 50 + [1] * 50)
    p = np.r_[np.linspace(0.3, 0.6, 50), np.linspace(0.45, 0.9, 50)]
    cut = train.choose_cut_off(y, p)
    assert 0.5 <= cut <= 0.8
    precision = y[p >= cut].mean()
    assert precision >= y[p >= 0.5].mean()


def test_holdout_guard_refuses_a_second_scoring(tmp_path):
    runs = tmp_path / "runs.csv"
    runs.write_text("date,run,model,split,auc_mean\n2026-12-03,x,xgboost,holdout,0.7\n")
    with pytest.raises(SystemExit, match="already scored"):
        train.guard_holdout(runs)
