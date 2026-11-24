# The study file

A study is one JSON file. File paths inside it are relative to the study file. Every field is checked when the file is read, and a problem is reported with the field's name. `correlate example <folder>` writes a complete one to copy.

```json
{
  "name": "Who leaves in the next 30 days",
  "entity":   { "file": "customers.csv", "id": "customer_id", "start": "signup_date",
                "attributes": { "plan": "category", "seats": "number" } },
  "events":   { "file": "events.csv", "time": "time", "kind": "kind" },
  "invoices": { "file": "invoices.csv", "due": "due_date", "paid": "paid_date", "amount": "amount" },
  "outcome":  { "file": "cancellations.csv", "time": "left_on", "label": "cancels in the next 30 days", "repeats": false },
  "snapshots": { "first": "2023-06-30", "last": "2025-12-16", "every_days": 30, "lookback_days": 90, "horizon_days": 30 },
  "split":    { "test_from": "2025-02-19" },
  "causes": [
    { "treatment": "discount_offer_count", "confounders": ["plan=basic"],
      "assumptions": ["Discounts were offered based on the plan, and on nothing else that also drives cancelling."] }
  ],
  "packs": [],
  "seed": 7
}
```

## Fields

| Field | Required | Meaning |
|---|---|---|
| `name` | no | A title for the report. Defaults to the folder's name |
| `entity.file`, `entity.id` | yes | One row per entity. The id must be unique |
| `entity.start` | yes | The date the entity began (signed up, opened the account). An entity is counted from `lookback_days` after this |
| `entity.attributes` | no | Columns to use as features: `"number"` or `"category"`. A category gets one 0/1 feature per level; the most common level is the comparison and gets none |
| `events.file`, `events.time`, `events.kind` | no | Dated events. Each kind becomes a count over the lookback window. `events.id` defaults to `entity.id` |
| `invoices.file`, `due`, `paid`, `amount` | no | One row per invoice. `paid` may be blank (not paid). Gives `late_invoices` and `invoiced_amount` |
| `outcome.file`, `outcome.time` | yes | One row per time the outcome happened |
| `outcome.label` | yes | The outcome in words, used throughout the report |
| `outcome.repeats` | no, default `false` | `false`: the outcome happens once (leaving), and an entity stops being counted after it. `true`: it can happen again (a late payment) |
| `snapshots.first`, `snapshots.last` | yes | The first and last snapshot moments, `YYYY-MM-DD` |
| `snapshots.every_days` | yes | Days between snapshot moments |
| `snapshots.lookback_days` | yes | How far back features look |
| `snapshots.horizon_days` | yes | How far ahead the label looks. `last` plus this must not pass the last date in your data |
| `split.test_from` | yes | Snapshots from this date on are the test period. Snapshots whose outcome window would reach past it are dropped |
| `causes` | no | Cause questions. Each needs a `treatment` (a feature name; above zero counts as treated), `confounders` (feature names) and `assumptions` (at least one sentence) |
| `packs` | no | Names of installed packs to use. See [PACKS.md](PACKS.md) |
| `seed` | no, default `7` | Seed for the bootstrap and the refutation tests, so a run can be repeated exactly |

Feature names are shown by `correlate check`. Built-in ones: `tenure_days`, each number attribute by its column name, each category level as `column=level`, `<kind>_count` for each event kind, `days_since_last_event`, `late_invoices`, `invoiced_amount`.

## Dates and blanks

Dates are read by pandas; `YYYY-MM-DD` is safest. A blank date is refused, except a blank `paid` on an invoice. A number attribute that holds text is refused. A feature with a blank value is refused: fill it in your data or leave the column out. Nothing is filled in for you.
