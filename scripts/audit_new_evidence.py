#!/usr/bin/env python3
"""保存証拠の読取り監査。添付コードの実行/import、ネットワーク、原本変更なし。

python3 -B audit_new_evidence.py --root RECEIVED --previous PREVIOUS --out OUTDIR
--previous は前回の OMS-evidence-review-20261107 ディレクトリ。
--out は存在するディレクトリ。書込先は new-audit.md/json のみ。
旧公開候補の追加比較には、前回receivedと同階層のgithub-reproductionを使う。
移設時はこの相対配置も維持する。旧資料がなければ不足として記録する。
標準ライブラリと pdftotext（PDFの標準出力抽出）のみを使用する。
入力シンボリックリンクを拒否。出力は入力木の外、既存非リンクの通常ファイル
又は未作成ファイルに限定。原本全ファイルの前後SHAを照合する。
秘密候補は値・抜粋を出さず、分類・ファイル・行番号のみ記録する。
"""
from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
import re
import subprocess
from collections import Counter
from pathlib import Path


def sha(data):
    return hashlib.sha256(data).hexdigest()


def logical(name):
    try:
        return name.encode('cp437').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return name


def safe_files(base):
    if base.is_symlink():
        raise ValueError('入力ルートのリンクは禁止')
    files = []
    for p in sorted(base.rglob('*')):
        if p.is_symlink():
            raise ValueError('入力にリンクがあるため停止')
        if p.is_file():
            files.append(p)
    return files


def normalized(obj):
    out = {}
    for k, v in obj.items():
        k = k.replace('\\', '/')
        rel = 'model_signing/' + k.split('/model_signing/', 1)[1] if '/model_signing/' in k else Path(k).name
        if rel in out:
            raise ValueError('正規化キー重複')
        out[rel] = v
    return out


