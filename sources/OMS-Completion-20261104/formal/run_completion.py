#!/usr/bin/env python3
"""Sequential bounded runner. Source root is never a writable cwd.
Derived execution discipline from the inspected run_evidence.py; no import of it.
"""
import csv, datetime, hashlib, json, os, platform, re, signal, subprocess, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=Path('/home/user/workspace/OMS-Reproduction-20261104')
PV=SOURCE/'tools/proverif2.05/proverif'
TM=SOURCE/'tools/tamarin-prover'
ENV=dict(os.environ,LANG='C.UTF-8',LC_ALL='C.UTF-8',PYTHONDONTWRITEBYTECODE='1')
ENV['PATH']=str(SOURCE/'tools/maude351')+':'+ENV.get('PATH','')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def run(label,cmd,limit=90):
 d=ROOT/'runs'/label; d.mkdir(parents=True,exist_ok=False)
 launched=['/usr/bin/time','-v','-o',str(d/'resources.txt'),*map(str,cmd)]
 started=datetime.datetime.now(datetime.timezone.utc).isoformat()
 model_hashes={str(Path(x)):sha(Path(x)) for x in map(str,cmd) if x.endswith(('.spthy','.pv')) and Path(x).is_file()}
 start=time.monotonic(); timed=False
 with (d/'stdout.log').open('wb') as out,(d/'stderr.log').open('wb') as err:
  p=subprocess.Popen(launched,cwd=ROOT,env=ENV,stdout=out,stderr=err,start_new_session=True)
  try: rc=p.wait(timeout=limit)
  except subprocess.TimeoutExpired:
   timed=True
   try: os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError: pass
   try: p.wait(timeout=3)
   except subprocess.TimeoutExpired:
    try: os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError: pass
    p.wait()
   rc=p.returncode
 text=(d/'stdout.log').read_text(errors='replace')
 err=(d/'stderr.log').read_text(errors='replace')
 results=[]
 for q,v in re.findall(r'^RESULT (.*?) is (true|false|cannot be proved)\.',text,re.M):
  results.append(dict(query=q,quantifier='proverif-query',verdict=v))
 for q,qt,v in re.findall(r'^\s+(\w+) \((all-traces|exists-trace)\):\s*(.*?)\s*$',text,re.M):
  results.append(dict(query=q,quantifier=qt,verdict=v))
 bad=bool(re.search(r'WARNING:|wellformedness check failed|unbound variable|undeclared|parse error',text+'\n'+err,re.I))
 status='timeout' if timed else 'error' if rc!=0 else 'warning_review' if bad else 'completed' if results else 'tool_info'
 record=dict(label=label,started_utc=started,finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),model_sha256=model_hashes,command=list(map(str,cmd)),launched_command=launched,cwd=str(ROOT),exit_code=rc,timeout=timed,limit_s=limit,wall_s=time.monotonic()-start,process_group=p.pid,status=status,results=results)
 (d/'record.json').write_text(json.dumps(record,ensure_ascii=False,indent=2))
 print(json.dumps(record,ensure_ascii=False),flush=True)
 return record
def main():
 records=[]
 records.append(run('version-tamarin',[TM,'--version'],60))
 records.append(run('version-maude',[SOURCE/'tools/maude351/maude','--version'],60))
 for f in sorted((ROOT/'models').glob('*.pv')):
  records.append(run(f.stem,[PV,f],90))
 for f in sorted((ROOT/'models').glob('*.spthy')):
  d=ROOT/'runs'/f.stem
  records.append(run(f.stem,[TM,'--prove',f,'--output='+str(d/'proof.spthy'),'--output-json='+str(d/'traces.json'),'+RTS','-N1','-M900m','-RTS'],90))
 with (ROOT/'results.csv').open('w') as out:
  fields=['label','status','query','quantifier','verdict','exit_code','timeout','wall_s']
  w=csv.DictWriter(out,fieldnames=fields); w.writeheader()
  for r in records:
   for v in r['results'] or [dict(query='',quantifier='',verdict='')]:
    w.writerow({**{k:r[k] for k in ['label','status','exit_code','timeout','wall_s']},**v})
 (ROOT/'environment.json').write_text(json.dumps(dict(platform=platform.platform(),python=platform.python_version(),source=str(SOURCE),rts=['-N1','-M900m'],sequential=True,tools={str(p):sha(p) for p in [PV,TM,SOURCE/'tools/maude351/maude']}),indent=2))
if __name__=='__main__': main()
