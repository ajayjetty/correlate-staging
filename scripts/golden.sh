#!/bin/sh
# Every golden check on made-up data with known answers, one after another, one core, nice 19.
# Usage: sh scripts/golden.sh > quality/golden-YYYY-MM-DD.txt
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
for s in hazard_sweep survival_sweep effects_sweep timing_sweep discount_sweep late_sweep; do
  echo "== $s"; nice -n 19 .venv/bin/python scripts/$s.py 2>&1 | tail -12
done
echo "== demo"; nice -n 19 .venv/bin/correlate demo --out /tmp/correlate-golden-demo 2>&1 | tail -2
echo "== seed sweep 4001-4100"; nice -n 19 .venv/bin/python scripts/seed_sweep.py 4001 4100 2>/dev/null | grep -E "covered|placebo|found"
