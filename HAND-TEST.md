# Hand test: Correlate V1

Five cases, about 15 minutes, on a Mac with Python 3.9 or newer. For branch `v2` only (`main` has its own copy with other figures). Cases 1, 3, 4 and 5 were run on 2026-11-30 in this folder, not from a fresh clone; the wording in case 2 is checked by a test, not by eye. Made-up data only.

Write what you see in the last column. Anything that differs is a finding: tell the build session, or add it to `KNOWN_ISSUES.md`.

## Set up (2 minutes)

```bash
git clone -b v2 https://github.com/ajayjetty/correlate-staging.git ~/correlate-test
```

```bash
cd ~/correlate-test && python3 -m venv .venv && .venv/bin/pip install .
```

Expected: the install ends without an error line. A warning that pip is out of date is fine.

## The cases

| # | What you do | What you should see | What you saw |
|---|---|---|---|
| 1 | Run `.venv/bin/correlate demo` | It finishes in under a minute. The last two lines are "13 of 13 found-or-placebo checks passed." and "4 of 4 intervals contain the planted value. ..." | |
| 2 | Open `correlate-demo/report.html` in a browser and read "In short" and "What moves with the outcome" | Every line in "In short" about a link ends with "A link, not a cause." The chart has a title, a labelled bottom axis and a caption under it. No sentence outside "Cause questions" says a feature causes or drives leaving | |
| 3 | In the same report, scroll to "Cause questions" | The discount question says "effect found, survived the tests", lists three written assumptions, says what "treated" means, shows an adjusted odds ratio of 0.50 and a plain comparison of -2.29 points, and a table of three tests all marked "yes". The webinar question says "no effect found" | |
| 4 | Run `.venv/bin/correlate example ~/correlate-test/ex`, then open `~/correlate-test/ex/study.json`, change `"left_on"` to `"left"`, save, and run `.venv/bin/correlate check ~/correlate-test/ex/study.json` | One line, no Python error trace: "correlate: outcome table (cancellations.csv): column(s) not found: left. Columns are: customer_id, left_on". Change it back to `"left_on"` and run check again: it ends with "The study file and data are usable." | |
| 5 | In `study.json`, set the `"last"` date under `"snapshots"` to `"2026-12-01"`, save, and run the same check command | One line: "correlate: the last snapshot (2026-11-11) plus the 30-day horizon runs past the last date in your data (2026-02-13). ..." It refuses rather than counting unknown outcomes as "did not happen" | |

## Also worth a look, if you have time

- Switch the Mac to dark mode and reload the report: everything should stay readable.
- Make the browser window narrow, like a phone: nothing should run off the side, except wide tables, which scroll.

## When you are done

Tell the build session "hand test done", with your findings. If there are none, V1 is tagged `v0.1.0` in the private repository. Publishing is a separate yes.
