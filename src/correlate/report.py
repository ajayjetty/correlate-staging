"""The report: one HTML file with no scripts and no outside files, readable offline and safe to email.

Words are chosen to match what was shown. "Moves with" and "link" for association. "Cause" appears only under a
cause question, next to its assumptions and its tests.
"""

from __future__ import annotations

from html import escape

import numpy as np

from . import charts

CSS = """
:root{--bg:#fbfaf7;--card:#ffffff;--ink:#1d1f23;--muted:#5b6170;--grid:#c9ccd3;--line:#e4e5e9;--series-a:#2f6db5;--series-b:#c4622d;
--good:#1f7a4d;--warn:#a15c00;--bad:#b3261e}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#15171b;--card:#1d2026;--ink:#eceef2;--muted:#a3a9b6;--grid:#4a4f5a;
--line:#2c3039;--series-a:#7fb0ef;--series-b:#f0a070;--good:#6fd3a0;--warn:#f0b860;--bad:#ff8a80}}
:root[data-theme="dark"]{--bg:#15171b;--card:#1d2026;--ink:#eceef2;--muted:#a3a9b6;--grid:#4a4f5a;--line:#2c3039;--series-a:#7fb0ef;
--series-b:#f0a070;--good:#6fd3a0;--warn:#f0b860;--bad:#ff8a80}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:880px;margin:0 auto;padding:32px 16px 64px}h1{font-size:26px;margin:0 0 4px}h2{font-size:19px;margin:40px 0 8px}
h3{font-size:16px;margin:24px 0 6px}.muted{color:var(--muted)}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin:12px 0}
.note{border-left:4px solid var(--warn);padding:8px 12px;background:var(--card)}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--muted);font-weight:600}
.tbl{overflow-x:auto}.good{color:var(--good);font-weight:600}.bad{color:var(--bad);font-weight:600}.warn{color:var(--warn);font-weight:600}
figure{margin:16px 0;overflow-x:auto}figure svg{width:100%;min-width:420px;height:auto;max-width:720px;display:block}figcaption{color:var(--muted);font-size:13px;margin-top:4px}
code{font-size:13px}ul{padding-left:20px}
"""


def _or(x: float) -> str:
    return f"{x:.2f}"


def _pct(x: float) -> str:
    return f"{x * 100:.1f}%"


def _verdict_class(v: str) -> str:
    return {
        "held up in the later period": "good",
        "seen in training only": "warn",
        "effect found, survived the tests": "good",
        "no effect found": "",
        "not tested for cause": "bad",
    }.get(v, "")


def _feature_meaning(results: dict) -> dict[str, str]:
    return {f["name"]: f["meaning"] for f in results["features"]}


def summary_lines(r: dict) -> list[str]:
    out = []
    held = [a for a in r["associations"] if a["verdict"] == "held up in the later period"]
    for a in held:
        t = a["train"]
        word = "more" if t["odds_ratio_per_sd"] > 1 else "less"
        if a["yes_no"]:
            subject, unit = f"Having {a['feature']}", "those without it"
        else:
            subject, unit = f"Higher {a['feature']}", "per typical difference (one standard deviation)"
        out.append(
            f'{subject} moves with {word} chance of "{r["outcome"]}": odds {_or(t["odds_ratio_per_sd"])} times '
            f"{unit} ({_or(t['low'])} to {_or(t['high'])}). Seen in the earlier period and again in the later one. A link, not a cause."
        )
    if not held:
        out.append("No feature had a link that showed up in the earlier period and held up in the later one.")
    p = r["prediction"]
    out.append(
        f"Scored on the later period it never saw, the model ranks a random case that had the outcome above one that did not "
        f"{_pct(p['auc'])} of the time (interval {_pct(p['auc_low'])} to {_pct(p['auc_high'])}; 50% is a coin toss)."
    )
    for c in r["causes"]:
        if c["verdict"] == "effect found, survived the tests":
            out.append(
                f"Cause question on {c['treatment']}: an effect was found and survived the refutation tests, if the stated assumptions hold. "
                f"Odds {_or(c['odds_ratio'])} times ({_or(c['or_low'])} to {_or(c['or_high'])})."
            )
        elif c["verdict"] == "no effect found":
            out.append(f"Cause question on {c['treatment']}: no effect found; the interval includes no effect.")
        else:
            out.append(f"Cause question on {c['treatment']}: not tested for cause ({'; '.join(c['reasons'])}). Read it as a link only.")
    return out


