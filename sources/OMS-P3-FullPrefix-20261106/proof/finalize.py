from research import *
import difflib, zipfile
def clean():
 for k in SRC:
  s=(ROOT/f'models/{k}-full.spthy').read_text()
  s=s[:s.index('lemma prefix_all_earlier')]+'\nend\n'
  (ROOT/f'models/{k}-closed17.spthy').write_text(s)
def audit():
 records=[json.loads(p.read_text()) for p in sorted((ROOT/'runs').glob('*/record.json'))]
 preservation=[]; dependencies={}
 for k,src in SRC.items():
  orig=src.read_text(); base,old=split(orig)
  for p in (ROOT/'models').glob(k+'-*.spthy'):
   text=p.read_text(); preservation.append({'model':p.name,'original':str(src),'rules_restrictions_byte_equal':text[:text.index('lemma ')].encode()==base.encode(),'sha256':sha(p)})
   (ROOT/'evidence'/f'{p.stem}.diff').write_text(''.join(difflib.unified_diff(orig.splitlines(True),text.splitlines(True),fromfile=str(src),tofile=p.name)))
  p=ROOT/f'models/{k}-closed17.spthy'; _,ls=split(p.read_text())
  sources=[n for n,t in ls if '[sources]' in t]; prior=[]; result=[]
  for n,t in ls:
   result.append({'lemma':n,'sources_precomputation_group':sources,'prior_reuse_available':prior.copy(),'source_independence_claimed':False})
   if re.search(r'\[[^\]]*reuse',t): prior.append(n)
  dependencies[k]=result
  rec=next(r for r in records if r['label']==('09-linked-clean' if k=='linked' else '10-succ-clean'))
  expected=[n for n,t in ls]
  statuses={n:s for n,mode,s in rec['statuses']}
  proof=ROOT/'runs'/rec['label']/'proof.spthy'
  good=rec['returncode']==0 and not rec['timeout'] and set(statuses)==set(expected) and all(statuses[n].startswith('verified') for n in expected) and not re.search(r'\b(?:sorry|admit)\b',proof.read_text())
  if not good: raise RuntimeError('Clean model verification failed: '+k)
  (ROOT/'success'/p.name).write_bytes(p.read_bytes())
 dump(ROOT/'evidence/rule-preservation.json',preservation)
 dump(ROOT/'evidence/dependencies.json',{'kind':'conservative availability, not dynamic proof-use graph','sources_note':'Both sources are selected and closed in each clean invocation. A source-only selected run would not establish independence because all declared sources participate in precomputation. No standalone source-independence claim is made. Issuer-only theories contain NO sources and NO Installed lemmas.','models':dependencies})
 before=json.loads((ROOT/'evidence/original-manifest.json').read_text())
 unchanged=[{'path':f['path'],'before':f['sha256'],'after':sha(f['path']),'unchanged':sha(f['path'])==f['sha256']} for f in before['files']]
 dump(ROOT/'evidence/final-audit.json',{'end':stamp(),'exact_run_count':len(records),'prover_wall_seconds':sum(r['elapsed_seconds'] for r in records),'timeouts':sum(r['timeout'] for r in records),'originals':unchanged,'all_originals_unchanged':all(f['unchanged'] for f in unchanged),'all_rules_restrictions_preserved':all(p['rules_restrictions_byte_equal'] for p in preservation),'partial_adopted':False})
 dump(ROOT/'evidence/run-summary.json',records)
 spec={}
 for p in sorted((ROOT/'success').glob('*.spthy')):
  spec[p.name]={'sha256':sha(p),'queries':[n for n,t in split(p.read_text())[1]]}
 dump(ROOT/'success/expected.json',spec)
 print(json.dumps(json.loads((ROOT/'evidence/final-audit.json').read_text()),ensure_ascii=False,indent=2))
if __name__=='__main__':
 if sys.argv[1]=='clean':clean()
 elif sys.argv[1]=='audit':audit()
