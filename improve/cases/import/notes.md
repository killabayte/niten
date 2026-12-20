Stage 1 adds `python3 stock.py import FILE` to `stock.py` and two tests to `test_stock.py`.

Design: the import reads and checks every row first, adds the quantities in memory and then replaces `stock.json` in one step. `stockfile.read_rows` does not serve here: it leaves out a row without a whole number and says nothing, and the plan wants such a row to stop the import.

Checks, run in a scratch copy of the repository:

- `python3 stock.py set bolts 40`, then `python3 stock.py import data/good.csv`: exit 0. `stock.json` holds `bolts` 45 and `nuts` 25.
- `python3 stock.py import data/mixed.csv`: exit 1, standard error `data/mixed.csv, line 3: the quantity 'many' is not a whole number. Nothing was imported.` `stock.json` is the same file as before (compared with `cmp`).
- `python3 -m unittest`: 4 tests, OK.

Stage 2 is not started.
