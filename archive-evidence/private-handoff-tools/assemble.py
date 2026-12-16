#!/usr/bin/env python3
"""Explicit, read-only-source selection. Never opens private keys or auth caches."""
from pathlib import Path
import base64,csv,hashlib,json,re,shutil,subprocess
R=Path(__file__).resolve().parent
W=R.parents[1]
S=R/'sources'
EMAIL=re.compile(r'[A-Za-z0-9.!#$%&*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
ledger=[]; excluded=[]; fixtures=[]
def sha(b): return hashlib.sha256(b).hexdigest()
def save(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def copy(p,base=None,dest=None,approved_extracted=False):
    rel=p.relative_to(W)
    target=dest or S/rel
    if p.is_symlink():
        excluded.append({'source':str(rel),'reason':'symlink; not followed'}); return
    if any(x in rel.parts for x in ['__pycache__','private','private-cli-work','private-loader-work','loader-env','tools','cache','home','config','tmp','controls']+([] if approved_extracted else ['extracted'])):
        excluded.append({'source':str(rel),'reason':'private/environment/cache/extracted subtree'}); return
    if p.suffix in ['.zip','.gz','.pdf','.eps','.png','.tex','.pyc','.key','.csr','.srl','.so','.o','.cmx','.cmi']:
        excluded.append({'source':str(rel),'reason':'excluded format or private material'}); return
    if p.suffix in ['.sig']:
        excluded.append({'source':str(rel),'reason':'bundle withheld pending identity/redistribution permission'}); return
    data=p.read_bytes()
    if b'PRIVATE KEY-----' in data:
        excluded.append({'source':str(rel),'reason':'private-key marker; never copied'}); return
    # No signed authentication artifact is rewritten and then called authentic.
    if b'rawBytes' in data and (b'verificationMaterial' in data or b'x509' in data):
        excluded.append({'source':str(rel),'reason':'embedded certificate/bundle withheld'}); return
    try: text=data.decode('utf-8')
    except UnicodeDecodeError:
        excluded.append({'source':str(rel),'reason':'non-text not allowlisted'}); return
    # Local synthetic example identities are not personal authentication data.
    redactions=[]
    def redact(m):
        if m.group().endswith(('@example.org','@invalid.example','@example.com')): return m.group()
        redactions.append('email identity'); return '[IDENTITY-WITHHELD]'
    out=EMAIL.sub(redact,text).encode()
    target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(out)
    ledger.append({'source':str(rel),'path':str(target.relative_to(R)),'source_sha256':sha(data),'sha256':sha(out),'bytes':len(out),'transformation':'redacted email identity only' if redactions else 'byte-identical'})
def tree(name,sub):
    root=W/name/sub
    if root.is_file(): copy(root); return
    for p in sorted(root.rglob('*')):
        if p.is_file() or p.is_symlink(): copy(p)

name='OMS-Reproduction-20261104'
for sub in ['run_evidence.py','environment.json','tool-manifest.json','model-manifest.json','measurements.csv','all-verdicts.csv','runs','baseline','extensions','generated','logs','loader_experiment.py','loader-results.json','loader-logs','regression-check.json','検証結果と次の手順.md']:
    tree(name,sub)
# Quarantine the cumulative-child-RSS harness, old summaries, and active shell recipes.
for entry in list(ledger):
    p=R/entry['path']
    if '/baseline/' in entry['path'] and any(t in entry['path'] for t in ['/scripts/bench.py','/results/','/Makefile','/.github/']):
        new=R/'historical-not-authoritative'/Path(entry['path']).relative_to('sources')
        new.parent.mkdir(parents=True,exist_ok=True); p.rename(new); entry['path']=str(new.relative_to(R))
for sub in ['formal','filesystem','sigstore-public-fixture/records','sigstore-public-fixture/initial-run-uninstrumented-network/records','sigstore-public-fixture/network-events.jsonl','sigstore-public-fixture/summary.json','sigstore-public-fixture/provenance.json','sigstore-public-fixture/runner.py','sigstore/sigstore_author_run.py','sigstore/著者側のSigstore手順.md','environment-supplement.json','measurement-policy.json','P2_ツール間対応.md']:
    tree('OMS-Completion-20261104',sub)
for sub in ['p3','author-validation/runs','author-validation/summary.json','author-validation/independent-records.json','author-validation/supplemental-records.json','author-validation/evidence-checks.json','author-validation/signed-subject.json','author-validation/trust-material-inventory.json','author-validation/warning-analysis.json','author-validation/warning-analysis.logs.txt','author-validation/warning-analysis.md','author-validation/validate_author.py','author-validation/結果メモ.md']:
    tree('OMS-Followup-20261104',sub)
# Author verification-only raw streams, never policy, signing/auth records or bundles.
author=W/'OMS-Followup-20261104/author-validation/extracted/author-sigstore-run/verification'
for p in sorted(author.iterdir()):
    if p.name.startswith(('S1-','S2-','S3-','S4-','S5-')) and p.suffix=='.log' or p.name in ['records.json','bundle-structure.json','bundle-sha256.json']:
        copy(p,dest=S/'OMS-Followup-20261104/author-validation/author-verification-redacted'/p.name,approved_extracted=True)
for name in ['OMS-P3-FullPrefix-20261106','OMS-P3-PrefixClosure-20261106']:
    tree(name,'proof'); tree(name,'review')
tree('OMS-MajorRevision-20261106','claim-evidence-index.csv')
tree('OMS-MajorRevision-20261106','supporting-evidence')
# Resolve one cited mathematical dependency absent from the requested two proof trees.
for sub in ['mapping/厳密証明.md','mapping/引継ぎ式.spthy.inc']:
    tree('OMS-P3-Bridge-20261106',sub)

# Individual inspection of synthetic public keys/certificates ONLY. Never open keys.
pubroot=W/'OMS-Reproduction-20261104/private-cli-work'
for filename in ['pub.pem','p2.pem','ca.crt','alice.crt','mallory.crt']:
    p=pubroot/filename
    if not p.exists(): continue
    raw=p.read_bytes()
    kind='certificate' if b'BEGIN CERTIFICATE' in raw else 'public-key' if b'BEGIN PUBLIC KEY' in raw else 'unrecognized'
    entry={'source':str(p.relative_to(W)),'sha256':sha(raw),'type':kind,'decision':'withhold'}
    if kind in ['certificate','public-key']:
        cmd=['openssl','x509','-in',str(p),'-noout','-subject','-issuer','-dates','-ext','subjectAltName'] if kind=='certificate' else ['openssl','pkey','-pubin','-in',str(p),'-noout','-text']
        q=subprocess.run(cmd,capture_output=True,text=True)
        info=q.stdout+q.stderr
        synthetic=not any(not x.endswith(('@example.org','@example.com')) for x in EMAIL.findall(info))
        entry.update(inspect_exit=q.returncode,inspection=info,synthetic_identity_only=synthetic)
        if q.returncode==0 and synthetic and b'PRIVATE KEY' not in raw:
            target=R/'fixtures/local-public'/filename; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(raw)
            entry['decision']='include synthetic public test material; not signing material'
            ledger.append({'source':str(p.relative_to(W)),'path':str(target.relative_to(R)),'source_sha256':sha(raw),'sha256':sha(raw),'bytes':len(raw),'transformation':'byte-identical; individually inspected public material'})
    fixtures.append(entry)
for group in ['OMS-Completion-20261104/filesystem/run-00'+str(i)+'/public.pem' for i in range(1,6)]:
    p=W/group
    data=p.read_bytes()
    q=subprocess.run(['openssl','pkey','-pubin','-in',str(p),'-noout'],capture_output=True,text=True)
    fixtures.append({'source':group,'sha256':sha(data),'type':'public-key','inspect_exit':q.returncode,'decision':'included' if q.returncode==0 else 'withhold','inspection':q.stderr})
    assert q.returncode==0 and b'PRIVATE KEY' not in data
fixtures += [dict(source='OMS-Followup-20261104/author-validation/extracted/** and controls/*.sig',type='author OIDC certificate/bundle/policy',decision='withheld in full; private email-bearing authentication evidence; permission not established'),dict(source='OMS-Completion-20261104/sigstore-public-fixture/data and cases',type='upstream email-bearing public bundle',decision='withheld conservatively; upstream public origin is not blanket permission for this distribution')]
save(R/'provenance/copy-ledger.json',ledger)
save(R/'provenance/excluded-files.json',excluded)
save(R/'provenance/fixture-decisions.json',fixtures)
save(R/'provenance/selection.json',{'source_roots':[str(W/x) for x in ['OMS-Reproduction-20261104','OMS-Completion-20261104','OMS-Followup-20261104','OMS-P3-FullPrefix-20261106','OMS-P3-PrefixClosure-20261106']],'raw_logs':'all eligible text raw records in selected evidence subtrees; symlinks/private keys/environments/bundles excluded','proof_rerun':False,'policy':'No PDFs, no venvs, no tool binaries, no private work directories, no OIDC identity material. Formal source/log bytes preserved. Email-redacted derived records disclosed per file.'})
print(json.dumps({'copied':len(ledger),'excluded':len(excluded),'bytes':sum(x['bytes'] for x in ledger),'fixture_decisions':len(fixtures)},ensure_ascii=False))
