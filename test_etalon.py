from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from chronicler import Chronicler
SCAN_DIRECTORY = Path(__file__).resolve().parent / "etalon"


class EtalonTest(unittest.TestCase):
    def test_refresh(self):
        expected = {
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
        for extension in ("jpg", "png", "webp"):
            expected[f"images/photo.{extension}"] = dict(width=320, height=240, frame_count=1)

        with TemporaryDirectory() as temp_dir:
            database_path = Path(temp_dir) / "etalon.sqlite3"
            chronicler = Chronicler(SCAN_DIRECTORY, database_path)
            for _ in range(2):
                self.assertEqual(chronicler.refresh(), 13)
                with closing(sqlite3.connect(database_path)) as connection:
                    connection.row_factory = sqlite3.Row
                    records = {record["path"]: record for record in connection.execute("SELECT * FROM letopis")}
                    self.assertEqual(records.keys(), expected.keys())
                    for path, fields in expected.items():
                        with self.subTest(path=path):
                            record = records[path]
                            self.assertEqual(record["size"], (SCAN_DIRECTORY / path).stat().st_size)
                            self.assertEqual(record["ext"], Path(path).suffix[1:])
                            for name, value in fields.items():
                                self.assertEqual(record[name], value)
                            if path.startswith("videos/"):
                                self.assertAlmostEqual(record["duration_seconds"], 5.06, delta=0.03)
                            else:
                                self.assertIsNone(record["duration_seconds"])
                            if path.startswith(("documents/", "text/")):
                                self.assertIsNone(record["width"])
                                self.assertIsNone(record["video_codec"])
