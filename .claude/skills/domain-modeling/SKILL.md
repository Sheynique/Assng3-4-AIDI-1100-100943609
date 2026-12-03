---
name: domain-modeling
description: Use when a project term is vague, new or used two ways (eligible sale, comparison window, label, split), or when editing GLOSSARY.md or a decision record in docs/adr/.
---

# Domain modeling

Adapted from mattpocock/skills `domain-modeling` (MIT). Shortened for this repo.

1. Read `GLOSSARY.md`. Compare the word being used with its entry.
2. If the word is vague or has two meanings, propose one precise term and one
   definition (1–2 sentences, what it *is*, no code details).
3. Test it with an edge case from this data. Examples: a lot sold twice in one
   week; a $10 sale between relatives; a sale on 1 July (which split?); a condo
   unit whose BBL is a billing lot; a lot with `yearbuilt = 0`.
4. Check the definition against the data or code when you can (`tools/verify_data.py`).
   Say so when they disagree.
5. Write the entry to `GLOSSARY.md` straight away (term, definition, `_Avoid_:` list,
   **bold** links). Mark it DRAFT until the human confirms.
6. Offer an ADR in `docs/adr/NNNN-slug.md` only when the decision is hard to
   undo, surprising without context, and a real trade-off. An ADR is a title and
   1–3 sentences; add "Options considered" only if useful.
