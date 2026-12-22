# Story 257: Release readiness re-verification, read-only (Session 99, P0b)

**Status:** Ready (Session 99, 2026-12-22). Read-only verification. Builds nothing new.
**Author:** Quinn, Business Analyst.
**Priority:** P0b, read-only verification.
**Assigned to:** The 01:55 dev/QA wave. Read-only against the repo and GitHub: it opens no PR, edits no code or harness, touches no pin, and writes only its readiness note to `dev-results.md` and `qa-results.md`.
**Base commit:** `origin/main` `0012752` ancestry. The Story 258 docs PR merge (docs-only) is the one expected main movement since 01:10 CST.
**Design contract:** `flambeee-team/design-handoff.md`, Session 99 (Rook, binding, section 3 for this story).
**Session plan:** `flambeee-team/session-plan.md`, Session 99 (ruling A constraint 2, Story 257 scope).

## Summary

At 01:55 CST, re-verify read-only that the artifacts Session 98 gated are still the artifacts on offer: PRs #383 and #384 still OPEN, MERGEABLE, and CLEAN against main with heads unchanged, peer reviews APPROVE present, `design-review.md` APPROVED and `qa-results.md` GO still valid on disk. Write a dated readiness confirmation with expected versus observed values and exactly one verdict, READY or NOT_READY. No code, no harness edits, no new PR, no docs or ops creep. NOT_READY with evidence is a completed outcome of this story, not a failed run of it.

## Scope / functional requirements