# What each separate tool did on real data, as measured. Details: the end of docs/V2-CRITERIA.md.
REAL_DATA = [
    (
        "Why did the number move",
        "why-moved",
        "passed",
        "On a year of real shop sales, its ranges were right about 92 to 95 times in 100 when nothing had changed.",
    ),
    (
        "Days that look wrong",
        "anomalies",
        "failed",
        "Caught every empty day, but did little better than comparing with the same day last week, and missed one of two known giant orders.",
    ),
    ("Test result", "test-result", "passed", "On one real randomised trial (health insurance, not retail)."),
    ("Promotion", "promotion", "not tested", "No real promotion with a comparison group has been available."),
    ("Customer value", "value", "failed", "Ranked customers slightly better than past spend did. Its forecast of purchases was not reliable."),
]


def _ratio(d: dict) -> str:
    return f"not done: {escape(d['not_done'])}" if "not_done" in d else f"{_or(d['ratio'])} ({_or(d['low'])} to {_or(d['high'])})"


def _clear(d: dict) -> bool:
    return "not_done" not in d and (d["low"] > 1 or d["high"] < 1)


def _further(r: dict) -> list[str]:
    """How long until the outcome, what comes with sooner or later, and rising or falling activity. Links, not causes."""
    m, h = r["more"], []
    x = m["how_long"]
    h.append("<h2>How long until the outcome</h2>")
    if "not_done" in x:
        h.append(f"<p>Not done: {escape(x['not_done'])}.</p>")
    else:
        half = f"Half had the outcome by day {x['half_by_day']:.0f}." if x["half_by_day"] else "Fewer than half had the outcome in the time covered."
        left_out = f" {x['left_out']} were left out: they started before the records begin or after they end." if x["left_out"] else ""
        h.append(f"<p>{half} Based on {x['entities']} entities followed from their own start.{left_out}</p>")
        h.append(
            charts.share_over_time(
                x["curve"],
                "Share still without the outcome",
                "days since the start",
                "share without the outcome",
                "The line falls each time the outcome happens. The band is the 95% interval. Entities not yet followed for that long count only up to the day the records end.",
            )
        )
    x = m["sooner_or_later"]
    h.append("<h2>What comes with a sooner outcome</h2>")
    if "not_done" in x:
        h.append(f"<p>Not done: {escape(x['not_done'])}.</p>")
    else:
        h.append(
            "<p>Earlier period only. Above 1 means the outcome tends to come sooner, with the other features and the time since the start held fixed. These are links.</p>"
            "<div class='tbl'><table><tr><th>Feature</th><th>Ratio (yes against no, or per standard deviation)</th><th>Reading</th></tr>"
            + "".join(
                f"<tr><td><code>{escape(n)}</code></td><td>{_ratio(d)}</td><td>{('sooner' if d['ratio'] > 1 else 'later') if _clear(d) else 'no clear link'}</td></tr>"
                for n, d in x.items()
            )
            + "</table></div>"
        )
    x = m["activity"]
    h.append("<h2>Rising or falling activity</h2>")
    if "not_done" in x:
        h.append(f"<p>Not done: {escape(x['not_done'])}.</p>")
    else:
        h.append(
            f"<p>For each kind of event: the odds of the outcome when activity is rising, comparing the later half of the {r['setup']['lookback_days']} days with the earlier half. "
            "Above 1: rising activity comes with more of the outcome. These are links.</p>"
            "<div class='tbl'><table><tr><th>Event</th><th>Earlier period</th><th>Later period</th><th>Reading</th></tr>"
        )
        for k, d in x.items():
            if "not_done" in d:
                h.append(f"<tr><td><code>{escape(k)}</code></td><td colspan='3'>Not done: {escape(d['not_done'])}.</td></tr>")
                continue
            a, b = d["train"], d["test"]
            both = _clear(a) and _clear(b) and (a["ratio"] > 1) == (b["ratio"] > 1)
            word = "seen in both periods" if both else ("earlier period only" if _clear(a) else "no clear link")
            h.append(f"<tr><td><code>{escape(k)}</code></td><td>{_ratio(a)}</td><td>{_ratio(b)}</td><td>{word}</td></tr>")
        h.append("</table></div><p class='muted'>One kind at a time, with no adjustment for testing several: one in twenty can look clear by chance.</p>")
    return h


