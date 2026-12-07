NO-GO

1. **Steps 5–7, committed candidate.** With a simulated final approval, Niten returned `complete` while the working tree differed from `HEAD`. A required fixture can pass review and disappear from the PR. [Promotion rule](../../../improve/README.md#L134)

   **Fix** “Commit pending candidate changes after the privacy check. Reuse `HEAD` when clean. Before final review and promotion, require `git status --porcelain --untracked-files=all` to succeed with empty output. Save the approved SHA. Verify the records commit has that parent and changes only the ledger and ideas.”

2. **Step 8, privacy.** I put a synthetic identifier after a NUL byte in a fixture. `grep` found it in the file bytes and returned 1 on Git’s `--binary` patch. [Privacy check](../../../improve/README.md#L160)

   **Fix** “Inspect each staged or outgoing binary addition or modification in a format that exposes its text and metadata, including intermediate revisions. Stop if any blob cannot be checked.”

3. **Steps 4 and 6, authorization.** A session can reach the consent prompt and end. The `unproven` exception then permits promotion without observing what withholding consent does. [Proof table](../../../improve/README.md#L113)

   **Fix** “Reserve `unproven` for non-gating steps. For a gate, verify the loaded candidate revision, exercise the changed decision, and require the observed behavior to match the prediction before merge.”

4. **Step 6, calibration.** Two simulated verdicts both returned `revise`. Only one identified the planted defect. The calibration rule counts that as agreement. [Calibration rule](../../../improve/README.md#L114)

   **Fix** “Run the candidate runner twice against `main`’s absolute skill path under fresh labels. Require agreement on both the decision and whether the full expectation matched. Record two consistent misses as a known miss and a split as inconclusive.”

5. **N4, sequencing.** Its second PR changes the reviewer prompt, which requires replay tooling. Neither preceding item builds the missing runner. [Order of work](../../../improve/IDEAS.md#L5)

   **Fix** “Merge the calibrated replay tooling before N4(a), then land N4(a) and N4(b) consecutively.”

6. **N5, source registrations.** Niten already saves registered paths as `sources` keys. Implementation symlinks store their resolved targets. [Source capture](../../../skills/niten/scripts/niten.py#L82)

   **Fix** “Compare current registrations and targets with the saved `sources` map at all four checkpoints. Check run-owned copies against their saved digests. External content changes remain advisory.”