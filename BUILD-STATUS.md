# Build 10: customer segments and lifetime value (status 2026-12-05): OPEN, "ranking works; purchase count does not"

Branch `build/b10-segments-ltv`, cut from Correlate `v2` at df06b7e. No code change yet; this file is the only addition.

## What it does

Says which customers are worth the most over the next 26 weeks. From one row per purchase (customer, date, amount) it
fits repeat buying (each customer buys at their own rate and may stop for good after any purchase; Fader, Hardie and Lee
2005, "BG/NBD") and spend per purchase (gamma-gamma, Fader and Hardie 2013 note) on the past, then gives per customer:
chance still active, expected purchases, expected spend; and for the whole book: a 95% range for total purchases and for
total spend. `--season` lets time run faster in busy months (option, off by default).
Command: `correlate value purchases.csv --out folder` (writes a report page). Code: `src/correlate/value.py`;
tests: `tests/test_value.py`; made-up checks: `scripts/value_sweep.py`, `scripts/totals_sweep.py`.

What it does not do: it does not reliably say how many purchases will happen on real data (see below).

## Where it stands

| Step | Result | Source |
|---|---|---|
| Made-up data, seeds 21001 to 21100 (3,000 customers, 52 weeks fitted, 26 judged) | Parameters: true r, alpha, a, b inside the 95% range in 95, 90, 94, 98 of 100 (bar 88 to 99): PASS. Top 10% by predicted value: 100 of 100: PASS. Summed purchases within 5%: 78 of 100 (bar 90): **FAILED**, stays failed | docs/V2-CRITERIA.md |
| Diagnosis, seeds 21201 to 21230 | Model not off: predicted over actual 1.0052 (spread 0.051). The true model itself was within 5% in only 25 of 30, so the bar asked more than any model can give | docs/V2-CRITERIA.md |
| Range for the totals, marks committed first, unused seeds 21301 to 21400 | Range held what happened in 95 of 100 for purchases and 96 of 100 for spend (bar 88 to 99): PASS | docs/V2-CRITERIA.md, scripts/totals_sweep.py |
| **Real data**: UCI Online Retail II, fitted before 2011-06-10, judged on the 26 weeks to 2011-12-09, marks committed first, with `--season` | **Failed 2 marks.** Purchases expected 9,230 (range 8,957 to 9,507), happened 7,768: 19% too high. Average miss per customer 1.114, worse than "same as the last 26 weeks" (1.004). Met: spend range 4.27 to 4.77 million, happened 4.41; the top tenth held 63.8% of later spend against 62.4% ranked by all past spend (gain +0.005 to +0.021) and 61.7% by recent spend (gain +0.008 to +0.036) | docs/V2-CRITERIA.md |

Plainly: the ranking of who is worth most is a small real gain on real data, and the spend range held. The count of
purchases is not to be relied on. Without `--season` the purchase total was 2% too low, but that figure was seen only
after scoring and is not a pass.

The held-out real window is used up. It was also not fresh before the run: the Correlate Packs lane had scored repeat
buying on the same shop and years. Any fix needs other real purchase data for its proof.

## Tests

`sh scripts/check.sh` (ruff, format, vulture, pytest, breaks). Not rerun in this worktree yet: the Mac was over its
memory limit on 2026-12-05. Counts will be recorded here from the first run, through run-heavy.sh.

## What is next

1. Write down the cause of the 19% purchase overshoot from the practice year only, then a declared fix with its pass
   marks, committed before any code.
2. Find real purchase data with customer ids that this project has not scored (the Online Retail years are used).
3. Score the fix once on that data, only when memory is under 55%, through run-heavy.sh. Free checks only.

## What only Ajay decides

- Whether a paid run is ever used (none planned).
- Any download of new real data, if none suitable is on disk.
- Publishing anything outside the private repo.
