# SPDX-License-Identifier: MPL-2.0
import io
import tempfile
import unittest
from pathlib import Path
from lg4 import Graph, Ledger, accept, lesson, recursive, pack
from lg4_gallery import garden, exhibit
from lg4_external import wordnet, ewt
from lg4_run import campaign


class Tests(unittest.TestCase):
    def test_revision(self):
        rows = garden()
        ledger = Ledger(
            rows, {"flower": ["Mondschneck", "Schnockel"], "sun": ["Schnockel"]}
        )
        with self.assertRaises(ValueError):
            ledger.resolve("flower")
        self.assertEqual(ledger.resolve("sun"), "Schnockel")
        change = ["flower", "red", 8]
        old = ledger.at(0)
        for kind in ("observe", "uncertain"):
            ledger.event(kind, "Schnockel", change, "sample")
        self.assertIs(old, ledger.at(0))
        ledger.event("change", "Schnockel", change, "clock", 2)
        self.assertIs(old, ledger.at(1))
        keys = ["Blümpling", "Doppelblümpling", "Morgenstern", "Schnockergarten"]
        for graph, values in [
            (old, [21, 42, 32, 84]),
            (ledger.at(2), [24, 48, 33, 96]),
        ]:
            self.assertEqual(
                [
                    sum(v for k, v in graph.read(key).items() if k.endswith(" petals"))
                    for key in keys
                ],
                values,
            )
        ledger.event("rollback", "Schnockel", 0, "restore")
        ledger.event("subtype", "Schnockel", change, "botanist")
        self.assertIn("Schnockel_variant", ledger.at(2).rows)
        ledger.event("revoke", "Schnockel", None, "local")
        self.assertNotIn("Morgenstern", ledger.at(2).rows)
        self.assertEqual(old.read("Mondschneck"), ledger.at(2).read("Mondschneck"))

    def test_refusals(self):
        for row in (
            ["group", ["x", 1]],
            ["group", ["y", 1]],
            ["flower", "red"],
            ["square", ["x", 3]],
            ["flower", "blue", True],
        ):
            with self.assertRaises(ValueError):
                Graph({"x": row})
        g = Graph(garden())
        msg = lesson(g, ["Blümpling"], {}, "recursive")
        with self.assertRaises(ValueError):
            accept(msg, {"Schnockel": ["flower", "red", 9]})
        with self.assertRaises(ValueError):
            accept(pack([2, "Iris", g.rows]), {})
        q = ["group", ["Schnockergarten", 2], ["Morgenstern", 1]]
        self.assertEqual(g.serve(q), recursive(g.rows, q))
        self.assertEqual(g.serve(q)["red petals"], 175)

    def test_external(self):
        xml = b'<Lexicon version="2026"><LexicalEntry><Lemma writtenForm="a"/><Sense synset="a"/></LexicalEntry><Synset id="a"><SynsetRelation relType="hypernym" target="b"/></Synset><Synset id="b"><SynsetRelation relType="hypernym" target="c"/></Synset><Synset id="c"/></Lexicon>'
        self.assertEqual(wordnet(io.BytesIO(xml))["closure"][:2], [1, 1])
        self.assertEqual(
            ewt(["# sent_id = mock", "1\ta\ta\tNOUN\t_\t_\t0\troot\t_\t_"])[
                "sentences"
            ],
            1,
        )

    def test_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            exhibit(root)
            args = ("Smoke", 1, 2)
            with self.assertRaises(RuntimeError):
                campaign(root, "Resume", *args, stop=1)
            with self.assertRaises(ValueError):
                campaign(root, "Analyze", *args)
            block = root / "00000.block"
            before = block.stat().st_mtime_ns
            campaign(root, "Resume", *args)
            campaign(root, "Audit", *args)
            self.assertEqual(before, block.stat().st_mtime_ns)
            block.write_bytes(block.read_bytes().replace(b'"seed":36', b'"seed":37'))
            with self.assertRaises(ValueError):
                campaign(root, "Audit", *args)
