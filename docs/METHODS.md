# Methods, in plain words

## 1. Snapshots

Records over time are turned into rows. At each snapshot moment `t` (every `every_days` days from `first` to `last`):

- An entity is counted if it started at least `lookback_days` before `t`. This way every feature is measured over the same length of history; a customer who joined last week would otherwise look quiet only because they are new. If the outcome happens once, an entity that already had it is not counted.
- Its **features** are computed from a view of the data that holds only records from before `t` (`src/correlate/history.py`, `view_before`). Invoices due after `t` are not in it; a payment made at or after `t` is blanked, so that invoice looks unpaid, as it did on that day.
- Its **label** is 1 if the outcome happened in `[t, t + horizon_days)`.

## 2. The time split

Snapshots at or after `test_from` are the test period. Training snapshots are those whose whole label window ends on or before `test_from`. Snapshots in between are dropped and counted in the report. Nothing about the test period is used to fit anything.

## 3. What moves with the outcome (association)

For each feature, a logistic regression of the label on that feature alone, in the training period, then again in the test period. Results are odds ratios per one standard deviation of the feature (measured in the training period), with 95% intervals.

One entity appears at many snapshots, so rows are not independent. Standard errors are clustered by entity (statsmodels `cov_type="cluster"`).

Many features are tested at once, so training p-values are adjusted with Benjamini-Hochberg (false discovery rate).

Verdicts:
- **held up in the later period**: adjusted p below 0.05 in training, and p below 0.05 in the same direction in the test period;
- **seen in training only**: significant in training, not repeated;
- **no clear link**: neither.

A second model with all features together is also fitted on training rows; its odds ratios ("with all others held fixed") are shown beside the single-feature ones.

## 4. Prediction

The all-features model, fitted on training rows, scores the test rows. Reported: area under the ROC curve with a 95% interval from 200 bootstrap samples of test entities; the Brier score against guessing the training rate for everyone; a calibration chart by tenths of predicted chance; and a warning for any single feature that separates the test outcome almost perfectly (area under the curve above 0.95 either way), which usually means it is recorded after the outcome.

## 5. Cause questions

Only questions written in the study file are tested. Each names a treatment (a feature; above zero counts as treated), confounders and assumptions.

- **Estimate.** Logistic regression of the label on the treatment and the confounders. Numeric confounders with more than ten values enter as ten decile bins, so the adjustment does not assume a straight line. Errors are clustered by entity. Reported as an adjusted odds ratio, and as the average change in the chance of the outcome (setting everyone treated, then untreated).
- **Second estimator.** Inverse probability weighting with a propensity model on the same confounders. Its direction must agree.
- **Overlap.** If more than 5% of rows have a treatment chance below 1% or above 99%, treated and untreated rows cannot be compared fairly, and the question fails.
- **Refutation tests**, after the approach of the DoWhy library:
  - placebo treatment: the treatment is shuffled across rows 20 times; the mean estimate must be within 1.96 standard errors of zero;
  - random extra confounder: a column of noise is added 10 times; no estimate may move by more than half a standard error;
  - 80 percent of entities: the estimate is redone on 20 random samples of 80% of entities; their mean must be within one standard error.
- **Leave one confounder out.** Shown, not tested: how much the estimate leans on each confounder.
- **The plain comparison** (no adjustment) is shown beside it.

Verdicts:
- **effect found, survived the tests**: the interval excludes zero, both estimators agree in direction, overlap is fine, and all refutation tests pass;
- **no effect found**: the interval includes zero and everything else passed;
- **not tested for cause**: something failed; the reason is printed.

Even the first verdict holds only if the written assumptions are true. The tests can catch some mistakes. They cannot find a confounder nobody recorded.

## Thresholds

Every threshold above (0.05, 1.96, ten bins, 5% overlap, 20 simulations, 200 bootstrap samples) is a fixed, stated choice in the code, not tuned to the example. They are conventional values; changing one is a change to the code and its tests.
