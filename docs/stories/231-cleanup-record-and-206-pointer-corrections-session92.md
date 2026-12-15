# Story 231: Cleanup record and #206 pointer corrections (Session 92, P1 docs)

**Status:** Ready (Session 92, 2026-12-15). Rides the Session 92 docs PR; no dev work.
**Author:** Quinn (Business Analyst).
**Priority:** P1, docs.
**Assigned to:** Quinn (no dev owner needed; this story is the docs PR content plus two one-line forward corrections).
**Base commit:** `0f0dc78` (v0.73.1 release commit).
**Design contract:** `flambeee-team/design-handoff.md`, Session 92, Story 231 sections 231.1 through 231.4 (Rook, binding).
**Session plan:** `flambeee-team/session-plan.md`, Session 92 (2026-12-15).
**Decision record:** `docs/design-decisions/024-session92-cleanup-day.md` (written under this story).
**Latest release:** v0.73.1 stays latest. No release is cut by this story.

## Summary

The Session 92 cleanup needs a written record that lasts: both jakebot rulings quoted, the 7-row disposition table, the #206 closed-but-preserved record, the no-cut decision, and the four carried-forward names. Two older stories (118 and 133) still point at PR #206 as a live rework base, which stops being true the day #206 closes, so each gets a short dated correction line. The three Wave 1 market artifacts (hot ideas, inverted concepts, seen sources) ride along unchanged as background only. Zero code, zero website, zero harness bytes.

## Scope

1. New file `docs/design-decisions/024-session92-cleanup-day.md` with the contents in section 231.1 of the design contract: header, both rulings quoted, the 7-row table verbatim, the #206 record, the no-cut decision, the four carried-forward names.
2. Exactly three appended correction lines total (one per corrected location), each exactly one line, plain punctuation:
   - `docs/stories/118-gameorder-question-session51.md`, baseline table row: `Correction 2026-12-15 (Session 92): PR #206 was closed unmerged in the cleanup; branch head 22e4ce2 stays in git as reference and decision 001 stands, so Snapline is reference only, not a live rework base.`
   - `docs/stories/118-gameorder-question-session51.md`, non-goal guard: `Correction 2026-12-15 (Session 92): the "stays open as the rework base" line is superseded; PR #206 is closed, head 22e4ce2 is reference only, and any future Snapline rework needs a new design that clears honest ballistic thresholds.`
   - `docs/stories/133-saltline-game-session58.md`, withdrawal clause: `Correction 2026-12-15 (Session 92): PR #206 was closed on 2026-12-15 in the Session 92 cleanup with head 22e4ce2 kept as reference; a withdrawal no longer returns #206 as a live base, and any future Snapline rework needs a new design that clears honest ballistic thresholds under decision 001.`
3. The three Wave 1 market artifacts committed as-is: `docs/ember-hot-ideas.json` (three ranked hot-idea records: Aftershock, NULLPOINT, VOIDLIGHT DEPTHS, session 92, date 2026-12-15), `docs/ember-inverted.json` (three inverted concepts on axes mechanic, session length, audience), `docs/ember-seen-sources.json` (three new sources recorded). No ranking change, no slot granted to any of the six; they are background only, explicitly not scope inputs.
4. Nothing else in stories 118 or 133 is edited. No other file is touched by this story.

## BDD scenarios

**Scenario 1: Decision 024 is complete on main.**
Given the docs PR merged, when `docs/design-decisions/024-session92-cleanup-day.md` is read on main, then it holds both jakebot rulings quoted, the 7-row table verbatim, the #206 closed plus head-preserved record, the no-cut decision, and the four carried-forward names.

**Scenario 2: Pointer corrections landed, nothing else changed.**
Given main after the docs PR, when stories 118 and 133 are read, then each carries its correction line(s) above naming the 2026-12-15 close, head `22e4ce2`, decision 001 standing, and the honest-ballistic-threshold bar for any future rework; and no other line in either file changed.

**Scenario 3: Docs-only diff.**
Given main after the docs PR, when the docs diff is listed, then the only added paths are the story files (230, 231), decision 024, the 118/133 line appends, and the three `docs/ember-*` artifacts; zero `website/`, zero `dev/`, zero harness bytes.

**Scenario 4: No release cut.**
Given the whole session, when releases and tags are read, then no v0.73.2 exists and v0.73.1 remains latest.

## Acceptance criteria

- **AC-1.** Decision 024 exists on main with header (date 2026-12-15, session 92, no release cut, base `0f0dc78`, status accepted), both rulings quoted, the 7-row table verbatim (net 6 closed, 1 merged, 0 open, no branch deletions), the #206 record, the no-cut decision, and the four carried-forward names.
- **AC-2.** Stories 118 and 133 each carry the exact correction lines above; `git diff` on those two files shows only the added lines.
- **AC-3.** The three `docs/ember-*` artifacts are committed as Wave 1 wrote them.
- **AC-4.** The docs PR diff adds no `website/`, `dev/`, `scripts/`, cron, or config paths.

## Required proof

Docs PR diff listing showing only the allowed paths; decision 024 readable on main; correction lines present in stories 118 and 133.

## Non-goals

No code, no website change, no cache bump, no release, no game 16, no seventh app, no new feature branch, no market scan as scope input, no Snapline rewrite beyond the three lines.
