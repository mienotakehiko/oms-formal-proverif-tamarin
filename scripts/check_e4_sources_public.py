#!/usr/bin/env python3
"""Inspect transformed public supplement without executing received code."""
import argparse,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--out',type=Path,required=True);x=a.parse_args();assert not x.out.exists(),'refuse overwrite'
 rows=json.loads((R/'provenance/e4-sources-copy-ledger.json').read_text());errors=[];sources=[]
 for row in rows:
  p=R/row['public_path']
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=row['public_sha256']:errors.append(row['public_path'])
  if '/sources/model_signing/' in str(p) and p.suffix=='.py':sources.append(p)
 result={'scope':'public derivative byte hashes, not execution or original process authenticity','copied_files':len(rows),'source_files':len(sources),'hash_mismatches':errors,'original_hashes':'see received audit; redactions may change bytes'}
 x.out.parent.mkdir(parents=True,exist_ok=True);x.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,indent=2));assert not errors and len(sources)==23
if __name__=='__main__':main()
