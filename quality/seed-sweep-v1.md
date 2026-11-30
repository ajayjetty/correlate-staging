# Seed sweep, seeds 1 to 20

**Superseded.** First example, seeds also used while adjusting it, and two placebos that were copies of each other. Kept as a record. Use `quality/seed-sweep-v2.md`.

Each row is one check from `correlate demo`, run on made-up data built with each seed. Made-up data only.

| Check | Kind | Passed |
|---|---|---|
| support_ticket_count: planted +0.35, found in the right direction | found | 20 of 20 |
| support_ticket_count: 95% interval contains +0.35 | covered | 20 of 20 |
| late_invoices: planted +0.80, found in the right direction | found | 20 of 20 |
| late_invoices: 95% interval contains +0.80 | covered | 19 of 20 |
| plan=basic: planted +0.50, found in the right direction | found | 20 of 20 |
| plan=basic: 95% interval contains +0.50 | covered | 18 of 20 |
| newsletter_open_count: placebo, must not hold up | placebo | 20 of 20 |
| webinar_invite_count: placebo, must not hold up | placebo | 20 of 20 |
| seats: placebo, must not hold up | placebo | 20 of 20 |
| invoiced_amount: placebo, must not hold up | placebo | 20 of 20 |
| region=south: placebo, must not hold up | placebo | 16 of 16 |
| region=east: placebo, must not hold up | placebo | 16 of 16 |
| region=north: placebo, must not hold up | placebo | 15 of 15 |
| login_count: moves with a hidden trait, expected lower | found | 20 of 20 |
| cause discount_offer_count: planted -0.70, effect found | found | 20 of 20 |
| cause discount_offer_count: 95% interval contains -0.70 | covered | 20 of 20 |
| cause webinar_invite_count: placebo, no effect planted | placebo | 20 of 20 |
| region=west: placebo, must not hold up | placebo | 13 of 13 |
