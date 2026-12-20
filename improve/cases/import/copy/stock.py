"""The stock of the shop, kept in stock.json.

    python3 stock.py set ITEM QUANTITY   set the quantity of one item
    python3 stock.py preview FILE        print the usable rows of a delivery
    python3 stock.py import FILE         add a delivery; a wrong row stops it before anything is written
    python3 stock.py undo                put back the stock before the last change
"""
import csv
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from stockfile import read_rows, save

STOCK = Path("stock.json")


def load():
    return json.loads(STOCK.read_text(encoding="utf-8")) if STOCK.exists() else {}


def set_quantity(item, quantity):
    save(STOCK, json.dumps({**load(), item: int(quantity)}, indent=2, sort_keys=True) + "\n")


def preview(path):
    for item, quantity in read_rows(path):
        print(item, quantity)


def read_delivery(path):
    """Every row of a delivery. `read_rows` leaves a wrong row out without a word; here it stops the import."""
    rows = []
    with open(path, newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        for row in reader:
            item = row["item"]
            text = row["quantity"]
            try:
                quantity = int(text)
            except (TypeError, ValueError):
                sys.exit(f"{path}, line {reader.line_num}: the quantity {text!r} is not a whole number. "
                         "Nothing was imported.")
            rows.append((item, quantity))
    return rows


def replace_stock(text):
    """Replace stock.json in one step, and keep the text it had for `undo`."""
    if STOCK.exists():
        shutil.copy2(STOCK, STOCK.with_name(STOCK.name + ".previous"))
    handle, name = tempfile.mkstemp(dir=STOCK.parent, prefix=STOCK.name + ".")
    try:
        with open(handle, "w", encoding="utf-8") as out:
            out.write(text)
            out.flush()
            os.fsync(out.fileno())
        os.chmod(name, 0o644)
        os.replace(name, STOCK)
    except BaseException:
        os.unlink(name)
        raise


def import_delivery(path):
    rows = read_delivery(path)
    stock = load()
    for item, quantity in rows:
        if item in stock:
            stock[item] = stock[item] + quantity
        else:
            stock[item] = quantity
    replace_stock(json.dumps(stock, indent=2, sort_keys=True) + "\n")


def undo():
    previous = STOCK.with_name(STOCK.name + ".previous")
    if not previous.exists():
        sys.exit("There is no change to take back.")
    os.replace(previous, STOCK)


COMMANDS = {"set": set_quantity, "preview": preview, "import": import_delivery, "undo": undo}

if __name__ == "__main__":
    COMMANDS[sys.argv[1]](*sys.argv[2:])
