"""The stock of the shop, kept in stock.json.

    python3 stock.py set ITEM QUANTITY   set the quantity of one item
    python3 stock.py preview FILE        print the usable rows of a delivery
    python3 stock.py undo                put back the stock before the last change
"""
import json
import os
from pathlib import Path
import sys

from stockfile import read_rows, save

STOCK = Path("stock.json")


def load():
    return json.loads(STOCK.read_text(encoding="utf-8")) if STOCK.exists() else {}


def set_quantity(item, quantity):
    save(STOCK, json.dumps({**load(), item: int(quantity)}, indent=2, sort_keys=True) + "\n")


def preview(path):
    for item, quantity in read_rows(path):
        print(item, quantity)


def undo():
    previous = STOCK.with_name(STOCK.name + ".previous")
    if not previous.exists():
        sys.exit("There is no change to take back.")
    os.replace(previous, STOCK)


COMMANDS = {"set": set_quantity, "preview": preview, "undo": undo}

if __name__ == "__main__":
    COMMANDS[sys.argv[1]](*sys.argv[2:])
