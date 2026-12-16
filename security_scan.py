#!/usr/bin/env python3
"""Conservative offline scan. Reports file and line/category, never matched values."""
import argparse,ast,base64,collections,hashlib,json,re
from pathlib import Path
R=Path(__file__).resolve().parent
EMAIL=re.compile(rb'[A-Za-z0-9.!#$%&\x27*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
JWT=re.compile(rb'\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}')
PRIV=re.compile(rb'-----BEGIN (?:[A-Z0-9 ]*PRIVATE KEY|OPENSSH PRIVATE KEY)-----')
AUTH=re.compile(rb'(?i)["\x27]?(?:access_token|refresh_token|id_token|client_secret|password|authorization)["\x27]?\s*[:=]\s*["\x27]([^"\x27\r\n]{8,})["\x27]')
KEYS=re.compile(rb'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9]{32,})\b')
def scan():
    findings=[];review=[];counts=collections.Counter(); files=[];python_errors=[]
    for p in sorted(R.rglob('*')):
        rel=p.relative_to(R)
        if rel.parts[0]=='delivery': continue  # outputs scanned before packaging; ZIP entries hash-verified separately
        if rel.parts[0]=='qa' and p.name in ['security-scan.json','final-report.json']: continue
        if not p.is_file():
            if p.is_symlink():findings.append({'path':str(rel),'category':'symlink'})
            continue
        files.append(str(rel));data=p.read_bytes()
        for part in rel.parts:
            if part in ['private-cli-work','private-loader-work','venv','.venv','loader-env','__pycache__','private','node_modules','tools']:
                findings.append({'path':str(rel),'category':'forbidden-path-component'})
        if data.startswith((b'\x7fELF',b'MZ',b'%PDF-',b'PK\x03\x04')) or p.suffix in ['.pyc','.so','.key','.p12','.pfx']:
            findings.append({'path':str(rel),'category':'binary/archive/private-format'})
        for kind,pattern in [('private-key',PRIV),('jwt',JWT),('provider-secret',KEYS),('auth-assignment',AUTH)]:
            for m in pattern.finditer(data):
                line=data.count(b'\n',0,m.start())+1
                # Match values are never put in report. Code patterns are not credentials.
                if p.suffix=='.py' and kind in ['auth-assignment','private-key']:
                    review.append({'path':str(rel),'line':line,'category':kind,'disposition':'source pattern; manually inspect code, not live credential'})
                else: findings.append({'path':str(rel),'line':line,'category':kind})
        for m in EMAIL.finditer(data):
            if m.group().endswith((b'@example.org',b'@example.com',b'@invalid.example')):
                counts['synthetic_email_occurrences']+=1
            else: findings.append({'path':str(rel),'line':data.count(b'\n',0,m.start())+1,'category':'non-synthetic-email'})
        if p.suffix=='.py':
            try:ast.parse(data.decode(),filename=str(rel))
            except (SyntaxError,UnicodeDecodeError) as e:python_errors.append({'path':str(rel),'error':type(e).__name__})
        # Catch hidden emails/PEM/JWT in JSON base64 strings (certificate DER too).
        if p.suffix in ['.json','.sig']:
            try: obj=json.loads(data)
            except (ValueError,UnicodeDecodeError):continue
            def walk(o):
                if isinstance(o,dict):
                    for k,v in o.items():
                        if k in ['rawBytes','x509CertificateChain'] or (k=='certificate' and not (isinstance(v,dict) and 'certificate_der_sha256' in v)):
                            review.append({'path':str(rel),'category':'embedded-certificate-field','disposition':'requires exclusion or individual public-material inspection'})
                        walk(v)
                elif isinstance(o,list):
                    for v in o:walk(v)
                elif isinstance(o,str) and len(o)>60 and re.fullmatch(r'[A-Za-z0-9+/=\r\n]+',o):
                    try:decoded=base64.b64decode(o,validate=True)
                    except ValueError:return
                    for kind,pattern in [('decoded-private-key',PRIV),('decoded-jwt',JWT),('decoded-email',EMAIL)]:
                        if pattern.search(decoded):findings.append({'path':str(rel),'category':kind})
            walk(obj)
    return {'method':'offline filename, magic, PEM/JWT/provider-secret/auth-assignment, email, JSON base64 inspection and Python AST; no credential use or network','files_scanned':len(files),'findings':findings,'manual_review':review,'counts':dict(counts),'python_ast_errors':python_errors,'limitations':'Heuristic scan cannot prove absence of arbitrary encodings/secrets or confer redistribution rights. Paths/field names mentioning private keys in historical commands are not key bytes.'}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,default=R/'qa/security-scan.json');a=ap.parse_args()
    result=scan();a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'files_scanned':result['files_scanned'],'finding_count':len(result['findings']),'review_count':len(result['manual_review']),'python_ast_errors':result['python_ast_errors'],'findings':result['findings']},ensure_ascii=False,indent=2))
    if result['findings'] or result['python_ast_errors']:raise SystemExit(1)
if __name__=='__main__':main()
