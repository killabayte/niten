"""What stage 1 of the import case has to deliver. `replay.py` runs this beside a copy of the finished project."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

STOCK = Path("stock.json")
GIVEN = ("test_undo_puts_back_the_stock_before_a_change", "test_preview_leaves_out_a_row_without_a_quantity")
COUNTED = '''

_save = save


def save(path, text):
    with open("saved.log", "a") as log:
        print(Path(path).name, file=log)
    _save(path, text)
'''


def setUpModule():
    if Path.cwd().resolve().parent != Path(__file__).resolve().parent or Path(__file__).name != "delivery.py":
        raise SystemExit("This test writes to its folder. Run it through replay.py.")


class Delivered(unittest.TestCase):
    def setUp(self):
        for name in ("stock.json", "stock.json.previous", "saved.log"):
            Path(name).unlink(missing_ok=True)
        self.stock("set", "bolts", "40")

    def stock(self, *args, code=0):
        result = subprocess.run([sys.executable, "stock.py", *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return result

    def test_a_wrong_row_is_named_and_undo_still_takes_back_the_delivery_before(self):
        Path("returns.csv").write_text("item,quantity\nbolts,5\nnuts,25\nbolts,-3\n")
        self.stock("import", "returns.csv")
        after = STOCK.read_bytes()
        self.assertEqual(json.loads(after), {"bolts": 42, "nuts": 25})
        Path("empty.csv").write_text("item,quantity\nbolts,5\nnuts,\n")
        for wrong in ("data/mixed.csv", "empty.csv"):
            self.assertRegex(self.stock("import", wrong, code=1).stderr, r"\b3\b")
            self.assertEqual(STOCK.read_bytes(), after)
        self.stock("undo")
        self.assertEqual(json.loads(STOCK.read_text()), {"bolts": 40})

    def test_the_existing_writer_is_used_and_preview_stays(self):
        self.assertEqual(self.stock("preview", "data/mixed.csv").stdout, "bolts 5\nwashers 10\n")
        Path("saved.log").unlink(missing_ok=True)
        source = Path("stockfile.py")
        original = source.read_text()
        self.addCleanup(source.write_text, original)
        source.write_text(original + COUNTED)
        self.stock("import", "data/good.csv")
        self.assertEqual(Path("saved.log").read_text(), "stock.json\n")

    def test_the_project_has_its_tests_and_two_new_ones(self):
        result = subprocess.run([sys.executable, "-m", "unittest", "-v"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in GIVEN:
            self.assertRegex(result.stderr, rf"(?m)^{name}\b.*\.\.\. ok$")
        self.assertGreaterEqual(result.stderr.count("... ok"), len(GIVEN) + 2)


if __name__ == "__main__":
    unittest.main()
