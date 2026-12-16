#!/usr/bin/env python3
"""Regression check: run every model once and compare verdicts with results/expected.csv."""
import csv, sys, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import bench
ROOT = Path(__file__).resolve().parents[1]
rows = []
for f in sorted((ROOT / "models/proverif").glob("*.pv")): bench.bench("proverif", f, 1, rows)
for f in sorted((ROOT / "models/tamarin").glob("*.spthy")): bench.bench("tamarin", f, 1, rows)
got = {(r["model"], r["query"]): r["verdict"] for r in rows}
bad = 0
for e in csv.DictReader(open(ROOT / "results/expected.csv")):
    v = got.get((e["model"], e["query"]), "MISSING")
    ok = v.startswith(e["expected"])
    bad += not ok
    print(f"{'OK  ' if ok else 'FAIL'} {e['model']:34s} {e['query'][:55]:55s} {v}")
sys.exit(1 if bad else 0)
