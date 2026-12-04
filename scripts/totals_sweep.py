"""Row 10's range for the totals against docs/V2-CRITERIA.md, on seeds no other run used."""

from value_sweep import END, HORIZON, make

from correlate.value import value


def main():
    held = {"purchases": 0, "spend": 0}
    for seed in range(21301, 21401):
        d = make(seed)
        t = value(d, END)[1]["totals"]
        later = d[(d["time"] >= END) & (d["time"] < HORIZON) & d["id"].isin(d.loc[d["time"] < END, "id"])]
        for k, v in (("purchases", len(later)), ("spend", later["amount"].sum())):
            held[k] += t[k]["low"] <= v <= t[k]["high"]
    print("range holds what happened, of 100:", held)
    print("PASS" if all(88 <= v <= 99 for v in held.values()) else "FAIL")


if __name__ == "__main__":
    main()
