"""Rows 3, 7 and 10 on real sales, against the pass marks in docs/V2-CRITERIA.md.

Usage: python scripts/real_score.py <folder from real_prepare.py> dev|held moved|anomalies|value
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from correlate.anomaly import flag
from correlate.drivers import PARTS, split, why_moved
from correlate.value import value

folder, part, what = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
SPLIT, FIT_END = pd.Timestamp("2010-12-01"), pd.Timestamp("2011-06-10")


def lines(name: str) -> pd.DataFrame:
    return pd.read_csv(folder / f"lines-{name}.csv", parse_dates=["time"], dtype={"invoice": str, "segment": str, "customer": str})


def moved() -> None:
    d = lines(part).rename(columns={"invoice": "order"})
    d["month"] = d["time"].dt.strftime("%Y-%m")
    rng = np.random.default_rng(31001)
    cols = ["period", "segment", "units", "amount", "order"]
    same, planted, seen, n = dict.fromkeys((*PARTS, "change"), 0), 0, 0, 0
    for month, m in d.groupby("month"):
        if month == "2011-12":
            continue  # nine days only
        table = m.groupby("segment")[["units", "amount"]].sum() / 2
        truth = split(table, table.assign(amount=table["amount"] * 1.1))["price"]
        for _ in range(20):
            orders = m["order"].unique()
            half = m["order"].isin(set(orders[rng.random(len(orders)) < 0.5])).astype(int)
            r = why_moved(m.assign(period=half)[cols], 0, 1, draws=300)
            for k in same:
                same[k] += r[k]["could_be_chance"]
            up = m.assign(period=half, amount=m["amount"] * np.where(half == 1, 1.1, 1.0))
            p = why_moved(up[cols], 0, 1, draws=300)["price"]
            planted += p["low"] <= truth <= p["high"]
            seen += not p["could_be_chance"]
            n += 1
    print(f"random halves of a month's orders: interval contains 0, of {n}:", same)
    print(f"prices raised 10% in one half: interval contains the planted amount {planted}, excludes 0 {seen}, of {n}")


def anomalies() -> None:
    d = lines("dev") if part == "dev" else pd.concat([lines("dev"), lines("held")])
    day = d["time"].dt.normalize()
    g = d.groupby(day)
    s = pd.DataFrame({"revenue": g["amount"].sum(), "units": g["units"].sum(), "orders": g["invoice"].nunique()}).asfreq("D").fillna(0.0)
    for name in s:
        f = flag(s[name])
        last_week = s[name].shift(7).reindex(f.index)
        if part == "held":
            f, last_week = f[f.index >= SPLIT], last_week[last_week.index >= SPLIT]
        is_open = f["value"] > 0
        o, lw = f[is_open], last_week[is_open]
        # The simple rule: how many times more or less than the same day last week, set to flag as many days as ours.
        away = np.abs(np.log((o["value"] / lw).where(lw > 0)))
        k = int(o["flagged"].sum())
        bar = away.nlargest(max(k, 1)).iloc[-1]
        caught = {}
        for label, times in (("tripled", 3.0), ("a third", 1 / 3), ("doubled", 2.0), ("half", 0.5)):
            v = o["value"] * times
            caught[label] = (((v < o["low"]) | (v > o["high"])).mean(), (np.abs(np.log(v / lw.where(lw > 0))) >= bar).mean())
        print(
            f"{name}: flagged {k} of {len(o)} days with sales ({k / len(o):.1%}); {int(f.loc[~is_open, 'flagged'].sum())} of {int((~is_open).sum())} empty days"
        )
        print("   caught, ours and the simple rule:", {a: f"{x:.0%} / {y:.0%}" for a, (x, y) in caught.items()})
        print("   flagged:", ", ".join(str(i.date()) for i in o.index[o["flagged"]]))


def worth() -> None:
    if part == "dev":
        p, end = pd.read_csv(folder / "purchases-dev.csv", parse_dates=["time"], dtype={"id": str}), SPLIT
    else:
        p = pd.concat([pd.read_csv(folder / f"purchases-{x}.csv", parse_dates=["time"], dtype={"id": str}) for x in ("fit", "held")])
        end = FIT_END
    late = p[(p["time"] >= end) & (p["time"] < end + pd.Timedelta(weeks=26))]
    early = p[p["time"] < end]
    flat, _ = value(early, end)
    print(f"without the season: {flat['purchases_next'].sum():,.0f} purchases expected")
    c, fit = value(early, end, season=True)
    got = late.groupby("id")["amount"].agg(["size", "sum"]).reindex(c.index).fillna(0.0)
    recent = early[early["time"] >= end - pd.Timedelta(weeks=26)].groupby("id")["amount"].agg(["size", "sum"]).reindex(c.index).fillna(0.0)
    spent = early.groupby("id")["amount"].sum().reindex(c.index)
    t = fit["totals"]
    print(
        f"{len(c)} customers; purchases expected {c['purchases_next'].sum():,.0f} ({t['purchases']['low']:,.0f} to {t['purchases']['high']:,.0f}), happened {got['size'].sum():,.0f}"
    )
    print(f"spend expected {c['value_next'].sum():,.0f} ({t['spend']['low']:,.0f} to {t['spend']['high']:,.0f}), happened {got['sum'].sum():,.0f}")
    print(
        f"average miss per customer: model {(c['purchases_next'] - got['size']).abs().mean():.3f}, same as the last 26 weeks {(recent['size'] - got['size']).abs().mean():.3f}"
    )
    n, total = len(c) // 10, got["sum"].sum()
    scores = {"model": c["value_next"], "all past spend": spent, "spend in the last 26 weeks": recent["sum"]}
    for k, v in scores.items():
        print(f"top tenth by {k} holds {got['sum'][v.nlargest(n).index].sum() / total:.3f} of later spend")
    rng, a = np.random.default_rng(31002), {k: v.to_numpy() for k, v in scores.items()}
    y, gain = got["sum"].to_numpy(), {k: [] for k in list(scores)[1:]}
    for _ in range(1000):
        i = rng.integers(0, len(c), len(c))
        share = {k: y[i][np.argsort(-v[i], kind="stable")[:n]].sum() / y[i].sum() for k, v in a.items()}
        for k in gain:
            gain[k].append(share["model"] - share[k])
    for k, v in gain.items():
        print(f"model minus {k}: 95% range {np.quantile(v, 0.025):+.3f} to {np.quantile(v, 0.975):+.3f}")


{"moved": moved, "anomalies": anomalies, "value": worth}[what]()
