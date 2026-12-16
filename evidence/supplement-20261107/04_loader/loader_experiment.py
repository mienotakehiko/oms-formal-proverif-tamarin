#!/usr/bin/env python3
"""Harmless local Tokenizers loader experiment, no custom code or network."""
import base64, hashlib, json, os, subprocess, sys
from pathlib import Path
import tokenizers
from tokenizers import Tokenizer, models, pre_tokenizers

ROOT=Path(__file__).resolve().parent
WORK=ROOT/'private-loader-work'
WORK.mkdir(exist_ok=False)
CLI=os.environ.get('MODEL_SIGNING_CLI','/home/user/workspace/audit-env/bin/model_signing')
LOG=ROOT/'loader-logs'; LOG.mkdir(exist_ok=False)
records=[]

def command(label,args):
    p=subprocess.run(args,capture_output=True,text=True)
    (LOG/(label+'.stdout.log')).write_text(p.stdout)
    (LOG/(label+'.stderr.log')).write_text(p.stderr)
    records.append(dict(label=label,command=list(map(str,args)),exit_code=p.returncode))
    return p

def make_tokenizer(path, ident):
    t=Tokenizer(models.WordLevel({'[UNK]':0,'hello':ident},unk_token='[UNK]'))
    t.pre_tokenizer=pre_tokenizers.Whitespace(); t.save(str(path))

def signed_names(bundle):
    envelope=json.loads(bundle.read_text())['dsseEnvelope']
    statement=json.loads(base64.b64decode(envelope['payload']))
    assert statement['predicate']['serialization']['method']=='files'
    return {x['name'] for x in statement['predicate']['resources']}

def check(label,folder,sig,extra,expected):
    p=command(label,[CLI,'verify','key',str(folder),'--signature',str(sig),'--public_key',str(WORK/'public.pem'),*extra])
    assert (p.returncode==0)==expected,(label,p.stderr)
    if not expected: assert 'Verification failed' in p.stdout+p.stderr
    return p.returncode==0

def load(label,folder,sig,guarded=False):
    target=folder/'tokenizer.json'; names=signed_names(sig)
    if guarded and 'tokenizer.json' not in names:
        records.append(dict(label=label,outcome='blocked-before-load',reason='required tokenizer.json outside authenticated file manifest')); return
    before=hashlib.sha256(target.read_bytes()).hexdigest()
    ids=Tokenizer.from_file(str(target)).encode('hello').ids
    after=hashlib.sha256(target.read_bytes()).hexdigest(); assert before==after
    records.append(dict(label=label,outcome='loaded',loader='tokenizers.Tokenizer.from_file',ids=ids,sha256=before,listed='tokenizer.json' in names))

assert command('keygen',['openssl','ecparam','-name','prime256v1','-genkey','-noout','-out',str(WORK/'private.pem')]).returncode==0
assert command('public',['openssl','ec','-in',str(WORK/'private.pem'),'-pubout','-out',str(WORK/'public.pem')]).returncode==0

for case in ['unlisted','excluded','listed']:
    folder=WORK/case; folder.mkdir(); (folder/'config.json').write_text('{"model_type":"local-tokenizer-fixture"}')
    sig=WORK/(case+'.sig')
    if case!='unlisted': make_tokenizer(folder/'tokenizer.json',1)
    args=[CLI,'sign','key',str(folder),'--private_key',str(WORK/'private.pem'),'--signature',str(sig)]
    if case=='excluded': args+=['--ignore-paths',str(folder/'tokenizer.json')]
    assert command(case+'-sign',args).returncode==0
    if case=='listed':
        check('listed-baseline',folder,sig,[],True); load('listed-baseline-load',folder,sig)
    make_tokenizer(folder/'tokenizer.json',2)
    if case=='unlisted':
        check('unlisted-strict',folder,sig,[],False)
        check('unlisted-permissive',folder,sig,['--ignore_unsigned_files'],True)
        load('unlisted-load',folder,sig); load('unlisted-guarded',folder,sig,True)
    elif case=='excluded':
        check('excluded-default',folder,sig,[],True)
        load('excluded-load',folder,sig); load('excluded-guarded',folder,sig,True)
    else: check('listed-modified',folder,sig,['--ignore_unsigned_files'],False)

assert [x['ids'] for x in records if 'ids' in x]==[[2],[2],[1]]
report=dict(tokenizers_version=tokenizers.__version__,python=sys.version,records=records,
 scope='Local Tokenizers library, whole-file serialization, stable files; no model inference, custom-code execution, shard, symlink or TOCTOU guarantee. Manifest decoded only after successful OMS verification. The guard demonstrates a required-file allow-list, not arbitrary loader confinement.')
(ROOT/'loader-results.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
