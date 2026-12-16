#!/usr/bin/env python3
"""Independently cross-check BOTH newly generated direct results; read-only."""
import argparse, collections, hashlib, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HASHES = {'linked': '1fe0ff5f4389c03ba9badb5214ab1e36ede91de89c9fe99cea6f706bca99c404', 'succ': '3015a3d1c17f79e58b81ea2a47bb797cde140906192ccd2afe25373590c1e2e4'}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--out', required=True, type=Path); a = ap.parse_args()
    pins = json.loads((ROOT / 'direct-proof/input-pins.json').read_text()); report = {}; failed = False
    for model, expected in HASHES.items():
        errors = []; folder = a.out / model
        try:
            rec = json.loads((folder / 'record.json').read_text())
            stdout = (folder / 'stdout.txt').read_text(); stderr = (folder / 'stderr.txt').read_text()
            proof = (folder / 'proof.spthy').read_text()
            rows = [list(x) for x in re.findall(r'^\s*(\w+) \((all-traces|exists-trace)\):\s*(.*?)\s*$', stdout, re.M)]
            names = pins[model]['queries']
            checks = {
                'input_hash': sha(ROOT / 'direct-proof/models' / (model + '-final-clean.spthy')) == expected == rec['sha256'] == pins[model]['sha256'],
                'normal_exit': rec['returncode'] == 0 and rec['timeout'] is False,
                'all21_flag': rec['all21_closed'] is True,
                'exact_names': [r[0] for r in rows] == names and len(rows) == 21,
                'quantifiers': collections.Counter(r[1] for r in rows) == {'all-traces': 20, 'exists-trace': 1} and [r[0] for r in rows if r[1] == 'exists-trace'] == ['honest_three'],
                'all_verified': all(re.fullmatch(r'verified(?: \(\d+ steps\))?', r[2]) for r in rows),
                'record_matches_stdout': rows == rec['statuses'],
                'proof_hash': sha(folder / 'proof.spthy') == rec['proof_sha256'],
                'no_unfinished_proof': re.search(r'\b(sorry|admit|unproven)\b', proof, re.I) is None,
                'no_error_warning': re.search(r'WARNING|wellformedness check failed|parse error', stdout + '\n' + stderr, re.I) is None,
                'all_selection': '--prove' in rec['command'] and not any(x.startswith('--prove=') for x in rec['command']),
            }
            errors = [k for k, v in checks.items() if not v]
            report[model] = {'passed': not errors, 'all_traces': sum(r[1] == 'all-traces' for r in rows), 'exists_trace': sum(r[1] == 'exists-trace' for r in rows), 'failed_checks': errors, 'proof_sha256': rec['proof_sha256']}
        except (OSError, ValueError, KeyError) as e:
            report[model] = {'passed': False, 'error': str(e)}; errors = ['missing_or_invalid_evidence']
        failed |= bool(errors)
    print(json.dumps({'passed': not failed, 'models': report, 'scope': 'local output consistency; not proof-kernel/source-build/implementation verification'}, indent=2))
    raise SystemExit(1 if failed else 0)
if __name__ == '__main__': main()
