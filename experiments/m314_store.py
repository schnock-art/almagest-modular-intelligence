"""Atomic, content-checked test rehearsal checkpoints. Single controller per repository."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import tempfile
import zlib

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "target" / "experiments"


def encode(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic(path, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def exclusive(path):
    """The OS releases the advisory lock even after a killed runner."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as f:
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise RuntimeError("another experiment owns the benchmark lock") from exc
        yield


def save(path, key, value):
    payload = zlib.compress(encode(value), level=1)
    checksum = digest(key.encode() + payload)
    atomic(path, checksum.encode() + payload)
    return checksum


def read(path, key, *, verify_only=False):
    blob = path.read_bytes()
    checksum = digest(key.encode() + blob[64:])
    if checksum.encode() != blob[:64]:
        raise ValueError(f"incompatible or corrupt checkpoint {path}")
    if verify_only:
        return checksum
    return json.loads(zlib.decompress(blob[64:]))


def signature(names):
    return {name: digest((ROOT / name).read_bytes().replace(b"\r\n", b"\n"))
            for name in names}
