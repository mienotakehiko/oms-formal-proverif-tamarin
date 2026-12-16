#!/usr/bin/env python3
"""OMS B3 extension 22-run read-only final audit (rev.2, 2026-11-07).

Removes a false positive in v1: '--output=.../proof.spthy' is NOT an input model.
Compares complete ordered query/quantifier/outcome sequences, validates genuine
input model against the immutable packaged source and new record SHA-256, and
checks recorded tool digests and required emitted proof/trace files. Never
starts a prover, modifies data, or exports raw logs or private keys.

Example:
 python3 -B OMS_B35_corrected_195_audit_v2.py \\
   --repo "$HOME/oms-cold-check/repo-B" \\
   --batch "$HOME/oms-extension-check/batch22" \\
   --out "$HOME/oms-extension-check/audit-195-v2-20261107"
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

TAM = re.compile(r'^  ([A-Za-z0-9_-]+) \((all-traces|exists-trace)\): (.*?)\s*$', re.M)
PV = re.compile(r'^Query (.+?) is (true|false|cannot be proved)\.$', re.M)
WARN = re.compile(r'WARNING|parse error|wellformedness check failed', re.I)
# These hashes are from the original pinned binary distribution audit; if the
# tools are rebuilt from source, report that as an explicit new condition.
TOOL_HASH = {
    '.spthy': '9d3fcbaa65aeea244cff5b8074338d129427161cc8b02e5aee72d30ee072acc9',
    '.pv': '5431d9e70552796a949673295f118aa11f7da5954abc4e4412e69b58e9e4d2a7',
}

def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verdicts(text):
    pv = [('PV', q.strip(), 'ProVerif query', v) for q, v in PV.findall(text)]
    tm = []
    for lemma, quantifier, raw in TAM.findall(text):
        status = ('verified' if raw.startswith('verified') else
                  'falsified' if raw.startswith('falsified') else
                  'analysis incomplete' if raw.startswith('analysis incomplete') else raw)
        tm.append(('Tamarin', lemma, quantifier, status))
    if pv and tm: raise ValueError('mixed_prover_patterns')
    return pv or tm

def eligible(row):
    return (not row['record'].startswith('sources/OMS-Reproduction-20261104/')
            and row['exit_code'] == '0' and row['timeout'].lower() == 'false'
            and not row['run'].startswith('version-')
            and '/author-runner-preflight/' not in row['record'])

def is_under(path, parent):
    return path == parent or path.is_relative_to(parent)

def audit_case(row, repo, batch):
    name = row['run']
    freshdir = batch/'runs'/name
    problems = []
    def flag(label):
        if label not in problems: problems.append(label)
    old_stdout = repo/row['stdout']
    fresh_stdout = freshdir/'stdout.log'
    fresh_stderr = freshdir/'stderr.log'
    fresh_record = freshdir/'record.json'
    old, fresh, record = [], [], None
    for p, tag in [(old_stdout,'historical_stdout_missing'),
                   (fresh_stdout,'new_stdout_missing'),
                   (fresh_stderr,'new_stderr_missing'),
                   (fresh_record,'new_record_missing')]:
        if not p.is_file(): flag(tag)
    if old_stdout.is_file():
        try: old=verdicts(old_stdout.read_text(encoding='utf-8',errors='replace'))
        except ValueError: flag('historical_parse_problem')
    if fresh_stdout.is_file():
        try: fresh=verdicts(fresh_stdout.read_text(encoding='utf-8',errors='replace'))
        except ValueError: flag('new_parse_problem')
    if fresh_record.is_file():
        try: record=json.loads(fresh_record.read_text(encoding='utf-8'))
        except (ValueError, OSError): flag('new_record_unreadable')
    if not old: flag('historical_verdicts_missing')
    if old!=fresh: flag('query_name_quantifier_or_verdict_mismatch')
    if fresh_stdout.is_file() and fresh_stderr.is_file():
        logs=fresh_stdout.read_text(encoding='utf-8',errors='replace')+'\n'+fresh_stderr.read_text(encoding='utf-8',errors='replace')
        if WARN.search(logs): flag('warning_or_parse_issue_review')

    expected_model = (repo/row['models']).resolve()
    if not is_under(expected_model, repo): flag('original_model_path_outside_repo')
    if not expected_model.is_file(): flag('original_model_missing')
    if record is not None:
        if record.get('mode')!='execute': flag('not_executed')
        if record.get('exit_code')!=0: flag('new_exit_nonzero')
        if record.get('timeout') is not False: flag('new_timeout')
        if record.get('record')!=row['record']: flag('record_reference_mismatch')
        argv=record.get('argv')
        if not isinstance(argv,list) or not argv or not all(isinstance(x,str) for x in argv):
            flag('argv_missing_or_invalid');argv=[]
        # CRITICAL V2 FIX: executable options such as '--output=proof.spthy'
        # are output destinations, NOT input-model arguments.
        model_args=[x for x in argv[1:] if not x.startswith('-') and Path(x).suffix in ('.pv','.spthy')]
        if len(model_args)!=1: flag('input_model_argument_count_not_one')
        else:
            model_path=Path(model_args[0])
            if not model_path.is_absolute(): model_path=(freshdir/model_path)
            model_path=model_path.resolve()
            if not model_path.is_file(): flag('actual_model_not_found')
            else:
                if expected_model.is_file() and model_path!=expected_model:
                    flag('input_model_not_fixed_repo_source')
                actual_sha=sha256(model_path)
                if actual_sha!=record.get('model_sha256'):
                    flag('recorded_model_sha256_mismatch')
                if expected_model.is_file() and actual_sha!=sha256(expected_model):
                    flag('fixed_model_sha256_mismatch')
                if (expected_sha:=TOOL_HASH.get(model_path.suffix)) is None:
                    flag('unknown_model_suffix')
                else:
                    if record.get('tool_sha256')!=expected_sha:
                        flag('fixed_tool_sha256_mismatch')
        if argv:
            tool=Path(argv[0]);
            if not tool.is_file(): flag('recorded_tool_file_missing')
            elif record.get('tool_sha256')!=sha256(tool): flag('tool_file_sha256_mismatch')
            if any(x.startswith('--output=') for x in argv) and not (freshdir/'proof.spthy').is_file():
                flag('new_proof_file_missing')
            if any(x.startswith('--output-json=') for x in argv) and not (freshdir/'traces.json').is_file():
                flag('new_traces_file_missing')
    else:
        flag('record_not_available')
    counts=Counter(x[-1] for x in fresh)
    return {
        'run':name,
        'pass':not problems,
        'verdict_sequence_match':bool(old) and old==fresh,
        'historical_query_count':len(old), 'new_query_count':len(fresh),
        'verified':counts['verified'], 'falsified':counts['falsified'],
        'analysis_incomplete':counts['analysis incomplete'],
        'pv_true':counts['true'], 'pv_false':counts['false'],
        'errors':';'.join(problems),
    }

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,required=True)
    parser.add_argument('--batch',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    repo=args.repo.expanduser().resolve()
    batch=args.batch.expanduser().resolve()
    out=args.out.expanduser().resolve()
    index=repo/'case-run-model-index.csv'
    if not index.is_file(): parser.error('Cannot find package index')
    if not batch.is_dir(): parser.error('Cannot find batch22 results directory')
    if out.exists(): parser.error('Output directory already exists; supply a NEW name')
    if is_under(out,repo) or is_under(out,batch):
        parser.error('Output cannot be created inside source repository or batch22')
    with index.open(encoding='utf-8',newline='') as f:
        selected=[r for r in csv.DictReader(f) if eligible(r)]
    if len(selected)!=22: parser.error(f'Expected 22 selected runs; saw {len(selected)}')
    results=[audit_case(r,repo,batch) for r in selected]
    oldcount=sum(r['historical_query_count'] for r in results)
    newcount=sum(r['new_query_count'] for r in results)
    verdict_all=oldcount==195 and newcount==195 and all(r['verdict_sequence_match'] for r in results)
    allpass=verdict_all and all(r['pass'] for r in results)
    summary={
        'audit_version':'v2',
        'purpose':'full 22-run B3 extension audit; read-only; no prover execution',
        'selected_runs':22, 'expected_historical_verdict_rows':oldcount,
        'actual_new_verdict_rows':newcount,
        'all_verdict_sequences_match':verdict_all,
        'all_inputs_and_outputs_verified':allpass,
        'all_pass':allpass,
        'passed_runs':sum(r['pass'] for r in results),
        'failed_runs':[r['run'] for r in results if not r['pass']],
        'verified_rows':sum(r['verified'] for r in results),
        'falsified_rows':sum(r['falsified'] for r in results),
        'analysis_incomplete_rows':sum(r['analysis_incomplete'] for r in results),
        'pv_true_rows':sum(r['pv_true'] for r in results),
        'pv_false_rows':sum(r['pv_false'] for r in results),
        'cases':results,
        'interpretation':'MATCH is only historical verdict reproduction. Incomplete/falsified results are not proof successes.',
    }
    out.mkdir(parents=True,exist_ok=False)
    (out/'B35_audit_v2.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with (out/'B35_audit_v2.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0]));writer.writeheader();writer.writerows(results)
    print('Selected runs:',22)
    print('Historical query entries:',oldcount,'(expected: 195)')
    print('New query entries:',newcount,'(expected: 195)')
    print('Full ordered verdict comparison:', 'PASS' if verdict_all else 'FAIL')
    print('Falsified:',summary['falsified_rows'],'Analysis incomplete:',summary['analysis_incomplete_rows'])
    print('Runs with complete checks:',summary['passed_runs'],'/ 22')
    print('FINAL:', 'PASS' if allpass else 'NEEDS_REVIEW')
    if not allpass:
        print('Case-level diagnostic reasons are in B35_audit_v2.csv')
        sys.exit(2)

if __name__=='__main__':
    main()
