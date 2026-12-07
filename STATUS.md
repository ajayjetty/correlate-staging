# STATUS

Updated: 2026-12-06. Measured results: [METRICS.md](METRICS.md). Tests: 141 pass, 17 of 17 breaks caught (`sh scripts/check.sh`). Private staging repository: `ajayjetty/correlate-staging`. Nothing is published.

## Progress by version

| Version | Tasks | Ticked | Gate |
|---|---|---|---|
| **V1** (December 2026) | 1 to 20 | 18 of 20 | **NOT PASSED: this is the version being worked on.** Open: 19 (owner's hand test), 20 (tag, waits for 19) |
| V2 (January to March 2027) | 21 to 35 | 0 | not started |
| V3 (April to August 2027) | 36 to 50 | 0 | not started |
| V4 (September to November 2027) | 51 to 62 | 0 | not started |

Working on **V1** only. Every task a build session can do is done. See [VERSIONS.md](VERSIONS.md) and [quality/EVIDENCE.md](quality/EVIDENCE.md).

## What exists

- The engine (`src/correlate`), the `correlate` command (`demo`, `run`, `check`, `example`, `packs`), the HTML report, the pack boundary.
- The worked example on made-up data: 13 of 13 found-or-placebo checks on the demo seed; over 30 unused seeds: every planted effect found 30 of 30; intervals contain the planted value 111 of 120; the webinar placebo wrongly got "effect found" in 3 of 30 ([quality/seed-sweep-v2.md](quality/seed-sweep-v2.md)).
- 84 tests in about 50 seconds; a break check that breaks the code in 10 places and sees a named test go red each time.
- **GitHub Actions (owner, 2026-12-03, replaces the 11-30 ban):** on, and runs on every push; one limit of 2,000 minutes a month across all projects. Push to `main` or a pull request only when a step is finished; branches such as `v2` push freely. Run `sh scripts/check.sh` on the laptop first. **On the owner's laptop (owner's permanent rule):** every build, test or script goes through `"$HOME/Desktop/Claude Projects/OpenJetty-work/heavy-slots/run-heavy.sh" correlate-<label> nice -n 10 <command>`: one heavy job on the whole Mac at a time, all lanes together at most half the CPU, 8 GB memory and power. pytest with 1 worker (the default here). No parallel sub-agents. The scripts in this repo do not call the wrapper, because it exists only on that laptop.

Before pushing to `main` or a pull request, run the desk's meter (`OpenJetty-plan/tools/actions-meter.py`); at 1,800 or more, stop and tell the desk. Not yet run from this session: the command was refused here, so the owner or desk runs it before any push to `main`.

## Adversarial review, 2026-11-24

Seven independent reviewers (statistics, leakage, honest wording, messy input, docs, pack boundary, test quality) each reproduced what they reported. 27 findings, all fixed, each with a test in `tests/test_review_findings.py` or `tests/test_cli.py`. The ones that mattered most:

- **A due date in the future hid unknown outcomes.** One open invoice due next month let snapshots run past the data, and their unknown labels were counted as "did not happen". The end of the data is now the latest event, outcome or payment, never a due or start date.
- **Two refutation tests could hardly fail.** They compared the average of 20 runs with a one-run limit. Each run is now judged; the limits are derived and written in `docs/METHODS.md`. An estimate carried by one entity now fails.
- **Yes/no features were reported per standard deviation** while worded as "being X". They are now yes against no.
- **Raw Python errors** on time-zone dates, an empty file, a wrong JSON type, a duplicated pack row, or an output path that is a file. Each is now one plain sentence and exit code 2. Day-first dates are refused instead of read as month-first.
- **Assumptions written as one string** were printed one letter at a time. They must now be a list.
- **`check` said "usable"** for a study `run` would refuse (a cause question on a missing feature, too few outcomes). Both now refuse the same way.
- **Tests that could not fail:** clustered errors, fitting on training rows only, the label window's last day. Each now has a test, and each is one of the 10 breaks.

The stricter cause tests first rejected the real discount effect on seed 12. The 80 percent limit was then raised to 1.5 standard errors, and seeds 1 to 20 rerun. Those seeds are not independent evidence for it; see `docs/V2-CRITERIA.md`.

## Branch `v2` (2026-11-29)

