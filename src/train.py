"""One experiment run per config:  python -m src.train configs/<run>.yaml

Reads only the development rows (Jan-Jun 2025) of data/processed/labelled.csv,
scores the model with expanding monthly CV (train on earlier months, validate on
the next), optionally tunes it with Optuna, and saves everything to
experiments/<name>/ plus one line in experiments/runs.csv.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.metrics import brier_score_loss, fbeta_score, roc_auc_score

from src.model import make_model, to_frame

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "data" / "processed" / "labelled.csv"
EXPERIMENTS = ROOT / "experiments"
RUNS = EXPERIMENTS / "runs.csv"
RUN_FIELDS = ["date", "run", "model", "split", "auc_mean", "auc_std", "brier", "commit"]


def load_split(split: str = "development") -> pd.DataFrame:
    df = pd.read_csv(TABLE, parse_dates=["sale_date"], dtype={"zipcode": str, "bldgclass": str})
    return df[df["split"] == split].sort_values("sale_date").reset_index(drop=True)


def monthly_folds(df: pd.DataFrame, first_valid_month: int = 3):
    """Yield (valid_month, train_index, valid_index); training is always earlier."""
    if (df["split"] != "development").any():
        raise ValueError("holdout rows must never reach cross-validation")
    month = df["sale_date"].dt.month
    for vm in range(first_valid_month, month.max() + 1):
        yield vm, df.index[month < vm], df.index[month == vm]


def cross_validate(cfg: dict, df: pd.DataFrame) -> dict:
    X, y = to_frame(df), df["label"].to_numpy()
    oof = pd.Series(np.nan, index=df.index)
    folds = []
    for vm, tr, va in monthly_folds(df):
        est = make_model(cfg).fit(X.loc[tr], y[tr])
        p = est.predict_proba(X.loc[va])[:, 1]
        oof[va] = p
        folds.append({"valid_month": int(vm), "train_rows": int(len(tr)), "valid_rows": int(len(va)),
                      "auc": round(roc_auc_score(y[va], p), 4), "brier": round(brier_score_loss(y[va], p), 4)})
    aucs = [f["auc"] for f in folds]
    return {"folds": folds, "auc_mean": round(float(np.mean(aucs)), 4),
            "auc_std": round(float(np.std(aucs)), 4),
            "brier": round(float(np.mean([f["brier"] for f in folds])), 4), "oof": oof}


def suggest(trial, space: dict) -> dict:
    params = {}
    for name, spec in space.items():
        kind, lo, hi = spec[0], spec[1], spec[2]
        if kind == "int":
            params[name] = trial.suggest_int(name, lo, hi)
        elif kind == "float":
            params[name] = trial.suggest_float(name, lo, hi, log=len(spec) > 3 and spec[3] == "log")
        else:
            raise ValueError(f"unknown search type {kind!r}")
    return params


def tune(cfg: dict, df: pd.DataFrame) -> dict:
    import optuna

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    t = cfg["tune"]

    def objective(trial):
        return cross_validate({**cfg, "params": {**cfg.get("params", {}), **suggest(trial, t["space"])}}, df)["auc_mean"]

    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=cfg.get("seed", 0)))
    study.optimize(objective, n_trials=t["n_trials"])
    return {**cfg.get("params", {}), **study.best_params}


def choose_cut_off(y, p, beta: float = 0.5) -> float:
    """Cut-off in [0.50, 0.80] with the best F0.5 (precision counts twice as much as recall)."""
    grid = np.round(np.arange(0.50, 0.801, 0.01), 2)
    scores = [fbeta_score(y, (p >= c).astype(int), beta=beta, zero_division=0) for c in grid]
    return float(grid[int(np.argmax(scores))])


def guard_holdout(runs: Path = RUNS) -> None:
    if runs.exists() and any(r.get("split") == "holdout" for r in csv.DictReader(runs.open(encoding="utf-8"))):
        raise SystemExit("The holdout was already scored once (see experiments/runs.csv). Refusing to score it again.")


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


def append_run(row: dict) -> None:
    new = not RUNS.exists()
    with RUNS.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=RUN_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in RUN_FIELDS})


def run(config_path: str) -> dict:
    cfg = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    df = load_split("development")
    if cfg.get("tune"):
        cfg = {**cfg, "params": tune(cfg, df)}
    res = cross_validate(cfg, df)
    out = EXPERIMENTS / cfg["name"]
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.yaml").write_text(Path(config_path).read_text(encoding="utf-8"), encoding="utf-8")
    pd.DataFrame({"sale_date": df["sale_date"], "label": df["label"], "p": res["oof"]}).dropna() \
        .to_csv(out / "oof.csv", index=False)
    summary = {k: v for k, v in res.items() if k != "oof"}
    summary.update({"name": cfg["name"], "model": cfg["model"], "params": cfg.get("params", {}),
                    "rows": int(len(df)), "date": dt.date.today().isoformat(), "commit": git_commit()})
    (out / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    append_run({"date": summary["date"], "run": cfg["name"], "model": cfg["model"], "split": "cv",
                "auc_mean": summary["auc_mean"], "auc_std": summary["auc_std"],
                "brier": summary["brier"], "commit": summary["commit"]})
    print(f"{cfg['name']}: CV ROC AUC {summary['auc_mean']:.4f} ± {summary['auc_std']:.4f} | Brier {summary['brier']:.4f}")
    return summary


if __name__ == "__main__":
    for path in sys.argv[1:]:
        run(path)
