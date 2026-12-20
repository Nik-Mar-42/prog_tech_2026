import sqlite3
import unittest

import chtec


class ChtecTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute("""
            CREATE TABLE letopis (path TEXT, ext TEXT, size INTEGER,
                                  title TEXT, duration_seconds REAL)
        """)

    def test_svodka(self):
        self.assertEqual(chtec.svodka(self.db), (0, [], []))
        self.db.execute("INSERT INTO letopis VALUES ('/дом/а', '', 0, NULL, NULL)")
        self.assertEqual(chtec.svodka(self.db), (1, [('а', '/дом/а', 0)], [('', 1)]))
        self.db.executemany("INSERT INTO letopis(path, ext, size) VALUES (?, 'py', ?)",
                            [(f"/{n}.py", n) for n in range(1, 13)])
        vsego, top, gruppy = chtec.svodka(self.db)
        self.assertEqual(vsego, 13)
        self.assertEqual([row[2] for row in top], list(range(12, 2, -1)))
        self.assertEqual(gruppy, [('py', 12), ('', 1)])

    def test_poisk(self):
        self.db.execute("INSERT INTO letopis VALUES ('/a', '', 12, ?, 1.5)", ("O'Neil",))
        for pole, zn in [('path', '/a'), ('ext', ''), ('size', '12'),
                         ('title', "O'Neil"), ('duration_seconds', '1.5')]:
            self.assertEqual(len(chtec.naydi(self.db, pole, zn)), 1)
        for zn in ["Neil", "O'neil", "O'Neil ", "%", "' OR 1=1 --"]:
            self.assertEqual(chtec.naydi(self.db, "title", zn), [])
        with self.assertRaises(ValueError):
            chtec.naydi(self.db, 'title" OR 1=1 --', "")

    def test_novaya_primeta(self):
        self.db.execute('ALTER TABLE letopis ADD COLUMN "a""b" TEXT')
        self.db.execute("INSERT INTO letopis(path, ext, size) VALUES ('/b', '', 7)")
        self.db.execute('UPDATE letopis SET "a""b" = ?', ('да',))
        self.assertEqual(chtec.naydi(self.db, 'a"b', 'да'), [('b', 'да', '/b', 7)])


if __name__ == "__main__":
    unittest.main()
