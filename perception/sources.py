"""Capture adapters. Only explicit GUI Start can create a webcam iterator."""

import os
import hashlib
import json
import random
import uuid
import sys
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter_ns as now

import cv2 as cv
import numpy as np

cv.setNumThreads(1)
IMAGES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}
VIDEOS = {".avi", ".mp4", ".mov", ".mkv", ".webm"}


def cameras():
    from cv2_enumerate_cameras import enumerate_cameras

    return [
        (c.index, c.name)
        for c in enumerate_cameras(
            cv.CAP_DSHOW if sys.platform == "win32" else cv.CAP_ANY
        )
    ]


def panel(a=16.2, b=35.6, variant="base"):
    image = np.full((400, 800, 3), 255, np.uint8)
    font = cv.FONT_HERSHEY_DUPLEX if variant == "duplex" else cv.FONT_HERSHEY_SIMPLEX
    for i, value in enumerate((a, b)):
        label = "B" if i or variant == "conflict" else "A"
        unit = "V" if i and variant == "unit" else "C"
        cv.putText(
            image,
            f"{label}  {value:.1f} {unit}",
            (85, 140 + i * 200),
            font,
            3.5,
            (0, 0, 0),
            6,
            cv.LINE_AA,
        )
    if variant == "glare":
        cv.circle(image, (325, 290), 42, (255, 255, 255), -1)
    elif variant == "blur":
        image = cv.blur(image, (15, 1))
    elif variant == "occlusion":
        image[240:350, 265:370] = 255
    elif variant == "absent":
        image[245:355, 420:490] = 255
    elif variant == "rotate":
        image = cv.warpAffine(
            image,
            cv.getRotationMatrix2D((400, 200), 8, 1),
            (800, 400),
            borderValue=(255,) * 3,
        )
    elif variant == "perspective":
        matrix = cv.getPerspectiveTransform(
            np.float32([[0, 0], [800, 0], [800, 400], [0, 400]]),
            np.float32([[85, 25], [735, 0], [800, 390], [5, 350]]),
        )
        image = cv.warpPerspective(image, matrix, (800, 400), borderValue=(255,) * 3)
    elif variant == "overlap":
        cv.putText(image, "A  16.2 C", (120, 310), font, 3.5, (0, 0, 0), 6, cv.LINE_AA)
    elif variant == "blank":
        image.fill(255)
    return image


def values(seed):
    rng = random.Random(seed)
    return rng.randint(10, 19) + 0.2, rng.randint(30, 39) + 0.6


@dataclass(frozen=True)
class Frame:
    rgb: np.ndarray
    meta: dict


def frame(
    rgb,
    stream="synthetic",
    seq=0,
    timestamp=None,
    clock=None,
    revision=1,
    device=None,
    elapsed=0,
):
    h, w, c = rgb.shape
    if c != 3 or rgb.dtype != np.uint8 or not w or not h:
        raise ValueError("expected RGB8")
    rgb.setflags(write=False)
    meta = dict(
        id=f"{stream}/{revision}/{seq}/{uuid.uuid4().hex}",
        stream=stream,
        device=device,
        revision=revision,
        modality="rgb",
        representation="rgb.u8.v1",
        timestamp_ns=timestamp,
        clock=clock,
        sequence=seq,
        frame=stream + ".pixels",
        size=[w, h],
        format="RGB8",
        channels="RGB",
        precision="u8",
        units=None,
        calibration=None,
        uncertainty=None,
        mask=None,
        valid=True,
        acquisition_ns=elapsed,
        provenance=stream.split("/")[0],
        dropped=0,
    )
    return Frame(rgb, meta)


def read_image(path):
    data = cv.imdecode(np.fromfile(path, dtype=np.uint8), cv.IMREAD_COLOR)
    if data is None:
        raise ValueError("unreadable image")
    return cv.cvtColor(data, cv.COLOR_BGR2RGB)


