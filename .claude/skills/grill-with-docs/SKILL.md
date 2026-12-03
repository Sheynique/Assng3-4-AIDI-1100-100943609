---
name: grill-with-docs
description: Use at the start of a stage with open decisions, or when the human says "grill me". Interviews the human hard about the plan and writes settled terms and decisions down as it goes.
---

# Grill with docs

Adapted from mattpocock/skills `grill-with-docs` (MIT), which pairs a grilling
interview with `domain-modeling`.

1. Read the stage contract and the part of `A3.md`/`A4.md`/`A5.md` it writes.
2. List the open decisions. Ask about **one at a time**, most consequential first.
3. For each answer, push once: "What would make that wrong?", "Show me in the data",
   or an edge case. Accept the answer when it survives.
4. When a term settles, run `domain-modeling` step 5 (write it to `GLOSSARY.md`).
5. When a decision settles, write it into the assignment file in the human's
   words, with its reason. Do not decide for the human.
6. Stop when every open decision in the contract has an answer or is listed
   under **Open questions** in `PROJECT.md`.
