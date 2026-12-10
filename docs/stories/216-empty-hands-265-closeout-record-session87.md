# Story 216: #265 close-out record (Session 87, P1 docs)

**Status:** Ready for development, Session 87, 2026-12-10.
**Author:** Quinn, Business Analyst.
**Priority:** P1 docs (ships in the same one-PR wave as 214 and 215; never bumps cache on its own).
**Assigned to:** **Quinn** (docs only, no code).
**Files touched:** `docs/design-decisions/019-empty-hands-closeout-session87.md` (new decision record), `flambeee-team/requirements-handoff.md` (this session handoff).
**Depends on:** `flambeee-team/design-handoff.md` (Session 87, Rook, binding); `flambeee-team/session-plan.md` (Session 87 scope and #265 item table); issue #265 (10 items plus the v0.55.0 partial-close comment).

## Context

Issue #265 has been open 19 days, the longest-carried open issue. Six of its ten items shipped on v0.55.0 and the partial close was recorded in a comment, but the issue was never closed. What remains is two instrument items, one decision, and the coin tap target carried in every release note since v0.63.0. This story writes the paper trail so the release wave can close the issue cleanly: one decision record plus the exact close-note text. No code, no tuning, no new copy beyond what the plan and the issue already say.

## Exact copy (frozen, do not paraphrase)

Item 2 disposition, verbatim rule: no telemetry exists, so no tuning action is possible or allowed; clearer onboarding copy is the only permitted response, never silent slack.

BUST titles, verbatim: `OUT OF COINS` at purse 0, `PURSE SHORT` otherwise. No third title.

Close note text (Quinn drafts, release wave posts after the merge and the green proof run):

> Closing #265 after the v0.71.0 merge and the green proof run. Shipped on v0.55.0: items 1 (BUST titles), 3 (dead turn variable), 4 (Ctrl+A modifier guard), 5 (deal-reset comment), 7 (loud skip flags), 8 (loud key/click fallback). Shipping today in v0.71.0: item 6 (accepts RangeError guard), item 9 (structural no-waiting check with rename-evasion fixture), item 10 (8 board page versus mirror cross check), plus the EMPTY HANDS coin tap target at 44 px with wrap geometry. Item 2 (L4 plus human findability) is decided, not fixed: no telemetry exists, so no tuning action; clearer onboarding copy is the only permitted response, never silent slack.

## Functional requirements

FR-1 (decision record, exact). Write `docs/design-decisions/019-empty-hands-closeout-session87.md` with three sections: (a) item 2 disposition per the exact-copy rule above; (b) the coin-geometry decision with the binding arithmetic 12*44 + 11*2 = 528 + 22 = 550 px against 343 px, 7*44 + 6*2 = 308 + 12 = 320 px with 23 px spare at 343 px, 6*44 + 5*2 = 264 + 10 = 274 px with 14 px spare at 288 px, wrap as primary, paged ends as fallback only; (c) the issue close-note text quoted above. No invented strings, no invented numbers.

FR-2 (item ledger, exact). Of the 10 issue items: shipped on v0.55.0 are items 1, 3, 4, 5, 7, 8. Shipping today are items 6, 9, 10 plus the coin geometry. Item 2 is decided, not fixed. This ledger appears both in decision 019 and in the close note. Counts must match: 6 plus 3 plus 1 decision equals 10, plus the carried coin target named alongside item 10.

FR-3 (close gating, exact). The issue closes only after the merge and the green proof run, in the release wave, not in this PR. This docs PR opens the record; it does not close #265. The close note is posted and the issue closed only after: the single wave PR is merged, `dev/empty-hands-proof.py` exits 0 on merged main, `dev/site-smoke.py --local` exits 0 with 20 pages and cache 48, `dev/hub-truth-proof.py` exits 0 with cache 48, and the grep gate on 47 returns nothing.

FR-4 (handoff, exact). Write `flambeee-team/requirements-handoff.md` with the story table (story, priority, owner, files), the per-dev build summary, the acceptance summary, the one-PR/one-bump release hygiene rider naming v0.71.0 and the grep gate for 47, the cut order (214, then 215a, then 215c, then 215b), and an explicit statement that there are no open questions needing the CEO.

FR-5 (scope guard, exact). Docs only. No file under `website/` or `dev/` is touched by this story except by reading. No code change, no cache bump, no version cut. One PR carries stories 214, 215, and 216 plus decision 019 with one shared bump 47 to 48.

## Acceptance criteria (BDD)

```gherkin
Given the Session 87 docs PR, when its file list is read, then it contains exactly the three story files 214, 215, 216 plus decision 019 and the requirements handoff, and no file under website/ or dev/.
Given decision 019, when read, then item 2 states no telemetry exists so no tuning action, with clearer onboarding copy as the only permitted response and never silent slack.
Given decision 019, when read, then the coin geometry section carries 550 px against 343 px, 320 px with 23 px spare, and 274 px with 14 px spare, with wrap as primary and paged ends as fallback only.
Given the close note text, when read, then it lists items 1, 3, 4, 5, 7, 8 as shipped on v0.55.0 and items 6, 9, 10 plus the coin geometry as shipping today, and states item 2 as decided, not fixed.
Given this PR, when merged, then issue #265 is still open, and it closes only after the merge and the green proof run in the release wave.
```

## Files in scope

`docs/design-decisions/019-empty-hands-closeout-session87.md` (new), `docs/stories/214-empty-hands-coin-tap-target-session87.md`, `docs/stories/215-empty-hands-instrument-closeout-session87.md`, `docs/stories/216-empty-hands-265-closeout-record-session87.md`, `flambeee-team/requirements-handoff.md` (team dir path, not the stale openclaw path).

## Out of scope

No code change. No `website/` or `dev/` writes. No cache bump by this story alone. No #265 close by this PR. No new game, no hub change, no other issue. No version tag, blog, roadmap, What's New, post, deploy, or release chain (the release wave owns v0.71.0).

## Proof required in the dev record

PROOF: the three story files exist and are non-empty; decision 019 exists and carries the item 2 rule, the three arithmetic lines, and the close-note text; `requirements-handoff.md` exists with the story table, owner split, acceptance summary, v0.71.0 rider, cut order, and the no-open-questions statement; the docs branch is pushed and exactly one docs PR is open, clean, and mergeable.
