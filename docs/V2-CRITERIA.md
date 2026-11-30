# V2: pass criteria, written before any run

Committed before the code was run, so they cannot be fitted to results. If one fails, the failure is recorded here; the criterion is not changed without saying so.

| Task | Check | Passes when |
|---|---|---|
| 22 hazard model | made-up data, constant baseline hazard, one covariate that changes over time with log hazard ratio 0.6, one placebo at 0; seeds 2001 to 2040, one data set each | mean estimate within 0.05 of 0.6; 95% interval contains 0.6 in at least 35 of 40; placebo interval excludes 0 in at most 5 of 40 |
| 26 E-value | hand-worked: risk ratio 2 gives 2 + sqrt(2); 0.5 gives the same; 1 gives 1; an interval containing 1 gives 1 | exact to 1e-9 |
| 28 rate chart | the report on the demo | chart has title, both axes labelled, caption; plotted rates equal rates recomputed from the rows |

## Results

**Task 22, passed as written:** mean 0.5722, covered 36 of 40, placebo 2 of 40. The mean sat 3 standard errors under 0.6, so it was looked into afterwards (not part of the criterion): a directly coded Cox likelihood gave the same estimates to 1e-15; 200 other seeds (5001 to 5200) gave 0.5936 (standard error 0.0039), and 30 sets four times larger gave 0.6034 (0.0067). Read as a low draw. The hazard model is a library function; it is not yet in the report.
