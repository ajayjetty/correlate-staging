"""Row 7: why three real-sales marks failed, measured on the practice year only (before 2010-12-01).

Usage: python scripts/anomaly_diagnosis.py <folder from real_prepare.py>
Reads lines-dev.csv only. The held-out year is spent and is not opened here.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from correlate.anomaly import flag

d = pd.read_csv(Path(sys.argv[1]) / "lines-dev.csv", parse_dates=["time"], dtype={"invoice": str})
g = d.groupby(d["time"].dt.normalize())
s = pd.DataFrame({"revenue": g["amount"].sum(), "units": g["units"].sum(), "orders": g["invoice"].nunique()}).asfreq("D").fillna(0.0)

for name in s:
    f = flag(s[name])
    o = f[f["value"] > 0]
    ratio = np.log(o["value"] / o["usual"])
    print(f"\n== {name}: {len(o)} judged open days")
    print(
        "  band: a day must be at least x times usual to be flagged high, median",
        f"{np.median(o['high'] / o['usual']):.2f}",
        "; at most x times usual to be flagged low, median",
        f"{np.median(o['low'] / o['usual']):.3f}",
    )
    print("  times usual by month (median of value / usual; 1.00 = on the usual):")
    by_m = np.exp(ratio.groupby(o.index.to_period("M")).median())
    print("   ", ", ".join(f"{p}: {v:.2f}" for p, v in by_m.items()))
    print("  times usual by weekday:", ", ".join(f"{w}: {v:.2f}" for w, v in np.exp(ratio.groupby(o.index.dayofweek).median()).items()))
    wd = s.index.dayofweek
    usually_open = (s["orders"].groupby(wd).median() > 0).reindex(wd).to_numpy()
    empty = s.index[(s["orders"] == 0) & usually_open]
    near = np.array([((empty >= day - pd.Timedelta(days=62)) & (empty < day)).any() for day in o.index])
    w = o["high"] / o["usual"]
    print(
        f"  band high/usual median: empty open day in the last 9 weeks {np.median(w[near]):.2f} ({near.sum()} days),"
        f" none {np.median(w[~near]):.2f} ({(~near).sum()} days)"
    )
    above = (ratio > 0).mean()
    print(f"  days above their usual: {above:.0%}")
    for label, times in (("tripled", 3.0), ("a third", 1 / 3)):
        v = o["value"] * times
        caught = (v < o["low"]) | (v > o["high"])
        print(f"  {label}: caught {caught.mean():.0%}; Sep to Nov {caught[o.index.month >= 9].mean():.0%}; Feb to Aug {caught[o.index.month < 9].mean():.0%}")
    # A giant order like the reversed one of 18 January 2011, added to each practice day in turn.
    if name == "units":
        for size in (20000, 40000, 80995):
            hit = 0
            for day in o.index:
                t = s[name].copy()
                t[day] += size
                hit += bool(flag(t)["flagged"].loc[day])
            print(f"  one extra order of {size:,} units added to a day: flagged on {hit} of {len(o)} days ({hit / len(o):.0%})")
        big = d.groupby("invoice").agg(time=("time", "first"), units=("units", "sum")).nlargest(5, "units")
        print("  largest single orders in the practice year:")
        for inv, r in big.iterrows():
            day = r["time"].normalize()
            row = f.loc[day] if day in f.index else None
            state = (
                "not judged (first 8 weeks)"
                if row is None
                else f"day {row['value']:,.0f} vs usual {row['usual']:,.0f}, flag above {row['high']:,.0f}: {'flagged' if row['flagged'] else 'not flagged'}"
            )
            print(f"   {day.date()} order {inv}: {r['units']:,.0f} units; {state}")
