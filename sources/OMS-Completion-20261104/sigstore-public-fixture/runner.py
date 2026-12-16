#!/home/user/workspace/audit-env/bin/python
"""Read-only public-bundle verification. No signing or OIDC calls."""
import base64
import datetime as dt
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent
REPO = Path('/home/user/workspace/oms-impl-audit')
SOURCE = REPO / 'scripts/tests/v1.1.0-sigstore'
TEST = REPO / 'scripts/tests/test-verify-v1.1.0-sigstore.sh'
PYTHON = '/home/user/workspace/audit-env/bin/python'

def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def snapshot():
    return {str(p): {'sha256': digest(p), 'size': p.stat().st_size}
            for p in [TEST, *sorted(SOURCE.iterdir())] if p.is_file()}

def no_network():
    def guard(event, args):
        if event in ('socket.connect', 'socket.getaddrinfo', 'socket.sendto'):
            raise RuntimeError('NETWORK_BLOCKED_DURING_LOCAL_VERIFICATION')
    sys.addaudithook(guard)

def trust_child():
    # python-tuf uses urllib3 via ProxyEnvironment, not requests.
    from tuf.ngclient._internal.proxy import ProxyEnvironment
    original = ProxyEnvironment.request
    events = ROOT / 'network-events.jsonl'
    def request(session, method, url, **kwargs):
        item = {'started_at': dt.datetime.now(dt.timezone.utc).isoformat(),
                'method': method, 'url': url}
        start = time.monotonic()
        try:
            if method.upper() != 'GET' or not url.startswith('https://tuf-repo-cdn.sigstore.dev/'):
                raise RuntimeError('Only public production TUF GET is allowed')
            import urllib3
            kwargs['timeout'] = urllib3.Timeout(connect=8, read=15)
            result = original(session, method, url, **kwargs)
            item.update(status_code=result.status)
            return result
        except Exception as exc:
            item['error'] = f'{type(exc).__name__}: {exc}'
            raise
        finally:
            item['elapsed_seconds'] = time.monotonic() - start
            with events.open('a') as f:
                f.write(json.dumps(item) + '\n')
    ProxyEnvironment.request = request
    from sigstore.models import ClientTrustConfig
    config = ClientTrustConfig.production(offline=False)
    (ROOT / 'trust-config.json').write_text(config._inner.to_json())
    print('TUF-validated production client trust config saved; no offline fallback.')

def verify_child(case):
    no_network()
    from sigstore.models import Bundle
    info = json.loads((ROOT / 'cases' / case / 'case.json').read_text())
    stage = 'bundle_parser'
    try:
        Bundle.from_json(Path(info['bundle']).read_bytes())
        print('BUNDLE_PARSER_ACCEPTED', flush=True)
        stage = 'verification'
        # Invoke the actual model-signing CLI after the independent parser probe.
        from model_signing._cli import main as cli
        sys.argv = ['model_signing', *info['cli_args']]
        cli()
    except SystemExit:
        raise
    except Exception as exc:
        print(f'STAGE={stage}; EXCEPTION={type(exc).__module__}.{type(exc).__name__}', file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)

def command(name, argv, env, timeout):
    start = time.monotonic()
    record = {'name': name, 'cmd': argv, 'cwd': str(ROOT),
              'started_at': dt.datetime.now(dt.timezone.utc).isoformat(),
              'timeout_seconds': timeout}
    process = subprocess.Popen(argv, cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, start_new_session=True)
    expired = False
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        expired = True
        # Kill only this child process group, never the parent or other sessions.
        os.killpg(process.pid, signal.SIGKILL)
        stdout, stderr = process.communicate()
    record.update(exit_code=process.returncode, timed_out=expired, stdout=stdout,
                  stderr=stderr, elapsed_seconds=time.monotonic()-start,
                  finished_at=dt.datetime.now(dt.timezone.utc).isoformat())
    (ROOT / 'records' / f'{name}.stdout.txt').write_text(stdout)
    (ROOT / 'records' / f'{name}.stderr.txt').write_text(stderr)
    write_json(ROOT / 'records' / f'{name}.json', record)
    return record

