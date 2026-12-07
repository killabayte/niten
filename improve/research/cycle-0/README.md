# Cycle 0: expert review, 2026-12-06

Two independent experts reviewed Niten at commit c8ef9f8: Fable 5.2 and Astra 6.2, both at maximum effort. In round 1 each proposed improvements and a design for the improvement cycle, without seeing the other's report. The lead architect merged the two into `IDEAS.md` (N1 to N10) and this folder, using the cycle that Shogun had settled on (Shogun 41187ea, `improve/README.md`). Rounds 2 and 3 checked the merged result and reported blocking findings only.

| Round | Brief | Fable | Astra |
| --- | --- | --- | --- |
| 1: independent review and cycle design | [BRIEF-R1.md](BRIEF-R1.md) | [r1-fable.md](r1-fable.md): 10 improvements, folder `improve/` | [r1-astra.md](r1-astra.md): 9 improvements, folder `improve/` |
| 2: check of the merged folder | [BRIEF-R2.md](BRIEF-R2.md) | [r2-fable.md](r2-fable.md): GO with changes, 6 findings | [r2-astra.md](r2-astra.md): NO-GO, 6 findings |
| 3: closure check | [BRIEF-R3.md](BRIEF-R3.md) | not run | [r3-astra.md](r3-astra.md): NO-GO, 6 new findings |

All findings of rounds 2 and 3 were applied. The fixes for round 3 were not checked again by an expert: as with Shogun, each round found narrower cases than the one before, so the review stopped there. The privacy check of step 8 was tested in bash and zsh against disposable repositories: text added in one commit and removed in the next, a leaked commit message, a binary file, an empty and a missing list, and a missing `origin/main`.

Line numbers in rounds 2 and 3 refer to drafts of this folder before they were committed. Local paths were replaced with repository paths, and one sentence about the machine the review ran on was removed from `r1-fable.md` and from the quote of it in `r2-fable.md`; nothing else was changed.
