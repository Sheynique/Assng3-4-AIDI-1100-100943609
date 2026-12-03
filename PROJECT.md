# Project brief — NYC above-median sale classifier

Living brief (idea from the ICM template's `PROJECT.md`). Keep it short; link
to the owner of each decision instead of copying it.

## Intent

Given the address of a 1–3 family house in Queens and a proposed 2025 sale
date, estimate the probability that it sells **above the median** of its
comparison sales, plus a yes/no class, so a **listing agent** can set the list
price (see [`A3.md`](A3.md) Part 2).

Fixed constraints from the course:

- Data: PLUTO **24v2** for lot facts; Queens annual sales 2024 and 2025 (2024 supplies comparison sales for early 2025).
- Development window: January–June 2025. Holdout: July–December 2025, used once.
- At prediction time (A5) the only inputs are an address and a date.

## Status

| Stage | Assignment | Check | Notes |
|---|---|---|---|
| 01 Frame | A3 Part 2 | open | User, scope, output, threshold and repeat sales decided by Sheynique (grill-with-docs); waiting for her check. |
| 02 Research | A3 Parts 3–4 | pass (script) | All numbers from `data-check.txt`. Sheynique still to review the decisions; window (365 days) and $10,000 cut are DRAFT. |
| 03 Experiment | A4 | not started | |
| 04 Serve | A5 | not started | |

Update this table when a stage's `check.md` changes.

## Open questions

- Exact course definition of **eligible sale** and **comparison window** (see `GLOSSARY.md`, marked DRAFT).
- The sales workbooks have no label column: the label is built by `tools/profile_queens.py` from the DRAFT definitions.

## Links

- Glossary: [`GLOSSARY.md`](GLOSSARY.md)
- Decision records: [`docs/adr/`](docs/adr/) — [0001 in-scope houses, one row per sale](docs/adr/0001-in-scope-houses-one-row-per-sale.md)
