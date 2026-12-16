#!/usr/bin/env python3
"""Benchmark harness for the OMS ProVerif/Tamarin models.

Runs every model REPS times, records per-query verdicts, wall-clock time
(median, IQR) and peak RSS, and writes results/results.csv + results/summary.md.

  python3 scripts/bench.py --reps 10
  python3 scripts/bench.py --reps 10 --scaling 2 8      # P1 k-file scaling study
Environment: PROVERIF, TAMARIN (binaries); Maude must be on PATH for Tamarin.
"""
import argparse, csv, os, re, statistics, subprocess, sys, time, platform, resource
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PV = os.environ.get("PROVERIF", "proverif")
TM = os.environ.get("TAMARIN", "tamarin-prover")
ENV = dict(os.environ, LANG="C.UTF-8", LC_ALL="C.UTF-8")

def run(cmd):
    t0 = time.perf_counter()
    before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    logdir = ROOT / "results/rerun-logs"
    logdir.mkdir(parents=True, exist_ok=True)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, env=ENV, timeout=3600)
    except subprocess.TimeoutExpired as exc:
        output = (exc.stdout or b"") + (exc.stderr or b"")
        if isinstance(output, bytes):
            output = output.decode(errors="replace")
        (logdir / "tool-timeout.log").write_text(output)
        raise
    dt = time.perf_counter() - t0
    after = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    if p.returncode != 0:
        (logdir / "tool-failure.log").write_text(p.stdout + p.stderr)
        raise RuntimeError(f"{cmd[0]} exited with {p.returncode}: {(p.stdout + p.stderr)[-1000:]}")
    return p.stdout + p.stderr, dt, max(before, after)  # KB (cumulative max, upper bound)

def pv_results(out):
    return [(m.group(1).strip(), m.group(2)) for m in
            re.finditer(r"^RESULT (.*) is (true|false|cannot be proved)\.", out, re.M)]

def tm_results(out):
    return [(m.group(1), m.group(2).strip()) for m in
            re.finditer(r"^\s+(\w+) \([\w-]+\): (verified \(\d+ steps\)|falsified - found trace \(\d+ steps\)|analysis incomplete.*)$", out, re.M)]

def bench(tool, path, reps, rows):
    times, mem, res = [], 0, None
    if reps < 1:
        raise ValueError("reps must be at least 1")
    logdir = ROOT / "results/rerun-logs"
    logdir.mkdir(parents=True, exist_ok=True)
    for rep in range(reps):
        if tool == "proverif":
            out, dt, m = run([PV, str(path)]); r = pv_results(out)
        else:
            out, dt, m = run([TM, "--prove", str(path), "+RTS", "-N1", "-M1500m", "-RTS"]); r = tm_results(out)
        (logdir / f"{path.name}.run{rep + 1}.log").write_text(out)
        if not r:
            raise RuntimeError(f"No parsed results for {path.name}; inspect the transcript")
        if res is not None and r != res:
            raise RuntimeError(f"Verdicts changed between repetitions for {path.name}")
        times.append(dt); mem = max(mem, m); res = r
    q = statistics.quantiles(times, n=4) if len(times) >= 4 else [min(times), 0, max(times)]
    for name, verdict in res or [("<no result>", "error")]:
        rows.append(dict(tool=tool, model=path.name, query=name, verdict=verdict,
                         reps=reps, median_s=f"{statistics.median(times):.4f}",
                         q1_s=f"{q[0]:.4f}", q3_s=f"{q[-1]:.4f}", peak_rss_kb=mem))
    print(f"{tool:9s} {path.name:40s} median {statistics.median(times):.3f}s", file=sys.stderr)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--scaling", nargs=2, type=int, metavar=("KMIN", "KMAX"))
    ap.add_argument("--tool", choices=("proverif", "tamarin"))
    a = ap.parse_args()
    rows = []
    for f in sorted((ROOT / "models/proverif").glob("*.pv")):
        if a.tool != "tamarin":
            bench("proverif", f, a.reps, rows)
    for f in sorted((ROOT / "models/tamarin").glob("*.spthy")):
        if a.tool != "proverif":
            bench("tamarin", f, a.reps, rows)
    if a.scaling:
        gdir = ROOT / "results/generated"; gdir.mkdir(parents=True, exist_ok=True)
        for k in range(a.scaling[0], a.scaling[1] + 1):
            for mode in ("strict", "ignore_unsigned", "fixed"):
                g = gdir / f"p1_k{k}_{mode}.pv"
                subprocess.run([sys.executable, str(ROOT / "generators/gen_p1_nfiles.py"), str(k), mode, str(g)], check=True)
                bench("proverif", g, a.reps, rows)
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results/results.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    with open(ROOT / "results/environment.txt", "w") as fh:
        for cmd in ([PV, "--help"], [TM, "--version"], ["maude", "--version"]):
            try: fh.write(subprocess.run(cmd, capture_output=True, text=True, env=ENV).stdout.splitlines()[0] + "\n")
            except Exception as e: fh.write(f"{cmd[0]}: {e}\n")
        fh.write(f"{platform.platform()}  python {platform.python_version()}  cpus {os.cpu_count()}\n")
    print("wrote results/results.csv", file=sys.stderr)

if __name__ == "__main__":
    main()
