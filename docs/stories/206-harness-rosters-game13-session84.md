# Story 206: Standing harness rosters, game 13 (Session 84, P1)

**Status:** Ready for development (Session 84, 2026-12-07).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (mandatory before the tag; a 13th card against a 12-game proof is a hard FAIL, not a warning).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** `dev/hub-truth-proof.py`, `dev/site-smoke.py`, `dev/touch-parity-proof.py`, `dev/ergonomics-proof.py` only; zero website bytes (`git diff --stat` on `website/` must be empty when this story lands). No other files.
**Depends on:** Stories 203 and 204 (rosters go green on the integration tree that carries the game and the card); `flambeee-team/design-handoff.md` Story 206 contract (Session 84, Rook); `flambeee-team/session-plan.md` roster table and cut order. Same PR as 205 or a sibling PR; the release wave merges both before the tag either way.

## Context

Every harness that hardcodes a game count must move for game 13, or the new card fails the old proof. That failure is the point of the roster: a 13th card against a 12-game proof is a hard FAIL, not a warning, and green runs are required on the integration tree for this story to pass. Two harnesses stay frozen on purpose: the share-line proof stays four games and 85 checks (TINT is covered by `dev/tint-proof.py`), and the daily-loop proof stays four rows (TINT joins no Play today block this release).

## Functional requirements

FR-1 (`dev/hub-truth-proof.py`, exact). `GAMES_EXPECTED` 12 to 13. `BASE_GAMES`: 12 tuples ending TRACE becomes 13 with the exact TINT tuple appended after TRACE. `OFFLINE_SLOTS_EXPECTED` 16 to 17. `OFFLINE_LOAD_SLOTS` 15 to 16. `ONLINE_IMAGES_WITH_SRC` 15 to 16. `CACHE_VERSION_EXPECTED` 40 (stale on current main; the harness was left behind by v0.65.0 through v0.68.0, and this is the pre-existing red, not a TINT regression) to 46. `PRECACHE_EXPECTED` 25 to 26. Red anchor `3f18607` still exits 2 with the same four named findings. Any remaining 12, 16, 15, 40, or 25 game-count literal fails review.

FR-2 (`dev/site-smoke.py`, exact). `GAME_PAGES` gains `games/tint.html` (19 pages to 20). `GAME_DOM` gains `games/tint.html: ("#screen", "buttons")`. Page count 19 to 20 in every count literal and summary string.

FR-3 (`dev/touch-parity-proof.py`, exact). `GAME_FILE` gains `tint: website/games/tint.html` (12 games to 13). `GAME_ORDER` gains tint between simon and trace. New TINT probe at 375x667 and 320x568: start, show, then CDP touch drags on `#sliderR`, `#sliderG`, `#sliderB`, asserting each value changes and the preview swatch changes, with zero overflow. Matrix 12 to 13 games and 24 to 26 touch probes; every summary string updated.

FR-4 (`dev/ergonomics-proof.py`, exact). `GAME_FILE` and `GAME_ORDER` gain tint (12 to 13). Overflow scan 12 to 13 pages. No declared chrome tap for TINT: it carries no sub-44 chrome control, so the chrome set is unchanged.

FR-5 (frozen, exact). `dev/share-line-proof.py` stays four games and 85 checks; only `docs/share-line-pattern.md` is forward-corrected (Story 204). `dev/daily-loop-proof.py` stays four rows and 11 checks. Any count change to either fails review.

FR-6 (green runs). Green runs are required on the integration tree for this story to pass: hub-truth 13 games green with its red anchor still exiting 2; site-smoke 20 pages green; touch parity 13 games and 26 touch probes green; ergonomics 13 pages green with 0 failed; share-line 85/85 unchanged; daily-loop 11/11 unchanged. If a harness cannot go green on the integration tree, this story fails and the release does not cut. No Plan B skips a roster update.

## Acceptance criteria (BDD)

1. Given the merged tree, when `dev/hub-truth-proof.py` runs, then it reports 13 games green and `--red-anchor 3f18607` still exits 2 with the same four findings.
2. Given the merged tree, when `dev/site-smoke.py` runs, then it reports 20 pages green including `games/tint.html` with its `("#screen", "buttons")` DOM entry.
3. Given the merged tree, when `dev/touch-parity-proof.py` runs, then it reports 13 games and 26 touch probes green including the TINT slider-drag probes at 375x667 and 320x568.
4. Given the merged tree, when `dev/ergonomics-proof.py` runs, then it reports 13 pages green with 0 failed and no declared chrome tap for TINT.
5. Given the merged tree, when `dev/share-line-proof.py` and `dev/daily-loop-proof.py` run, then they report 85/85 and 11/11 unchanged.
6. Given a tree with the 13th card but the old 12-game constants, when any updated harness runs, then it FAILs (hard FAIL, not a warning).
7. Given the landed tree, when `git diff --stat` on `website/` is measured for this story, then it is empty.

## Design acceptance criteria (from Rook's contract, Story 206)

- Scenario: Green matrix. Given the merged tree, when each updated harness runs, then hub-truth reports 13 games green with red anchor exit 2, site-smoke reports 20 pages, touch parity reports 13 games and 26 probes, and ergonomics reports 13 pages with 0 failed, while share-line stays 85/85 and daily-loop stays 11/11 unchanged.

## Out of scope

OUT OF SCOPE: zero website bytes (any `website/` diff in this story fails review); no change to the TINT page, card, cache, or precache values themselves (Stories 203 and 204 own those); no change to share-line or daily-loop counts; no skipped roster with a warning in place of a FAIL; no version tag, blog, Bluesky stage, deploy, or release chain by this story.

## Proof required in the dev record

PROOF: green runs on the integration tree for all four updated harnesses with per-harness output pasted (hub-truth 13 green plus `3f18607` red anchor exit 2; site-smoke 20 pages; touch parity 13 games and 26 probes; ergonomics 13 pages, 0 failed); unchanged 85/85 and 11/11 runs pasted; `git diff --stat` on `website/` empty; `git diff` showing every constant in the FR-1 through FR-4 tables reading its Required value.
