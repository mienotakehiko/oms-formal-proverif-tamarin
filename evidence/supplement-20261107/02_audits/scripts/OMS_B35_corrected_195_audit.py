#!/usr/bin/env python3
"""Read-only OMS B3-5 audit: compare EVERY query, including Tamarin falsified.

Usage (in Ubuntu/WSL):
python3 -B OMS_B35_corrected_195_audit.py \
  --repo "$HOME/oms-cold-check/repo-B" \
  --batch "$HOME/oms-extension-check/batch22" \
  --out "$HOME/oms-extension-check/audit-195"

Requires ORIGINAL package case-run-model-index.csv, the 22 historical stdout files,
and locally generated batch22/runs/*/{stdout.log,stderr.log,record.json}.
Does not execute a verifier, modify original files, copy raw logs, or export keys.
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

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_verdicts(text):
    """Only summary lines, with falsified - found trace deliberately included."""
    pv = [("PV", query.strip(), "ProVerif query", v) for query, v in PV.findall(text)]
    tm = []
    for lemma, quantifier, v in TAM.findall(text):
        status = ('verified' if v.startswith('verified') else
                  'falsified' if v.startswith('falsified') else
                  'analysis incomplete' if v.startswith('analysis incomplete') else v)
        tm.append(("Tamarin", lemma, quantifier, status))
    if pv and tm:
        raise ValueError('Both ProVerif and Tamarin result patterns in one stdout')
    return pv or tm

def eligible(row):
    return (not row['record'].startswith('sources/OMS-Reproduction-20261104/')
            and row['exit_code'] == '0' and row['timeout'].lower() == 'false'
            and not row['run'].startswith('version-')
            and '/author-runner-preflight/' not in row['record'])

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--batch', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    repo, batch, out = (p.expanduser().resolve() for p in (a.repo, a.batch, a.out))
    index = repo / 'case-run-model-index.csv'
    if not index.is_file(): ap.error('Cannot find original package index: ' + str(index))
    if not batch.is_dir(): ap.error('Cannot find batch22 directory: ' + str(batch))
    if out.exists(): ap.error('Output already exists. Choose a NEW --out; never overwrite old audit.')
    if out == repo or out.is_relative_to(repo) or out.is_relative_to(batch):
        ap.error('Output must be outside source repository and existing batch results')
    with index.open(encoding='utf-8', newline='') as f:
        selected = [r for r in csv.DictReader(f) if eligible(r)]
    if len(selected) != 22:
        ap.error(f'Expected 22 selected historical-completed records, got {len(selected)}')
    assessments = []
    for row in selected:
        name = row['run']
        oldstdout = repo / row['stdout']
        newdir = batch / 'runs' / name
        problems = []
        old = []
        fresh = []
        record = {}
        old_err = ''
        new_err = ''
        if not oldstdout.is_file(): problems.append('original_stdout_missing')
        else:
            try: old = read_verdicts(oldstdout.read_text(errors='replace'))
            except ValueError as e: problems.append('original_parse:' + str(e))
        if not (newdir / 'stdout.log').is_file(): problems.append('new_stdout_missing')
        else:
            try: fresh = read_verdicts((newdir / 'stdout.log').read_text(errors='replace'))
            except ValueError as e: problems.append('new_parse:' + str(e))
        if not (newdir / 'record.json').is_file(): problems.append('new_record_missing')
        else:
            try: record = json.loads((newdir / 'record.json').read_text())
            except (OSError, ValueError): problems.append('new_record_unreadable')
        if (newdir/'stderr.log').is_file():new_err=(newdir/'stderr.log').read_text(errors='replace')
        else:problems.append('new_stderr_missing')
        if not old: problems.append('original_queries_missing')
        if old != fresh:problems.append('query_name_quantifier_or_verdict_mismatch')
        if record:
            if record.get('exit_code') != 0:problems.append('new_exit_nonzero')
            if record.get('timeout') is not False:problems.append('new_timeout')
            if record.get('mode') != 'execute':problems.append('not_an_executed_run')
            if record.get('record') != row['record']:problems.append('record_reference_mismatch')
            actual_model = [Path(v) for v in record.get('argv',[]) if isinstance(v,str) and v.endswith(('.spthy','.pv'))]
            if len(actual_model) != 1 or not actual_model[0].is_file():problems.append('model_file_missing')
            elif digest(actual_model[0]) != record.get('model_sha256'):problems.append('model_sha256_mismatch')
        if (newdir / 'stdout.log').is_file() and WARN.search((newdir / 'stdout.log').read_text(errors='replace')+'\n'+new_err):
            problems.append('warning_or_parse_issue_review')
        counts=Counter(x[-1] for x in fresh)
        assessments.append({'run':name,'pass':not problems,'old_query_count':len(old),
                            'new_query_count':len(fresh),
                            'verified':counts['verified'],'falsified':counts['falsified'],
                            'analysis_incomplete':counts['analysis incomplete'],
                            'pv_true':counts['true'],'pv_false':counts['false'],
                            'errors':';'.join(problems)})
    expected = sum(r['old_query_count'] for r in assessments)
    found = sum(r['new_query_count'] for r in assessments)
    summary = {'kind':'read-only corrected complete B3 extension replay audit',
               'selected_runs':len(selected),'expected_old_query_count':expected,
               'actual_new_query_count':found,
               'all_pass':all(r['pass'] for r in assessments) and expected == 195 and found == 195,
               'failed_runs':[r['run'] for r in assessments if not r['pass']],
               'count_falsified':sum(r['falsified'] for r in assessments),
               'count_analysis_incomplete':sum(r['analysis_incomplete'] for r in assessments),
               'cases':assessments,
               'scope':'full verdict-category comparison; not equivalence or all-lemma proof'}
    out.mkdir(parents=True, exist_ok=False)
    (out/'B35_corrected_audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with (out/'B35_corrected_audit.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(assessments[0]));w.writeheader();w.writerows(assessments)
    print('Selected runs:',len(selected))
    print('Historical query entries:',expected,'(expected: 195)')
    print('New query entries:',found,'(expected: 195)')
    print('Falsified:',summary['count_falsified'],'Analysis incomplete:',summary['count_analysis_incomplete'])
    print('FINAL:', 'PASS' if summary['all_pass'] else 'NEEDS_REVIEW')
    print('Audit outputs:',out)
    if not summary['all_pass']:sys.exit(2)
if __name__=='__main__':main()
