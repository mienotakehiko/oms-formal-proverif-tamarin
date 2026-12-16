#!/usr/bin/env python3
"""Capture only explicit OS/tool metadata; never dump environment variables."""
import argparse, datetime, hashlib, json, os, platform, subprocess, sys
from pathlib import Path
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--tamarin', type=Path, required=True); ap.add_argument('--maude', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True); a = ap.parse_args()
    if a.out.exists(): ap.error('output already exists')
    a.out.mkdir(parents=True)
    env = os.environ.copy(); env['PATH'] = str(a.maude.resolve().parent) + os.pathsep + env.get('PATH','')
    report = {'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'os': platform.platform(), 'architecture': platform.machine(), 'python': sys.version, 'tools': {}}
    for name, p, args in [('tamarin', a.tamarin, ['--version']), ('maude', a.maude, ['--version'])]:
        p = p.resolve(); entry = {'binary': str(p)}
        try:
            entry['sha256'] = hashlib.sha256(p.read_bytes()).hexdigest()
            c = subprocess.run([str(p), *args], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, timeout=30)
            (a.out / (name + '-version.txt')).write_bytes(c.stdout)
            entry['version_returncode'] = c.returncode
            if c.returncode: report.setdefault('issues', []).append(name + ' version failed; inspect log before proving')
        except (OSError, subprocess.TimeoutExpired) as e:
            entry['error_type'] = type(e).__name__
            partial = getattr(e, 'stdout', None) or b''
            (a.out / (name + '-version.txt')).write_bytes(partial if isinstance(partial, bytes) else partial.encode())
            report.setdefault('issues', []).append(name + ' version could not complete: ' + type(e).__name__)
        report['tools'][name] = entry
        (a.out / 'environment.json').write_text(json.dumps(report, indent=2) + '\n')
    (a.out / 'environment.json').write_text(json.dumps(report, indent=2) + '\n'); print(json.dumps(report, indent=2))
    if report.get('issues'): raise SystemExit(1)
if __name__ == '__main__': main()
