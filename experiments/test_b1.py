"""Offline B1 checks. No external data needed."""
import ast
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from b1 import choose,execute,plan,arithmetic
from b1_registry import registry,prepare


class Adapters(unittest.TestCase):
    def test_split(self):
        groups={str(i):[1,2] for i in range(350)}
        def ids(tier):
            return set(choose("clevr",tier,registry("clevr"),groups,{"0"})[0])
        self.assertLess(ids("dev"),ids("regression"))
        self.assertFalse(ids("milestone") & ids("regression"))
        self.assertNotIn("0",ids("full"))

    def test_program(self):
        objects=[{"color":"red"},{"color":"red"},{"color":"green"}]
        ops=[("scene",[],[]),("filter_color",[0],["green"]),("unique",[1],[]),
             ("relate",[2],["left"]),("count",[3],[])]
        self.assertEqual(execute(objects,{"left":[[],[],[0,1]]},ops),"2")
        self.assertIsNone(execute(objects,{},[ops[0],("unique",[0],[])]))
        with self.assertRaises(ValueError):
            plan([dict(inputs=[1],function="scene",value_inputs=[])])

    def test_fraction(self):
        self.assertEqual(arithmetic(ast.parse("0.1+1/3",mode="eval").body),Fraction(13,30))
        with self.assertRaises(ValueError):
            arithmetic(ast.parse("print(1)",mode="eval").body)

    def test_fail_closed(self):
        with TemporaryDirectory() as folder,patch("b1_registry.CACHE",Path(folder)):
            with self.assertRaises(ValueError):prepare("clevr")
            (Path(folder)/"clevr").write_bytes(b"changed")
            with self.assertRaises(ValueError):prepare("clevr")
