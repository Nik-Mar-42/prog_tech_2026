from contextlib import closing, redirect_stderr
from io import StringIO
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import info
from letopisets import Letopisets


class VseimennikTest(unittest.TestCase):
    def test_registered_extensions(self):
        okonchaniya = set(
            "jpg jpeg png gif webp mp4 mkv mov avi webm xlsx docx pptx rtf txt pdf html htm".split()
        )
        self.assertEqual(set(info.Vseimennik), okonchaniya)
        for imya in okonchaniya:
            with self.subTest(imya=imya):
                self.assertTrue(info.Vseimennik[imya])
                self.assertIsNot(info.prizovi_veduna(imya), info.nevedomoe)
        self.assertIs(info.prizovi_veduna(".JPG"), info.prizovi_veduna("jpeg"))

    def test_unknown_extension_suggests_external_program(self):
        vedun = info.prizovi_veduna("nevedomo")
        self.assertIs(vedun, info.nevedomoe)
        with redirect_stderr(StringIO()) as vest:
            self.assertEqual(vedun("a b.nevedomo"), {})
        self.assertIn("exiftool", vest.getvalue())
        self.assertIn("a b.nevedomo", vest.getvalue())

    def test_registration_updates_existing_entry(self):
        with patch.dict(info.Vseimennik), patch.dict(info._veduny):
            info.vnesi_vo_vseimennik(".TEST", ("width",), self._primeta)
            self.assertEqual(info.Vseimennik["test"], ("width",))
            self.assertEqual(info.prizovi_veduna("test")("a.test"), {"width": 12})

            info.vnesi_vo_vseimennik("test", {"height": "INTEGER"}, self._novaya_primeta)
            self.assertEqual(info.Vseimennik["test"], ("height",))
            self.assertEqual(info.prizovi_veduna("test")("a.test"), {"height": 8})

    @staticmethod
    def _primeta(put):
        return {"width": 12}

    @staticmethod
    def _novaya_primeta(put):
        return {"height": 8}


class LetopisetsTest(unittest.TestCase):
    def setUp(self):
        vremya = TemporaryDirectory()
        self.addCleanup(vremya.cleanup)
        self.ugodie = Path(vremya.name) / "data"
        self.ugodie.mkdir()
        self.khranilishche = Path(vremya.name) / "test.sqlite3"
        self.letopisets = Letopisets(self.ugodie, self.khranilishche)

    def test_refresh_writes_one_row_per_file_and_removes_stale_rows(self):
        tropa = self.ugodie / "nested"
        tropa.mkdir()
        svitok = tropa / "story.TXT"
        svitok.write_bytes(b"one\ntwo")
        nevedomoe = self.ugodie / "empty.nevedomo"
        nevedomoe.touch()

        with redirect_stderr(StringIO()):
            self.assertEqual(self.letopisets.obnovi_letopis(), 2)
        with closing(sqlite3.connect(self.khranilishche)) as svyaz:
            self.assertEqual(
                svyaz.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall(),
                [("letopis",)],
            )
        self.assertEqual(self._zapisi(), [
            (str(nevedomoe), "nevedomo", 0, None, None, None),
            (str(svitok), "txt", 7, 2, 7, None),
        ])

        nevedomoe.unlink()
        self.assertEqual(self.letopisets.obnovi_letopis(), 1)
        self.assertEqual(self._zapisi(), [(str(svitok), "txt", 7, 2, 7, None)])

    def test_failure_rolls_back_table_replacement(self):
        svitok = self.ugodie / "story.txt"
        svitok.write_bytes(b"old")
        self.letopisets.obnovi_letopis()
        prezhnie_zapisi = self._zapisi()

        svitok.write_bytes(b"new contents")
        with patch("info.prizovi_veduna", return_value=self._bede):
            with self.assertRaisesRegex(OSError, "Ошибка чтения"):
                self.letopisets.obnovi_letopis()
        self.assertEqual(self._zapisi(), prezhnie_zapisi)

    def _zapisi(self):
        with closing(sqlite3.connect(self.khranilishche)) as svyaz:
            return svyaz.execute(
                "SELECT path, ext, size, line_count, character_count, width "
                "FROM letopis ORDER BY ext"
            ).fetchall()

    @staticmethod
    def _bede(put):
        raise OSError("Ошибка чтения")
