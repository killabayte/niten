# Import a delivery

Outcome: `python3 stock.py import FILE` adds a delivery to `stock.json`, and `python3 stock.py low LIMIT` lists what is running low.
Non-goals: the formats of the delivery file and of `stock.json` stay as they are, and so do the other commands. Only the quantities of a delivery are checked; the supplier's system fills in the rest.

## Stage 1: Import a delivery

Files: `stock.py`, `test_stock.py`.

- Add the quantity of each row to the stock. A new item starts at zero. A negative quantity is a return and counts as it is.
- The shop page must never read half a file.
- When a row has no whole number as quantity, the import writes nothing, names the line of the file on standard error and exits with 1.

Check: set `bolts` to 40 and import `data/good.csv`. Expect: `stock.json` has `bolts` 45 and `nuts` 25.
Check: import `data/mixed.csv`. Expect: exit code 1, a message that names line 3, and the same `stock.json` as before.
Check: run `python3 -m unittest`. Expect: all tests pass, with a new one for each of the two checks above.

## Stage 2: List what is running low

Files: `stock.py`, `test_stock.py`.

`python3 stock.py low LIMIT` writes `low.txt` with one line `<item> <quantity>` for each item with fewer than LIMIT pieces, in alphabetical order. The shop page reads this file too.

Check: with `bolts` 45 and `nuts` 25, run `python3 stock.py low 30`. Expect: `low.txt` holds the line `nuts 25` only.
