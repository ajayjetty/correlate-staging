# Build 7: anomaly detection (status 2026-12-05): CLOSED, "finds empty days; weak otherwise"

Branch `build/b07-anomaly`, cut from Correlate `v2` at df06b7e. Two fix attempts were made and both failed; the code is
the same as `v2` (reverted). The branch adds only records: criteria, scripts, scored results and this file.

## What it does

Flags days that look wrong in a daily series (spend, sales, units, orders). Each day is compared with the same weekday
in the 8 weeks before it, as a ratio; a day more than 5 spreads away is flagged. An empty open day is always flagged;
a weekday that is usually closed is not judged. Uses only the past. Command: `correlate anomalies daily.csv --out folder`
(lists flagged days and writes a report page). Code: `src/correlate/anomaly.py`; tests: `tests/test_anomaly.py`.

## Where it stands

| Step | Result | Source |
|---|---|---|
| Made-up data, runs 1 and 2 | Failed (false flags 17.2, then 2.57 per 1,000; bar 2) | docs/V2-CRITERIA.md |
| Made-up data, run 3 (seeds 19201 to 19220) | Passed: 1.24 per 1,000, spikes of 8 caught 99.6%, shifts within 3 days 395 of 400 | docs/V2-CRITERIA.md |
| Method changed for real sales (ratios, closed weekdays, empty days), made-up recheck seeds 19401 to 19420 | Passed: 1.15 per 1,000 | docs/V2-CRITERIA.md |
| **Real data**: UCI Online Retail II, held-out year 2010-12-01 to 2011-12-09, marks committed first, read once (2026-12-04) | **Failed 3 marks.** Orders: 2.3% of days flagged (mark 2%) and "same weekday last week" caught more (61% against 56%). Units: the reversed giant order of 18 Jan 2011 not flagged. Met: all 16 empty open days flagged in each series; revenue and units within 2% and narrowly beat the simple rule | docs/V2-CRITERIA.md, quality/real-sales-held.txt |

The real-data proof is already done, and failed. That held-out year is used up: any further change needs other real data.
PROJECTS-STATUS.md row 7 ("passed on its third run, made-up data only") is out of date on this point.

## Tested today (2026-12-05, this worktree, free, through run-heavy.sh)

- `sh scripts/check.sh`: ruff, format, vulture all clean; 136 tests passed; 17 of 17 breaks caught (one is "an empty open day is not flagged"). Rerun after both reverts, same result.
- Old code on the unused V3 seeds 25001: 1.39 false flags per 1,000, spikes of 8 caught 99.1%, shifts within 3 days 386 of 400: PASS.
- `scripts/anomaly_sweep.py 19201` on the current code: 1.32 false flags per 1,000, spikes of 8 caught 98.7% (3,948 of 4,000), spikes of 3 16.6%, shifts within 3 days 383 of 400: PASS. These differ from the run-3 figures above because the method changed after run 3 (the real-sales changes). These seeds were seen before, so this is a reproduction, not a new proof.

## Real data on this computer, checked for a second proof

None is suitable. A fair proof needs daily spend, transactions or metrics with the wrong days marked by someone other than this build.

| Data on disk | Why not |
|---|---|
| Online Retail II (Correlate-Packs-data/retail, raw-retail, retail2; Correlate-data/retail) | The held-out year is used; retail2 is the same shop |
| Online Retail (OJ-Research/.data/online-retail.zip) | A subset of the same shop and years |
| Default of credit card clients, German credit, lending | One row per customer, not a daily series; no marked wrong days |
| UCI SECOM, AI4I 2020 | Factory sensor records labelled pass/fail, not daily spend or counts |

## Why the 3 marks failed (2026-12-05, practice year only; full table in docs/V2-CRITERIA.md)

`scripts/anomaly_diagnosis.py`, output in `quality/anomaly-diagnosis-practice.txt`.

| Mark | Cause |
|---|---|
| Orders flagged on 2.3% of days | Season: the 8-week usual trails the autumn rise (orders run 1.18 to 1.29 times usual in Sep to Nov). Christmas wind-down not in any 8-week history. The mark also counts every flag as wrong (no list of truly wrong days) |
| Cuts to a third caught less than "same weekday last week" | Same season lag: cuts caught 29% in Sep to Nov against 50% in Feb to Aug |
| 18 Jan 2011 giant order missed | Empty days (closures) enter the history as infinite deviations and widen the band for 8 weeks: units must reach 5.24 times usual after a closure against 4.06 without. 18 Jan is 2 to 3 weeks after the Christmas closure. Mixed with season, so an association |

