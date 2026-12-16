#!/usr/bin/env python3
"""Check transformed public supplement bytes against the copy ledger, without launching tools."""
import argparse,collections,hashlib,json,re
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 if a.out.exists():raise SystemExit('refusing to overwrite existing output')
 ledger=json.loads((R/'provenance/supplement-copy-ledger.json').read_text());errors=[]
 for x in ledger:
  p=R/x['public_path']
  if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=x['public_sha256']:errors.append(x['public_path'])
 d=R/'evidence/supplement-20261107';rows=[];cases=[]
 tm=re.compile(r'^\s*([\w-]+)\s+\((all-traces|exists-trace)\):\s*(verified|falsified|analysis incomplete)',re.M)
 pv=re.compile(r'^RESULT\s+(.+?)\s+is\s+(true|false)\.',re.M)
 for p in sorted((d/'01_extension22/runs').glob('*/record.json')):
  s=(p.parent/'stdout.log').read_text();t=[{'name':m[0],'quantifier':m[1],'verdict':m[2]} for m in tm.findall(s)];v=[{'name':m[0],'quantifier':None,'verdict':m[1]} for m in pv.findall(s)];r=t or v;rows+=r;cases.append({'case':p.parent.name,'rows':len(r)})
 result={'scope':'public transformed bytes and saved stdout summaries only; received-original SHA list is not valid for redacted bytes; no prover/CLI execution','ledger_files':len(ledger),'hash_mismatches':errors,'cases':cases,'total_rows':len(rows),'verdicts':dict(collections.Counter(x['verdict'] for x in rows))}
 a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False,indent=2))
 expected={'verified':140,'falsified':4,'analysis incomplete':42,'true':5,'false':4}
 if errors or len(cases)!=22 or len(rows)!=195 or result['verdicts']!=expected:raise SystemExit(1)
if __name__=='__main__':main()
