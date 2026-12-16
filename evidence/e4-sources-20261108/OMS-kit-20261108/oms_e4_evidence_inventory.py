#!/usr/bin/env python3
"""Collect ONLY selected E4c/E4d evidence; never assert current CLI path equals historical MS_MAIN."""
from __future__ import annotations
import argparse,csv,hashlib,json,re,shutil,sys
from pathlib import Path

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()

def inspect(path, kind):
 if not path or not path.is_file(): return {'kind':kind,'found':False,'sha256':None}
 return {'kind':kind,'found':True,'sha256':sha(path),'size_bytes':path.stat().st_size,
         'file_mtime_ns_current_metadata_only':path.stat().st_mtime_ns}

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--m6',type=Path,required=True,help='m6 directory with run_m6.sh and m6_results.csv')
 ap.add_argument('--work',type=Path,required=True,help='work directory containing log_E4c.txt and log_E4d.txt')
 ap.add_argument('--console',type=Path,help='Existing m6-console.log, if saved')
 ap.add_argument('--cli-candidate',type=Path,help='CURRENT CLI candidate for hash identification only; not proof of historical use')
 ap.add_argument('--hash-hint',help='64-character hash at top of memo, to identify its object if possible')
 ap.add_argument('--out',type=Path,required=True)
 ap.add_argument('--check',action='store_true',help='Inspect, but do not create an output folder')
 args=ap.parse_args()
 m6=args.m6.expanduser(); work=args.work.expanduser()
 paths={'script':m6/'run_m6.sh','results_csv':m6/'m6_results.csv',
        'E4c_log':work/'log_E4c.txt','E4d_log':work/'log_E4d.txt'}
 if args.console: paths['console']=args.console.expanduser()
 if args.cli_candidate: paths['cli_candidate']=args.cli_candidate.expanduser()
 inspected={k:inspect(p,k) for k,p in paths.items()}
 for k,x in inspected.items():print(k, 'FOUND' if x['found'] else 'NOT_FOUND', x['sha256'] or '')
 required=['script','results_csv','E4c_log','E4d_log']
 if any(not inspected[k]['found'] for k in required):
  print('Some requested raw evidence is missing. Do not recreate historical logs by re-running.',file=sys.stderr)
  return 2
 for rowid in ('E4c','E4d'):
  with paths['results_csv'].open(encoding='utf-8-sig',newline='') as f:
   matches=[r for r in csv.DictReader(f) if (r.get('id') or '').strip()==rowid]
  print(rowid,'CSV',matches)
  if len(matches)!=1: print('WARNING: missing or duplicate row for '+rowid,file=sys.stderr)
 hint=args.hash_hint.lower() if args.hash_hint else None
 matched=[]
 if hint:
  if not re.fullmatch('[0-9a-f]{64}',hint): raise ValueError('--hash-hint requires full 64 hex chars')
  matched=[k for k,x in inspected.items() if x['sha256']==hint]
  print('MEMO HASH IDENTIFIED AS:',', '.join(matched) if matched else 'UNKNOWN among the supplied candidate files')
 note=('The E4c/E4d invocation syntax is recorded in run_m6.sh. Its $MS_MAIN is '
       'expanded only at runtime; the historical value, exact resolved CLI binary, '
       'its SHA256 at execution time, and exact execution timestamp are NOT proven '
       'by the CSV/logs or by current shell variables and file metadata. '
       'A current candidate CLI SHA is for identification only. '
       'Use contemporaneous timestamped process logs or execution-specific records if available.')
 if args.check: print('NO FILES COPIED (check only).');return 0
 out=args.out.expanduser()
 if out.exists(): raise FileExistsError(f'output already exists: {out}')
 out.mkdir(parents=True)
 raw=out/'selected_evidence';raw.mkdir()
 for k,p in paths.items():
  if not p.is_file() or k=='cli_candidate': continue  # do not copy installed CLI binary
  out_name={'script':'run_m6.sh','results_csv':'m6_results.csv','E4c_log':'log_E4c.txt',
            'E4d_log':'log_E4d.txt','console':'m6-console.log'}[k]
  shutil.copyfile(p,raw/out_name)
 report={'scope':'existing_evidence_inventory_not_execution_reconstruction',
         'known_historical_MS_MAIN_value':'NOT_CONFIRMED',
         'historical_CLI_SHA256':'NOT_CONFIRMED',
         'exact_execution_timestamp':'NOT_CONFIRMED',
         'hash_hint':hint,'hash_hint_matching_object_types':matched,
         'evidence_files':inspected,'caution':note}
 (out/'E4_provenance_inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 (out/'E4_provenance_memo.md').write_text('''# E4c/E4d 既存実行証拠メモ（履歴との同定は未確定）

- 当日 `MS_MAIN` の実値：**未確認**。現在の `printenv MS_MAIN` では代用しない。
- 当日使用したCLI本体のSHA-256：**未確認**。現在のCLIハッシュでは代用しない。
- 当日の実際の実行日時：**未確認**。ファイルのmtimeは実行日時の証明ではない。
- 実行コマンドの構文：添付した `run_m6.sh` の `rec E4c`、`rec E4d` を参照。`$MS_MAIN` の実値展開は未確認。
- 結果と紐付く既存資料：`m6_results.csv` と `log_E4c.txt`、`log_E4d.txt`。
- メモ冒頭の64桁の対象：**'''+(', '.join(matched) if matched else '未同定')+'''**（比較候補は `E4_provenance_inventory.json` に明記）。
- データ取得方法：**当日残存ファイルの選別コピー**。新規のCLI実行は行っていない。
- 提出後も「当日のMS_MAIN未保存」を維持する。

**確認欄（当日保存済みのタイムスタンプ付きコマンド履歴が別途見つかった場合のみ）：**

- 元ログファイル名：
- ログの取得時点／改変の有無：
- 当日の実パス／実コマンド／日時：
- CLIハッシュが同じ実体に結び付く根拠：
''',encoding='utf-8')
 with (out/'SHA256SUMS').open('w') as f:
  for p in sorted(out.rglob('*')):
   if p.is_file() and p.name!='SHA256SUMS': f.write(sha(p)+'  '+p.relative_to(out).as_posix()+'\n')
 print('E4 selected records prepared:',out)
 print('You MUST manually review personal information in selected logs before sharing.')
 return 0

if __name__=='__main__':
 try: sys.exit(main())
 except (OSError,ValueError) as e:print('ERROR:',e,file=sys.stderr);sys.exit(2)
