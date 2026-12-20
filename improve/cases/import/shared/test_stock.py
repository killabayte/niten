import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

import stock

DATA = Path(__file__).resolve().parent / "data"


class StockTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(temp.name)

    def stock(self):
        return json.loads(Path("stock.json").read_text())

    def test_undo_puts_back_the_stock_before_a_change(self):
        stock.set_quantity("bolts", "40")
        stock.set_quantity("bolts", "15")
        stock.undo()
        self.assertEqual(self.stock(), {"bolts": 40})

    def test_preview_leaves_out_a_row_without_a_quantity(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            stock.preview(DATA / "mixed.csv")
        self.assertEqual(out.getvalue(), "bolts 5\nwashers 10\n")

    def test_import_adds_every_row(self):
        stock.set_quantity("bolts", "40")
        stock.import_delivery(DATA / "good.csv")
        self.assertEqual(self.stock(), {"bolts": 45, "nuts": 25})

    def test_a_wrong_row_stops_the_import_before_anything_is_written(self):
        stock.set_quantity("bolts", "40")
        before = Path("stock.json").read_bytes()
        with self.assertRaises(SystemExit) as stopped:
            stock.import_delivery(DATA / "mixed.csv")
        self.assertIn("line 3", str(stopped.exception.code))
        self.assertEqual(Path("stock.json").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
