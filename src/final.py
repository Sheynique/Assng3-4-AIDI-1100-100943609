"""Fit the chosen model, score the holdout ONCE, explain it, save the A5 hand-off.

    python -m src.final configs/01_logreg.yaml

1. Refuses to run if experiments/runs.csv already has a holdout row.
2. Fits the config on all Jan-Jun rows.
3. Picks the cut-off from that run's out-of-fold CV predictions (never the holdout).
4. Scores Jul-Dec once -> experiments/final/holdout.json + one runs.csv row.
5. Explains: per-feature contributions to the log-odds (linear SHAP) on the holdout.
6. Saves artifacts/model.joblib, metadata.json and example.json for A5.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import brier_score_loss, precision_score, recall_score, roc_auc_score

from src import train
from src.dataset import MIN_COMPS, MIN_PRICE, WINDOW_DAYS, RAW
from src.features import CATEGORICAL, FEATURES, PLUTO_COLUMNS, build_features
from src.model import make_model, to_frame

ROOT = train.ROOT
FINAL = train.EXPERIMENTS / "final"
ARTIFACTS = ROOT / "artifacts"
EXAMPLE = {"bbl": 4073270033, "address": "47-14 211 Street, Bayside, NY 11361", "sale_date": "2025-09-15"}


def _source_feature(name: str) -> str:
    """Map a transformed column name back to its FEATURES column."""
    name = name.split("__", 1)[-1].removeprefix("missingindicator_")
    for c in CATEGORICAL:
        if name.startswith(c + "_"):
            return c
    return name


def explain_linear(model, X: pd.DataFrame, background: pd.DataFrame):
    """Linear SHAP for the logistic-regression pipeline: coef x (x - background mean),
    summed back to FEATURES. Rows sum (plus base) to the model's log-odds."""
    prep, clf = model[:-1], model[-1]
    Z, Zb = prep.transform(X), prep.transform(background)
    Z = Z.toarray() if hasattr(Z, "toarray") else np.asarray(Z)
    Zb = Zb.toarray() if hasattr(Zb, "toarray") else np.asarray(Zb)
    coef, mean = clf.coef_[0], Zb.mean(axis=0)
    parts = pd.DataFrame((Z - mean) * coef, index=X.index,
                         columns=[_source_feature(n) for n in prep[-1].get_feature_names_out()])
    contrib = parts.T.groupby(level=0).sum().T.reindex(columns=FEATURES, fill_value=0.0)
    return contrib, float(clf.intercept_[0] + mean @ coef)


def calibration(y, p, bins: int = 10) -> list[dict]:
    q = pd.qcut(p, bins, labels=False, duplicates="drop")
    g = pd.DataFrame({"y": y, "p": p, "q": q}).groupby("q")
    return [{"mean_predicted": round(float(r.p), 3), "share_of_1s": round(float(r.y), 3), "rows": int(n)}
            for (_, r), n in zip(g.mean().iterrows(), g.size())]


def pluto_record(bbl: int) -> dict:
    p = pd.read_csv(RAW / "pluto_24v2" / "pluto_24v2.csv", usecols=PLUTO_COLUMNS + ["address", "version"],
                    low_memory=False)
    row = p[p["bbl"].astype("int64") == bbl].iloc[0]
    return {k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in row.items()}


