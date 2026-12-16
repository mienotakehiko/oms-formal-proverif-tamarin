#!/usr/bin/env python3
"""One invocation, two fixed models; never overwrite; Python standard library only."""
import argparse, datetime, hashlib, json, os, pathlib, re, signal, subprocess, time, zipfile
BASE=pathlib.Path(__file__).resolve().parent
QUERIES=['key_secret','signature_origin','hwm_key_origin','issued_unique','issued_nonzero','issued_outgoing_unique','issued_edge_order','authenticated_predecessor','installed_nonzero','no_reinstall','installed_predecessor','no_revisit','honest_three','issued_predecessor','prefix_predecessor','one_issued_per_time','one_installed_per_time']
EXPECTED={'linked-closed17.spthy':'67dd25a674b55727a77802442e50fce8b87513e3a79b4437d905b843df525953','succ-closed17.spthy':'29699b9c2239a0d729b66694d488b0095adc50ce45ab981e1c90e8c2fd3adf37'}
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def stamp():
 d=datetime.datetime.now(datetime.timezone.utc)
 return {'UTC':d.isoformat(),'JST':d.astimezone(datetime.timezone(datetime.timedelta(hours=9))).isoformat()}
def put(p,o):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--tamarin',required=True);a.add_argument('--maude',required=True)
 a.add_argument('--out',required=True,help='NEW collection directory; ZIP next to it must not exist')
 x=a.parse_args();out=pathlib.Path(x.out).resolve();zp=out.with_name(out.name+'.zip')
 if out.exists() or zp.exists():raise SystemExit('Refusing existing output or ZIP')
 tool=pathlib.Path(x.tamarin).resolve();maude=pathlib.Path(x.maude).resolve()
 for n,h in EXPECTED.items():
  if sha(BASE/n)!=h:raise SystemExit('Model hash mismatch: '+n)
 if not tool.is_file() or not maude.is_file():raise SystemExit('Binary path missing')
 out.mkdir(parents=False,exist_ok=False)
 manifest={'start':stamp(),'expected_models':EXPECTED,'expected_queries':QUERIES,'binaries_before':{'tamarin':sha(tool),'maude':sha(maude)},'runs':[]}
 put(out/'manifest.json',manifest)
 for name,binary in [('tamarin',tool),('maude',maude)]:
  try:
   v=subprocess.run([str(binary),'--version'],capture_output=True,text=True,timeout=15)
   (out/(name+'-version.txt')).write_text(v.stdout+v.stderr)
  except Exception as e:(out/(name+'-version.txt')).write_text(repr(e))
 for n in EXPECTED:
  d=out/pathlib.Path(n).stem;d.mkdir();model=d/'input.spthy';model.write_bytes((BASE/n).read_bytes())
  cmd=[str(tool),str(model),'--with-maude='+str(maude),'--heuristic=s','--bound=18','--quit-on-warning','--output='+str(d/'proof.spthy'),'--output-json='+str(d/'traces.json')]+['--prove='+q for q in QUERIES]+['+RTS','-N1','-M650m','-RTS']
  put(d/'cmd.json',cmd)
  rec={'start':stamp(),'model_sha256':sha(model),'expected_queries':QUERIES,'timeout':False};t=time.monotonic()
  try:
   with (d/'stdout.txt').open('w') as so,(d/'stderr.txt').open('w') as se:
    p=subprocess.Popen(cmd,stdout=so,stderr=se,start_new_session=True)
    try:rec['exit']=p.wait(timeout=45)
    except subprocess.TimeoutExpired:
     rec['timeout']=True;os.killpg(p.pid,signal.SIGTERM)
     try:rec['exit']=p.wait(timeout=1)
     except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);rec['exit']=p.wait()
  except Exception as e:rec['launch_error']=repr(e);rec['exit']=None
  rec['elapsed_seconds']=time.monotonic()-t;rec['end']=stamp()
  text=(d/'stdout.txt').read_text() if (d/'stdout.txt').exists() else ''
  rows=re.findall(r'^\s*(\w+) \((all-traces|exists-trace)\): (.*)$',text,re.M)
  rec['statuses']=rows;proof=d/'proof.spthy'
  rec['closed']=rec['exit']==0 and not rec['timeout'] and {q for q,_,_ in rows}==set(QUERIES) and all(s.startswith('verified') and mode==('exists-trace' if q=='honest_three' else 'all-traces') for q,mode,s in rows) and proof.is_file() and not re.search(r'\b(?:sorry|admit)\b',proof.read_text())
  if proof.exists():rec['proof_sha256']=sha(proof)
  else:(d/'proof-unavailable.txt').write_text('Completed proof unavailable. Partial not adopted.\n')
  put(d/'record.json',rec);manifest['runs'].append(rec);put(out/'manifest.json',manifest)
 manifest['end']=stamp();manifest['binaries_after']={'tamarin':sha(tool),'maude':sha(maude)}
 manifest['all_closed']=all(r['closed'] for r in manifest['runs']) and manifest['binaries_before']==manifest['binaries_after']
 put(out/'manifest.json',manifest)
 put(out/'hashes.json',{str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()})
 with zipfile.ZipFile(zp,'x',zipfile.ZIP_DEFLATED) as z:
  for p in out.rglob('*'):
   if p.is_file():z.write(p,str(p.relative_to(out.parent)))
 print(json.dumps({'collection_zip':str(zp),'zip_sha256':sha(zp),'all_closed':manifest['all_closed']},ensure_ascii=False,indent=2))
 return 0 if manifest['all_closed'] else 2
if __name__=='__main__':raise SystemExit(main())
