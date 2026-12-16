#!/usr/bin/env python3
"""Relocatable, opt-in replay of ONE recorded formal invocation. Default is read-only."""
import argparse,datetime,hashlib,json,os,re,shlex,shutil,signal,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def mapped(value):
    prefix='/home/user/workspace/'
    if value.startswith(prefix):
        p=ROOT/'sources'/value[len(prefix):]
        if p.is_file(): return p
    return None
def plan(record,proverif,tamarin,maude,out):
    rec=json.loads(record.read_text())
    argv=rec.get('command')
    if not argv:
        f=record.parent/'cmd.json'
        if not f.is_file(): raise ValueError('No recorded argv available')
        argv=json.loads(f.read_text())
    argv=[str(x) for x in argv]
    model_args=[x for x in argv[1:] if not x.startswith('-') and x.endswith(('.pv','.spthy'))]
    if len(model_args)!=1: raise ValueError('Only single-model formal invocations are supported; CLI/auth replay is not automatic')
    model=mapped(model_args[0])
    if model is None:
        # P3 runs retain the exact input separately; fallback is explicit.
        model=record.parent/'input.spthy'
        if not model.is_file(): raise ValueError('Recorded model missing: '+model_args[0])
    cmd=[proverif if model.suffix=='.pv' else tamarin]
    for x in argv[1:]:
        if x==model_args[0]: cmd.append(str(model))
        elif x.startswith('--with-maude='): cmd.append('--with-maude='+maude)
        elif x.startswith('--output-json='): cmd.append('--output-json='+str(out/'traces.json'))
        elif x.startswith('--output='): cmd.append('--output='+str(out/'proof.spthy'))
        elif '/home/user/' in x: raise ValueError('Unmapped absolute argument: '+x)
        else: cmd.append(x)
    if model.suffix=='.spthy' and not any(x.startswith('--with-maude=') for x in cmd):
        cmd.insert(1,'--with-maude='+maude)
    recorded_limit=rec.get('limit_s',45 if 'elapsed_seconds' in rec else None)
    # Followup omitted limit_s; its retained p3/runner.py explicitly wait(timeout=90).
    if recorded_limit is None and record.is_relative_to(ROOT/'sources/OMS-Followup-20261104/p3/runs'):
        recorded_limit=90
    return rec,cmd,model,recorded_limit
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record',type=Path,help='package-relative path to record.json')
    ap.add_argument('--proverif',default=os.environ.get('PROVERIF','proverif'))
    ap.add_argument('--tamarin',default=os.environ.get('TAMARIN','tamarin-prover'))
    ap.add_argument('--maude',default=os.environ.get('MAUDE','maude'))
    ap.add_argument('--out',type=Path,help='new output directory; outside sources/ required')
    ap.add_argument('--execute',action='store_true',help='opt-in replay; omit for dry run')
    a=ap.parse_args()
    if not a.record: ap.error('--record is required (or use --help)')
    record=a.record if a.record.is_absolute() else ROOT/a.record
    record=record.resolve()
    if not record.is_relative_to(ROOT/'sources'): ap.error('record must be under package sources/')
    out=(a.out or ROOT/'new-runs'/record.parent.name).resolve()
    if out.is_relative_to(ROOT/'sources') or out==ROOT: ap.error('output must not overwrite sources/package root')
    rec,cmd,model,limit=plan(record,a.proverif,a.tamarin,a.maude,out)
    result={'mode':'execute' if a.execute else 'dry-run','record':str(record.relative_to(ROOT)),'model_sha256':digest(model),'argv':cmd,'recorded_limit_s':limit,'recorded_result_not_reestablished':True}
    if not a.execute: print(json.dumps(result,ensure_ascii=False,indent=2)); return
    if out.exists(): ap.error('output directory already exists')
    if not limit or limit<=0: ap.error('record lacks positive limit; manual review required')
    if not Path('/usr/bin/time').exists(): ap.error('GNU time required')
    binary=shutil.which(cmd[0])
    if not binary: ap.error('prover not installed: '+cmd[0])
    maude=shutil.which(a.maude)
    if model.suffix=='.spthy' and not maude: ap.error('Maude not installed')
    cmd[0]=binary
    for i,x in enumerate(cmd):
        if x.startswith('--with-maude='): cmd[i]='--with-maude='+str(maude)
    out.mkdir(parents=True,exist_ok=False)
    env={k:v for k,v in os.environ.items() if not any(t in k.upper() for t in ['TOKEN','SECRET','PASSWORD','CREDENTIAL','PRIVATE_KEY'])}
    env.update(LANG='C.UTF-8',LC_ALL='C.UTF-8',HOME=str(out),XDG_CACHE_HOME=str(out/'cache'),PYTHONDONTWRITEBYTECODE='1')
    launched=['/usr/bin/time','-v','-o',str(out/'resources.txt'),*cmd]
    result.update(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),command=cmd,launched_command=launched,tool_sha256=digest(Path(binary)))
    t=time.monotonic(); timed=False
    with (out/'stdout.log').open('wb') as so,(out/'stderr.log').open('wb') as se:
        p=subprocess.Popen(launched,cwd=out,env=env,stdout=so,stderr=se,start_new_session=True)
        try: rc=p.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            timed=True
            try: os.killpg(p.pid,signal.SIGTERM)
            except ProcessLookupError: pass
            try: rc=p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL); rc=p.wait()
    result.update(exit_code=rc,timeout=timed,wall_s=time.monotonic()-t,status='unclassified; inspect full output; no automatic safety verdict')
    (out/'record.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
