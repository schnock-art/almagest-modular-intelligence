# SPDX-License-Identifier: MPL-2.0
from unittest import TestCase
from rc_cli import dispatch, session
from rc_gallery import gallery
from rc_roles import parse, Role
from rc_state import history, decode, scope, membership
from rc_trial import recover, sealed
from audit_rc import verify


class RoleTests(TestCase):
    def test_replacement(self):
        p = parse("Red. Actually, blue.")
        self.assertEqual(
            [m["role"] for m in p["mentions"]], [Role.REPLACED, Role.TARGET]
        )
        self.assertEqual(p["target"], "blue")
        self.assertEqual(p["mentions"][0]["span"], [0, 3])

    def test_protection(self):
        p = parse("Select blue and protect red.", "standalone")
        self.assertEqual(
            membership(p, ["red", "blue"], True), dict(selected=[1], protected=[0])
        )
        self.assertIsNone(membership(p, [None], True))
        self.assertIsNone(parse("Not red.", complete=False)["target"])
        self.assertIsNone(parse("Don't select red.")["target"])

    def test_speech(self):
        for t in (
            "I previously selected red.",
            "Did you select red?",
            'She said "red".',
            "If red, choose blue.",
            "Blue with gold outlines.",
        ):
            p = parse(t)
            self.assertIsNone(p["target"])
            self.assertFalse(p["permissions"])

    def test_quantifiers(self):
        self.assertTrue(verify())
        self.assertFalse(scope("not all red", []))
        self.assertTrue(scope("all nonred", []))
        self.assertIsNone(scope("except red", [(None, False)]))

    def test_revision(self):
        self.assertIsNone(decode("I meant blue; I meant red"))
        self.assertIsNone(decode("Maybe blue"))
        self.assertEqual(
            history(
                [
                    "I observed blue; I meant blue",
                    "I observed retract",
                    "I observed restore",
                ]
            )[-1],
            ("blue", "blue", "red"),
        )
        with self.assertRaises(ValueError):
            history(["I meant restore"])
        self.assertEqual(dispatch(["correct"])["verified"], ("blue", "blue", "red"))

    def test_passive(self):
        self.assertEqual(
            session(["Blue.", "Maybe red."])[-1]["current"]["colour"], "blue"
        )
        self.assertFalse(dispatch(["interpret", "Send red."])["permissions"])
        with self.assertRaises(ValueError):
            dispatch(["interpret", "x" * 4097])

    def test_recovery(self):
        for s in sealed("recovery"):
            self.assertLessEqual(len(recover(s, "adaptive", 3)["trace"]), 3)
        self.assertIsNone(recover({"initial": "I decline."}, "adaptive", 5)["value"])

    def test_art(self):
        self.assertEqual(gallery()["verified"], 6)
