"""docs/V2-CRITERIA.md, finished analyses in the main report: seeds 33001 to 33020."""

import json
import tempfile

from correlate import example
from correlate.config import load_study
from correlate.run import run

N = 20
done, robust = 0, 0
sooner = dict.fromkeys(("support_ticket_count", "late_invoices", "plan=basic"), 0)
placebo = dict.fromkeys(("newsletter_open_count", "webinar_invite_count", "seats", "invoiced_amount"), 0)
trend = dict.fromkeys(("newsletter_open", "webinar_invite"), 0)
month = dict.fromkeys(("support_ticket_count", "late_invoices"), 0)


def clear(d: dict) -> bool:
    return d["low"] > 1 or d["high"] < 1


for seed in range(33001, 33001 + N):
    with tempfile.TemporaryDirectory() as tmp:
        r = run(load_study(example.make(tmp, seed=seed)))
    m = r["more"]
    if "not_done" in json.dumps(m):
        print(seed, "not done:", [k for k, v in m.items() if "not_done" in json.dumps(v)], flush=True)
        continue
    done += 1
    for k in sooner:
        sooner[k] += m["sooner_or_later"][k]["low"] > 1
    for k in placebo:
        placebo[k] += clear(m["sooner_or_later"][k])
    for k in trend:
        trend[k] += clear(m["activity"][k]["train"])
    for k in month:
        month[k] += clear(m["month_fixed"][k])
    c = next(x for x in r["causes"] if x["treatment"] == "discount_offer_count")
    robust += abs(m["causes"]["discount_offer_count"]["doubly_robust"]["risk_difference"] - c["risk_difference"]) <= 0.005
print(f"done {done} of {N}; sooner {sooner}; placebos clear {placebo}; trends clear {trend}; month fixed {month}; third estimate agrees {robust}")
ok = done == N and min(*sooner.values(), *month.values(), robust) >= 19 and max(*placebo.values(), *trend.values()) <= 3
print("PASS" if ok else "FAIL")
