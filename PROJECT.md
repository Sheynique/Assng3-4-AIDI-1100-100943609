# Project brief — NYC above-median sale classifier

Living brief (idea from the ICM template's `PROJECT.md`). Keep it short; link
to the owner of each decision instead of copying it.

## Intent

Given an NYC address and a proposed 2025 sale date, estimate the probability
that the sale price lands **above the median** of its comparison sales, plus a
yes/no class, for the user described in [`A3.md`](A3.md) Part 2.

Fixed constraints from the course:

- Data: PLUTO **24v2** for lot facts; the course 2025 sales workbook for sales and labels.
- Development window: January–June 2025. Holdout: July–December 2025, used once.
- At prediction time (A5) the only inputs are an address and a date.

## Status

| Stage | Assignment | Check | Notes |
|---|---|---|---|
| 01 Frame | A3 Part 2 | open | Draft in `A3.md`; human to confirm user and row definition. |
| 02 Research | A3 Parts 3–4 | open | Draft in `A3.md`; run `tools/verify_data.py` to fill the TODO numbers. |
| 03 Experiment | A4 | not started | |
| 04 Serve | A5 | not started | |

Update this table when a stage's `check.md` changes.

## Open questions

- Exact course definition of **eligible sale** and **comparison window** (see `GLOSSARY.md`, marked DRAFT).
- Name of the label column in the sales workbook.

## Links

- Glossary: [`GLOSSARY.md`](GLOSSARY.md)
- Decision records: [`docs/adr/`](docs/adr/)
