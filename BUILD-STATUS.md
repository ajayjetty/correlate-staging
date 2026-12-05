# Build 8: test and promotion impact (status 2026-12-05): OPEN, test half proven on real data, promotion half blocked on data

Branch `build/b08-impact`, cut from Correlate `v2` at df06b7e. No code change on this branch yet; it adds only this file.
Every figure below is copied from `docs/V2-CRITERIA.md` on `v2`; nothing was rerun this turn.

## What it does

Says whether a test or a promotion worked and how much it added.

- **Randomised test** (`correlate test-result`): compares the two groups' means (a rate is a mean of 0/1), with a 95% range.
  Writes `test-result.html`.
- **Promotion, not randomised** (`correlate promotion`): compares promoted units with units that had no promotion, before
  and after the start (difference in differences, store and week effects, errors grouped by store). It also runs a
  fairness check: a fake start halfway through the before-period must show no effect, otherwise the page warns that the
  comparison is not fair. Writes `promotion.html`.

Code: `src/correlate/impact.py` (`ab`, `promotion`); commands in `src/correlate/cli.py`; tests `tests/test_impact.py`
(4 tests); made-up sweep `scripts/impact_sweep.py`; real-trial script `scripts/real_test_result.py`.

It does not: find the effect of a promotion with no comparison group; handle a promotion whose promoted stores were
already trending differently (it warns, it does not correct); forecast.

## Where it stands

| Step | Result | Source |
|---|---|---|
| Built | Yes, with report pages | `v2` df06b7e |
| Made-up data, first run (2026-12-04), marks written before any code | **Passed.** Test with lift: range contains it 97 of 100; no lift 96; promotion +8% 96; promotion none 95; promoted stores already drifting caught by the fairness check 89 of 100 (mark 80) | docs/V2-CRITERIA.md row 8 |
| **Real data, test half**: RAND Health Insurance Experiment subset (statsmodels, public domain), free care against paying | **Passed.** Free care 3.66 doctor visits a year (1,762 people), paying 2.59 (3,532): -1.07, range -1.30 to -0.84. 1,000 random halves of the free group: range contains 0 in 940 of 1,000 (mark 930 to 970) | docs/V2-CRITERIA.md |
| **Real data, promotion half** | **Blocked**: no real promotion with a comparison group on this computer | docs/V2-CRITERIA.md |
| Hand test by Ajay | Not done | |

Limits of the real test, as recorded: people are inferred from neighbouring rows (the subset has no person number);
family members count as separate people, which makes the range a little narrow; the direction of the result was known
beforehand, so this checks the tool, not a discovery.

## Open or closed

Open. The test half is proven on one real trial. The promotion half has made-up proof only.

## What is next (free, only when memory is under 55%)

1. Search public sources for a real promotion or rollout dataset with promoted and unpromoted units over time (store or
   region by week). Write the pass marks into docs/V2-CRITERIA.md before reading the outcome, then run once.
2. Rerun the free checks (`sh scripts/check.sh` through run-heavy.sh) on this branch and record the counts here.
3. Keep README, METRICS, TESTS and CHANGELOG lines for row 8 current per PUBLISH-STANDARD.md.

## Only Ajay decides

- Any download of an outside dataset (filename, source, size go to him through the controller first).
- Whether row 8 can be called done with the promotion half proven on made-up data only.
- Any paid run (none planned).
