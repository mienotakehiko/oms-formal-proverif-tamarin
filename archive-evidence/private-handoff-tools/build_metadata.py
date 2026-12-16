#!/usr/bin/env python3
"""Construct navigation, adapters and explicit transformation records; no experiments."""
import csv,difflib,hashlib,json,re
from pathlib import Path
R=Path(__file__).resolve().parent
S=R/'sources'
def writecsv(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def rel(p): return str(p.relative_to(R))
def sha(b):return hashlib.sha256(b).hexdigest()
# Explicit implementation adapter, not a silent overwrite of old paths.
p=S/'OMS-Completion-20261104/filesystem/runner.py'
old=p.read_text();new=old
replacements={
"EXPECTED = Path('/home/user/workspace/OMS-Completion-20261104/filesystem')":"EXPECTED = ROOT.resolve()  # adapter: isolated script parent is the write root",
"ORIGINAL = Path('/home/user/workspace/OMS-Reproduction-20261104')":"ORIGINAL = Path(os.environ.get('OMS_RECORDED_SOURCE', '/missing/set-OMS_RECORDED_SOURCE'))",
"AUDIT = Path('/home/user/workspace/audit-env')":"AUDIT = Path(os.environ.get('OMS_AUDIT_ENV', '/missing/set-OMS_AUDIT_ENV'))",
"LOADER = ORIGINAL / 'loader-env/bin/python'":"LOADER = Path(os.environ.get('OMS_LOADER_PYTHON', '/missing/set-OMS_LOADER_PYTHON'))",
"SOURCE = AUDIT / 'lib/python3.12/site-packages/model_signing'":"SOURCE = Path(os.environ.get('OMS_MODEL_SIGNING_SOURCE', '/missing/set-OMS_MODEL_SIGNING_SOURCE'))",
"    assert ROOT == EXPECTED and ROOT.resolve() == EXPECTED":"    assert ROOT.resolve() == EXPECTED",
"    args = parser.parse_args()":"    args = parser.parse_args()\n    for needed in [ORIGINAL / 'loader_experiment.py', AUDIT / 'bin/model_signing', LOADER, SOURCE]:\n        if not needed.exists():\n            parser.error('adapter prerequisite missing: ' + str(needed))"
}
for a,b in replacements.items():
    assert new.count(a)==1,(a,new.count(a));new=new.replace(a,b)
target=R/'adapters/filesystem_runner.py';target.parent.mkdir(exist_ok=True);target.write_text(new)
(R/'provenance/filesystem-adapter.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile=rel(p),tofile=rel(target))))
(R/'provenance/adapter-transformations.json').write_text(json.dumps({'source':rel(p),'source_sha256':sha(old.encode()),'adapter':rel(target),'adapter_sha256':sha(new.encode()),'changes':[{'old':a,'new':b} for a,b in replacements.items()],'not_tested':'No fixture execution performed; AST/help only. Algorithm and cases unchanged; interpreter/packages and Linux FS required.'},ensure_ascii=False,indent=2)+'\n')

index=list(csv.DictReader((S/'OMS-MajorRevision-20261106/claim-evidence-index.csv').open()))
config={
'P1-LIST':('OMS-Reproduction-20261104/baseline/models/tamarin/oms_p1_inductive.spthy','OMS-Reproduction-20261104/runs/tm-oms_p1_inductive-r1','P1 CLI and loader observations separate, not formal refinement','none for formal replay'),
'P1-CONSUME':('OMS-Reproduction-20261104/extensions/oms_p1_verify_then_load.spthy','OMS-Reproduction-20261104/runs/extension-p1-verify-then-load','Tokenizers snapshot fixture only','none; regenerate local ephemeral key'),
'P1-REUSE':('OMS-Completion-20261104/formal/models/p1_manifest_two.pv','OMS-Completion-20261104/formal/runs/p1_manifest_two','not an arbitrary-length implementation observation','none'),
'P1-BYTES':('OMS-Completion-20261104/formal/models/toctou_snapshot.spthy','OMS-Completion-20261104/formal/runs/toctou_snapshot','OMS-Completion-20261104/filesystem/run-005/results.json','none; install dependencies and regenerate key'),
'P2-PIN':('OMS-Reproduction-20261104/extensions/oms_p2_certificate_identity.spthy','OMS-Reproduction-20261104/runs/extension-p2-certificate','E4a/E4c/E4d; version/commit-specific behavior','none; synthetic certificates only'),
'P3-FO':('OMS-P3-FullPrefix-20261106/proof/success/linked-closed17.spthy','OMS-P3-FullPrefix-20261106/proof/runs/09-linked-clean','no implementation durability/refinement experiment','none'),
'P3-SUCC':('OMS-P3-FullPrefix-20261106/proof/success/succ-closed17.spthy','OMS-P3-FullPrefix-20261106/proof/runs/10-succ-clean','no concrete implementation equivalence experiment','none'),
'P3-PREFIX':('OMS-P3-FullPrefix-20261106/proof/success/linked-closed17.spthy','OMS-P3-FullPrefix-20261106/proof/runs/09-linked-clean','external mathematics only; see mathematical theorem and Bridge mapping','manual mathematical review'),
'P3-GO':('OMS-P3-PrefixClosure-20261106/proof/models/linked-full-adj.spthy','OMS-P3-PrefixClosure-20261106/proof/runs/04-linked-full-adj','unfinished/not adopted; issuer-only successes do not close full prefix','none; do not repeat failed search without new design'),
'P3-DURABLE':('','','design only; no crash experiment','contract and implementation first'),
'P4-LOG':('OMS-Reproduction-20261104/baseline/models/tamarin/oms_p4_tlog.spthy','OMS-Reproduction-20261104/runs/tm-oms_p4_tlog-r1','E5 is two bundle structure observations, not compromise detection','none for formal; withheld fixture for Sigstore'),
'S-BUNDLE':('','','OMS-Followup-20261104/author-validation/summary.json; S1-S6 retained redacted verification logs','bundle/policy/fixture owner authorization required; fresh signing requires interactive OIDC; existing-bundle verify does not'),
'PERF':('OMS-Reproduction-20261104/generated','OMS-Reproduction-20261104/runs','47 groups x 10 recorded timing runs; not inference/CLI latency','none; local tools; runtime equality not promised')
}
newrows=[]
for row in index:
    model,log,obs,manual=config[row['claim_id']]
    mp=S/model if model else None
    queries=[]
    if mp and mp.is_file():
        text=mp.read_text(); queries=re.findall(r'lemma\s+(\w+)',text) if mp.suffix=='.spthy' else re.findall(r'^query\s+(.*?);',text,re.M)
    newrows.append({'claim_id':row['claim_id'],'claim':row['claim'],'model':rel(mp) if mp else '', 'lemma_or_query':'; '.join(queries) if queries else ('external theorem' if row['claim_id']=='P3-PREFIX' else 'not applicable / see recorded aggregate'),'log_directory':rel(S/log) if log else '', 'implementation_observation':obs,'evidence_entry':rel(S/row['evidence_package']/row['evidence_path']),'proof_level':row['proof_level'],'limits':row['scope_limit'],'manual_or_missing_prerequisite':manual,'this_turn':'static audit only; no old experiment rerun'})
writecsv(R/'claim-model-query-log-observation-limits.csv',newrows)

# Every recorded formal invocation gets model resolution, exact queries and logs.
runs=[]
for p in sorted(S.rglob('record.json')):
    r=json.loads(p.read_text()); cmd=r.get('command')
    if not cmd and (p.parent/'cmd.json').exists():cmd=json.loads((p.parent/'cmd.json').read_text())
    models=[]
    for x in cmd or []:
        if isinstance(x,str) and x.endswith(('.pv','.spthy')) and not x.startswith('-'):
            prefix='/home/user/workspace/'
            candidate=S/x[len(prefix):] if x.startswith(prefix) else p.parent/x
            if not candidate.exists() and (p.parent/'input.spthy').exists(): candidate=p.parent/'input.spthy'
            models.append(rel(candidate) if candidate.exists() else 'MISSING: '+x)
    results=r.get('results',r.get('statuses',[]))
    queries=[x.get('query','') if isinstance(x,dict) else x[0] for x in results]
    runs.append({'run':r.get('label',p.parent.name),'record':rel(p),'models':'; '.join(models),'queries':'; '.join(queries),'stdout':'; '.join(rel(x) for x in [p.parent/'stdout.log',p.parent/'stdout.txt'] if x.exists()),'stderr':'; '.join(rel(x) for x in [p.parent/'stderr.log',p.parent/'stderr.txt'] if x.exists()),'exit_code':r.get('exit_code',r.get('returncode')),'timeout':r.get('timeout'),'wall_seconds_unchanged':r.get('wall_s',r.get('elapsed_seconds')),'replay':'run.py --record '+rel(p)+' (dry-run first)' if models and not any(m.startswith('MISSING') for m in models) else 'manual / tool-info / non-formal; see README'})
writecsv(R/'case-run-model-index.csv',runs)
implementation=[]
base=S/'OMS-Reproduction-20261104'
with (base/'baseline/m6/m6_results.csv').open() as f:
    for n,row in enumerate(csv.DictReader(f)):
        implementation.append({'series':'E','case':row.get('id',''),'kind':'bundle structure observation' if row.get('id')=='E5' else 'accept/reject control','observation':json.dumps(row,ensure_ascii=False),'record':rel(base/'baseline/m6/m6_results.csv')+f'#row={n+2}','raw_logs':rel(base/'runs/cli-baseline/stdout.log'),'missing_prerequisite':'old private work omitted; recipe regenerates ephemeral keys; E4c/d require pinned dev CLI','limit':'not code execution or log monitoring evidence'})
o=json.loads((base/'loader-results.json').read_text())
for n,row in enumerate(o['records']):
    label=row.get('label','')
    logs=sorted((base/'loader-logs').glob(label+'.*'))
    implementation.append({'series':'L','case':label,'kind':'command/API observation','observation':json.dumps(row,ensure_ascii=False),'record':rel(base/'loader-results.json')+f'#records[{n}]','raw_logs':'; '.join(rel(p) for p in logs),'missing_prerequisite':'regenerate local ephemeral key and benign fixtures; model-signing and Tokenizers environments','limit':o.get('scope','')})
fs=S/'OMS-Completion-20261104/filesystem/run-005'
o=json.loads((fs/'results.json').read_text())
for n,row in enumerate(o['cases']):
    label=row.get('case','')
    observation=row.get('observation')
    implementation.append({'series':'FS-final','case':label,'kind':'deterministic fixture case','observation':json.dumps({'prediction':row.get('prediction'),'checks_passed':row.get('checks_passed')},ensure_ascii=False),'record':rel(fs/'results.json')+f'#cases[{n}]','raw_logs':rel(fs/'records-checkpoint.json')+'; '+rel(fs/'logs'),'missing_prerequisite':'Linux; adapter bindings; regenerate ephemeral key; not a supplied signing key','limit':o.get('scope','')})
author=S/'OMS-Followup-20261104/author-validation'
for row in json.loads((author/'summary.json').read_text())['independent_results']:
    label=row['test']
    implementation.append({'series':'S-independent','case':label,'kind':row['category'],'observation':json.dumps(row,ensure_ascii=False),'record':rel(author/'runs'/(label+'.json')),'raw_logs':'; '.join(rel(p) for p in sorted((author/'runs').glob(label+'.*log'))),'missing_prerequisite':'owner-authorized original bundle/model/policy withheld; existing verification needs no fresh OIDC login','limit':'redacted recorded verification, not signing/auth session reproduction; no monitoring/crash guarantee'})
writecsv(R/'implementation-case-index.csv',implementation)
print(json.dumps({'claims':len(newrows),'recorded_invocations':len(runs),'missing_model_rows':[x['record'] for x in runs if 'MISSING:' in x['models']],'adapter_created':True},ensure_ascii=False))
