# Contributing

Thank you for looking. This project is private for now and takes no outside contributions yet; this file is how it will work when it opens.

## Set up

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install --upgrade pip
```

An editable install needs pip 21.3 or newer; the pip that comes with Python 3.9 on macOS is older.

```bash
.venv/bin/pip install -c requirements.lock -e ".[dev]"
```

## Before you open a pull request

```bash
.venv/bin/ruff check src tests scripts
```

```bash
.venv/bin/ruff format --check src tests scripts
```

```bash
.venv/bin/pytest
```

The tests need no network and no data of yours, and take under a minute.

## What a change needs

- **A test that fails without it.** For a statistics change, a test on data where the right answer is known: plant it, then recover it.
- **No new claim without proof.** If you add a line to the README's claim table, name the test that proves it.
- **Words follow evidence.** Do not let the report say "cause", "drives" or "because" about anything that is not a cause question that passed its tests.
- **No leakage.** Feature code takes a `View` and nothing else. If you touch `history.py` or `panel.py`, `tests/test_leakage.py` must still pass unchanged.
- **Made-up data only.** No real person, company, address or record anywhere: code, tests, docs or commits.
- **Known issues stay listed.** If you find a limit, add it to `KNOWN_ISSUES.md`. If you fix one, remove it with the test that shows it is fixed.

## Packs

Analysis packs live outside this repository (see `docs/PACKS.md`). A change here that a pack would notice (`Pack`, `FeatureBuilder`, `View`) is a breaking change and goes in `CHANGELOG.md`.

## Good first issues

- A chart of the outcome rate over snapshot moments.
- An `--only` option on `correlate run` to skip the cause questions.
- Reading Parquet as well as CSV.