def record(item, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    ok, buf = cv.imencode(".png", cv.cvtColor(item.rgb, cv.COLOR_RGB2BGR))
    if not ok:
        raise IOError("PNG encode failed")
    key = hashlib.sha256(buf).hexdigest()
    (folder / (key + ".png")).write_bytes(buf)
    with (folder / "replay.jsonl").open("a", encoding="utf8") as f:
        f.write(json.dumps(dict(sha256=key, observation=item.meta)) + "\n")


def replay(path):
    """A revision transition requires new metadata. Loss events carry no image."""
    disconnected = set()
    last = {}
    with path.open(encoding="utf8") as f:
        for line in f:
            row = json.loads(line)
            if row.get("event") == "disconnect":
                disconnected.add(row["stream"])
                continue
            meta, key = row["observation"], row["sha256"]
            stream, rev = meta["stream"], meta["revision"]
            if stream in disconnected:
                if stream in last and rev <= last[stream]:
                    raise ValueError("reconnection requires a newer revision")
                disconnected.remove(stream)
            if rev < last.get(stream, rev):
                raise ValueError("obsolete replay revision")
            last[stream] = rev
            if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
                raise ValueError("invalid replay digest")
            image = path.parent / (key + ".png")
            if hashlib.sha256(image.read_bytes()).hexdigest() != key:
                raise ValueError("replay content mismatch")
            rgb = read_image(image)
            if list(rgb.shape[1::-1]) != meta["size"]:
                raise ValueError("replay geometry mismatch")
            rgb.setflags(write=False)
            yield Frame(rgb, meta)


def source(name, revision=1, size=(1280, 720), fps=30, camera=None):
    if camera is not None:
        cap = cv.VideoCapture(camera, cv.CAP_DSHOW if os.name == "nt" else cv.CAP_ANY)
        stream = f"camera/{camera}"
        for prop, v in zip(
            (cv.CAP_PROP_FRAME_WIDTH, cv.CAP_PROP_FRAME_HEIGHT, cv.CAP_PROP_FPS),
            (*size, fps),
        ):
            cap.set(prop, v)
    elif name == "synthetic":
        yield frame(panel(), revision=revision)
        return
    else:
        path = Path(name)
        if not path.exists():
            raise FileNotFoundError(path)
        if path.suffix.lower() == ".jsonl":
            yield from replay(path)
            return
        if path.is_dir() or path.suffix.lower() in IMAGES:
            files = (
                sorted(p for p in path.iterdir() if p.suffix.lower() in IMAGES)
                if path.is_dir()
                else [path]
            )
            if not files:
                raise ValueError("no images")
            for i, p in enumerate(files):
                start = now()
                rgb = read_image(p)
                yield frame(
                    rgb,
                    "directory" if path.is_dir() else "image",
                    i,
                    revision=revision,
                    elapsed=now() - start,
                )
            return
        if path.suffix.lower() not in VIDEOS:
            raise ValueError("unsupported local source")
        cap = cv.VideoCapture(str(path))
        stream = "video"
    try:
        if not cap.isOpened():
            raise IOError("device or video unavailable")
        seq = 0
        while True:
            start = now()
            ok, data = cap.read()
            if not ok:
                if camera is not None or not seq:
                    raise IOError("camera disconnected or missing video frame")
                return
            rgb = cv.cvtColor(data, cv.COLOR_BGR2RGB)
            stamp = (
                now()
                if camera is not None
                else round(cap.get(cv.CAP_PROP_POS_MSEC) * 1e6)
            )
            yield frame(
                rgb,
                stream,
                seq,
                stamp,
                "host.monotonic" if camera is not None else "media",
                revision,
                str(camera) if camera is not None else None,
                now() - start,
            )
            seq += 1
    finally:
        cap.release()


class Latest:
    """One pending frame. Callers serialise producer and consumer via the lock."""

    def __init__(self):
        from threading import Lock

        self.lock = Lock()
        self.slot = None
        self.dropped = 0

    def put(self, item):
        with self.lock:
            self.dropped += int(self.slot is not None)
            self.slot = item

    def take(self):
        with self.lock:
            result, self.slot = self.slot, None
            return result


def publish(item, result, generation, active, age_ms, limit_ms):
    return (
        generation == active
        and result.get("source") == item.meta["id"]
        and 0 <= age_ms <= limit_ms
    )
