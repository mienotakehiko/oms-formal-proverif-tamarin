import pathlib, json, hashlib, re, subprocess, os, signal, time, datetime, shlex, difflib, sys
ROOT=pathlib.Path(__file__).resolve().parent
OLD=pathlib.Path('/home/user/workspace/OMS-P3-FullPrefix-20261106/proof')
TOOL=pathlib.Path('/home/user/workspace/OMS-Reproduction-20261104/tools/tamarin-prover')
MAUDE=TOOL.parent/'maude351/maude'
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def stamp():
 d=datetime.datetime.now(datetime.timezone.utc)
 return {'UTC':d.isoformat(),'JST':d.astimezone(datetime.timezone(datetime.timedelta(hours=9))).isoformat()}
def dump(p,o): p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def split(s):
 return s[:s.index('lemma ')], re.findall(r'lemma\s+(\w+)(.*?)(?=\nlemma |\nend\b)',s[s.index('lemma '):],re.S)
LAST='''lemma issued_immediate_predecessor_last [reuse,use_induction]:
 "All p a b c x y d #v #u. Issued(p,a,b,c)@v & Issued(p,x,y,d)@u & #u<#v ==> (Ex z e #w. Issued(p,z,a,e)@w & (#u=#w | #u<#w) & #w<#v)"
'''
ADJ='''lemma adjacent_issue_no_between [reuse,use_induction]:
 "All p a b c d e x y f #w #v #u. Issued(p,a,b,c)@w & Issued(p,b,d,e)@v & Issued(p,x,y,f)@u ==> not (#w<#u & #u<#v)"
'''
ALL='''lemma prefix_all_earlier [use_induction]:
 "All p a b c x y d #i #u #v. Installed(p,a,b,c)@i & Issued(p,a,b,c)@u & Issued(p,x,y,d)@v & #v<#u ==> (Ex #k. Installed(p,x,y,d)@k & #k<#i)"
'''
ORDER='''lemma prefix_order_exact:
 "All p a b c d e f #i #j #u #v. Installed(p,a,b,c)@i & Installed(p,d,e,f)@j & Issued(p,a,b,c)@u & Issued(p,d,e,f)@v ==> ((#i<#j ==> #u<#v) & (#u<#v ==> #i<#j))"
'''
def model(name,text,base):
 p=ROOT/'models'/name; p.write_text(text)
 b=pathlib.Path(base).read_text()
 assert split(b)[0]==split(text)[0]
 (ROOT/'evidence'/(name+'.diff')).write_text(''.join(difflib.unified_diff(b.splitlines(True),text.splitlines(True),fromfile=str(base),tofile=name)))
 return p
def prepare():
 for n in ['models','runs','evidence','success']: (ROOT/n).mkdir(exist_ok=True)
 paths=list((OLD/'models').glob('*'))+list((OLD/'success').glob('*closed17.spthy'))+[OLD/'結果.md',OLD/'数学prefix定理.md',OLD/'runs/08-linked-induction-I/proof.spthy',pathlib.Path('/home/user/workspace/OMS-P3-Bridge-20261106/mapping/厳密証明.md'),TOOL,MAUDE]
 dump(ROOT/'evidence/original-manifest.json',{'start':stamp(),'files':[{'path':str(p),'sha256':sha(p)} for p in paths]})
 dump(ROOT/'evidence/config.json',{'limit_runs':8,'per_run_seconds':45,'total_seconds':600,'RTS':['-N1','-M650m'],'sequential':True,'unproved_reuse_forbidden':True})
 for n,c in [('tamarin',[str(TOOL),'--version']),('maude',[str(MAUDE),'--version'])]:
  r=subprocess.run(c,capture_output=True,text=True); (ROOT/f'evidence/{n}-version.txt').write_text(r.stdout+r.stderr)
 for k in ['linked','succ']:
  base=OLD/f'models/{k}-issuer.spthy'; prefix,ls=split(base.read_text())
  text=prefix+''.join('lemma '+n+t+'\n' for n,t in ls if n!='issued_predecessor')+LAST+ADJ+'\nend\n'
  model(k+'-issuer-last.spthy',text,base)
def run(label,name,h='s',bound=18):
 records=list((ROOT/'runs').glob('*/record.json'))
 if len(records)>=8: raise RuntimeError('8試行上限')
 epoch=ROOT/'evidence/budget-start.json'
 if not epoch.exists(): dump(epoch,{'epoch':time.time(),'stamp':stamp()})
 if time.time()-json.loads(epoch.read_text())['epoch']>550: raise RuntimeError('10分予算に残り45秒なし')
 out=ROOT/'runs'/label; out.mkdir(exist_ok=False)
 p=ROOT/'models'/name
 cmd=[str(TOOL),str(p),'--prove','--with-maude='+str(MAUDE),'--heuristic='+h,'--bound='+str(bound),'--output='+str(out/'proof.spthy'),'--output-json='+str(out/'traces.json'),'+RTS','-N1','-M650m','-RTS']
 dump(out/'cmd.json',cmd); (out/'cmd.txt').write_text(shlex.join(cmd)+'\n')
 (out/'input.spthy').write_bytes(p.read_bytes()); before={str(t):sha(t) for t in [p,TOOL,MAUDE]}
 start=stamp(); t=time.monotonic(); timed=False
 with (out/'stdout.txt').open('w') as so,(out/'stderr.txt').open('w') as se:
  proc=subprocess.Popen(cmd,cwd=ROOT,stdout=so,stderr=se,start_new_session=True)
  try: code=proc.wait(timeout=45)
  except subprocess.TimeoutExpired:
   timed=True; os.killpg(proc.pid,signal.SIGTERM)
   try: code=proc.wait(timeout=1)
   except subprocess.TimeoutExpired: os.killpg(proc.pid,signal.SIGKILL); code=proc.wait()
 elapsed=time.monotonic()-t
 text=(out/'stdout.txt').read_text(); statuses=re.findall(r'^\s*(\w+) \((all-traces|exists-trace)\): (.*)$',text,re.M)
 expected=[n for n,_ in split(p.read_text())[1]]
 proof=out/'proof.spthy'
 rec={'label':label,'start':start,'end':stamp(),'elapsed_seconds':elapsed,'returncode':code,'timeout':timed,'model':name,'before_hashes':before,'after_hashes':{str(t):sha(t) for t in [p,TOOL,MAUDE]},'queries':'ALL','expected':expected,'heuristic':h,'bound':bound,'statuses':statuses,'proof_exists':proof.exists()}
 if proof.exists():
  rec['proof_sha256']=sha(proof); rec['sorry']=bool(re.search(r'\b(sorry|admit)\b',proof.read_text()))
 rec['all_closed']=code==0 and not timed and len(statuses)==len(expected) and all('verified' in s[2] for s in statuses) and proof.exists() and not rec.get('sorry',True)
 dump(out/'record.json',rec); print(json.dumps(rec,ensure_ascii=False,indent=2))
 if code: print('実行非成功。詳細は当該stderr.txtを参照。')
if __name__=='__main__':
 if sys.argv[1]=='prepare': prepare()
 elif sys.argv[1]=='run': run(*sys.argv[2:4],h=sys.argv[4] if len(sys.argv)>4 else 's',bound=int(sys.argv[5]) if len(sys.argv)>5 else 18)
