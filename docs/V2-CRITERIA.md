# V2: pass criteria, written before any run

Committed before the code was run, so they cannot be fitted to results. If one fails, the failure is recorded here; the criterion is not changed without saying so.

| Task | Check | Passes when |
|---|---|---|
| 22 hazard model | made-up data, constant baseline hazard, one covariate that changes over time with log hazard ratio 0.6, one placebo at 0; seeds 2001 to 2040, one data set each | mean estimate within 0.05 of 0.6; 95% interval contains 0.6 in at least 35 of 40; placebo interval excludes 0 in at most 5 of 40 |
| 26 E-value | hand-worked: risk ratio 2 gives 2 + sqrt(2); 0.5 gives the same; 1 gives 1; an interval containing 1 gives 1 | exact to 1e-9 |
| 28 rate chart | the report on the demo | chart has title, both axes labelled, caption; plotted rates equal rates recomputed from the rows |

## Results

**Task 22, passed as written:** mean 0.5722, covered 36 of 40, placebo 2 of 40. The mean sat 3 standard errors under 0.6, so it was looked into afterwards (not part of the criterion): a directly coded Cox likelihood gave the same estimates to 1e-15; 200 other seeds (5001 to 5200) gave 0.5936 (standard error 0.0039), and 30 sets four times larger gave 0.6034 (0.0067). Read as a low draw. The hazard model is a library function; it is not yet in the report.

## Example, second version: criteria committed before any sweep on it (2026-11-29)

Why: the sweep of unused seeds 1001 to 1040 **crashed at seed 1019** (18 seeds finished, their tallies were lost with the crash). `invoiced_amount` was exactly 60 times `seats`, so two placebos were one. The first example also recorded no activity in a customer's leaving month, so snapshots between grid days could see the leaving coming (AUC 0.693 on the grid, 0.804 shifted 15 days).

Seeds 3001 to 3030, code frozen at this commit. Passes when: no crash; each planted effect and the discount question "found" in at least 28 of 30; each interval contains its planted value in at least 26 of 30; each placebo not held up in at least 28 of 30; the webinar question not "effect found" in at least 27 of 30. And on the default seed, shifting every snapshot 15 days changes the AUC by less than 0.03.

**Result (code e1070e2, `quality/seed-sweep-v2.md`): passed as written, with two checks exactly at their limit.** No crash. Every planted effect 30 of 30. Coverage 29, 26 (limit 26), 27 and 29 of 30: 111 of 120 in all, 92.5%, a little under 95%. Webinar placebo wrongly "effect found" in 3 of 30 (limit 3). Every other placebo clean. Shift of 15 days: AUC 0.725 to 0.715 (limit 0.03); the first example moved 0.693 to 0.804.

## Task 31, committed before the run (2026-11-30)

Seeds 4001 to 4100, engine and example as at this commit. A measurement: every count is published whatever it is. Read as meeting its claim when: each planted interval covers at least 91 of 100; the webinar placebo is wrongly "effect found" in at most 9 of 100. (A true 95% rate falls outside one bound about 3% of the time; with five such checks, at least one miss by chance alone happens roughly one time in eight.) A crash is a failure and its seed is reported.

## Task 21, committed before the run

Survival curve with entities still active counted as not yet finished. Passes when: a hand-worked five-row case matches exactly; and on 200 made-up sets (seeds 7001 to 7200, 300 entities, constant monthly rate 0.05, follow-up cut at a random point between 5 and 30 months) the 95% interval at month 10 contains exp(-0.5) in 182 to 198 of 200.

**Result, first run: passed.** 185 of 200 (92.5%); hand-worked case exact. Library function only, not in the report.

**Task 31 result, first run: within its bounds, two intervals exactly at the limit** (`quality/seed-sweep-100.md`). No crash. Coverage 91, 95, 93, 91 of 100: 370 of 400, 92.5%. With the 30-seed run, 481 of 520 (92.5%): intervals cover less than 95%, the same shortfall twice. Cause not established; one candidate is the hidden trait shrinking logistic estimates. Webinar placebo wrongly "effect found" 4 of 100; with the 30-seed run 7 of 130 (5.4%), about the 5% a 95% interval allows. The refutation tests did not lower that rate. `seats` and `invoiced_amount` wrongly held up once each.

## Why intervals cover 92.5%: diagnosis plan, committed before the run

Seeds 8001 to 8100. For each planted term: bias (mean estimate minus planted, with its standard error), and spread ratio (standard deviation of estimates over mean standard error). The same with the hidden trait `u` added to the model (oracle). Reading, fixed now: **bias** if the bias is over 2.5 of its standard errors and the oracle's is not; **errors too small** if the spread ratio is above 1.14 (about two of its own standard errors, 0.07) with and without the oracle. Both, or neither, are possible and will be said. No criterion changes as a result.

