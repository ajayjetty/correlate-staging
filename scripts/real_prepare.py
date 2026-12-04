"""Cut UCI Online Retail II into the parts committed in docs/V2-CRITERIA.md. Nothing is printed about held-out rows.

Usage: python -I scripts/real_prepare.py <retail_lines.csv> <output folder outside the repository>
"""

import sys
from pathlib import Path

import pandas as pd

DEV_END, VALUE_FIT_END = pd.Timestamp("2010-12-01"), pd.Timestamp("2011-06-10")

source, out = Path(sys.argv[1]), Path(sys.argv[2])
d = pd.read_csv(source, dtype={"Invoice": str, "StockCode": str, "Customer ID": str}, parse_dates=["InvoiceDate"])
# The two sheets overlap from 1 to 9 December 2010; the later sheet is used for those days.
d = d[~((d["sheet"] == "Year 2009-2010") & (d["InvoiceDate"] >= DEV_END))]
d = d[(d["Quantity"] > 0) & (d["Price"] > 0) & ~d["Invoice"].str.startswith("C")]
lines = pd.DataFrame(
    {
        "time": d["InvoiceDate"],
        "invoice": d["Invoice"],
        "customer": d["Customer ID"],
        "segment": d["StockCode"].str.upper(),
        "units": d["Quantity"],
        "amount": d["Quantity"] * d["Price"],
    }
).sort_values(["time", "invoice"], kind="stable")
out.mkdir(parents=True, exist_ok=True)
lines[lines["time"] < DEV_END].to_csv(out / "lines-dev.csv", index=False)
lines[lines["time"] >= DEV_END].to_csv(out / "lines-held.csv", index=False)

# Row 10: one purchase per customer per day.
b = lines.dropna(subset=["customer"])
b = b.assign(time=b["time"].dt.normalize()).groupby(["customer", "time"], as_index=False)["amount"].sum().rename(columns={"customer": "id"})
# 26 weeks after the development fit ends 1 June 2011, before the final judging window starts.
b[b["time"] < DEV_END + pd.Timedelta(weeks=26)].to_csv(out / "purchases-dev.csv", index=False)
b[b["time"] < VALUE_FIT_END].to_csv(out / "purchases-fit.csv", index=False)
b[b["time"] >= VALUE_FIT_END].to_csv(out / "purchases-held.csv", index=False)
print(f"{len(lines[lines['time'] < DEV_END]):,} lines may be looked at; the rest is set aside")