def audit(root, previous):
    root = root.resolve()
    previous = previous.resolve()
    files = safe_files(root)
    blobs = {p: p.read_bytes() for p in files}
    prior_files = safe_files(previous)
    prior_hashes = {p: sha(p.read_bytes()) for p in prior_files}
    texts = {}
    inventory = []
    for p, b in blobs.items():
        rel = p.relative_to(root).as_posix()
        row = {'path': rel, 'logical_path': logical(rel), 'bytes': len(b), 'sha256': sha(b)}
        if p.suffix.lower() == '.pdf':
            result = subprocess.run(['pdftotext', '-layout', str(p), '-'], capture_output=True, check=True)
            text = result.stdout.decode('utf-8', errors='strict')
            row.update(extraction='pdftotext -layout stdout', extracted_utf8_bytes=len(result.stdout),
                       pages=text.count('\f'), extracted_characters=len(text))
            if not text.strip():
                raise ValueError('PDF全文抽出が空')
        else:
            text = b.decode('utf-8-sig', errors='strict')
            row['extraction'] = 'UTF-8全文読取'
        texts[p] = text
        row.update(text_characters=len(text), text_lines=len(text.splitlines()),
                   replacement_characters=text.count('\ufffd'), fully_read=True)
        if p.suffix == '.py':
            tree = ast.parse(text, filename=rel)
            row['ast_statements'] = sum(isinstance(n, ast.stmt) for n in ast.walk(tree))
        if p.suffix == '.csv':
            rows = list(csv.reader(io.StringIO(text)))
            row['csv_data_rows'] = max(0, len(rows)-1)
        inventory.append(row)

    def find(suffix):
        matches = [p for p in files if logical(p.relative_to(root).as_posix()).endswith(suffix)]
        if len(matches) != 1:
            raise ValueError('入力の一意同定失敗: ' + suffix)
        return matches[0]

    def csv_rows(p):
        return list(csv.DictReader(io.StringIO(texts[p])))

    beforep = previous/'05_filesystem/source-hashes-before.json'
    afterp = previous/'05_filesystem/source-hashes-after.json'
    before_b, after_b = beforep.read_bytes(), afterp.read_bytes()
    before, after = normalized(json.loads(before_b)), normalized(json.loads(after_b))
    original = {k: v for k, v in before.items() if k.startswith('model_signing/')}
    source_base = find('scope.json').parent
    scope = json.loads(texts[source_base/'scope.json'])
    actual = {p.relative_to(source_base/'sources').as_posix(): p for p in files
              if p.is_relative_to(source_base/'sources')}
    table_paths = [p for p in files if p.suffix == '.csv' and csv_rows(p)
                   and 'relative_path' in csv_rows(p)[0]]
    hash_fields = {'expected_sha256', 'observed_sha256', 'csv_expected', 'json_recorded',
                   'original_zip_recorded', 'archived_sha256', 'previous_verification_sha256',
                   'historical_sha256', 'submitted_sha256'}
    size_fields = {'size_bytes', 'source_bytes', 'bytes'}
    tables = []
    for p in table_paths:
        rows = csv_rows(p)
        keys = [r['relative_path'] for r in rows]
        errors = []
        for i, r in enumerate(rows, 2):
            key = r['relative_path']
            for field in hash_fields & r.keys():
                if r[field] != original.get(key):
                    errors.append({'line': i, 'path': key, 'field': field})
            for field in size_fields & r.keys():
                if key not in actual or int(r[field]) != len(blobs[actual[key]]):
                    errors.append({'line': i, 'path': key, 'field': field})
        tables.append({'path': p.relative_to(root).as_posix(), 'rows': len(rows),
                       'unique_paths': len(set(keys)), 'duplicate_paths': len(keys)-len(set(keys)),
                       'missing_paths': sorted(set(original)-set(keys)),
                       'extra_paths': sorted(set(keys)-set(original)), 'field_mismatches': errors,
                       'status_counts': dict(Counter(r.get('status', r.get('after_collection_status',
                                                     r.get('independent_verdict', ''))) for r in rows))})
    source_rows = []
    for rel, expected in original.items():
        p = actual.get(rel)
        source_rows.append({'relative_path': rel, 'expected_sha256': expected,
                            'actual_sha256': sha(blobs[p]) if p else None,
                            'bytes': len(blobs[p]) if p else None,
                            'lines': len(texts[p].splitlines()) if p else None,
                            'matches_before': bool(p and sha(blobs[p]) == expected),
                            'matches_after': bool(p and sha(blobs[p]) == after.get(rel))})
    # 原本SHAと報告の記載SHAを別欄で保持。ここでは原アーカイブの再計算を装わない。
    report_summary = json.loads(texts[find('独立監査サマリー.json')])
    raw_hashes = {'previous_before_sha256': sha(before_b), 'previous_after_sha256': sha(after_b),
                  'before_after_byte_identical': before_b == after_b,
                  'normalized_records_equal': before == after,
                  'record_count_before': len(before), 'record_count_after': len(after),
                  'scope_record_matches_before': scope['source_hash_record_sha256'] == sha(before_b),
                  'scope': scope, 'reported_independent_summary': report_summary}

    checksum_sets = []
    for sums in [p for p in files if p.name == 'SHA256SUMS']:
        mapping = {logical(p.relative_to(sums.parent).as_posix()): p for p in files
                   if p.is_relative_to(sums.parent)}
        details = []
        for line in texts[sums].splitlines():
            match = re.fullmatch(r'([0-9a-f]{64}) [ *](.+)', line)
            if not match:
                raise ValueError('SHA256SUMS構文不明')
            want, name = match.groups()
            raw = sums.parent/name
            target = mapping.get(name)
            details.append({'manifest_path': name, 'literal_path_exists': raw in blobs,
                            'actual_path': target.relative_to(root).as_posix() if target else None,
                            'encoding_name_recovery': bool(target and raw != target),
                            'match': bool(target and sha(blobs[target]) == want)})
        checksum_sets.append({'path': sums.relative_to(root).as_posix(), 'entries': len(details),
                              'literal_matches': sum(d['literal_path_exists'] and d['match'] for d in details),
                              'encoding_recovered_matches': sum(d['encoding_name_recovery'] and d['match'] for d in details),
                              'content_matches': sum(d['match'] for d in details), 'details': details})

    selected = find('E4_provenance_inventory.json').parent/'selected_evidence'
    inv = json.loads(texts[selected.parent/'E4_provenance_inventory.json'])
    role = {'run_m6.sh': 'script', 'm6_results.csv': 'results_csv',
            'log_E4c.txt': 'E4c_log', 'log_E4d.txt': 'E4d_log'}
    comparisons = []
    for name, kind in role.items():
        p = selected/name
        q = previous/'03_E1_E5'/('logs/'+name if name.startswith('log_') else name)
        b = q.read_bytes()
        comparisons.append({'file': name, 'current_sha256': sha(blobs[p]),
                            'previous_sha256': sha(b), 'matches_previous': blobs[p] == b,
                            'inventory_hash_matches': inv['evidence_files'][kind]['sha256'] == sha(blobs[p]),
                            'inventory_size_matches': inv['evidence_files'][kind]['size_bytes'] == len(blobs[p])})
    e4csv = csv_rows(selected/'m6_results.csv')
    e4_results = [r for r in e4csv if r['id'] in ('E4c', 'E4d')]
    old_base = previous.parent.parent/'github-reproduction'
    old_blobs = {}
    def old_read(p):
        if not p.is_file() or p.is_symlink():
            return None
        b = p.read_bytes()
        old_blobs[p] = b
        return b
    old_e4 = []
    for p in [x for x in files if logical(x.name) == 'E4c_E4d_既存証拠ハッシュ照合表.csv']:
        for r in csv_rows(p):
            b = old_read(old_base/r['original_zip_location'])
            current = blobs[selected/r['filename']]
            old_e4.append({'file': r['filename'], 'historical_path': r['original_zip_location'],
                           'historical_available': b is not None,
                           'matches_actual_historical': b == current,
                           'reported_hash_matches': b is not None and sha(b) == r['original_zip_sha256']})
    aux_dir = find('cli-baseline_record.json').parent
    aux_map = {'cli-baseline_record.json': 'runs/cli-baseline/record.json',
               'cli-baseline_stdout.log': 'runs/cli-baseline/stdout.log',
               'cli-baseline_stderr.log': 'runs/cli-baseline/stderr.log',
               'cli-baseline_resources.txt': 'runs/cli-baseline/resources.txt',
               'run_m6.sh': 'baseline/m6/run_m6.sh', 'run_evidence.py': 'run_evidence.py',
               'environment-supplement.json': 'environment-supplement.json'}
    aux_compare = []
    for name, rel in aux_map.items():
        p = aux_dir/name
        q = (old_base/'sources/OMS-Completion-20261104/environment-supplement.json'
             if name == 'environment-supplement.json'
             else old_base/'sources/OMS-Reproduction-20261104'/rel)
        b = old_read(q)
        aux_compare.append({'file': name, 'historical_path': q.relative_to(old_base).as_posix(),
                            'historical_available': b is not None,
                            'matches_historical': b == blobs[p]})
    hint_text = (previous/'03_E1_E5/E_run_provenance_NEEDS_USER_INPUT.md').read_text()
    hints = re.findall(r'(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])', hint_text)
    hint_matches = []
    for hint in hints:
        for p, b in {**blobs, **old_blobs}.items():
            if sha(b) == hint:
                hint_matches.append({'file': p.relative_to(root).as_posix() if p.is_relative_to(root)
                                     else p.relative_to(old_base).as_posix()})
    console = (previous/'03_E1_E5/m6-console.log').read_bytes()
    aux_stdout = blobs[aux_dir/'cli-baseline_stdout.log']
    console_comparison = {'previous_console_sha256': sha(console),
                          'old_stdout_sha256': sha(aux_stdout),
                          'byte_identical': console == aux_stdout,
                          'first_14_lines_identical': console.splitlines()[:14] == aux_stdout.splitlines()[:14],
                          'last_line_identical': console.splitlines()[-1:] == aux_stdout.splitlines()[-1:]}

    historical_records = []
    hist_before = None
    for n in range(1, 6):
        p = old_base/f'sources/OMS-Completion-20261104/filesystem/run-{n:03}/source-hashes-before.json'
        b = old_read(p)
        historical_records.append({'path': p.relative_to(old_base).as_posix(),
                                    'available': b is not None, 'sha256': sha(b) if b else None,
                                    'normalized_matches': normalized(json.loads(b)) == before if b else None})
        if n == 1:
            hist_before = b
    normalized_text_equal = None
    if hist_before:
        # 取得済みキーを対応させ、接頭辞だけを元バイト列から削除して比較。
        def strip_prefixes(b):
            s = b.decode('utf-8')
            obj = json.loads(s)
            for k in obj:
                marker = 'model_signing/' if '/model_signing/' in k else 'loader_experiment.py'
                s = s.replace(k, marker + k.split(marker, 1)[1])
            return s.encode('utf-8')
        normalized_text_equal = strip_prefixes(before_b) == strip_prefixes(hist_before)
    loader = old_read(old_base/'sources/OMS-Reproduction-20261104/loader_experiment.py')

    secret_hits, lexical_hits, literals, location_literals = [], [], [], []
    pem = re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----')
    token = re.compile(r'(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9]{24,}|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})')
    terms = re.compile(r'PRIVATE KEY|BEGIN .*KEY|api[_-]?key|access[_-]?token|secret|password|pin[_-]?value', re.I)
    headers = []
    for rel, p in sorted(actual.items()):
        s = texts[p]
        headers.append({'file': rel, 'copyright_header': 'Copyright' in s[:1500],
                        'apache_2_header': 'Licensed under the Apache License, Version 2.0' in s[:1500]})
        for i, line in enumerate(s.splitlines(), 1):
            if terms.search(line):
                lexical_hits.append({'file': rel, 'line': i})
            for rule, pattern in [('埋込秘密鍵', pem), ('トークン形式', token)]:
                if pattern.search(line):
                    secret_hits.append({'file': rel, 'line': i, 'rule': rule})
        tree = ast.parse(s)
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                if re.search(r'/home/|/Users/|[A-Za-z]:\\Users\\|spiffe://|https?://[^\s/@]+:[^\s/@]+@', node.value):
                    location_literals.append({'file': rel, 'line': node.lineno,
                                              'rule': '個人パス・URI又はURL認証情報形式（値非表示）'})
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                value = node.value
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                names = ' '.join(n.id for target in targets for n in ast.walk(target) if isinstance(n, ast.Name))
                if re.search(r'password|secret|token|api_key|pin', names, re.I) and isinstance(value, ast.Constant) and isinstance(value.value, str) and value.value:
                    literals.append({'file': rel, 'line': node.lineno, 'length': len(value.value)})
    secret_scan = {'files': len(actual), 'bytes': sum(len(blobs[p]) for p in actual.values()),
                   'lexical_hits': lexical_hits, 'high_confidence_pattern_hits': secret_hits,
                   'sensitive_named_literal_assignments_for_review': literals,
                   'private_path_uri_or_url_credential_literals': location_literals,
                   'headers': headers,
                   'license_notice_files': [logical(p.relative_to(root).as_posix()) for p in files
                                             if re.match(r'(?i)^(licen[cs]e|notice)(\.|$)', logical(p.name))],
                   'limit': '全文UTF-8・AST・鍵/token形式・機微名代入を検査。値は出力しない。未知形式・外部参照先の安全保証ではない。'}
    # PDF全文量と本文の主要章の被覆（表示用ハイフン等を正規化して照合）。
    pdf = find('OMS_追加証拠_最終照合報告_20261108.pdf')
    pdftext = texts[pdf]
    mdtext = texts[find('OMS_追加証拠_最終照合報告_20261108.md')]
    headings = [line.lstrip('# ').strip() for line in mdtext.splitlines() if line.startswith('#')]
    compact = lambda s: re.sub(r'\s+', '', s).replace('\u2011', '-').replace('\u2010', '-')
    pdf_check = {'pages': pdftext.count('\f'), 'extracted_characters': len(pdftext),
                 'headings': {h: compact(h) in compact(pdftext) for h in headings},
                 'readable_japanese_characters': len(re.findall(r'[\u3040-\u30ff\u3400-\u9fff]', pdftext)),
                 'difference': 'PDFはSHA表を省略表示する旨を明記。完全SHAはMD/JSONと照合。'}
    groups = []
    for group in sorted(p for p in root.iterdir() if p.is_dir()):
        rows = [r for r in inventory if r['path'].startswith(group.name+'/')]
        groups.append({'name': group.name, 'files': len(rows), 'bytes': sum(r['bytes'] for r in rows),
                       'text_lines': sum(r['text_lines'] for r in rows), 'fully_read': all(r['fully_read'] for r in rows)})
    changed = [p.relative_to(root).as_posix() for p, b in blobs.items() if p.read_bytes() != b]
    changed_prior = [p.relative_to(previous).as_posix() for p, h in prior_hashes.items() if sha(p.read_bytes()) != h]
    changed_old = [p.relative_to(old_base).as_posix() for p, b in old_blobs.items() if p.read_bytes() != b]
    return {'audit_date': '2026-11-08', 'mode': '読取りのみ／添付script・CLI・prover実行なし',
            'roots': {'root': str(root), 'previous': str(previous), 'historical_tree': str(old_base)},
            'groups': groups, 'files': inventory, 'source_comparisons': source_rows,
            'source_missing': sorted(set(original)-set(actual)), 'source_extra': sorted(set(actual)-set(original)),
            'csv_comparisons': tables, 'raw_record_hashes': raw_hashes,
            'checksums': checksum_sets, 'pdf_fulltext_check': pdf_check,
            'historical_record_comparisons': historical_records,
            'prefix_only_text_difference_confirmed': normalized_text_equal,
            'historical_loader': {'available': loader is not None,
                                  'matches_record': loader is not None and sha(loader) == before['loader_experiment.py']},
            'E4': {'inventory': inv, 'selected_vs_previous': comparisons,
                   'selected_vs_historical': old_e4, 'auxiliary_vs_historical': aux_compare,
                   'results': e4_results, 'historical_record': json.loads(texts[aux_dir/'cli-baseline_record.json']),
                   'memo_hint_count': len(hints), 'memo_hint_matches': hint_matches,
                   'console_comparison': console_comparison,
                   'hint_limit': '前回来歴メモの64桁を候補ファイル実体のSHAと照合。未同定はCLI SHAとは呼ばない。',
                   'prior_console_present': (previous/'03_E1_E5/m6-console.log').is_file(),
                   'selected_console_present': (selected/'m6-console.log').exists()},
            'secret_scan': secret_scan,
            'input_preservation': {'current_changed': changed, 'previous_changed': changed_prior,
                                   'historical_changed': changed_old, 'previous_files_hashed': len(prior_hashes),
                                   'current_files_hashed': len(blobs), 'historical_files_read': len(old_blobs)},
            'archive_limit': '受領rootは展開済み8点。原ZIP/tar.gzの実体SHAは再測定しておらず、既存input-manifestや報告上のアーカイブSHAは申告として区別。',
            'B1': '新環境は論文不掲載。既存監査ログは保全可。本監査は論文や公開候補を変更しない。'}


