import os, re, json, hashlib, subprocess, time, signal, datetime, pathlib, sys
ROOT=pathlib.Path(__file__).resolve().parent
TOOL=pathlib.Path('/home/user/workspace/OMS-Reproduction-20261104/tools/tamarin-prover')
MAUDE=TOOL.parent/'maude351/maude'
SRC={k:pathlib.Path('/home/user/workspace/OMS-P3-EqAuth-20261106/proof/models')/v for k,v in [('linked','06-linked-full13.spthy'),('succ','10-succ-induct13.spthy')]}
EXTRA=[pathlib.Path('/home/user/workspace/OMS-P3-Bridge-20261106')/p for p in ['mapping/厳密証明.md','mapping/引継ぎ式.spthy.inc','direct/models/normalized_closed13.spthy','direct/結果.md']]
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def stamp():
 d=datetime.datetime.now(datetime.timezone.utc)
 return {'UTC':d.isoformat(),'JST':d.astimezone(datetime.timezone(datetime.timedelta(hours=9))).isoformat()}
def dump(p,o): p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
F4='''lemma issued_predecessor [reuse,use_induction]:
 "All p a b c #i. Issued(p,a,b,c)@i ==> a='zero' | (Ex x d #j. Issued(p,x,a,d)@j & #j<#i)"
'''
PP='''lemma prefix_predecessor [reuse]:
 "All p x a d b c #u #i. Issued(p,x,a,d)@u & Installed(p,a,b,c)@i ==> (Ex #k. Installed(p,x,a,d)@k & #k<#i)"
'''
ALL='''lemma prefix_all_earlier [use_induction]:
 "All p a b c x y d #i #u #v. Installed(p,a,b,c)@i & Issued(p,a,b,c)@u & Issued(p,x,y,d)@v & #v<#u ==> (Ex #k. Installed(p,x,y,d)@k & #k<#i)"
'''
ORDER='''lemma prefix_order_exact [use_induction]:
 "All p a b c d e f #i #j #u #v. Installed(p,a,b,c)@i & Installed(p,d,e,f)@j & Issued(p,a,b,c)@u & Issued(p,d,e,f)@v ==> ((#i<#j ==> #u<#v) & (#u<#v ==> #i<#j))"
'''
R0='''lemma one_issued_per_time:
 "All p a b c d e f #i. Issued(p,a,b,c)@i & Issued(p,d,e,f)@i ==> a=d & b=e & c=f"
lemma one_installed_per_time:
 "All p a b c d e f #i. Installed(p,a,b,c)@i & Installed(p,d,e,f)@i ==> a=d & b=e & c=f"
'''
def split(s):
 prefix=s[:s.index('lemma ')]
 lemmas=re.findall(r'lemma\s+(\w+)(.*?)(?=\nlemma |\nend\b)',s[s.index('lemma '):],re.S)
 return prefix,[(n,'lemma '+n+t+'\n') for n,t in lemmas]
def prepare():
 for n in ['models','runs','evidence','success']: (ROOT/n).mkdir(exist_ok=True)
 files=list(SRC.values())+EXTRA+[TOOL,MAUDE]
 dump(ROOT/'evidence/original-manifest.json',{'start':stamp(),'files':[{ 'path':str(p),'sha256':sha(p)} for p in files]})
 for k,p in SRC.items():
  s=p.read_text(); prefix,ls=split(s)
  (ROOT/f'models/{k}-issuer.spthy').write_text(prefix+''.join(t for n,t in ls if n.startswith('issued_'))+F4+'\nend\n')
  (ROOT/f'models/{k}-full.spthy').write_text(s[:s.rindex('end')]+F4+PP+R0+ALL+ORDER+'\nend\n')
 dump(ROOT/'evidence/config.json',{'limit_runs':10,'per_run_seconds':45,'RTS':['-N1','-M650m'],'sequential':True})
 for name,cmd in [('tamarin-version',[str(TOOL),'--version']),('maude-version',[str(MAUDE),'--version'])]:
  r=subprocess.run(cmd,capture_output=True,text=True)
  (ROOT/f'evidence/{name}.txt').write_text(r.stdout+r.stderr)
def run(label,model,queries=None,heuristic='s',bound=18):
 old=list((ROOT/'runs').glob('*/record.json'))
 if len(old)>=10: raise RuntimeError('10 run budget exhausted')
 out=ROOT/'runs'/label
 out.mkdir(exist_ok=False)
 p=ROOT/'models'/model
 cmd=[str(TOOL),str(p),'--with-maude='+str(MAUDE),'--heuristic='+heuristic,'--bound='+str(bound),'--output='+str(out/'proof.spthy'),'--output-json='+str(out/'traces.json'),'+RTS','-N1','-M650m','-RTS']
 if queries:
  cmd[2:2]=['--prove='+q for q in queries]
 else: cmd.insert(2,'--prove')
 dump(out/'cmd.json',cmd); (out/'cmd.txt').write_text(__import__('shlex').join(cmd)+'\n')
 start=stamp(); t=time.monotonic(); timed=False
 with (out/'stdout.txt').open('w') as so,(out/'stderr.txt').open('w') as se:
  proc=subprocess.Popen(cmd,stdout=so,stderr=se,start_new_session=True,cwd=ROOT)
  try: code=proc.wait(timeout=45)
  except subprocess.TimeoutExpired:
   timed=True; os.killpg(proc.pid,signal.SIGTERM)
   try: code=proc.wait(timeout=1)
   except subprocess.TimeoutExpired: os.killpg(proc.pid,signal.SIGKILL); code=proc.wait()
 elapsed=time.monotonic()-t
 text=(out/'stdout.txt').read_text()
 statuses=re.findall(r'^\s*(\w+) \((all-traces|exists-trace)\): (.*)$',text,re.M)
 rec={'label':label,'start':start,'end':stamp(),'elapsed_seconds':elapsed,'returncode':code,'timeout':timed,'model':str(p.relative_to(ROOT)),'sha256':sha(p),'queries':queries or 'ALL','heuristic':heuristic,'bound':bound,'statuses':statuses,'proof_exists':(out/'proof.spthy').exists()}
 if rec['proof_exists']: rec['proof_sha256']=sha(out/'proof.spthy')
 else: (out/'proof-unavailable.txt').write_text('No completed output proof. No partial result adopted.\n')
 dump(out/'record.json',rec)
 print(json.dumps(rec,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='prepare': prepare()
 elif sys.argv[1]=='run': run(sys.argv[2],sys.argv[3],None if sys.argv[4]=='ALL' else sys.argv[4].split(','),sys.argv[5] if len(sys.argv)>5 else 's',int(sys.argv[6]) if len(sys.argv)>6 else 18)
