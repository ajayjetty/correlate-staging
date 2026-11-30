# Seed sweep, seeds 3001 to 3030

Each row is one check from `correlate demo`, run on made-up data built with each seed. Made-up data only.

| Check | Kind | Passed |
|---|---|---|
| support_ticket_count: planted +0.35, found in the right direction | found | 30 of 30 |
| support_ticket_count: 95% interval contains +0.35 | covered | 29 of 30 |
| late_invoices: planted +0.80, found in the right direction | found | 30 of 30 |
| late_invoices: 95% interval contains +0.80 | covered | 26 of 30 |
| plan=basic: planted +0.50, found in the right direction | found | 30 of 30 |
| plan=basic: 95% interval contains +0.50 | covered | 27 of 30 |
| newsletter_open_count: placebo, must not hold up | placebo | 30 of 30 |
| webinar_invite_count: placebo, must not hold up | placebo | 30 of 30 |
| seats: placebo, must not hold up | placebo | 30 of 30 |
| invoiced_amount: placebo, must not hold up | placebo | 30 of 30 |
| region=south: placebo, must not hold up | placebo | 24 of 24 |
| region=east: placebo, must not hold up | placebo | 21 of 21 |
| region=west: placebo, must not hold up | placebo | 26 of 26 |
| login_count: moves with a hidden trait, expected lower | found | 30 of 30 |
| cause discount_offer_count: planted -0.70, effect found | found | 30 of 30 |
| cause discount_offer_count: 95% interval contains -0.70 | covered | 29 of 30 |
| cause webinar_invite_count: placebo, no effect planted | placebo | 27 of 30 |
| region=north: placebo, must not hold up | placebo | 19 of 19 |
