#!/usr/bin/env python3
"""Static integration of Direct evidence; excludes binaries; no experiments."""
from pathlib import Path
import csv,hashlib,json,re
R=Path(__file__).resolve().parent
SRC=R.parents[1]/'OMS-P3-Direct-20261106'
D=R/'direct-proof'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,o):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def csvwrite(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
ledger=[];excluded=[]
for p in sorted(SRC.rglob('*')):
    rel=p.relative_to(SRC)
    if not p.is_file():continue
    if p.is_symlink() or any(x in rel.parts for x in ['binaries','__pycache__']) or p.suffix not in ['.py','.spthy','.json','.txt','.md','.csv','.diff']:
        excluded.append({'path':str(rel),'reason':'binary/cache/symlink/non-allowlisted format'});continue
    b=p.read_bytes()
    assert b'PRIVATE KEY-----' not in b and not b.startswith((b'\x7fELF',b'MZ',b'PK\x03\x04'))
    b.decode('utf-8')
    target=D/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(b)
    ledger.append({'source':str(p.relative_to(R.parents[1])),'path':str(target.relative_to(R)),'source_sha256':sha(p),'sha256':sha(target),'transformation':'byte-identical'})
save(R/'provenance/direct-copy-ledger.json',ledger);save(R/'provenance/direct-exclusions.json',excluded)
status=json.loads((D/'status.json').read_text());runs=[];pins={}
for p in sorted((D/'runs').glob('*/record.json')):
    o=json.loads(p.read_text());inp=p.parent/'input.spthy';proof=p.parent/'proof.spthy'
    parsed=[list(x) for x in re.findall(r'^\s*(\w+) \((all-traces|exists-trace)\):\s*(.*?)\s*$',(p.parent/'stdout.txt').read_text(),re.M)]
    assert parsed==o['statuses'] and sha(inp)==o['input_sha256'] and sha(proof)==o['proof_sha256']
    assert o['returncode']==0 and not o['timeout'] and o['queries']=='ALL'
    assert [x[0] for x in parsed]==o['expected'] and all(x[2].startswith('verified') for x in parsed)
    assert not re.search(r'\b(sorry|admit)\b',proof.read_text())
    runs.append({'run':o['label'],'record':str(p.relative_to(R)),'input':str(inp.relative_to(R)),'proof':str(proof.relative_to(R)),'queries':len(parsed),'wall_seconds_unchanged':o['elapsed_seconds'],'all_closed_static':True})
    if 'final-clean' in o['label']:
        key='linked' if 'linked' in o['label'] else 'succ'
        model=D/'models'/f'{key}-final-clean.spthy'
        assert sha(model)==o['input_sha256']==status['models'][key]['model_sha256']
        text=model.read_text()
        assert len(re.findall(r'^lemma\s+',text,re.M))==21
        assert not re.search(r'^\s*(by\b|sorry\b|SOLVED\b|simplify\b|case\s+)',text,re.M)
        assert sum(x[1]=='all-traces' for x in parsed)==20 and sum(x[1]=='exists-trace' for x in parsed)==1
        pins[key]={'model':str(model.relative_to(D)),'sha256':sha(model),'queries':o['expected'],'historical_record':str(p.relative_to(D)),'historical_proof_sha256':sha(proof)}
assert len(runs)==7 and set(pins)=={'linked','succ'}
assert abs(sum(x['wall_seconds_unchanged'] for x in runs)-status['proof_wall_seconds_total'])<1e-9
save(D/'input-pins.json',pins)
save(R/'qa/direct-static-check.json',{'runs':runs,'attempts':7,'raw_wall_sum':sum(x['wall_seconds_unchanged'] for x in runs),'latest_final_clean':pins,'source_and_copy_hashes_match':all(sha(R.parents[1]/x['source'])==x['source_sha256']==sha(R/x['path']) for x in ledger),'parent_independent_audit':'pending; not represented as completed','bound_semantics_audit':'pending parent audit; bound retained as recorded, not a trace-length/session restriction claim','author_rerun_performed':False,'prover_executed_this_turn':False})
csvwrite(R/'direct-proof-run-index.csv',runs)
# Attach parent static audit verbatim; do not alter raw Direct report/dependencies/logs.
audit_ledger=[]
for name in ['direct-proof-independent-audit.md','tool-provenance-addendum.json']:
    p=R.parent/name;target=D/'audit'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
    audit_ledger.append({'source':str(p.relative_to(R.parents[1])),'path':str(target.relative_to(R)),'source_sha256':sha(p),'sha256':sha(target),'transformation':'byte-identical'})
save(R/'provenance/direct-independent-audit-ledger.json',audit_ledger)
check=json.loads((R/'qa/direct-static-check.json').read_text())
check.update(parent_independent_audit='completed static independent audit; no blocking issue found within scope; not independent prover replay',bound_semantics_audit='saved help states proof depth bound, not a 24-update/transition/session limit; same-hash help provenance and pristine source build not certified',independent_audit_path='direct-proof/audit/direct-proof-independent-audit.md',raw_record_explanations='direct-proof/AUDIT-ADDENDUM.md')
save(R/'qa/direct-static-check.json',check)
# Preserve former navigation as historical; leave original supporting source untouched.
p=R/'claim-model-query-log-observation-limits.csv'
rows=list(csv.DictReader(p.open()))
rows=[x for x in rows if not x['claim_id'].startswith('P3-GO-LATEST21')]
for row in rows:
    if row['claim_id'] in ['P3-GO','P3-GO-HISTORICAL']:
        row['claim_id']='P3-GO-HISTORICAL';row['proof_level']='historical unfinished search; superseded by recorded latest21';row['limits']='Historical PrefixClosure only; not current latest21 status'
    if row['claim_id']=='P3-PREFIX':row['limits']='Historical external mathematical proof; latest direct G/O recorded separately; no implementation refinement'
for key in ['linked','succ']:
    row={k:'' for k in rows[0]}
    row.update(claim_id='P3-GO-LATEST21-'+key.upper(),claim='Direct G/O recorded success in '+key+'; independent static audit completed without blocking issue',model='direct-proof/'+pins[key]['model'],lemma_or_query='; '.join(pins[key]['queries']),log_directory='direct-proof/runs/'+('06-linked-final-clean' if key=='linked' else '07-succ-final-clean'),implementation_observation='none; formal evidence only',evidence_entry='direct-proof/status.json',proof_level='recorded ALL 21/21 verified; independent static consistency audit completed; no independent rerun',limits='20 all-traces + 1 exists-trace; proof-depth bound not trace bound; no implementation/crash/fork/key-compromise/refinement guarantee; build-source audit not certified',manual_or_missing_prerequisite='external Tamarin/Maude; author rerun not performed',this_turn='static audit only; clean input hashes pinned; no prover run')
    rows.append(row)
csvwrite(p,rows)
print(json.dumps({'direct_copied':len(ledger),'runs':7,'latest_models':2,'claims':len(rows),'parent_audit':'completed static; no blocker','author_rerun':False},ensure_ascii=False))
