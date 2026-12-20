import sqlite3
import unittest

import reader


class ReaderTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("""
            CREATE TABLE letopis (path TEXT, ext TEXT, size INTEGER,
                                  title TEXT, duration_seconds REAL)
        """)

    def test_summary(self):
        self.assertEqual(reader.summary(self.db), (0, [], []))
        self.db.execute("INSERT INTO letopis VALUES ('/дом/а', '', 0, NULL, NULL)")
        self.assertEqual(reader.summary(self.db), (1, [('а', '/дом/а', 0)], [('', 1)]))
        self.db.executemany("INSERT INTO letopis(path, ext, size) VALUES (?, 'py', ?)",
                            [(f"/{n}.py", n) for n in range(1, 13)])
        total, top, groups = reader.summary(self.db)
        self.assertEqual(total, 13)
        self.assertEqual([row[2] for row in top], list(range(12, 2, -1)))
        self.assertEqual(groups, [('py', 12), ('', 1)])

    def test_search(self):
        self.db.execute("INSERT INTO letopis VALUES ('/a', '', 12, ?, 1.5)", ("O'Neil",))
        for field, match_value in [('path', '/a'), ('ext', ''), ('size', '12'),
                         ('title', "O'Neil"), ('duration_seconds', '1.5')]:
            self.assertEqual(len(reader.search_files(self.db, field, match_value)), 1)
        for match_value in ["Neil", "O'neil", "O'Neil ", "%", "' OR 1=1 --"]:
            self.assertEqual(reader.search_files(self.db, "title", match_value), [])
        with self.assertRaises(ValueError):
            reader.search_files(self.db, 'title" OR 1=1 --', "")

    def test_null_is_distinct_from_empty_string_and_literal_null(self):
        self.db.executemany("INSERT INTO letopis(path, title) VALUES (?, ?)",
                            [("a", None), ("b", ""), ("c", "NULL")])
        for path, value in [("a", None), ("b", ""), ("c", "NULL")]:
            self.assertEqual(reader.search_files(self.db, "title", value),
                             [(path, value, path, None)])

    def test_new_field(self):
        self.db.execute('ALTER TABLE letopis ADD COLUMN "a""b" TEXT')
        self.db.execute("INSERT INTO letopis(path, ext, size) VALUES ('/b', '', 7)")
        self.db.execute('UPDATE letopis SET "a""b" = ?', ('да',))
        self.assertEqual(reader.search_files(self.db, 'a"b', 'да'), [('b', 'да', '/b', 7)])


if __name__ == "__main__":
    unittest.main()