def _further_cause(x: dict) -> str:
    d, a = x["doubly_robust"], x["amounts"]
    out = "<ul><li>Third estimate (right if either the outcome model or the treatment model is right): "
    if "not_done" in d:
        out += f"not done, {escape(d['not_done'])}.</li>"
    else:
        out += f"{d['risk_difference'] * 100:+.2f} points ({d['low'] * 100:+.2f} to {d['high'] * 100:+.2f}).</li>"
    if "not_done" in a:
        return out + f"<li>Does more do more? Not done: {escape(a['not_done'])}.</li></ul>"
    return (
        out
        + "<li>Does more do more? Adjusted odds against the lowest amount:</li></ul><div class='tbl'><table><tr><th>Amount in the window</th><th>Rows</th><th>Odds ratio</th></tr>"
        + "".join(f"<tr><td>{escape(v['amount'])}</td><td>{v['rows']}</td><td>{_ratio(v)}</td></tr>" for v in a["levels"])
        + "</table></div>"
    )


def render(r: dict) -> str:
    meaning = _feature_meaning(r)
    s, c = r["setup"], r["counts"]
    h = [
        f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>Correlate report</title><style>{CSS}</style></head><body><main>"
    ]
    h.append(f"<h1>{escape(r['study'])}</h1><p class='muted'>Outcome: <b>{escape(r['outcome'])}</b>. Made by Correlate {escape(r['correlate_version'])}.</p>")
    h.append(
        "<p class='note'>Everything in this report is a link (things that move together) unless it sits under <b>Cause questions</b> "
        "with the verdict <b>effect found, survived the tests</b>. Even then it holds only if the assumptions written there are true.</p>"
    )
    h.append("<h2>Records to check first</h2>")
    if r["records_to_check"]:
        h.append(
            "<p>Nothing was changed or removed. Each of these may be fine, but look before relying on the results.</p>"
            "<div class='tbl'><table><tr><th>Count</th><th>Found</th><th>Why it matters</th></tr>"
            + "".join(f"<tr><td>{x['count']:,}</td><td>{escape(x['found'])}</td><td>{escape(x['why'])}</td></tr>" for x in r["records_to_check"])
            + "</table></div>"
        )
    else:
        h.append("<p>No repeats, gaps or odd dates were found. This does not prove the records are right.</p>")
    h.append("<h2>In short</h2><ul>" + "".join(f"<li>{escape(x)}</li>" for x in summary_lines(r)) + "</ul>")

    h.append(
        "<h2>How the records were cut</h2><div class='card'><p>At each snapshot moment, every entity with at least "
        f"{s['lookback_days']} days of history{'' if s['outcome_repeats'] else ' that had not already had the outcome'} becomes one row. "
        f"Its features use only records from the {s['lookback_days']} days before the moment. Its label says whether the outcome happened in the "
        f"{s['horizon_days']} days after. Snapshots every {s['snapshot_every_days']} days.</p>"
        f"<p>The earlier period trains; the later period tests. {s['snapshots_dropped_at_the_split']} snapshot(s) just before "
        f"{escape(s['test_from'])} were left out, because their {s['horizon_days']}-day outcome window would reach into the test period.</p>"
        "<div class='tbl'><table><tr><th>Period</th><th>Snapshots</th><th>From</th><th>To</th><th>Entities</th><th>Rows</th><th>Outcome rate</th></tr>"
    )
    for p, name in (("train", "earlier (training)"), ("test", "later (test)")):
        x = c[p]
        h.append(
            f"<tr><td>{name}</td><td>{x['snapshots']}</td><td>{x['first']}</td><td>{x['last']}</td><td>{x['entities']}</td><td>{x['rows']}</td><td>{_pct(x['outcome_rate'])}</td></tr>"
        )
    h.append(
        "</table></div><p class='muted'>One entity appears at many moments, so rows are not independent. Every interval in this report allows for that (standard errors clustered by entity).</p></div>"
    )

    rows = [
        {
            "label": a["feature"],
            "train": (a["train"]["odds_ratio_per_sd"], a["train"]["low"], a["train"]["high"]) if a["train"] else None,
            "test": (a["test"]["odds_ratio_per_sd"], a["test"]["low"], a["test"]["high"]) if a["test"] else None,
        }
        for a in r["associations"]
    ]
    h.append(
        charts.rate_over_time(
            r["rate_over_time"],
            "Outcome rate at each snapshot",
            "share with the outcome",
            "Each dot is the share of entities at that snapshot that had the outcome in the window after it. A change over time may come from who is counted, not only from what happened.",
        )
    )
    h.append("<h2>What moves with the outcome</h2>")
    h.append(
        charts.forest(
            rows,
            f'Odds of "{r["outcome"]}", by feature',
            "odds ratio: yes against no, or per one standard deviation for a number (1 = no link; log scale)",
            "Each feature on its own. For a yes/no feature (such as a category level) the ratio compares yes with no; for a number it is per one standard deviation. Dots are estimates, lines are intervals. Blue is the earlier period, orange the later one. "
            "A link that is real should show on the same side of 1 in both. These are links, not causes.",
        )
    )
    h.append(
        "<div class='tbl'><table><tr><th>Feature</th><th>What it is</th><th>Odds ratio, earlier</th><th>Odds ratio, later</th>"
        "<th>False discovery adjusted p, earlier</th><th>With all others held fixed</th><th>With the calendar month held fixed</th><th>Verdict</th></tr>"
    )
    month = r["more"]["month_fixed"]
    for a in r["associations"]:
        t, te, ad = a["train"], a["test"], a["adjusted"]

        def fmt(d):
            return f"{_or(d['odds_ratio_per_sd'])} ({_or(d['low'])} to {_or(d['high'])})" if d else "not varying"

        h.append(
            f"<tr><td><code>{escape(a['feature'])}</code></td><td>{escape(meaning.get(a['feature'], ''))}</td><td>{fmt(t)}</td><td>{fmt(te)}</td>"
            f"<td>{a['q_train']:.3g}</td><td>{fmt(ad)}</td><td>{_ratio(month if 'not_done' in month else month[a['feature']])}</td><td class='{_verdict_class(a['verdict'])}'>{escape(a['verdict'])}</td></tr>"
        )
    h.append(
        "</table></div><p class='muted'>Many features are tested at once, so p-values are adjusted for that (Benjamini-Hochberg). "
        "<b>Held up in the later period</b>: adjusted p below 0.05 in the earlier period, and p below 0.05 with the same direction in the later one. "
        "<b>Seen in training only</b>: did not repeat, treat as unproven.</p>"
    )
    unusable = [f["name"] for f in r["features"] if not f["usable"]]
    if unusable:
        h.append(f"<p class='muted'>Left out because they never vary in the earlier period: {escape(', '.join(unusable))}.</p>")

    h += _further(r)

    p = r["prediction"]
    h.append(
        "<h2>How well the later period can be predicted</h2><div class='card'>"
        f"<p>A model with every feature was fitted on the earlier period only, then scored on {p['test_rows']} later rows it never saw.</p><ul>"
        f"<li>Ranking (area under the curve): <b>{_pct(p['auc'])}</b>, interval {_pct(p['auc_low'])} to {_pct(p['auc_high'])}. 50% is a coin toss.</li>"
        f"<li>Outcome rate: {_pct(p['train_rate'])} earlier, {_pct(p['test_rate'])} later.</li>"
        f"<li>Average squared error of the predicted chance: {p['brier']:.4f}, against {p['brier_base_rate']:.4f} for guessing the earlier rate for everyone. Lower is better.</li></ul>"
    )
    if p["suspicious_features"]:
        h.append(
            f"<p class='bad'>Too good to be true: {escape(', '.join(p['suspicious_features']))} alone separates the outcome almost perfectly. "
            "Check it is known before the snapshot and is not a record of the outcome itself.</p>"
        )
    h.append("</div>")
    h.append(
        charts.scatter_line(
            p["roc"],
            1.0,
            "Cases caught against false alarms, later period",
            "share of non-outcome rows flagged (false alarms)",
            "share of outcome rows flagged (caught)",
            "Each point is one cut-off on the predicted chance. The dashed line is a coin toss. Further above it is better.",
            connect=True,
        )
    )
    cal = p["calibration"]
    m = max(max(x["predicted"] for x in cal), max(x["observed"] for x in cal)) * 1.1
    h.append(
        charts.scatter_line(
            [(x["predicted"], x["observed"]) for x in cal],
            m,
            "Predicted chance against what happened, later period",
            "predicted chance (average within a tenth of rows)",
            "share that had the outcome",
            "Rows are split into ten groups by predicted chance. On the dashed line, predictions match what happened.",
            connect=False,
        )
    )

    h.append("<h2>Cause questions</h2>")
    if not r["causes"]:
        h.append("<p>None were asked. To ask one, name a treatment, the confounders and the assumptions in the study file.</p>")
    for q in r["causes"]:
        h.append(
            f"<div class='card'><h3>Did <code>{escape(q['treatment'])}</code> change \"{escape(r['outcome'])}\"?</h3>"
            f"<p>Verdict: <span class='{_verdict_class(q['verdict'])}'>{escape(q['verdict'])}</span>"
            + (f" ({escape('; '.join(q['reasons']))})" if q["reasons"] else "")
            + "</p>"
            "<p><b>This holds only if these assumptions are true</b> (written by whoever set up the study):</p><ul>"
            + "".join(f"<li>{escape(a)}</li>" for a in q["assumptions"])
            + "</ul>"
            f"<p>Adjusted for: {escape(', '.join(q['confounders']) or 'nothing')}. Treated means <code>{escape(q['treatment'])}</code> above zero in the lookback window: the estimate compares any of it against none. Treated rows: {q['treated_rows']} of {q['rows']}.</p><ul>"
            f"<li>Adjusted odds ratio: <b>{_or(q['odds_ratio'])}</b> (interval {_or(q['or_low'])} to {_or(q['or_high'])}).</li>"
            f"<li>Change in the chance of the outcome, averaged over everyone: {q['risk_difference'] * 100:+.2f} points "
            f"(by weighting instead: {q['risk_difference_ipw'] * 100:+.2f}).</li>"
            f"<li>Unrecorded confounder: to explain the estimate away, one would need a risk ratio of about {q['e_value']:.2f} with both the treatment and the outcome (for the interval's nearer end, {q['e_value_interval']:.2f}; 1 means none is needed). Approximate.</li>"
            f"<li>Plain comparison with no adjustment: {q['naive_risk_difference'] * 100:+.2f} points. If this differs from the adjusted figure, "
            "the confounders matter.</li></ul>"
            + _further_cause(r["more"]["causes"][q["treatment"]])
            + "<div class='tbl'><table><tr><th>Refutation test</th><th>What it does</th><th>Result</th><th>Passed</th></tr>"
        )
        for t in q["tests"]:
            h.append(
                f"<tr><td>{escape(t['name'])}</td><td>{escape(t['what'])}</td><td>{escape(t['result'])}</td>"
                f"<td class='{'good' if t['passed'] else 'bad'}'>{'yes' if t['passed'] else 'no'}</td></tr>"
            )
        h.append("</table></div>")
        bars = [("adjusted estimate", q["log_odds"], q["low"], q["high"])] + [(f"{t['name']} (average of runs)", t["estimate"], None, None) for t in q["tests"]]
        bars += [(f"without adjusting for {k}", v, None, None) for k, v in q["leave_one_confounder_out"].items()]
        h.append(
            charts.estimates(
                bars,
                f"Effect of {q['treatment']} on the log-odds of the outcome",
                "change in log-odds (0 = no effect)",
                "The top row is the estimate with its interval. Below it, the average of each test's runs: the placebo should sit near 0, the other two near the estimate. Pass or fail is judged run by run, in the table above. "
                "The last rows show how much the estimate leans on each confounder.",
            )
        )
        ov = q["overlap"]
        h.append(
            f"<p class='muted'>Overlap: {_pct(ov['share_outside_1_to_99_percent'])} of rows had a treatment chance below 1% or above 99% "
            f"({'fine' if ov['ok'] else 'too many to compare fairly'}).</p></div>"
        )

    h.append(
        "<h2>Limits</h2><ul>"
        "<li>Intervals are estimate plus or minus 1.96 standard errors. On made-up data with known answers they contained the answer about 94 times in 100 when a trait nobody recorded also drove the outcome, and about 95 when nothing was hidden. Treat them as slightly too narrow.</li>"
        "<li>A link found here can come from a cause nobody recorded. Only the cause questions try to rule that out, and only for the confounders named.</li>"
        "<li>Refutation tests can catch some mistakes. Passing them does not prove a cause.</li>"
        "<li>The later period tests whether a pattern repeats in time. It does not test whether it will hold after a change in the business.</li>"
        "<li>Features are counts and totals over a fixed window. Patterns that need finer timing are not looked for.</li></ul>"
    )
    h.append(
        "<h2>Other Correlate tools, and how they did on real data</h2><p>They are run separately and are not part of this report. Pass marks were written before each was scored.</p>"
        "<div class='tbl'><table><tr><th>Tool</th><th>Command</th><th>On real data</th><th>What was measured</th></tr>"
        + "".join(
            f"<tr><td>{escape(n)}</td><td><code>correlate {escape(cmd)}</code></td><td class='{ {'passed': 'good', 'failed': 'bad'}.get(v, 'warn') }'>{v}</td><td>{escape(t)}</td></tr>"
            for n, cmd, v, t in REAL_DATA
        )
        + "</table></div></main></body></html>"
    )
    return "".join(h)


