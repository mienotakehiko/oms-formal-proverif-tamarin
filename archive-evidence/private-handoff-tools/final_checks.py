#!/usr/bin/env python3
"""Static plan, source-preservation and relocation checks; never execute a prover."""
import collections,csv,hashlib,importlib.util,json,shutil,subprocess,sys,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent
W=R.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj):
    (R/'qa'/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
spec=importlib.util.spec_from_file_location('replay',R/'run.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
plans=[];unexpected=[];nonformal=[]
for p in sorted((R/'sources').rglob('record.json')):
    try:
        rec,cmd,model,limit=mod.plan(p,'proverif','tamarin-prover','maude',Path('/reviewer/new-output'))
        plans.append({'record':str(p.relative_to(R)),'model':str(model.relative_to(R)),'model_sha256':sha(model),'limit':limit,'argv_contains_old_root':any('/home/user/workspace/' in x and str(R) not in x for x in cmd)})
        if not limit or plans[-1]['argv_contains_old_root']: unexpected.append(plans[-1])
    except ValueError as e:
        if str(e).startswith('Only single-model') or str(e)=='No recorded argv available':nonformal.append({'record':str(p.relative_to(R)),'reason':str(e)})
        else:unexpected.append({'record':str(p.relative_to(R)),'error':str(e)})
save('formal-plan-check.json',{'formal_plans':len(plans),'nonformal_or_version_records':nonformal,'unexpected':unexpected,'records':plans,'execution':'dry planning only'})
ledger=json.loads((R/'provenance/copy-ledger.json').read_text())
bad=[];changed=[]
for row in ledger:
    if sha(W/row['source'])!=row['source_sha256']:bad.append({'path':row['source'],'kind':'source hash changed since selection'})
    if sha(R/row['path'])!=row['sha256']:bad.append({'path':row['path'],'kind':'copied hash changed'})
    if row['source_sha256']!=row['sha256']:changed.append({'path':row['path'],'reason':row['transformation']})
save('copy-source-integrity.json',{'compared':len(ledger),'mismatches':bad,'email_redacted_copies':changed,'note':'Source hashes taken at selection and read again now; no claim of pre-turn global tree snapshot. No source write operations are performed.'})

# Validate every explicit CSV path and the model hash manifest.
paths=[]
with (R/'claim-model-query-log-observation-limits.csv').open() as f:
    claims=list(csv.DictReader(f))
for row in claims:
    for key in ['model','log_directory','evidence_entry']:
        if row[key] and not (R/row[key]).exists():paths.append({'claim':row['claim_id'],'field':key,'missing':row[key]})
manifest=json.loads((R/'sources/OMS-Reproduction-20261104/model-manifest.json').read_text())
manifest_bad=[]
for row in manifest:
    p=R/'sources/OMS-Reproduction-20261104'/row['path']
    if not p.exists() or sha(p)!=row['sha256']:manifest_bad.append(row['path'])
save('navigation-check.json',{'claims':len(claims),'path_errors':paths,'baseline_model_manifest_entries':len(manifest),'manifest_mismatches':manifest_bad})

# A real copy under a different root, not a symlink and not an original-root fallback.
with tempfile.TemporaryDirectory(prefix='relocated-',dir=R/'qa') as temp:
    new=Path(temp)/'reviewer-package'
    shutil.copytree(R,new,ignore=shutil.ignore_patterns('qa','delivery','inventory.json','SHA256SUMS'))
    commands=[['run.py','--help'],['adapters/filesystem_runner.py','--help'],['direct_runner.py','--help'],['direct_runner.py'],['qa.py','--out',str(Path(temp)/'audit/aggregate.json')],['run.py','--record','sources/OMS-P3-FullPrefix-20261106/proof/runs/09-linked-clean/record.json']]
    results=[]
    for argv in commands:
        p=subprocess.run([sys.executable,'-B',*argv],cwd=new,capture_output=True,text=True)
        results.append({'command':argv,'exit_code':p.returncode,'stdout':p.stdout.replace(str(new),'[RELOCATED_PACKAGE]').replace(str(temp),'[TEMP]'),'stderr':p.stderr.replace(str(new),'[RELOCATED_PACKAGE]').replace(str(temp),'[TEMP]')})
    reloc=json.loads((Path(temp)/'audit/aggregate.json').read_text())
    assert all(p['exit_code']==0 for p in results)
save('relocation-check.json',{'copied_to_different_root':True,'temporary_copy_removed':True,'no_prover_executed':True,'results':results,'aggregate_relocated_match':reloc['all_verdicts_exact_row_multiset_match'] and reloc['all_measurement_fields_match']})
assert not bad and not unexpected and not paths and not manifest_bad
print(json.dumps({'formal_plans':len(plans),'nonformal_version':len(nonformal),'copied_sources_checked':len(ledger),'redacted_copies':len(changed),'source_or_copy_mismatches':len(bad),'navigation_errors':len(paths),'model_manifest_mismatches':len(manifest_bad),'relocated_qa':True},ensure_ascii=False,indent=2))
