# 0001 · In-scope houses only, one row per sale

Date: 2026-12-03 · Decided by: Sheynique (via `grill-with-docs`)

The model covers only 1–3 family houses in Queens whose lot is in PLUTO 24v2 and
is not a shared lot (class A8), and one training row is one sale, with every
repeat sale of the same house kept and only exact duplicates removed. Condos
don't join to PLUTO (0%), co-ops have no floor area, and a shared lot's PLUTO
facts describe hundreds of houses at once, so features would describe the wrong thing.

## Options considered

- **All residential sales:** more rows (15,903 vs 7,855), but about 44% would
  get features that describe a building or nothing, not the home sold.
- **One row per house (latest sale only):** simpler, but throws away 240 real
  sales and pushes rows toward the holdout.
- **Drop same-day sales with different prices:** rejected after checking the
  data: all 7 such cases were different houses on one Breezy Point lot.

## Consequences

- A5 must reject addresses outside scope with a clear message instead of guessing.
- Hard to reverse: widening scope later means new features and a new label check.

Evidence: `stages/02_research/output/data-check.txt`.
