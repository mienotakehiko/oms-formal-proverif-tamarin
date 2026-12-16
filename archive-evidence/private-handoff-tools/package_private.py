#!/usr/bin/env python3
"""Freeze a PRIVATE handoff, verify inventory/ZIP; no publish or network."""
import csv,hashlib,json,zipfile
from pathlib import Path
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def candidates():
    return sorted(p for p in R.rglob('*') if p.is_file() and p.relative_to(R).parts[0]!='delivery' and p.name not in ['inventory.json','SHA256SUMS'])
def main():
    aggregate=json.loads((R/'qa/aggregate.json').read_text())
    security=json.loads((R/'qa/security-scan.json').read_text())
    plans=json.loads((R/'qa/formal-plan-check.json').read_text())
    integrity=json.loads((R/'qa/copy-source-integrity.json').read_text())
    relocation=json.loads((R/'qa/relocation-check.json').read_text())
    assert not security['findings'] and not security['manual_review'] and not security['python_ast_errors']
    assert not integrity['mismatches'] and not plans['unexpected'] and relocation['aggregate_relocated_match']
    p3={}
    for name in ['OMS-P3-FullPrefix-20261106','OMS-P3-PrefixClosure-20261106']:
        records=[json.loads(p.read_text()) for p in sorted((R/'sources'/name/'proof/runs').glob('*/record.json'))]
        p3[name]={'saved_attempts':len(records),'wall_seconds_sum_from_raw':sum(x['elapsed_seconds'] for x in records),'timeout_count':sum(x['timeout'] for x in records),'note':'No rerun; all failed/unfinished attempts retained; count not added to baseline measurements'}
    report={'date':'2026-11-06','handoff':'private archive; not publication; no external repository/DOI','work_scope':'only new reproduction directory; no manuscript/figure edits','baseline':{k:aggregate[k] for k in ['baseline_run_records','baseline_verdict_rows','baseline_measurement_groups','all_verdicts_exact_row_multiset_match','all_measurement_fields_match','all_generated_match','total_selected_record_json']},'source_preservation':{'compared':integrity['compared'],'mismatches':len(integrity['mismatches']),'email_redacted_copies':len(integrity['email_redacted_copies'])},'formal_plan_checks':{'resolved':plans['formal_plans'],'nonformal_version_records':len(plans['nonformal_or_version_records']),'prover_executed':False},'relocation_passed':True,'secret_scan':{'result':'no candidate secrets or forbidden files detected','files_scanned':security['files_scanned'],'findings':0,'unresolved_manual_reviews':0,'limitation':security['limitations']},'p3':p3,'remaining_conditions':['Install and version/hash-check external provers/Maude/GNU time; no shipped binaries or venvs','Implementation replay requires isolated environments and newly generated ephemeral local keys; adapters only statically/help tested','E4c/d require separate pinned commit CLI; normal 1.1.1 alone skips those cases','Sigstore cryptographic replay needs separately authorized withheld bundle/model/expected identity+issuer; no one-command full reproduction','Fresh signing requires owner/CI OIDC interaction; verifying an existing authorized bundle does not require fresh login but may require network trust retrieval','Direct full-prefix coverage/order machine closure and concrete crash/refinement remain unfinished or design only','No public URL or DOI created; approved confidential reviewer delivery and rights review remain necessary'],'inventory_convention':'inventory.json and SHA256SUMS exclude themselves and delivery/ to avoid circular hashes. Outer ZIP hash in delivery/archive-report.json.'}
    save(R/'qa/final-report.json',report)
    direct=json.loads((R/'qa/direct-static-check.json').read_text())
    report['direct_latest21']=direct
    report['baseline']['selected_record_count_scope']='532 under historical sources/ only; latest direct-proof/ has 7 additional saved runs, listed separately'
    report['remaining_conditions']=[x for x in report['remaining_conditions'] if not x.startswith('Direct full-prefix')]
    report['audit_completion']={'independent_static_audit':'completed; no blocking issue within scope','bound_semantics_audit':'completed; proof-search depth bound, not a trace/update/session limit','author_rerun_performed':False,'independent_prover_rerun_performed':False}
    report['remaining_conditions'].append('Author/independent prover replay not performed; pristine source build and concrete implementation/crash refinement are not certified. Independent static audit and bound semantics audit are completed, not pending conditions')
    report['audit_addendum_qa']=json.loads((R/'qa/audit-addendum-check.json').read_text())
    save(R/'qa/final-report.json',report)
    # Re-scan including this report, before freezing any hashes.
    from security_scan import scan
    scanresult=scan();assert not scanresult['findings'] and not scanresult['manual_review'] and not scanresult['python_ast_errors']
    save(R/'qa/security-scan.json',scanresult)
    entries=[{'path':str(p.relative_to(R)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in candidates()]
    save(R/'inventory.json',{'files':len(entries),'total_bytes':sum(x['bytes'] for x in entries),'excludes':['inventory.json','SHA256SUMS','delivery/'],'entries':entries})
    (R/'SHA256SUMS').write_text(''.join(x['sha256']+'  '+x['path']+'\n' for x in entries))
    for row in entries:assert sha(R/row['path'])==row['sha256']
    out=R/'delivery';out.mkdir(exist_ok=True)
    archive=out/'OMS-MajorRevision-20261106-Reproduction-Private.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for p in [*candidates(),R/'inventory.json',R/'SHA256SUMS']:
            z.write(p,'reproduction/'+str(p.relative_to(R)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for row in entries:
            assert hashlib.sha256(z.read('reproduction/'+row['path'])).hexdigest()==row['sha256']
        archived_files=len(z.namelist())
    result={'archive':archive.name,'bytes':archive.stat().st_size,'sha256':sha(archive),'inventory_sha256':sha(R/'inventory.json'),'sha256sums_sha256':sha(R/'SHA256SUMS'),'inventory_files':len(entries),'archived_files_including_inventory_and_sums':archived_files,'zip_crc_and_all_entry_hashes_verified':True,'officially_published':False}
    save(out/'archive-report.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
