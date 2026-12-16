#!/usr/bin/env python3
"""Download SHA-256-pinned upstream tools into a NEW external directory, opt-in."""
import argparse, hashlib, json, os, platform, stat, subprocess, tarfile, urllib.request, zipfile
from pathlib import Path

TOOLS = {
    'tamarin': ('https://github.com/tamarin-prover/tamarin-prover/releases/download/1.12.0/tamarin-prover-1.12.0-linux64-ubuntu.tar.gz', '201be06f469e47cff554df6ca93db8366fc2c69d70c61fcbd1370a1074b469c6', 'tamarin.tar.gz'),
    'maude': ('https://github.com/maude-lang/Maude/releases/download/Maude3.5.1/Maude-3.5.1-linux-x86_64.zip', '72ed1ca87e3b3d0dfc6ee1436baf154bf04c45ff97d521bec040c5e8dfc8f92c', 'maude.zip'),
    'proverif': ('https://proverif.inria.fr/proverif2.05.tar.gz', '4871f53c32ab4a04669a060c4886ba5d9080496963fb980a9a62d2c429ceabc4', 'proverif.tar.gz'),
}

def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''): h.update(b)
    return h.hexdigest()

def safe(dest, name):
    p = (dest / name).resolve()
    if not p.is_relative_to(dest.resolve()): raise ValueError('Unsafe archive path')
    return p

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dest', required=True, type=Path)
    ap.add_argument('--execute', action='store_true')
    ap.add_argument('--with-proverif', action='store_true', help='also compile ProVerif 2.05; needs ocaml/ocamlbuild')
    a = ap.parse_args(); dest = a.dest.expanduser().resolve()
    selected = ['tamarin', 'maude'] + (['proverif'] if a.with_proverif else [])
    if not a.execute:
        print(json.dumps({'mode': 'dry-run', 'destination': str(dest), 'tools': {k: TOOLS[k] for k in selected}}, indent=2)); return
    if platform.system() != 'Linux' or platform.machine() not in ('x86_64', 'AMD64'):
        ap.error('Pinned binary route is Linux x86_64 only; use an x86_64 Linux VM/WSL2')
    if dest.exists(): ap.error('Destination already exists; use a new path')
    dest.mkdir(parents=True); report = {'tools': {}, 'scope': 'pinned downloads; not independent source-build verification'}
    for key in selected:
        url, expected, name = TOOLS[key]; archive = dest / name
        with urllib.request.urlopen(url, timeout=90) as response, archive.open('xb') as f:
            while True:
                b = response.read(1024 * 1024)
                if not b: break
                f.write(b)
        got = sha(archive)
        if got != expected: raise SystemExit('Archive hash mismatch: ' + key + '; STOP, do not extract')
        folder = dest / key; folder.mkdir()
        if name.endswith('.zip'):
            with zipfile.ZipFile(archive) as z:
                for item in z.infolist():
                    safe(folder, item.filename)
                    if stat.S_ISLNK(item.external_attr >> 16): raise ValueError('Archive symlink refused')
                z.extractall(folder)
        else:
            with tarfile.open(archive) as t:
                for item in t.getmembers():
                    safe(folder, item.name)
                    if not (item.isfile() or item.isdir()): raise ValueError('Non-regular archive entry refused')
                t.extractall(folder, filter='data')
        if key in ('tamarin', 'maude'):
            exe = folder / ('tamarin-prover' if key == 'tamarin' else 'maude')
            exe.chmod(exe.stat().st_mode | 0o111)
        else:
            src = folder / 'proverif2.05'
            with (dest / 'proverif-build.txt').open('wb') as f:
                subprocess.run(['sh', './build', '-nointeract'], cwd=src, stdout=f, stderr=subprocess.STDOUT, check=True)
            exe = src / 'proverif'
            if not exe.is_file(): raise SystemExit('ProVerif build did not produce executable')
        report['tools'][key] = {'url': url, 'archive_sha256': got, 'binary': str(exe), 'binary_sha256': sha(exe)}
        (dest / 'tool-install.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__': main()
