import json, re


def main(args):
    if not __debug__:
        raise SystemExit("enable assertions")
    op = args[0] if args else "trace"
    if op in ("run", "review"):
        if len(args) > 2 or (
            len(args) == 2 and not re.fullmatch("[1-9][0-9]{0,4}", args[1])
        ):
            raise SystemExit("positive run number")
        n = int(args[1]) if len(args) == 2 else 1
        from a43_review import review, records

        result = review(n) if op == "review" else dict(key=records(n, True)[0])
    else:
        if len(args) > 1:
            raise SystemExit("unexpected arguments")
        from a43_demo import demo

        result = demo(op)
    print(json.dumps(result, allow_nan=False))
