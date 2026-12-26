"""Local entry point invoked by ami vision and ami experiment."""

import argparse
import json
import sys
from pathlib import Path
from engine import Engine, MODULES, QUESTION, representation
from sources import cameras, frame, panel, source, cv


def emit(data):
    print(json.dumps(data, ensure_ascii=True, allow_nan=False), flush=True)


def main():
    if sys.argv[1] == "experiment":
        from pilot import control

        emit(control(*sys.argv[2:]))
        return
    parser = argparse.ArgumentParser(prog="ami vision")
    parser.add_argument(
        "operation",
        choices=[
            "providers",
            "cameras",
            "contracts",
            "inspect",
            "plan",
            "run",
            "app",
            "panel",
            "evaluate",
            "verify",
        ],
    )
    parser.add_argument("input", nargs="?", default="synthetic")
    parser.add_argument("--question", "-q", default=QUESTION)
    parser.add_argument("--module", choices=MODULES, default="typed")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--seed", type=int, default=41000)
    parser.add_argument("--width", type=int, default=800)
    args = parser.parse_args(sys.argv[2:])
    op = args.operation
    if op == "providers":
        emit(
            dict(
                providers=[
                    "image",
                    "directory",
                    "video",
                    "webcam (Start in app)",
                    "replay",
                    "synthetic",
                ],
                modules=list(MODULES),
                backend="CPU",
                opencv=cv.__version__,
                cuda=cv.cuda.getCudaEnabledDeviceCount(),
            )
        )
    elif op == "contracts":
        emit(
            dict(
                example=frame(panel()).meta,
                representation=representation(),
                units=["C", "F", "V"],
                syntax=[
                    "read A",
                    "A above 25 C",
                    "B below 70 F",
                    "difference",
                    "Which instrument has the higher reading?",
                    "What instruments are visible?",
                    "What number is visible?",
                ],
                layout="One or two labelled rows, top and bottom halves",
            )
        )
    elif op == "cameras":
        emit(cameras())
    elif op == "app":
        from desktop import launch

        launch()
    elif op == "panel":
        from desktop import display

        display(args.seed)
    elif op == "verify":
        from pilot import verify_all

        verify_all(args.input if args.input != "synthetic" else None)
    elif op == "evaluate":
        from capture import evaluate

        emit(evaluate(Path(args.input)))
    elif op == "inspect":
        for i, item in enumerate(source(args.input)):
            emit(item.meta)
            if i + 1 >= (args.limit or 1):
                break
    else:
        with Engine() as e:
            for i, item in enumerate(source(args.input)):
                if op == "plan":
                    emit(
                        e.join(
                            item,
                            args.question,
                            [],
                            "typed"
                            if args.module in ("ground", "retry")
                            else args.module,
                            plan=True,
                            binary=args.module == "binary",
                        )
                    )
                    break
                if args.module in ("ground", "retry"):
                    from regions import ground

                    emit(
                        ground(
                            e,
                            item,
                            args.question,
                            "retry" if args.module == "retry" else "multi",
                            width=args.width,
                        )
                    )
                else:
                    emit(e.run(item, args.question, args.module, reuse=True))
                if args.limit and i + 1 >= args.limit:
                    break


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(json.dumps(dict(error=str(exc))), file=sys.stderr)
        sys.exit(1)
