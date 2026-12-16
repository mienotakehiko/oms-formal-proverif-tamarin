#!/usr/bin/env python3
import csv,json,hashlib,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=Path('/home/user/workspace/OMS-Reproduction-20261104')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 records=[json.loads(p.read_text()) for p in sorted((ROOT/'runs').glob('*/record.json'))]
 fields=['label','status','query','quantifier','verdict','exit_code','timeout','wall_s']
 with (ROOT/'results.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
  for r in records:
   for v in r['results'] or [dict(query='',quantifier='',verdict='')]:
    w.writerow({**{k:r[k] for k in fields if k in r},**v})
 with (ROOT/'verdicts.csv').open('w') as f:
  fields2=['run','query','classification','selected','exit_code','timeout']
  w=csv.DictWriter(f,fieldnames=fields2);w.writeheader()
  for r in records:
   targets=[x.split('=',1)[1] for x in r['command'] if x.startswith('--prove=')]
   for v in r['results'] or [dict(query='',quantifier='',verdict='')]:
    selected=not targets or v['query'] in targets
    raw=v['verdict']
    if r['timeout']: cls='timeout_unresolved'
    elif r['exit_code']!=0: cls='tool_error'
    elif not selected: cls='not_selected'
    elif raw.startswith('verified'): cls='reachable' if v['quantifier']=='exists-trace' else 'proved'
    elif raw.startswith('falsified'): cls='counterexample'
    elif raw=='false': cls='reachable' if v['query'].startswith('not event(') else 'counterexample'
    elif raw=='true': cls='proved'
    elif 'incomplete' in raw or raw=='cannot be proved': cls='unresolved'
    else: cls='tool_info'
    w.writerow(dict(run=r['label'],query=v['query'],classification=cls,selected=selected,exit_code=r['exit_code'],timeout=r['timeout']))
 paths=[SOURCE/'run_evidence.py',SOURCE/'extensions/oms_p1_verify_then_load.spthy',*sorted((SOURCE/'baseline/models/tamarin').glob('oms_p3*.spthy'))]
 paths += [SOURCE/'tools/tamarin-prover',SOURCE/'tools/proverif2.05/proverif',SOURCE/'tools/maude351/maude']
 (ROOT/'source-read-manifest.json').write_text(json.dumps([dict(path=str(p),sha256=sha(p)) for p in paths],indent=2))
 allfiles=sorted(p for p in ROOT.rglob('*') if p.is_file() and p.name not in ['SHA256SUMS','file-paths.txt'])
 paths=sorted([str(p) for p in allfiles]+[str(ROOT/'SHA256SUMS'),str(ROOT/'file-paths.txt')])
 (ROOT/'file-paths.txt').write_text('\n'.join(paths)+'\n')
 allfiles.append(ROOT/'file-paths.txt')
 (ROOT/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.relative_to(ROOT)}\n' for p in sorted(allfiles)))
 print(json.dumps(dict(records=len(records),files=len(paths),root=str(ROOT)),ensure_ascii=False))
if __name__=='__main__':main()
