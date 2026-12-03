# 03 Experiment — build, train, tune, evaluate (A4)

One job: carry out the A3 plan and report honest numbers.

## Inputs

- Working: `A3.md` Parts 3–4 (the plan; do not re-decide it here), `GLOSSARY.md`.
- Reference: `data/raw/`, `tools/verify_data.py`, `src/`.
- Do NOT load: `stages/04_serve`, `src/serve/`.

## Process

1. Restate the plan from `A3.md` in 5 bullets and wait for OK. A change to the plan goes back into `A3.md` with a dated note, not only into code.
2. `src/features.py`: one function `build_features(lot_row, sale_date) -> dict`. The same function is reused in A5. Write a `pytest` for it first (red, then green), using a real lot.
3. `src/dataset.py`: eligible sales → training rows → development / holdout files. Assert the holdout dates are July–December 2025.
4. Fit the benchmark, then each model, with the CV from `A3.md`. Tune with the chosen search on the development window only.
5. Log every run to `experiments/runs.csv` (date, model, params, CV mean and spread, git commit).
6. Pick one model using CV only. Score it once on the holdout. Run `check-the-number` on every reported metric.
7. Explain: the method chosen in `A3.md` on the holdout. Write `A4.md`.

## Outputs

- `src/features.py`, `src/dataset.py`, `src/train.py`, `tests/`, `experiments/runs.csv`, saved model in `models/` (git-ignored), `A4.md`.
- `stages/03_experiment/output/check.md`.

## Check (one, by script)

`pytest` passes and `python tools/check_harness.py --stage 03` confirms that
`experiments/runs.csv` has a benchmark row and at least two model rows, and that
the holdout was scored exactly once. Writes `pass` or `fail: <why>`.
