"""The pack boundary.

A pack is a separate installed Python package that adds feature builders for one line of business. It
registers itself under the entry point group `correlate.packs`, pointing at a `Pack` object. The engine finds
packs by name from the study file's `packs` list and never imports a pack's code by its module name.

Rules a pack lives by, enforced here:
- its builders receive a `View`, which holds only what was known before the snapshot;
- each builder returns one row per entity in the view, numeric columns only, named with the pack's prefix.

This module, and the rest of `correlate`, never imports a pack. `tests/test_boundary.py` checks that.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib.metadata import entry_points

import numpy as np
import pandas as pd

from . import __version__
from .config import StudyError
from .features import FeatureBuilder

GROUP = "correlate.packs"


@dataclass(frozen=True)
class Pack:
    name: str
    describe: str
    builders: tuple[FeatureBuilder, ...] = field(default_factory=tuple)
    engines: tuple[str, ...] = ()  # Correlate versions it works with, as "0.1"; empty means it does not say


def _entry_points():
    eps = entry_points()
    if hasattr(eps, "select"):
        return list(eps.select(group=GROUP))
    return list(eps.get(GROUP, []))


def installed() -> dict[str, object]:
    return {ep.name: ep for ep in _entry_points()}


def load(names: tuple[str, ...], registry: dict[str, Pack] | None = None) -> list[Pack]:
    """Load packs by name. `registry` lets tests pass packs directly instead of installing them."""
    found = []
    eps = installed() if registry is None else {}
    for name in names:
        if registry is not None and name in registry:
            pack = registry[name]
        elif name in eps:
            pack = eps[name].load()
        else:
            have = sorted(registry or eps)
            raise StudyError(f"pack '{name}' is not installed. Installed packs: {', '.join(have) or 'none'}")
        if not isinstance(pack, Pack):
            raise StudyError(f"pack '{name}' does not point at a correlate.packs.Pack object")
        if pack.engines and __version__.rsplit(".", 1)[0] not in pack.engines:
            raise StudyError(f"pack '{name}' works with Correlate {', '.join(pack.engines)}, and this is {__version__}. Install a matching version of either")
        found.append(pack)
    return found


def check_output(pack: Pack, builder: FeatureBuilder, frame: pd.DataFrame, index: pd.Index) -> pd.DataFrame:
    where = f"pack '{pack.name}', builder '{builder.name}'"
    if not isinstance(frame, pd.DataFrame):
        raise StudyError(f"{where}: must return a table")
    if frame.index.has_duplicates or len(frame) != len(index) or set(frame.index) != set(index):
        raise StudyError(f"{where}: must return exactly one row per entity in the view")
    if frame.columns.has_duplicates:
        raise StudyError(f"{where}: returns the same column name twice")
    for col in frame.columns:
        if not str(col).startswith(f"{pack.name}."):
            raise StudyError(f"{where}: column '{col}' must start with '{pack.name}.'")
        if not pd.api.types.is_numeric_dtype(frame[col]):
            raise StudyError(f"{where}: column '{col}' must hold numbers")
        if np.isinf(frame[col].to_numpy(dtype=float)).any():
            raise StudyError(f"{where}: column '{col}' holds an infinite value")
    return frame.reindex(index).astype(float)