`main` is the hand-test build and has not changed since e204e70. The owner's desk asked for roadmap work before the V1 gate passed, so `VERSIONS.md` rule 1 is set aside on this branch only. The corrections to V1's claims are on `v2`; **`main` still carries the wrong ones** (D1 in the evidence, METHODS "not tuned", STATUS on the lookback rule).

Done: tasks 22 (hazard model, library only, not in the report), 26, 28; `entity.tenure`; `compare-cut`. Results against criteria written first: `docs/V2-CRITERIA.md`.

### Findings log, 2026-11-29

1. **Tenure.** Always added before. `entity.tenure: false` leaves it out (tested, with a placeholder-start drift case). The start date still decides who is counted.
2. **Designs that use the future to choose who is counted: the core could not detect or prevent this.** It cuts dated rows; it cannot see how tables were prepared. New: `correlate compare-cut` on two exports finds a future-chosen cohort, an outcome dated by what came later, and an attribute holding today's value (a test for each). It cannot prove a preparation clean, needs two exports, and does not compare packs. One export alone still cannot show it (kept as a test). Not prevented: undated attributes count as known at every snapshot; category levels and event kinds are read from the whole file.
3. **Own example, cohort:** not affected. All customers are listed; regenerated at step 30 it matches the full run at 24 of 24 moments.
4. **Own example, a future leak of another kind: yes.** No activity was recorded in a customer's leaving month, so snapshots off the 30-day grid saw the leaving coming (AUC 0.693 on grid, 0.804 shifted 15 days). Every reported V1 number used the grid, where this cannot enter. Fixed on `v2` (0.725, 0.715).
5. **V1 crash.** Unused seeds 1001 to 1040 crashed at 1019: `invoiced_amount` was exactly 60 times `seats`. In V1's reports these two placebos are one column, and their "all others held fixed" figures mean little. `v2` names such columns.
6. **Corrected example, 30 unused seeds:** passes its criteria, two exactly at the limit. Coverage 111 of 120 (92.5%). The webinar placebo was wrongly given "effect found" in 3 of 30: with the 100-seed run, 7 of 130 (5.4%): about one in twenty. Passing the refutation tests did not stop these.
7. **Numbers affected by 4 and 5:** nothing is public. In the private repository, `main`'s example report, README, seed sweep (20 of 20, 77 of 80) and HAND-TEST figures come from the first example, on seeds also used while adjusting it. HAND-TEST matches `main` and stays right for `main` only; `v2`'s docs were regenerated on 2026-11-30 from the corrected example.

