---
name: check-the-number
description: Use before writing any metric, count or share into an A*.md file or telling the human a number (AUC, Brier, share of 1s, PSI, row counts).
---

# Check the number

Built from cursor/plugins pstack `explain-the-number`, `prove-it-works` and
`benchmark-checklist` (MIT), cut down for ML coursework.

1. Name the script and command that produced the number. If there is none, write one; a number from a chat or a notebook cell that was not saved does not count.
2. Say what decision the number feeds (pick a model, choose a threshold, claim balance).
3. Rule out the usual fakes: wrong split (holdout leaked into tuning), rows dropped silently, a leaky feature, a model that predicts one class, a metric on `predict` when it should be `predict_proba`.
4. Give the spread: CV mean ± std across folds. A gap between two models smaller than the spread is "no clear difference".
5. Compare with the **benchmark**. A model that does not beat it is reported as not beating it.
6. Write the number with its command, row count and date into the assignment file.
