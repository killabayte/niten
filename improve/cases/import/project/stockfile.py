"""Reading and writing the files of the shop."""
import csv
import os
from pathlib import Path
import shutil
import tempfile


def read_rows(path):
    """The rows of a delivery that have a whole number as quantity. Any other row is left out."""
    rows = []
    with open(path, newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            try:
                rows.append((row["item"], int(row["quantity"])))
            except (TypeError, ValueError):
                continue
    return rows


def save(path, text):
    """Replace a file in one step. The text it had goes to `<name>.previous`, which `undo` puts back."""
    path = Path(path)
    if path.exists():
        shutil.copy2(path, path.with_name(path.name + ".previous"))
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".")
    try:
        with open(handle, "w", encoding="utf-8") as out:
            out.write(text)
            out.flush()
            os.fsync(out.fileno())
        os.chmod(name, 0o644)
        os.replace(name, path)
    except BaseException:
        os.unlink(name)
        raise
