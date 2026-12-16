import pathlib, json, hashlib, re, subprocess, os, signal, time, datetime, shlex, sys
R=pathlib.Path(__file__).resolve().parent
OLD=pathlib.Path('/home/user/workspace/OMS-P3-FullPrefix-20261106/proof')
PRE=pathlib.Path('/home/user/workspace/OMS-P3-PrefixClosure-20261106/proof')
T=pathlib.Path('/home/user/workspace/OMS-Reproduction-20261104/tools/tamarin-prover')
M=T.parent/'maude351/maude'
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def dump(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def blocks(s): return re.findall(r'lemma\s+(\w+)(.*?)(?=\nlemma |\n/\* All wellformedness|\nend\b)',s,re.S)
def hide(block,names):
 h=','.join('hide_lemma='+n for n in names)
 if not h:return block
 pos=block.index(':')
 head=block[:pos]
 if ']' in head: head=head.replace(']',','+h+']')
 else:head+=' ['+h+']'
 return head+block[pos:]
B='''lemma issued_zero_first [use_induction]:
 "All p b c x y d #v #u. Issued(p,'zero',b,c)@v & Issued(p,x,y,d)@u ==> not (#u<#v)"
'''
S='''lemma issued_step_cut [use_induction]:
 "All p a b c d e x y f #w #v #u. Issued(p,a,b,c)@w & Issued(p,b,d,e)@v & Issued(p,x,y,f)@u & #u<#v ==> (#u<#w | #u=#w)"
'''
G='''lemma prefix_all_earlier [use_induction]:
 "All p a b c x y d #i #u #v. Installed(p,a,b,c)@i & Issued(p,a,b,c)@u & Issued(p,x,y,d)@v & #v<#u ==> (Ex #k. Installed(p,x,y,d)@k & #k<#i)"
'''
O='''lemma prefix_order_exact:
 "All p a b c d e f #i #j #u #v. Installed(p,a,b,c)@i & Installed(p,d,e,f)@j & Issued(p,a,b,c)@u & Issued(p,d,e,f)@v ==> ((#i<#j ==> #u<#v) & (#u<#v ==> #i<#j))"
'''
def prepare():
 for n in ['inputs','models','runs','evidence','success']: (R/n).mkdir(exist_ok=True)
 paths=[OLD/f'success/{k}-closed17.spthy' for k in ['linked','succ']]+[OLD/'数学prefix定理.md',PRE/'結果.md',PRE/'静的設計反映.md']
 paths+=list((PRE/'success').glob('*'))+list((PRE/'models').glob('*'))+list((PRE/'runs').rglob('*'))
 paths=[p for p in paths if p.is_file()]+[T,M]
 dump(R/'evidence/source-manifest.json',[{'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size} for p in paths])
 dump(R/'evidence/config.json',{'start_epoch':time.time(),'max_trials':10,'seconds_per_trial':60,'research_seconds':1200,'heap':'600m','capabilities':1,'sequential':True,'manuscript_edit':False,'publication':False})
 for k in ['linked','succ']:
  p=OLD/f'success/{k}-closed17.spthy'; (R/f'inputs/{k}-closed17.spthy').write_bytes(p.read_bytes())
 for name,cmd in [('tamarin',[str(T),'--version']),('maude',[str(M),'--version'])]:
  x=subprocess.run(cmd,capture_output=True,text=True);(R/f'evidence/{name}-version.txt').write_text(x.stdout+x.stderr)
def make(k,tag,extra, replay=True, hidden=()):
 src=(R/f'inputs/{k}-closed17.spthy').read_text(); prefix=src[:src.index('lemma ')]
 proof=(OLD/f'author-runner-preflight/{k}-closed17/proof.spthy').read_text()
 bs=blocks(proof) if replay else blocks(src)
 text=prefix+'\n'.join(hide('lemma '+n+b,hidden) for n,b in bs)+'\n'+extra+'\nend\n'
 p=R/f'models/{k}-{tag}.spthy';p.write_text(text)
 assert prefix==text[:text.index('lemma ')]
 return p
def run(label,filename,h='s',bound='25'):
 cfg=json.loads((R/'evidence/config.json').read_text())
 assert len(list((R/'runs').glob('*/record.json')))<10
 assert time.time()-cfg['start_epoch']<1135
 assert not (R/'active.json').exists()
 out=R/'runs'/label;out.mkdir();p=R/'models'/filename
 cmd=[str(T),str(p),'--prove','--with-maude='+str(M),'--heuristic='+h,'--bound='+bound,'--output='+str(out/'proof.spthy'),'--output-json='+str(out/'traces.json'),'+RTS','-N1','-M600m','-RTS']
 dump(out/'command.json',cmd);(out/'command.txt').write_text(shlex.join(cmd)+'\n');(out/'input.spthy').write_bytes(p.read_bytes())
 start=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.monotonic();timed=False
 with (out/'stdout.txt').open('w') as so,(out/'stderr.txt').open('w') as se:
  proc=subprocess.Popen(cmd,cwd=R,stdout=so,stderr=se,start_new_session=True)
  dump(R/'active.json',{'pid':proc.pid,'pgid':proc.pid,'label':label})
  try:code=proc.wait(timeout=59)
  except subprocess.TimeoutExpired:
   timed=True;os.killpg(proc.pid,signal.SIGTERM)
   try:code=proc.wait(timeout=.4)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);code=proc.wait()
 (R/'active.json').unlink()
 elapsed=time.monotonic()-t;stdout=(out/'stdout.txt').read_text();stderr=(out/'stderr.txt').read_text()
 statuses=re.findall(r'^\s*(\w+) \((all-traces|exists-trace)\): (.*)$',stdout,re.M)
 expected=[n for n,_ in blocks(p.read_text())];pf=out/'proof.spthy'
 bad=not pf.exists() or bool(re.search(r'\b(sorry|admit)\b',pf.read_text()))
 closed=code==0 and not timed and not bad and [x[0] for x in statuses]==expected and all(x[2].startswith('verified') for x in statuses)
 rec={'label':label,'input':str(p),'start_utc':start,'elapsed_seconds':elapsed,'returncode':code,'timeout':timed,'queries':'ALL','expected':expected,'statuses':statuses,'input_sha256':sha(p),'proof_sha256':sha(pf) if pf.exists() else None,'binary_hashes':{str(T):sha(T),str(M):sha(M)},'all_closed':closed,'proof_has_unclosed_marker':bad,'heap_exhausted':'Heap exhausted' in stderr,'command':cmd}
 dump(out/'record.json',rec)
 print(json.dumps(rec,ensure_ascii=False,indent=2));print(stderr[-3000:])
 if closed:
  (R/f'success/{label}.spthy').write_bytes(p.read_bytes());(R/f'success/{label}-proof.spthy').write_bytes(pf.read_bytes())
 return rec
if __name__=='__main__':
 if sys.argv[1]=='prepare':prepare()
 elif sys.argv[1]=='run':run(*sys.argv[2:])