**Result, by the rules fixed above.** Late invoices: **bias** (-0.0135, 3.3 of its errors; oracle -0.0051, 1.2). Plan: **bias** (-0.0232, 4.1; oracle -0.0113, 2.0, so the oracle may keep some). Support tickets: neither (bias -1.3 of its errors; spread ratio 1.107, under 1.14; coverage 92, oracle 91). Discount: neither (coverage 96). Coverage in this run 376 of 400. **Not resolved:** the bias (about 0.3 to 0.4 of one interval's error) explains part of the shortfall for two terms and none of it for tickets.

## Support tickets, committed before the run

Seeds 9001 to 9300, as reported, no oracle. Errors are too small if the spread ratio exceeds 1.082 (two of its own errors, 0.041, above 1). If coverage is under 273 of 300 the shortfall for tickets stands whatever the ratio says.

## Tasks 27, 29, 30, committed before any code was run

Made-up data, 3000 rows, one row per entity, 40 data sets each, seeds below. "Covers" uses the nominal 1.96 interval and needs at least 34 of 40.

| Task | Data | Passes when |
|---|---|---|
| 30 doubly robust (seeds 10001) | binary confounded treatment, true risk difference computed from the generator; once with the outcome model wrong (a confounder left out of it) and once with the treatment model wrong | in both, mean within 0.01 of the truth and covers at least 34 of 40; with both wrong, mean off by more than 0.02 (the test can fail) |
| 29 more than two levels (seeds 11001) | levels 0, 1, 2 confounded by z, log-odds 0, 0.4, 0.8 | each level's mean within 0.05 and covers at least 34 of 40; with no effect, at most 5 of 40 call level 2 non-zero |
| 27 groups (seeds 12001) | effect 0.8 in one of 5 groups, 0.2 in the others; and a set with 0.2 in all | after Benjamini-Hochberg the different group is found in at least 34 of 40, and no group is reported in at least 34 of 40 of the equal sets |

**Results, first run.** Task 30 **passed**: 39 and 37 of 40 with one model wrong (mean 0.1303, truth 0.1270); both wrong, 0.2069. Task 29 **passed**: level means 0.361 and 0.783, covers 39 and 37; no effect, 1 of 40. Task 27 **failed**: the different group was found in 28 of 40 (34 needed); equal groups clean in 39 of 40. The bar was set without working out the power: a difference of 0.6 with about 600 rows in the group is near three standard errors. The criterion is not changed and the task is not ticked.

## Tasks 23 and 24, committed before any code

40 data sets each, 2000 entities, 12 moments. 23 (seeds 13001): label log-odds -3 + 1.0 x trend, where trend = log((recent-half count + 1) / (earlier-half count + 1)), counts Poisson(3) per half; passes when the mean is within 0.05 of 1.0, covers at least 34 of 40, and a trend with no effect excludes zero at most 5 of 40. 24 (seeds 14001): a feature and the outcome both swing with the calendar month (amplitude 0.8 on the outcome's log-odds), nothing else links them; passes when without the adjustment the feature excludes zero in at least 34 of 40 (the test can fail) and with it at most 5 of 40.

**Results, first run.** Task 23 **passed**: mean 1.002, covers 39 of 40, no effect 1 of 40. Task 24 **passed**: without the month 40 of 40, with it 3 of 40. Library functions only.

**Support tickets, result.** Bias -0.0063 (se 0.0016, 3.9 of them); spread ratio 1.081, under the 1.082 bar by 0.001; coverage 279 of 300 (93.0%), over the 273 bar. By the rule, too-small errors are **not shown**, but the result sits on the line and the first run gave 1.107, so they are not ruled out either. The bias is shown; at about a tenth of one interval's error it is too small to explain 93%. **Coverage stays unresolved, and 95% stays unclaimed.**

## Task 30 on the discount example, committed before the run

Seeds 15001 to 15030. Truth per data set: the generator's own formula on each row (hidden trait included), chance with a discount minus chance without, averaged. Passes when the mean error is within 0.005 and the nominal interval contains the truth in at least 25 of 30. Also published: the V1 regression and weighting figures on the same rows.

**Task 30 result: passed.** Mean error -0.0003, spread 0.0028; 29 of 30. Regression and weighting did the same on these rows, so the doubly robust figure adds no accuracy here.

## Task 25, late payments, committed before any run

A repeating outcome: an invoice not paid by its due date, dated the day after. Log-odds: -2.5, +0.4 per complaint and +0.6 per earlier late invoice in 90 days; chats are a placebo. No hidden trait. Seeds 16001 to 16100. Passes when: no crash; both effects found in at least 95 of 100; each interval contains its planted value in at least 91 of 100; chats not held up in at least 95 of 100. Coverage here also says whether the 93% appears with nothing hidden; whatever it shows is published.

**Task 25 result, first run: passed.** Found 100 and 100 of 100; covered 95 (complaints) and 93 (late invoices); chats clean 100 of 100. Coverage 188 of 200 (94%, standard error about 1.5 points) with nothing hidden fits both 95% and 93%, so it does not settle the shortfall. `make` is library only: there is no command for it yet.

## Coverage cause, committed before the run (2026-12-03)

Test: the same example with the hidden trait set to 0 (`hidden=0.0`), seeds 17001 to 17100, the same coverage script as seeds 8001 to 8100. The hidden trait is the cause if pooled coverage of the four terms is high enough. (A true 95% rate gives 372 or more of 400 about 97% of the time.) Fixed reading: **trait is the cause** if pooled coverage is 372 or more and the tickets spread ratio is under 1.05; **trait is not the cause** if pooled coverage is 371 or less. No fix ships unless it brings unused seeds with the trait back to 372 of 400 or more.

## "Why did the number move?", committed before any code (2026-12-03)

Input: one row per sale (or cost line): period, segment, units, amount. Split of the change in total amount between two periods into **volume** (total units, at the old average price), **mix** (shares of units moving between segments, at old segment prices), **price** (each segment's price change, at new units), **new and lost** (segments present in one period only). **Chance:** a 95% interval for each part, from 1,000 Poisson bootstrap draws of the sales in each period (each sale counted 0, 1, 2 ... times), so random variation in how many sales arrive is included.

| Check | Passes when |
|---|---|
| Hand-worked two-segment case | each part exact to 1e-9; the parts add up to the change exactly |
| Planted: units +10%, a shift of 10 points of units to the dearer segment, price +5% in one segment, one new and one lost segment (seeds 18001 to 18040, 2,000 sales a period) | each part's interval contains its planted value in at least 34 of 40, and excludes 0 in at least 34 of 40 |
| Nothing changes (seeds 18501 to 18600, the same process both periods) | the total's interval contains 0 in 90 to 99 of 100; the price part's in 90 to 99 |
| The interval is not decoration | with half the sales, its width grows by a factor between 1.25 and 1.6 (about the square root of 2), mean over 20 seeds |

**Coverage cause, result (seeds 17001 to 17100, trait off): the hidden trait is the cause.** Pooled 382 of 400 (95.5%), above the 372 bar; tickets spread ratio 0.921, under 1.05. With the trait on, putting it in the model gave 381 of 400 (seeds 8001 to 8100). So the intervals do what they are built to do for the quantity the model can see. What they miss is the planted effect *given the hidden trait*, which an unrecorded trait makes different from what any model of the recorded data estimates. This is a property of the data, not a bug in the intervals, and widening the intervals would not be a fix. No fix has been shipped. A model with a random intercept per entity could estimate the planted quantity without seeing the trait; it is proposed, not built, and would need this bar on unused seeds.

**Why-did-it-move, result, first run: FAILED.** Planted parts recovered: intervals contain them 40, 39, 38, 38 of 40 and exclude 0 in 38, 40, 40, 39. But with no change the total contained 0 in 100 of 100 (bar 90 to 99; price 96), and the half-sales width ratio was 0.696 (bar 1.25 to 1.6). Two errors in the checks, found after the run: (1) the width bar used absolute width, which halves with the totals (0.71 expected); (2) the made-up data had exactly 2,000 sales a period, while the bootstrap lets the count vary as real counts do, so on this data it is too wide. Not shipped as passed.

### Corrected checks, committed before running them on unused seeds 18701 to 18800

Sales a period drawn as Poisson(2000) (Poisson(1000) for the half case). No change: total's interval contains 0 in 90 to 99 of 100, and price's in 90 to 99. Width relative to the before-period total, at half the sales, over 20 of those seeds: ratio between 1.25 and 1.6. Also published: the first run's fixed-count case, unchanged.

**Corrected checks, result (seeds 18701 to 18800): passed.** No change: total contains 0 in 97 of 100, price in 94. Relative width at half the sales: 1.409. With the planted recovery from the first run, the split meets every check, after one correction made in the open.

## Row 7, anomaly detection, committed before any code (2026-12-04)

Daily series (spend, sales, counts). Each day is compared with the same weekday in the 8 weeks before it: median, and spread = 1.4826 x median absolute deviation. A day is flagged when it sits more than 5 spreads away (or the spread is 0 and it differs). Only past days are used; the first 8 weeks are not judged. Made-up series: 400 days, level 1,000, weekly pattern, noise 5%, 20 series per data set, seeds 19001 to 19020.

| Check | Passes when |
|---|---|
| Clean series (no anomaly) | false flags at most 2 per 1,000 judged days |
| Planted single-day spikes and drops of 8 noise widths, 10 per series | at least 90% flagged on their day |
| Planted spikes of 3 noise widths | published, no bar (expected to be missed often: the method is built for clear breaks) |
| A permanent level shift of 30% | flagged within 3 days of the shift in at least 90% of series; after 8 weeks it is the new normal (published) |
| Uses only the past | a test: changing every day after day d leaves the flags up to d unchanged |

**Row 7, first run (seeds 19001 to 19020): FAILED.** False flags 17.2 per 1,000 clean days (bar 2). Spikes of 8 caught 92.3%; spikes of 3, 25.4%; level shifts within 3 days 394 of 400. Cause: the spread came from 8 values, so it is often far too small. Change: the spread now uses all 56 past days, each against its own weekday's median. Same bars, rerun on unused seeds 19101 to 19120; the first run stands as a failure.

**Row 7, second run (seeds 19101 to 19120): FAILED.** False flags 2.57 per 1,000 (bar 2). Spikes of 8 caught 98.5%; spikes of 3, 18.6%; shifts within 3 days 390 of 400. Cause: weekdays run at different levels, so one pooled spread is too small for the busy days. Change: deviations are pooled as proportions of each day's usual value, then scaled back. Third run on unused seeds 19201 to 19220; both earlier runs stand as failures.

**Row 7, third run (seeds 19201 to 19220): passed.** False flags 1.24 per 1,000 clean days; spikes of 8 caught 99.6%; spikes of 3, 15.0% (the method misses small changes by design); shifts within 3 days 395 of 400; flags from 9 weeks after a shift 49 in 55,313 days. Caution: passed on the third try, and every try used the same made-up generator, whose noise grows with the level. Data with noise that does not grow with the level may give more false flags.

## Row 8, test and promotion impact, committed before any code (2026-12-04)

**Randomised test:** difference between the two groups' means (a rate is a mean of 0/1), Welch standard error, 95% interval. **Promotion not randomised:** difference in differences on unit-by-period rows, unit and period effects, errors clustered by unit; plus a pre-period check: a fake start halfway through the pre-period must show no effect.

| Check | Passes when |
|---|---|
| Test, planted lift +0.02 on a 0.10 rate, 5,000 a group, seeds 20001 to 20100 | interval contains +0.02 in 90 to 99 of 100 |
| Test, no lift, seeds 20101 to 20200 | interval contains 0 in 90 to 99 of 100 |
| Promotion, 60 stores, 20 weeks, 20 promoted from week 13, +8% sales, store and week effects, seeds 20201 to 20300 | interval contains the planted effect in 90 to 99 of 100 |
| Promotion with no effect, seeds 20301 to 20400 | contains 0 in 90 to 99 of 100 |
| Promoted stores already rising 1% a week faster, no effect (seeds 20401 to 20500) | the pre-period check fails (excludes 0) in at least 80 of 100: the method warns that the comparison is not fair |
| Hand-worked 2 x 2 case | exact |

**Row 8, first run: passed.** Test with lift 97; no lift 96; promotion +8% 96; promotion none 95 (each of 100); drifting stores caught by the pre-period check 89 of 100. Week numbering: the promotion starts at period index 12, the 13th week.

## Row 10, segments and lifetime value, committed before any code (2026-12-04)

Repeat buying as in Fader, Hardie and Lee (2005), "BG/NBD": each customer buys at a rate drawn from a gamma (r, alpha) and may stop for good after each purchase with a chance drawn from a beta (a, b). Spend per purchase as in the gamma-gamma model (Fader, Hardie 2013 note): p, q, gamma. Fitted by maximum likelihood on the first 52 weeks; judged on the next 26. Made-up data from that same process: 3,000 customers, r 0.25, alpha 4, a 0.8, b 2.5, p 6, q 4, gamma 15, seeds 21001 to 21100.

| Check | Passes when |
|---|---|
| Parameters r, alpha, a, b (100 seeds) | each 95% interval (from the curvature of the likelihood) contains the true value in 88 to 99 of 100 |
| Purchases in the next 26 weeks, summed over customers | within 5% of what happened in at least 90 of 100 |
| Who is worth the most | the top 10% by predicted value hold at least 90% of the share of next-26-week spend that the top 10% by true expected value hold, in at least 90 of 100 |
| Hand-worked: a customer with no repeat purchase | chance still active is 1 |
| Uses only the past | changing purchases after week 52 does not change any prediction |

**Row 10, first run (seeds 21001 to 21100): FAILED.** Intervals contain the true r, alpha, a, b in 95, 90, 94, 98 of 100; the top 10% passed 100 of 100; but the summed next-26-week purchases were within 5% in only 78 of 100 (bar 90). Diagnosis, after the run, on seeds 21201 to 21230: is the fitted model off (bias in the ratio), or would even the true model miss 5% that often (the bar asks too much)?

**Row 10 diagnosis (seeds 21201 to 21230):** the fitted model is not off: mean ratio of predicted to actual total 1.0052 (spread 0.051). The true model itself was within 5% in only 25 of 30 (spread 0.042): actual totals vary that much at 3,000 customers, so the bar asked more than any model can give. The check stays failed; it is not replaced after the fact. A fair replacement would be a prediction interval for the total, checked on unused seeds; not built.

**Row 10, prediction interval for the totals, committed before any code (2026-12-04):** the fair replacement named above. A 95% interval for the total purchases, and one for the total spend, over the next 26 weeks. It must allow for both the fitted figures being uncertain and customers behaving by chance. Same made-up process, seeds 21301 to 21400 (unused). Passes when each interval contains what happened in 88 to 99 of 100.

**Row 10, prediction interval, first run (seeds 21301 to 21400): passed.** The range held what happened in 95 of 100 for purchases and 96 of 100 for spend (`scripts/totals_sweep.py`). The earlier failed check stays failed.

## Row 12, equipment failure, committed before any code (2026-12-04)

A new optional `readings` table (id, time, sensor, value) gives, per sensor, the mean over the lookback window and the change (mean of the later half minus the earlier half). Made-up fleet: 400 machines, daily readings of vibration, temperature and humidity for 600 days; failure chance per week log-odds -5 + 0.8 x (vibration mean in sd units) + 0.6 x (temperature rise in sd units); humidity does nothing; after a failure the machine is repaired and vibration resets. Seeds 22001 to 22050, snapshots every 7 days, lookback 28, horizon 7, outcome repeats.

| Check | Passes when |
|---|---|
| vibration_mean and temperature_change | "held up in the later period", higher, in at least 45 of 50 |
| humidity_mean and humidity_change | not held up in at least 47 of 50 each |
| What breaks next | the 10% of machine-weeks ranked highest catch at least 80% of the failures that ranking by the true chance catches, mean over the 50 |
| Uses only the past | the delete-the-future test passes with readings included |

**Row 12, first run (seeds 22001 to 22050): passed.** vibration_mean and temperature_change held up, higher, 50 of 50 each; humidity_mean and humidity_change clean 50 of 50 each; ranking the top 10% caught 0.997 of what ranking by the true chance catches. The past-only test passes and is one of the breaks.

## Random intercept, committed before any code (2026-12-04)

The proposed answer to the 93% coverage: a logistic model with one unseen, normally distributed level per entity, summed over by Gauss-Hermite quadrature, with errors from the curvature of its likelihood. Compared on the same rows with the model now reported. The earlier bar (372 of 400, 93.0%) is too easy: a model that truly covers 93.2% clears it more than half the time. So 300 unused seeds and 1,200 intervals here.

| Check | Passes when |
|---|---|
| The model is right: 1,000 entities, 8 rows each, log-odds -1 + 0.5 x + level (spread 1), seeds 24001 to 24040 | mean estimate within 0.02 of 0.5; contains it in at least 34 of 40; the plain model's mean is off by more than 0.05 (the test can fail) |
| The worked example, hidden trait on, seeds 23001 to 23300, the four terms of the coverage script | intervals contain the planted values at least 1,126 of 1,200 times (a true 95% does so about 97% of the time; a true 93.2% about 18%) |
| It still finds things | each of the four terms excludes 0 in at least 285 of 300 |
| Published, no bar | the plain model's count on the same seeds, each term's bias, and the mean interval width against the plain one |

If the second check fails the model does not go into the report, and the reports keep saying the intervals are slightly too narrow.

## Real data for rows 3, 7, 10 and 8: the split, committed before any of it was opened here (2026-12-04)

Data: UCI Online Retail II (Chen 2012, CC BY 4.0), a UK online shop, 1 December 2009 to 9 December 2011, already on this computer. Read only; working files stay outside every repository.

| Row | May be looked at while adapting the method | Held out, scored once |
|---|---|---|
| 3 why did the number move, 7 anomalies | before 2010-12-01 | 2010-12-01 to 2011-12-09 |
| 10 customer value | purchases before 2010-12-01, judged on the 26 weeks after it | fitted on purchases before 2011-06-10, judged on the 26 weeks to 2011-12-09 |

**Not fresh, said plainly.** The Correlate Packs lane scored whether customers of this shop buy again, through December 2011, so row 10's window has been seen there under another question. Nobody is known to have scored daily totals or a price and volume split on it, but the demand work there and in OJ-Research used its weekly units. It is also a well-known data set: before opening it, this session already knew that the shop sells most before Christmas and that two very large orders (18 January 2011 and 9 December 2011) were cancelled the same day. Pass marks for each row are committed before its held-out part is read.

## Row 8 on a real test, committed before its outcome was read here (2026-12-04)

The only real test with a comparison group found on this computer is the RAND Health Insurance Experiment (1974 to 1982), a public-domain subset that ships with statsmodels: families were put at random on plans where care was free or where they paid part of it. It is a randomised test of price on use, not a shop's promotion. No real promotion with a comparison group was found, so **the promotion half of row 8 is blocked on data**.

One value per person: mean doctor visits a year. The subset has no person number, so neighbouring rows with the same plan and the same health answers are taken as one person; two alike neighbours would be merged. Free care is compared with every plan where the family pays. Passes when: the paying group has fewer visits and the 95% range excludes 0 (the published finding of that trial, known to this session beforehand, so this checks the tool and not the discovery). Also, 1,000 random halves of the free-care group must give a range containing 0 in 930 to 970 of 1,000: real visit counts are very uneven, and this is the check that can fail. People in one family are treated as separate, which makes the first range a little narrow.

Correction, still before the outcome was read: 4,175 rows have a 0% share but sit on the individual-deductible plan. They pay, so "free" means a 0% share and no deductible.

**Random intercept, first run (seeds 23001 to 23300, 24001 to 24040): passed its marks, and is no use in the worked example.** Right model: mean 0.496, covered 37 of 40, where the plain model gives 0.418. Example: covered 1,143 of 1,200 and every term excluded 0 in 300 of 300. But the plain model covered 1,142 of 1,200 on the same seeds, with the same bias and almost the same width: the unseen level came out near zero in 458 of 600 fits, probably because logins already stand in for the trait. So it stays a library function, for outcomes that repeat, and does not go in the report.

**This also weakens the earlier "93%".** The plain model covered 95.2% here against 93.2% (857 of 920) before. All 530 unused seeds together: 1,999 of 2,120 (94.3%). The small bias on plan and late invoices is still there; part of the earlier shortfall was chance.

## Rows 3, 7 and 10 on real sales: pass marks and frozen code, committed before the held-out part is read (2026-12-04)

Changed after looking at the practice year, and only there:

- **Row 3.** Rows of one order are drawn together (`--order`); treating each row as its own sale gave ranges that contained "no change" in 7 of 30. Each part now uses the average of the two periods; weighting by one period made a price change appear from nothing, because big orders get lower prices. The made-up checks still pass (planted parts 37 to 40 of 40; corrected checks on unused seeds 18801 to 18900: 94, 94, ratio 1.396).
- **Row 7.** Days are compared as ratios, weekdays that are usually closed are not judged, and an empty open day is always flagged. A limit of 3.5 caught more on the practice year but flagged 14.75 per 1,000 clean made-up days (bar 2), so the limit stays 5 (seeds 19401 to 19420: 1.15, passed). Learning the spread from earlier misses gave no gain and was dropped.
- **Row 10.** `--season` lets time run faster in busy months. Practice: 9,239 purchases expected without it, 6,946 with it, 5,682 happened.

| Row | Passes when, on the held-out part | Practice year, same script |
|---|---|---|
| 3 | 240 random halves of a month's orders: each part's range, and the total's, contains 0 in at least 216 (90%). With prices raised 10% in one half, the price range contains the planted amount in at least 216 | 215 to 225; 215: **price just missed** |
| 7 | In each of revenue, units and orders: at most 2% of days with sales flagged; every empty open day flagged; days tripled and days cut to a third are caught, on average, at least as often as by "compare with the same weekday last week" set to flag as many days. And units on 18 January and 9 December 2011 (the two reversed giant orders) are flagged | The comparison with last week was **lost** for revenue and orders |
| 10 | With `--season`: the range for purchases and the range for spend contain what happened; the average miss is below "same as the last 26 weeks"; the top tenth holds more later spend than ranking by all past spend and by the last 26 weeks' spend, both 95% ranges above 0 | Both totals **missed**, miss 1.104 against 1.365, ranking gain -0.001 to +0.024 |

Practice says rows 7 and 10 are likely to fail at least one mark. The marks are what the tool would have to do to be worth trusting on a shop like this, so they are not lowered to fit.

**Row 8, test result on a real randomised trial, first run: passed.** Free care 3.66 doctor visits a year (1,762 people), paying 2.59 (3,532): -1.07, range -1.30 to -0.84. Random halves of the free group: the range contains 0 in 940 of 1,000. Limits as stated above: people are inferred from neighbouring rows, families count as separate people, and the direction was known beforehand. The promotion half stays blocked on data.

## Real sales, results (held-out part read once, 2026-12-04; `quality/real-sales-held.txt`)

**Row 3: passed.** Nothing different: the ranges contain 0 in 220 to 228 of 240 (mark 216). Prices raised 10%: the planted amount is in the range 218 of 240 (mark 216) and seen as more than chance in 156. Built to be 95%, the ranges are right about 92 to 95% of the time, so a little narrow.

**Row 7: failed, three marks.** Orders: 2.3% of days flagged (mark 2%), and the simple rule caught more (61% against 56%). Units: the reversed giant order of 18 January 2011 was **not** flagged; that of 9 December was. Met: revenue and units flagged 1.3% and 2.0% of days and beat the simple rule narrowly (21.5% against 20.5%; 28.5% against 24.5%); all 16 empty open days flagged in each series. On a shop whose days vary this much, it finds missing days and little else.

**Row 10: failed, two marks.** Purchases expected 9,230 (8,957 to 9,507), happened 7,768. Average miss per customer 1.114, worse than "same as the last 26 weeks" (1.004). Met: spend range 4.27 to 4.77 million, happened 4.41; the top tenth held 63.8% of later spend, against 62.4% by all past spend (gain +0.005 to +0.021) and 61.7% by recent spend (+0.008 to +0.036). **The ranking is a small real gain; the forecast of purchases is not to be relied on.** `--season` helped on the practice year (22% too high instead of 63%) and hurt here (19% too high, against 2% too low without it). It stays an option, off by default. The figure without it was seen only after scoring and is not a pass.

This held-out part is now used. Any further change needs other data to be proven.

## Finished analyses in the main report, committed before any code (2026-12-04)

Tasks 21 to 24, 29 and 30 move from library functions into the report. Existing figures and verdicts must not change. An analysis that cannot be done on a study says so and why; it never stops the report and is never left out quietly.

| Check | Passes when (worked example, unused seeds 33001 to 33020) |
|---|---|
| Nothing breaks | all 20 finish, with every new part done |
| Old results stay | on seed 11, every figure already in results.json is identical before and after |
| Hazard model | tickets, late invoices and the basic plan held up as "sooner" in at least 19 of 20 each; newsletter, webinar, seats and invoiced amount exclude no-link in at most 3 of 20 each |
| Trends | newsletter and webinar trends, where nothing was planted, exclude no-link in at most 3 of 20 each |
| Month held fixed | tickets and late invoices still exclude no-link in at least 19 of 20 |
| Time-to-outcome curve | at day 365 it equals the plain share of customers still there (everyone in the example is followed longer than that) |
| Doubly robust | within 0.5 percentage points of the adjusted figure for the discount in at least 19 of 20 |
| Published, no bar | time taken before and after |

**Finished analyses in the report, first run (seeds 33001 to 33020): passed.** All 20 done; old figures identical on seed 11; tickets, late invoices and plan sooner 20 of 20 each; placebos clear at most 2 of 20; trends with nothing planted clear 2 and 0; month held fixed 20 and 20; third estimate agrees 20 of 20; the curve equals the plain share at day 365. Time on the example: 9.3 seconds before, 10.7 after.

## Task 48, records to check before the results, committed before any code (2026-12-04)

Passes when, on the worked example: nothing is listed on the clean records (seeds 34001 to 34005); and each of these, planted alone, is listed with its count and nothing else is: repeated invoices, repeated outcomes, ten days with no events at all, a placeholder start date shared by a third of entities, events before the entity started, events after a once-only outcome, invoices of zero or less. Nothing is changed or removed, and no result changes.

**Task 48, first run: passed.** Clean records list nothing on 5 seeds; each of the 7 planted problems is listed alone (`tests/test_records.py`).

## Tasks 39 and 40, the setup page, committed before any code (2026-12-04)

`correlate setup <folder>` serves a page on this computer only. Passes when: on the worked example's CSV files, with no file or column renamed, the page's own suggestions need no correction to give a study that `correlate check` accepts and whose planted effects come back (13 of 13); with every column and file renamed to meaningless names the column suggestions are the same (they come from types and values, never from words); a wrong choice gives the plain error on the page and keeps what was filled in; an existing study file is never replaced without a tick; a request without the page's own key, or from another site's name, is refused; the page works with no scripts, has a label on every field, and does not run off a phone-width screen.

## Row 7: why three real-sales marks failed, practice year only, then the fix and its marks, committed before any code (2026-12-05)

Measured with `scripts/anomaly_diagnosis.py` on the practice year (lines before 2010-12-01). The held-out year is spent and was not opened; its flagged dates below are from `quality/real-sales-held.txt`, already published.

| Failed mark | Cause found | Evidence |
|---|---|---|
| Orders: 2.3% of days flagged (mark 2%) | **Season.** The usual is the median of the same weekday over the 8 weeks before, so it trails a rising season by about 4 weeks and the whole band sits too low in autumn. The yearly Christmas wind-down is not in any 8-week history. **Label definition** too: the mark counts every flag on a day with sales as wrong, with no list of truly wrong days | Practice year, orders against their usual by month: Sep 1.18, Oct 1.29, Nov 1.19 times usual; 64% of days sit above their usual. The held-out flags were 19, 22 and 23 December and four Sundays in June, October and November |
| Orders: cuts to a third caught less often than "same weekday last week" (56% against 61%) | **Season**, same cause: days already sit above a lagging usual, so a cut lands back inside the band | Practice year, orders cut to a third caught 29% in Sep to Nov against 50% in Feb to Aug; tripled 77% against 57%. Revenue and units show the same pattern |
| Units: the giant reversed order of 18 January 2011 not flagged | **Empty days widen the band.** An empty open day (a closure) enters the history as an infinitely large deviation, which pushes up the pooled spread for the next 8 weeks. 18 January sits two to three weeks after the Christmas closure. Units are also lumpy (a few wholesale orders a day), so the band is wide to begin with | Practice year, units: a day must reach 5.24 times usual to be flagged when an empty open day is in the last 9 weeks (186 days), 4.06 times when not (73 days); the same pattern in revenue (4.37 against 3.36) and orders (2.95 against 2.64). An extra 80,995-unit order added to each practice day is flagged on 194 of 259 days (75%). Of the four largest judged orders, three were flagged; the 63,974-unit order of 17 March 2010 was not. The comparison is mixed with the season (the closures fall in winter and on bank holidays), so it is a measured association, not a clean proof of cause |

The threshold is not the cause to change: a limit of 3.5 was already tried and gave 14.75 false flags per 1,000 clean made-up days (bar 2).

**Fix, two changes, nothing else.**

1. Empty open days are left out of the history: out of each weekday's median and out of the pooled spread. They are still flagged themselves.
2. The usual follows the level: each day's usual is multiplied by the median of value over usual on the last 7 judged open days before it (past only).

The Christmas wind-down stays unhandled: it needs the same weeks a year earlier, and this shop gives one year of history.

**Pass marks for the fix (made-up data; no real labelled data on this computer is left for a proof):**

| Check | Passes when |
|---|---|
| Existing bars, unused seeds 19601 to 19620 | clean false flags at most 2 per 1,000; spikes of 8 caught at least 90%; a 30% shift flagged within 3 days in at least 90% |
| Closures, seeds 19701 to 19720: two empty open days planted, then a spike of 8 noise widths 14 to 28 days later, 20 series each | spike caught in at least 90%, and the current code measured on the same series and published |
| Rising season, seeds 19801 to 19820: clean series rising 30% over 12 weeks, then flat | false flags at most 2 per 1,000; spikes of 8 up and drops of 8 down each caught at least 90% |
| Uses only the past | the existing test passes; a new break ("empty days enter the history") is caught |

The practice year is rerun and published but is not a pass: it has been seen. Whether the fix helps on real sales stays unproven until other labelled real data exists.

**Row 7 fix, scored once at d9014fd (seeds 19601 to 19820, 2026-12-05): FAILED.** `quality/anomaly-fix-scored.txt`.

| Check | Fix | Code before the fix, same seeds |
|---|---|---|
| Clean false flags per 1,000 (bar 2) | **2.64, failed** | not run on these seeds |
| Spikes of 8 caught (bar 90%) | 98.4% | not run |
| 30% shift flagged within 3 days (bar 90%) | 369 of 400 (92.3%) | not run |
| Spike after a closure (bar 90%) | 394 of 400 (98.5%) | 396 of 400 (99.0%) |
| Rising season, clean false flags (bar 2) | 1.91 | 1.77 |
| Rising season, spikes up / drops down (bar 90% each) | **63.2%, failed** / 93.5% | 87.9% / 79.2% (also failed) |

Practice year (seen; published, not a pass): cuts to a third are now caught about as often as tripling (orders 59% and 62%, before 44% and 63%), but "same weekday last week" still catches more for revenue and orders.

Cause, read after scoring: the usual now follows the level, but the spread is still measured against the lagging weekday median, so during a rise it stays wide while the usual moves up, and rises fall inside the band. The level factor, a median of 7 noisy days, adds its own noise to the usual, which the spread does not count, so clean series get more false flags. The closures change made no measurable difference on made-up data (98.5% against 99.0%); its effect was only seen on real sales.

No tuning after the score. The fix is reverted on the branch; the code stays as it was before. Any further attempt needs new marks and new unused seeds, and its benefit on real sales stays unproven until a labelled real set exists.

## Row 7, V3: final declared attempt, committed before any code (2026-12-05)

If this attempt fails, row 7 stops and is recorded as "finds empty days; weak otherwise". No further attempt.

**Method.** The fix above (empty open days left out of the history; the usual is the weekday median times the median of value / weekday median on the last 7 judged days with something recorded), with one change: **the spread is measured around that same level-adjusted usual.** For each judged day, spread = 1.4826 x the median of |log(value / level-adjusted usual)| over the last W judged days with something recorded, all before it. Until M such days exist, the spread is the one used now (each history day against its weekday median), and the level factor is 1 until 7 exist, as before.

**Settings chosen on development seeds only:** W from {28, 56, 84}, M from {14, 28}, with M at most W. Development seeds: 26001 to 26020 (existing bars), 26101 to 26120 (closures), 26201 to 26220 (rising season). Choosing rule, fixed now: among the settings that meet every bar below on the development seeds, take the one with the fewest clean false flags; if none meets every bar, take the one whose worst miss against a bar is smallest, and score it anyway.

**Scored seeds, unused, recorded now:** 25001 to 25020 (existing bars, `scripts/anomaly_sweep.py 25001`), 25101 to 25120 (closures) and 25201 to 25220 (rising season), both through `scripts/anomaly_fix_sweep.py 25101 25201`. Scored once, after the code and settings are committed. No tuning after.

| Check | Passes when (scored seeds) |
|---|---|
| Clean false flags | at most 2 per 1,000 judged days |
| Spikes of 8 caught | at least 90%, and no more than 2 points below the old code on the same seeds |
| 30% shift flagged within 3 days | at least 90%, and no more than 2 points below the old code |
| Spike after a closure | at least 90%, and no more than 2 points below the old code |
| Rising season, clean false flags | at most 2 per 1,000 |
| Rising season, spikes up and drops down | at least 90% each |
| Uses only the past; every existing test and break | pass; plus the closure test and break from the first fix |

"The old code" is the code at the branch tip before V3 (5d64209), run on the same scored seeds in the same session; its figures are published beside V3's. Points are percentage points. The practice year is rerun and published, not a pass. The benefit on real sales stays unproven until a labelled real set exists.

**V3 settings, chosen on the development seeds (`quality/anomaly-v3-dev.txt`), before scoring.** No setting met every bar. Worst miss against a bar, in points: W 28 / M 14: 44.7 (rises in a season 45.3%); 28/28: 44.4; 56/14: 39.2; 56/28: 39.0; 84/14 and 84/28: 37.8 each (shift within 3 days 52.3%). The rule did not say how to break a tie; the tie is broken by the rule's own first measure, fewest clean false flags: **W = 84, M = 14** (0.21 per 1,000, against 0.29). Development results already show it is likely to fail; it is scored anyway, once, as declared.

**Row 7 V3, scored once at 0470b31 (seeds 25001, 25101, 25201; 2026-12-05): FAILED.** `quality/anomaly-v3-scored.txt`.

| Check | Bar | V3 | Old code, same seeds |
|---|---|---|---|
| Clean false flags per 1,000 | at most 2 | 0.20 | 1.39 |
| Spikes of 8 caught | 90%, and within 2 points of old | **79.8%, failed** | 99.1% |
| 30% shift flagged within 3 days | 90%, and within 2 points of old | **180 of 400 (45.0%), failed** | 386 of 400 (96.5%) |
| Spike after a closure | 90%, and within 2 points of old | **87.0%, failed** | 99.0% |
| Rising season, false flags per 1,000 | at most 2 | 0.25 | 1.85 |
| Rising season, spikes up / drops down | 90% each | **56.5%, failed** / 96.7% | 87.2% (failed) / 80.1% (failed) |

Cause, read after scoring: measured around the level-adjusted usual, the spread now includes the usual's own error (8 history values and 7 level days), so it is wider and closer to honest. With the limit fixed at 5, a spike of 8 noise widths often stays inside the band. The level factor also absorbs a lasting shift within about four days, so shifts are missed. The old code's spread leaves out the usual's own error, which is why it is narrow enough to catch these.

**Row 7 stops here, as declared: "finds empty days; weak otherwise".** Code reverted to the version before both attempts (5d64209). Two attempts, both failed, both kept in the record.
