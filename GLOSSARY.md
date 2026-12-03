# Glossary

Format adapted from mattpocock/skills `domain-modeling`: one entry per term, a
short definition of what it *is*, words to avoid, and **bold** links to other
terms. No implementation details. Entries marked DRAFT are not yet confirmed
against the course workbook; confirm them with the `grill-with-docs` skill.

**Lot**
One NYC tax lot, identified by its **BBL**. PLUTO has one row per lot.
_Avoid_: property, parcel, building (a lot can hold several buildings).

**BBL**
The 10-digit borough + block + lot code that joins a **sale** to its **lot** in PLUTO.
_Avoid_: ID, parcel number.

**Sale**
One recorded transfer of a **lot** on a **sale date** at a sale price, as listed in the sales workbook.
_Avoid_: transaction, deal.

**Eligible sale** — confirmed 2026-12-03, changed in A4 (course rule)
A **sale** that counts for training and for **comparison sales**: a 1–3 family
sale (sales categories 01, 02, 03) with a sale price of **at least $10,000** (lower
prices are family transfers and deed changes, not market sales) whose **BBL** joins
to PLUTO 24v2. Sales that fail any part are dropped, not relabelled.
_A3 had "above $10,000"; A4 uses the course rule (+2 sales)._
_Avoid_: valid sale, clean sale.

**Sale date**
The date the **sale** closed. In a request it is the *proposed* sale date.

**Comparison window** — confirmed 2026-12-03
The **365 days before** a **sale date**, in which other **eligible sales** count as
its **comparison sales**. Only sales strictly *before* the sale date are in the
window; 2024 sales supply the window for early 2025.
_Avoid_: lookback, period.

**Comparison sales** — confirmed 2026-12-03, changed in A4 (course rule)
All **eligible sales** in the same PLUTO ZIP code inside the **comparison window**
of a sale, one-, two- and three-family together. Their median price is the bar the
**label** is measured against. With fewer than **20** comparison sales the sale
gets no label and is left out.
_A3 used the same neighbourhood + building class category with at least 5; A4
switched to the course rule so the reference counts match, and because the ZIP
comes from PLUTO it can also be found from an address in A5._

**Above-median** / **label**
1 when the sale's price is above the median price of its **comparison sales**, else 0.
The model predicts this. _Avoid_: target class, positive, expensive.

**Listing agent**
The user: the agent who prices and lists a 1–3 family house in Queens for its
seller. Uses the **above-median** class and probability to set the list price.
_Avoid_: realtor, broker, user (too vague).

**In-scope house**
A 1–3 family house in Queens (sales building class categories 01, 02, 03) whose
**BBL** joins to PLUTO 24v2, whose PLUTO class is a house (A*, B*, C0, S0–S2) and
which is not a **shared lot**. Condos, co-ops and lots PLUTO lists as vacant land
or other uses are out of scope.

**Shared lot**
One tax lot holding many houses, so PLUTO's facts describe the whole group, not
the house sold (PLUTO class A8, e.g. Breezy Point). Out of scope.
_Avoid_: duplicate (its sales are different houses, not repeats).

**Exact duplicate**
Two sales records with the same **BBL**, sale date, address and price. Keep one.

**Cut-off**
The probability above which the class is 1. Set above 0.5 because overpricing
is the worse mistake for a **listing agent**; chosen on the **development window** only.
_Avoid_: threshold (fine in code, but say cut-off in writing).

**Share of 1s**
The fraction of rows whose **label** is 1. Checked overall and per **split**.

**Training row**
One **eligible sale**: the **lot**'s PLUTO facts plus features built from the **sale date**, with its **label**.

**Prediction-time feature**
A feature that can be built from only an address and a date, using PLUTO 24v2
and the calendar. Anything else is a **leak**.

**Leak**
Information in a feature that would not be known at prediction time, such as the
sale's own price. A leak makes validation scores look better than real use.

**Development window**
January–June 2025. All fitting, tuning and cross-validation happen here.

**Holdout**
July–December 2025. Scored once, at the end of A4, with the chosen model.
_Avoid_: test set (ambiguous with CV folds).

**Split**
Either the **development window** or the **holdout**. Never a random split.

**Benchmark**
The simple rule every model must beat (see `A3.md` Part 3).

**Drift**
A change between the data the model was built on and the requests it serves,
seen through PSI on features or a moving **share of 1s** predicted.