FR-1 (PR #383 identity). Read PR #383 once (`gh pr view 383`, `gh pr checks`). Pass iff state is OPEN, mergeable is true, mergeStateStatus is CLEAN, headRefOid equals `80049ba260d2a13b7eb02555e68214d41fdebbd2` exactly (40 hex characters), base is `main`, Kai's APPROVE review is present, and checking shows 0 failing checks (the repo has no CI workflows, so 0 checks with no failures is expected and stated as such; absence of checks is not a failure).

FR-2 (PR #384 identity). Same checks for PR #384 with head `a9c2055af61a161358d9781915220f5598daeafb` exactly and Riven's APPROVE present. Heads come from `gh pr view` JSON only. The stale PR body header (erratum 4 in decision 031) is never read as evidence.

FR-3 (gate files on disk). Read `flambeee-team/design-review.md` and `flambeee-team/qa-results.md`. Pass iff both exist, `design-review.md` carries VERDICT: APPROVED with 0 blocking findings, and `qa-results.md` carries VERDICT: GO with 0 blocking defects. QA GO is re-confirmed by identity (same heads, same files), not re-run. Gate files are read, never regenerated.

FR-4 (main movement). Read `origin/main` ancestry since `0012752` once. Pass iff movement is none or docs-only (the Story 258 docs merge). Any other movement widens the merge surface beyond what Session 98 gated and is NOT_READY naming the movement.

FR-5 (readiness note). Write a short note dated 2026-12-22 at 01:55 CST to `flambeee-team/dev-results.md` and/or `flambeee-team/qa-results.md` (append or replace with the short readiness note) naming every check, its expected value, its observed value, and exactly one verdict: READY or NOT_READY. READY requires 2/2 PRs, 2/2 approves, and 2/2 gates in one pass. Any failed check transitions to NOT_READY with the exact failed check, expected value, and observed value, and the steps stop there (no partial READY).

FR-6 (formulas and counts). PR_COUNT = 2 exactly (open issues 0). HEAD_MATCH_383 and HEAD_MATCH_384 are exact string equalities. MERGEABLE = (state OPEN) AND (mergeable true) AND (mergeStateStatus CLEAN). CI_CHECKS = 0 expected, failures 0 required. APPROVES_PRESENT = 2 of 2. GATES_ON_DISK = 2 of 2, blocking findings 0 each. VERDICT = READY iff (2/2 PRs) AND (2/2 approves) AND (2/2 gates), else NOT_READY. RUNS = 1 verification pass (2 PR reads plus checks reads plus 2 file reads). `gh pr view` exit 0 per PR; a non-zero read is recorded as a failed check, never retried into a pass within this story.

FR-7 (forbidden transitions). No merge (02:55 only). No code, harness, website, docs, or pin edit. No READY claimed on a moved head or a missing review. No second verification pass used to shop for a green result. No harness executes in this story. No balance simulation re-runs.

## BDD scenarios (functional, Quinn)

**Scenario 1: PR #383 is unchanged and mergeable.**
Given PR #383 at 01:55, When `gh pr view 383` is read, Then it shows OPEN, mergeable true, CLEAN, head `80049ba260d2a13b7eb02555e68214d41fdebbd2`, base `main`, and Kai's APPROVE review present, with 0 failing checks.

**Scenario 2: PR #384 is unchanged and mergeable.**
Given PR #384 at 01:55, When `gh pr view 384` is read, Then it shows OPEN, mergeable true, CLEAN, head `a9c2055af61a161358d9781915220f5598daeafb`, base `main`, and Riven's APPROVE review present, with 0 failing checks. The PR body header is not used as evidence.

**Scenario 3: Session 98 gates are still valid on disk.**
Given the gate files on disk, When they are read, Then `design-review.md` shows VERDICT: APPROVED with 0 blocking findings and `qa-results.md` shows VERDICT: GO with 0 blocking defects.

**Scenario 4: Main moved only by docs, if at all.**
Given `origin/main` ancestry since `0012752`, When it is read, Then movement is none or docs-only (the Story 258 docs merge). Any other movement is NOT_READY naming the movement.

**Scenario 5: Note carries one honest verdict.**
Given the readiness note, When read in `dev-results.md` and/or `qa-results.md`, Then it is dated 2026-12-22, lists each check with expected and observed values, and ends in exactly one verdict: READY or NOT_READY.

**Scenario 6: Wave footprint is read-only.**
Given the 01:55 wave's footprint, When the repo state is read after the wave, Then no new PR exists, no code, harness, website, or docs file changed, and main gained at most the Story 258 docs merge.

**Scenario 7: Moved head means NOT_READY, not a re-run.**
Given a head that moved overnight, When the identity check runs, Then the verdict is NOT_READY naming the moved head. This wave does not re-run QA or bless the new bytes.

## Acceptance criteria (functional, Quinn)

- **AC257-F1.** PR #383 verified in one pass: OPEN, mergeable, CLEAN, head exact, base `main`, Kai APPROVE present, 0 failing checks recorded as observed.
- **AC257-F2.** PR #384 verified in one pass: OPEN, mergeable, CLEAN, head exact, base `main`, Riven APPROVE present, 0 failing checks. Evidence from `gh pr view` JSON, never the PR body.
- **AC257-F3.** `design-review.md` APPROVED with 0 blocking and `qa-results.md` GO with 0 blocking defects confirmed on disk by read, not regenerated.
- **AC257-F4.** Main movement since `0012752` is none or docs-only. Any other movement is NOT_READY with the movement named.
- **AC257-F5.** Readiness note dated 2026-12-22, every check listed with expected and observed values, exactly one verdict (READY or NOT_READY), written to `dev-results.md` and/or `qa-results.md` and read back clean.
- **AC257-F6.** Footprint: new PRs 0, code/harness/website/docs edits 0, merges 0, harness runs 0. Only the readiness note was written.
- **AC257-F7.** Truncated pass writes NOT_READY naming the unchecked items. Incomplete verification is never presented as READY.

## Design acceptance criteria (Rook, observable BDD, contract section 3.5, kept separate)

These are Rook's design acceptance criteria for Story 257 from contract section 3.5. They stay separate from the functional criteria above. On conflict, the contract wins until amended in writing.

- **AC257-1.** Given PR #383 at 01:55, When `gh pr view 383` is read, Then it shows OPEN, mergeable true, CLEAN, head `80049ba260d2a13b7eb02555e68214d41fdebbd2`, base `main`, and Kai's APPROVE review present.
- **AC257-2.** Given PR #384 at 01:55, When `gh pr view 384` is read, Then it shows OPEN, mergeable true, CLEAN, head `a9c2055af61a161358d9781915220f5598daeafb`, base `main`, and Riven's APPROVE review present.
- **AC257-3.** Given the gate files on disk, When they are read, Then `design-review.md` shows VERDICT: APPROVED with 0 blocking findings and `qa-results.md` shows VERDICT: GO with 0 blocking defects.
- **AC257-4.** Given the readiness note, When read in `dev-results.md` and/or `qa-results.md`, Then it is dated 2026-12-22, lists each check with expected and observed values, and ends in exactly one verdict: READY or NOT_READY.
- **AC257-5.** Given the 01:55 wave's footprint, When the repo state is read after the wave, Then no new PR exists, no code, harness, website, or docs file changed, and main gained at most the Story 258 docs merge.

## Tuning constants (binding table, contract section 3.3)

| Name | Default (expected) | Single file location |
|---|---|---|
| PR #383 head | `80049ba260d2a13b7eb02555e68214d41fdebbd2` | GitHub PR #383 `headRefOid` |
| PR #384 head | `a9c2055af61a161358d9781915220f5598daeafb` | GitHub PR #384 `headRefOid` |
| PR base | `main` at `0012752` ancestry (docs merge allowed) | GitHub PR `baseRefName` |
| Base commit | `0012752` | `origin/main` (git) |
| Design verdict string | `VERDICT: APPROVED`, blocking 0 | `flambeee-team/design-review.md` |
| QA verdict string | `VERDICT: GO`, blocking defects 0 | `flambeee-team/qa-results.md` |
| Peer reviews | Kai APPROVE on #383; Riven APPROVE on #384 | GitHub PR review comments |
| CI checks | 0 checks, 0 failures | `gh pr checks` (no workflows in repo) |
| Readiness note location | short note dated 2026-12-22 | `flambeee-team/dev-results.md` and/or `flambeee-team/qa-results.md` |
| Verification pass count | 1 pass at 01:55 CST | this story, FR-5 |

## Edge cases, failure modes, Plan B

- **F257-1. Head moved overnight.** Result NOT_READY naming the moved head. This wave does not re-run QA or bless the new bytes. 02:55 does not merge it on Session 98 evidence.
- **F257-2. PR no longer mergeable or no longer CLEAN.** NOT_READY with the mergeability fields quoted. No conflict resolution, no rebase, no pin fix in this wave.
- **F257-3. PR closed or merged by someone else.** NOT_READY unless the merge is exactly the Story 255 merge already landed on `origin/main` with both heads as ancestors (impossible at 01:55, stated so the check is mechanical). Open PRs expected: 2.
- **F257-4. Main moved by more than the docs PR.** NOT_READY naming the movement. Merge conflicts then belong to Story 255 F255-1, not to guesses here.
- **F257-5. Review or gate file missing or altered.** NOT_READY naming the missing item. Gate files are read, never regenerated.
- **F257-6. Stale PR body read as evidence.** The #384 body header names the wrong head (erratum 4). If a checker quotes the body instead of `headRefOid`, the check is invalid and re-done from JSON within the same single pass.
- **F257-7. Tool-call budget runs short.** Priority order: PR #383 identity, PR #384 identity, gate files, note last. A truncated pass writes NOT_READY naming the unchecked items.

**Plan B:** Any failure lands in NOT_READY with the failed check, the expected value, and the observed value written in the readiness note, and the wave stops. NOT_READY is a successful outcome of this story. Remediation belongs to owning waves in a later session; this wave opens nothing and fixes nothing. Never cut: the exact head comparison, both peer-review checks, both gate-file reads, or the dated note.

**No balance simulation and no harness re-runs in this story.** This is an identity re-verification. Session 98 simulation evidence (sluice-proof 17/17 including balance gates 22/22 over seeds 1..2000; red anchor exit 2 with exactly 7 findings; roster harnesses green at cache 57; Scout probe 36/36) remains the balance and correctness proof. Re-running it here would duplicate Session 98 evidence or silently bless moved bytes under an old verdict.

## Dependencies and collision notes

Consumed by the 02:55 wave (Story 255). Depends on the Story 258 docs PR being merged by the parent before 01:55 (docs-only main movement is expected and allowed). This story writes only its readiness note. It never merges, tags, releases, deploys, stages, or writes the release chain.

## Out of scope

No code, no harness edits, no website or docs edits, no new PR, no merge, no QA re-run, no balance re-run, no pin fix, no conflict resolution, no record-repair work (Story 256 belongs to 02:55), no distribution action, no traffic interpretation, no hardware claim.

## Files touched by this story (01:55 wave)

Write only: `flambeee-team/dev-results.md` and/or `flambeee-team/qa-results.md` (short readiness note, dated 2026-12-22). Read only: GitHub PR state for #383 and #384, `gh pr checks`, `flambeee-team/design-review.md`, `flambeee-team/qa-results.md`, `origin/main` ancestry.

## Proof required in the wave record

PR #383 read (1 pass: OPEN plus mergeable plus CLEAN plus head exact plus APPROVE present plus 0 failing checks). PR #384 read (1 pass, same thresholds). Gate-file reads (1 pass each: APPROVED with 0 blocking; GO with 0 blocking defects). Main-movement read (1 pass: docs-only or none). Readiness note write and read-back (1 write, 1 read: dated, all checks with observed values, single verdict). Pass for the story as a whole: READY requires 2/2 PRs, 2/2 approves, and 2/2 gates in one pass. Anything else is NOT_READY with named failures, and NOT_READY with evidence is a completed story, not a failed one.