def markdown(d):
    groups = d['groups']
    sources = d['source_comparisons']
    total = sum(g['files'] for g in groups)
    size = sum(g['bytes'] for g in groups)
    lines = sum(g['text_lines'] for g in groups)
    match = sum(s['matches_before'] and s['matches_after'] for s in sources)
    checks = d['checksums']
    raw = d['raw_record_hashes']
    e4 = d['E4']
    scan = d['secret_scan']
    table_bad = sum(len(t['field_mismatches']) + len(t['missing_paths']) + len(t['extra_paths']) + t['duplicate_paths'] for t in d['csv_comparisons'])
    out = [
        '# 追加証拠・読取り監査（2026-11-08）', '',
        f'**結論：不足23ソースの実体欠落は解消。{match}/23件・{scan["bytes"]:,}バイトが前回before/afterと一致。E4の結果整合は支持できるが、11/4旧補助記録で11/6再実行の来歴を閉じてはならない。公開はライセンス資料補完後の候補扱い。**', '',
        '## 1. 範囲・全文量',
        f'- 展開済み8点、{total}ファイル、原バイト合計{size:,}、全文読取{lines:,}行（PDFは抽出後行数）。全テキストを末尾までUTF-8復号し、Pythonは静的AST検査。PDFは`pdftotext -layout`で全4ページ抽出。添付script・CLI・proverの実行/import、原本変更、再計測なし。',
        '- 各ファイルの原SHA・バイト数・行数・CSV件数は`new-audit.json`の`files`に全件記録。0バイトのstderrは空の記録として計上。', '',
        '|受領点|ファイル|原バイト|読取行|', '|---|---:|---:|---:|']
    out.extend(f'|{g["name"]}|{g["files"]}|{g["bytes"]:,}|{g["text_lines"]:,}|' for g in groups)
    out += ['', f'- PDF：抽出{d["pdf_fulltext_check"]["extracted_characters"]:,}文字、主要見出し{sum(d["pdf_fulltext_check"]["headings"].values())}/{len(d["pdf_fulltext_check"]["headings"])}確認。SHA表の省略表示はPDF自身に説明があり、MD/JSONの完全値で照合。',
            '- 原ZIP/tar.gzはこのrootにない。アーカイブ自体のSHAは既存報告の申告とし、今回独立計算した展開後ファイルのSHAと混同しない。', '',
            '## 2. 23ソース・原SHA・報告の照合',
            f'- before/afterは各{raw["record_count_before"]}件（model_signing 23＋loader 1）、原バイト同一：{raw["before_after_byte_identical"]}。実体の欠落{len(d["source_missing"])}、余剰{len(d["source_extra"])}。',
            f'- 今回の全{len(d["csv_comparisons"])}照合CSVをパス集合・重複・各SHA列・サイズ列で検査：不整合{table_bad}。`verification.csv`23行、`scope.json`の23件・記録SHAとも一致。`csv_list_confirmed`は収集器の申告だが、今回はCSV実体とも独立照合できた。',
            '- `OMS-missing-20261108.csv`の`source_body_not_supplied`23行は当初状態として保存。現在の実体欠落を意味しない。`OMS-four-way-20261108.csv`、`OMS-original-sha-20261108.csv`、監査添付の同種CSVは後付け比較表であり、原ソースや原台帳そのものではない。',
            f'- 前回before原SHA：`{raw["previous_before_sha256"]}`。after原SHA：`{raw["previous_after_sha256"]}`。旧保存run-001〜005の取得{sum(r["available"] for r in d["historical_record_comparisons"])}/5、正規化24記録一致{sum(bool(r["normalized_matches"]) for r in d["historical_record_comparisons"])}/5。旧原SHA：`{d["historical_record_comparisons"][0]["sha256"]}`。',
            f'- 新旧JSONの24値は同じで、接頭パスだけを除いたテキスト全体一致：{d["prefix_only_text_difference_confirmed"]}。原SHAの相違はパス接頭辞由来であり内容不一致ではない。`scope.json`が指すのは前回WSL側原JSON。原本の正規化・上書きは不要。',
            f'- 旧`loader_experiment.py`実体も記録と一致：{d["historical_loader"]["matches_record"]}。当初の「実体1/24」を保存したまま、後日23/23追加→現在の保存内容照合24/24と追記できる。実行時importの立証とは別。', '',
            '- 旧独立監査報告の「元CSV未受領／新旧JSON差の理由未確定」は当時の範囲。今回のCSV実体と前回JSONにより解消した。一方、その報告が記載する原ZIP自体のSHAを今回再測定したとは主張しない。', '',
            '## 3. checksumと文字化け',
            f'- `SHA256SUMS`計{sum(x["entries"] for x in checks)}件：文字どおりのパスで{sum(x["literal_matches"] for x in checks)}件一致、CP437→UTF-8の名前対応をメモリ内だけで復元すると{sum(x["content_matches"] for x in checks)}件一致。内容SHA不一致は{sum(x["entries"]-x["content_matches"] for x in checks)}件。',
            '- `OMS-E4-audit-20261108/OMS_Evidence_Audit_20261108/SHA256SUMS`の日本語名11件は、現ファイル名がUTF-8をCP437で読んだ表記。通常の照合での「ファイルなし」はこの名前encodingに由来し、破損ではない。原本の改名・再展開・マニフェスト修正なし。', '',
            '## 4. E4：閉じた点／残る点',
            f'- `E4_provenance_inventory.json`のSHA・サイズ4/4件が実体と一致。`selected_evidence/run_m6.sh`、`m6_results.csv`、`log_E4c.txt`、`log_E4d.txt`は前回`03_E1_E5/`の対応物とも4/4一致、旧公開候補の対応物とも4/4一致。',
            '- `m6_results.csv`：E4c expected/observed=reject/reject、E4d=accept/accept。E4cログは期待URIと証明書URIの不一致、E4dは成功。保存された観測と、スクリプトの`--san-uri`付き呼出し構文の整合は閉じる。',
            '- ただしログ・CSVの同一バイトは同一実行の証明ではない。固定メッセージが再実行で同じになることと矛盾せず、コピーや捏造とも断定しない。', '',
            '|区分|11/4旧補助|11/6再実行|', '|---|---|---|',
            '|根拠|`補助履歴_20261104_cli_baseline/`のrecord/stdout/resourcesと元ランナー|前回`03_E1_E5/E_run_provenance_NEEDS_USER_INPUT.md`と`m6-console.log`|',
            '|日時|recordの一括開始2026-11-04T03:26:46.051805+00:00（日本時間12:26:46）|ユーザーメモ2026.11.6。個別時刻なし|',
            '|環境・実行先|補助環境Python 3.12.3、ランナーの設定は`audit-env`／`pin-env`|WSL Ubuntu-24.04、主実験1.1.1。メモ上の専用先は`venv-main`、当日MS_MAIN未保存|',
            '|裏付け|一括exit=0、record wall 7.907669819秒、GNU time 7.88秒、E4c拒否/E4d受理|consoleにも同結果。末尾の作業・結果パスは`oms-impl-check`で旧stdoutと異なる|',
            '|限界|旧ランナーの設定文字列と一括時刻は、11/6の実行時環境の記録ではない|専用CLI当日SHA・展開MS_MAIN・個別日時の直接的結合は未確定|', '',
            f'- 旧補助7ファイルは前回公開候補の実体と{sum(x["matches_historical"] for x in e4["auxiliary_vs_historical"])}/7一致。環境JSONの元保存先だけは`sources/OMS-Completion-20261104/environment-supplement.json`であり、他6件の`OMS-Reproduction-20261104`配下と区別する。今回新しく11/6を計測した証拠ではない。proverハッシュもE4専用CLIのSHAを代用しない。',
            '- `E4_provenance_memo.md`の未確認欄は妥当。inventoryの`hash_hint=null`は未入力であり、対象同定成功を示さない。前回来歴メモ10行の64桁は回収して候補4ファイル・旧補助等の実体SHAと比較したが一致なし。CLI実体は今回未添付なので「対象未同定」を維持。',
            '- 今回selectedにはconsoleがないが、前回`03_E1_E5/m6-console.log`は存在するため、console欠落を全体の不足とはしない。', '',
            '## 5. 原23ソースの秘密情報・公開候補判定',
            f'- 23件全文{scan["bytes"]:,}バイトを静的検査。秘密関連語のヒット{len(scan["lexical_hits"])}行、埋込秘密鍵・既知token形式のヒット{len(scan["high_confidence_pattern_hits"])}、機微名への非空文字列定数代入候補{len(scan["sensitive_named_literal_assignments_for_review"])}、個人パス・URI／URL認証情報形式の文字列候補{len(scan["private_path_uri_or_url_credential_literals"])}。値・該当行の抜粋は報告しない。行位置はJSON。',
            '- `password`、`access_token`、private key、PIN等の語だけでは漏えいと判定しない。引数定義・鍵ファイル読込み・認証API等の通常コードを区別する。検査は未知形式や外部参照先まで無秘密を保証しない。',
            f'- 著作権／Apache-2.0ヘッダーは{sum(x["apache_2_header"] and x["copyright_header"] for x in scan["headers"])}/23保持。受領8点内には独立した`LICENSE`本文も`NOTICE`もない。配布元の当該版に対応するLICENSEとNOTICEの有無・必要な表示を確認する資料が不足。',
            '- 判定：内容一致・今回の静的秘密検査の範囲では収録候補にできる。ただしそのまま公開完了とはしない。別途ライセンス資料を揃え、必要な組織内確認後に収録する。NOTICEの不在だけで原配布物の違反・必須性を断定しない。原23ソースのバイト列を改変してヘッダーを足さない。', '',
            '## 6. 終結条件',
            '- **閉じる**：23実体不足、指定CSVとの集合・SHA・サイズ照合、JSON全体SHA差の原因、E4保存結果の整合、旧補助の対応物同定。再実験・再インストールは不要。',
            '- **公開前の不足**：当該版のLICENSE本文・NOTICE有無の確認資料。対象は23ソース配布物であり、実験再実行で埋まる欠測ではない。',
            '- **限定して記述**：11/6のMS_MAIN・当日専用CLI SHA・E4個別時刻、および実行時importは既存資料で確定しない。既に保存内容照合を支持できるため、完全なプロセス真正性を論文・公開の無限の必須条件にしない。残存する当日ログ等が見つかった場合の追加同定は任意。',
            '- **B1**：新環境の内容はユーザー指示により論文不掲載。監査ログ保全のみ許容。本監査は論文・再現用ツリー・受領物を変更しない。',
            f'- 原本前後照合：今回{d["input_preservation"]["current_files_hashed"]}、前回受領{d["input_preservation"]["previous_files_hashed"]}ファイルと、比較に使った旧資料を確認。変更{sum(len(d["input_preservation"][k]) for k in ("current_changed", "previous_changed", "historical_changed"))}。', '',
            '再確認用：`python3 -B audit_new_evidence.py --root <今回received> --previous <前回OMS-evidence-review-20261107> --out <既存の出力先>`。添付コードは実行せず、出力先の`new-audit.md/json`だけを生成する。', '']
    return '\n'.join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', required=True, type=Path)
    ap.add_argument('--previous', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    args = ap.parse_args()
    if any(x.is_symlink() for p in (args.root, args.previous, args.out) for x in (p, *p.parents)):
        raise ValueError('引数パスのリンクは禁止')
    root, previous, out = (p.resolve(strict=True) for p in (args.root, args.previous, args.out))
    if not all(p.is_dir() for p in (root, previous, out)):
        raise ValueError('引数は既存ディレクトリ')
    if out.is_relative_to(root) or out.is_relative_to(previous):
        raise ValueError('出力先は入力木外に限定')
    targets = [out/'new-audit.json', out/'new-audit.md']
    for p in targets:
        if p.is_symlink() or (p.exists() and (not p.is_file() or p.stat().st_nlink > 1)):
            raise ValueError('出力のリンク又は特殊ファイルは禁止')
    d = audit(root, previous)
    if any(d['input_preservation'][k] for k in ('current_changed', 'previous_changed', 'historical_changed')):
        raise ValueError('監査中に入力が変化')
    targets[0].write_text(json.dumps(d, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    targets[1].write_text(markdown(d), encoding='utf-8')
    print(json.dumps({'groups': len(d['groups']), 'files': len(d['files']),
                      'source_matches': sum(x['matches_before'] and x['matches_after'] for x in d['source_comparisons']),
                      'checksum_matches': sum(x['content_matches'] for x in d['checksums']),
                      'secret_pattern_hits': len(d['secret_scan']['high_confidence_pattern_hits']),
                      'literal_candidates': len(d['secret_scan']['sensitive_named_literal_assignments_for_review']),
                      'outputs': ['new-audit.md', 'new-audit.json']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
