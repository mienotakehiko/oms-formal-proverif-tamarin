#!/usr/bin/env python3
"""Opt-in replay of the 486 formal baseline invocations; excludes CLI driver.
Dry run by default. Compare query verdicts, not timing or exact proof steps.
"""
import argparse, collections, json, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def pvrows(text): return [(q, 'ProVerif query', v) for q,v in re.findall(r'^RESULT (.*?) is (true|false|cannot be proved)\.', text, re.M)]
def tmrows(text):
    return [(q,qt,'verified' if v.startswith('verified') else 'falsified' if v.startswith('falsified') else v) for q,qt,v in re.findall(r'^\s*(\w+) \((all-traces|exists-trace)\):\s*(.*?)\s*$', text, re.M)]
def main():
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--out',required=True,type=Path)
    ap.add_argument('--tamarin',default='tamarin-prover');ap.add_argument('--maude',default='maude');ap.add_argument('--proverif',default='proverif')
    ap.add_argument('--execute',action='store_true');ap.add_argument('--first',type=int,help='smoke test only, not full campaign')
    a=ap.parse_args(); records=[]
    for p in sorted((ROOT/'sources/OMS-Reproduction-20261104/runs').glob('*/record.json')):
        r=json.loads(p.read_text()); args=r.get('command',[])
        if sum(x.endswith(('.pv','.spthy')) for x in args)==1: records.append(p)
    if len(records)!=486: ap.error('expected exactly 486 baseline formal invocations')
    if a.first is not None:
        if a.first<=0: ap.error('--first must be positive')
        records=records[:a.first]
    base=a.out.resolve()
    if base.exists(): ap.error('output already exists')
    plans=[]
    for p in records:
        cmd=[sys.executable,'-B',str(ROOT/'run.py'),'--record',str(p.relative_to(ROOT)),'--tamarin',a.tamarin,'--maude',a.maude,'--proverif',a.proverif,'--out',str(base/p.parent.name)]
        plans.append((p,cmd))
    if not a.execute:
        print(json.dumps({'mode':'dry-run','formal_invocations':len(plans),'excluded':'one CLI driver; direct21 and later extensions are separate','output':str(base),'first_command':plans[0][1]},indent=2));return
    base.mkdir(parents=True); report={'scope':'new baseline formal replay, not implementation/Sigstore/extension replay','planned':len(plans),'completed':[]}
    for p,cmd in plans:
        result=subprocess.run([*cmd,'--execute'],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        folder=base/p.parent.name
        (base/'driver-last-stdout.txt').write_bytes(result.stdout);(base/'driver-last-stderr.txt').write_bytes(result.stderr)
        errors=[]
        try:
            new=json.loads((folder/'record.json').read_text());old=json.loads(p.read_text());text=(folder/'stdout.log').read_text();err=(folder/'stderr.log').read_text()
            expected=[]
            for r in old['results']:
                v=r['verdict'];v='verified' if v.startswith('verified') else 'falsified' if v.startswith('falsified') else v
                expected.append((r['query'],r.get('quantifier','ProVerif query'),v))
            actual=pvrows(text)+tmrows(text)
            if any(v not in ('true','false','verified','falsified') for _,_,v in actual): errors.append('unfinished_result')
            if result.returncode or new['exit_code'] or new['timeout']: errors.append('nonzero_or_timeout')
            if collections.Counter(actual)!=collections.Counter(expected): errors.append('verdict_mismatch')
            if re.search(r'WARNING|parse error|wellformedness check failed',text+'\n'+err,re.I): errors.append('warning_or_parse_issue')
        except (OSError,ValueError,KeyError) as e: errors.append(str(e))
        report['completed'].append({'record':str(p.relative_to(ROOT)),'passed':not errors,'errors':errors})
        report['completed_count']=len(report['completed'])
        report['passed']=not any(not x['passed'] for x in report['completed']) and len(report['completed'])==len(plans)
        (base/'baseline-summary.json').write_text(json.dumps(report,indent=2)+'\n')
        print(f'{len(report["completed"])}/{len(plans)} {p.parent.name}: '+('PASS' if not errors else 'STOP'),flush=True)
        if errors: raise SystemExit('Inspect baseline-summary.json; do not treat failure as safety')
if __name__=='__main__':main()
