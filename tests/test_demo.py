"""The worked example end to end: planted effects come back, placebos stay away, the report is honest."""

import json
import re

import pytest

from correlate.config import load_study
from correlate.report import check_against_truth, render
from correlate.run import run


@pytest.fixture(scope="module")
def results(demo_study):
    return run(load_study(demo_study))


def test_every_planted_effect_is_found_and_no_placebo_holds_up(results, demo_study):
    truth = json.loads((demo_study.parent / "truth.json").read_text())
    checks = check_against_truth(results, truth)
    hard = [c for c in checks if c["kind"] != "covered"]
    assert len(hard) >= 10
    assert all(c["passed"] for c in hard), [c for c in hard if not c["passed"]]


def test_a_plain_comparison_understates_the_discount(results):
    d = next(c for c in results["causes"] if c["treatment"] == "discount_offer_count")
    assert d["naive_risk_difference"] > d["risk_difference"]


def test_report_charts_are_all_labelled_and_the_page_runs_no_code(results):
    html = render(results)
    svgs = re.findall(r"<figure><svg.*?</figure>", html, re.S)
    assert len(svgs) >= 5
    for s in svgs:
        assert "<title>" in s and "<figcaption>" in s and 'aria-label="' in s
    assert "<script" not in html.lower()
    assert "\u2014" not in html  # no em dashes
    links = html.split("<h2>What moves with the outcome</h2>")[1].split("<h2>How well")[0]
    assert "caus" not in links.replace("not causes", "").lower()  # the association section never claims a cause
    summary = html.split("<h2>In short</h2>")[1].split("</ul>")[0]
    for item in re.findall(r"<li>((?:Higher|Being).*?)</li>", summary):
        assert item.endswith("A link, not a cause.")


def test_results_are_plain_json(results):
    json.dumps(results, default=str)
