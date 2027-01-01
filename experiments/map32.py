# SPDX-License-Identifier: MPL-2.0
"""XXVI. Private offline exhibition built only from independently rechecked summaries."""
import argparse
import json
import os
from pathlib import Path

from b32 import PANELS, PROFILES, private, run, verify, psutil, atomic, encode


def main():
    p = argparse.ArgumentParser()
    p.add_argument('profile',choices=PROFILES[1:])
    p.add_argument('--root',type=Path,default=Path(os.environ['LOCALAPPDATA'])/'Almagest/B32-1')
    p.add_argument('--cohort',type=int,default=0)
    p.add_argument('--cpus',type=int,default=1)
    a = p.parse_args()
    a.mode = 'Audit'
    proc = psutil.Process()
    proc.cpu_affinity(proc.cpu_affinity()[:a.cpus])
    verify()
    base = private(a.root/a.profile/str(a.cohort))
    entries = {}
    for k in PANELS:
        path = base/k/'summary.json'
        if not path.exists():
            continue
        run(a,k)
        entries[k] = json.loads(path.read_bytes())
    if not entries:
        raise ValueError('no audited summaries')
    template = Path(__file__).with_name('map32.html').read_text(encoding='utf8')
    payload = json.dumps(entries,ensure_ascii=True).replace('<',r'\u003c')
    atomic(base/'map.html',template.replace('/*DATA*/',payload).encode())
    atomic(base/'profile.json',encode(dict(entries=entries,unexamined=sorted(set(PANELS)-set(entries)))))
    print(base/'map.html')


if __name__=='__main__':
    main()
