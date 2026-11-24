# Known issues

Every open problem we know about, in plain words. A line leaves this file only with the evidence that it is fixed.

| Issue | What happens | How often | What to do |
|---|---|---|---|
| Never run on real records | Every result so far is on made-up data, which is cleaner than real data | Always, until the owner's hand test | Read results on your own records with care; report what looks wrong |
| Hidden traits bend estimates | A trait nobody recorded that drives both a feature and the outcome makes a link, and can bias a cause estimate. The example shows it on purpose (logins) | Unknown on real data | Name every confounder you can in a cause question; read the "leave one confounder out" rows |
| Who is left shapes links | When some entities leave early, those who remain differ. Tenure can then move with staying with no effect of its own | Seen in the worked example: tenure "held up" on some seeds | Read tenure-like features as descriptions of who is left |
| Interval coverage is close to, not exactly, 95% | Over 20 seeds the intervals contained the planted value 77 of 80 times. With a hidden trait, the logistic model's estimates shrink a little toward zero | Measured: `quality/seed-sweep.md` | Read the interval, not only the point |
| One window length | Features are counts over one lookback window. Trends inside it, order of events and seasons are not looked at | Always in V1 | Add your own features through a pack, or as entity columns |
| One average effect | Effects that differ between groups are not searched for | Always in V1 | Run a study per group if you suspect it |
| Treated means "any" | A cause question compares any amount of the treatment in the window with none | Always in V1 | Make a 0/1 event for the treatment you mean |
| Whole files in memory | CSV files are read whole; a very large file can use a lot of memory | Not measured beyond 3,000 entities and about 200,000 events | Cut the data to the period you study |
| Threads | numpy may use every core for its maths. The tests set it to one; the command does not | On every run | Set `OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1` to keep it light. One core ran the demo in about 7 seconds |
| No secret scan of history yet | `gitleaks` or similar has not been run | Once, before any publish | Owner's yes to install and run it |
| No accessibility check of the report yet | The report has not been through an automated checker | Once | Owner's yes to install one |
