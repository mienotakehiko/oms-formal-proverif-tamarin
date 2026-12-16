#!/usr/bin/env python3
"""Read-only audit cross-check; no prover/script execution or original-file writes."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parent
D=R/'direct-proof'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
parent_provenance=R.parent/'tool-provenance-addendum.json'
provenance_copy=R/'provenance/tool-provenance-addendum.json'
provenance_copy.write_bytes(parent_provenance.read_bytes())
tool_provenance=json.loads(provenance_copy.read_text())
assert sha(parent_provenance)==sha(provenance_copy)
assert tool_provenance['archive_sha256']=='201be06f469e47cff554df6ca93db8366fc2c69d70c61fcbd1370a1074b469c6'
assert tool_provenance['matches_retained_download_manifest'] and tool_provenance['binary_matches_archive_member']
ledger=json.loads((R/'provenance/direct-copy-ledger.json').read_text())+json.loads((R/'provenance/direct-independent-audit-ledger.json').read_text())
bad=[x['path'] for x in ledger if sha(R/x['path'])!=x['sha256'] or sha(R.parents[1]/x['source'])!=x['source_sha256']]
checks=[]
deps=json.loads((D/'evidence/dependencies.json').read_text())
for key,run in [('linked','06-linked-final-clean'),('succ','07-succ-final-clean')]:
    proof=(D/'runs'/run/'proof.spthy').read_text();err=(D/'runs'/run/'stderr.txt').read_text()
    rec=json.loads((D/'runs'/run/'record.json').read_text())
    blocks=dict(re.findall(r'lemma\s+(\w+)(.*?)(?=\nlemma |\n/\* All wellformedness|\nend\b)',proof,re.S))
    sources={name:{'metadata_null':next(x for x in deps[key]['entries'] if x['lemma']==name)['induction_hypothesis'] is None,'proof_induction':bool(re.search(r'\binduction\b',blocks[name]))} for name in ['key_secret','signature_origin']}
    item={'model':key,'sources':sources,'G_induction':bool(re.search(r'\binduction\b',blocks['prefix_all_earlier'])),'O_simplify':bool(re.search(r'\bsimplify\b',blocks['prefix_order_exact'])),'git_in_final_proof':'82780bbaf3328a45f624ddb41e51bf75425f851c' in proof,'explicit_maude':any(x.startswith('--with-maude=') for x in rec['command']),'stderr_maude_checks_ok':'3.5.1' in err and 'OK' in err,'record_exit_zero':rec['returncode']==0}
    assert all(all(x.values()) for x in sources.values()) and all(v for k,v in item.items() if k not in ['model','sources'])
    checks.append(item)
version_failure='Maude is not installed' in (D/'evidence/tamarin-version.txt').read_text()
plot=R.parent/'plot_analysis_cost.py';text=plot.read_text()
preferred="source=R/'reproduction/sources/OMS-Reproduction-20261104/measurements.csv'" in text
csvpath=R/'sources/OMS-Reproduction-20261104/measurements.csv'
assert not bad and version_failure and preferred and csvpath.exists()
report={'raw_and_audit_files_hash_checked':len(ledger),'hash_mismatches':bad,'standalone_version_maude_failure_preserved':version_failure,'final_proof_checks':checks,'figure_input':{'parent_script':'plot_analysis_cost.py','script_sha256_read_only':sha(plot),'preferred_packaged_csv':'sources/OMS-Reproduction-20261104/measurements.csv','preferred_path_verified':preferred,'csv_sha256':sha(csvpath),'script_executed':False,'script_or_figures_edited':False},'static_independent_audit':'completed; no blocker within stated scope','author_or_independent_prover_rerun':False}
report['parent_tool_provenance']={'source':'../tool-provenance-addendum.json','copy':'provenance/tool-provenance-addendum.json','source_and_copy_sha256':sha(provenance_copy),'byte_identical':True,'archive_sha256':tool_provenance['archive_sha256'],'parent_confirmed_binary_sha256':'9d3fcbaa65aeea244cff5b8074338d129427161cc8b02e5aee72d30ee072acc9','attribution':'Parent static archive/member check; no new prover execution; archive binary already carries dirty marker; no pristine source-build certification'}
(R/'qa/audit-addendum-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
