# Roadmap: December 2026 to November 2027

**Every date here is a target, not a promise.** The owner changes this as the work goes on. The tasks behind each version are in [TASKS.md](TASKS.md). What exists today is in [STATUS.md](STATUS.md). The gates are in [VERSIONS.md](VERSIONS.md).

## The aim

The most honest open-source answer to one question a business asks of its own records: **what moves with the outcome I care about, how well can I see it coming, and did the thing I changed actually change it?** Customers leaving, payments going late, patients missing visits, deals stalling: one way of working runs through all of them. Records become snapshots in time, links are measured and checked again in a later period, and a cause is claimed only under written assumptions and after tests that try to break it.

## Rules that do not move

- Features use only what was known before their snapshot moment. A test deletes the future and checks nothing changes.
- A link is called a link. "Cause" appears only under a cause question that passed its tests, beside its assumptions.
- Every chart is titled, labelled and captioned. Every claim in the README names its proof.
- Nothing is filled in. A gap in the data stops the run with a plain message.
- No model calls and no network in the engine. Records stay on the user's machine.
- Made-up data in every example. Private until the owner says publish.
- Open core: the engine, command, report, worked example and docs are MIT. Analysis packs for lines of business are closed, in a separate private repository, behind the `correlate.packs` boundary.

## By version

| Version (target) | Theme | What a user can see | Proof that it is done |
|---|---|---|---|
| **V1** (Dec 2026) | An honest engine on one worked example | `correlate demo`, `run`, `check`; a report with links, prediction and cause questions; the pack boundary | Planted effects found and placebos not reported over 20 seeds; leakage test; owner's hand test; tag v0.1.0 |
| **V2** (Jan to Mar 2027) | Deeper statistics | Time to the outcome (survival curves and hazards); trends and seasons inside the window; a recurring outcome worked example (late payments); how strong an unrecorded confounder would have to be to explain an effect away; effects that differ by group | A planted answer recovered for each new method; the late-payment example passes its own seed sweep |
| **V3** (Apr to Aug 2027) | Real records, easily | Read Parquet and a read-only database query; a local page to set up a study without writing JSON; large data (millions of rows) within one laptop's memory; the pack kit and the first closed pack in the private repository | A 5-million-row made-up set runs in measured time and memory; the owner runs it on real records; one closed pack passes the boundary tests |
| **V4** (Sep to Nov 2027) | Ready for a company's review | A record of every run (inputs' fingerprints, versions, seed) to repeat it exactly; a container; signed releases with a software bill of materials; the public release | Every level 3 check of the quality standard passes or is set aside with the owner's agreement; the owner's yes to publish |
