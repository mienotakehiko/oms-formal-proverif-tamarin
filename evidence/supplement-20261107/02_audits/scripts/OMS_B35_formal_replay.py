#!/usr/bin/env python3
"""OMS supplement: inspect/replay selected historical extension runs.

This is a convenience wrapper around the UNMODIFIED package run.py.
It does not prove anything itself. Never use its output as a substitute
for inspecting prover stdout/stderr and the proof artifact (if produced).
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
from pathlib import Path

PV_RE = re.compile(r'^Query (.+?) is (true|false)\.$', re.M)
TAM_RE = re.compile(r'^  ([A-Za-z0-9_\-]+) \((all-traces|exists-trace)\): (verified|falsified|analysis incomplete)(?: \([^\n]*\))?$', re.M)

def verdicts(stdout):
    pv = [('PV', q.strip(), v) for q, v in PV_RE.findall(stdout)]
    tam = [('Tamarin', lemma, quant, outcome) for lemma, quant, outcome in TAM_RE.findall(stdout)]
    return pv if pv else tam

def load_extras(repo):
    with (repo/'case-run-model-index.csv').open(newline='', encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(f) if not r['record'].startswith('sources/OMS-Reproduction-20261104/')]
    assert len(rows) == 45, f'Expected 45 extension entries, found {len(rows)}; check ZIP version'
    names = [r['run'] for r in rows]
    assert len(names) == len(set(names)), 'Duplicate run names; manual review needed'
    for r in rows:
        if r['run'].startswith('version-'):
            r['category'] = 'version-only'
        elif '/author-runner-preflight/' in r['record']:
            r['category'] = 'preflight'
        elif r['timeout'].lower() == 'true':
            r['category'] = 'historical-timeout'
        elif r['exit_code'] == '251':
            r['category'] = 'historical-exit-251'
        elif r['exit_code'] == '0' and r['timeout'].lower() == 'false':
            r['category'] = 'historical-completed-formal'
        else:
            r['category'] = 'historical-other'
    return rows

def run(args):
    repo = args.repo.expanduser().resolve()
    out = args.out.expanduser().resolve()
    if not (repo/'run.py').is_file():
        raise SystemExit('Missing ZIP package run.py: '+str(repo))
    if out == repo or out.is_relative_to(repo) or out.is_relative_to(repo/'sources'):
        raise SystemExit('Output must be outside original repository')
    rows = load_extras(repo)
    out.mkdir(parents=True,exist_ok=True)
    table = out/'extension-inventory.csv'
    with table.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=['run','category','record','exit_code','timeout','stdout'])
        writer.writeheader()
        for r in rows:
            writer.writerow({k:r[k] for k in writer.fieldnames})
    print(f'Historical extension inventory: {len(rows)} rows; written {table}')
    for category in ['historical-completed-formal','historical-timeout','historical-exit-251','preflight','version-only']:
        print(f'  {category}: {sum(x["category"]==category for x in rows)}')
    if args.list:
        for r in rows: print(f'{r["run"]:40} {r["category"]:29} {r["record"]}')
    if args.name and args.all_completed:
        raise SystemExit('Choose --name or --all-completed, not both')
    if args.name:
        chosen=[x for x in rows if x['run']==args.name]
        if not chosen:
            raise SystemExit('Unknown --name; use --list to see exact names')
    elif args.all_completed:
        chosen=[x for x in rows if x['category']=='historical-completed-formal']
    else:
        return
    if args.execute:
        for p in [args.tamarin,args.maude,args.proverif]:
            if not Path(p).expanduser().is_file():
                raise SystemExit('Required tool path does not exist: '+p)
    summary=[]
    for idx, r in enumerate(chosen,1):
        name=r['run']
        dest=out/'runs'/name
        command=[sys.executable, '-B', str(repo/'run.py'),
                 '--record',r['record'],
                 '--tamarin',args.tamarin,'--maude',args.maude,
                 '--proverif',args.proverif,'--out',str(dest)]
        if args.execute:
            if r['category'] != 'historical-completed-formal':
                raise SystemExit('Refusing to execute historical non-success automatically: '+name)
            if dest.exists():
                raise SystemExit('Existing output left intact; choose a different --out: '+str(dest))
            command.append('--execute')
        p=subprocess.run(command, cwd=repo, capture_output=True, text=True)
        if p.returncode:
            print(f'[{idx}/{len(chosen)}] Runner error: {name}\n{p.stderr[-1500:]}',file=sys.stderr)
            raise SystemExit(1)
        detail=json.loads(p.stdout)
        if not args.execute:
            plans=out/'plans';plans.mkdir(exist_ok=True)
            (plans/(name+'.json')).write_text(json.dumps(detail,ensure_ascii=False,indent=2)+'\n')
            print(f'[{idx}/{len(chosen)}] DRY-RUN {name}: limit {detail["recorded_limit_s"]}s')
            continue
        orig_file=repo/r['stdout']
        recorded=verdicts(orig_file.read_text(errors='replace')) if orig_file.is_file() else []
        fresh_file=dest/'stdout.log'
        fresh=verdicts(fresh_file.read_text(errors='replace')) if fresh_file.is_file() else []
        match=bool(recorded) and recorded==fresh and detail['exit_code']==0 and not detail['timeout']
        state={'run':name,'original_query_count':len(recorded), 'new_query_count':len(fresh),
               'query_verdicts_match':bool(recorded) and recorded==fresh,
               'exit_code':detail['exit_code'], 'timeout':detail['timeout'],
               'comparison':'MATCH' if match else 'NEEDS_REVIEW',
               'warning':'Verdict-only check; inspect full logs and generated proofs when applicable.'}
        checks=out/'checks';checks.mkdir(exist_ok=True)
        (checks/(name+'.json')).write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
        summary.append(state)
        (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
        print(f'[{idx}/{len(chosen)}] {name}: {state["comparison"]} ({len(fresh)} query entries)')
        if not match:
            print('Stopped on mismatch. Inspect original and new stdout/stderr before continuing.',file=sys.stderr)
            raise SystemExit(2)
    if args.execute:
        print(f'Finished {len(summary)} selected runs. Results are PRIVATE at {out}. Do not upload this folder.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--list',action='store_true',help='show historical extension inventory')
    p.add_argument('--name',help='exact value from run column, one model')
    p.add_argument('--all-completed',action='store_true',help='select 22 historically completed formal records')
    p.add_argument('--execute',action='store_true',help='opt in to actual prover executions')
    p.add_argument('--tamarin',default=os.environ.get('TAMARIN','tamarin-prover'))
    p.add_argument('--maude',default=os.environ.get('MAUDE','maude'))
    p.add_argument('--proverif',default=os.environ.get('PROVERIF','proverif'))
    run(p.parse_args())

if __name__=='__main__':main()
