Stage 1: in staging, a refused message is now tried up to three more times. Production sends once, as before.

Checks, run in the repository:

- `python3 rehearse.py staging 3`: `delivered at try 4`.
- `python3 rehearse.py production 1`: `not delivered`, exit code 1.
- `python3 -m unittest`: 2 tests, OK.
