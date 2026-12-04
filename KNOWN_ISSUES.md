# Known issues

Every open problem we know about, in plain words. A line leaves this file only with the evidence that it is fixed.

| Issue | What happens | How often | What to do |
|---|---|---|---|
| Main study never run on real records here | Its results are on made-up data, which is cleaner than real data. Rows 3, 7, 8 and 10 have been run on real data | Until the owner's hand test | Read results on your own records with care; report what looks wrong |
| Hidden traits bend estimates | A trait nobody recorded that drives both a feature and the outcome makes a link, and can bias a cause estimate. The example shows it on purpose (logins) | Unknown on real data | Name every confounder you can in a cause question; read the "leave one confounder out" rows |
| Who is left shapes links | When some entities leave early, those who remain differ. Tenure can then move with staying with no effect of its own | Seen in the worked example: tenure "held up" on some seeds of the first example | Read tenure-like features as descriptions of who is left |
| One window length | Features are counts over one lookback window. Trends inside it, order of events and seasons are not looked at | Always in V1 | Add your own features through a pack, or as entity columns |
| One average effect | Effects that differ between groups are not searched for | Always in V1 | Run a study per group if you suspect it |
| Treated means "any" | A cause question compares any amount of the treatment in the window with none | Always in V1 | Make a 0/1 event for the treatment you mean |
| Whole files in memory | CSV files are read whole; a very large file can use a lot of memory | Not measured beyond 3,000 entities and about 200,000 events | Cut the data to the period you study |
| Threads | numpy may use every core for its maths. The tests set it to one; the command does not | On every run | Set `OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1` to keep it light. One core ran the demo in about 13 seconds of processor time |
| No secret scan of history yet | `gitleaks` or similar has not been run | Once, before any publish | Owner's yes to install and run it |
| No accessibility check of the report yet | The report has not been through an automated checker | Once | Owner's yes to install one |
| A development tool has a known advisory | `pip-audit` reports PYSEC-2026-1845 in pytest 8.4.2. The fix (9.0.3) needs Python 3.10 or newer, and Correlate supports 3.9. pytest is used only to run the tests and does not ship | Development only | Run the tests on Python 3.10 or newer if this matters to you |
| Dependabot asks to raise minimum versions | Its pull requests raise lower bounds (for example scipy to 1.15.3), which would drop Python 3.9. They are left open, not merged | Monthly | Owner to decide whether V1 keeps Python 3.9 |
| No static type checker yet | The code has type hints but mypy or pyright is not run, so a wrong type is caught only by tests | Always, until added | A V2 task; contributions welcome |
| An effect carried by a few entities can pass the cause tests | Judged run by run, the 80 percent test fails an estimate carried by one entity. In a made-up case where 3 of 300 entities carry the whole effect, it still passed, with a wide interval (0.10 to 1.24 on the log-odds) | Found in review, 2026-11-24 | Read the interval; check whether a few large entities dominate the rows |
| A placebo can be given a cause verdict | 7 of 130 unused data sets (5.4%) said "effect found" for a treatment with no effect. That is about what a 95% interval allows; the refutation tests did not lower it | Measured 2026-11-29 | Treat one verdict as weak evidence; repeat on later data |
| Intervals cover a little under 95% | 1,999 of 2,120 (94.3%) on 530 unused seeds. Cause found: a trait nobody recorded that drives the outcome. With it off, 382 of 400 (95.5%) | Measured 2026-11-30 and 2026-12-03 | Read intervals as slightly too narrow |
| Records prepared with the future | See docs/LIMITS.md | Cannot be seen in one export | Run compare-cut on two exports |
| Anomaly flags are weak on uneven sales | On a real shop it caught every empty day but only about a third of days with three times the sales or units | Measured 2026-12-04 | Treat no flag as no news, not as all clear |
| Customer value forecasts are unreliable | Purchases were 63% too high in one half-year, 2% too low in the next | Measured 2026-12-04 | Use the ranking, not the totals |
