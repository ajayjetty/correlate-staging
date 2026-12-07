# Architecture

Correlate is a Python package with one entry point, the `correlate` command. It reads CSV files named in a study file, and writes a report page and a results file (JSON). It stores nothing else, opens no network connection and calls no model.

## The path of one run

1. `config` checks the study file.
2. `history` reads and checks the tables, and hands out views of the past.
3. `panel` makes snapshots: who is counted, features from the view, labels from after, the time split.
4. `stats` measures links and scores the later period; `causal` tests the cause questions.
5. `report` and `charts` write the report page; `run` also returns every number as a results file.

| File | What it does |
|---|---|
| `src/correlate/cli.py` | The command line: `demo`, `run`, `check`, `example`, `packs`. Turns a `StudyError` into a plain message and exit code 2 |
| `src/correlate/config.py` | Reads and checks the study file into typed, frozen dataclasses. The only place the study file's fields are read |
| `src/correlate/history.py` | Reads each CSV once, checks ids, dates and numbers. `view_before(t)` returns only what was known before `t`: the leakage guard |
| `src/correlate/features.py` | Built-in feature builders. Each takes a view and returns one row per entity |
| `src/correlate/packs.py` | The pack boundary: the `Pack` type, discovery through the `correlate.packs` entry point group, and checks on a pack's output |
| `src/correlate/panel.py` | Snapshot moments, who is counted at each, features from the view, labels from after the moment, and the train and test split with the gap dropped |
| `src/correlate/stats.py` | Logistic regression with entity-clustered errors, Benjamini-Hochberg, single-feature links in both periods, the all-features model, and its score on the test period |
| `src/correlate/setup.py` | The setup page served on this computer: forms, column suggestions from what columns hold, the cut before saving |
| `src/correlate/records.py` | Problems in the records (repeats, gaps, odd dates), listed before any result |
| `src/correlate/more.py` | The further analyses in the report (time to the outcome, activity trends, the month held fixed, more on cause questions), or why one could not be done |
| `src/correlate/causal.py` | Cause questions: adjusted estimate, weighting estimate, overlap, refutation tests, verdict |
| `src/correlate/run.py` | One study start to finish; returns the results as plain data |
| `src/correlate/report.py` | The HTML report from the results; the check of a run against planted answers |
| `src/correlate/charts.py` | SVG charts as text: forest plot, curve, calibration points, estimates around zero |
| `src/correlate/example.py` | The made-up business with planted effects, its study file and its planted answers |
| `scripts/seed_sweep.py` | Runs the example over many seeds and counts how often each check passes |

## Rules the code keeps

- **One way in to the past.** Feature code, built in or from a pack, receives a `View`. It never receives the full tables. `tests/test_leakage.py` deletes every record after a date and checks features before it do not change.
- **One reader of the study file** (`src/correlate/config.py`) and **one reader of the data** (`src/correlate/history.py`).
- **Nothing is filled in.** A blank feature, an unknown id, a bad date or a label window past the data stops the run with a message.
- **The core never imports a pack.** `tests/test_boundary.py` reads every import in `src/correlate` and allows only the standard library, the four declared dependencies and `correlate` itself.
- **Words follow evidence.** "Cause" appears only under a cause question. `tests/test_demo.py` checks the association section and the summary.

## Dependencies

`numpy`, `pandas`, `scipy`, `statsmodels`. Nothing else at run time. Development adds `pytest` and `ruff`.
