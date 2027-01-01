# SPDX-License-Identifier: MPL-2.0
"""Verify the immutable registration and separately pinned A1.2 worker."""
import hashlib
import json
import platform
import os
import importlib.metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REV = '8101d1894a71cee427d4a01e8bcd30068469d27d'


def digest(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def verify():
    pin = json.loads((ROOT/'docs/b32-baseline.json').read_bytes())
    if pin['revision'] != REV or pin['python'] != platform.python_version():
        raise ValueError('candidate runtime drift')
    if os.environ.get('AMI_CORE') and Path(os.environ['AMI_CORE']).resolve()!=ROOT/'target/release/ami.exe':
        raise ValueError('unexpected OCR core override')
    for package,version in pin['dependencies'].items():
        if importlib.metadata.version(package)!=version:
            raise ValueError('dependency drift '+package)
    if digest('target/release/a12-bench.exe')!='5be2c104e3e3096324cf8d0d5738f191a79eb7d97a6f152bd8359fdb78d2b6d4':
        raise ValueError('A1.2 worker drift')
    for p, h in pin['files'].items():
        if digest(p) != h:
            raise ValueError('candidate drift ' + p)
    return pin


if __name__ == '__main__':
    print(verify()['name'], REV)