def check_against_truth(r: dict, truth: dict) -> list[dict]:
    """For made-up data only: did each planted effect come back, and did each placebo stay away.

    kind "found": a planted effect is found when its adjusted estimate points the right way and its interval
    excludes zero. kind "covered": the interval contains the planted value; it misses sometimes, so it is measured over many seeds (scripts/seed_sweep.py), not expected every time.
    kind "placebo": nothing was planted, so it must not be reported as a link that held up in the later period.
    """
    out = []
    by = {a["feature"]: a for a in r["associations"]}

    def add(kind, check, found, passed):
        out.append({"kind": kind, "check": check, "found": found, "passed": bool(passed)})

    for name, planted in truth["associations"].items():
        a = by[name]["adjusted"]
        est = f"{a['log_odds_per_unit']:+.3f} ({a['low_per_unit']:+.3f} to {a['high_per_unit']:+.3f})"
        right_way = (a["low_per_unit"] > 0) if planted > 0 else (a["high_per_unit"] < 0)
        add("found", f"{name}: planted {planted:+.2f}, found in the right direction", est, right_way)
        add("covered", f"{name}: interval contains {planted:+.2f}", est, a["low_per_unit"] <= planted <= a["high_per_unit"])
    placebos = [*truth["placebos"], *[n for n in by if n.startswith("region=")]]
    for name in dict.fromkeys(placebos):
        if name in by:
            add("placebo", f"{name}: placebo, must not hold up", by[name]["verdict"], by[name]["verdict"] != "held up in the later period")
    for name, direction in truth["proxy_of_hidden_trait"].items():
        a = by[name]
        want = "lower" if direction == "negative" else "higher"
        add(
            "found",
            f"{name}: moves with a hidden trait, expected {want}",
            f"{a['direction']}, {a['verdict']}",
            a["verdict"] == "held up in the later period" and a["direction"] == want,
        )
    causes = {c["treatment"]: c for c in r["causes"]}
    for name, planted in truth["causes"].items():
        c = causes[name]
        est = f"{c['log_odds']:+.3f} ({c['low']:+.3f} to {c['high']:+.3f}), {c['verdict']}"
        if planted == 0:
            add("placebo", f"cause {name}: placebo, no effect planted", est, c["verdict"] != "effect found, survived the tests")
        else:
            add(
                "found",
                f"cause {name}: planted {planted:+.2f}, effect found",
                est,
                c["verdict"] == "effect found, survived the tests" and np.sign(c["log_odds"]) == np.sign(planted),
            )
            add("covered", f"cause {name}: interval contains {planted:+.2f}", est, c["low"] <= planted <= c["high"])
    return out
