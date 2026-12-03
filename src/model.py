"""Model builders shared by training (A4) and serving (A5).

make_model(config) returns an sklearn-style estimator whose fit/predict_proba
take the DataFrame from to_frame(). Everything a saved model needs to load is in
this module and src.features.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from src.features import CATEGORICAL, FEATURES, RAW_ONLY

LOG_COLUMNS = ["lotarea", "bldgarea", "area_per_unit"]


def feature_list(kind: str = "all") -> list[str]:
    if kind == "all":
        return list(FEATURES)
    if kind == "raw":
        return list(RAW_ONLY)
    raise ValueError(f"unknown feature set {kind!r}")


def to_frame(rows) -> pd.DataFrame:
    """Rows (DataFrame or list of feature dicts) -> FEATURES columns with fixed dtypes."""
    df = pd.DataFrame(rows).reindex(columns=FEATURES)
    for col in FEATURES:
        if col in CATEGORICAL:
            df[col] = df[col].astype("string").fillna("missing").astype(str)
        else:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype(float)
    return df


class Select(BaseEstimator, TransformerMixin):
    def __init__(self, columns=None):
        self.columns = columns

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return X[self.columns]


class AsCategories(BaseEstimator, TransformerMixin):
    """Fix category levels at fit time; unseen levels become missing."""

    def __init__(self, columns=None):
        self.columns = columns

    def fit(self, X, y=None):
        self.levels_ = {c: sorted(X[c].unique()) for c in self.columns if c in X}
        return self

    def transform(self, X):
        X = X.copy()
        for c, levels in self.levels_.items():
            X[c] = pd.Categorical(X[c].where(X[c].isin(levels)), categories=levels)
        return X


class GroupRateBenchmark(BaseEstimator, ClassifierMixin):
    """Share of 1s per ZIP x building-class letter; overall share for small groups."""

    def __init__(self, min_group: int = 30):
        self.min_group = min_group

    @staticmethod
    def _key(X):
        return X["zipcode"].astype(str) + "|" + X["bldgclass"].astype(str).str[:1]

    def fit(self, X, y):
        y = pd.Series(np.asarray(y), index=X.index)
        stats = y.groupby(self._key(X)).agg(["mean", "size"])
        self.overall_ = float(y.mean())
        self.rates_ = stats.loc[stats["size"] >= self.min_group, "mean"].to_dict()
        self.classes_ = np.array([0, 1])
        return self

    def predict_proba(self, X):
        p = self._key(X).map(self.rates_).fillna(self.overall_).to_numpy(float)
        return np.column_stack([1 - p, p])


def _logreg(cfg: dict, cols: list[str]) -> Pipeline:
    num = [c for c in cols if c not in CATEGORICAL]
    cat = [c for c in cols if c in CATEGORICAL]
    logged = [c for c in num if cfg.get("log_transform", True) and c in LOG_COLUMNS]
    plain = [c for c in num if c not in logged]
    impute_scale = [SimpleImputer(strategy="median", add_indicator=True), StandardScaler()]
    parts = [("plain", make_pipeline(*impute_scale), plain)]
    if logged:
        parts.append(("logged", make_pipeline(FunctionTransformer(np.log1p, feature_names_out="one-to-one"),
                                              *impute_scale), logged))
    if cat:
        parts.append(("cat", OneHotEncoder(handle_unknown="infrequent_if_exist",
                                           min_frequency=cfg.get("min_category_count", 30)), cat))
    params = {"C": 1.0, "max_iter": 2000, **cfg.get("params", {})}
    return Pipeline([("select", Select(cols)), ("prep", ColumnTransformer(parts)),
                     ("clf", LogisticRegression(random_state=cfg.get("seed", 0), **params))])


def _xgboost(cfg: dict, cols: list[str]) -> Pipeline:
    from xgboost import XGBClassifier

    params = {"n_estimators": 300, "max_depth": 4, "learning_rate": 0.05, **cfg.get("params", {})}
    clf = XGBClassifier(enable_categorical=True, tree_method="hist", eval_metric="logloss",
                        random_state=cfg.get("seed", 0), n_jobs=1, **params)
    return Pipeline([("select", Select(cols)),
                     ("cats", AsCategories([c for c in cols if c in CATEGORICAL])), ("clf", clf)])


def _catboost(cfg: dict, cols: list[str]) -> Pipeline:
    """CatBoost with ZIP and class passed as native categories (ordered target
    statistics), so no one-hot and no fixed level list; unseen levels are handled."""
    from catboost import CatBoostClassifier

    clf = CatBoostClassifier(cat_features=[c for c in cols if c in CATEGORICAL],
                             random_seed=cfg.get("seed", 0), thread_count=1, verbose=0,
                             allow_writing_files=False, **cfg.get("params", {}))
    return Pipeline([("select", Select(cols)), ("clf", clf)])


def make_model(cfg: dict):
    kind = cfg["model"]
    if kind == "benchmark":
        return GroupRateBenchmark(cfg.get("min_group", 30))
    cols = feature_list(cfg.get("features", "all"))
    if kind == "logreg":
        return _logreg(cfg, cols)
    if kind == "xgboost":
        return _xgboost(cfg, cols)
    if kind == "catboost":
        return _catboost(cfg, cols)
    raise ValueError(f"unknown model {kind!r}")
