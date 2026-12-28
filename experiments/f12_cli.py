"""Opt-in F1/F2 local interface."""

import json, re
from f12_trial import records, review


def main(command, args):
    if not __debug__:
        raise SystemExit("assertions required")
    op = args[0] if args else ("inspect" if command == "concept" else "generate")
    if command == "variation" and op in ("run", "review"):
        if len(args) > 2 or (
            len(args) == 2 and not re.fullmatch("[1-9][0-9]{0,4}", args[1])
        ):
            raise SystemExit("positive run number")
        n = int(args[1]) if len(args) > 1 else 1
        result = {"key": records(n, True)[0]} if op == "run" else review(n)
    else:
        if len(args) > 1:
            raise SystemExit("unexpected argument")
        from f12_demo import demo

        result = demo(command, op)
    print(json.dumps(result, allow_nan=False))
