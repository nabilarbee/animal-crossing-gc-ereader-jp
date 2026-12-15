"""hook/romaji_tables.h must be exactly what tools/gen_romaji_tables.py generates."""
import os, unittest
from common import ROOT
import gen_romaji_tables


class Tables(unittest.TestCase):
    def test_up_to_date(self):
        with open(os.path.join(ROOT, "hook", "romaji_tables.h"), encoding="utf-8") as f:
            self.assertEqual(f.read(), gen_romaji_tables.generate())


if __name__ == "__main__":
    unittest.main()
