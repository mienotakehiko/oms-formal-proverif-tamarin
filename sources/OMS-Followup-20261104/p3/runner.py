#!/usr/bin/env python3
"""Bounded sequential experiments; all writes strictly under this file's root."""
import csv,datetime,hashlib,json,os,re,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
TM=Path('/home/user/workspace/OMS-Reproduction-20261104/tools/tamarin-prover')
MAUDE=TM.parent/'maude351/maude'
SOURCES=[Path('/home/user/workspace/OMS-Completion-20261104'),TM.parent.parent]
ENV=dict(os.environ,LANG='C.UTF-8',LC_ALL='C.UTF-8',PYTHONDONTWRITEBYTECODE='1',PATH=str(MAUDE.parent)+':'+os.environ['PATH'])
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
def snapshot():
 return {str(p):sha(p) for root in SOURCES for p in sorted(root.rglob('*')) if p.is_file()}
def dump(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def init():
 if (ROOT/'baseline.json').exists(): raise SystemExit('baseline already exists')
 dump(ROOT/'baseline.json',dict(started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),files=snapshot(),tools={str(p):sha(p) for p in [TM,MAUDE]}))
def run(label,model,selectors):
 baseline=json.loads((ROOT/'baseline.json').read_text())
 elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(baseline['started_utc'])).total_seconds()
 if elapsed>625: raise SystemExit('overall budget: no further run')
 if len(list((ROOT/'runs').glob('*/record.json')))>=8: raise SystemExit('max 8 runs')
 d=ROOT/'runs'/label; d.mkdir(parents=True,exist_ok=False)
 model=(ROOT/'models'/model).resolve(); model.relative_to(ROOT)
 cmd=[str(TM),*[('--prove='+s) for s in selectors.split(',')],str(model),'--output='+str(d/'proof.spthy'),'--output-json='+str(d/'traces.json'),'+RTS','-N1','-M900m','-RTS']
 dump(d/'cmd.json',cmd)
 start=time.monotonic(); timed=False
 with (d/'stdout.log').open('wb') as out,(d/'stderr.log').open('wb') as err:
  p=subprocess.Popen(['/usr/bin/time','-v','-o',str(d/'resources.txt'),*cmd],cwd=ROOT,env=ENV,stdout=out,stderr=err,start_new_session=True)
  try: rc=p.wait(timeout=90)
  except subprocess.TimeoutExpired:
   timed=True
   try: os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError: pass
   try: p.wait(timeout=1)
   except subprocess.TimeoutExpired:
    try: os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError: pass
    p.wait()
   rc=p.returncode
 text=(d/'stdout.log').read_text(errors='replace'); err=(d/'stderr.log').read_text(errors='replace')
 rows=[dict(lemma=q,quantifier=qt,raw_verdict=v) for q,qt,v in re.findall(r'^\s+(\w+) \((all-traces|exists-trace)\):\s*(.*?)\s*$',text,re.M)]
 for row in rows:
  row['selected']=any(re.fullmatch(s.replace('*','.*'),row['lemma']) for s in selectors.split(','))
  row['accepted']=bool(not timed and rc==0 and row['selected'] and row['raw_verdict'].startswith('verified'))
 (d/'input-model.spthy').write_bytes(model.read_bytes())
 record=dict(label=label,model=str(model),model_sha256=sha(model),command=cmd,selectors=selectors,exit_code=rc,timeout=timed,wall_s=time.monotonic()-start,results=rows,proof_present=(d/'proof.spthy').exists(),wellformedness_warning=bool(re.search(r'WARNING|wellformedness check failed|parse error',text+'\n'+err,re.I)))
 dump(d/'record.json',record)
 if not record['proof_present']:
  (d/'proof-unavailable.txt').write_text('No completed proof emitted; timeout/error is not safety. No proof reconstructed.\n')
 print(json.dumps(record,ensure_ascii=False),flush=True)
def finalize():
 old=json.loads((ROOT/'baseline.json').read_text())['files']; new=snapshot()
 changes=[p for p in sorted(set(old)|set(new)) if old.get(p)!=new.get(p)]
 dump(ROOT/'source-hash-check.json',dict(checked=len(old),current=len(new),unchanged=not changes,changed=changes))
 records=[json.loads(p.read_text()) for p in sorted((ROOT/'runs').glob('*/record.json'))]
 with (ROOT/'results.csv').open('w') as f:
  fields=['label','model_sha256','exit_code','timeout','wall_s','lemma','quantifier','raw_verdict','selected','accepted']
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
  for r in records:
   for row in r['results'] or [{}]: w.writerow({**{k:r[k] for k in fields[:5]},**row})
 files={str(p.relative_to(ROOT)):sha(p) for p in sorted(ROOT.rglob('*')) if p.is_file() and p.name not in ['manifest.json','artifact-hash-check.json']}
 dump(ROOT/'manifest.json',dict(root=str(ROOT),files=files,self_exclusions=['manifest.json','artifact-hash-check.json']))
 check={k:sha(ROOT/k)==v for k,v in files.items()}
 dump(ROOT/'artifact-hash-check.json',dict(checked=len(check),all_match=all(check.values()),files=check,manifest_sha256=sha(ROOT/'manifest.json')))
 print(json.dumps(dict(source_changes=changes,artifacts=len(files),all_artifacts_match=all(check.values())),ensure_ascii=False))
if __name__=='__main__':
 if sys.argv[1]=='init': init()
 elif sys.argv[1]=='run': run(*sys.argv[2:])
 elif sys.argv[1]=='finalize': finalize()
