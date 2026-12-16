#!/usr/bin/env python3
"""Read-only audit then optional selective copy of 23 model_signing .py files.
Does NOT reconstruct historical execution provenance or change source files.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, re, shutil, sys
from pathlib import Path

HEX64 = re.compile(r'^[0-9a-f]{64}$')
REL = re.compile(r'(?:^|[\\/])model_signing[\\/]((?:[\w.\-]+[\\/])*[\w.\-]+\.py)(?:$|[^\w.\-/])')

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1<<20), b''): h.update(block)
    return h.hexdigest()

def rel_from_any(value: str):
    normalized = str(value).replace('\\', '/')
    m = REL.search(normalized)
    if not m: return None
    rel = m.group(1)
    p = Path(rel)
    if (p.is_absolute() or '..' in p.parts or not p.parts or p.suffix != '.py'
            or any(not re.fullmatch(r'[a-zA-Z0-9_.-]+', s) for s in p.parts)):
        return None
    return p.as_posix()

def read_source_hashes(path: Path):
    obj = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(obj, dict): raise ValueError('source hash input must be JSON object mapping full paths to SHA-256')
    manifest = {}
    for k,v in obj.items():
        rel = rel_from_any(k)
        if rel is None: continue
        val = str(v).lower()
        if not HEX64.fullmatch(val): raise ValueError('invalid SHA256 value for: '+rel)
        if rel in manifest and manifest[rel] != val: raise ValueError('conflicting hashes: '+rel)
        manifest[rel] = val
    if len(manifest) != 23: raise ValueError(f'expected exactly 23 model_signing Python sources; got {len(manifest)}')
    return manifest

def read_csv_names(path: Path, known: set[str]):
    # Accept paths spelled as model_signing/... or relative paths listed in the historical hash JSON.
    found = set()
    with path.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.reader(f):
            for cell in row:
                rel = rel_from_any(cell)
                if rel is not None: found.add(rel)
                else:
                    candidate = cell.strip().replace('\\', '/').strip('`\"\' ')
                    if candidate in known: found.add(candidate)
    return found

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--hashes', type=Path, required=True, help='The ORIGINAL run-001/source-hashes-before.json')
    ap.add_argument('--package', type=Path, required=True, help='Explicit model_signing source package directory (do not use a new pip install)')
    ap.add_argument('--csv', type=Path, help='Authoritative github-reproduction/docs/不足ソース一覧.csv; strongly recommended')
    ap.add_argument('--collect', action='store_true', help='Copy matching files and report only after successful dry-check')
    ap.add_argument('--out', type=Path, help='NEW and absent output directory for --collect')
    args=ap.parse_args()
    if args.collect and args.out is None: ap.error('--collect requires --out')
    hashes = args.hashes.expanduser().resolve(strict=True)
    package = args.package.expanduser().resolve(strict=True)
    if package.name != 'model_signing' or not package.is_dir(): raise ValueError('--package must point at model_signing package dir')
    expected = read_source_hashes(hashes)
    list_ok = False
    if args.csv:
        csvpath = args.csv.expanduser().resolve(strict=True)
        listed=read_csv_names(csvpath,set(expected))
        if listed != set(expected):
            print('CSV LIST DIFF: expected-but-unlisted', sorted(set(expected)-listed))
            print('CSV LIST DIFF: CSV-but-not-manifest', sorted(listed-set(expected)))
            raise ValueError('CSV target list differs from the 23 files in the preserved source hash record')
        list_ok = True
    else:
        print('NOTE: authoritative 不足ソース一覧.csv was NOT provided; this check uses the 23 entries in source-hashes-before.json.')
    rows=[]
    for rel, wanted in sorted(expected.items()):
        # Prevent following symlinks in any path component.
        current = package
        parts = Path(rel).parts
        for part in parts:
            current = current / part
            if current.is_symlink():
                break
        if any((package.joinpath(*parts[:i])).is_symlink() for i in range(1,len(parts)+1)):
            status='SYMLINK_REJECTED'; got=''; size=0
        elif not current.is_file():
            status='MISSING'; got=''; size=0
        else:
            got=digest(current); size=current.stat().st_size
            status='MATCH' if got == wanted else 'SHA256_MISMATCH'
        rows.append({'relative_path':'model_signing/'+rel,'expected_sha256':wanted,
                     'observed_sha256':got,'size_bytes':size,'status':status})
    print(f'Expected files: {len(rows)} / MATCH: {sum(r["status"]=="MATCH" for r in rows)} / CSV list verified: {list_ok}')
    for row in rows:
        print(f'{row["status"]:18} {row["relative_path"]}')
    all_good = all(r['status']=='MATCH' for r in rows)
    if not all_good:
        print('NOT COMPLETE. Do not replace historical inputs or silently use newly installed package versions.',file=sys.stderr)
        return 2
    if not args.collect:
        print('CHECK PASS (content hashes only). This does NOT prove these paths were loaded on the historical run date.')
        return 0
    out=args.out.expanduser()
    if out.exists(): raise FileExistsError(f'output already exists: {out}; choose a fresh path')
    out.mkdir(parents=True)
    source_out=out/'sources'/'model_signing'
    source_out.mkdir(parents=True)
    for r in rows:
        rel=Path(r['relative_path']).relative_to('model_signing')
        dest=source_out/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(package/rel, dest)  # content only; do not impersonate original timestamps
        if digest(dest)!=r['expected_sha256']:
            raise RuntimeError(f'copy verification failure: {rel}')
    with (out/'verification.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    (out/'scope.json').write_text(json.dumps({
        'result':'MATCHING_BYTES_COLLECTED_NOT_PROVEN_EXECUTION_ORIGIN',
        'files':23,'csv_list_confirmed':list_ok,
        'source_hash_record_sha256':digest(hashes),
        'note':'The copied files match the recorded historical SHA256 values byte-for-byte. Source collection today is not a record of historical MS_MAIN, import location, or execution timestamp.'
    },ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with (out/'SHA256SUMS').open('w',encoding='utf-8') as f:
        for p in sorted(out.rglob('*')):
            if p.is_file() and p.name!='SHA256SUMS':
                f.write(f'{digest(p)}  {p.relative_to(out).as_posix()}\n')
    print('COPIED AND VERIFIED:',out)
    print('Required manual review: inspect these 23 Python source files for secrets/licensing before sharing.')
    return 0

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError, OSError, json.JSONDecodeError) as e:
        print('ERROR:',e,file=sys.stderr);sys.exit(2)
