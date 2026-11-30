"""Run the worked example on many seeds and count how often each check passes.

Usage: python scripts/seed_sweep.py [first_seed] [last_seed] > quality/seed-sweep-v2.md

This is the evidence that the planted answers come back in general, not only on the one seed the demo uses.
Single-threaded on purpose: set OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1.
"""

import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from correlate import example
from correlate.config import load_study
from correlate.report import check_against_truth
from correlate.run import run

first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (1, 20)
tally = defaultdict(lambda: [0, 0, ""])
for seed in range(first, last + 1):
    with tempfile.TemporaryDirectory() as tmp:
        path = example.make(Path(tmp), seed=seed)
        checks = check_against_truth(run(load_study(path)), json.loads((path.parent / "truth.json").read_text()))
    for c in checks:
        t = tally[c["check"]]
        t[0] += c["passed"]
        t[1] += 1
        t[2] = c["kind"]
    print(f"seed {seed} done", file=sys.stderr)

print(f"# Seed sweep, seeds {first} to {last}\n")
print("Each row is one check from `correlate demo`, run on made-up data built with each seed. Made-up data only.\n")
print("| Check | Kind | Passed |\n|---|---|---|")
for name, (ok, n, kind) in tally.items():
    print(f"| {name} | {kind} | {ok} of {n} |")
