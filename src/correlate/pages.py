"""Small one-file report pages for the extra analyses. Same rules as the main report: no scripts, every chart
titled, labelled and captioned, words that match what was shown."""

from __future__ import annotations

from html import escape

from . import __version__, charts
from .report import CSS


def page(title: str, intro: str, body: list[str], limits: list[str]) -> str:
    h = [
        "<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
        f"<title>{escape(title)}</title><style>{CSS}</style></head><body><main>",
        f"<h1>{escape(title)}</h1><p class='muted'>Made by Correlate {escape(__version__)}.</p><p class='note'>{escape(intro)}</p>",
        *body,
        "<h2>Limits</h2><ul>" + "".join(f"<li>{escape(x)}</li>" for x in limits) + "</ul></main></body></html>",
    ]
    return "".join(h)


def why_moved_page(r: dict, before: str, after: str) -> str:
    from .drivers import PARTS

    rows = "".join(
        f"<tr><td>{escape(p)}</td><td>{r[p]['value']:+,.2f}</td><td>{r[p]['low']:+,.2f} to {r[p]['high']:+,.2f}</td>"
        f"<td class='{'' if r[p]['could_be_chance'] else 'good'}'>{'could be chance' if r[p]['could_be_chance'] else 'more than chance'}</td></tr>"
        for p in (*PARTS, "change")
    )
    chart = charts.estimates(
        [(p, r[p]["value"], r[p]["low"], r[p]["high"]) for p in (*PARTS, "change")],
        f"What moved the total from {before} to {after}",
        "change in amount (0 = no change)",
        "Each row is one part of the change with its interval. The parts add up to the last row exactly. A row whose interval crosses 0 could be chance.",
    )
    return page(
        f"Why the total moved from {before} to {after}",
        "These parts describe what was sold or spent. They do not say why prices, volumes or mix changed.",
        [
            f"<p>{r['sales']['before']} rows in {escape(before)}, {r['sales']['after']} in {escape(after)}.</p>",
            chart,
            "<div class='tbl'><table><tr><th>Part</th><th>Amount</th><th>Interval</th><th>Reading</th></tr>" + rows + "</table></div>",
            "<ul><li><b>volume</b>: more or fewer units in all, at the old average price.</li><li><b>mix</b>: units moving between segments, at old segment prices.</li>"
            "<li><b>price</b>: each segment's price per unit, on the new units.</li><li><b>new and lost</b>: segments sold in only one of the two periods.</li></ul>",
        ],
        [
            "Intervals come from resampling the rows of each period (1,000 draws). They allow for chance in which rows happened, not for errors in the records.",
            "Another order of the parts gives other figures for each part, with the same total. This one is a common convention, not the only one.",
            "Checked on made-up data with planted answers only (docs/V2-CRITERIA.md).",
        ],
    )


def anomaly_page(results: dict, source: str) -> str:
    """results: metric -> DataFrame from anomaly.flag."""
    body = []
    for metric, f in results.items():
        hits = f[f["flagged"]]
        body.append(f"<h2>{escape(str(metric))}</h2><p>{len(hits)} day(s) flagged out of {len(f)} judged.</p>")
        if len(hits):
            body.append(
                "<div class='tbl'><table><tr><th>Day</th><th>Value</th><th>Usual for that weekday</th><th>Spreads away</th></tr>"
                + "".join(f"<tr><td>{d.date()}</td><td>{r.value:,.2f}</td><td>{r.usual:,.2f}</td><td>{r.score:+.1f}</td></tr>" for d, r in hits.iterrows())
                + "</table></div>"
            )
    return page(
        f"Days that look wrong in {source}",
        "A flag means a day sits far from the same weekday in the 8 weeks before it. It is a reason to look, not proof that something is wrong.",
        body,
        [
            "Each day is judged only against earlier days. The first 8 weeks are history and are not judged.",
            "Built to catch clear breaks. On made-up data it caught 99.6% of jumps of 8 noise widths and 15% of jumps of 3.",
            "On made-up data, about 1 clean day in 800 was flagged. After a lasting change, flags continue until the new level is the usual one (about 8 weeks).",
            "Checked on made-up data from one generator only (docs/V2-CRITERIA.md).",
        ],
    )
