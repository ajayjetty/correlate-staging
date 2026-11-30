# Seed sweep, seeds 4001 to 4100

Each row is one check from `correlate demo`, run on made-up data built with each seed. Made-up data only.

| Check | Kind | Passed |
|---|---|---|
| support_ticket_count: planted +0.35, found in the right direction | found | 100 of 100 |
| support_ticket_count: 95% interval contains +0.35 | covered | 91 of 100 |
| late_invoices: planted +0.80, found in the right direction | found | 100 of 100 |
| late_invoices: 95% interval contains +0.80 | covered | 95 of 100 |
| plan=basic: planted +0.50, found in the right direction | found | 100 of 100 |
| plan=basic: 95% interval contains +0.50 | covered | 93 of 100 |
| newsletter_open_count: placebo, must not hold up | placebo | 100 of 100 |
| webinar_invite_count: placebo, must not hold up | placebo | 100 of 100 |
| seats: placebo, must not hold up | placebo | 99 of 100 |
| invoiced_amount: placebo, must not hold up | placebo | 99 of 100 |
| region=east: placebo, must not hold up | placebo | 76 of 76 |
| region=north: placebo, must not hold up | placebo | 78 of 78 |
| region=south: placebo, must not hold up | placebo | 76 of 76 |
| login_count: moves with a hidden trait, expected lower | found | 100 of 100 |
| cause discount_offer_count: planted -0.70, effect found | found | 100 of 100 |
| cause discount_offer_count: 95% interval contains -0.70 | covered | 91 of 100 |
| cause webinar_invite_count: placebo, no effect planted | placebo | 96 of 100 |
| region=west: placebo, must not hold up | placebo | 70 of 70 |
