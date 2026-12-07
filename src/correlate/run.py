"""One study, start to finish: read, cut into snapshots, measure links, score the later period, test causes."""

from __future__ import annotations

import math
from dataclasses import asdict
from typing import Any

from . import __version__, causal, packs, stats
from .config import Study
from .history import read_tables
from .more import more
from .packs import Pack
from .panel import build_panel, usable_features
from .records import problems


def run(study: Study, registry: dict[str, Pack] | None = None) -> dict[str, Any]:
    tables = read_tables(study)
    loaded = packs.load(study.packs, registry)
    panel = build_panel(study, tables, loaded)
    usable = usable_features(panel)
    names = [f.name for f in usable]
    rows = panel.rows
    stats.check_enough(rows)
    for q in study.causes:
        causal.check_question(q, names)
    parts = {p: rows[rows["part"] == p] for p in ("train", "test")}
    assoc = stats.associations(rows, names)
    adj = stats.adjusted(rows, names)
    for a in assoc:
        a["adjusted"] = adj["terms"][a["feature"]]
    pred = stats.prediction(rows, names, adj["coef"], study.seed)
    causes = [causal.test_cause(rows, q, names, study.seed) for q in study.causes]
    s = study.snapshots
    return {
        "correlate_version": __version__,
        "study": study.name,
        "outcome": study.outcome.label,
        "setup": {
            "snapshot_every_days": s.every_days,
            "lookback_days": s.lookback_days,
            "horizon_days": s.horizon_days,
            "first_snapshot": str(s.first),
            "last_snapshot": str(s.last),
            "test_from": str(study.test_from),
            "snapshots_dropped_at_the_split": panel.dropped_gap,
            "outcome_repeats": study.outcome.repeats,
            "packs": [p.name for p in loaded],
        },
        "records_to_check": problems(study, tables),
        "counts": {
            p: {
                "rows": int(len(d)),
                "entities": int(d["entity"].nunique()),
                "snapshots": int(d["at"].nunique()),
                "outcome_rate": float(d["label"].mean()),
                "first": str(d["at"].min().date()),
                "last": str(d["at"].max().date()),
            }
            for p, d in parts.items()
        },
        "features": [{**asdict(f), "usable": f in usable} for f in panel.features],
        "associations": sorted(assoc, key=lambda a: -abs(math.log(a["train"]["odds_ratio_per_sd"])) if a["train"] else 0.0),
        "rate_over_time": [
            {"at": str(at.date()), "rows": int(len(g)), "rate": float(g["label"].mean()), "part": str(g["part"].iloc[0])} for at, g in rows.groupby("at")
        ],
        "prediction": pred,
        "causes": causes,
        "more": more(study, tables, rows, names),
    }


def describe_cut(study: Study) -> list[str]:
    """How the records will be cut, in lines of text, after every check that comes before the statistics."""
    tables = read_tables(study)
    panel = build_panel(study, tables, packs.load(study.packs))
    rows = panel.rows
    stats.check_enough(rows)
    names = [f.name for f in usable_features(panel)]
    for q in study.causes:
        causal.check_question(q, names)
    out = [
        f"Study: {study.name}",
        f"Entities: {len(tables.entities)}  Snapshot moments: {len(panel.moments)}  Dropped at the split: {panel.dropped_gap}",
    ]
    for part in ("train", "test"):
        d = rows[rows["part"] == part]
        out.append(
            f"{part:5s}: {len(d)} rows, {d['entity'].nunique()} entities, outcome rate {d['label'].mean():.2%}, "
            f"{d['at'].min().date()} to {d['at'].max().date()}"
        )
    return [*out, f"Features ({len(panel.features)}): {', '.join(f.name for f in panel.features)}"]
