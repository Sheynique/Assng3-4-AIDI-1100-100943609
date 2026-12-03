# 04 Serve — answer an address and a date (A5)

One job: a service that takes an address and a date, builds features the same
way as training, and returns the probability, the class and the reasons.

## Inputs

- Working: `A3.md` Part 2 (request and response shape), Part 4 (features), `A4.md` (chosen model, threshold).
- Reference: `src/features.py`, `models/`, `data/raw/pluto_24v2.csv`.
- Do NOT load: `stages/01_frame`, `stages/02_research`, experiment notebooks.

## Process

1. Pipeline: address → normalised address → BBL (PLUTO lookup; say what happens when there is no match) → PLUTO row → `build_features(lot_row, date)` → model.
2. Reject requests outside scope (unknown address, date outside the supported range, building class the model never saw) with a clear message instead of a guess.
3. API (FastAPI): `POST /predict` returns the response from `A3.md` Part 2, plus model and PLUTO versions.
4. Monitoring: log each request's features and prediction; a script reports PSI per feature against the development window and the share of 1s predicted.
5. Tests: the A3 example request gives a valid response; a bad address gives a 4xx; training and serving features match for the same lot and date.

## Outputs

- `src/serve/`, `tests/test_serve.py`, `A5.md`, `stages/04_serve/output/check.md`.

## Check (one, by script)

`pytest tests/test_serve.py` passes, including the training–serving feature
match test. Write `pass` or `fail: <why>` to `stages/04_serve/output/check.md`.
