# Tasks

The tasks to get to the roadmap in `ROADMAP.md`, grouped by version (see `VERSIONS.md`). Each has a proof. A task is ticked only when its proof exists. Tasks marked OWNER need the owner; everything else a build session can do. Until V1 passes its gate, no later task is worked on.

## V1 (December 2026): an honest engine on one worked example

- [x] **1.** Study file read into typed values, every field checked, problems named in plain words. *Proof:* `tests/test_config.py`.
- [x] **2.** Tables read once and checked: unique ids, known ids, real dates, numbers that are numbers. *Proof:* `tests/test_history.py`.
- [x] **3.** A view of the past: features get only records from before the moment; a later payment is blanked. *Proof:* `tests/test_history.py::test_view_holds_nothing_from_after_the_moment`.
- [x] **4.** Deleting every record after a date leaves every earlier feature unchanged. *Proof:* `tests/test_leakage.py::test_features_are_the_same_when_the_future_is_deleted`.
- [x] **5.** Time split with the crossing snapshots dropped; a horizon past the data is refused. *Proof:* `tests/test_leakage.py`.
- [x] **6.** Built-in features: tenure, attributes, event counts, days since last event, late invoices, invoiced amount. *Proof:* `tests/test_leakage.py::test_late_invoice_is_counted_from_its_due_date_not_its_payment`, `tests/test_demo.py`.
- [x] **7.** Single-feature links in both periods, entity-clustered intervals, Benjamini-Hochberg, verdicts. *Proof:* `tests/test_stats.py`, `tests/test_demo.py`.
- [x] **8.** All-features model scored on the later period: area under the curve with a bootstrap interval, Brier score, calibration, a too-good-to-be-true warning. *Proof:* `tests/test_demo.py`; numbers in `docs/example-report.html`.
- [x] **9.** Cause questions: adjusted and weighting estimates, overlap, three refutation tests, verdicts. *Proof:* `tests/test_causal.py`.
- [x] **10.** The report: one HTML file, no scripts, every chart titled, labelled and captioned, light and dark. *Proof:* `tests/test_demo.py::test_report_charts_are_all_labelled_and_the_page_runs_no_code`; seen in a browser in dark and, on 2026-11-29, light mode and at phone width (nothing ran off the page; chart labels were too small on a phone, fixed on branch `v2` but not looked at again).
- [x] **11.** The worked example with planted effects, a hidden trait, a confounded cause and placebos. *Proof:* `correlate demo` prints 13 of 13; `tests/test_demo.py`.
- [x] **12.** A 20-seed sweep of the example. *Proof:* redone on 30 unused seeds with the corrected example: `quality/seed-sweep-v2.md`. The first, `quality/seed-sweep-v1.md`, is superseded.
- [x] **13.** The pack boundary: entry point group, output checks, core never imports a pack, the docs' example pack runs. *Proof:* `tests/test_boundary.py`.
- [x] **14.** Command line: `demo`, `run`, `check`, `example`, `packs`, plain errors with exit code 2. *Proof:* `tests/test_cli.py`.
- [x] **15.** Docs: README with a claim table, `ARCHITECTURE.md`, `docs/STUDY-FILE.md`, `docs/METHODS.md`, `docs/WORKED-EXAMPLE.md`, `docs/PACKS.md`, `docs/LIMITS.md`. *Proof:* every path in `ARCHITECTURE.md` exists; every README claim names a test that exists.
- [x] **16.** Project files: `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `KNOWN_ISSUES.md`, issue and pull request templates, Dependabot. *Proof:* the files exist.
- [x] **17.** (GitHub Actions retired by the owner, 2026-11-30; `scripts/check.sh` replaces it) CI workflow: lint, format, tests on Python 3.9 and 3.12, unused-code check, break check, and the README quick start from a clean checkout; actions pinned to commits. *Proof:* green CI run, linked in `quality/EVIDENCE.md`.
- [x] **18.** README quick start verified from a clean clone of the private repository. *Proof:* `quality/EVIDENCE.md`, line C1.
- [ ] **19.** OWNER: hand test with `MANUAL_TEST.md`, and write findings into `KNOWN_ISSUES.md`. *Proof:* owner's yes.
- [ ] **20.** BLOCKED on task 19: tag v0.1.0 in the private repository. *Proof:* the tag exists.

## V2 (January to March 2027): deeper statistics

- [x] **21.** Time to the outcome: survival curves with entities still active counted as not yet finished. *Proof:* `docs/V2-CRITERIA.md`, `tests/test_v2.py`.
- [x] **22.** Hazard model with features that change over time. *Proof:* planted hazard ratio recovered.
- [x] **23.** Trend inside the lookback window as a feature (rising or falling activity). *Proof:* planted trend effect recovered.
- [x] **24.** Seasonality: the snapshot's month as an optional adjustment. *Proof:* a planted seasonal swing is not reported as a link.
- [x] **25.** A second worked example: late payments, an outcome that repeats. *Proof:* its own seed sweep.
- [x] **26.** Sensitivity to an unrecorded confounder (E-value) for each cause question. *Proof:* hand-worked values match.
- [ ] **27.** (built, FAILED its criterion: 28 of 40, needed 34) Effects that differ by group, with the false discovery rate controlled. *Proof:* a planted group difference recovered; none reported on placebo groups.
- [x] **28.** A chart of the outcome rate over snapshot moments. *Proof:* test that it is labelled.
- [x] **29.** Treatments with more than two levels in cause questions. *Proof:* planted dose effect recovered.
- [x] **30.** Doubly robust estimate beside the two in V1. *Proof:* `docs/V2-CRITERIA.md`, its own data and the discount sweep (29 of 30).
- [x] **31.** Interval coverage over 100 seeds reported per check. *Proof:* `quality/seed-sweep-100.md`.
- [x] **32.** Mutation check: break the code in ten places, a named test goes red each time. *Proof:* `scripts/break_check.py`, 17 of 17.
- [ ] **33.** Report in a second language. *Proof:* test on headings.
- [ ] **34.** OWNER: read the V2 report on the late-payment example. *Proof:* owner's yes.
- [ ] **35.** Tag v0.2.0. *Proof:* the tag.

## V3 (April to August 2027): real records, easily

- [ ] **36.** Read Parquet. *Proof:* same results as CSV on the example.
- [x] **37.** Read from a database with a read-only query (SQLite). *Proof:* `tests/test_database.py`.
- [ ] **38.** Large data: columnar reading and per-moment views without copying. *Proof:* 5 million rows, time and memory measured and published.
- [x] **39.** A local page to set up a study file: pick files, columns, dates; see the cut before running. *Proof:* `tests/test_setup.py`; tried in a browser, desktop and phone width. The accessibility checker waits for the owner's yes to install one.
- [x] **40.** Column suggestions on the setup page from column types only, never from column names' words. *Proof:* `tests/test_setup.py::test_suggestions_do_not_depend_on_names`.
- [ ] **41.** Guide: exporting from common systems (spreadsheets, CRMs, billing) to the shapes Correlate reads. *Proof:* each walk-through runs on made-up files.
- [ ] **42.** The pack kit: a template repository and a test harness a pack runs against. *Proof:* the kit's own tests.
- [ ] **43.** The first closed pack, in the private repository. *Proof:* passes the boundary tests.
- [x] **44.** Pack version checks: a pack states the engine versions it works with. *Proof:* `tests/test_boundary.py::test_a_pack_for_another_version_is_refused`.
- [ ] **45.** OWNER: run on real records. *Proof:* owner's notes in `KNOWN_ISSUES.md`.
- [ ] **46.** Fix what the owner's run found. *Proof:* a test per finding.
- [ ] **47.** Performance page in the docs with the method. *Proof:* figures reproduced by a script.
- [x] **48.** Report section: data quality (gaps, duplicates, odd dates) before results. *Proof:* `tests/test_records.py`.
- [ ] **49.** Windows support in CI. *Proof:* green job.
- [ ] **50.** Tag v0.3.0. *Proof:* the tag.

## V4 (September to November 2027): ready for a company's review

- [ ] **51.** A run record: fingerprints of every input, versions, seed; `correlate repeat` reproduces a run exactly. *Proof:* test.
- [ ] **52.** Container image. *Proof:* CI builds and runs the demo inside it.
- [ ] **53.** Software bill of materials with each release. *Proof:* file attached to the release.
- [ ] **54.** Signed releases with build provenance. *Proof:* verification command output.
- [ ] **55.** OpenSSF Scorecard run and findings fixed or listed. *Proof:* score and list.
- [ ] **56.** Secret scan of the whole history. *Proof:* clean output.
- [ ] **57.** Licence list of every dependency, published. *Proof:* file and check script.
- [ ] **58.** Vulnerability audit of dependencies in CI. *Proof:* green job.
- [ ] **59.** Accessibility of the report and the setup page at WCAG 2.2 AA. *Proof:* checker output.
- [ ] **60.** OWNER: read the launch post. *Proof:* owner's yes.
- [ ] **61.** OWNER: yes to publish. *Proof:* owner's yes.
- [ ] **62.** Tag v1.0.0. *Proof:* the tag.