Task 21 done (library only). Task 31 done. **Coverage is not resolved and 95% is no longer claimed:** 857 of 920 (93.2%) on 230 unused seeds. Late invoices and plan are biased low by the hidden trait (about a third of one interval's error); support tickets: 300 more seeds gave 279 covered, a small bias, and a spread ratio of 1.081 against a bar of 1.082 (too-small errors neither shown nor ruled out). Tasks 23, 24, 29 pass their criteria (library only). 30 passes, including the discount sweep (29 of 30; no more accurate than the existing estimates there). 25 passes (library only). **27 failed** (28 of 40, needed 34; underpowered bar, not changed). Open: 27 (owner: keep the bar, or a new one on fresh seeds), 33 (owner: which language, and a reader), 34 and 35 (owner). Proposed next: put 21 to 24, 29 and 30 in the report; explain coverage with more seeds and a small-sample correction tested on unused seeds. 32 not ticked. Proposed: apply `compare-cut` to pack features; optional dated attributes.

### Numbers on `main` that are affected (not changed there)

| Where on `main` | Figure | Problem |
|---|---|---|
| `quality/seed-sweep.md`, STATUS, TASKS 12, KNOWN_ISSUES, WORKED-EXAMPLE, EVIDENCE D2 | 20 of 20; 77 of 80 | Seeds also used while adjusting checks, example and one limit; `seats` and `invoiced_amount` count as two placebos but are one |
| README, MANUAL_TEST, HAND-TEST 1, TASKS 11, EVIDENCE C1 and L2 | 13 of 13; 4 of 4 | True of what `main` prints, but one set from that example, with the doubled placebo |
| `docs/example-report.html` | every figure | First example; "all others held fixed" for `seats` and `invoiced_amount` is close to meaningless |
| HAND-TEST 3 | 0.44; -2.65 | True of what `main` prints. The corrected example gives 0.50; -2.29 |
| STATUS, METHODS, EVIDENCE D1 | text | "Cost nothing", "not tuned", "written before": wrong |
| README "Planted effects are found" | claim | `main` crashes on at least one data set (seed 1019) |
| Not affected | HAND-TEST 4 and 5 | Same text on both branches |

The leaving-month leak itself does not enter `main`'s figures (all on the 30-day grid).

## How to pick this up (handover, 2026-12-03)

**Where:** private repo `ajayjetty/correlate-staging`. Two branches: `main` (V1 hand-test build, frozen at e204e70, do not merge into it) and `v2` (all later work). Everything is committed and pushed.

**Resume:**

```bash
git clone -b v2 https://github.com/ajayjetty/correlate-staging.git correlate && cd correlate
python3 -m venv .venv && .venv/bin/pip install --upgrade pip && .venv/bin/pip install -c requirements.lock -e ".[dev]"
sh scripts/check.sh                                   # lint, format, unused code, all tests, 10 breaks; about 1 minute
sh scripts/golden.sh > quality/golden-$(date +%F).txt # every planted-answer check, one core; about 40 minutes
python scripts/coverage_diagnosis.py 17001 0.0        # coverage test with the hidden trait off; about 5 minutes
python scripts/drivers_sweep.py 18701                 # why-did-it-move corrected checks; about 10 minutes
```

Before pushing to `main` or a pull request: run the desk's meter (`OpenJetty-plan/tools/actions-meter.py`) and stop at 1,800 minutes. Branch pushes cost nothing.

**Done and proven, on `v2`, 2026-12-03:**
- `sh scripts/check.sh`: passed in 59 seconds, 10 of 10 breaks caught.
- Golden checks (`quality/golden-2026-12-03.txt`), all as before: hazard 36 of 40; survival 185 of 200; doubly robust 39 and 37 of 40; levels 39 and 37; trend 39 of 40; month 40 then 3; discount 29 of 30; late payments 100, 95, 93, 100; demo 13 of 13. Task 27 still fails, 28 of 40.
- "Why did the number move?" (`src/correlate/drivers.py`): volume, mix, price, new and lost, each with a bootstrap interval; hand-worked case exact; 4 tests. Library only: not in the report or the command line.

**Finished after the handover:** the 100-seed sweep repeated its earlier counts exactly; the trait-off test is above.

**Open:**
1. Interval coverage about 93%: **cause found** (hidden trait; 382 of 400 with it off, 381 of 400 with it in the model). Not a bug, so not "fixed": reports now say so. 95% is still not claimed. Proposed: a random-intercept model.
2. Task 27 failed its bar (owner: keep it or set a new one on fresh seeds).
3. Task 33 needs a language and a reader (owner).
4. Why-did-it-move: **planted checks pass** after one correction made in the open (first run failed two checks that were wrong in themselves; corrected checks passed on unused seeds: 97 and 94 of 100, width ratio 1.41). Command `correlate why-moved` added and tested. No report page yet; not checked on real records.
5. `main` carries wrong claims and figures, listed above; the owner decides whether the hand test uses `main` or `v2`.
6. My saved notes on this computer still hold the 11-30 no-Actions rule; updating them was refused here.

**Row 12 moved to Correlate Packs (desk, 2026-12-04).** It was already built here before the move: the `readings` table is general core (sensors, scores, balances) and stays; the made-up fleet (`src/correlate/example_fleet.py`, `scripts/fleet_sweep.py`, `tests/test_fleet.py`) stays in core: the packs lane asked to keep it as an open demo (2026-12-04). When `v2` reaches `main`, that lane moves its equipment pack onto the `readings` table. Rows here now: 3, 7, 8, 10.

**Desk rows built 2026-12-04 (each: criteria first in `docs/V2-CRITERIA.md`, made-up data only, nothing run on real records):**

| Row | What | Command | Result |
|---|---|---|---|
| 3 | Why did the number move | `correlate why-moved sales.csv --before Q1 --after Q2 --out folder` | Passed after one correction made in the open; report page |
| 7 | Anomaly detection | `correlate anomalies daily.csv --out folder` | **Passed on the third run**, each run on new seeds (false flags 17.2, then 2.57, then 1.24 per 1,000; bar 2). Same generator throughout: noise that does not grow with the level may give more false flags |
| 8 | Test and promotion impact | `correlate test-result` and `correlate promotion` | Passed first run (95 to 97 of 100; drifting stores warned 89 of 100) |
| 10 | Segments and lifetime value | `correlate value purchases.csv --out folder` | **One check failed**: totals within 5% in 78 of 100. Diagnosis: the model is unbiased (1.005), and even the true model manages only 25 of 30, so the bar asked too much; not replaced after the fact. Parameters and ranking passed |
| 12 | Equipment failure | a study with a `readings` table (worked example `correlate.example_fleet`) | Passed first run: 50 of 50 on each check; ranking 0.997 of the best possible |

`sh scripts/check.sh`: passed, 116 tests, 11 of 11 breaks caught. Report pages for rows 8 and 10, and a 95% range for row 10's totals, were added later that day.

## Proof on real data (2026-12-04), marks committed first, held-out part read once

UCI Online Retail II, 2009 to 2011. Details and what was not fresh: end of `docs/V2-CRITERIA.md`. Rebuild: `scripts/real_prepare.py`, then `scripts/real_score.py`; the data stays outside the repository.

| Row | Result on real data |
|---|---|
| 3 why did the number move | **Passed.** Needs `--order` when an order covers several rows |
| 7 anomalies | **Failed** 3 marks. Finds empty days; otherwise about as good as "same day last week"; missed one of two known giant orders |
| 8 test result | **Passed** on a real randomised trial (health insurance, not retail) |
| 8 promotion | **Blocked:** no real promotion with a comparison group on this computer |
| 10 customer value | **Failed** 2 marks. Ranking slightly better than past spend; forecast of purchases unreliable |

**Random intercept (Open item 1):** built, passes its marks, makes no difference in the worked example, not in the report. Coverage on all 530 unused seeds is 94.3%, not 93%.

**Done 2026-12-04:** tasks 21 to 24, 29 and 30 are in the main report, with the real-data results above stated as measured (`scripts/report_sweep.py`, passed). Old figures unchanged. Group differences (task 27) stay out: that check failed.

**Also done:** task 32 (17 of 17 deliberate breaks caught) and task 37 (tables from a local SQLite database, read-only), 48 (problems in the records listed before results) and 44 (a pack can state the versions it works with). 136 tests.

**Also done:** tasks 39 and 40, `correlate setup <folder>`: a page on this computer, suggestions from what columns hold, tried in a browser at desktop and phone width.

**Next:** task 41, a guide to exporting from common systems. Needs an install, so waits for the owner: 36 (Parquet). Rows 7 and 10 need a different real data set before any new attempt counts. Merging `v2` into the hand-test `main` is the owner's.

## Owner list for V1

1. **Hand test** (task 19) with [HAND-TEST.md](HAND-TEST.md): 5 cases, about 15 minutes, each expected result checked from a fresh clone. The longer [MANUAL_TEST.md](MANUAL_TEST.md) is optional. Then tag `v0.1.0` (task 20).
2. **Python 3.9 or not.** Dependabot's pull requests raise minimum versions that would drop 3.9, and a pytest advisory can only be fixed on 3.10 or newer. Keep 3.9 (leave those pull requests open) or move to 3.10.
3. **A yes to install and run** `gitleaks` (H1) and an accessibility checker on the report (M1).
4. **Name sweep** against the word list kept outside the repository (H4).
5. **Agree** the checks set aside as not applying in [quality/EVIDENCE.md](quality/EVIDENCE.md) (no model, no accounts, no server).

## Decisions taken without asking

- **Python, not TypeScript.** The statistics libraries that matter here (statsmodels, scipy) are Python. Same choice as the Inbox analysis notebooks.
- **No DoWhy dependency.** The three refutation tests DoWhy offers are written directly in `src/correlate/causal.py` (about 160 lines), so the package has four dependencies and no heavy install. The method is named in `docs/METHODS.md`.
- **An entity is counted only after a full lookback window.** Without this, new customers look quiet only because they are new. CORRECTED 2026-11-29: an earlier version said this fixed a false effect on the webinar placebo. It did not: the estimate stayed at -0.137 (interval excluding zero) after the change. Other seeds suggest chance.
- **The example's discount goes mostly to basic-plan customers,** not to customers with few logins. With logins as the rule, the adjustment could not fully see it and the estimate came back at about -0.5 against a planted -0.7: an honest result, but a worked example should show the method working when its assumption is true. The login version is described in `KNOWN_ISSUES.md` as the hidden-trait issue.
- **The demo exits non-zero only on a found or placebo failure,** not on an interval miss, because a correct 95% interval misses one time in twenty.
- **CI uses Ubuntu 24.04,** because newer images no longer carry Python 3.9.
