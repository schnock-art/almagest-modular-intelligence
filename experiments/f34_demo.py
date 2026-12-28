"""Local commands for one supplied request or a replayed chain of explicit edits."""

from f34_gallery import gallery, BRIEF, DIALOG
from f34_session import trace, replay, interpretation, chain
from f34_art import paint, rng
from i_study import send
from m314_store import ROOT


def blind():
    gallery()
    names = ["world0", "world1", "world2", "winter", "sender", "receiver"]
    rng(6100000, "order").shuffle(names)
    html = [
        "<!doctype html><meta charset=utf-8><title>Gallery study</title><h1>Five mostly warm flowers</h1><p>For each panel, record whether it fits this request, what warm refers to, and any uncertainty. Judge appearance separately. No responses are transmitted. Print to retain annotations.</p>"
    ]
    for i, name in enumerate(names):
        import base64
        from f34_gallery import works

        b = base64.b64encode(works()[name][0]).decode()
        html.append(
            f'<section><h2>Panel {i + 1}</h2><img alt="Panel {i + 1}" src="data:image/svg+xml;base64,{b}"><textarea aria-label="Notes {i + 1}" rows=10 cols=48></textarea></section>'
        )
    dest = ROOT / "target/f34-blind.html"
    data = "\n".join(html).encode()
    if not dest.exists():
        with dest.open("xb") as f:
            f.write(data)
    if dest.read_bytes() != data:
        raise ValueError("different study sheet")
    return str(dest)


def demo(command, op, args):
    if len(args) > 13:
        raise SystemExit("too many edits")
    if op == "gallery" and not args:
        return gallery()
    if op == "blind" and not args:
        return blind()
    try:
        if op == "revise":
            text, lines = (args[0], args[1:]) if args else (BRIEF, DIALOG)
            history = replay(text, lines)
            s = chain(text, lines)[-1]
            name, _ = send(["f34-edit", history[-1]["root"]], paint(s.goal, s.parts))
            return dict(history=history, local="target/o1/" + name)
        if op == "clarify":
            if len(args) > 2:
                raise ValueError("request then alternative number")
            text = args[0] if args else "Draw four cool flowers in a row or a ring."
            return trace(
                text,
                choice=int(args[1]) - 1 if len(args) > 1 else None,
                write=command == "composition" and len(args) > 1,
            )
        if len(args) > 1:
            raise ValueError("one quoted request")
        text = args[0] if args else BRIEF
        if op == "inspect":
            return interpretation(text)
        if op == "compare":
            return [trace(text, i) for i in (5900000, 5900001)]
        if op in ("trace", "draw", "partial"):
            return trace(
                text,
                partial=op == "partial",
                write=command == "composition" and op != "trace",
            )
    except ValueError as e:
        return dict(status="refused", reason=str(e))
    raise SystemExit("unsupported command")
