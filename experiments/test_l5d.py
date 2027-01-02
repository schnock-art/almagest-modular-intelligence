# SPDX-License-Identifier: MPL-2.0
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from l5d import Session, read
from l5d_gallery import gallery, draw, verify
from l5d_run import run, sources
from l5d_panel import block
from l5d_audit import audit


class Dialogue(unittest.TestCase):
    def test_two_histories(self):
        s = Session()
        s.say("i want red")
        s.say("make it blue just this once")
        self.assertEqual(s.say("preview"), ("preview", "blue"))
        self.assertEqual(s.say("preview"), ("preview", "red"))
        self.assertEqual(s.replay(2).history[1][-1], ("preview", "red"))
        s.say("i observed red")
        s.say("the earlier measurement was incorrect")
        self.assertIsNone(s.say("what did i last observe")[1])
        self.assertEqual(s.replay().history, s.history)

    def test_distinctions(self):
        s = Session()
        s.say("i want blue or red")
        self.assertEqual(s.say("preview")[0], "unresolved")
        s.say("i refuse")
        self.assertIsNone(s.say("preview")[1])
        s.say("if the total exceeds twelve remove the smallest group")
        self.assertEqual(s.say("groups 7 and 8"), ("groups", 8))
        self.assertEqual(s.say("groups 5 and 7"), ("groups", 12))
        for x in (
            "don't want red",
            "wait no the other ones haha",
            "canwe keep teh red ones where they are",
            "hmhm maybe a bit warmer? :D",
        ):
            self.assertEqual(read(x)[0], "unsupported")
        self.assertEqual(read("actually make htose blue pls"), ("want", "blue"))
        self.assertEqual(read("don t change the left one tho"), ("exclude", "left"))

    def test_words(self):
        s = Session()
        s.say("bud means a red 4 petal flower")
        s.say("twins means 2 bud")
        self.assertEqual(s.say("bud means 2 twins")[0], "unresolved")
        self.assertEqual(s.say("count petals in twins"), ("count", 8))
        self.assertEqual(s.say("count petals in twins", "B")[0], "unresolved")

    def test_art(self):
        self.assertEqual(gallery().count("<section"), 18)
        with self.assertRaises(ValueError):
            verify(draw("red", 7, "red", "red"), 0)

    def test_recovery(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            lock = dict(sources=sources(), window=12, fixed=0)
            with patch("l5d_run.seed", return_value=0):
                with (
                    patch(
                        "l5d_run.block", side_effect=[block(0, 0), KeyboardInterrupt]
                    ),
                    self.assertRaises(KeyboardInterrupt),
                ):
                    run(root, "Resume", "Smoke", lock)
                first = root / "primary-0000.json"
                prior = first.read_bytes()
                run(root, "Resume", "Smoke", lock)
                self.assertEqual(first.read_bytes(), prior)
                first.write_bytes(b"[]")
                with self.assertRaises(ValueError):
                    run(root, "Audit", "Smoke", lock)

    def test_audit(self):
        row = block(42, 0)
        audit(42, 0, row)
        row["read.split"] = 1 - row["read.split"]
        with self.assertRaises(ValueError):
            audit(42, 0, row)
