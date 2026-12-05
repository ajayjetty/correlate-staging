"""Row 7 V3: choose W (recent) and M (min_recent) on the development seeds only (26001, 26101, 26201).

Usage: python scripts/anomaly_v3_dev.py
"""

import functools
import runpy
import sys
from pathlib import Path

import correlate.anomaly as anomaly

HERE = Path(__file__).parent
ORIGINAL = anomaly.flag
for w in (28, 56, 84):
    for m in (14, 28):
        print(f"### W={w} M={m}", flush=True)
        anomaly.flag = functools.partial(ORIGINAL, recent=w, min_recent=m)
        sys.argv = ["anomaly_sweep.py", "26001"]
        runpy.run_path(str(HERE / "anomaly_sweep.py"))
        sys.argv = ["anomaly_fix_sweep.py", "26101", "26201"]
        runpy.run_path(str(HERE / "anomaly_fix_sweep.py"))
