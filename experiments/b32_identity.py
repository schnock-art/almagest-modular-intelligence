# SPDX-License-Identifier: MPL-2.0
"""Run once on the registered checkout. Never refresh a baseline on resume."""
import hashlib
import json
import platform
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REV = '8101d1894a71cee427d4a01e8bcd30068469d27d'


def digest(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def verify():
    pin = json.loads((ROOT/'docs/b32-baseline.json').read_bytes())
    if pin['revision'] != REV or pin['python'] != platform.python_version():
        raise ValueError('candidate runtime drift')
    for p, h in pin['files'].items():
        if digest(p) != h:
            raise ValueError('candidate drift ' + p)
    return pin


if __name__ == '__main__':
    if git('rev-parse','HEAD') != REV or git('diff', REV, '--name-only','src','experiments','Cargo.lock','Cargo.toml'):
        raise ValueError('requires original candidate')
    files = git('ls-tree','-r','--name-only',REV,'experiments','src','Cargo.toml','Cargo.lock','docs/e42-models.json').splitlines()
    files += ['target/release/'+x+'.exe' for x in 'ami a3 a45 m6 r51 i5'.split()]
    pin = dict(name='AMI-Baseline-02', revision=REV, build='cargo build --release, default features',
               rust=subprocess.check_output(['rustc','-Vv'],text=True), platform=platform.platform(),
               cpu=platform.processor(), python=platform.python_version(), policy='unchanged, isolated state',
               catalogue='docs/b32-census.json', models='docs/e42-models.json (optional B222 only)',
               trees={p:git('rev-parse',REV+':'+p) for p in ['src','experiments','fixtures','Cargo.lock']},
               files={p:digest(p) for p in files})
    with (ROOT/'docs/b32-baseline.json').open('x') as f:
        json.dump(pin,f,indent=2,sort_keys=True)
