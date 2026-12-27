import unittest

from a3_tasks import authored, history, oracle, targets
from a3_external import interpret


class TransferTests(unittest.TestCase):
    def test_existence_fragment(self):
        objects = [dict(color="red", shape="sphere"), dict(color="green", shape="cube")]
        self.assertTrue(oracle(interpret("Are there any red spheres?", objects)))
        self.assertFalse(oracle(interpret("Are there green spheres?", objects)))
        for text in ("Count cubes", "Are there no cubes?", "Are there red green spheres?"):
            self.assertIsNone(interpret(text, objects))

    def test_panel(self):
        for seed in (97001, 98300):
            panel = targets(seed)
            sources = {r["example"]["evidence"] for r in history(seed, 4)}
            for row in panel[2:14]:
                p = row["problem"]
                c = p["clauses"][0]
                self.assertNotIn(c["evidence"], sources)
                self.assertEqual(oracle(c), oracle(authored(p)["clauses"][0]))
