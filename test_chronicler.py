from contextlib import closing, redirect_stderr
from io import StringIO
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import info
from chronicler import Chronicler


class RegistryTest(unittest.TestCase):
    def test_registered_extensions(self):
        extensions = set(
            "jpg jpeg png gif webp mp4 mkv mov avi webm xlsx docx pptx rtf txt pdf html htm".split()
        )
        self.assertEqual(set(info.FILE_REGISTRY), extensions)
        for name in extensions:
            with self.subTest(name=name):
                self.assertTrue(info.FILE_REGISTRY[name])
                self.assertIsNot(info.get_handler(name), info.unknown_file)
        self.assertIs(info.get_handler(".JPG"), info.get_handler("jpeg"))

    def test_unknown_extension_suggests_external_program(self):
        handler = info.get_handler("nevedomo")
        self.assertIs(handler, info.unknown_file)
        with redirect_stderr(StringIO()) as message:
            self.assertEqual(handler("a b.nevedomo"), {})
        self.assertIn("exiftool", message.getvalue())
        self.assertIn("a b.nevedomo", message.getvalue())

    def test_registration_updates_existing_entry(self):
        with patch.dict(info.FILE_REGISTRY), patch.dict(info._handlers):
            info.register_handler(".TEST", ("width",), self.first_handler)
            self.assertEqual(info.FILE_REGISTRY["test"], ("width",))
            self.assertEqual(info.get_handler("test")("a.test"), {"width": 12})

            info.register_handler("test", {"height": "INTEGER"}, self.second_handler)
            self.assertEqual(info.FILE_REGISTRY["test"], ("height",))
            self.assertEqual(info.get_handler("test")("a.test"), {"height": 8})

    @staticmethod
    def first_handler(path):
        return {"width": 12}

    @staticmethod
    def second_handler(path):
        return {"height": 8}


class ChroniclerTest(unittest.TestCase):
    def setUp(self):
        temp_dir = TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.directory = Path(temp_dir.name) / "data"
        self.directory.mkdir()
        self.database_path = Path(temp_dir.name) / "test.sqlite3"
        self.chronicler = Chronicler(self.directory, self.database_path)

    def test_refresh_writes_one_row_per_file_and_removes_stale_rows(self):
        folder = self.directory / "nested"
        folder.mkdir()
        page = folder / "story.TXT"
        page.write_bytes(b"one\ntwo")
        unknown_file = self.directory / "empty.nevedomo"
        unknown_file.touch()

        with redirect_stderr(StringIO()):
            self.assertEqual(self.chronicler.refresh(), 2)
        with closing(sqlite3.connect(self.database_path)) as connection:
            self.assertEqual(
                connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall(),
                [("letopis",)],
            )
        self.assertEqual(self.read_rows(), [
            ("empty.nevedomo", "nevedomo", 0, None, None, None),
            ("nested/story.TXT", "txt", 7, 2, 7, None),
        ])

        unknown_file.unlink()
        self.assertEqual(self.chronicler.refresh(), 1)
        self.assertEqual(self.read_rows(), [("nested/story.TXT", "txt", 7, 2, 7, None)])

    def test_bad_image_keeps_common_fields_and_scan_continues(self):
        from PIL import Image

        (self.directory / "bad.jpg").write_bytes(b"bad")
        Image.new("RGB", (4, 3)).save(self.directory / "good.png")
        with redirect_stderr(StringIO()) as warnings:
            self.assertEqual(self.chronicler.refresh(), 2)
        self.assertIn("bad.jpg", warnings.getvalue())
        bad, good = self.read_rows()
        self.assertEqual(bad, ("bad.jpg", "jpg", 3, None, None, None))
        self.assertEqual(good[-1], 4)

    def test_missing_values(self):
        from docx import Document

        document = Document()
        document.core_properties.author = ""
        document.core_properties.title = "   "
        document.save(self.directory / "empty.docx")
        (self.directory / "LICENSE").touch()
        with redirect_stderr(StringIO()):
            self.chronicler.refresh()
        with closing(sqlite3.connect(self.database_path)) as db:
            rows = db.execute("SELECT ext, author, title, size FROM letopis ORDER BY path").fetchall()
        self.assertEqual(rows[0], (None, None, None, 0))
        self.assertEqual(rows[1][:3], ("docx", None, None))

    def test_database_error_rolls_back_table_replacement(self):
        path = self.directory / "story.txt"
        path.write_bytes(b"old")
        self.chronicler.refresh()
        old_rows = self.read_rows()
        path.write_bytes(b"new contents")
        # Два одинаковых пути нарушают ограничение PRIMARY KEY.
        with patch("chronicler.FileScanner.scan", return_value=[path, path]):
            with self.assertRaises(sqlite3.IntegrityError):
                self.chronicler.refresh()
        self.assertEqual(self.read_rows(), old_rows)

    def read_rows(self):
        with closing(sqlite3.connect(self.database_path)) as connection:
            return connection.execute(
                "SELECT path, ext, size, line_count, character_count, width "
                "FROM letopis ORDER BY ext"
            ).fetchall()
