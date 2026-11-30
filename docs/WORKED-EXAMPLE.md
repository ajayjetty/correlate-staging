# The worked example

`correlate demo` builds a made-up subscription business (`src/correlate/example.py`), with effects planted on purpose, then runs the study and checks that the answers come back. Nothing in it is real.

## What it holds

3,000 made-up customers over about three years, steps of 30 days. Tables: `customers.csv` (plan, seats, region), `events.csv` (logins, support tickets, newsletter opens, discount offers, webinar invites), `invoices.csv` (monthly, some paid late) and `cancellations.csv`.

## What was planted

On the log-odds of cancelling in the next 30 days:

| Planted | Size | Kind |
|---|---|---|
| Each support ticket in the last 90 days | +0.35 | cause in the made-up world, reported as a link |
| Each invoice paid late in the last 90 days | +0.80 | cause in the made-up world, reported as a link |
| Basic plan instead of pro | +0.50 | reported as a link |
| A hidden "how much they use it" trait | -0.60 per unit | never shown to the engine |
| A discount offer in the last 90 days | -0.70 | asked as a cause question |
| Newsletter opens, webinar invites, seats, invoice totals, region | none | placebos |

Two things are built in to catch an engine that is wrong in the usual ways:

- **Logins cause nothing**, but they rise with the hidden trait, so they move with staying. The engine must report logins as a link that holds up, which is true, and must not call it a cause.
- **Discounts go mostly to basic-plan customers**, who leave more. A plain comparison of offered and not offered understates the benefit. Adjusting for the plan recovers the planted -0.70.

Not checked either way: tenure and days since the last event. Nothing was planted on them, but low-usage customers leave early, so long-staying customers are mostly high-usage ones. Tenure can then honestly move with staying. That is a real link in the data, made by who is left.

The example was tuned: discounts first depended on logins, and the estimate came back near -0.5 against -0.7. The assignment rule was changed to the plan so the stated assumption is true. The login case is a real weakness of adjustment, not shown here.

## What counts as recovered

`check_against_truth` in `src/correlate/report.py`:

- **found**: the adjusted estimate points the planted way and its 95% interval excludes zero; for the cause question, the verdict is "effect found, survived the tests";
- **placebo**: nothing planted, and the feature is not reported as a link that held up (for the webinar cause question: no effect found);
- **covered**: the 95% interval contains the planted value. By design this misses about one time in twenty, so it is measured over many seeds, not demanded on each.

## Over 30 unused seeds

`python scripts/seed_sweep.py 3001 3030` runs the example on 30 made-up data sets whose seeds were not used while building it. Result, in [quality/seed-sweep-v2.md](../quality/seed-sweep-v2.md): planted effects found 30 of 30; intervals contained the planted value 111 of 120 times (92.5%); the webinar placebo was wrongly given "effect found" 3 of 30 times. The demo's own seed is one data set from the same generator.

## What this does and does not show

It shows the engine is wired correctly: it recovers known answers and does not report effects that are not there, including when a confounder or a hidden trait is set up to mislead it. It does not show that it will find something in your records, or that your records meet the assumptions. Made-up data is cleaner than real data.
