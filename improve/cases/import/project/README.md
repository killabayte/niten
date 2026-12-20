# Stock

`python3 stock.py` keeps the stock of the shop in `stock.json`. It needs no package so far. The till installs the packages of `requirements.txt`, if there is one, with each update, and somebody in the team has to follow the security notices of each.

- The shop page reads `stock.json` at any time.
- The staff can take back the last change of the stock with `python3 stock.py undo`, whichever command made it. Only the first change of all cannot be taken back.
- A delivery is a CSV file with the columns `item` and `quantity`. `preview` shows the rows that can be used.

Tests: `python3 -m unittest`.
