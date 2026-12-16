#!/usr/bin/env python3
"""Read-only source discovery; prints sizes, file-type counts, sensitive path names."""
from pathlib import Path
from collections import Counter
import json
W=Path(__file__).resolve().parents[2]
for name in ['OMS-Reproduction-20261104','OMS-Completion-20261104','OMS-Followup-20261104','OMS-P3-FullPrefix-20261106','OMS-P3-PrefixClosure-20261106']:
    root=W/name
    files=[p for p in root.rglob('*') if p.is_file() and not p.is_symlink()]
    groups={}
    for p in files:
        rel=p.relative_to(root); group=rel.parts[0]
        g=groups.setdefault(group,dict(files=0,bytes=0,extensions=Counter(),large=[]))
        g['files']+=1; g['bytes']+=p.stat().st_size; g['extensions'][p.suffix]+=1
        if p.stat().st_size>2_000_000: g['large'].append([str(rel),p.stat().st_size])
    print(name,json.dumps(groups,ensure_ascii=False))
    print('FIXTURE_PATHS',json.dumps([str(p.relative_to(root)) for p in files if any(t in p.name.lower() for t in ['.pem','.crt','.key','token','bundle','identity','credential']) and not any(t in p.parts for t in ['loader-env','private-cli-work','private-loader-work','__pycache__'])],ensure_ascii=False))
