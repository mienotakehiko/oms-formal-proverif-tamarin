#!/usr/bin/env python3
import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
checks=[]
for rec in sorted((R/'runs').glob('*/record.json')):
 r=json.loads(rec.read_text()); d=rec.parent; p=d/'input-model.spthy'
 if not p.exists():
  text=Path(r['model']).read_text()
  if r['label']=='03-linked-normalized':
   h=json.loads((R/'model-history.json').read_text())[r['label']]
   for a,b in h['replacements']: text=text.replace(a,b)
  assert sha(text.encode())==r['model_sha256'],r['label']
  p.write_text(text)
 assert sha(p.read_bytes())==r['model_sha256']
 proof=d/'proof.spthy'
 blocks={}
 if proof.exists():
  import re
  for part in re.split(r'(?m)^lemma ',proof.read_text())[1:]:
   blocks[part.split()[0].rstrip(':')]='by sorry' not in part
 for result in r['results']:
  if result['accepted']: assert blocks.get(result['lemma']),result
 checks.append(dict(label=r['label'],input_hash_matches=True,accepted_blocks_no_sorry=True))
(R/'proof-audit.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(checks))
