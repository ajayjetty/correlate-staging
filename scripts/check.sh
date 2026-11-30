#!/bin/sh
# Every check, on this computer. Stops at the first failure.
set -e
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
run() { nice -n 19 .venv/bin/"$@"; }
run ruff check src tests scripts
run ruff format --check src tests scripts
run vulture src tests scripts --min-confidence 61
run pytest -q
run python scripts/break_check.py
