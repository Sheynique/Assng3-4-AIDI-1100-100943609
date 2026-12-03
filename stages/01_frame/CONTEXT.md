# 01 Frame — who decides what, and what a row is (A3 Part 2)

One job: pin down the user, their decision, the request/response shape, and
what one training row is.

## Inputs

- Working: `A3.md` (Part 2), `GLOSSARY.md`, `PROJECT.md` (Intent).
- Reference: the assignment text the human pastes; `data/raw/` only to pick a real example address.
- Do NOT load: `stages/02_research`, `stages/03_experiment`, `stages/04_serve`, `src/`.

## Process

1. Run `in-your-own-words`: restate the goal and the problem in 3–5 lines. Wait for the human to correct it.
2. Run `grill-with-docs` on: who the user is, the decision they make, and whether they act on a class, a probability, or both. Write new terms to `GLOSSARY.md` as they settle.
3. Pick one real address from PLUTO 24v2 (confirm it exists with `tools/verify_data.py --address "..."`) and a 2025 sale date. Write the example request and the response.
4. Decide what one **training row** is and what happens to several sales of the same lot. If the choice is hard to reverse, write an ADR in `docs/adr/`.
5. Write the answers into `A3.md` Part 2.

## Outputs

- `A3.md` Part 2 filled, nothing marked DRAFT that the human has confirmed.
- `stages/01_frame/output/check.md`.

## Check (one, by the human)

The human reads `A3.md` Part 2 and answers: "Could a stranger tell who uses this,
what they decide, and what one row is?" Write `pass` or `fail: <why>` as the
first line of `stages/01_frame/output/check.md`. A fail stops the run.

## Lessons

- 2026-12-03: a rule for "same lot, same date, different price" was written from
  assumption and would have dropped 14 real sales (different Breezy Point houses on
  one shared lot). Rule: before writing a data-cleaning rule into `A3.md`, look at
  the actual rows it touches and say how many there are.
