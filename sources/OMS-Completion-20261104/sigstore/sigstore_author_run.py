#!/usr/bin/env python3
"""Author-operated public-service experiment. Never records OAuth interactions.
Only generated harmless fixtures are signed. Signing requires explicit consent.
"""
import argparse
import base64
import datetime
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
import time
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent

def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding='utf-8')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('step', choices=['prepare', 'sign', 'verify', 'collect'])
    ap.add_argument('--work', type=Path, default=BASE/'author-sigstore-run')
    ap.add_argument('--identity')
    ap.add_argument('--issuer')
    ap.add_argument('--consent-public-log', action='store_true')
    ap.add_argument('--staging', action='store_true')
    a = ap.parse_args()
    w = a.work.resolve()
    model, bundle = w/'model', w/'model.sig'
    cli = [sys.executable, '-m', 'model_signing']
    if a.step == 'prepare':
        w.mkdir(parents=True, exist_ok=False)
        model.mkdir()
        (model/'config.json').write_text('{"fixture":"OMS-public-service-test","version":1}\n', encoding='utf-8')
        (model/'weights.txt').write_text('Harmless local research fixture. Not a trained model.\n', encoding='utf-8')
        packages = sorted((x.metadata['Name'], x.version) for x in importlib.metadata.distributions() if x.metadata.get('Name'))
        assert importlib.metadata.version('model-signing') == '1.1.1', 'Use model-signing==1.1.1'
        write_json(w/'environment.json', dict(python=sys.version, platform=platform.platform(), packages=packages,
                   service='staging' if a.staging else 'production', created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        for cmd, name in [(['--version'],'cli-version'), (['sign','sigstore','--help'],'sign-help'), (['verify','sigstore','--help'],'verify-help')]:
            p = subprocess.run(cli+cmd, capture_output=True, text=True)
            (w/(name+'.txt')).write_text(p.stdout+p.stderr, encoding='utf-8')
            if p.returncode: raise RuntimeError(name+' failed')
        write_json(w/'fixture-sha256.json', {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in model.iterdir()})
        print('Prepared:', w)
        return
    env = json.loads((w/'environment.json').read_text(encoding='utf-8'))
    service_args = ['--use_staging'] if env['service']=='staging' else []
    if a.step == 'sign':
        if not a.consent_public_log:
            raise SystemExit('STOP: signing can publish identity/certificate and signing metadata. Read the guide, then pass --consent-public-log.')
        if bundle.exists(): raise SystemExit('STOP: model.sig exists. Use a new work directory; do not overwrite evidence.')
        cmd = cli+['sign','sigstore',str(model),'--signature',str(bundle),*service_args]
        started = datetime.datetime.now(datetime.timezone.utc).isoformat(); t=time.monotonic()
        # Deliberately inherit terminal: OAuth URLs/codes/tokens are NOT logged.
        p = subprocess.run(cmd)
        write_json(w/'sign-record.json', dict(command=cmd, started_utc=started, wall_s=time.monotonic()-t,
                   exit_code=p.returncode, auth_transcript='not captured by design'))
        if p.returncode or not bundle.is_file(): raise SystemExit('Signing incomplete. Do not report success or send authentication codes.')
        print('Bundle saved. Next supply your independently expected identity and issuer to verify.')
        return
    if a.step == 'verify':
        if not a.identity or not a.issuer: raise SystemExit('--identity and --issuer are required; choose the intended signer, not an arbitrary identity from an untrusted bundle.')
        if not bundle.is_file(): raise SystemExit('model.sig missing; sign first.')
        log=w/'verification'; log.mkdir(exist_ok=False)
        write_json(log/'expected-policy.json', dict(identity=a.identity,issuer=a.issuer))
        records=[]
        def test(name, identity, issuer, sig=bundle):
            cmd=cli+['verify','sigstore',str(model),'--signature',str(sig),'--identity',identity,'--identity_provider',issuer,*service_args]
            t=time.monotonic(); p=subprocess.run(cmd,capture_output=True,text=True)
            (log/(name+'.stdout.log')).write_text(p.stdout,encoding='utf-8')
            (log/(name+'.stderr.log')).write_text(p.stderr,encoding='utf-8')
            text=p.stdout+p.stderr
            infra=any(x in text for x in ['Traceback','ModuleNotFoundError','ImportError','No such option','No such command'])
            category='accepted' if p.returncode==0 and 'Verification succeeded' in text else ('verification-rejected-review-reason' if 'Verification failed' in text and not infra else 'infrastructure-or-unclassified-failure')
            rec=dict(test=name,command=cmd,exit_code=p.returncode,wall_s=time.monotonic()-t,category=category)
            records.append(rec); write_json(log/'records.json',records)
            return rec
        baseline=test('S1-valid',a.identity,a.issuer)
        if baseline['category']!='accepted': raise SystemExit('Positive control failed. Stop and send only verification logs for diagnosis.')
        wrong='oms-unexpected-signer@invalid.example'
        if wrong==a.identity: wrong='different-signer@invalid.example'
        test('S2-wrong-identity',wrong,a.issuer)
        test('S3-wrong-issuer',a.identity,'https://invalid.example')
        target=model/'weights.txt'; original=target.read_bytes()
        try:
            target.write_bytes(original+b'Local benign alteration.\n')
            test('S4-changed-listed-bytes',a.identity,a.issuer)
        finally: target.write_bytes(original)
        raw=json.loads(bundle.read_text(encoding='utf-8'))
        vm=raw.get('verificationMaterial',{})
        entries=vm.get('tlogEntries',[])
        write_json(log/'bundle-structure.json',dict(media_type=raw.get('mediaType'),tlog_entry_count=len(entries),
                   entries=[dict(log_index=e.get('logIndex'),integrated_time=e.get('integratedTime'),
                   has_inclusion_proof='inclusionProof' in e,has_inclusion_promise='inclusionPromise' in e) for e in entries],
                   note='Structural observation only. Positive verification above is separate. No monitoring or compromise detection claim.'))
        vm['tlogEntries']=[]; altered=log/'missing-log-evidence.sig'; write_json(altered,raw)
        test('S5-missing-log-evidence',a.identity,a.issuer,altered)
        write_json(log/'bundle-sha256.json',dict(sha256=hashlib.sha256(bundle.read_bytes()).hexdigest()))
        print('Verification records saved. Review S2-S5 failure reasons; nonzero exit alone is not proof of the intended policy.')
        return
    if a.step == 'collect':
        if not (w/'verification/records.json').is_file(): raise SystemExit('Run verify before collect.')
        output=w.parent/(w.name+'-evidence.zip')
        if output.exists(): raise SystemExit('Archive already exists; preserve it rather than overwrite.')
        allowed=[p for p in w.iterdir() if p.is_file() and p.suffix in {'.json','.txt','.sig'}]
        allowed+=list(model.glob('*'))+list((w/'verification').glob('*'))
        with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
            for p in sorted(allowed):
                if p.is_file(): z.write(p,str(Path(w.name)/p.relative_to(w)))
        with zipfile.ZipFile(output) as z: assert z.testzip() is None
        print('Review before sharing: certificate/bundle contains PUBLIC identity. No OAuth transcript was recorded.')
        print('Evidence:',output)

if __name__=='__main__': main()
