#!/usr/bin/env python3
"""Harmless, deterministic local filesystem/loader evidence. Not a product patch.
Run with audit-env Python -B. No install, network, external mutation or model code.
All outputs are exclusively under this script's fixed parent.
"""
import argparse
import base64
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import subprocess
import sys
import time
import traceback
import types

ROOT = Path(__file__).absolute().parent
EXPECTED = ROOT.resolve()  # adapter: isolated script parent is the write root
ORIGINAL = Path(os.environ.get('OMS_RECORDED_SOURCE', '/missing/set-OMS_RECORDED_SOURCE'))
AUDIT = Path(os.environ.get('OMS_AUDIT_ENV', '/missing/set-OMS_AUDIT_ENV'))
LOADER = Path(os.environ.get('OMS_LOADER_PYTHON', '/missing/set-OMS_LOADER_PYTHON'))
SOURCE = Path(os.environ.get('OMS_MODEL_SIGNING_SOURCE', '/missing/set-OMS_MODEL_SIGNING_SOURCE'))
LIMIT = 1024 * 1024


def sha(b):
    return hashlib.sha256(b).hexdigest()


def strict_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise GuardRejected('duplicate JSON key: ' + key)
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda s: (_ for _ in ()).throw(GuardRejected('nonfinite JSON')))


class GuardRejected(ValueError):
    pass


def canonical_name(name):
    # Deliberately narrow POSIX fixture grammar: no normalization-as-acceptance.
    if (not isinstance(name, str) or not name or '\\' in name or ':' in name
            or '\x00' in name or name.startswith('/')
            or any(p in ('', '.', '..') for p in name.split('/'))
            or str(PurePosixPath(name)) != name):
        raise GuardRejected('noncanonical resource name')
    return name


def parse_whole_payload(raw):
    """Only call on the exact payload of an already verified signature object."""
    doc = strict_json(raw)
    if doc['_type'] != 'https://in-toto.io/Statement/v1':
        raise GuardRejected('statement type')
    if doc['predicateType'] != 'https://model_signing/signature/v1.0':
        raise GuardRejected('predicate type')
    pred = doc['predicate']
    ser = pred['serialization']
    if ser['method'] != 'files' or ser['hash_type'] != 'sha256':
        raise GuardRejected('whole-file sha256 required; shards are not whole-file digests')
    if type(ser['allow_symlinks']) is not bool:
        raise GuardRejected('allow_symlinks must be bool')
    resources = pred['resources']
    if not isinstance(resources, list) or len(resources) > 32:
        raise GuardRejected('resource count')
    by_name = {}
    root_parts = []
    for resource in resources:
        name = canonical_name(resource['name'])
        if name in by_name:
            raise GuardRejected('duplicate resource name')
        if resource['algorithm'] != 'sha256' or not re.fullmatch('[0-9a-f]{64}', resource['digest']):
            raise GuardRejected('unsupported or malformed digest')
        by_name[name] = resource['digest']
        root_parts.append(bytes.fromhex(resource['digest']))
    # This proposal supports exactly this loader's only required file.
    if set(by_name) != {'tokenizer.json'}:
        raise GuardRejected('required-files exact whitelist mismatch')
    subjects = doc['subject']
    if len(subjects) != 1 or subjects[0]['digest'] != {'sha256': sha(b''.join(root_parts))}:
        raise GuardRejected('subject digest mismatch')
    return by_name


def acquire_regular_snapshot(folder, name):
    """One component only; reject symlinks, dirs and special files on Linux.
    O_NOFOLLOW on root and leaf; O_NONBLOCK avoids blocking on a FIFO before fstat.
    Trusted parents and no hostile mount changes are assumptions, not established.
    """
    canonical_name(name)
    if name != 'tokenizer.json':
        raise GuardRejected('only single-component required file supported')
    rootfd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=rootfd)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise GuardRejected('not regular file')
            with os.fdopen(fd, 'rb', closefd=False) as stream:
                snapshot = stream.read(LIMIT + 1)
            if len(snapshot) > LIMIT:
                raise GuardRejected('snapshot size limit')
            return snapshot
        finally:
            os.close(fd)
    finally:
        os.close(rootfd)


