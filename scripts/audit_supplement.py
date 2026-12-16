#!/usr/bin/env python3
"""OMS supplement: independent, read-only byte/text audit (stdlib only).

Usage:
  python3 -B audit_supplement.py --root RECEIVED_EVIDENCE \
    --baseline PREVIOUS_GITHUB_REPRODUCTION --out NEW_REPORT.json
  python3 -B audit_supplement.py --root RELOCATED_DERIVATIVE \
    --baseline RELOCATED_BASELINE --mode public-derived --out NEW_REPORT.json

Only --out is written (exclusive create, never overwrite). No attachment is
imported/executed; no subprocess, verifier, CLI experiment or network is used.
--root denotes the evidence directory containing 01_extension22, not its parent.
Keep this relative layout when relocating. A missing/redacted component is
reported as unavailable, never filled from old results. Returned JSON is a new
independent calculation, not a verbatim regeneration of the first audit report.

IMPORTANT: originalhash/recorded SHA checks against original bytes are valid
ONLY for raw data. An actual redaction/conversion changes SHA-256. In
public-derived mode recorded/original SHA comparisons are NOT APPLICABLE;
current-byte hashes, current SHA256SUMS and verdict recounts are separate checks.
This mode flag is an operator declaration, not an authentication mechanism.
Neither mode establishes historical execution authenticity or crypto validity.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import sys

VERSION = '1.0'
LIMITATIONS = [
    '保存バイト列の整合性監査のみ。新規prover/CLI実験、署名再検証、第三者crypto認定ではない。',
    'rawでのみ原本記録hashとの照合が成立。公開変換後の独立再集計と原本hash検査を区別する。',
    '公開派生物で欠けたログ・モデルは利用不可と報告し、旧結果で代用しない。',
    '記録tool hashは固定値との文字列比較のみ。実行バイナリや過去の絶対パスの現物は検証しない。',
    '反例・未完・PV falseを証明成功と数えない。探索時間・手順数は順序付きカテゴリ比較から除外。',
    'Eの新規実行、B1新規OS独立性、外部副作用の不存在は記録だけでは認定しない。',
    '秘密鍵・bundleは読まず転記しない。出力にも生コマンド・生ログ・環境変数値は含めない。',
]


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def safe(root, relative):
    p = Path(relative)
    if p.is_absolute() or '..' in p.parts:
        raise ValueError('unsafe_relative_path')
    q = (root / p).resolve()
    if not q.is_relative_to(root):
        raise ValueError('path_outside_input_root')
    return q


def txt(p):
    return p.read_text(encoding='utf-8', errors='replace')


def load(p):
    return json.loads(txt(p))


def rows(p):
    with p.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def snapshot(root):
    result = {}
    for p in sorted(root.rglob('*')):
        st = p.lstat()
        rel = str(p.relative_to(root))
        if p.is_symlink():
            result[rel] = {'symlink': os.readlink(p), 'mtime_ns': st.st_mtime_ns}
        elif p.is_file():
            result[rel] = {'sha256': sha(p), 'size': st.st_size,
                           'mtime_ns': st.st_mtime_ns, 'mode': st.st_mode}
    return result


def verdicts(p):
    result = []
    for number, line in enumerate(txt(p).splitlines(), 1):
        m = re.fullmatch(r'  ([A-Za-z0-9_-]+) \((all-traces|exists-trace)\): (.+?)\s*', line)
        if m:
            name, quant, raw = m.groups()
            verdict = next((v for v in ('verified', 'falsified', 'analysis incomplete')
                            if raw.startswith(v)), 'unrecognized')
            result.append({'lemma': name, 'quantifier': quant, 'verdict': verdict,
                           'line': number, 'tool': 'Tamarin'})
        m = re.fullmatch(r'Query (.+?) is (true|false|cannot be proved)\.', line)
        if m:
            result.append({'lemma': m[1].strip(), 'quantifier': 'ProVerif query',
                           'verdict': m[2], 'line': number, 'tool': 'ProVerif'})
    return result


def seq(v):
    return [(x['lemma'], x['quantifier'], x['verdict']) for x in v]


def eligible(r):
    return (not r['record'].startswith('sources/OMS-Reproduction-20261104/')
            and r['exit_code'] == '0' and r['timeout'].lower() == 'false'
            and not r['run'].startswith('version-')
            and '/author-runner-preflight/' not in r['record'])


def normalize_command(command):
    result = []
    for x in command[1:]:
        if not x.startswith('-') and x.endswith(('.pv', '.spthy')):
            result.append('<INPUT>')
        elif x.startswith('--with-maude='):
            result.append('--with-maude=<MAUDE>')
        elif x.startswith('--output-json='):
            result.append('--output-json=<TRACE>')
        elif x.startswith('--output='):
            result.append('--output=<PROOF>')
        else:
            result.append(x)
    return result


def ref(path, start, end=None):
    return {'file': path, 'start_line': start, 'end_line': end or start}


class Audit:
    def __init__(self, root, baseline, mode):
        self.root, self.baseline, self.mode = root, baseline, mode
        self.issues = []

    def recorded_hash(self, current, recorded):
        if self.mode != 'raw':
            return {'status': 'not_applicable_public_derived',
                    'reason': '原本hashの保証はrawのみ。変換後bytesの再集計とは別。'}
        return {'status': 'match' if current == recorded else 'mismatch'}

    def attempt(self, label, fn):
        try:
            return fn()
        except (OSError, ValueError, KeyError, TypeError, IndexError, csv.Error):
            # Do not put exception messages or raw source values in output.
            self.issues.append({'component': label, 'status': 'unavailable_or_invalid'})
            return {'status': 'unavailable_or_invalid'}

    def manifest(self, root, manifest):
        items, seen = [], []
        for number, line in enumerate(txt(manifest).splitlines(), 1):
            if not line.strip():
                continue
            m = re.fullmatch(r'([a-fA-F0-9]{64}) [ *](.+)', line)
            if not m:
                items.append({'line': number, 'status': 'invalid_format'})
                continue
            expected, name = m.groups()
            try:
                p = safe(manifest.parent.resolve(), name)
            except ValueError:
                items.append({'line': number, 'status': 'unsafe_path'})
                continue
            seen.append(str(p))
            actual = sha(p) if p.is_file() else None
            items.append({'line': number, 'path': name, 'current_sha256': actual,
                          'status': 'missing' if actual is None else
                          'match' if actual == expected.lower() else 'mismatch'})
        files = {str(p.resolve()) for p in manifest.parent.rglob('*') if p.is_file()}
        return {'manifest': str(manifest.relative_to(root)),
                'scope': 'current_bytes_against_supplied_manifest_not_historical_authentication',
                'archived_historical_manifest': 'archive-evidence' in manifest.parts,
                'entries': len(items), 'counts': dict(collections.Counter(x['status'] for x in items)),
                'duplicate_paths': len(seen) - len(set(seen)),
                'unlisted_count': len(files - set(seen) - {str(manifest.resolve())}), 'items': items}

    def formal(self):
        root, baseline = self.root, self.baseline
        selection = rows(safe(root, '01_extension22/selected_22_cases.csv'))
        original = [r for r in rows(safe(baseline, 'case-run-model-index.csv')) if eligible(r)]
        index = load(safe(root, '01_extension22/models-used-index.json'))
        reports = []
        for row in selection:
            def case(row=row):
                run = row['run']
                folder = safe(root, '01_extension22/runs/' + run)
                record = load(safe(folder, 'record.json'))
                original_record_path = safe(baseline, row['record'])
                historical_record = load(original_record_path)
                command = historical_record.get('command')
                if not command:
                    command = load(safe(original_record_path.parent, 'cmd.json'))
                new_options = normalize_command(record['command'])
                old_options = normalize_command(command)
                if row['models'].endswith('.spthy') and not any(x.startswith('--with-maude=') for x in old_options):
                    old_options.insert(0, '--with-maude=<MAUDE>')
                model = safe(root, '01_extension22/models/' + row['models'])
                old_model = safe(baseline, row['models'])
                model_sha = sha(model)
                old = verdicts(safe(baseline, row['stdout']))
                fresh = verdicts(safe(folder, 'stdout.log'))
                argv = record['argv']
                inputs = [x for x in argv[1:] if not x.startswith('-') and x.endswith(('.pv', '.spthy'))]
                input_match = len(inputs) == 1 and (inputs[0].replace('\\', '/').endswith('/' + row['models'])
                                                     or inputs[0] == row['models'])
                proofs, hits, incomplete = [], [], {v['lemma'] for v in fresh if v['verdict'] == 'analysis incomplete'}
                sorry_lemmas = set()
                for p in [model, safe(folder, 'stdout.log'), safe(folder, 'stderr.log'), safe(folder, 'proof.spthy')]:
                    if not p.is_file():
                        continue
                    current = None
                    for number, line in enumerate(txt(p).splitlines(), 1):
                        lm = re.match(r'^lemma\s+([\w-]+)', line)
                        if lm:
                            current = lm[1]
                            if p.name == 'proof.spthy':
                                proofs.append(current)
                        for token in ('sorry', 'admit', 'admitted'):
                            if re.search(r'\b' + token + r'\b', line, re.I):
                                hits.append({'file': str(p.relative_to(root)), 'line': number, 'token': token})
                                if token == 'sorry' and p.name == 'proof.spthy':
                                    sorry_lemmas.add(current)
                artifacts = []
                for option, name in [('--output=', 'proof.spthy'), ('--output-json=', 'traces.json')]:
                    if any(x.startswith(option) for x in argv):
                        p = safe(folder, name)
                        artifacts.append({'file': str(p.relative_to(root)), 'exists': p.is_file(),
                                          'bytes': p.stat().st_size if p.is_file() else None})
                warning_refs = []
                for name in ['stdout.log', 'stderr.log']:
                    p = safe(folder, name)
                    for number, line in enumerate(txt(p).splitlines(), 1):
                        if re.search(r'WARNING|parse error|wellformedness check failed', line, re.I):
                            warning_refs.append(ref(str(p.relative_to(root)), number))
                tool_expected = ('5431d9e70552796a949673295f118aa11f7da5954abc4e4412e69b58e9e4d2a7'
                                 if model.suffix == '.pv' else
                                 '9d3fcbaa65aeea244cff5b8074338d129427161cc8b02e5aee72d30ee072acc9')
                return {'run': run, 'status': 'calculated', 'model': row['models'],
                        'current_model_sha256': model_sha, 'current_baseline_model_sha256': sha(old_model),
                        'current_model_bytes_equal_baseline': model_sha == sha(old_model),
                        'originalhash_checks': {'record': self.recorded_hash(model_sha, record.get('model_sha256')),
                                                'index': self.recorded_hash(model_sha, index[run]['model_sha256'])},
                        'record_reference_match': record['record'] == row['record'],
                        'input_count': len(inputs), 'input_relative_suffix_match': input_match,
                        'input_absolute_path_historical_existence_verified': False,
                        'argv_equals_command': argv == record['command'],
                        'time_wrapper_matches': record['launched_command'][4:] == record['command'],
                        'mapped_command_options_equal': old_options == new_options,
                        'recorded_tool_hash_matches_constant': record.get('tool_sha256') == tool_expected,
                        'tool_binary_rehashed': False, 'mode_execute': record.get('mode') == 'execute',
                        'exit_code': record.get('exit_code'), 'timeout': record.get('timeout'),
                        'resource_exit': re.findall(r'Exit status:\s*(\d+)', txt(safe(folder, 'resources.txt'))),
                        'old_rows': old, 'new_rows': fresh, 'ordered_sequence_equal': bool(old) and seq(old) == seq(fresh),
                        'old_stdout': row['stdout'], 'new_stdout': str((folder / 'stdout.log').relative_to(root)),
                        'counts': dict(collections.Counter(x['verdict'] for x in fresh)),
                        'artifacts': artifacts, 'warning_refs': warning_refs, 'token_hits': hits,
                        'proof_sorry_lemmas_equal_incomplete': sorry_lemmas == incomplete if proofs else None,
                        'proof_lemmas_equal_stdout': set(proofs) == {v['lemma'] for v in fresh} if proofs else None}
            report = self.attempt('formal/' + row['run'], case)
            report.setdefault('run', row['run'])
            reports.append(report)
        ok = [r for r in reports if r['status'] == 'calculated']
        counts = collections.Counter(v['verdict'] for r in ok for v in r['new_rows'])
        legacy = re.compile(r'^  ([A-Za-z0-9_-]+) \((all-traces|exists-trace)\): (verified|falsified|analysis incomplete)(?: \([^\n]*\))?$', re.M)
        legacy_count = sum(len(legacy.findall(txt(safe(root, r['new_stdout'])))) + sum(v['tool'] == 'ProVerif' for v in r['new_rows']) for r in ok)
        return {'selection_rows': len(selection), 'distinct_models': len({r['models'] for r in selection}),
                'selection_equals_baseline': selection == original, 'calculated_runs': len(ok),
                'old_row_count': sum(len(r['old_rows']) for r in ok),
                'new_row_count': sum(counts.values()), 'verdict_counts': dict(counts),
                'sequence_match_runs': sum(r['ordered_sequence_equal'] for r in ok),
                'legacy_helper_recount_rows': legacy_count,
                'token_counts': dict(collections.Counter(x['token'] for r in ok for x in r['token_hits'])),
                'mismatched_runs': [r['run'] for r in ok if not r['ordered_sequence_equal']],
                'timeout_runs': [r['run'] for r in ok if r['timeout'] is not False],
                'nonzero_exit_runs': [r['run'] for r in ok if r['exit_code'] != 0],
                'input_or_record_issue_runs': [r['run'] for r in ok if
                    not all(r[k] for k in ['current_model_bytes_equal_baseline', 'record_reference_match',
                                          'input_relative_suffix_match', 'argv_equals_command',
                                          'time_wrapper_matches', 'mapped_command_options_equal', 'mode_execute'])
                    or any(x['status'] == 'mismatch' for x in r['originalhash_checks'].values())
                    or any(not x['exists'] for x in r['artifacts'])],
                'runs': reports}

    def implementation(self):
        e = safe(self.root, '03_E1_E5')
        old = safe(self.baseline, 'sources/OMS-Reproduction-20261104/baseline/m6')
        comparisons = []
        for name in ['run_m6.sh', 'm6_results.csv'] + ['logs/log_' + x + '.txt' for x in
                     ['E1a', 'E1b', 'E1c', 'E1d', 'E2a', 'E3a', 'E3b', 'E3c', 'E4a', 'E4b', 'E4c', 'E4d']]:
            def check(name=name):
                p = safe(e, name)
                q = safe(old, 'recorded-20261102/' + name if name.startswith('logs/') else name)
                return {'file': name, 'current_sha256': sha(p), 'baseline_sha256': sha(q), 'identical': sha(p) == sha(q)}
            comparisons.append(self.attempt('E/' + name, check))
        r = rows(safe(e, 'm6_results.csv'))
        memo = txt(safe(e, 'E_run_provenance_NEEDS_USER_INPUT.md'))
        return {'csv_rows': len(r), 'distinct_ids': len({x['id'] for x in r}),
                'expected_observed_equal': all(x['expected'] == x['observed'] for x in r),
                'comparisons': comparisons, 'new_execution_established': False,
                'memo_placeholder_remains': '（sha256sumで取得した64桁の値）' in memo,
                'memo_MS_MAIN_not_saved_statement': '未保存' in memo,
                'notes': '短い決定的ログの一致だけで流用とは断定しない。E5二行は独立ログなしのrunner設計。'}

    def loader(self):
        folder = safe(self.root, '04_loader')
        p = safe(folder, 'loader-results.json')
        current = load(p)
        old_folder = safe(self.baseline, 'sources/OMS-Reproduction-20261104')
        old = load(safe(old_folder, 'loader-results.json'))
        def diff(a, b, prefix=''):
            if isinstance(a, dict) and isinstance(b, dict):
                return [z for k in sorted(set(a) | set(b)) for z in
                        ([prefix + '/' + k] if k not in a or k not in b else diff(a[k], b[k], prefix + '/' + k))]
            if isinstance(a, list) and isinstance(b, list):
                return ([prefix + '/length'] if len(a) != len(b) else []) + [z for i, (x, y) in enumerate(zip(a, b)) for z in diff(x, y, prefix + '/' + str(i))]
            return [prefix] if a != b else []
        logs = []
        for record in current['records']:
            if 'command' not in record:
                continue
            item = {'label': record['label'], 'exit_code': record.get('exit_code'), 'logs': []}
            for stream in ['stdout', 'stderr']:
                name = record['label'] + '.' + stream + '.log'
                def check(name=name):
                    p = safe(folder, 'logs/' + name)
                    q = safe(old_folder, 'loader-logs/' + name)
                    return {'file': name, 'exists': p.is_file(), 'old_identical': sha(p) == sha(q),
                            'success_marker': 'Verification succeeded' in txt(p),
                            'failure_marker': 'Verification failed' in txt(p)}
                item['logs'].append(self.attempt('loader/' + name, check))
            logs.append(item)
        console = txt(safe(folder, 'loader-console.log'))
        return {'current_json_sha256': sha(p),
                'originalhash_expected_210d': self.recorded_hash(sha(p), '210d88a1aebbd20deae93682d40a8e07fb532b7d752922867c5866e435806bab'),
                'baseline_json_sha256': sha(safe(old_folder, 'loader-results.json')),
                'differing_json_paths': diff(old, current), 'record_count': len(current['records']),
                'command_count': len(logs), 'log_correspondence': logs,
                'console_json_equal': json.loads(console[console.index('{'):]) == current,
                'console_warning_lines': [i for i, line in enumerate(console.splitlines(), 1) if 'OrderedVocab' in line],
                'load_ids': [x['ids'] for x in current['records'] if 'ids' in x],
                'guard_count': sum(x.get('outcome') == 'blocked-before-load' for x in current['records'])}

    def filesystem(self):
        folder = safe(self.root, '05_filesystem')
        before = load(safe(folder, 'source-hashes-before.json'))
        after = load(safe(folder, 'source-hashes-after.json'))
        result = load(safe(folder, 'results.json'))
        matches = []
        for name, digest in before.items():
            tail = name.split('/site-packages/', 1)[1] if '/site-packages/' in name else None
            candidates = [p for p in self.baseline.rglob('*.py') if
                          (tail and str(p).endswith('/' + tail)) or
                          (not tail and p.name == Path(name).name)]
            # Do not follow input symlinks to files outside the selected baseline.
            candidates = [p for p in candidates if p.resolve().is_relative_to(self.baseline)]
            matches.append({'source_identifier': tail or Path(name).name,
                            'candidate_count': len(candidates),
                            'originalhash_checks': [self.recorded_hash(sha(p), digest) for p in candidates]})
        return {'fingerprint_entries': len(before), 'before_after_equal': before == after,
                'before_after_bytes_equal': sha(safe(folder, 'source-hashes-before.json')) == sha(safe(folder, 'source-hashes-after.json')),
                'source_checks': matches, 'source_content_available': sum(x['candidate_count'] > 0 for x in matches),
                'case_count': len(result['cases']), 'declared_case_count': result['case_count'],
                'parser_guard_count': result['parser_guard_count'], 'record_count': len(result['records']),
                'not_executed': result['not_executed'],
                'limitation': '24 fingerprint一致は24実体の監査や全filesystem不変性を意味しない。'}

    def run(self):
        before = {label: snapshot(root) for label, root in [('root', self.root), ('baseline', self.baseline)]}
        data = {'audit_version': VERSION, 'mode': self.mode,
                'input_roots': {'root': str(self.root), 'baseline': str(self.baseline)},
                'limitations': LIMITATIONS, 'manifest_checks': {}}
        for label, root in [('root', self.root), ('baseline', self.baseline)]:
            data['manifest_checks'][label] = [self.attempt('manifest/' + label + '/' + str(p.relative_to(root)),
                                                          lambda p=p, root=root: self.manifest(root, p))
                                              for p in sorted(root.rglob('SHA256SUMS'))
                                              if p.resolve().is_relative_to(root)]
        for name, fn in [('formal', self.formal), ('E', self.implementation), ('loader', self.loader), ('filesystem', self.filesystem)]:
            data[name] = self.attempt(name, fn)
        data['code_evidence'] = [
            ref('02_audits/scripts/OMS_B35_corrected_195_audit.py', 98, 100),
            ref('02_audits/scripts/OMS_B35_corrected_195_audit_v2.py', 100, 116),
            ref('02_audits/scripts/OMS_B35_formal_replay.py', 17, 23),
            ref('02_audits/audit_execution_context.md', 7, 26),
            ref('03_E1_E5/E_run_provenance_NEEDS_USER_INPUT.md', 3, 38),
            ref('06_B1_cold_environment/B1_cold_reproduction_memo_NEEDS_USER_INPUT.md', 16, 45)]
        data['code_evidence_note'] = 'raw版の行番号。公開版では変換により移動し得るため、再確認なしに引用しない。'
        def b1():
            memo = txt(safe(self.root, '06_B1_cold_environment/B1_cold_reproduction_memo_NEEDS_USER_INPUT.md'))
            return {'operator_entries_present': all(term in memo for term in
                    ['OMS-Cold-2404', '2026.11.6', 'WSLの新規distro']),
                    'historical_clean_os_independently_established': False,
                    'note': '記入状態の確認のみ。導入日や環境独立性の証明ではない。公開変換で削除された記入は補完しない。'}
        data['B1_memo'] = self.attempt('B1_memo', b1)
        data['issues'] = self.issues
        data['preservation'] = {}
        for label, root in [('root', self.root), ('baseline', self.baseline)]:
            after = snapshot(root)
            data['preservation'][label] = {'files_checked': len(before[label]),
                'changed': [p for p in before[label] if p in after and before[label][p] != after[p]],
                'deleted': sorted(set(before[label]) - set(after)), 'new': sorted(set(after) - set(before[label])),
                'atime_excluded': True}
        data['protected_inputs_unchanged'] = all(not part[key] for part in data['preservation'].values()
                                                 for key in ['changed', 'deleted', 'new'])
        data['overall_crypto_or_execution_certification'] = False
        return data


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path, help='新規JSON。入力root外。既存ファイルの上書き禁止')
    parser.add_argument('--mode', choices=['raw', 'public-derived'], default='raw')
    args = parser.parse_args()
    root, baseline, output = args.root.resolve(), args.baseline.resolve(), args.out.absolute()
    if not root.is_dir() or not baseline.is_dir():
        parser.error('入力ディレクトリが存在しません')
    if not output.parent.is_dir() or output.exists() or output.is_symlink():
        parser.error('出力の親は既存ディレクトリ、出力は未使用の新規パスが必要です')
    if output.resolve().is_relative_to(root) or output.resolve().is_relative_to(baseline):
        parser.error('出力は監査対象ディレクトリの外に指定してください')
    report = Audit(root, baseline, args.mode).run()
    report['script_sha256'] = sha(Path(__file__).resolve())
    report['only_output_file'] = str(output)
    # Exclusive creation prevents both accidental overwrite and output symlink races.
    with output.open('x', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({'output': str(output), 'mode': args.mode,
                      'issues': len(report['issues']), 'protected_inputs_unchanged': report['protected_inputs_unchanged'],
                      'new_verdict_rows': report.get('formal', {}).get('new_row_count')}, ensure_ascii=False))
    if not report['protected_inputs_unchanged']:
        return 3
    formal = report.get('formal', {})
    root_manifest_failure = any(x.get('manifest') == 'SHA256SUMS' and
                                any(status != 'match' and count for status, count in x.get('counts', {}).items())
                                for group in report['manifest_checks'].values() for x in group)
    if (report['issues'] or formal.get('mismatched_runs') or formal.get('input_or_record_issue_runs')
            or formal.get('timeout_runs') or formal.get('nonzero_exit_runs') or root_manifest_failure
            or formal.get('calculated_runs') != formal.get('selection_rows')):
        return 2
    return 0


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    raise SystemExit(main())
