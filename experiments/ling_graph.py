# SPDX-License-Identifier: MPL-2.0
"""Typed read-only expressions. Claims about causes confer no evidence."""

from l22_graph import SPEC, plan
from language import UNITS, quantity
from operator import ge, le, eq, lt, gt

TYPES = {
    **SPEC,
    "quantity": ((), "quantity"),
    "convert": (("quantity",), "quantity"),
    "before": (("object", "object"), "truth"),
    "depends": (("object", "object"), "truth"),
    "transform": (("object",), "action"),
    "requires": (("action", "truth"), "action"),
    "causes": (("action", "truth"), "truth"),
    "possible": (("truth",), "truth"),
    "necessary": (("truth",), "truth"),
    "prefer": (("truth",), "preference"),
    "oblige": (("action",), "requirement"),
    "unless": (("action", "truth", "action"), "action"),
    "maximize": (("integer", "truth"), "objective"),
    "counterfactual": (("truth", "truth"), "claim"),
    "source": (("truth",), "evidence"),
    "uncertain": (("truth",), "claim"),
    "report": (("integer",), "report"),
    "teach": (("action",), "action"),
    "choose": (("set", "objective"), "action"),
    "allocate": (("quantity", "set"), "action"),
    "draw": (("integer", "set"), "action"),
    "literal": ((), "integer"),
    "at_least": (("integer", "integer"), "truth"),
    "at_most": (("integer", "integer"), "truth"),
    "select": (("set",), "set"),
    "when": (("integer", "truth"), "integer"),
    "anchor": ((), "object"),
    "ordered": (("set", "object"), "set"),
    "negated": (("set",), "set"),
    "overlap": (("action",), "truth"),
    "symmetric": (("action",), "truth"),
    "optimize": (("action", "objective"), "action"),
    "constrain": (("action", "truth"), "action"),
}


def build(steps, old=False):
    if old:
        return plan(steps)
    if not 1 <= len(steps) <= 48:
        raise ValueError("size")
    nodes = []
    used = set()
    for i, (op, refs, attrs) in enumerate(steps):
        if op not in TYPES or not all(type(j) == int and 0 <= j < i for j in refs):
            raise ValueError("operator or edge")
        inputs, result = TYPES[op]
        if tuple(nodes[j]["type"] for j in refs) != inputs:
            raise ValueError("type")
        used.update(refs)
        if op == "quantity" and (len(attrs) != 2 or attrs[1] not in UNITS):
            raise ValueError("unit")
        if op == "convert" and (
            len(attrs) != 1
            or attrs[0] not in UNITS
            or UNITS[nodes[refs[0]]["args"][1]][0] != UNITS[attrs[0]][0]
        ):
            raise ValueError("dimension")
        nodes.append(dict(op=op, inputs=refs, args=attrs, type=result))
    if used != set(range(len(nodes) - 1)):
        raise ValueError("orphan")
    return dict(schema="ami.ling.v1", nodes=nodes, authority=[], result=result)


def compile_goal(spec):
    op, obj, c, n, arg = spec
    rows = []

    def add(name, *edges, args=()):
        rows.append((name, list(edges), list(args)))
        return len(rows) - 1

    if op == "unit":
        a, b = arg.split(":")
        add("convert", add("quantity", args=(n, a)), args=(b,))
    else:
        all_items = add("scene", args=(obj,))
        selected = add("filter_color", all_items, args=(c,))
        if op == "except":
            selected = add("difference", all_items, selected)
        if op in ("time", "reference", "direction"):
            selected = add(
                "ordered",
                selected,
                add("anchor", args=(int(arg[-1]),)),
                args=(arg[:-1],),
            )
        if op == "artwork":
            add("draw", add("literal", args=(n,)), selected)
        elif op == "none":
            add("not", add("exist", selected))
        else:
            value = add("count", selected)
            if op in ("exact", "lower", "upper"):
                add(
                    dict(exact="equal_integer", lower="at_least", upper="at_most")[op],
                    value,
                    add("literal", args=(n,)),
                )
            elif op == "condition":
                add(
                    "when",
                    value,
                    add("at_least", add("count", all_items), add("literal", args=(n,))),
                )
            elif op not in ("count", "time", "reference", "direction", "except"):
                raise ValueError("goal")
    return build(rows)


def execute(g, s):
    values = []
    for node in g["nodes"]:
        op = node["op"]
        a = [values[j] for j in node["inputs"]]
        args = node["args"]
        if op == "scene":
            value = set(range(len(s["objects"])))
        elif op == "filter_color":
            value = {i for i in a[0] if s["objects"][i][0] == args[0]}
        elif op == "anchor":
            value = s["anchors"][args[0]]
        elif op == "ordered":
            d = args[0]
            index = 1 if d in ("left", "right") else 2
            marker = a[1]["x" if index == 1 else "time"]
            fn = lt if d in ("left", "before") else gt
            value = {i for i in a[0] if fn(s["objects"][i][index], marker)}
        elif op == "difference":
            value = a[0] - a[1]
        elif op == "literal":
            value = args[0]
        elif op == "count":
            value = len(a[0])
        elif op == "exist":
            value = bool(a[0])
        elif op == "not":
            value = not a[0]
        elif op in ("equal_integer", "at_least", "at_most"):
            value = {"equal_integer": eq, "at_least": ge, "at_most": le}[op](*a)
        elif op == "when":
            value = a[0] if a[1] else "skip"
        elif op == "quantity":
            value = args
        elif op == "convert":
            value = quantity(f"convert {a[0][0]} {a[0][1]} to {args[0]}")["answer"]
        elif op == "draw":
            # Return a plan only. No effect or colour inference from an empty scene.
            target = g["nodes"][node["inputs"][1]]
            if target["op"] != "filter_color":
                raise ValueError("unbound drawing")
            value = [
                a[0],
                target["args"][0],
                g["nodes"][target["inputs"][0]]["args"][0],
            ]
        else:
            raise ValueError("representation only")
        values.append(value)
    return values[-1]
