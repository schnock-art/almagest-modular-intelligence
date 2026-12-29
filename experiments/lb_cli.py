# SPDX-License-Identifier: MPL-2.0
import json
from lb_demo import demo


def dispatch(args):
    if not __debug__:
        raise ValueError("assertions required")
    op, *rest = args or ["context"]
    if op in ("benchmark", "review", "replay"):
        (n,) = rest or ["1"]
        if op == "replay":
            from audit_lb import audit

            return audit(n)
        from lb_review import review

        return review(n, op == "benchmark")
    if rest:
        raise ValueError("unexpected argument")
    if op == "gallery":
        from lb_gallery import gallery

        return gallery()
    return demo(op)


def main(args):
    try:
        print(json.dumps(dispatch(args), indent=2))
    except (ValueError, OSError) as error:
        raise SystemExit(str(error))
