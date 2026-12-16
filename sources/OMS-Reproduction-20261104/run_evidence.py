#!/usr/bin/env python3
"""Sequential, bounded evidence runner. Never converts errors into verdicts."""
import argparse, datetime, hashlib, json, os, platform, re, signal, subprocess, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = dict(os.environ, LANG='C.UTF-8', LC_ALL='C.UTF-8')
ENV['PATH'] = str(ROOT/'tools/maude351') + ':' + ENV.get('PATH', '')
PV = ROOT/'tools/proverif2.05/proverif'
TM = ROOT/'tools/tamarin-prover'

def run_one(label, cmd, limit=120):
    folder = ROOT/'runs'/label
    folder.mkdir(parents=True, exist_ok=False)
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    launched = ['/usr/bin/time', '-v', '-o', str(folder/'resources.txt'), *map(str,cmd)]
    t = time.monotonic()
    with (folder/'stdout.log').open('wb') as out, (folder/'stderr.log').open('wb') as err:
        p = subprocess.Popen(launched, stdout=out, stderr=err, env=ENV, cwd=ROOT/'baseline', start_new_session=True)
        timed_out = False
        try:
            rc = p.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(p.pid, signal.SIGTERM)
            try: p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL); p.wait()
            rc = p.returncode
    text = (folder/'stdout.log').read_text(errors='replace')
    pv = [{'query':m[0], 'verdict':m[1]} for m in re.findall(r'^RESULT (.*?) is (true|false|cannot be proved)\.',text,re.M)]
    tm = [{'query':m[0], 'quantifier':m[1], 'verdict':m[2]} for m in re.findall(r'^\s+(\w+) \((all-traces|exists-trace)\):\s*(.*?)\s*$',text,re.M)]
    record = dict(label=label, started_utc=start, command=list(map(str,cmd)), exit_code=rc, timeout=timed_out, limit_s=limit, wall_s=time.monotonic()-t, results=pv+tm)
    (folder/'record.json').write_text(json.dumps(record,indent=2))
    print(json.dumps(record),flush=True)
    return record

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('phase',choices=['formal','scaling','cli']); ap.add_argument('--reps',type=int,default=1); ap.add_argument('--limit',type=int,default=120); ap.add_argument('--prefix',default=''); a=ap.parse_args()
    (ROOT/'runs').mkdir(exist_ok=True)
    if a.phase=='formal':
        for tool, pattern, binary in [('pv','*.pv',PV),('tm','*.spthy',TM)]:
            for f in sorted((ROOT/'baseline/models'/('proverif' if tool=='pv' else 'tamarin')).glob(pattern)):
                for rep in range(a.reps):
                    cmd=[binary,f] if tool=='pv' else [binary,'--prove',f,'+RTS','-N1','-M900m','-RTS']
                    run_one(f'{a.prefix}{tool}-{f.stem}-r{rep+1}',cmd,a.limit)
    if a.phase=='scaling':
        import importlib.util
        spec=importlib.util.spec_from_file_location('generator',ROOT/'baseline/generators/gen_p1_nfiles.py'); gen=importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
        folder=ROOT/'generated'; folder.mkdir(exist_ok=True)
        for k in range(2,13):
            for mode in ['strict','ignore_unsigned','fixed']:
                f=folder/f'p1_k{k}_{mode}.pv'; f.write_text(gen.gen(k,mode))
                for rep in range(a.reps):
                    r=run_one(f'scaling-k{k}-{mode}-r{rep+1}',[PV,f],a.limit)
                    if r['timeout'] or r['exit_code']!=0: break
    if a.phase=='cli':
        envpath='/home/user/workspace/audit-env/bin'
        ENV['PATH']=envpath+':'+ENV['PATH']; ENV['MS_MAIN']='/home/user/workspace/pin-env/bin/model_signing'
        run_one('cli-baseline', ['bash',ROOT/'baseline/m6/run_m6.sh',ROOT/'private-cli-work'],a.limit)
    manifest=[]
    for p in sorted((ROOT/'baseline/models').rglob('*')):
        if p.is_file(): manifest.append(dict(path=str(p.relative_to(ROOT)),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    (ROOT/'model-manifest.json').write_text(json.dumps(manifest,indent=2))
    (ROOT/'environment.json').write_text(json.dumps(dict(platform=platform.platform(),python=platform.python_version(),logical_cpus=os.cpu_count(),tamarin_rts=['-N1','-M900m'],measurement='GNU time -v per invocation; wall includes launch and prover startup',warning='Not the original measurement environment; no equivalence of runtime values asserted'),indent=2))

if __name__=='__main__': main()
