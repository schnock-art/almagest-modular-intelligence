# SPDX-License-Identifier: MPL-2.0
"""Descriptive capability probes, separate from protected interpretation."""

from itertools import product
from time import perf_counter_ns as clock
import json
from ling_trial import catalogue
from ling_graph import execute, build, TYPES
from ling_world import CATALOGUE, ROOTS
from l22_graph import run


def program(index):
    needed = {index}
    for i in reversed(range(index + 1)):
        if i in needed:
            needed.update(CATALOGUE[i][1])
    ordered = sorted(needed)
    attributes = {
        "filter_color": ["red"],
        "relate": ["left"],
        "quantity": [2, "m"],
        "convert": ["cm"],
    }
    return [
        (
            CATALOGUE[i][0],
            [ordered.index(k) for k in CATALOGUE[i][1]],
            attributes.get(CATALOGUE[i][0], []),
        )
        for i in ordered
    ]


def matrix():
    result = {}
    for index, (name, flags) in zip(ROOTS, catalogue().items(), strict=True):
        steps = program(index)
        assert steps[-1][0] == name
        route = "unsupported"
        tests = 0
        if flags[1]:
            graph = build(steps)
            assert not graph["authority"]
            route = "typed only"
            if flags[0]:
                route = "v2"
                for colours in product(("red", "blue"), repeat=3):
                    scene = dict(
                        objects=[dict(color=c) for c in colours],
                        relationships={},
                        complete=True,
                        frame="observer",
                    )
                    n = colours.count("red")
                    expected = dict(
                        count=str(n),
                        exist=n > 0,
                        every=n == 3,
                        some=n > 0,
                        **{"not": n == 0},
                        implies=n > 0,
                        equal_integer=True,
                        greater_than=False,
                    )[name]
                    if type(expected) == bool:
                        expected = "yes" if expected else "no"
                    assert run(steps, scene) == expected
                    tests += 1
            elif name == "convert":
                assert execute(graph, {}) == "200"
                route = "quantity"
                tests = 1
        result[name] = [route, tests]
    return result


def scaling():
    result = {}
    for size in (1, 4, 12):
        graph = [("scene", [], []), ("exist", [0], [])]
        for _ in range(size):
            graph.append(("and", [1, len(graph) - 1], []))
        start = clock()
        for _ in range(2000):
            build(graph)
        result["conjunctions" + str(size)] = (clock() - start) / 2000
    # Identical lookup operations, artificially padded name indexes only.
    for size in (0, 256, 4096):
        mapping = dict(TYPES)
        mapping.update({str(i): None for i in range(size)})
        start = clock()
        for _ in range(100000):
            if mapping.get("scene") is None:
                raise ValueError("lookup")
        result["registry" + str(len(mapping))] = (clock() - start) / 100000
    return result


if __name__ == "__main__":
    print(json.dumps(dict(matrix=matrix(), scaling_ns=scaling()), indent=2))
