#!/usr/bin/env python3
"""Pinned clean-input ALL-21 replay. Dry-run by default; runs both sequentially."""
import argparse,datetime,hashlib,json,os,re,shutil,signal,subprocess,time
from pathlib import Path
R=Path(__file__).resolve().parent
D=R/'direct-proof'
# Immutable pins independent of the manifest being checked.
HASHES={'linked':'1fe0ff5f4389c03ba9badb5214ab1e36ede91de89c9fe99cea6f706bca99c404','succ':'3015a3d1c17f79e58b81ea2a47bb797cde140906192ccd2afe25373590c1e2e4'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--execute',action='store_true');ap.add_argument('--tamarin',default='tamarin-prover');ap.add_argument('--maude',default='maude');ap.add_argument('--out',type=Path);a=ap.parse_args()
    if a.execute and not a.out:ap.error('--out new empty output path required')
    out=(a.out or R/'new-direct-runs').resolve()
    if out==R or out.is_relative_to(D) or out.is_relative_to(R/'sources'):ap.error('must not write evidence directories')
    if a.execute and out.exists():ap.error('output path already exists')
    pins=json.loads((D/'input-pins.json').read_text());plans=[]
    for key in ['linked','succ']:
        model=D/'models'/f'{key}-final-clean.spthy';pin=pins[key]
        if sha(model)!=HASHES[key] or pin['sha256']!=HASHES[key]:ap.error('immutable input hash mismatch: '+key)
        names=re.findall(r'^lemma\s+(\w+)',model.read_text(),re.M)
        if names!=pin['queries'] or len(names)!=21:ap.error('expected 21 lemma sequence mismatch')
        runout=out/key
        cmd=[a.tamarin,str(model),'--prove','--with-maude='+a.maude,'--heuristic=s','--bound=24','--output='+str(runout/'proof.spthy'),'--output-json='+str(runout/'traces.json'),'+RTS','-N1','-M600m','-RTS']
        plans.append({'model':key,'sha256':HASHES[key],'command':cmd,'queries':names,'input_has_existing_proof':False})
    if not a.execute:
        print(json.dumps({'mode':'dry-run','plans':plans,'parent_audit':'completed static; see direct-proof/audit; no independent replay','author_rerun_performed':False},ensure_ascii=False,indent=2));return
    tbin=shutil.which(a.tamarin);mbin=shutil.which(a.maude)
    if not tbin or not mbin:ap.error('external Tamarin and Maude required')
    out.mkdir(parents=True,exist_ok=False)
    env={k:v for k,v in os.environ.items() if not any(s in k.upper() for s in ['TOKEN','SECRET','PASSWORD','CREDENTIAL','PRIVATE_KEY'])};env.update(LANG='C.UTF-8',LC_ALL='C.UTF-8',PYTHONDONTWRITEBYTECODE='1')
    for plan in plans:
        folder=out/plan['model'];folder.mkdir();cmd=plan['command'];cmd[0]=tbin;cmd[3]='--with-maude='+mbin
        env['HOME']=str(folder);env['XDG_CACHE_HOME']=str(folder/'cache')
        t=time.monotonic();timed=False;start=datetime.datetime.now(datetime.timezone.utc).isoformat()
        with (folder/'stdout.txt').open('wb') as so,(folder/'stderr.txt').open('wb') as se:
            proc=subprocess.Popen(cmd,cwd=folder,stdout=so,stderr=se,env=env,start_new_session=True)
            try:rc=proc.wait(timeout=59)
            except subprocess.TimeoutExpired:
                timed=True
                try:os.killpg(proc.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:rc=proc.wait(timeout=.4)
                except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);rc=proc.wait()
        statuses=[list(x) for x in re.findall(r'^\s*(\w+) \((all-traces|exists-trace)\):\s*(.*?)\s*$',(folder/'stdout.txt').read_text(),re.M)]
        proof=folder/'proof.spthy';err=(folder/'stderr.txt').read_text()
        ok=rc==0 and not timed and proof.exists() and [x[0] for x in statuses]==plan['queries'] and all(x[2].startswith('verified') for x in statuses)
        ok=ok and not re.search(r'\b(sorry|admit)\b',proof.read_text() if proof.exists() else 'sorry') and not re.search(r'WARNING|wellformedness check failed|parse error',err,re.I)
        rec={**plan,'start_utc':start,'elapsed_seconds':time.monotonic()-t,'returncode':rc,'timeout':timed,'statuses':statuses,'all21_closed':bool(ok),'tool_hashes':{'tamarin':sha(Path(tbin)),'maude':sha(Path(mbin))},'proof_sha256':sha(proof) if proof.exists() else None,'scope':'new local run; not equivalence to historical timings; inspect full stdout/stderr'}
        (folder/'record.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2)+'\n');print(json.dumps(rec,ensure_ascii=False),flush=True)
        if not ok:raise SystemExit('Not all 21 closed; stop without treating error/timeout as safety')
if __name__=='__main__':main()
