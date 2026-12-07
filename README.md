# Correlate

Correlate reads a business's records over time (customers, events, invoices) and finds what predicts an outcome, such as a customer leaving or a payment being late. It keeps its statistics honest:

- **A link is called a link.** Things that move together are reported as moving together, never as causes.
- **A cause is only claimed under stated assumptions, after tests that try to break it.** You write the assumptions down; the report prints them beside the estimate.
- **Time is respected.** Every feature uses only records from before its snapshot moment, and the model is scored on a later period it never saw.
- **The report is plain words and labelled charts.** One HTML file, no scripts, readable offline.

It runs on your own machine. It calls no model and no outside service. MIT licensed.

> Status: private staging. V1 is built and waits for the owner's hand test; later work is on branch `v2`. See [STATUS.md](STATUS.md), measured results in [METRICS.md](METRICS.md), changes in [CHANGELOG.md](CHANGELOG.md).

## Quick start

Needs Python 3.9 or newer.

```bash
git clone https://github.com/ajayjetty/correlate-staging.git correlate
```

```bash
cd correlate
```

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install .
```

```bash
.venv/bin/correlate demo
```

`correlate demo` writes a made-up subscription business with effects planted on purpose, runs the study, and checks that each planted effect comes back and each placebo does not. It ends with:

```text
13 of 13 found-or-placebo checks passed.
4 of 4 intervals contain the planted value. Intervals miss sometimes: on made-up data they contained the planted value about 94 times in 100.
```

Open `correlate-demo/report.html` in a browser. A copy of one run is kept in [docs/example-report.html](docs/example-report.html). It took about 13 seconds of processor time on one core of an Apple laptop.

## Run it on your records

1. Export your records as CSV files: one row per customer (or account, or patient: whatever the outcome is about), plus any of: a table of dated events, a table of invoices with due and paid dates, and a table of dated outcomes.
2. Make a study file: `correlate setup my-folder` opens a page on this computer that suggests the columns and shows how the records will be cut. Or write one by hand: start from the one `correlate example my-folder` writes, and read [docs/STUDY-FILE.md](docs/STUDY-FILE.md).
3. Check how your records will be cut, with no statistics yet:

```bash
.venv/bin/correlate check my-study.json
```

4. Run it:

```bash
.venv/bin/correlate run my-study.json --out my-report
```

## What it does, and the proof of each

| Claim | Proof |
|---|---|
| Features use only records from before their snapshot moment. Deleting every later record leaves them unchanged | `tests/test_leakage.py::test_features_are_the_same_when_the_future_is_deleted` |
| A payment made after the snapshot is not known at the snapshot: that invoice counts as unpaid | `tests/test_history.py::test_view_holds_nothing_from_after_the_moment`, `tests/test_leakage.py::test_late_invoice_is_counted_from_its_due_date_not_its_payment` |
| Training labels never look into the test period; snapshots whose outcome window would cross the split are dropped | `tests/test_leakage.py::test_training_labels_never_reach_into_the_test_period` |
| A study whose last outcome window runs past the data is refused, instead of counting "unknown" as "did not happen" | `tests/test_leakage.py::test_a_horizon_past_the_data_is_refused` |
| Planted effects are found and placebos are not reported, on the worked example | `tests/test_demo.py::test_every_planted_effect_is_found_and_no_placebo_holds_up`; over 30 unused seeds: every planted effect found 30 of 30; intervals contain the planted value 111 of 120; the webinar placebo wrongly got "effect found" in 3 of 30 ([quality/seed-sweep-v2.md](quality/seed-sweep-v2.md)) |
| A real cause is recovered, and a fake one made by a confounder is not, with refutation tests | `tests/test_causal.py` |
| Every chart has a title, labelled axes and a caption; the report runs no code | `tests/test_demo.py::test_report_charts_are_all_labelled_and_the_page_runs_no_code` |
| Time to the outcome, sooner or later, activity trends, the month held fixed, and two more ways to read a cause question are in the report, or it says why not | `tests/test_demo.py::test_every_further_analysis_is_done_and_shown`, `tests/test_demo.py::test_an_analysis_that_does_not_fit_says_why` |
| Intervals allow for the same entity appearing at many moments | `tests/test_stats.py::test_logit_recovers_a_known_slope_with_clustered_errors` |
| The open engine never imports a pack; a pack sees only the past | `tests/test_boundary.py` |
| A bad study file or bad data is refused in plain words | `tests/test_config.py`, `tests/test_history.py`, `tests/test_cli.py` |

What is **not** proven yet is in [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Above all: the main study has only been proven on made-up data. The separate tools have been scored on real data, and two of the five failed marks: see the last table of any report.

## Tests

```bash
sh scripts/check.sh
```

Lint, format, unused code, every test and the deliberate-break check, on one core, in about a minute. On 2026-12-06: 141 tests pass and 17 of 17 breaks are caught.

## What it does not do

It does not prove causes, only tests them under the assumptions you write. It has not been proven on real records for its main study; two of its separate tools failed marks on real shop sales (see [METRICS.md](METRICS.md)). It does not call a model, read the web or send anything. The full list is in [KNOWN_ISSUES.md](KNOWN_ISSUES.md) and [docs/LIMITS.md](docs/LIMITS.md).

## How to read a report

- **What moves with the outcome.** Each feature on its own, as an odds ratio (yes against no for a yes/no feature, per standard deviation for a number), in the earlier period and again in the later one. A link "held up" only if it shows in both, after adjusting for testing many features at once.
- **How long, how soon, and which way activity is going.** How long entities last before the outcome, what comes with a sooner one, and whether rising or falling activity is linked with it. An analysis that does not fit your data says why.
- **How well it predicts.** A model fitted on the earlier period, scored on the later one.
- **Cause questions.** Only the questions you asked, each with its assumptions, an adjusted estimate, a second estimator, and three refutation tests. Passing them does not prove a cause; failing them means the estimate is not to be trusted as one.

The methods, in plain words: [docs/METHODS.md](docs/METHODS.md). The worked example and what was planted: [docs/WORKED-EXAMPLE.md](docs/WORKED-EXAMPLE.md).

## Packs

The engine is general. Analysis packs add features for one line of business, as separate installed packages, through one small interface. See [docs/PACKS.md](docs/PACKS.md). No pack is needed to use Correlate.

## More

- [ARCHITECTURE.md](ARCHITECTURE.md): where everything is
- [docs/LIMITS.md](docs/LIMITS.md): what it cannot tell you
- [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md), [CHANGELOG.md](CHANGELOG.md)
- [ROADMAP.md](ROADMAP.md), [VERSIONS.md](VERSIONS.md), [TASKS.md](TASKS.md), [STATUS.md](STATUS.md)

## Licence

MIT. See [LICENSE](LICENSE).