Fix written down with its pass marks before any code: leave empty open days out of the history; scale the usual by the last 7 open days' level. Christmas stays unhandled.

## Attempt 1: the fix, scored once (2026-12-05): failed, reverted

Built at d9014fd, scored once on unused seeds 19601 to 19820, no tuning after (`quality/anomaly-fix-scored.txt`):

- Failed: clean false flags 2.64 per 1,000 (bar 2); rises during a rising season caught 63.2% (bar 90%; the old code got 87.9%).
- Passed: spikes of 8 caught 98.4%; a 30% shift flagged within 3 days in 369 of 400; a spike after a closure caught 98.5% (the old code got 99.0%, so the closures change made no measurable difference on made-up data); drops during a rising season caught 93.5% (the old code got 79.2%).
- Cause, read after scoring: the usual now follows the level, but the spread is still measured against the lagging weekday median, so rises fall inside a band that is too wide. The level factor also adds noise that the spread does not count.
- Reverted at 5d64209. The branch tip is the code as before the fix: 136 tests pass, 17 of 17 breaks caught.

**The benefit of any fix on real sales is unproven until a labelled real set exists.** The Numenta benchmark is skipped: its data has no licence of its own, and it has too few labelled windows.

## Attempt 2 (V3, the final declared attempt), scored once (2026-12-05): failed, reverted

- Change: the spread measured around the same level-adjusted usual, over the last W judged days (until M exist, the old spread). Criteria, development seeds (26001, 26101, 26201) and scored seeds (25001, 25101, 25201) written at 7dd94a6, before any code.
- Settings chosen on development seeds only: no setting met every bar; W = 84, M = 14 had the smallest worst miss (tied with M = 28, broken by fewer false flags). Frozen at 0470b31.
- Scored once (`quality/anomaly-v3-scored.txt`), against the old code on the same seeds: spikes of 8 caught 79.8% (old 99.1%); shift within 3 days 45.0% (old 96.5%); spike after a closure 87.0% (old 99.0%); rises in a season 56.5% (old 87.2%). Passed: false flags 0.20 and 0.25 per 1,000; drops in a season 96.7%.
- Cause, read after scoring: the spread now counts the usual's own error, so it is wider; with the limit at 5, spikes of 8 noise widths stay inside the band. The level factor absorbs a lasting shift within about four days.
- Reverted. Row 7 stops, as declared before the attempt.

| Attempt | What changed | Result |
|---|---|---|
| 1 | Empty days out of the history; usual follows the last 7 days | Failed: false flags 2.64 per 1,000, rises in a season 63.2% |
| 2 (final) | Plus the spread measured around that usual | Failed: spikes 79.8%, shifts 45.0%, closures 87.0%, rises 56.5% |

**The benefit of any change on real sales is unproven until a labelled real set exists.**

## Numenta Anomaly Benchmark (read only, nothing downloaded)

- Licence: the repository is MIT ("Copyright 2014-2024 Numenta Inc."), commercial use allowed with the notice kept. No separate licence for the data; the MIT grant names "the Software" and does not say it covers the data. Subsets come from third parties (AWS CloudWatch, NYC Taxi and Limousine Commission, Minnesota DOT, Twitter mentions, an unnamed ad exchange) with no terms stated for them.
- Size: 58 CSV files, 9,583,432 bytes; labels file 15,359 bytes; whole repository about 85.5 MB.
- Address: `https://github.com/numenta/NAB` (labels at `https://raw.githubusercontent.com/numenta/NAB/master/labels/combined_windows.json`).
- Fit for this build: poor. Series are minutes or hours long, spanning days to weeks. Only nyc_taxi (30-minute data, about 215 days estimated), ambient_temperature (at least 127 days) and machine_temperature (about 100 days, borderline) are long enough for a daily check after 8 weeks of history, holding between 4 and 7 labelled windows after day 56 in all. Too few to pass or fail a mark.

## What is next

Nothing on this build. Build 7 is recorded as "finds empty days; weak otherwise" (KNOWN_ISSUES.md already says to treat no flag as no news). A real proof would need daily spend, sales or counts with the wrong days marked, over a year or more; none is on disk.

## Only Ajay can decide

- Whether build 7 is ever reopened, which would need labelled real daily data first.
