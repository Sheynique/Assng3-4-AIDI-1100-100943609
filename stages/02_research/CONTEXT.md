# 02 Research — decide the A4 plan (A3 Parts 3–4)

One job: make every modelling decision for A4, checked against the real data.
No models are trained here.

## Inputs

- Working: `A3.md` Parts 2–4, `GLOSSARY.md`.
- Reference: `data/README.md` (where to get the raw files); `tools/verify_data.py`; PLUTO data dictionary.
- Do NOT load: `stages/03_experiment`, `stages/04_serve`, `src/serve/`.

## Process

1. Run `python tools/verify_data.py --pluto data/raw/pluto_24v2.csv --sales data/raw/sales_2025.xlsx`
   and save its output to `stages/02_research/output/data-check.txt`.
2. For each Part 3 heading in `A3.md` (models and benchmark, preprocessing,
   class balance, outliers, validation, features, tuning, metrics, drift and
   explainability), write the decision in 2–5 lines with its reason. Each choice
   must fit the models picked under "Models and benchmark".
3. Replace every `TODO(data)` in `A3.md` with a number from `data-check.txt`.
   Use `check-the-number` before writing any number.
4. Part 4: list at least five features. For each, say the PLUTO column and how
   it is built from an address and a date. Drop any feature that fails that test.
5. Name the tempting leaky column and why it inflates scores.

## Outputs

- `A3.md` Parts 3–4, with no `TODO(data)` left.
- `stages/02_research/output/data-check.txt`, `stages/02_research/output/check.md`.

## Check (one, by script)

`python tools/check_harness.py --stage 02` passes when: `data-check.txt` exists,
`A3.md` has no `TODO(data)` left, and every PLUTO column named in Part 4 is in
the 24v2 header recorded in `data-check.txt`. It writes `pass` or `fail: <why>`
to `stages/02_research/output/check.md`.
