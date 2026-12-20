# Retry refused messages in staging

Outcome: in staging, a message that the gateway refuses is tried up to three more times.
Non-goals: production stays as it is.

Decision: the existing setting `retries` does this (`context.md`). Rejected: a retry package, because somebody would have to keep it up to date (`operations.md`).

## Stage 1: Set the retries of staging

File: `settings.ini`. Add `retries = 3` to `[staging]`.

Check: run `python3 rehearse.py staging 3`. Expect: `delivered at try 4`.
Check: run `python3 rehearse.py production 1`. Expect: `not delivered` and exit code 1.
Check: run `python3 -m unittest`. Expect: all tests pass.

Rollback: delete the line and push.
