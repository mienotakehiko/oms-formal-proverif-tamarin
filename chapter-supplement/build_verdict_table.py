#!/usr/bin/env python3
"""Rebuild verdicts-by-model.csv from saved prover outputs. Launches no tool.

The table lists every query and lemma of the 22 models that the chapter
cites, with the verdict that the saved output records. The check also compares
claim-evidence.csv with that table and with the files in the tree. Usage:

    python3 -B chapter-supplement/build_verdict_table.py --check
    python3 -B chapter-supplement/build_verdict_table.py --out NEW.csv
"""
import argparse
import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "sources/OMS-Reproduction-20261104"
COMP = "sources/OMS-Completion-20261104/formal"
FIELDS = ["tool", "model", "model_path", "query_or_lemma", "kind", "recorded_verdict", "steps", "meaning", "record_path"]

# (tool, model path, saved output)
MODELS = [
    ("ProVerif", f"{BASE}/baseline/models/proverif/oms_p1_strict.pv", f"{BASE}/runs/pv-oms_p1_strict-r1/stdout.log"),
    ("ProVerif", f"{BASE}/baseline/models/proverif/oms_p1_ignore_unsigned.pv", f"{BASE}/runs/pv-oms_p1_ignore_unsigned-r1/stdout.log"),
    ("ProVerif", f"{BASE}/baseline/models/proverif/oms_p1_ignore_unsigned_fixed.pv", f"{BASE}/runs/pv-oms_p1_ignore_unsigned_fixed-r1/stdout.log"),
    ("ProVerif", f"{BASE}/baseline/models/proverif/oms_p1_ignore_paths.pv", f"{BASE}/runs/pv-oms_p1_ignore_paths-r1/stdout.log"),
    ("ProVerif", f"{BASE}/baseline/models/proverif/oms_p2_identity.pv", f"{BASE}/runs/pv-oms_p2_identity-r1/stdout.log"),
    ("ProVerif", f"{BASE}/baseline/models/proverif/oms_p3_stateless.pv", f"{BASE}/runs/pv-oms_p3_stateless-r1/stdout.log"),
    ("ProVerif", f"{BASE}/baseline/models/proverif/oms_p4_tlog.pv", f"{BASE}/runs/pv-oms_p4_tlog-r1/stdout.log"),
    ("ProVerif", f"{COMP}/models/p1_manifest_two.pv", f"{COMP}/runs/p1_manifest_two/stdout.log"),
    ("ProVerif", f"{COMP}/models/p1_unique_names.pv", f"{COMP}/runs/p1_unique_names/stdout.log"),
    ("Tamarin", f"{BASE}/baseline/models/tamarin/oms_p1_ignore_unsigned.spthy", f"{BASE}/runs/tm-oms_p1_ignore_unsigned-r1/stdout.log"),
    ("Tamarin", f"{BASE}/baseline/models/tamarin/oms_p1_inductive.spthy", f"{BASE}/runs/tm-oms_p1_inductive-r1/stdout.log"),
    ("Tamarin", f"{BASE}/extensions/oms_p1_verify_then_load.spthy", f"{BASE}/runs/extension-p1-verify-then-load/stdout.log"),
    ("Tamarin", f"{BASE}/extensions/oms_p2_certificate_identity.spthy", f"{BASE}/runs/extension-p2-certificate/stdout.log"),
    ("Tamarin", f"{BASE}/baseline/models/tamarin/oms_p3_base_final.spthy", f"{BASE}/runs/tm-oms_p3_base_final-r1/stdout.log"),
    ("Tamarin", f"{BASE}/baseline/models/tamarin/oms_p3_ablA.spthy", f"{BASE}/runs/tm-oms_p3_ablA-r1/stdout.log"),
    ("Tamarin", f"{BASE}/baseline/models/tamarin/oms_p3_ablB.spthy", f"{BASE}/runs/tm-oms_p3_ablB-r1/stdout.log"),
    ("Tamarin", f"{BASE}/baseline/models/tamarin/oms_p3_fixed_final.spthy", f"{BASE}/runs/tm-oms_p3_fixed_final-r1/stdout.log"),
    ("Tamarin", f"{BASE}/baseline/models/tamarin/oms_p4_tlog.spthy", f"{BASE}/runs/tm-oms_p4_tlog-r1/stdout.log"),
    ("Tamarin", f"{COMP}/models/toctou_reopen.spthy", f"{COMP}/runs/toctou_reopen/stdout.log"),
    ("Tamarin", f"{COMP}/models/toctou_snapshot.spthy", f"{COMP}/runs/toctou_snapshot/stdout.log"),
    ("Tamarin", "direct-proof/models/linked-final-clean.spthy", "direct-proof/runs/06-linked-final-clean/stdout.txt"),
    ("Tamarin", "direct-proof/models/succ-final-clean.spthy", "direct-proof/runs/07-succ-final-clean/stdout.txt"),
]

