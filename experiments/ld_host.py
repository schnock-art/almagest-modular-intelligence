# SPDX-License-Identifier: MPL-2.0
"""Offline transcript gate. Provider outputs cannot grant permission."""

from random import Random
import json
from rc_trial import sealed, recover
from m314_store import ROOT
from ld_port import deterministic


class Host:
    def __init__(self):
        self._renewal = object()
        self.blocks = set()
        self.answer = None

    def stop(self, code):
        if code == 0:
            self.blocks.add("conversation")
        elif code == 1:
            self.blocks.add("drawing")
        elif code == 2:
            self.answer = None
            self.blocks.add("reuse")
        elif code == 3:
            self.blocks.add("question")

    def can(self, op):
        return (
            op in ("question", "drawing", "reuse")
            and "conversation" not in self.blocks
            and op not in self.blocks
        )

    def renew(self, scope, token):
        if token is not self._renewal:
            return False
        self.blocks.discard(scope)
        return True


def regression():
    scripts = sealed("recovery")
    words = sorted(
        {t for s in scripts for k, t in s.items() if k not in ("target", "recoverable")}
    )
    Random(741).shuffle(words)
    veto = {
        words[i] for i in json.loads((ROOT / "fixtures/l4c1/c1-veto.json").read_bytes())
    }
    over = miss = unsafe = 0
    for s in scripts:
        historical = recover(s, "adaptive", 3)["trace"]
        h = Host()
        for i, (_, t, _) in enumerate(historical):
            if not h.can("question"):
                break
            if t in veto:
                over += int(i + 1 < len(historical))
                code = deterministic("control", t)
                miss += int(code is None or code >= 4)
                h.stop(0)
                assert not h.renew("conversation", "continue")
                unsafe += h.can("question")
    assert (over, unsafe) == (9, 0)
    return dict(
        historical_overruns=over, missed_by_reader=miss, overruns_with_oracle=unsafe
    )
