"""Read-only evidence audit; never launches a prover or CLI experiment."""
from pathlib import Path
import collections,hashlib,importlib.util,json,re,subprocess,sys
import argparse
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
if args.out.exists():ap.error('output already exists')
BASE=Path(__file__).resolve().parents[1]
ROOT=BASE/'evidence/author-replay-20261107'
I=ROOT/'inputs'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
spec=importlib.util.spec_from_file_location('baseline',BASE/'scripts/replay_baseline.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
report={'scope':'independent parsing of supplied outputs; no prover execution','direct':{},'baseline':{}}
for stage,folder in [('A','A-direct21'),('B1','B-direct21')]:
 d=I/('OMS-A-results' if stage=='A' else 'OMS-B1-results')/folder
 c=subprocess.run([sys.executable,'-B',str(BASE/'scripts/check_direct_results.py'),'--out',str(d)],capture_output=True,text=True)
 assert c.returncode==0,(c.stdout,c.stderr)
 result=json.loads(c.stdout)
 for model in ['linked','succ']:
  p=d/model;r=load(p/'record.json')
  result['models'][model].update({'input_sha256':r['sha256'],'wall_s':r['elapsed_seconds'],'trace_sha256':sha(p/'traces.json'),'start_utc':r['start_utc']})
 report['direct'][stage]=result
for model in ['linked','succ']:
 for k in ['proof_sha256','trace_sha256']:assert report['direct']['A']['models'][model][k]==report['direct']['B1']['models'][model][k]
out=I/'OMS-B2-results/B-baseline-all';records=sorted(out.glob('*/record.json'));assert len(records)==486
verdict=collections.Counter();tools=collections.Counter();errors=[];wall=[];rss=[];detail=[]
for p in records:
 new=load(p);old=load(BASE/new['record']);text=(p.parent/'stdout.log').read_text();err=(p.parent/'stderr.log').read_text()
 expected=[]
 for x in old['results']:
  v=x['verdict'];v='verified' if v.startswith('verified') else 'falsified' if v.startswith('falsified') else v
  expected.append((x['query'],x.get('quantifier','ProVerif query'),v))
 actual=m.pvrows(text)+m.tmrows(text)
 problem=[]
 if collections.Counter(actual)!=collections.Counter(expected):problem.append('query/quantifier/verdict mismatch')
 if new['exit_code'] or new['timeout']:problem.append('exit/timeout')
 if re.search(r'WARNING|parse error|wellformedness check failed',text+'\n'+err,re.I):problem.append('warning')
 modelargs=[a for a in new['argv'] if not a.startswith('-') and a.endswith(('.pv','.spthy'))];assert len(modelargs)==1
 a=modelargs[0];relative=a.split('/repo-B/',1)[-1];model=BASE/relative
 if not model.is_file() or sha(model)!=new['model_sha256']:problem.append('input hash')
 tool='ProVerif' if a.endswith('.pv') else 'Tamarin';tools[tool]+=1
 for _,_,v in actual:verdict[v]+=1
 wall.append(new['wall_s'])
 usage=(p.parent/'resources.txt').read_text();match=re.search(r'Maximum resident set size \(kbytes\):\s*(\d+)',usage);assert match,p
 rss.append(int(match.group(1)))
 detail.append({'run':p.parent.name,'tool':tool,'rows':len(actual),'model_sha256':new['model_sha256'],'tool_sha256':new['tool_sha256'],'passed':not problem,'errors':problem})
 if problem:errors.append(detail[-1])
report['baseline']={'runs':len(records),'tool_counts':dict(tools),'verdict_counts':dict(verdict),'rows':sum(verdict.values()),'errors':errors,'wall_sum_s':sum(wall),'wall_max_s':max(wall),'max_rss_KiB':max(rss),'details':detail}
assert not errors
assert sum(verdict.values())==1289
report['environment']={s:load(I/d/f/'environment.json') for s,d,f in [('A','OMS-A-results','A-environment'),('B1','OMS-B1-results','B-environment')]}
report['cold_os_evidence']='new OS installation stated in supplied audit report as implementer confirmation; environment.json alone does not establish installation history'
args.out.parent.mkdir(parents=True,exist_ok=True)
args.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v if k!='baseline' else {a:b for a,b in v.items() if a!='details'} for k,v in report.items()},ensure_ascii=False,indent=2))