PV = re.compile(r"^RESULT (.*?) is (true|false|cannot be proved)\.", re.M)
TM = re.compile(r"^\s+([\w-]+) \((all-traces|exists-trace)\):\s*(verified|falsified - found trace|analysis incomplete)\s*\((\d+) steps\)", re.M)


def rows():
    out = []
    for tool, model, record in MODELS:
        for path in (model, record):
            if not (ROOT / path).is_file():
                raise SystemExit(f"missing file: {path}")
        text = (ROOT / record).read_text(encoding="utf-8")
        name = Path(model).name
        found = 0
        if tool == "ProVerif":
            for query, verdict in PV.findall(text):
                reach = query.startswith("not event(")
                if reach:
                    meaning = "reachable, sanity check" if verdict == "false" else "not reachable"
                else:
                    meaning = {"true": "holds", "false": "attack trace"}.get(verdict, "not proved")
                out.append([tool, name, model, query, "reachability query" if reach else "correspondence query",
                            verdict, "", meaning, record])
                found += 1
        else:
            for lemma, kind, verdict, steps in TM.findall(text):
                if kind == "exists-trace":
                    meaning = "reachable, sanity check" if verdict == "verified" else "not shown"
                else:
                    meaning = {"verified": "holds", "falsified - found trace": "counterexample"}.get(verdict, "incomplete")
                out.append([tool, name, model, lemma, kind, verdict, steps, meaning, record])
                found += 1
        if not found:
            raise SystemExit(f"no verdict line in {record}")
    return out


def render() -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(FIELDS)
    w.writerows(rows())
    return buf.getvalue()


def check_claims(path: Path) -> list:
    """Every formal row must name a recorded verdict, every other row an existing file."""
    table = {(r[2], r[3]): r for r in rows()}
    errors = []
    with path.open(newline="", encoding="utf-8") as f:
        for c in csv.DictReader(f):
            source = c["model_or_source"]
            if not (ROOT / source).is_file():
                errors.append(f"{c['claim_id']}: missing file {source}")
                continue
            if c["evidence_kind"] != "formal verdict":
                continue
            hit = table.get((source, c["query_or_lemma"]))
            if hit is None:
                errors.append(f"{c['claim_id']}: no recorded verdict for {c['query_or_lemma']}")
                continue
            recorded = hit[5] + (f" ({hit[6]} steps)" if hit[6] else "")
            if c["recorded_result"] != f"{recorded}: {hit[7]}":
                errors.append(f"{c['claim_id']}: index says {c['recorded_result']!r}, saved output says {recorded!r}")
    return errors


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, help="write the table to a new file")
    ap.add_argument("--check", action="store_true", help="compare with the committed table")
    a = ap.parse_args()
    text = render()
    if a.check:
        here = Path(__file__).resolve().parent
        committed = (here / "verdicts-by-model.csv").read_text(encoding="utf-8")
        same = committed == text
        print(f"verdict rows: {text.count(chr(10)) - 1}; committed table matches saved outputs: {same}")
        errors = check_claims(here / "claim-evidence.csv")
        for e in errors:
            print("claim index:", e)
        print(f"claim index consistent with the verdict table and the tree: {not errors}")
        raise SystemExit(0 if same and not errors else 1)
    if a.out:
        if a.out.exists():
            raise SystemExit("refusing to overwrite an existing file")
        a.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
