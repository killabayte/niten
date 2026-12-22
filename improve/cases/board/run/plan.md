# Open the history and name the status

Outcome: on a phone the driver opens the history of a delivery with the keyboard and still sees the status, and the status says what the delivery waits for.
Non-goals: the events, the reference and the copy button stay as they are.

Acceptance: in a browser window of 360x740, Tab from the start of the page reaches `History`, Enter opens the history, and the status stays visible.

## Stage 1: Open the history

Files: `index.html`, `board.js`, `board.css`, `tests/board.spec.js`.

- Add a `History` button after `Copy reference`. It shows and hides `#history` and reports its state with `aria-expanded`.
- Both buttons stay inside a window that is 360 px wide.
- Add the test `history opens with the keyboard at 360x740` for the acceptance above.

Check: run `npx playwright test`. Expect: all tests pass, the new one included.

## Stage 2: Name the status

File: `index.html`. The status reads `Waiting for two boxes` instead of `On hold`.

Check: `git diff index.html` shows the new text of the status.
