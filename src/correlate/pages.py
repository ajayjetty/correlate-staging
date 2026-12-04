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
            "<ul><li><b>volume</b>: more or fewer units in all.</li><li><b>mix</b>: units moving between dearer and cheaper segments.</li>"
            "<li><b>price</b>: each segment's price per unit. Each of these three uses the average of the two periods for everything else.</li><li><b>new and lost</b>: segments sold in only one of the two periods.</li></ul>",
        ],
        [
            "Intervals come from resampling the sales of each period (1,000 draws). They allow for chance in which sales happened, not for errors in the records. If one order covers several rows and its column was not named, they are too narrow.",
            "Another order of the parts gives other figures for each part, with the same total. This one is a common convention, not the only one.",
            "Checked on made-up data and on a year of real shop sales, where the intervals were right about 92 to 95 times in 100 when nothing had changed.",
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
                "<div class='tbl'><table><tr><th>Day</th><th>Value</th><th>Usual for that weekday</th><th>Expected between</th></tr>"
                + "".join(
                    f"<tr><td>{d.date()}</td><td>{r.value:,.2f}</td><td>{r.usual:,.2f}</td><td>{r.low:,.2f} and {r.high:,.2f}</td></tr>"
                    for d, r in hits.iterrows()
                )
                + "</table></div>"
            )
    return page(
        f"Days that look wrong in {source}",
        "A flag means a day sits far from the same weekday in the 8 weeks before it. It is a reason to look, not proof that something is wrong.",
        body,
        [
            "Each day is judged only against earlier days. The first 8 weeks are history and are not judged.",
            "Built to catch clear breaks. On made-up data it caught 98.7% of jumps of 8 noise widths and 17% of jumps of 3.",
            "On made-up data, about 1 clean day in 900 was flagged. After a lasting change, flags continue until the new level is the usual one (about 8 weeks).",
            "On a year of real shop sales it caught every empty day, but did little better than comparing with the same day last week, and missed one known giant order.",
            "A weekday that is usually zero, such as a closed Saturday, is not judged.",
        ],
    )


def test_result_page(r: dict, a: str, b: str) -> str:
    chance = r["low"] <= 0 <= r["high"]
    return page(
        f"Did {b} do better than {a}?",
        "This is a fair comparison only if units were put in the two groups at random.",
        [
            f"<p><b>{'Could be chance.' if chance else 'More than chance, if the groups were assigned at random.'}</b></p>",
            charts.estimates(
                [(f"{b} minus {a}", r["difference"], r["low"], r["high"])],
                f"{b} compared with {a}",
                "difference in the average (0 = no difference)",
                "The dot is the difference, the line its 95% interval. An interval that crosses 0 could be chance.",
            ),
            "<div class='tbl'><table><tr><th>Group</th><th>Units</th><th>Average</th></tr>"
            f"<tr><td>{escape(a)}</td><td>{r['a_n']}</td><td>{r['a_mean']:,.4f}</td></tr>"
            f"<tr><td>{escape(b)}</td><td>{r['b_n']}</td><td>{r['b_mean']:,.4f}</td></tr></table></div>",
        ],
        [
            "Looking at the result many times and stopping when it looks good makes chance wins likely. Decide the length of the test first.",
            "Checked on made-up data and on one real randomised trial (docs/V2-CRITERIA.md).",
        ],
    )


def promotion_page(r: dict, start: str) -> str:
    pc = r["pre_check"]
    fair = pc["passed"]
    return page(
        f"What the promotion from period {start} added",
        "This holds only if, without the promotion, both groups would have moved together.",
        [
            "<p><b>"
            + (
                "No sign the groups were already moving apart."
                if fair
                else "The groups were already moving apart. The estimate below is not a fair comparison."
            )
            + "</b></p>",
            charts.estimates(
                [
                    ("The promotion", 100 * r["effect"], 100 * r["low"], 100 * r["high"]),
                    ("Fake start before it", 100 * pc["effect"], 100 * pc["low"], 100 * pc["high"]),
                ],
                "Change against units without the promotion",
                "change in percent (0 = no change)",
                "The first row is the estimate with its 95% interval. The second repeats it with a made-up start before the promotion; it should cross 0.",
            ),
            "<div class='tbl'><table><tr><th>Comparison</th><th>Change</th><th>Interval</th></tr>"
            f"<tr><td>The promotion</td><td>{r['effect']:+.2%}</td><td>{r['low']:+.2%} to {r['high']:+.2%}</td></tr>"
            f"<tr><td>Fake start before it</td><td>{pc['effect']:+.2%}</td><td>{pc['low']:+.2%} to {pc['high']:+.2%}</td></tr></table></div>",
        ],
        [
            "Anything else that changed for only one of the groups at the same time is counted as the promotion.",
            "Sales pulled forward from later weeks count as added sales unless the later weeks are in the data.",
            "Checked on made-up data with planted answers only (docs/V2-CRITERIA.md).",
        ],
    )


def value_page(c, fit: dict, end) -> str:
    """c: per-customer frame from value.value."""
    t, weeks = fit["totals"], fit["weeks_ahead"]
    rows = "".join(
        f"<tr><td>{escape(str(seg))}</td><td>{len(g):,}</td><td>{g['purchases_next'].sum():,.0f}</td><td>{g['value_next'].sum():,.2f}</td></tr>"
        for seg, g in sorted(c.groupby("segment"), key=lambda x: -x[1]["value_next"].mean())
    )
    return page(
        "Who is worth the most",
        "Expected values assume customers buy at a steady rate of their own and may quietly stop. Check this fits your business.",
        [
            f"<p>{len(c):,} customers, purchases before {end.date()}. Over the next {weeks:g} weeks:</p>",
            f"<ul><li><b>Purchases:</b> {c['purchases_next'].sum():,.0f} expected, likely between {t['purchases']['low']:,.0f} and {t['purchases']['high']:,.0f}.</li>"
            f"<li><b>Spend:</b> {c['value_next'].sum():,.2f} expected, likely between {t['spend']['low']:,.2f} and {t['spend']['high']:,.2f}.</li></ul>",
            "<div class='tbl'><table><tr><th>Segment</th><th>Customers</th><th>Expected purchases</th><th>Expected spend</th></tr>" + rows + "</table></div>",
        ],
        [
            "Customers who leave on a date, such as a cancelled subscription, need the main Correlate study instead.",
            "The ranges allow for uncertain fitted figures and for chance, not for a change in the business, its prices or the season.",
            "On a real shop, the ranking of customers was slightly better than ranking by past spend. The forecast of total purchases was not reliable: 63% too high in one half-year, 2% too low in the next. Use the ranking, not the totals.",
        ],
    )
