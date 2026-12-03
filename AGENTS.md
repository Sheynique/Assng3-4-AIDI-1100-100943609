# NYC above-median sale model — agent entry file

This repo holds Assignments 3, 4 and 5 of one project: a model that takes an
NYC **address** and a proposed **sale date** and says whether the sale is
likely to be **above the median** of its comparison sales.

Current human instructions beat anything written here.

## Start here (read at most these, in order)

1. This file.
2. [`PROJECT.md`](PROJECT.md): the living brief. Its **Status** table says which
   stage is open and what was decided.
3. The one stage contract for the task, from the route table below.

Use [`GLOSSARY.md`](GLOSSARY.md) words exactly. If a term is vague or missing,
run the `domain-modeling` skill before going on.

## Route: which assignment, which stage

| Ask | Stage | Contract | Writes |
|---|---|---|---|
| Assignment 3, Part 2: who the user is, example request, what a row is | 01 Frame | [`stages/01_frame/CONTEXT.md`](stages/01_frame/CONTEXT.md) | `A3.md` Part 2 |
| Assignment 3, Parts 3–4: models, preprocessing, validation, metrics, features | 02 Research | [`stages/02_research/CONTEXT.md`](stages/02_research/CONTEXT.md) | `A3.md` Parts 3–4 |
| Assignment 4: build the dataset, train, tune, evaluate | 03 Experiment | [`stages/03_experiment/CONTEXT.md`](stages/03_experiment/CONTEXT.md) | `src/`, `experiments/`, `A4.md` |
| Assignment 5: serve the model and its data pipeline | 04 Serve | [`stages/04_serve/CONTEXT.md`](stages/04_serve/CONTEXT.md) | `src/serve/`, `A5.md` |
| Assignment 3, Part 1: the harness itself | (this file) | [`A3.md`](A3.md) Part 1 | `A3.md` Part 1 |

**Assignment 3 runs in this order:** Part 1 (harness, already built) → Stage 01
(Part 2) → Stage 02 (Parts 3–4). Part 2 decides the user and the row, and
Part 3 depends on both, so finish 01 before starting 02. Stage 01's check is
the human's call: ask them for `pass` or `fail`, and never write it yourself.

If `HANDOFF.md` exists, read it before anything else.

Enter the earliest stage whose check has not passed. A stage is done when its
`check.md` first line is `pass` (see each contract). Run
`python tools/check_harness.py` to see every stage's status at once.

**Setup** (once, from the repo root): `python -m pip install -r requirements.txt`.
Raw data goes in `data/raw/` as described in [`data/README.md`](data/README.md).

**Learn (after any failed check):** when a stage check fails, or the human
corrects a mistake the harness should have prevented, fix the cause in the file
that owns it (the stage contract, a skill, `GLOSSARY.md` or this file), and add
one dated line under "Lessons" in that file: what went wrong and the rule that
prevents it. Don't keep a separate lessons log.

## Skills (in `.claude/skills/`; other agents read the SKILL.md directly)

| Skill | Use it when |
|---|---|
| `grill-with-docs` | Starting a stage with open decisions: interview the human, write terms and decisions down as you go. |
| `domain-modeling` | A term is vague, new, or used two ways. Updates `GLOSSARY.md` and `docs/adr/`. |
| `in-your-own-words` | Before building anything: restate the goal and problem so the human can correct you. |
| `human-call` | Before pausing to ask: act, investigate, or ask? Only stop for real decisions. |
| `check-the-number` | Before reporting any metric, count or share (AUC, share of 1s, PSI). |
| `bro` | The human says "bro" or asks for it plainer: restate your last message without jargon. |
| `handoff` | The chat is long or ending: write `HANDOFF.md` so a fresh session can continue. |

## Working style (Sheynique's preferences, set 2026-12-03)

- **Setup:** Windows 11, PowerShell, VS Code, Python 3. Give commands in
  PowerShell; use `pathlib`, never hard-coded `/` paths.
- **Plans:** short, 3–7 bullets. Detail only when I ask for it.
- **Ask first:** show the plan and **wait for my OK before writing code or
  changing data files**. Docs and notes (`A*.md`, `GLOSSARY.md`, `PROJECT.md`)
  can be edited directly; tell me what changed.
- **Testing: test-first everywhere.** Before writing any function in `src/` or
  `tools/`, write a `pytest` test that fails, then the smallest code that passes
  it, one test at a time (red → green). Test through the function's inputs and
  outputs, not its internals. Notebooks are for exploration only and are not tested.
  Run all tests with `python -m pytest -q` from the repo root (tests use small
  made-up data in `tests/`, never `data/raw/`). All must pass before a commit.
- **Explaining:** plain words, no jargon; give one recommendation with its
  reason, not a list of every option.
- Every number written into an `A*.md` file must come from a script in this repo
  that the human can re-run (see `check-the-number`).

## Always

- Never put raw data in git. Raw files live in `data/raw/` (git-ignored); see
  [`data/README.md`](data/README.md).
- A feature is allowed only if it can be built from an address and a date at
  prediction time (see **prediction-time feature** in the glossary).
- The July–December 2025 **holdout** is touched once, at the end of Stage 03.
- Keep one owner per fact: decisions live in `A3.md`/`A4.md`/`A5.md`, terms in
  `GLOSSARY.md`, status in `PROJECT.md`. Link instead of copying.
- Academic integrity: the human makes the calls. Draft, recommend, and mark
  anything the human has not confirmed as `DRAFT`.
