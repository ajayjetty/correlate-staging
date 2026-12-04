# Packs

Correlate is open core. This repository is the engine, the command line, the report, one worked example on made-up data, and the docs, under MIT. Analysis packs for particular lines of business are separate packages, kept in a separate repository, and are not part of this one.

## What a pack is

A pack is an installed Python package that adds feature builders. It registers itself under the entry point group `correlate.packs`:

```toml
# the pack's own pyproject.toml
[project.entry-points."correlate.packs"]
retail = "correlate_retail:PACK"
```

```python
# correlate_retail/__init__.py
import pandas as pd
from correlate.packs import Pack
from correlate.features import FeatureBuilder

def returns_share(view, lookback):
    """Share of events in the lookback window that were returns."""
    recent = view.events[view.events["time"] >= view.at - lookback]
    kinds = recent.groupby("id")["kind"].apply(lambda k: (k == "return").mean())
    return pd.DataFrame({"retail.returns_share": kinds.reindex(view.entities.index).fillna(0.0)})

PACK = Pack("retail", "Features for shops", (FeatureBuilder("returns_share", "share of events that were returns", returns_share),), engines=("0.1",))
```

A study turns it on with `"packs": ["retail"]`. `correlate packs` lists what is installed.

## The rules, and how each is kept

| Rule | Kept by |
|---|---|
| A builder gets a `View`, which holds only records from before the snapshot moment. It cannot see the future because it is never given it | `src/correlate/history.py`, `tests/test_boundary.py::test_a_pack_adds_features_and_sees_only_the_past` |
| A builder returns one row per entity, numbers only, every column named `<pack>.<name>` | `src/correlate/packs.py` `check_output`, `tests/test_boundary.py::test_a_pack_column_without_its_prefix_is_refused` |
| The engine never imports a pack by module name; it finds packs only through the entry point group | `tests/test_boundary.py::test_core_imports_only_its_own_dependencies` |
| A pack may state the Correlate versions it works with (`engines`). Any other version is refused, with both named | `tests/test_boundary.py::test_a_pack_for_another_version_is_refused` |
| A missing pack is named, not skipped | `tests/test_boundary.py::test_a_missing_pack_is_named` |

The interface a pack depends on is `correlate.packs.Pack`, `correlate.features.FeatureBuilder` and `correlate.history.View`. A change to any of them is a breaking change and is listed in `CHANGELOG.md`.
