# Story 223: TRIVET amendment record and market artifacts (Session 89, P1)

**Status:** Ready for development (Session 89, 2026-12-12).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (docs; rides its own docs PR with the four market artifacts, merges first so the stories are on main for the dev wave).
**Assigned to:** **Quinn**, sole owner.
**Files touched:** `docs/design-decisions/021-trivet-run-entry-and-result-persistence-session89.md` (new), `docs/stories/221-trivet-run-entry-and-result-persistence-session89.md`, `docs/stories/222-trivet-proof-for-the-amended-contract-session89.md`, `docs/stories/223-trivet-amendment-record-session89.md` (this file), `flambeee-team/requirements-handoff.md` (overwrite, lives outside the repo, not committed). No code, no website bytes, no harness edits.
**Depends on:** `flambeee-team/design-handoff.md` Session 89 (Rook, binding, sections 1 through 12); `flambeee-team/session-plan.md` scope decision, contract amendments, stories-needed table, and test plan; Stories 221 and 222 (the behavior and proof this record covers).

## Context

Session 88 shipped TRIVET with two contract rows that jakebot has now ruled defective, plus a review label ("non-blocking") that the ruling explicitly overrides. The Session 89 design contract amends those rows with exact numbers and the section 12 parent amendment narrows one edge case further. Decision records in this repo exist so the next session does not relitigate a settled call (see decision 020, which records the Session 88 consult correction with file, commit, story, and release coordinates). This story writes that record for the two amendments: what the old rows said, what replaces them, why the numbers are what they are, what the proofs had to close and why a harness-only claim was not enough, and what the release carries. The four market artifacts (`docs/ember-candidates-session89.json`, `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`) ride the same docs PR, added by the parent; this story does not write them and does not depend on their contents beyond the session plan's read-across (none of the three picks tonight's work).

## Functional requirements

FR-1 (record scope, exact). `docs/design-decisions/021-trivet-run-entry-and-result-persistence-session89.md` is written in the same shape as decision 020 (date, session, status, stories, contract, Supersedes line, context, defect, evidence, decision rule, release rider, code impact, citations) and contains all of the following, each verifiable against the named source:

- The old Session 88 transition rows quoted verbatim: "END | press HOLD or Space or Enter, or tap Again | CARRY round 1, fresh run seed" and "TITLE | press HOLD (pointerdown) or Space keydown (no repeat) or tap Start | CARRY round 1", plus the old note "Zero-length hold (down and up within one frame) is a legal set-down at near-start phase" (contract section 2a quotes both; session plan section on contract amendments quotes the END row and the note).
- Amendment 1 with the ARM_MS row (default 150, min 80, max 250, single CONFIG location `website/games/trivet.html`) and the tap-versus-hold timing argument: a tap is under about 120 ms, a deliberate hold is over about 400 ms, the 200 ms probe must play, default 150 sits between with about 30 ms above a fast tap and about 50 ms below the probe, min 80 stays above single-frame jitter and click bounce, max 250 stays below the deliberate band.
- Amendment 2 with the persistence rules (per-round line through SETTLE, READY, and CARRY until replaced; slip line for the rest of the run; END history unchanged at five lines plus verdict) and the exact copy strings unchanged.
- The double-tap narrowing from design-handoff section 12: the guard window covers the whole entry gesture, a second tap inside ARM_MS of the run-opening press is ignored, edge case 8 of section 7 is superseded and must be read that way.
- The jakebot ruling quoted in the parts that bind: "Ruling: B. Quality day, patch release v0.72.1. No fifteenth game today." and "The Again-tap eating round 1 is not non-blocking whatever the review labeled it: a timing game whose replay button breaks the first round fails at the exact moment a player decides to stay."
- The four proof seams (second finger, pointercancel, tab freeze, Space repeat) and why a harness-only claim was not enough: all four behaviors were already implemented per the Session 88 contract but only proven by mirror or unit-level agreement, never against the real handlers; jakebot scope item 3 requires them proven live ("Harness agreement is not proof of the mechanism").
- The release rider: patch v0.72.1, cache 49 to 50, issues #237 and #238 close as dead in the release wave (`src/` retired in Session 57, both internal docs and tooling leftovers, no code), the seven stale PRs stay open per the standing decision.

FR-2 (story files, exact). Stories 221, 222, and this story 223 exist on the docs branch with the exact copy strings, the constant table with the ARM_MS row and every unchanged constant, the file lists (221: `website/games/trivet.html` plus `website/sw.js`; 222: the four harness files; 223: docs only), and the honest harness arithmetic (hub-truth 14 games / 18 slots / cache 50 / precache 27; site-smoke 21 pages, cache 50/50, precache 27/27; touch-parity 14 games / 28 probes / 32 checks unchanged; ergonomics 14 pages unchanged totals; share-line 85/85 and daily-loop five rows unchanged; mechanical pins 49 to 50 in `dev/trivet-proof.py`, `dev/hub-truth-proof.py`, `dev/tint-proof.py`, `dev/empty-hands-proof.py`).

FR-3 (handoff, exact). `flambeee-team/requirements-handoff.md` is overwritten with the story table (file, title, priority, owner), the per-dev build summary (Riven: `trivet.html` plus `sw.js`; Kai: four harness files), the acceptance summary, the one-PR/one-bump rider naming v0.72.1 and cache 50, the cut order from the session plan, the honest roster arithmetic, and open questions (there are none that need the CEO). The handoff lives outside the repo and is not committed.

FR-4 (TITLE lines item 6, exact). The two extra TITLE lines (`Five hot trays. One steady hand.` and `Hold the button or Space, let go over the center. Five trays, no saves.`) are accurate as shipped; expected outcome is recorded, no change. This story revisits them only after items 1 through 5 are green, and any copy change needs Palette approval. Today that means: no edit.

## Acceptance criteria (BDD)

1. Given the docs branch, when the decision record is read, then it quotes the old Session 88 rows and note verbatim and names the section 12 supersession of edge case 8.
2. Given the decision record, when the amendments are read, then ARM_MS appears with default 150, min 80, max 250, the CONFIG location, and the tap-versus-hold timing argument with the 200 ms probe.
3. Given the decision record, when the ruling section is read, then both jakebot quotes appear exactly as ruled.
4. Given the decision record, when the proof section is read, then all four seams appear with the reason a harness-only claim was not enough.
5. Given the decision record, when the rider is read, then v0.72.1, cache 50, and the #237/#238 dead-close appear with the `src/`-retired reason.
6. Given the docs PR, when its file list is read, then it holds exactly the three story files plus decision 021 (market artifacts parent-added), with zero website bytes and zero harness bytes.
7. Given the handoff, when it is read, then the story table, owner split, one-PR/one-bump rider, cut order, honest arithmetic, and the no-open-questions line are all present.
8. Given the TITLE lines, when the wave ends, then both read byte-identical to Session 88 with the outcome recorded and no change.

## Out of scope

OUT OF SCOPE: no code, no website bytes, no harness edits, no cache bump, no market-artifact authorship (parent-added), no TITLE copy change, no Palette-owned visual decision, no version tag, blog, Bluesky stage, deploy, issue close, cron change, or release chain by this story. This story merges on the docs PR only and never touches the code PR.

## Proof required in the dev record

PROOF: the docs branch holds exactly the three story files plus decision 021 (plus parent-added market artifacts) with zero website and zero `dev/` bytes; exactly one docs PR is open against main with the exact title and a docs-only body; the PR is not merged by this story; `git diff --stat` on the branch shows only the four Quinn-owned files.
