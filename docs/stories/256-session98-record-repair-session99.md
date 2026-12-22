# Story 256: Close the Session 98 record gap (Session 99, P1)

**Status:** Ready (Session 99, 2026-12-22). Ops/docs. Runs after Story 255 in the same wave.
**Author:** Quinn, Business Analyst.
**Priority:** P1, ops/docs.
**Assigned to:** The 02:55 release wave (parent), after the Story 255 cut and deploy land. This wave is the one actor allowed to write `release-chain.md`.
**Base commit:** `origin/main` `0012752` at session start; the v0.76.0 facts come from the Story 255 wave itself.
**Design contract:** `flambeee-team/design-handoff.md`, Session 99 (Rook, binding, section 2 for this story).
**Session plan:** `flambeee-team/session-plan.md`, Session 99 (ruling A constraint 3d and 4, Story 256 scope).

## Summary

Close the Session 98 record gap in the 02:55 wave, in strict order: chain, then log, then memory. Add the missing v0.75.1 Gate 1 entry and the v0.76.0 entry to `release-chain.md`; append the missing Session 98 entry and the Session 99 entry to `SESSION-LOG.md`; create the 2026-12-21 and 2026-12-22 session memory notes. The record follows evidence and never precedes it. If the budget runs short, the cut and deploy stand and the unreached artifacts are named open items, never silently dropped.

## Scope / functional requirements

