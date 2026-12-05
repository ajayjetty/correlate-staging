# Build 3: why did the number move (status 2026-12-05)

Worktree `OpenJetty-work/builds/b03-number-moved`, branch `build/b03-number-moved`, cut from Correlate `v2` at df06b7e.
Parent lane: Correlate. Controller: "Project recovery and reconstruction".

## What it does

Splits a change in revenue or cost between two periods into four parts: volume (more or fewer units), mix (a different
share of segments), price (a different price per unit) and new or lost segments. Each part has a 95% range, so a part
that could be chance is marked as such. It describes what was sold; it does not say why prices or volumes changed.

- Library: `src/correlate/drivers.py` (`split`, `why_moved`).
- Command: `correlate why-moved sales.csv --before Q1 --after Q2 [--order invoice] --out folder` writes
  `why-moved.html` and `why-moved.json`.
- Tests: `tests/test_drivers.py`; checks on made-up data: `scripts/drivers_sweep.py`; real data:
  `scripts/real_prepare.py` then `scripts/real_score.py <folder> held moved`.

## Where it stands

The real-data proof listed as the next step in PROJECTS-STATUS.md **already ran and passed on 2026-12-04**, in the
Correlate lane (marks and frozen code committed first in 8822f87, held-out part scored once, results in 2c70e20).
PROJECTS-STATUS.md still says "made-up data only"; that row is out of date.

Real data: UCI Online Retail II (CC BY 4.0), UK online shop, held-out part 2010-12-01 to 2011-12-09, on disk at
`~/Desktop/Claude Projects/Correlate-data/retail/` (outside every repository).

| Mark (docs/V2-CRITERIA.md) | Needed | Measured 12-04 |
|---|---|---|
| 240 random halves of a month's orders: each range contains 0 | at least 216 | volume 225, mix 228, price 220, new and lost 222, change 223 |
| Prices raised 10% in one half: price range contains the planted amount | at least 216 | 218 (and more than chance in 156) |

Read plainly: built to be right 95% of the time, the ranges were right 92% to 95% of the time on real sales, so a
little narrow. Rows of one order must be grouped (`--order`); without it the ranges are too narrow.

## Tested in this worktree (2026-12-05)

- `sh scripts/check.sh` (lint, format, unused code, 136 tests, deliberate breaks): passed, 17 of 17 breaks caught, 66 s.
- `drivers.py`, `real_prepare.py` and `real_score.py` are unchanged since the frozen commit 8822f87.
- Reproduction of the held-out score from this worktree (`real_score.py ... held moved`, seeded, 10 min 12 s through
  run-heavy.sh): identical to the 12-04 record, line for line (volume 225, mix 228, price 220, new and lost 222,
  change 223 of 240; planted price 218, more than chance 156). This repeats a score already read; it is not a new attempt.

## Second real data set (2026-12-05): passed

Open e-commerce 1.0 (`amazon-purchases.csv`, 5,027 US Amazon users, CC0), scored once with the script frozen before
the download (54deb2f). 62 months, 248 random halves: ranges contain "no change" in 232 to 240 (mark 224); planted 10%
price rise contained in 231 (mark 224), seen as more than chance in 240. Output: `quality/real-amazon-held.txt`.
Build 3 has now passed on two real data sets from two different businesses.

## Next

1. Fix the PROJECTS-STATUS row 3 status to "Passed on real sales (UCI Online Retail II, 12-04)" (controller's file).
2. This held-out part is used. Any change to the method now needs a second real data set to prove it. Wanted: real
   line-level sales (order, item or segment, units, amount, date) from a different business, ideally one with a known
   price change, licensed for commercial use. None found on this computer: the other retail files on disk are copies
   of the same UCI set.
   **Ready (12-05):** a second-data-set test on Open e-commerce 1.0 (`amazon-purchases.csv`, 313 MB, CC0, Harvard
   Dataverse file 7616235), the same download builds 4 and 5 are waiting on. Marks and frozen script committed before
   download (end of `docs/V2-CRITERIA.md`, `scripts/real_score_amazon.py`); the script ran end to end on a small
   made-up file in the documented column layout. Runs once the file is on disk:
   `PYTHONPATH=src .venv/bin/python scripts/real_score_amazon.py <path to amazon-purchases.csv>` through run-heavy.sh.
   The file has no order number, so one person's rows on one day are taken as one order.
3. Ranges run slightly narrow (92% to 95%). Not claimed as 95%; the report already says what was measured.

## Only Ajay can decide

- Whether row 3, now passed on two real data sets, is called proven.
- Merging Correlate `v2` into the hand-test `main` (unchanged from the Correlate lane's list).

No paid run is needed for this build: it calls no model.
