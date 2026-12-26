"""Persistent local OCR and Rust decision service. No prompts or pixels leave the machine."""

import os

os.environ["OMP_THREAD_LIMIT"] = "1"
import json
import subprocess
from time import perf_counter_ns as now

from model import verify, HASH, ROOT, DATA
from sources import cv
import tesserocr as tess

CORE = os.environ.get(
    "AMI_CORE", str(ROOT / "target/release" / ("ami.exe" if os.name == "nt" else "ami"))
)
QUESTION = "Is instrument B above 25 degrees Celsius?"
MODULES = ("typed", "fixed", "binary", "adaptive", "ground", "retry")


def representation(binary=False):
    return dict(
        encoder="tesseract-" + tess.tesseract_version().splitlines()[0],
        revision=HASH,
        layer="single_line",
        dimension=1,
        normalisation="none",
        preprocessing="otsu" if binary else "gray",
        precision="utf8",
        domain="two-row-panel.v1",
    )


class Engine:
    def __init__(self):
        t = now()
        verify()
        self.api = tess.PyTessBaseAPI(
            path=str(DATA), lang="eng", psm=tess.PSM.SINGLE_LINE
        )
        self.api.SetVariable("classify_enable_learning", "0")
        self.proc = subprocess.Popen(
            [CORE, "vision-core"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf8",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self.cold_ns = now() - t

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.proc.stdin.close()
        self.proc.wait(timeout=5)
        self.proc.stdout.close()
        self.api.End()

    def rpc(self, payload):
        self.proc.stdin.write(json.dumps(payload, allow_nan=False) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("Rust core exited")
        return json.loads(line)

    def extract(self, item, binary=False, roi=None, *, timed=True):
        t = now() if timed else 0
        h, w = item.rgb.shape[:2]
        if h < 2 or [w, h] != item.meta["size"]:
            raise ValueError("invalid image geometry")
        regions = [[0, 0, w, h // 2], [0, h // 2, w, h - h // 2]]
        tokens = []
        prep = copy = ocr = volume = 0
        for i, (x, y, width, height) in enumerate(regions):
            if roi is not None and i != roi:
                continue
            t0 = now() if timed else 0
            gray = cv.cvtColor(item.rgb[y : y + height], cv.COLOR_RGB2GRAY)
            if binary:
                gray = cv.threshold(gray, 0, 255, cv.THRESH_BINARY | cv.THRESH_OTSU)[1]
            t1 = now() if timed else 0
            data = gray.tobytes()
            volume += len(data)
            self.api.SetImageBytes(data, width, height, 1, width)
            t2 = now() if timed else 0
            text = self.api.GetUTF8Text().strip()
            score = self.api.MeanTextConf()
            tokens.append(
                dict(
                    text=text,
                    confidence=score,
                    source=item.meta["id"],
                    region=regions[i],
                )
            )
            prep += t1 - t0
            copy += t2 - t1
            ocr += now() - t2 if timed else 0
        return tokens, dict(
            preprocess_ns=prep,
            copy_ns=copy,
            ocr_ns=ocr,
            copy_bytes=volume,
            extraction_ns=now() - t if timed else 0,
        )

    def join(
        self,
        item,
        q,
        tokens,
        module="typed",
        reuse=False,
        plan=False,
        stale=False,
        binary=False,
    ):
        t = now()
        rep = representation(binary)
        r = self.rpc(
            dict(
                observation=item.meta,
                question=q,
                tokens=tokens,
                module=module,
                plan_only=plan,
                reuse=reuse,
                stale=stale,
                representation=rep,
            )
        )
        r.update(tokens=tokens, representation=rep, join_ns=now() - t)
        return r

    def run(self, item, q=QUESTION, module="typed", reuse=False):
        if module in ("ground", "retry"):
            from regions import ground

            return ground(self, item, q, "multi" if module == "ground" else "retry")
        start = now()
        binary = module == "binary"
        plan = self.join(item, q, [], module, reuse, plan=True, binary=binary)
        if plan.get("refusal"):
            plan.update(
                preprocess_ns=0,
                copy_ns=0,
                ocr_ns=0,
                copy_bytes=0,
                extraction_ns=0,
                elapsed_ns=now() - start,
                retried=False,
                observation=item.meta,
            )
            return plan
        tokens, stats = self.extract(item, binary)
        r = self.join(item, q, tokens, module, reuse, binary=binary)
        retried = False
        if module == "adaptive" and r.get("refusal") in (
            "missing_target",
            "incomplete_scene",
            "no_valid_readings",
        ):
            retried = True
            first = r
            tokens, more = self.extract(item, True)
            stats = {k: v + more[k] for k, v in stats.items()}
            r = self.join(item, q, tokens, module, reuse, binary=True)
            r["first_attempt"] = first
            for key in ("join_ns", "planning_ns", "reasoning_ns"):
                r[key] += first[key]
        r["cached"] = plan["cached"]
        r["planning_ns"] += plan["planning_ns"]
        r["join_ns"] += plan["join_ns"]
        r.update(
            stats, elapsed_ns=now() - start, retried=retried, observation=item.meta
        )
        return r
