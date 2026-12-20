from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from letopisets import Letopisets
from settings import UGODIE


class EtalonTest(unittest.TestCase):
    def test_obnovlenie_letopisi(self):
        ozhidaniya = {
            "images/animation.gif": dict(width=160, height=120, frame_count=3),
            "videos/flower.mp4": dict(width=960, height=540, video_codec="h264", audio_codec="aac"),
            "videos/flower.webm": dict(width=960, height=540, video_codec="vp8", audio_codec="vorbis"),
            "documents/example.docx": dict(title="Эталон DOCX", author="Летописец", paragraph_count=2),
            "documents/example.xlsx": dict(title="Эталон XLSX", author="Летописец", sheet_count=2),
            "documents/example.pptx": dict(title="Эталон PPTX", author="Летописец", slide_count=2),
            "documents/example.pdf": dict(title="Эталон PDF", author="Летописец", page_count=1, encrypted=0),
            "documents/example.rtf": dict(line_count=2, character_count=10),
            "text/example.txt": dict(line_count=2, character_count=10, encoding="utf_8"),
            "text/example.html": dict(title="Эталон HTML", description="Сказание о цветке", encoding="utf-8"),
        }
        for okonchanie in ("jpg", "png", "webp"):
            ozhidaniya[f"images/photo.{okonchanie}"] = dict(width=320, height=240, frame_count=1)

        with TemporaryDirectory() as vremya:
            khranilishche = Path(vremya) / "etalon.sqlite3"
            letopisets = Letopisets(UGODIE, khranilishche)
            for _ in range(2):
                self.assertEqual(letopisets.obnovi_letopis(), 13)
                with closing(sqlite3.connect(khranilishche)) as svyaz:
                    svyaz.row_factory = sqlite3.Row
                    zapisi = {zapis["path"]: zapis for zapis in svyaz.execute("SELECT * FROM letopis")}
                    self.assertEqual(zapisi.keys(), ozhidaniya.keys())
                    for put, primety in ozhidaniya.items():
                        with self.subTest(put=put):
                            zapis = zapisi[put]
                            self.assertEqual(zapis["size"], (UGODIE / put).stat().st_size)
                            self.assertEqual(zapis["ext"], Path(put).suffix[1:])
                            for imya, znachenie in primety.items():
                                self.assertEqual(zapis[imya], znachenie)
                            if put.startswith("videos/"):
                                self.assertAlmostEqual(zapis["duration_seconds"], 5.06, delta=0.03)
                            else:
                                self.assertIsNone(zapis["duration_seconds"])
                            if put.startswith(("documents/", "text/")):
                                self.assertIsNone(zapis["width"])
                                self.assertIsNone(zapis["video_codec"])
