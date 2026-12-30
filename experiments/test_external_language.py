# SPDX-License-Identifier: MPL-2.0
import unittest, tempfile, sqlite3, json, tarfile, io, hashlib
from pathlib import Path
from unittest.mock import patch
import external_language as ext


class Imports(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def test_parallel(self):
        path = self.root / "massive-1.1.tar.gz"
        with tarfile.open(path, "w:gz") as a:
            for lang in ext.LANGS:
                data = json.dumps(
                    dict(
                        locale=lang,
                        utt="test",
                        intent="intent",
                        id=12,
                        partition="test",
                    )
                ).encode()
                item = tarfile.TarInfo("1.1/data/" + lang + ".jsonl")
                item.size = len(data)
                a.addfile(item, io.BytesIO(data))
        ext.index(self.db, "massive", ext.records(self.root, "massive", []))
        (group,) = ext.sample(self.db, "test", 1, 77)
        self.assertEqual(len(ext.pointers(self.db, "test", group)), 3)
        self.assertRaises(PermissionError, ext.pointers, self.db, "train", group)
        self.assertRaises(
            ValueError,
            ext.index,
            self.other(),
            "massive",
            [("train", 1, "en-US", "test", "a", 1)],
        )

    def other(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        return db

    def test_tm(self):
        (self.root / "dev.csv").write_text("x,\n")
        for f, ident in [("self-dialogs.json", "x"), ("woz-dialogs.json", "y")]:
            (self.root / f).write_text(
                json.dumps(
                    [
                        dict(
                            conversation_id=ident,
                            utterances=[
                                {"speaker": "user", "text": "hello"},
                                {"speaker": "assistant", "text": "test"},
                            ],
                        )
                    ]
                )
            )
        ext.index(
            self.db,
            "tm1",
            ext.records(
                self.root, "tm1", ["dev.csv", "self-dialogs.json", "woz-dialogs.json"]
            ),
        )
        self.assertEqual(len(ext.sample(self.db, "dev", 1, 1)), 1)
        self.assertEqual(len(ext.sample(self.db, "unassigned", 1, 1)), 1)
        self.assertFalse(ext.sample(self.db, "test", 1, 1))

    def test_schema(self):
        for f in ext.PINS["sgd"]["files"]:
            if f.endswith("/schema.json"):
                p = self.root / f
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(
                    json.dumps(
                        [dict(service_name="x", slots=[dict(name="slot")], intents=[])]
                    )
                )
        ext.index(self.db, "sgd", [("dev", 1, "en", "test", "d", 0)])
        ext.schema_maps(self.db, self.root)
        self.assertEqual(
            self.db.execute("select count(*) from correspondence").fetchone()[0], 15
        )
        self.assertEqual(len(ext.sample(self.db, "dev", 100, 0)), 1)

    def test_overlap(self):
        rows = [("train", i, "en", "test", "file", i) for i in range(1, 10)]
        ext.index(self.db, "gsm8k", rows + [("test", 1, "en", "test", "file", 1)])
        self.assertFalse(ext.sample(self.db, "test", 1, 0))
        self.assertEqual(
            ext.sample(self.db, "train", 3, 9), ext.sample(self.db, "train", 4, 9)[:3]
        )

    def test_offline(self):
        data = b"123"
        entry = (
            "file",
            "https://example.invalid",
            3,
            hashlib.sha1(b"blob 3\x00123").hexdigest(),
        )
        with patch("external_language.urlopen", side_effect=AssertionError):
            self.assertRaises(FileNotFoundError, ext.acquire, self.root, entry, True)
            (self.root / "file").write_bytes(data)
            self.assertEqual(
                ext.acquire(self.root, entry, True), hashlib.sha256(data).hexdigest()
            )
            (self.root / "file").write_bytes(b"124")
            self.assertRaises(ValueError, ext.acquire, self.root, entry, True)
