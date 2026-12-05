# Build 7: anomaly detection (status 2026-12-05)

Branch `build/b07-anomaly`, cut from Correlate `v2` at df06b7e. No code changed on this branch.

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

- `sh scripts/check.sh`: ruff, format, vulture all clean; 136 tests passed; 17 of 17 breaks caught (one is "an empty open day is not flagged").
- `scripts/anomaly_sweep.py 19201` on the current code: 1.32 false flags per 1,000, spikes of 8 caught 98.7% (3,948 of 4,000), spikes of 3 16.6%, shifts within 3 days 383 of 400: PASS. These differ from the run-3 figures above because the method changed after run 3 (the real-sales changes). These seeds were seen before, so this is a reproduction, not a new proof.

## Real data on this computer, checked for a second proof

None is suitable. A fair proof needs daily spend, transactions or metrics with the wrong days marked by someone other than this build.

| Data on disk | Why not |
|---|---|
| Online Retail II (Correlate-Packs-data/retail, raw-retail, retail2; Correlate-data/retail) | The held-out year is used; retail2 is the same shop |
| Online Retail (OJ-Research/.data/online-retail.zip) | A subset of the same shop and years |
| Default of credit card clients, German credit, lending | One row per customer, not a daily series; no marked wrong days |
| UCI SECOM, AI4I 2020 | Factory sensor records labelled pass/fail, not daily spend or counts |

## What is next

1. Get labelled real data (needs Ajay's yes for any download, through the controller). Candidates, each public: Numenta Anomaly Benchmark (real series with marked anomaly windows, includes ad spend and click series), Yahoo S5 A1 (real traffic with marked anomalies; needs a Yahoo licence request). Pass marks are written before either is opened.
2. Or keep the build as it is, with the known issue stated: it finds missing days and little else on uneven sales (KNOWN_ISSUES.md).

## Only Ajay can decide

- Whether to download a labelled data set (which one), or to accept build 7 as "finds empty days; weak otherwise".
- No paid test is needed for this build: it has no model calls.
