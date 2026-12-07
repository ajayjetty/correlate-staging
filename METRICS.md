# Metrics

Every measured result, with its date, data, baseline and pass or fail against the rule written before the run. Failures stay listed. The rules and full figures are in [docs/V2-CRITERIA.md](docs/V2-CRITERIA.md); each script named here reproduces its line.

## Real data

| Date | What | Data | Baseline | Result | Rule |
|---|---|---|---|---|---|
| 2026-12-04 | Why did the number move (`why-moved`) | UCI Online Retail II, Dec 2010 to Nov 2011, held out | Nothing changed: ranges should contain 0 | 220 to 228 of 240; planted 10% price rise found 218 of 240 | **Pass** (216) |
| 2026-12-04 | Days that look wrong (`anomalies`) | Same shop, daily revenue, units, orders | "Same weekday last week", flagging as many days | Empty days 16 of 16; orders flagged 2.3% of days; lost to the simple rule on orders (56% against 61%); missed one of two known giant orders | **Fail** (3 marks) |
| 2026-12-04 | Customer value (`value --season`) | Same shop, fitted to 2011-06-10, judged on 26 weeks | Last 26 weeks; past spend | Purchases 9,230 expected, 7,768 happened, outside the range; miss 1.114 against 1.004; ranking +0.005 to +0.021 over past spend | **Fail** (2 marks) |
| 2026-12-04 | Test result (`test-result`) | RAND Health Insurance Experiment (public domain) | Random halves of one group | Paying group 1.07 fewer visits a year (0.84 to 1.30); halves contain 0 in 940 of 1,000 | **Pass** |
| | Promotion (`promotion`) | None on this computer | | Not tested | Blocked on data |

The main study (`correlate run`) has not been proven on real records here. The Correlate Packs lane ran it on the same shop: AUC 0.728, not better than purchase count alone (0.738).

## Made-up data with planted answers

| Date | What | Seeds (unused before the run) | Result | Rule |
|---|---|---|---|---|
| 2026-11-29 to 12-04 | Main study, interval coverage | 530 data sets | 1,999 of 2,120 (94.3%) | Not claimed as 95% |
| 2026-11-30 | Worked example, planted effects | 3001 to 3030 | Every planted effect 30 of 30; webinar placebo wrongly "effect found" 3 of 30 | Pass, two checks at the limit |
| 2026-12-04 | Finished analyses in the report | 33001 to 33020 | Done 20 of 20; planted 20 of 20; placebos at most 2 of 20 | Pass |
| 2026-12-04 | Records to check first | 34001 to 34005, 7 planted problems | Clean lists nothing; each problem listed alone | Pass |
| 2026-12-04 | Random intercept | 23001 to 23300 | 1,143 of 1,200, but the plain model gives 1,142 | Pass, and no use here |
| 2026-12-04 | Anomalies, made-up | 19401 to 19420 | 1.15 false flags per 1,000 days; big spikes 98.7% | Pass (third method) |
| 2026-12-04 | Why did it move, made-up | 18801 to 18900 | No change: 94 and 94 of 100 | Pass |
| 2026-12-04 | Customer value, made-up | 21001 to 21100 | Totals within 5% in 78 of 100 | **Fail**; later range 95 and 96 of 100, pass |
| 2026-12-04 | Test and promotion, made-up | 20001 to 20500 | 95 to 97 of 100; drifting groups warned 89 of 100 | Pass |
| 2026-11-29 | Effects that differ by group | 12001 to 12040 | Found 28 of 40 | **Fail** (34) |

## Code checks (2026-12-06)

`sh scripts/check.sh`: lint and format clean, **141 tests pass** in about a minute, **17 of 17** deliberate breaks turn a named test red.
