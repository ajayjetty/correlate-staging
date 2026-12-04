"""The further analyses in the report: how long until the outcome, rising or falling activity, the calendar month held
fixed, and two more ways to read a cause question. Each either gives its figures or says why it could not be done
(`not_done`), so one that does not fit a study never stops the report and is never left out quietly."""

from __future__ import annotations

from typing import Any, Callable

import numpy as np
import pandas as pd

from .config import CauseQuestion, Study, StudyError
from .effects import by_level, doubly_robust
from .history import Tables, view_before
from .panel import last_known_date
from .stats import MIN_OUTCOMES, is_yes_no
from .survival import hazard, survival_curve
from .timing import link, trends

DAY = pd.Timedelta(days=1)


def _try(fn: Callable[..., Any], *args) -> Any:
    try:
        return fn(*args)
    except StudyError as e:
        return {"not_done": str(e)}


def _once_from_a_known_start(study: Study) -> None:
    if study.outcome.repeats:
        raise StudyError("the outcome can happen more than once, so there is no single time until it")
    if not study.entity.tenure:
        raise StudyError("the study says start dates are not reliable (entity.tenure is false)")


def how_long(study: Study, tables: Tables) -> dict:
    """Share still without the outcome, by days since the start. Days count from 1, the start day."""
    _once_from_a_known_start(study)
    end = last_known_date(tables)
    starts = tables.entities["start"]
    begin = min(d["time"].min() for d in (tables.events, tables.outcomes) if d is not None and len(d))
    # An entity from before the records begin is listed only if it lasted until then, so counting it would flatter the curve.
    used = starts[(starts >= begin.normalize()) & (starts <= end)]
    if len(used) == 0:
        raise StudyError("every entity started before the records begin, so none was followed from its own start")
    when = tables.outcomes.groupby("id")["time"].min().reindex(used.index)
    curve = survival_curve((when.fillna(end) - used).dt.days + 1, when.notna().astype(int))
    if curve.empty:
        raise StudyError("no entity followed from its start had the outcome")
    half = curve.loc[curve["share"] <= 0.5, "time"]
    return {
        "entities": int(len(used)),
        "left_out": int(len(starts) - len(used)),
        "half_by_day": float(half.iloc[0]) if len(half) else None,
        "curve": [{k: None if np.isnan(v) else float(v) for k, v in r.items()} for r in curve.to_dict("records")],
    }


def sooner_or_later(study: Study, tables: Tables, train: pd.DataFrame, names: list[str]) -> dict:
    """Hazard ratio of each feature with the others, and the time since the start, held fixed."""
    _once_from_a_known_start(study)
    s = study.snapshots
    if s.horizon_days > s.every_days:
        raise StudyError("outcome windows overlap (the horizon is longer than the time between snapshots)")
    # Time since the start is what the model follows, so it cannot also be a feature.
    use = [n for n in names if n != "tenure_days"]
    start = train["entity"].map(tables.entities["start"])
    when = train["entity"].map(tables.outcomes.groupby("id")["time"].min())
    entered = (train["at"] - start).dt.days
    sd = pd.Series({n: 1.0 if is_yes_no(train[n]) else float(train[n].std()) for n in use})
    rows = (train[use] / sd).assign(entity=train["entity"], event=train["label"], start=entered.astype(float))
    rows["stop"] = np.where(train["label"] == 1, (when - start).dt.days + 1, entered + s.horizon_days).astype(float)
    return {n: {k.replace("log_hazard", "ratio"): float(np.exp(v)) for k, v in r.items()} for n, r in hazard(rows, use).items()}


def activity(study: Study, tables: Tables, rows: pd.DataFrame) -> dict:
    """Is rising or falling activity linked with the outcome? One event kind at a time, in both periods."""
    if tables.events is None:
        raise StudyError("the study has no events table")
    kinds = sorted(tables.events["kind"].unique())
    lookback = pd.Timedelta(days=study.snapshots.lookback_days)
    parts = []
    for at, g in rows.groupby("at"):
        parts.append(trends(view_before(tables, at), lookback, kinds).reindex(g["entity"]).set_axis(g.index))
    t = pd.concat(parts).reindex(rows.index)
    out = {}
    for k, col in zip(kinds, t.columns):
        sd = float(t.loc[rows["part"] == "train", col].std())
        if sd == 0:
            out[k] = {"not_done": "it never rises or falls in the earlier period"}
            continue
        d = rows[["entity", "label", "at", "part"]].assign(x=t[col] / sd)
        out[k] = {p: _try(_ratio, d[d["part"] == p], "x") for p in ("train", "test")}
    return out


def _ratio(rows: pd.DataFrame, name: str, month: bool = False, per: float = 1.0) -> dict:
    if rows[name].std() == 0:
        raise StudyError("it does not vary in this period")
    r = link(rows, name, month)
    return {"ratio": float(np.exp(r["log_odds"] * per)), "low": float(np.exp(r["low"] * per)), "high": float(np.exp(r["high"] * per))}


def month_fixed(train: pd.DataFrame, names: list[str]) -> dict:
    """Each feature's own link again, with the calendar month held fixed."""
    if pd.to_datetime(train["at"]).dt.month.nunique() < 2:
        raise StudyError("every earlier snapshot falls in the same month")
    return {n: _try(_ratio, train, n, True, 1.0 if is_yes_no(train[n]) else float(train[n].std())) for n in names}


def amounts(rows: pd.DataFrame, q: CauseQuestion) -> dict:
    """Does more of the treatment do more? Each count against none; the highest counts are put together until enough
    outcomes fall in the top group."""
    t = rows[q.treatment]
    if t.nunique() > 10:
        raise StudyError("the treatment takes more than 10 values")
    cap = max((v for v in t.unique() if rows.loc[t >= v, "label"].sum() >= MIN_OUTCOMES), default=t.min())
    d = rows.assign(__amount=t.clip(upper=cap))
    if d["__amount"].nunique() < 3:
        raise StudyError(f"too few outcomes ({MIN_OUTCOMES} are needed) to tell one treatment from several")
    few = d.groupby("__amount")["label"].sum()
    if (few < MIN_OUTCOMES).any():
        raise StudyError(f"a treatment amount has fewer than {MIN_OUTCOMES} outcomes")
    got = by_level(d, "__amount", list(q.confounders))
    return {
        "levels": [
            {
                "amount": f"{v:g}{' or more' if v == cap and t.max() > cap else ''}",
                "rows": int((d["__amount"] == v).sum()),
                **{new: float(np.exp(r[old])) for new, old in (("ratio", "log_odds"), ("low", "low"), ("high", "high"))},
            }
            for v, r in got.items()
        ]
    }


def more(study: Study, tables: Tables, rows: pd.DataFrame, names: list[str]) -> dict:
    train = rows[rows["part"] == "train"]
    causes = {}
    for q in study.causes:
        treated = rows.assign(__treated=(rows[q.treatment] > 0).astype(float))
        c = list(q.confounders)
        causes[q.treatment] = {"doubly_robust": _try(doubly_robust, treated, "__treated", c, c), "amounts": _try(amounts, rows, q)}
    return {
        "how_long": _try(how_long, study, tables),
        "sooner_or_later": _try(sooner_or_later, study, tables, train, names),
        "activity": _try(activity, study, tables, rows),
        "month_fixed": _try(month_fixed, train, names),
        "causes": causes,
    }
