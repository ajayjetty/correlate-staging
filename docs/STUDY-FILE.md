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
| `entity.tenure` | no, default `true` | `false` leaves out `tenure_days`. Use it when start dates are missing, invented or a placeholder: tenure is then only calendar time, and the model carries any drift in the training period on into the later one. The start date is still used to decide who has a full lookback window |
| `events.file`, `events.time`, `events.kind` | no | Dated events. Each kind becomes a count over the lookback window. `events.id` defaults to `entity.id` |
| `readings.file`, `time`, `sensor`, `value` | no | Numeric readings over time (sensors, scores, balances). Per sensor: `<sensor>_mean` over the lookback window and `<sensor>_change`, the later half's mean minus the earlier half's. An entity with no reading in a half stops the run: nothing is filled in. `readings.id` defaults to `entity.id` |
| `invoices.file`, `due`, `paid`, `amount` | no | One row per invoice. `paid` may be blank (not paid). Gives `late_invoices` and `invoiced_amount` |
| `invoices.id` | no | The id column of the invoice table. Defaults to `entity.id` |
| `outcome.file`, `outcome.time` | yes | One row per time the outcome happened |
| `outcome.id` | no | The id column of the outcome table. Defaults to `entity.id` |
| `outcome.label` | yes | The outcome in words, used throughout the report |
| `outcome.repeats` | no, default `false` | `false`: the outcome happens once (leaving), and an entity stops being counted after it. `true`: it can happen again (a late payment) |
| `snapshots.first`, `snapshots.last` | yes | The first and last snapshot moments, `YYYY-MM-DD` |
| `snapshots.every_days` | yes | Days between snapshot moments |
| `snapshots.lookback_days` | yes | How far back features look |
| `snapshots.horizon_days` | yes | How far ahead the label looks. `last` plus this must not pass the last date in your data |
| `split.test_from` | yes | Snapshots from this date on are the test period. Snapshots whose outcome window would reach past it are dropped |
| `causes` | no | Cause questions. Each needs a `treatment` (a feature name; above zero counts as treated), `confounders` (a list of feature names) and `assumptions` (a list of at least one sentence). `correlate check` refuses a name that is not a usable feature |
| `packs` | no | Names of installed packs to use. See [PACKS.md](PACKS.md) |
| `seed` | no, default `7` | Seed for the bootstrap and the refutation tests, so a run can be repeated exactly |

Feature names are shown by `correlate check`. Built-in ones: `tenure_days`, each number attribute by its column name, each category level as `column=level`, `<kind>_count` for each event kind, `days_since_last_event`, `late_invoices`, `invoiced_amount`.

## Reading from a database

Any table can come from a local SQLite database instead of a CSV. Name the database once, and give a `query` in place of `file`:

```json
"database": "records.db",
"entity": { "query": "SELECT id AS customer_id, signup_date, plan FROM customers", "id": "customer_id", "start": "signup_date", "attributes": { "plan": "category" } }
```

Each query must be one `SELECT`. The database is opened read-only, and a query that tries to change, create or attach anything is refused. Dates must be stored as text in the form below. Other databases are not supported yet: export to CSV.

## Dates and blanks

Dates must be ISO 8601: `YYYY-MM-DD`, with or without a time (`2024-03-01 09:30`, `2024-03-01T09:30:00Z`). A time zone is converted to UTC. Day-first or month-first dates such as `03/01/2024` are refused, never guessed. An invoice paid on its due day is on time whatever the hour. A blank date is refused, except a blank `paid` on an invoice. An outcome dated before its entity started is refused. A number attribute that holds text is refused. A feature with a blank value is refused: fill it in your data or leave the column out. Nothing is filled in for you. Files may be saved with or without a byte order mark; an empty file is refused.
