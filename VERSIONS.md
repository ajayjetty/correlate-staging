# Versions

Correlate moves version by version, and each version answers the user's question further than the one before.

Three rules:

1. **One version at a time.** A version's gate is passed before any task of the next version is worked on.
2. **A gate is pass or fail.** Every task of the version is ticked with its proof, and every check of the quality standard (`QUALITY.md`, kept in the private plan) at the level the version asks for is a pass, or set aside with the owner's agreement. An item that needs the owner is a gate item: it holds the gate shut until it is done. It is never skipped quietly.
3. **A passed version is tagged in git.** No tag, not passed.

## Where things stand

| Version | Tasks | Ticked | Quality level asked | Gate |
|---|---|---|---|---|
| **V1** (December 2026) | 1 to 20 | 18 of 20 | 2 | **NOT PASSED: this is the version being worked on.** Open: 19 (owner's hand test) and 20 (tag, waits for 19) |
| **V2** (January to March 2027) | 21 to 35 | 0 | 2 | not started |
| **V3** (April to August 2027) | 36 to 50 | 0 | 2 | not started |
| **V4** (September to November 2027) | 51 to 62 | 0 | 3 | not started |

## V1: an honest engine on one worked example

Target: December 2026. Tasks 1 to 20. Tag when passed: `v0.1.0`.

**The user's problem.** "I have years of customer records. I want to know what goes with customers leaving, without fooling myself: no peeking at the future, no calling a coincidence a cause."

**After V1 a user can:**

- run one command and watch a made-up business be studied, with planted answers checked, with no account and no key;
- write a study file for their own CSV exports and see how their records will be cut before any statistics run;
- read a report that separates links from causes, shows each link in an earlier and a later period, scores prediction on a period the model never saw, and tests cause questions under written assumptions;
- add features for their line of business through a pack, without touching the engine;
- trust the README, because each claim names the test that proves it.

**The gate. All of these, or it has not passed:**

- Tasks 1 to 20 are ticked, each with its proof, including the owner's hand test (19).
- Every level 1 and level 2 check that applies is a pass in [quality/EVIDENCE.md](quality/EVIDENCE.md), or set aside with the owner's agreement.
- `sh scripts/check.sh` passes on the laptop at the tagged commit (no GitHub Actions, owner's rule 2026-11-30).

Passing this gate makes V1 ready for a public release. Publishing is still the owner's yes, separately.

## V2: deeper statistics

Target: January to March 2027. Tasks 21 to 35. Tag: `v0.2.0`. Gate: each new method recovers a planted answer and passes a seed sweep; level 2 checks pass.

## V3: real records, easily

Target: April to August 2027. Tasks 36 to 50. Tag: `v0.3.0`. Gate: measured time and memory on a large made-up set; the owner's run on real records; the first closed pack passes the boundary tests from the private repository.

## V4: ready for a company's review

Target: September to November 2027. Tasks 51 to 62. Tag: `v1.0.0`. Gate: level 3 of the quality standard; the owner's yes to publish.
