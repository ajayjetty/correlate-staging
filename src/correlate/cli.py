"""The command line. Run `correlate --help`."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from . import __version__, audit, causal, example, packs, stats
from .config import StudyError, load_study
from .history import read_tables
from .panel import build_panel, usable_features
from .report import check_against_truth, render
from .run import run


def _folder(path: str | Path) -> Path:
    """Checked before any work, so a long run is never lost to a bad output folder."""
    p = Path(path)
    if p.exists() and not p.is_dir():
        raise StudyError(f"{p} is a file, not a folder. Give a folder to write into")
    return p


def _write(results: dict, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / "results.json").write_text(json.dumps(results, indent=2, default=str) + "\n", encoding="utf-8")
    (out / "report.html").write_text(render(results), encoding="utf-8")
    print(f"Report: {out / 'report.html'}")
    print(f"Numbers: {out / 'results.json'}")


def cmd_run(a) -> int:
    out = _folder(a.out)
    study = load_study(a.study)
    _write(run(study), out)
    return 0


def cmd_check(a) -> int:
    study = load_study(a.study)
    tables = read_tables(study)
    panel = build_panel(study, tables, packs.load(study.packs))
    rows = panel.rows
    stats.check_enough(rows)
    names = [f.name for f in usable_features(panel)]
    for q in study.causes:
        causal.check_question(q, names)
    print(f"Study: {study.name}")
    print(f"Entities: {len(tables.entities)}  Snapshot moments: {len(panel.moments)}  Dropped at the split: {panel.dropped_gap}")
    for part in ("train", "test"):
        d = rows[rows["part"] == part]
        print(
            f"{part:5s}: {len(d)} rows, {d['entity'].nunique()} entities, outcome rate {d['label'].mean():.2%}, "
            f"{d['at'].min().date()} to {d['at'].max().date()}"
        )
    print(f"Features ({len(panel.features)}): {', '.join(f.name for f in panel.features)}")
    print("The study file and data are usable.")
    return 0


def cmd_compare_cut(a) -> int:
    try:
        cut = pd.Timestamp(date.fromisoformat(a.cut))
    except ValueError as e:
        raise StudyError(f"--cut: '{a.cut}' is not a date in the form YYYY-MM-DD") from e
    result = audit.compare_cut(load_study(a.early), load_study(a.full), cut)
    bad = [r for r in result if not audit.clean([r])]
    for r in bad:
        print(
            f"{r['at'].date()}: counted {r['early']} early, {r['full']} full; only early {r['only_early']}, only full {r['only_full']}; "
            f"labels differ {r['labels_differ']}; features differ: {', '.join(r['features_differ']) or 'none'}"
        )
    if bad:
        print(f"{len(bad)} of {len(result)} past moments changed once later records were known. Results from this preparation use the future.")
        return 1
    print(f"No difference at {len(result)} past moments. This covers these two exports only; it does not prove the preparation clean.")
    return 0


def cmd_why_moved(a) -> int:
    from .drivers import PARTS, why_moved

    path = Path(a.sales)
    if not path.is_file():
        raise StudyError(f"file not found: {path}")
    sales = pd.read_csv(path, dtype={a.period: str, a.segment: str}, encoding="utf-8-sig")
    cols = {a.period: "period", a.segment: "segment", a.units: "units", a.amount: "amount"} | ({a.order: "order"} if a.order else {})
    missing = [c for c in cols if c not in sales.columns]
    if missing:
        raise StudyError(f"{path.name}: column(s) not found: {', '.join(missing)}. Columns are: {', '.join(sales.columns)}")
    sales = sales[list(cols)].rename(columns=cols)
    for c in ("units", "amount"):
        sales[c] = pd.to_numeric(sales[c], errors="coerce")
        if sales[c].isna().any():
            raise StudyError(f"{path.name}: {int(sales[c].isna().sum())} value(s) in the {c} column are not numbers")
    r = why_moved(sales, a.before, a.after, seed=a.seed)
    print(f"Change from {a.before} to {a.after}: {r['change']['value']:+,.2f}  ({r['sales']['before']} and {r['sales']['after']} rows)")
    for part in PARTS:
        x = r[part]
        note = "could be chance" if x["could_be_chance"] else "more than chance"
        print(f"  {part:13s} {x['value']:+14,.2f}   interval {x['low']:+,.2f} to {x['high']:+,.2f}   {note}")
    if not a.order:
        print("Each row was counted as a separate sale. If one order covers several rows, name its column with --order, or the intervals are too narrow.")
    print("These parts describe what was sold. They do not say why prices, volumes or mix changed.")
    if a.out:
        from .pages import why_moved_page

        out = _folder(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "why-moved.html").write_text(why_moved_page(r, a.before, a.after), encoding="utf-8")
        (out / "why-moved.json").write_text(json.dumps(r, indent=2) + "\n", encoding="utf-8")
        print(f"Report: {out / 'why-moved.html'}")
    return 0


def cmd_anomalies(a) -> int:
    from .anomaly import flag
    from .pages import anomaly_page

    path = Path(a.series)
    if not path.is_file():
        raise StudyError(f"file not found: {path}")
    d = pd.read_csv(path, encoding="utf-8-sig")
    if a.date not in d.columns:
        raise StudyError(f"{path.name}: column '{a.date}' not found. Columns are: {', '.join(d.columns)}")
    dates = pd.to_datetime(d[a.date], format="ISO8601", errors="coerce")
    if dates.isna().any():
        raise StudyError(f"{path.name}: {int(dates.isna().sum())} value(s) in '{a.date}' are not dates in the form YYYY-MM-DD")
    metrics = [c for c in d.columns if c != a.date]
    results = {}
    for m in metrics:
        v = pd.to_numeric(d[m], errors="coerce")
        if v.isna().any():
            raise StudyError(f"{path.name}: column '{m}' has {int(v.isna().sum())} value(s) that are not numbers")
        results[m] = flag(pd.Series(v.to_numpy(), index=pd.DatetimeIndex(dates)))
        hits = results[m][results[m]["flagged"]]
        print(
            f"{m}: {len(hits)} of {len(results[m])} judged days flagged"
            + ("".join(f"\n  {i.date()}  {r.value:,.2f} (usual {r.usual:,.2f}, expected {r.low:,.2f} to {r.high:,.2f})" for i, r in hits.iterrows()))
        )
    if a.out:
        out = _folder(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "anomalies.html").write_text(anomaly_page(results, path.name), encoding="utf-8")
        print(f"Report: {out / 'anomalies.html'}")
    return 0


def _csv(path_text: str, cols: list[str]) -> pd.DataFrame:
    path = Path(path_text)
    if not path.is_file():
        raise StudyError(f"file not found: {path}")
    d = pd.read_csv(path, encoding="utf-8-sig")
    missing = [c for c in cols if c not in d.columns]
    if missing:
        raise StudyError(f"{path.name}: column(s) not found: {', '.join(missing)}. Columns are: {', '.join(d.columns)}")
    return d


def _save_page(folder: str, name: str, html: str) -> None:
    out = _folder(folder)
    out.mkdir(parents=True, exist_ok=True)
    (out / name).write_text(html, encoding="utf-8")
    print(f"Report: {out / name}")


def _number(d: pd.DataFrame, col: str) -> pd.Series:
    v = pd.to_numeric(d[col], errors="coerce")
    if v.isna().any():
        raise StudyError(f"column '{col}' has {int(v.isna().sum())} value(s) that are not numbers")
    return v


def cmd_test_result(a) -> int:
    from .impact import ab

    d = _csv(a.data, [a.group, a.value])
    v, g = _number(d, a.value), d[a.group].astype(str)
    for name in (a.a, a.b):
        if name not in set(g):
            raise StudyError(f"group '{name}' not found in column '{a.group}'. Groups are: {', '.join(sorted(set(g)))}")
    r = ab(v[g == a.a], v[g == a.b])
    print(f"{a.b} minus {a.a}: {r['difference']:+.4f}, interval {r['low']:+.4f} to {r['high']:+.4f} ({r['a_n']} and {r['b_n']} units)")
    print("Could be chance." if r["low"] <= 0 <= r["high"] else "More than chance, if the groups were assigned at random.")
    if a.out:
        from .pages import test_result_page

        _save_page(a.out, "test-result.html", test_result_page(r, a.a, a.b))
    return 0


def cmd_promotion(a) -> int:
    from .impact import promotion

    d = _csv(a.data, [a.unit, a.period, a.treated, a.value])
    rows = pd.DataFrame({"unit": d[a.unit], "period": _number(d, a.period), "treated": _number(d, a.treated), "y": _number(d, a.value)})
    r = promotion(rows, float(a.start))
    pc = r["pre_check"]
    print(f"Effect from period {a.start}: {r['effect']:+.2%}, interval {r['low']:+.2%} to {r['high']:+.2%}")
    print(
        f"Before the start, a fake start halfway gave {pc['effect']:+.2%} ({pc['low']:+.2%} to {pc['high']:+.2%}): "
        + (
            "no sign the groups were already moving apart."
            if pc["passed"]
            else "THE GROUPS WERE ALREADY MOVING APART. The estimate above is not a fair comparison."
        )
    )
    print("This holds only if, without the promotion, both groups would have moved together.")
    if a.out:
        from .pages import promotion_page

        _save_page(a.out, "promotion.html", promotion_page(r, a.start))
    return 0


def cmd_value(a) -> int:
    from .value import value

    d = _csv(a.data, [a.id, a.time, a.amount])
    t = pd.to_datetime(d[a.time], format="ISO8601", errors="coerce", utc=True).dt.tz_convert(None)
    if t.isna().any():
        raise StudyError(f"column '{a.time}': {int(t.isna().sum())} value(s) are not dates in the form YYYY-MM-DD")
    end = pd.Timestamp(date.fromisoformat(a.end)) if a.end else t.max() + pd.Timedelta(days=1)
    c, fit = value(pd.DataFrame({"id": d[a.id].astype(str), "time": t, "amount": _number(d, a.amount)}), end, weeks=a.weeks, season=a.season)
    print(f"{len(c)} customers, purchases before {end.date()}. Next {a.weeks:g} weeks:")
    for seg, g in c.groupby("segment"):
        print(f"  {seg:13s} {len(g):6d} customers, expected value {g['value_next'].sum():,.2f}")
    t = fit["totals"]
    print(
        f"  Total purchases likely {t['purchases']['low']:,.0f} to {t['purchases']['high']:,.0f}; total spend {t['spend']['low']:,.2f} to {t['spend']['high']:,.2f}"
    )
    print("Use the ranking, not the totals: on a real shop the totals were 63% too high in one half-year and 2% too low in the next.")
    print("Expected values assume customers buy at a steady rate of their own and may quietly stop; check this fits your business.")
    if a.out:
        out = _folder(a.out)
        out.mkdir(parents=True, exist_ok=True)
        c.sort_values("value_next", ascending=False).to_csv(out / "customer-value.csv", index_label="id")
        print(f"Per customer: {out / 'customer-value.csv'}")
        from .pages import value_page

        _save_page(a.out, "customer-value.html", value_page(c, fit, end))
    return 0


def cmd_example(a) -> int:
    path = example.make(_folder(a.folder), customers=a.customers, seed=a.seed)
    print(f"Made-up data and study file written: {path}")
    print(f"Planted answers: {path.parent / 'truth.json'}")
    return 0


def cmd_demo(a) -> int:
    folder = _folder(a.out)
    path = example.make(folder / "data", customers=a.customers, seed=a.seed)
    print("Made-up subscription business written. Running the study. This takes under a minute on a laptop.")
    results = run(load_study(path))
    checks = check_against_truth(results, json.loads((path.parent / "truth.json").read_text()))
    results["checks_against_planted_answers"] = checks
    _write(results, folder)
    print("\nChecks against what was planted:")
    for c in checks:
        print(f"  {'PASS' if c['passed'] else 'FAIL'}  {c['check']}: {c['found']}")
    hard = [c for c in checks if c["kind"] != "covered"]
    failed = sum(not c["passed"] for c in hard)
    covered = [c for c in checks if c["kind"] == "covered"]
    print(f"\n{len(hard) - failed} of {len(hard)} found-or-placebo checks passed.")
    print(
        f"{sum(c['passed'] for c in covered)} of {len(covered)} intervals contain the planted value. "
        "Intervals miss sometimes: on made-up data they contained the planted value about 94 times in 100."
    )
    return 1 if failed else 0


def cmd_packs(a) -> int:
    found = packs.installed()
    if not found:
        print("No packs installed. Correlate works without them.")
    for name, ep in sorted(found.items()):
        print(f"{name}  ({ep.value})")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="correlate", description="Find what predicts an outcome in records over time, with honest statistics.")
    ap.add_argument("--version", action="version", version=f"correlate {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("demo", help="make the made-up example, run it, and check the planted answers come back")
    p.add_argument("--out", default="correlate-demo", help="folder to write into (default: correlate-demo)")
    p.add_argument("--customers", type=int, default=3000)
    p.add_argument("--seed", type=int, default=11)
    p.set_defaults(fn=cmd_demo)
    p = sub.add_parser("run", help="run a study file and write report.html and results.json")
    p.add_argument("study")
    p.add_argument("--out", default="correlate-out", help="folder to write into (default: correlate-out)")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("check", help="read a study file and its data, and show how it will be cut, without any statistics")
    p.add_argument("study")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("example", help="write the made-up example data and study file only")
    p.add_argument("folder")
    p.add_argument("--customers", type=int, default=3000)
    p.add_argument("--seed", type=int, default=11)
    p.set_defaults(fn=cmd_example)
    p = sub.add_parser("compare-cut", help="show whether the past changes once later records are known")
    p.add_argument("early", help="study file on records prepared only up to the cut date")
    p.add_argument("full", help="study file on all records, prepared the same way")
    p.add_argument("--cut", required=True, help="the early export's date, YYYY-MM-DD")
    p.set_defaults(fn=cmd_compare_cut)
    p = sub.add_parser("why-moved", help="split a change in revenue or cost into volume, mix, price and new or lost segments")
    p.add_argument("sales", help="CSV with one row per sale or cost line")
    p.add_argument("--before", required=True, help="the earlier period, as written in the period column")
    p.add_argument("--after", required=True, help="the later period")
    p.add_argument("--period", default="period", help="period column (default: period)")
    p.add_argument("--segment", default="segment", help="segment column, for example product (default: segment)")
    p.add_argument("--units", default="units", help="units column (default: units)")
    p.add_argument("--amount", default="amount", help="amount column, revenue or cost (default: amount)")
    p.add_argument("--order", help="order or invoice number column, if one order covers several rows")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--out", help="folder for a report page and a results file")
    p.set_defaults(fn=cmd_why_moved)
    p = sub.add_parser("anomalies", help="flag days that look wrong in daily series")
    p.add_argument("series", help="CSV: a date column and one column per daily series")
    p.add_argument("--date", default="date", help="date column (default: date)")
    p.add_argument("--out", help="folder for a report page")
    p.set_defaults(fn=cmd_anomalies)
    p = sub.add_parser("test-result", help="compare two groups of a randomised test")
    p.add_argument("data", help="CSV: one row per unit, with its group and its value (0/1 for a rate)")
    p.add_argument("--group", default="group")
    p.add_argument("--value", default="value")
    p.add_argument("--a", required=True, help="the control group's name")
    p.add_argument("--b", required=True, help="the changed group's name")
    p.add_argument("--out", help="folder for a report page")
    p.set_defaults(fn=cmd_test_result)
    p = sub.add_parser("promotion", help="estimate what a promotion added, against units without it")
    p.add_argument("data", help="CSV: one row per unit per period")
    p.add_argument("--unit", default="unit")
    p.add_argument("--period", default="period", help="a number per period, in order")
    p.add_argument("--treated", default="treated", help="1 for units that got the promotion, else 0")
    p.add_argument("--value", default="value", help="sales or another amount above zero")
    p.add_argument("--start", required=True, help="the first period of the promotion")
    p.add_argument("--out", help="folder for a report page")
    p.set_defaults(fn=cmd_promotion)
    p = sub.add_parser("value", help="who keeps buying and who is worth the most, from a list of purchases")
    p.add_argument("data", help="CSV: one row per purchase")
    p.add_argument("--id", default="id")
    p.add_argument("--time", default="time")
    p.add_argument("--amount", default="amount")
    p.add_argument("--end", help="last day of the fitting period, YYYY-MM-DD (default: the day after the last purchase)")
    p.add_argument("--weeks", type=float, default=26.0, help="weeks ahead (default 26)")
    p.add_argument(
        "--season", action="store_true", help="allow for busy and quiet months; needs a full year, and a business already running when the records begin"
    )
    p.add_argument("--out", help="folder for a report page and a per-customer file")
    p.set_defaults(fn=cmd_value)
    p = sub.add_parser("packs", help="list installed analysis packs")
    p.set_defaults(fn=cmd_packs)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except StudyError as e:
        print(f"correlate: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        # A folder that cannot be made or a file that cannot be written or read: say which and why, no trace.
        print(f"correlate: {e.strerror or e}: {e.filename or ''}".rstrip(": "), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