def bind_snapshot(snapshot, manifest):
    # Binding is to authenticated name + whole-file digest, not pre/post stat/hash.
    expected = manifest['tokenizer.json']
    actual = sha(snapshot)
    if actual != expected:
        raise GuardRejected('snapshot digest mismatch against authenticated tokenizer.json')
    return snapshot


def loader_worker(mode):
    import tokenizers
    from tokenizers import Tokenizer
    if mode == 'make':
        from tokenizers import models, pre_tokenizers
        value = int(sys.argv[3])
        vocab = {'[UNK]': 0, 'hello': value, 'filler': 3 - value}
        t = Tokenizer(models.WordLevel(vocab, unk_token='[UNK]'))
        t.pre_tokenizer = pre_tokenizers.Whitespace()
        print(t.to_str())
        return
    if mode == 'file':
        path = Path(sys.argv[3])
        before = sha(path.read_bytes())
        t = Tokenizer.from_file(str(path))
        result = dict(ids=t.encode('hello').ids, before=before,
                      after=sha(path.read_bytes()), loader='Tokenizer.from_file')
    elif mode == 'str':
        snapshot = sys.stdin.buffer.read()
        t = Tokenizer.from_str(snapshot.decode('utf-8', errors='strict'))
        result = dict(ids=t.encode('hello').ids, consumed_sha256=sha(snapshot),
                      loader='Tokenizer.from_str')
    else:
        raise ValueError(mode)
    result['tokenizers_version'] = tokenizers.__version__
    print(json.dumps(result))


