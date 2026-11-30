# What Correlate cannot tell you

- **Why something happened.** A link (a feature that moves with the outcome) can come from a cause nobody recorded. Only cause questions try to rule that out, and only for the confounders you name.
- **That a cause is real.** A cause question that survives its tests is an estimate that was not easily broken, under assumptions you wrote. If an assumption is false, the estimate can be wrong in either direction.
- **What will happen after you change something.** The test period checks that a pattern repeats in time. A change to prices, staff or the product can break any pattern.
- **Anything about one customer.** Results are about groups of rows. A predicted chance for one entity is a rough guide, not a verdict.
- **Patterns that need finer timing.** Features are counts and totals over one fixed window. Order of events, trends inside the window and seasonality are not looked for in V1.
- **Effects that differ between groups.** V1 estimates one average effect per feature. It does not search for groups where an effect is stronger.
- **Small data.** Intervals get wide. With few outcomes (say under a hundred in the training period) most links will show as "no clear link", which is the honest answer.
- **Causes that are not 0/1.** A cause question compares "any" with "none" of the treatment in the lookback window.

These are also listed, with what to do about each, in [KNOWN_ISSUES.md](../KNOWN_ISSUES.md).

## Records prepared with the future

Correlate cuts every table by date. It cannot see how a table was made. If only customers who came back later are listed, if leaving is dated by what came after it, or if an attribute is today's value, the future is already inside the files and one export cannot show it: the run completes and looks better than it is. Attributes have no dates and are taken as known at every snapshot.

`correlate compare-cut early.json full.json --cut YYYY-MM-DD` compares the same preparation run on records up to an early day and on all records. Any difference at a past moment proves later records were used, or old ones corrected. No difference covers only those two exports; packs are not compared. Two smaller uses of the whole file remain inside the engine: the list of category levels and the list of event kinds.