def classify(record):
    text = record['stdout'] + record['stderr']
    if record['timed_out']:
        return 'timeout_not_success'
    if record['exit_code'] == 0:
        return 'accepted'
    if 'BUNDLE_PARSER_ACCEPTED' not in record['stdout']:
        return 'structural_parser_rejection'
    if 'NETWORK_BLOCKED' in text:
        return 'unexpected_network_not_success'
    if 'Signature mismatch:' in text:
        return 'listed_file_integrity_rejection'
    if 'identity' in text.lower() or 'issuer' in text.lower():
        return 'identity_or_issuer_policy_rejection'
    if any(x in text.lower() for x in ['inclusion', 'checkpoint', 'signature', 'merkle', 'entry']):
        return 'cryptographic_evidence_rejection'
    return 'other_verification_error_not_success'

def inventory():
    manifest = ROOT/'all-paths.json'
    files = sorted({str(p.resolve()) for p in ROOT.rglob('*') if p.is_file()} | {str(manifest)})
    write_json(manifest, {'output_root':str(ROOT), 'files':files})
    print(f'Complete output inventory: {manifest}; {len(files)} files')

def main():
    started = time.monotonic()
    if (ROOT/'summary.json').exists():
        archive = ROOT/'initial-run-uninstrumented-network'
        archive.mkdir(exist_ok=False)
        for name in ['records','cases','cache','data','config','home','tmp',
                     'source-before.json','source-after.json','provenance.json',
                     'summary.json','trust-config.json','source-test-verify-v1.1.0-sigstore.sh']:
            path = ROOT/name
            if path.exists():
                shutil.move(str(path),str(archive/name))
    for name in ['records', 'cases', 'cache', 'data', 'config', 'home', 'tmp']:
        (ROOT / name).mkdir(exist_ok=True)
    # Allowlisted inputs only: never traverse keys, credentials, or arbitrary repo files.
    before = snapshot()
    test = TEST.read_text()
    identities = set(re.findall(r'--identity\s+([^\s\\]+)', test))
    issuers = set(re.findall(r'--identity_provider\s+([^\s\\]+)', test))
    assert len(identities) == len(issuers) == 1
    identity, issuer = next(iter(identities)), next(iter(issuers))
    assert importlib.metadata.version('model-signing') == '1.1.1'
    assert importlib.metadata.version('sigstore') == '4.0.0'
    write_json(ROOT / 'source-before.json', before)
    shutil.copyfile(TEST, ROOT / 'source-test-verify-v1.1.0-sigstore.sh')
    bundle = json.loads((SOURCE / 'model.sig').read_text())
    payload = json.loads(base64.b64decode(bundle['dsseEnvelope']['payload']))
    listed = [x['name'] for x in payload['predicate']['resources']]
    assert listed == ['signme-1', 'signme-2']
    write_json(ROOT / 'provenance.json', {
        'python': PYTHON, 'versions': {p: importlib.metadata.version(p) for p in ['model-signing','sigstore']},
        'identity': identity, 'issuer': issuer, 'expectations_source': str(TEST),
        'expectations_lines': [6,7,21,22], 'bundle_source': str(SOURCE/'model.sig'),
        'listed_files': listed, 'unverified_payload_for_mutation_selection_only': payload,
        'limitations': 'Historical public bundle verified now; no new signing, no OIDC experiment, no service availability or monitoring guarantee.'})
    env = {'PATH': '/usr/bin:/bin', 'HOME': str(ROOT/'home'),
           'XDG_CACHE_HOME': str(ROOT/'cache'), 'XDG_DATA_HOME': str(ROOT/'data'),
           'XDG_CONFIG_HOME': str(ROOT/'config'), 'TMPDIR': str(ROOT/'tmp'),
           'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUNBUFFERED': '1', 'LANG': 'C.UTF-8'}
    network = command('trust-root-acquisition', [PYTHON, str(ROOT/'runner.py'), '--trust-child'], env, 110)
    cases = ['normal', 'wrong-identity', 'wrong-issuer', 'listed-bytes-changed',
             'log-evidence-removed', 'log-proof-hash-tampered', 'log-set-tampered', 'dsse-signature-tampered']
    results = []
    for case in cases:
        case_dir = ROOT/'cases'/case
        case_dir.mkdir(exist_ok=True)
        fixture = case_dir / 'v1.1.0-sigstore'
        fixture.mkdir(exist_ok=True)
        for name in ['model.sig', 'signme-1', 'signme-2', 'ignore-me']:
            assert not (SOURCE/name).is_symlink()
            shutil.copyfile(SOURCE/name, fixture/name)
        altered = json.loads(json.dumps(bundle))
        def flip(value):
            data = bytearray(base64.b64decode(value)); data[-1] ^= 1
            return base64.b64encode(data).decode()
        if case == 'listed-bytes-changed':
            with (fixture/'signme-1').open('ab') as f:
                f.write(b'\nAUDIT_MUTATION\n')
        elif case == 'log-evidence-removed':
            altered['verificationMaterial']['tlogEntries'] = []
        elif case == 'log-proof-hash-tampered':
            proof = altered['verificationMaterial']['tlogEntries'][0]['inclusionProof']
            proof['hashes'][0] = flip(proof['hashes'][0])
        elif case == 'log-set-tampered':
            promise = altered['verificationMaterial']['tlogEntries'][0]['inclusionPromise']
            promise['signedEntryTimestamp'] = flip(promise['signedEntryTimestamp'])
        elif case == 'dsse-signature-tampered':
            sig = altered['dsseEnvelope']['signatures'][0]
            sig['sig'] = flip(sig['sig'])
        if case not in ['normal','wrong-identity','wrong-issuer','listed-bytes-changed']:
            write_json(fixture/'model.sig', altered)
        args = ['verify','sigstore','--identity', '[IDENTITY-WITHHELD]' if case=='wrong-identity' else identity,
                '--identity_provider', 'https://wrong-issuer.example.invalid' if case=='wrong-issuer' else issuer,
                '--trust_config',str(ROOT/'trust-config.json'), '--ignore-paths',str(fixture/'ignore-me'),
                '--signature',str(fixture/'model.sig'),str(fixture)]
        write_json(case_dir/'case.json', {'bundle':str(fixture/'model.sig'), 'cli_args': args,
                                        'mutation':case, 'network_allowed':False})
        if network['exit_code'] != 0 or network['timed_out']:
            results.append({'name':case,'classification':'not_run_trust_acquisition_failed','success':False})
            continue
        remaining = 440-(time.monotonic()-started)
        if remaining <= 0:
            results.append({'name':case,'classification':'not_run_total_budget_exhausted','success':False})
            continue
        result = command(case, [PYTHON,str(ROOT/'runner.py'),'--verify-child',case],env,min(30,remaining))
        result['effective_model_signing_cli_argv'] = [PYTHON,'-m','model_signing',*args]
        result['classification'] = classify(result)
        result['parser_accepted'] = 'BUNDLE_PARSER_ACCEPTED' in result['stdout']
        result['success'] = result['classification']=='accepted'
        write_json(ROOT/'records'/f'{case}.json', result)
        results.append(result)
    after = snapshot()
    write_json(ROOT/'source-after.json',after)
    write_json(ROOT/'summary.json', {'started_at':network['started_at'],
        'elapsed_seconds':time.monotonic()-started,'network_budget_seconds':110,
        'trust_acquisition_succeeded': network['exit_code']==0 and not network['timed_out'],
        'source_unchanged':before==after,'cases':results})
    print(json.dumps({'source_unchanged':before==after, 'cases':[
        {'name':r['name'],'exit_code':r.get('exit_code'),'classification':r['classification']}
        for r in results]},ensure_ascii=False,indent=2))
    assert before == after
    inventory()

if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--inventory':
        inventory()
    elif len(sys.argv)>1 and sys.argv[1]=='--trust-child':
        trust_child()
    elif len(sys.argv)>1 and sys.argv[1]=='--verify-child':
        verify_child(sys.argv[2])
    else:
        main()
