# Story 207: Typewreck GOTW revisit (Session 84, P2)

**Status:** Ready for development (Session 84, 2026-12-07).
**Author:** Quinn, Business Analyst.
**Priority:** P2 (docs rider on the docs PR; no dev work, no code change).
**Assigned to:** **Quinn**, sole owner.
**Files touched:** `docs/design-decisions/017-typewreck-gotw-revisit-session84.md` (new, one page). No other files. No code, no hub, no rotation, no cache change.
**Depends on:** Decision 002 (`docs/design-decisions/002-gotw-rotation-ruling-session54.md`); `flambeee-team/design-handoff.md` Story 207 contract (Session 84, Rook); `flambeee-team/session-plan.md` Wave 1 evidence and the Session 84 jakebot rider.

## Context

Decision 002 (Session 54, Story 125) kept Typewreck out of the GOTW rotation and set a revisit date of 2026-12-07, which is today. Admission needs 3 or more external signals or 20 or more local plays. This story writes the one-page revisit record. The verdict is to stay out: zero external GitHub items since 2026-10-02, measured this morning against live signal channels that demonstrably return the team's own recent activity, so the zero is measured, not assumed.

## Functional requirements

FR-1 (record). New file `docs/design-decisions/017-typewreck-gotw-revisit-session84.md`, one page. It cites: decision 002 with its 2026-12-07 revisit date; the evidence (zero external GitHub items since 2026-10-02; GitHub issue/comment stream returns the team's own recent activity through 2026-11-27; the Bluesky helper returns the known mention, reply, and DM threads, so both channels are verified live, not silent-broken); the ruling (Typewreck stays out of `GAME_ORDER`; no code change); the revisit condition (only on 3 or more external signals or 20 or more local plays, per decision 002); the Session 84 jakebot rider (option A, TINT lead, Typewreck one-line record on the side); and the session plan.

FR-2 (no code). This story changes no game file, no hub file, no rotation constant, no cache value, no harness. Any code diff in this story fails review.

FR-3 (PR placement). This record rides the docs PR with Stories 203-206. It is the only non-story file in the PR (the parent adds the three Ember JSON artifacts separately).

## Acceptance criteria (BDD)

1. Given the decision record, when it is read, then it cites the measured-zero evidence, the live-channel verification, and the Session 84 jakebot rider.
2. Given the decision record, when it is read, then the ruling is Typewreck stays out of `GAME_ORDER` with no code change and revisit only on 3 or more external signals or 20 or more local plays.
3. Given the landed docs branch, when the PR file list is inspected, then the only non-story file is the 017 record (plus the parent's three Ember JSON artifacts).

## Design acceptance criteria (from Rook's contract, Story 207)

- Scenario: Record read. Given the decision record, when it is read, then it cites the measured-zero evidence, the live-channel verification, and the jakebot Session 84 rider, and it changes no game file, no hub file, and no rotation constant.

## Out of scope

OUT OF SCOPE: no code, no `GAME_ORDER` edit, no hub edit, no harness change, no new signal threshold (decision 002 thresholds stand), no other decision record, no version tag, blog, Bluesky stage, deploy, or release chain by this story.

## Proof required in the dev record

PROOF: none from a harness. Review checks the record cites decision 002, the measured zero with both live channels named, the jakebot rider, and the unchanged rotation; and that `git diff --stat` for this story shows exactly the one new record file.
