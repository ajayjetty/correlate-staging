"""Row 3 on a second real data set: Open e-commerce 1.0 (amazon-purchases.csv), against the marks in docs/V2-CRITERIA.md.

Usage, from the repository root, with the download outside it:
    PYTHONPATH=src python scripts/real_score_amazon.py <amazon-purchases.csv>
(not `-I`: it ignores PYTHONPATH and would import an installed copy of correlate instead of this one).

Same test as the first real data set (`real_score.py ... moved`), on code frozen before the file is opened. Rows that
cannot be used are counted and printed, never dropped silently.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from correlate.drivers import PARTS, split, why_moved

# Column names as documented on the Dataverse record (doi:10.7910/DVN/YGLYDY), matched without regard to case.
DOCUMENTED = {
    "survey responseid": "user",
    "order date": "date",
    "purchase price per unit": "price",
    "quantity": "units",
    "category": "segment",
}
MIN_DAYS = 28  # a month is scored only when it has orders on at least this many days


def load(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
    by_lower = {c.strip().lower(): c for c in raw.columns}
    missing = [c for c in DOCUMENTED if c not in by_lower]
    if missing:
        raise SystemExit(f"columns not found: {', '.join(missing)}. Columns are: {', '.join(raw.columns)}")
    d = pd.DataFrame({new: raw[by_lower[old]] for old, new in DOCUMENTED.items()})
    n = len(d)
    d["date"] = pd.to_datetime(d["date"], errors="coerce")
    d["price"] = pd.to_numeric(d["price"].str.replace(r"[$,]", "", regex=True), errors="coerce")
    d["units"] = pd.to_numeric(d["units"], errors="coerce")
    d["segment"] = d["segment"].fillna("(no category)")
    bad = {
        "date not readable": int(d["date"].isna().sum()),
        "price not readable": int(d["price"].isna().sum()),
        "quantity not readable": int(d["units"].isna().sum()),
        "user blank": int(d["user"].isna().sum()),
    }
    d = d.dropna(subset=["date", "price", "units", "user"])
    bad["quantity zero or less"] = int((d["units"] <= 0).sum())
    bad["price below zero"] = int((d["price"] < 0).sum())
    d = d[(d["units"] > 0) & (d["price"] >= 0)]
    print(f"{n:,} rows read; {len(d):,} used; set aside: {bad}")
    # The file has no order number: one person's rows on one day are taken as one order.
    return d.assign(
        amount=d["price"] * d["units"],
        order=d["user"] + "|" + d["date"].dt.strftime("%Y-%m-%d"),
        month=d["date"].dt.strftime("%Y-%m"),
    )


def main() -> None:
    d = load(Path(sys.argv[1]))
    days = d.groupby("month")["date"].nunique()
    months = sorted(days.index[days >= MIN_DAYS])
    print(f"months scored: {len(months)} ({months[0]} to {months[-1]}); not scored: {sorted(days.index[days < MIN_DAYS])}")
    rng = np.random.default_rng(41001)
    cols = ["period", "segment", "units", "amount", "order"]
    same, planted, seen, n = dict.fromkeys((*PARTS, "change"), 0), 0, 0, 0
    for month in months:
        m = d[d["month"] == month]
        table = m.groupby("segment")[["units", "amount"]].sum() / 2
        truth = split(table, table.assign(amount=table["amount"] * 1.1))["price"]
        for _ in range(4):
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
    mark = int(np.ceil(0.9 * n))
    ok = min(same.values()) >= mark and planted >= mark
    print(f"mark: at least {mark} of {n} on every line above. {'PASSED' if ok else 'FAILED'}")


main()