FR-1 (chain, first). Write `flambeee-team/release-chain.md` with two new entries in chronological order. First, the v0.75.1 Gate 1 entry, labelled plainly as recorded by the Session 99 release wave (Session 99 does not rewrite Session 98 as its own chain and does not backdate authorship): annotated tag `bdc1178` pointing at `0012752`, GitHub release published 2026-12-21T09:00:38Z, deployed with served heading v0.75.1, noon cron posted 2026-12-21T12:05:32Z, Vigil PASS after copy-only commit `0012752`, and the note that Gate 2 was not reached in Session 98 (PRs #383 and #384 left open with gates green). Second, the v0.76.0 entry with the Story 255 evidence: merge commits for #383 and #384, release commit hash, tag `v0.76.0`, release URL and publish timestamp copied from `gh release view` output, deploy and `--check` exits, live verification results, Vigil verdict, staged Bluesky grapheme count, and `release-gate.py` exit and output verbatim. Existing Session 96 history in the file is preserved, not deleted.

FR-2 (log, second). Append to `flambeee-team/SESSION-LOG.md` in this order: the Session 98 entry (Gate 1 shipped v0.75.1, Gate 2 not reached, PRs #383 and #384 left open with gates green), then the Session 99 entry (ruling A, one cut, merges, release commit, tag, deploy, Vigil, staging, gate exit, and any named open item). Append-only: no existing entry is edited. Session numbers strictly increase (97 on disk, then appended 98, then 99).

FR-3 (memory 2026-12-21, third). Create `flambeee-team/memory/flambeee-session-2026-12-21.md` recording Session 98: Gate 1 v0.75.1 shipped, Gate 2 unshipped, SLUICE code built and gated green in PRs #383 and #384. The filename date equals the session date in CST.

FR-4 (memory 2026-12-22, fourth). Create `flambeee-team/memory/flambeee-session-2026-12-22.md` recording Session 99: this cut, its evidence, and any open item carried. The filename date equals the session date in CST.

FR-5 (counts and order). Chain entries missing: 2 (v0.75.1, v0.76.0). Log entries missing: 2 (Session 98, Session 99). Memory notes missing: 2 files (2026-12-21, 2026-12-22). Record artifacts: 4 files total (1 chain, 1 log, 2 memory). Order invariant: chain v0.75.1 before v0.76.0; log Session 98 before Session 99; memory 2026-12-21 before 2026-12-22. Exactly one cut this session, so exactly one new release entry (v0.76.0). Timestamps use UTC ISO form with `Z` exactly as recorded by GitHub. The v0.76.0 timestamp is copied from the Story 255 `gh release view` output, never typed from memory. Exit codes carried into the record are numbers, not adjectives (deploy 0, `--check` 0, staging 0, `--check` 0, release-gate exit as run).

FR-6 (honest blocked record). If Story 255 blocked, this story records the blocked state honestly: chain and log entries describe the attempt and the exact failed check, memory notes record no ship, and nothing is written as if v0.76.0 shipped. If a fact cannot be verified from disk or GitHub, write the verifiable facts and mark the unverifiable one by name rather than guessing a value.

## BDD scenarios (functional, Quinn)

**Scenario 1: Chain carries both missing entries with history preserved.**
Given `flambeee-team/release-chain.md` on disk, When it is read after this story, Then it contains a v0.75.1 Gate 1 entry (tag at `0012752`, release 2026-12-21T09:00:38Z, deploy, noon post, Vigil PASS, labelled as recorded by Session 99) followed by a v0.76.0 entry with this wave's commit, tag, release, deploy, Vigil, staging, and gate evidence, and the prior Session 96 history is still present.

**Scenario 2: Log tail has Session 98 before Session 99, append-only.**
Given `flambeee-team/SESSION-LOG.md`, When its tail is read, Then the Session 98 entry (Gate 1 shipped v0.75.1, Gate 2 not reached, PRs #383 and #384 open with gates green) appears before the Session 99 entry, and no earlier entry was altered.

**Scenario 3: Both memory notes exist and match the chain.**
Given `flambeee-team/memory/`, When listed, Then `flambeee-session-2026-12-21.md` and `flambeee-session-2026-12-22.md` both exist, and their contents match the chain and log facts with no contradictory ship claim.

**Scenario 4: No false claims in the record.**
Given any artifact this story wrote, When read, Then no traffic numbers appear, no hardware claim appears, and Session 98 is nowhere stated to have shipped v0.76.0.

**Scenario 5: Truncated run names what is missing.**
Given a budget-truncated run, When the last landed artifact is read, Then the unreached artifacts are named there as open items. The state is `OPEN_ITEM_CARRIED`, reported, never silent.

**Scenario 6: Order is chronological.**
Given the four artifacts, When they are read in order, Then chain order is v0.75.1 then v0.76.0, log order is Session 98 then Session 99, and memory order is 2026-12-21 then 2026-12-22.

## Acceptance criteria (functional, Quinn)

- **AC256-F1.** `release-chain.md` contains the v0.75.1 Gate 1 entry first (with the Session 99 authorship label, tag `bdc1178` at `0012752`, release 2026-12-21T09:00:38Z, noon post 2026-12-21T12:05:32Z, Vigil PASS, Gate 2 not reached) and the v0.76.0 entry second (Story 255 commit, tag, release, deploy, Vigil, staging, gate evidence verbatim). Session 96 history preserved intact.
- **AC256-F2.** `SESSION-LOG.md` tail shows the Session 98 entry before the Session 99 entry, append-only, no earlier entry altered.
- **AC256-F3.** Both memory files exist with exact names `flambeee-session-2026-12-21.md` and `flambeee-session-2026-12-22.md`, contents consistent with chain and log.
- **AC256-F4.** Counts exact: 2 chain entries, 2 log entries, 2 memory files, 4 artifacts. Zero traffic numbers, zero hardware claims, zero "Session 98 shipped v0.76.0" statements in the four artifacts.
- **AC256-F5.** If truncated, the last landed artifact names the unreached artifacts as open items. `OPEN_ITEM_CARRIED` is reported with evidence.
- **AC256-F6.** Record written after cut and deploy only. No chain, log, or memory entry precedes its evidence. No backdated authorship on the v0.75.1 entry.

## Design acceptance criteria (Rook, observable BDD, contract section 2.5, kept separate)

These are Rook's design acceptance criteria for Story 256 from contract section 2.5. They stay separate from the functional criteria above. On conflict, the contract wins until amended in writing.

- **AC256-1.** Given `flambeee-team/release-chain.md` on disk, When it is read, Then it contains a v0.75.1 Gate 1 entry (tag at `0012752`, release 2026-12-21T09:00:38Z, deploy, noon post, Vigil PASS, labelled as recorded by Session 99) followed by a v0.76.0 entry with this wave's commit, tag, release, deploy, Vigil, staging, and gate evidence, and the prior Session 96 history is still present.
- **AC256-2.** Given `flambeee-team/SESSION-LOG.md`, When its tail is read, Then the Session 98 entry (Gate 1 shipped v0.75.1, Gate 2 not reached, PRs #383/#384 open with gates green) appears before the Session 99 entry, and no earlier entry was altered.
- **AC256-3.** Given `flambeee-team/memory/`, When listed, Then `flambeee-session-2026-12-21.md` and `flambeee-session-2026-12-22.md` both exist, are dated today or for their session dates as named, and their contents match the chain and log facts with no contradictory ship claim.
- **AC256-4.** Given any artifact this story wrote, When read, Then no traffic numbers appear, no hardware claim appears, and Session 98 is nowhere stated to have shipped v0.76.0.
- **AC256-5.** Given a budget-truncated run, When the last landed artifact is read, Then the unreached artifacts are named there as open items.

## Tuning constants (binding table, contract section 2.3)

| Name | Default | Single file location |
|---|---|---|
| Chain file | `flambeee-team/release-chain.md` | `flambeee-team/release-chain.md` |
| v0.75.1 tag fact | annotated `bdc1178` at `0012752` | Gate 1 record, copied into the chain entry |
| v0.75.1 release timestamp | `2026-12-21T09:00:38Z` | GitHub release record, copied into the chain entry |
| v0.75.1 noon post timestamp | `2026-12-21T12:05:32Z` | `posted-posts.log` last entry, copied into the chain entry |
| Log file | `flambeee-team/SESSION-LOG.md` | `flambeee-team/SESSION-LOG.md` |
| Memory 2026-12-21 file | `flambeee-team/memory/flambeee-session-2026-12-21.md` | `flambeee-team/memory/` |
| Memory 2026-12-22 file | `flambeee-team/memory/flambeee-session-2026-12-22.md` | `flambeee-team/memory/` |
| Record priority | cut, deploy, chain, log, memory | ruling A constraint 4 |
| Authorship label (v0.75.1 entry) | recorded by the Session 99 release wave | `release-chain.md` v0.75.1 entry head |

## Edge cases, failure modes, Plan B

- **F256-1. Chain overwrite destroys Session 96 history.** New entries are added with old content preserved as history. Deleting prior evidence is a defect. If the file is rewritten wholesale, the Session 96 content must survive intact inside it.
- **F256-2. Backdated authorship.** The v0.75.1 entry states it was recorded by Session 99 from the Gate 1 artifacts, with the Gate 1 facts themselves unchanged.
- **F256-3. Session 98 rewritten as shipped.** Session 98 shipped exactly one cut (v0.75.1, Gate 1). Any wording implying Session 98 shipped v0.76.0, or that Gate 2 ran, fails this story.
- **F256-4. Wrong order.** Log entries appended 99 before 98, or chain entries reversed, are fixed by rewriting only the appended region before claiming any state past `GAP_PRESENT`.
- **F256-5. Story 255 facts unavailable.** Record the blocked state honestly (FR-6). Never write as if v0.76.0 shipped.
- **F256-6. Tool-call budget runs short.** Truncate from the bottom in the priority order chain, then log, then memory (cut and deploy already landed under Story 255).

**Plan B:** (1) If time runs short mid-story, land chain first, then the two log entries, then the two memory notes, in that order, and name whatever remains. (2) If a fact cannot be verified, write the verifiable facts and mark the unverifiable one by name rather than guessing. Never cut: the authorship label on the v0.75.1 entry, the Gate 2 not-reached statement for Session 98, append-only log discipline, or the honest blocked-state record under F256-5.

**No balance simulation in this story.** This is a records story. No gameplay number, served byte, or player-facing behavior changes. The proof obligation is fidelity of the written record to verifiable facts.

## Dependencies and collision notes

Depends on Story 255 facts from the same wave (merge commits, release commit, tag, release, deploy, gate exit) and on Session 98 Gate 1 facts already on record. Runs after Story 255 only. Forbidden: writing chain, log, or memory before the cut and deploy land; editing Session 97 or earlier entries; claiming Session 98 shipped v0.76.0; backdating the v0.75.1 entry.

## Out of scope

No new release, no second chain entry beyond v0.76.0, no edit to Session 96 history, no rewrite of Session 97 or earlier log entries, no traffic numbers, no hardware claim, no code, website, docs, or harness changes.

## Files touched by this story (02:55 wave)

`flambeee-team/release-chain.md` (two entries appended, history preserved), `flambeee-team/SESSION-LOG.md` (two entries appended), `flambeee-team/memory/flambeee-session-2026-12-21.md` (new), `flambeee-team/memory/flambeee-session-2026-12-22.md` (new).

## Proof required in the wave record

Read-back of `release-chain.md` (1 full read, both entries in order, Session 96 history present, v0.75.1 facts byte-equal to the tuning table). Read-back of `SESSION-LOG.md` tail (1 read, Session 98 then Session 99, append-only). Memory listing plus read of both new notes (1 listing, 2 reads). Cross-check numbers (1 pass, counts 2/2/2, artifacts 4, timestamps copied not typed, gate exit equals the Story 255 run exit). Negative scan (1 read, zero traffic numbers, zero hardware claims, zero false ship statements). Failure of any row keeps the story in its current state with the defect named; the fix is a correction to the appended region only.
