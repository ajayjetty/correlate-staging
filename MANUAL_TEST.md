# Owner's hand test for V1

About 30 minutes. Write anything odd into `KNOWN_ISSUES.md`, or tell the build session.

## 1. From a clean clone (5 minutes)

```bash
git clone https://github.com/ajayjetty/correlate-staging.git /tmp/correlate-test
```

```bash
cd /tmp/correlate-test && python3 -m venv .venv && .venv/bin/pip install -e .
```

```bash
.venv/bin/correlate demo
```

Expect: the last two lines say "13 of 13 found-or-placebo checks passed" and "4 of 4 intervals contain the planted value".

## 2. Read the report (10 minutes)

Open `correlate-demo/report.html`.

- Does "In short" make sense to someone who is not a statistician?
- Is every chart titled, are both axes labelled, and does each have a caption under it?
- Does anything outside "Cause questions" say or imply a cause? It should not.
- Under the discount question: are the assumptions printed, and is the plain comparison shown beside the adjusted one?
- Switch your computer to dark mode and reload. Is everything still readable?
- Make the browser narrow, like a phone. Does anything run off the side, apart from wide tables that scroll?

## 3. Break it on purpose (5 minutes)

```bash
.venv/bin/correlate example /tmp/ex
```

Then edit `/tmp/ex/study.json`, one change at a time, and run `.venv/bin/correlate check /tmp/ex/study.json` after each:

- set `"last"` under `snapshots` to `"2026-12-01"`: expect a message that the window runs past the data;
- rename `"left_on"` to `"left"`: expect the message to name the missing column and list the real ones;
- add `"colour": 1` at the top level: expect "unknown field(s) in the study file: colour".

Each should be one plain sentence, with no Python error trace.

## 4. Your own records (10 minutes, optional but the real test)

Export a small, safe set of records you are allowed to use: one row per customer with a start date, a table of dated events, and a table of dated outcomes. Copy `/tmp/ex/study.json`, change the file and column names, then `check` and `run` it. Note what was confusing in the study file and whether the report says anything you know to be wrong.

## Done

Tell the build session "hand test done" with what you found. Then V1 can be tagged `v0.1.0`.
