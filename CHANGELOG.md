# Changelog

All notable changes. Dates are when a version was tagged in the private repository. Format follows Keep a Changelog; versions follow Semantic Versioning.

## [Unreleased]: branch `v2`

Not merged into `main`, which stays the hand-test build. Rollback target: `main` at e204e70.

### Added
- Report: records to check first; how long until the outcome; what comes with a sooner outcome; rising or falling activity; links with the calendar month held fixed; for cause questions a doubly robust estimate and the effect by amount; a table of how each tool did on real data.
- Commands: `why-moved` (with `--order`), `anomalies`, `test-result`, `promotion`, `value` (with `--season`), `compare-cut`, `setup` (a page on this computer to make a study file).
- Tables can come from a local SQLite database, read-only.
- A `readings` table for sensors and scores; `entity.tenure: false`.
- A pack may state the Correlate versions it works with.
- Library only: random-intercept model, hazard model, group differences (its check failed).

### Changed
- `why-moved` weights each part by the average of the two periods; rows of one order are drawn together.
- `anomalies` compares days as ratios, skips weekdays that are usually closed, and always flags an empty open day.
- The worked example records activity in a customer's leaving month (a future leak off the 30-day grid).
- A column named for two uses is refused in plain words instead of crashing.

### Proven
Real data and made-up results are in `METRICS.md`. Two of the five separate tools failed marks on real data.

## [Unreleased]: 0.1.0

To be tagged when V1 passes its gate (see `VERSIONS.md`). Rollback target: none, this is the first release.

### Added
- `correlate demo`, `run`, `check`, `example` and `packs` commands.
- Study file with checks on every field (`docs/STUDY-FILE.md`).
- Snapshots with features from the past only, labels from after, an entity counted after a full lookback window, and a time split that drops snapshots whose outcome window crosses it.
- Single-feature links in both periods with entity-clustered intervals and Benjamini-Hochberg adjustment; an all-features model scored on the later period, with a bootstrap interval and a calibration chart.
- Cause questions with stated assumptions, regression and weighting estimates, an overlap check and three refutation tests.
- One HTML report with labelled SVG charts and no scripts, and a results file.
- The pack boundary: `correlate.packs` entry point group, `Pack` and `FeatureBuilder`.
- The worked example on made-up data with planted effects and placebos, and a 20-seed sweep.

### Proven
Each claim in the README's table names its test. Run on made-up data only.

### Not proven
Any run on real records. See `KNOWN_ISSUES.md`.