def main(config_path: str) -> None:
    train.guard_holdout()
    cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    tuned = json.loads((train.EXPERIMENTS / cfg["name"] / "results.json").read_text(encoding="utf-8"))
    cfg = {**cfg, "params": tuned["params"]}
    dev = train.load_split("development")
    model = make_model(cfg).fit(to_frame(dev), dev["label"])

    oof = pd.read_csv(train.EXPERIMENTS / cfg["name"] / "oof.csv")
    cut = train.choose_cut_off(oof["label"], oof["p"])
    at = lambda y, p, c: {"precision": round(precision_score(y, p >= c), 3), "recall": round(recall_score(y, p >= c), 3),
                          "share_flagged": round(float((p >= c).mean()), 3)}
    cut_info = {"cut_off": cut, "rule": "best F0.5 in [0.50, 0.80] on out-of-fold CV predictions",
                "cv_at_cut_off": at(oof["label"], oof["p"], cut), "cv_at_0.5": at(oof["label"], oof["p"], 0.5)}

    hold = train.load_split("holdout")  # first and only time the holdout is read
    y, p = hold["label"].to_numpy(), model.predict_proba(to_frame(hold))[:, 1]
    result = {"run": cfg["name"], "rows": int(len(hold)), "share_of_1s": round(float(y.mean()), 3),
              "roc_auc": round(roc_auc_score(y, p), 4), "brier": round(brier_score_loss(y, p), 4),
              "at_cut_off": at(y, p, cut), "at_0.5": at(y, p, 0.5), "cv_auc": tuned["auc_mean"],
              "calibration": calibration(y, p), "date": dt.date.today().isoformat(), "commit": train.git_commit()}
    FINAL.mkdir(parents=True, exist_ok=True)
    (FINAL / "holdout.json").write_text(json.dumps({**result, "cut_off": cut_info}, indent=2), encoding="utf-8")

    contrib, base = explain_linear(model, to_frame(hold), to_frame(dev))
    Xh = to_frame(hold)
    imp = pd.DataFrame({"mean_abs_contribution": contrib.abs().mean(),
                        "direction": [round(float(np.corrcoef(Xh[c].fillna(Xh[c].median()), contrib[c])[0, 1]), 2)
                                      if c not in CATEGORICAL and contrib[c].std() > 0 else None for c in FEATURES]})
    imp.sort_values("mean_abs_contribution", ascending=False).round(4).to_csv(FINAL / "explain_importance.csv")
    names = model[:-1][-1].get_feature_names_out()
    pd.Series(model[-1].coef_[0], index=names).sort_values().round(4).to_csv(FINAL / "coefficients.csv", header=["coef"])

    lot = pluto_record(EXAMPLE["bbl"])
    feats = build_features(lot, EXAMPLE["sale_date"])
    prob = float(model.predict_proba(to_frame([feats]))[:, 1][0])
    ex_contrib, _ = explain_linear(model, to_frame([feats]), to_frame(dev))
    reasons = ex_contrib.iloc[0].sort_values(key=abs, ascending=False).head(3)
    ARTIFACTS.mkdir(exist_ok=True)
    joblib.dump(model, ARTIFACTS / "model.joblib")
    meta = {"model_version": "a4-" + cfg["name"], "model": cfg["model"], "config": f"configs/{cfg['name']}.yaml",
            "trained_on": {"from": "2025-01-01", "to": "2025-06-30", "rows": int(len(dev))},
            "pluto_version": "24v2", "features": FEATURES, "cut_off": cut,
            "label_rule": f"price > median of >= {MIN_COMPS} eligible 1-3 family sales (>= ${MIN_PRICE:,}) "
                          f"in the same PLUTO ZIP in the {WINDOW_DAYS} days before the sale date",
            "scope_rule": "src.features.in_scope: PLUTO class A*, B*, C0, S0-S2; not A8 (shared lot)",
            "cv_roc_auc": tuned["auc_mean"], "holdout_roc_auc": result["roc_auc"],
            "created": result["date"], "commit": result["commit"],
            "load": "joblib.load('artifacts/model.joblib'); predict_proba(src.model.to_frame([features]))[:, 1]"}
    (ARTIFACTS / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    example = {**EXAMPLE, "pluto_record": lot,
               "features": {k: (None if isinstance(v, float) and np.isnan(v) else v) for k, v in feats.items()},
               "probability": prob, "above_median": int(prob >= cut), "cut_off": cut,
               "top_reasons_log_odds": {k: round(float(v), 4) for k, v in reasons.items()}}
    (ARTIFACTS / "example.json").write_text(json.dumps(example, indent=2), encoding="utf-8")
    train.append_run({"date": result["date"], "run": cfg["name"], "model": cfg["model"], "split": "holdout",
                      "auc_mean": result["roc_auc"], "auc_std": "", "brier": result["brier"], "commit": result["commit"]})
    print(json.dumps({k: v for k, v in result.items() if k != "calibration"}, indent=2))
    print("cut-off:", json.dumps(cut_info))
    print(imp.sort_values("mean_abs_contribution", ascending=False).round(3).to_string())
    print("example:", json.dumps({k: example[k] for k in ("probability", "above_median", "top_reasons_log_odds")}))


if __name__ == "__main__":
    main(sys.argv[1])