def main():
    assert ROOT.resolve() == EXPECTED
    parser = argparse.ArgumentParser()
    parser.add_argument('--run-id', default='run-001')
    args = parser.parse_args()
    for needed in [ORIGINAL / 'loader_experiment.py', AUDIT / 'bin/model_signing', LOADER, SOURCE]:
        if not needed.exists():
            parser.error('adapter prerequisite missing: ' + str(needed))
    if not re.fullmatch('run-[0-9]{3}', args.run_id):
        parser.error('run-id must be run-NNN')
    run = ROOT / args.run_id
    run.mkdir(exist_ok=False)
    private = run / 'private'
    private.mkdir(mode=0o700)
    work = run / 'fixtures'
    work.mkdir()
    logs = run / 'logs'
    logs.mkdir()
    os.umask(0o077)
    records, cases = [], []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(private),
               XDG_CACHE_HOME=str(private / 'cache'), HOME=str(private))
    # Explicit audit hook denies Python-level writes outside the sole output root.
    def audit_hook(event, values):
        def check(path):
            if isinstance(path, (str, bytes, os.PathLike)):
                path = Path(os.fsdecode(path))
                if not path.is_absolute():
                    path = Path.cwd() / path
                if not path.resolve().is_relative_to(ROOT):
                    raise PermissionError('write outside experiment root denied')
        if event == 'open':
            path, mode, flags = values
            if (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND)):
                check(path)
        elif event in ('os.mkdir', 'os.remove', 'os.rmdir', 'os.chmod'):
            check(values[0])
        elif event in ('os.rename', 'os.link'):
            check(values[0]); check(values[1])
        elif event == 'os.symlink':
            check(values[1])
    sys.addaudithook(audit_hook)

    def save(path, data):
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

    def command(label, argv, input_bytes=None):
        start = time.time_ns()
        p = subprocess.run(list(map(str, argv)), input=input_bytes, capture_output=True,
                           cwd=run, env=env)
        out, err = p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace')
        (logs / (label + '.stdout.log')).write_text(out)
        (logs / (label + '.stderr.log')).write_text(err)
        records.append(dict(label=label, command=list(map(str, argv)), cwd=str(run),
                            exit_code=p.returncode, stdout=out, stderr=err,
                            stdin_sha256=sha(input_bytes) if input_bytes is not None else None,
                            start_ns=start, end_ns=time.time_ns()))
        save(run / 'records-checkpoint.json', records)
        if p.returncode:
            raise RuntimeError(f'{label}: process exit {p.returncode}: {err}')
        return out

    def api(label, fn):
        stdout, stderr = io.StringIO(), io.StringIO()
        start = time.time_ns()
        try:
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                value = fn()
            rec = dict(label=label, kind='api', status='returned', process_exit_code=None)
        except Exception as exc:
            value = None
            rec = dict(label=label, kind='api', status='exception',
                       exception_type=type(exc).__name__, message=str(exc), process_exit_code=None)
            stderr.write(traceback.format_exc())
        rec.update(stdout=stdout.getvalue(), stderr=stderr.getvalue(),
                   start_ns=start, end_ns=time.time_ns())
        records.append(rec)
        save(run / 'records-checkpoint.json', records)
        (logs / (label + '.stdout.log')).write_text(rec['stdout'])
        (logs / (label + '.stderr.log')).write_text(rec['stderr'])
        return value, rec

    # Read-only fingerprints; never read or hash any private key in original tree.
    from importlib.metadata import version
    from model_signing import hashing, signing, verifying
    from model_signing._signing import sign_ec_key, sign_sigstore_pb
    from model_signing._signing import signing as internals
    from sigstore_models.bundle import v1 as bundle_pb
    source_paths = sorted(SOURCE.rglob('*.py')) + [ORIGINAL / 'loader_experiment.py']
    fingerprints = {str(p): sha(p.read_bytes()) for p in source_paths}
    save(run / 'source-hashes-before.json', fingerprints)
    environment = dict(python=sys.version, executable=sys.executable, os=platform.platform(),
                       uname=list(os.uname()), model_signing_version=version('model-signing'),
                       cwd=str(run), write_root=str(ROOT), subprocess_environment_overrides={
                           k: env[k] for k in ('PYTHONDONTWRITEBYTECODE', 'TMPDIR', 'XDG_CACHE_HOME', 'HOME')},
                       filesystem=command('filesystem', ['stat', '-f', '-c', '%T', run]),
                       mounts=Path('/proc/mounts').read_text())
    assert environment['model_signing_version'] == '1.1.1'
    save(run / 'environment.json', environment)
    cli = AUDIT / 'bin/model_signing'
    command('help-sign-key', [cli, 'sign', 'key', '--help'])
    command('help-verify-key', [cli, 'verify', 'key', '--help'])
    command('audit-requirements', [AUDIT / 'bin/python', '-B', '-m', 'pip', 'freeze'])
    command('loader-requirements', [LOADER, '-B', '-m', 'pip', 'freeze'])
    command('openssl-version', ['openssl', 'version'])
    key = private / 'fixture-private.pem'
    pub = run / 'public.pem'
    command('keygen', ['openssl', 'ecparam', '-name', 'prime256v1', '-genkey', '-noout', '-out', key])
    command('public-key', ['openssl', 'ec', '-in', key, '-pubout', '-out', pub])
    A = command('make-tokenizer-A', [LOADER, '-B', __file__, '--worker', 'make', '1']).strip().encode()
    B = command('make-tokenizer-B', [LOADER, '-B', __file__, '--worker', 'make', '2']).strip().encode()
    assert A != B
    (work / 'A.json').write_bytes(A)
    (work / 'B.json').write_bytes(B)

    def signed_fixture(label, method='files', symlink=False, allow=False):
        folder = work / label
        folder.mkdir()
        target = folder / 'tokenizer.json'
        if symlink:
            target.symlink_to('../A.json')
        else:
            target.write_bytes(A)
        hc = hashing.Config()
        if method == 'files':
            hc.use_file_serialization(allow_symlinks=allow)
        else:
            hc.use_shard_serialization(shard_size=64, allow_symlinks=allow)
        hc.set_allow_symlinks(allow)
        sig = run / (label + '.sig.json')
        _, sign_record = api(label + '-sign', lambda: signing.Config().set_hashing_config(hc).use_elliptic_key_signer(private_key=key).sign(folder, sig))
        assert sign_record['status'] == 'returned', sign_record
        return folder, target, sig

    def verify_path(label, folder, sig, expected=True):
        config = verifying.Config().use_elliptic_key_verifier(public_key=pub)
        if folder.name == 'shards':
            config.set_hashing_config(hashing.Config().use_shard_serialization(shard_size=64))
        if (folder / 'tokenizer.json').is_symlink():
            config.set_hashing_config(hashing.Config().use_file_serialization(allow_symlinks=True).set_allow_symlinks(True))
        _, rec = api(label, lambda: config.verify(folder, sig))
        if expected:
            assert rec['status'] == 'returned', rec
        else:
            assert rec['status'] == 'exception' and rec['exception_type'] == 'ValueError' and 'Signature mismatch' in rec['message'], rec
        return rec

    def authenticated_manifest(label, sig):
        # Read envelope once. No signature-path reopen between verify and extraction.
        raw_bundle = sig.read_bytes()
        if len(raw_bundle) > LIMIT:
            raise GuardRejected('bundle too large')
        envelope_dict = strict_json(raw_bundle)
        signature = sign_sigstore_pb.Signature(bundle_pb.Bundle.from_dict(envelope_dict))
        verifier = sign_ec_key.Verifier(pub)
        verifier.verify(signature)  # actual EC signature, payload type, statement and root consistency
        authenticated_payload = signature.bundle.dsse_envelope.payload
        manifest = parse_whole_payload(authenticated_payload)
        records.append(dict(label=label, kind='authenticated-manifest', status='returned',
                            payload_sha256=sha(authenticated_payload), resources=manifest,
                            bundle_sha256=sha(raw_bundle)))
        return manifest

    def load_snapshot(label, snapshot, manifest):
        bound = bind_snapshot(snapshot, manifest)
        loaded = json.loads(command(label, [LOADER, '-B', __file__, '--worker', 'str'], bound))
        assert loaded['consumed_sha256'] == manifest['tokenizer.json'] == sha(bound)
        assert loaded['tokenizers_version'] == '0.22.1'
        return loaded

    def rejected(label, fn, text, exception='GuardRejected'):
        _, rec = api(label, fn)
        assert rec['status'] == 'exception' and rec['exception_type'] == exception and text in rec['message'], rec
        return rec

    # Stable positive control.
    folder, target, sig = signed_fixture('stable')
    verify_path('stable-path-verification', folder, sig)
    manifest = authenticated_manifest('stable-authenticated-payload', sig)
    early = acquire_regular_snapshot(folder, 'tokenizer.json')
    stable = load_snapshot('stable-from-str', early, manifest)
    assert stable['ids'] == [1]
    cases.append(dict(case='stable', prediction='path verify succeeds; bound snapshot yields [1]', observation=stable, checks_passed=True))

    # Deterministic schedules, not probabilistic race attempts.
    for mutation in ('overwrite', 'atomic-replace', 'symlink-target-content', 'symlink-retarget'):
        is_link = mutation.startswith('symlink')
        # A is restored only in own fixture workspace before signing this case.
        (work / 'A.json').write_bytes(A)
        folder, target, sig = signed_fixture(mutation, symlink=is_link, allow=is_link)
        verify_path(mutation + '-verify-before', folder, sig)
        manifest = authenticated_manifest(mutation + '-authenticated-payload', sig)
        # Symlink proposal rejects acquisition; early bytes here are an explicitly
        # followed read for the binding-only control, not the nofollow acquisition.
        early = target.read_bytes() if is_link else acquire_regular_snapshot(folder, 'tokenizer.json')
        bind_snapshot(early, manifest)
        timeline = [dict(event='verify_and_bind_A', ns=time.time_ns(), sha256=sha(early))]
        before_inode = target.stat().st_ino
        if mutation == 'overwrite':
            target.write_bytes(B)
        elif mutation == 'atomic-replace':
            replacement = folder / 'replacement.tmp'
            replacement.write_bytes(B)
            os.replace(replacement, target)
        elif mutation == 'symlink-target-content':
            (work / 'A.json').write_bytes(B)
        else:
            newlink = folder / 'newlink.tmp'
            newlink.symlink_to('../B.json')
            os.replace(newlink, target)
        timeline.append(dict(event='local_fixture_mutated_to_B', ns=time.time_ns(),
                             before_inode=before_inode, after_inode=target.stat().st_ino,
                             symlink=os.readlink(target) if is_link else None))
        file_loaded = json.loads(command(mutation + '-from-file', [LOADER, '-B', __file__, '--worker', 'file', target]))
        assert file_loaded['ids'] == [2] and file_loaded['before'] == file_loaded['after'] == sha(B)
        saved_loaded = load_snapshot(mutation + '-early-bound-from-str', early, manifest)
        assert saved_loaded['ids'] == [1]
        late_reject = rejected(mutation + '-late-snapshot-binding', lambda: bind_snapshot(target.read_bytes(), manifest), 'snapshot digest mismatch')
        recheck = verify_path(mutation + '-verify-after', folder, sig, expected=False)
        nofollow = None
        if is_link:
            # ELOOP is a deliberate policy rejection, checked separately from hash mismatch.
            _, nofollow = api(mutation + '-nofollow', lambda: acquire_regular_snapshot(folder, 'tokenizer.json'))
            assert nofollow['status'] == 'exception' and nofollow['exception_type'] == 'OSError'
            assert 'Too many levels of symbolic links' in nofollow['message']
        timeline.append(dict(event='loads_and_recheck_finished', ns=time.time_ns()))
        cases.append(dict(case=mutation,
                          prediction='verify A; mutate; from_file [2] despite equal pre/post hashes; early bound from_str [1]; late binding and reverify reject',
                          observation=dict(path_loader=file_loaded, early_snapshot=saved_loaded,
                                           late_binding=late_reject, path_reverification=recheck, nofollow=nofollow),
                          timeline=timeline, checks_passed=True))

    # Default symlink policy is an explicit policy refusal, not signature mismatch.
    (work / 'A.json').write_bytes(A)
    folder = work / 'symlink-default'
    folder.mkdir()
    (folder / 'tokenizer.json').symlink_to('../A.json')
    rec = rejected('symlink-default-sign', lambda: signing.Config().use_elliptic_key_signer(private_key=key).sign(folder, run / 'symlink-default.sig'), 'because it is a symlink', 'ValueError')
    cases.append(dict(case='symlink-default-policy', prediction='sign refuses symlink without allow_symlinks', observation=rec, checks_passed=True))

    # Signature negative: change payload but keep old signature; exact type required.
    tampered = strict_json((run / 'stable.sig.json').read_bytes())
    payload = base64.b64decode(tampered['dsseEnvelope']['payload'])
    tampered['dsseEnvelope']['payload'] = base64.b64encode(payload.replace(b'tokenizer.json', b'tokenizer.jsoN')).decode()
    tamper_path = run / 'tampered.sig.json'
    save(tamper_path, tampered)
    rec = rejected('signature-tamper', lambda: authenticated_manifest('must-not-record-success', tamper_path), '', 'InvalidSignature')
    cases.append(dict(case='signature-tamper', prediction='InvalidSignature before snapshot/load', observation=rec, checks_passed=True))

    # Genuine shards signature. Same immutable bytes checked against every signed
    # offset; exact coverage is independently required. No whole-file digest claim.
    folder, target, sig = signed_fixture('shards', method='shards')
    _, auto_rec = api('shards-auto-config', lambda: verifying.Config().use_elliptic_key_verifier(public_key=pub).verify(folder, sig))
    assert auto_rec['status'] == 'exception' and auto_rec['exception_type'] == 'TypeError' and 'float' in auto_rec['message']
    cases.append(dict(case='shards-auto-config-error', prediction='observed in run-003: float shard_size restoration fails, not an integrity rejection', observation=auto_rec, checks_passed=True))
    verify_path('shards-verify-before', folder, sig)
    signature = sign_sigstore_pb.Signature.read(sig)
    expected = sign_ec_key.Verifier(pub).verify(signature)
    doc = strict_json(signature.bundle.dsse_envelope.payload)
    snap = acquire_regular_snapshot(folder, 'tokenizer.json')
    resources = doc['predicate']['resources']
    ranges = []
    for res in resources:
        name, start, end = res['name'].split(':')
        start, end = int(start), int(end)
        assert name == 'tokenizer.json' and res['algorithm'] == 'sha256-sharded-64'
        assert sha(snap[start:end]) == res['digest']
        ranges.append((start, end))
    ranges.sort()
    assert ranges[0][0] == 0 and ranges[-1][1] == len(snap)
    assert all(0 <= start < end <= len(snap) for start, end in ranges)
    assert all(ranges[i][1] == ranges[i+1][0] for i in range(len(ranges)-1))
    shard_load = json.loads(command('shards-bound-from-str', [LOADER, '-B', __file__, '--worker', 'str'], snap))
    assert shard_load['ids'] == [1] and shard_load['consumed_sha256'] == sha(snap)
    whole_reject = rejected('shards-whole-guard-refusal', lambda: parse_whole_payload(signature.bundle.dsse_envelope.payload), 'whole-file sha256 required')
    target.write_bytes(B)
    shard_path_load = json.loads(command('shards-mutated-from-file', [LOADER, '-B', __file__, '--worker', 'file', target]))
    assert shard_path_load['ids'] == [2]
    verify_path('shards-verify-after', folder, sig, expected=False)
    cases.append(dict(case='shards-minimal', prediction='signed offset digests bind A snapshot with full coverage; whole-file guard refuses shards; changed path loads [2] then verification fails',
                      observation=dict(resources=resources, ranges=ranges, bytes=len(snap), bound_loader=shard_load,
                                       changed_path_loader=shard_path_load, whole_guard=whole_reject,
                                       serialization=expected.serialization_type), checks_passed=True))

    # Narrow parser guards: locally re-signed malformed statements, not attacks.
    # Signature authenticity is checked before our strict parser; upstream manifest
    # parsing is intentionally not used for these guard-only inputs.
    from cryptography.hazmat.primitives import serialization as crypto_ser, hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    local_key = crypto_ser.load_pem_private_key(key.read_bytes(), password=None)
    base_doc = strict_json(sign_sigstore_pb.Signature.read(run / 'stable.sig.json').bundle.dsse_envelope.payload)
    guard_specs = []
    duplicate = copy.deepcopy(base_doc)
    duplicate['predicate']['resources'] *= 2
    duplicate['subject'][0]['digest']['sha256'] = sha(b''.join(bytes.fromhex(r['digest']) for r in duplicate['predicate']['resources']))
    guard_specs.append(('duplicate-resource', duplicate, 'duplicate resource name'))
    for name in ('./tokenizer.json', '../tokenizer.json', '/tokenizer.json', 'x//tokenizer.json', 'x/../tokenizer.json', 'x\\tokenizer.json', 'tokenizer.json:0:1'):
        changed = copy.deepcopy(base_doc)
        changed['predicate']['resources'][0]['name'] = name
        guard_specs.append(('name-' + str(len(guard_specs)), changed, 'noncanonical resource name'))
    missing = copy.deepcopy(base_doc)
    missing['predicate']['resources'][0]['name'] = 'other.json'
    guard_specs.append(('required-whitelist', missing, 'required-files exact whitelist mismatch'))
    extra = copy.deepcopy(base_doc)
    other = copy.deepcopy(extra['predicate']['resources'][0]); other['name'] = 'other.json'
    extra['predicate']['resources'].append(other)
    extra['subject'][0]['digest']['sha256'] = sha(b''.join(bytes.fromhex(r['digest']) for r in extra['predicate']['resources']))
    guard_specs.append(('extra-whitelist', extra, 'required-files exact whitelist mismatch'))
    parser_results = []
    for label, changed, message in guard_specs:
        raw = json.dumps(changed).encode()
        sig_obj = sign_sigstore_pb.Signature.read(run / 'stable.sig.json')
        sig_obj.bundle.dsse_envelope.payload = raw
        sig_obj.bundle.dsse_envelope.signatures[0].sig = local_key.sign(sign_sigstore_pb.pae(raw), ec.ECDSA(hashes.SHA256()))
        sig_obj.write(run / (label + '.sig.json'))
        def validate_then_guard(sig_obj=sig_obj, raw=raw):
            ty, authenticated = sign_ec_key.Verifier(pub)._verify_signed_content(sig_obj)
            assert ty == internals._IN_TOTO_JSON_PAYLOAD_TYPE and authenticated == raw
            return parse_whole_payload(authenticated)
        parser_results.append(rejected('guard-' + label, validate_then_guard, message))
    # Duplicate JSON keys require raw signed JSON, not a dict-based reconstruction.
    raw = json.dumps(base_doc).encode().replace(b'"predicateType":', b'"predicateType":"unused-duplicate", "predicateType":', 1)
    sig_obj = sign_sigstore_pb.Signature.read(run / 'stable.sig.json')
    sig_obj.bundle.dsse_envelope.payload = raw
    sig_obj.bundle.dsse_envelope.signatures[0].sig = local_key.sign(sign_sigstore_pb.pae(raw), ec.ECDSA(hashes.SHA256()))
    sig_obj.write(run / 'duplicate-json-key.sig.json')
    ty, raw_verified = sign_ec_key.Verifier(pub)._verify_signed_content(sig_obj)
    assert ty == internals._IN_TOTO_JSON_PAYLOAD_TYPE
    parser_results.append(rejected('guard-duplicate-json-key', lambda: parse_whole_payload(raw_verified), 'duplicate JSON key'))
    cases.append(dict(case='strict-parser-guards', prediction='authenticated local malformed metadata rejected by narrow guard',
                      observation=parser_results, checks_passed=True))

    after = {str(p): sha(p.read_bytes()) for p in source_paths}
    save(run / 'source-hashes-after.json', after)
    assert fingerprints == after
    results = dict(status='completed', run_id=args.run_id, cases=cases, records=records,
                   case_count=len(cases), parser_guard_count=len(parser_results),
                   source_fingerprints_unchanged=fingerprints == after,
                   A_sha256=sha(A), B_sha256=sha(B),
                   scope='Executable local proposal, not product patch or formal refinement. No pre/post-hash TOCTOU defense claim.',
                   not_executed=['adversarial concurrent scheduling during verification/read', 'all loaders/OS/filesystems',
                                 'directory/mount races, hardlink policy, network FS, keyless signing',
                                 'full signed model parsing/resource exhaustion audit', 'new formal model or chapter edits'])
    save(run / 'results.json', results)
    print(json.dumps(dict(status='completed', results=str(run / 'results.json'), cases=len(cases),
                          parser_guards=len(parser_results), source_unchanged=True), ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == '--worker':
        loader_worker(sys.argv[2])
    else:
        main()
