# Story 196: Pattern doc chrome outcome and third exception (Session 81, P1)

**Status:** Ready for development (Session 81, 2026-12-04).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (docs rider in the Story 194 PR; cut first if time runs short; 194 and 195 ship together with or without it).
**Assigned to:** **Riven**, docs rider owner (rides in the 194 PR).
**Files touched:** `docs/touch-parity-pattern.md` only. Zero website bytes: `git diff --stat` on `website/` is empty when this lands. No other file.
**Depends on:** `flambeee-team/design-handoff.md` Story 196 contract (Session 81, Rook); `flambeee-team/session-plan.md` scope; Story 194 post-fix rects and Story 195 harness output as the number source (every number in the rider must equal a harness-printed measurement); the exact paragraph named in FR-1.

## Context

The pattern doc carries the chrome backlog as a measured paragraph "for a future chrome day". Session 81 is that day: fourteen declared chrome controls reach a 44 px short axis on four pages, and the EMPTY HANDS coin end buttons (26x52) become a named third layout-bound exception tied to open #265 instead of a quiet pass. This rider replaces the backlog paragraph with the Session 81 outcome, records the four pages touched, carries the post-fix rects forward with the before state preserved, adds the third exception row with its arithmetic, and states the rule that the harness enumerates the declared set so the claim is measured. It keeps the future-resize rule and leaves the Session 80 outcome tables untouched.

## Functional requirements

FR-1 (exact paragraph replaced, nothing else in the section). Replace the Session 80 Sizes-section paragraph that reads exactly:

`Chrome backlog, measured and left for a future chrome day (never a fail gate): Wordfire Standard/Hard 40 h, Daily/Practice 30 h, colorblind checkbox 13x13; Minesweeper difficulty 29 h, Flag Mode 29 h, Reset 46x33; Simon difficulty 29 h; 2048 size select 36 h; EMPTY HANDS coin end buttons 26x52 (tied to open #265).`

Replace it with the Session 81 outcome: the fourteen controls and their post-fix rects, the four pages touched (Wordfire, Minesweeper, Simon, 2048), and the sentence that EMPTY HANDS is untouched (coins are the third exception, #265 stays open). Do not edit the rule, the twelve rows, the Session 80 five-control tables, or the forward-correction notes.

FR-2 (fourteen post-fix rects recorded, before state preserved). Carry the same fourteen pre-fix numbers and post-fix shapes as Story 194 into the doc so the before state is preserved forward, not deleted: Wordfire `#stdBtn` 88.9x40 to 88.9x44, `#hardBtn` 59.5x40 to 59.5x44, `#dailyBtn` 68.4x30 to 68.4x44, `#practiceBtn` 86x30 to 86x44, `label.colorblind-toggle` 209.6x15 to 209.6x44 (input stays 13x13); Minesweeper `button[data-diff="easy"]` 95x29 to 95x44, `medium` 128.2x29 to 128.2x44, `hard` 109.3x29 to 109.3x44, `#flagMode` 142.9x29 to 142.9x44, `#resetBtn` 46x33 to 46x44; Simon `easy` 60.2x29 to 60.2x44, `classic` 73.8x29 to 73.8x44, `hard` 59.5x29 to 59.5x44; 2048 `#size` 121x36 to 121x44. Short axis 44, widths unchanged.

FR-3 (three-row exception table with arithmetic). The exception table moves from two rows to three rows, one row per class with measured ceilings and the arithmetic that proves each cannot reach 44 on the short axis:

- Wordfire keys: letters 32x44 at 375 / 26.1x44 at 320, wide 52.7x44 / 38.2x44; arithmetic `10 x 44 + 9 x 5 = 485 > 375`.
- Minesweeper cells: 34x34 square at 375 / 28x28 square at 320; arithmetic `9 x 44 = 396 > 375` with `floor((284 - 12 - 16) / 9) = 28` at 320.
- EMPTY HANDS end coins (new, tied to #265): 26x52; arithmetic `9 x 44 + 8 x 4 = 428 > 375`; no board redesign in scope. State plainly that coins stay open under #265 and are not a quiet pass. Claiming "every control is 44" fails review; the claim is the declared set.

FR-4 (fold and overflow sentences). Record the preserved geometry: Minesweeper 320 board bottom 564 of 568; 2048 row unchanged at 44; Simon 320 scroll 61 to 76; Wordfire +47 scrolling with no fold promise broken; zero horizontal overflow on all five measured pages at both viewports.

FR-5 (enumeration rule stated). State the rule that the harness enumerates the declared set (the fourteen selectors in code in `dev/ergonomics-proof.py`), so the release claim is whatever the harness measures. The harness must read the shipped tree, never parse this doc; a doc typo must never red a green game.

FR-6 (future-resize rule kept). Keep the future-resize rule byte-identical in meaning: 44 on both axes where the grid allows, 44 on the short axis plus layout-max on the long axis otherwise; never shrink gaps or font to squeeze 44 in; proof by real tap at both viewports. No em dash or emoji in new copy. No new tuning constants; the table confirms `CACHE_VERSION` 43, precache 25, the 44 px short-axis rule, and the three ceiling floors (keys 32/26.1 wide, cells 34/28 square, coins 26 wide with height 44).

## Acceptance criteria (BDD, plain language)

1. Given `docs/touch-parity-pattern.md` after this story, when the Sizes section is read, then the old backlog paragraph is gone, replaced by the Session 81 outcome with the fourteen post-fix rects and the four pages touched.
2. Given the exception table, when read, then it has exactly three rows (Wordfire keys, Minesweeper cells, EMPTY HANDS end coins), each row shows measured ceilings, each row carries its arithmetic (`10 x 44 + 9 x 5 = 485 > 375`; `9 x 44 = 396 > 375` with `floor((284 - 12 - 16) / 9) = 28`; `9 x 44 + 8 x 4 = 428 > 375`), the coin row names 26x52 and #265, and the text states plainly that coins stay open and are not a quiet pass.
3. Given the rider text, when read, then it states that the harness enumerates the declared set so the claim is measured, and it keeps the future-resize rule with no em dash or emoji in new copy.
4. Given the rest of the doc, when diffed, then the rule, the twelve rows, the Session 80 tables, and the forward-correction notes are unchanged in meaning.
5. Given the shipped diff, when `website/` is inspected, then zero bytes changed, and when every number in the rider is checked against the harness log, then all 14 rects match, all 3 ceilings match, and #265 is named once.

## Design acceptance criteria (from Rook's contract, Story 196 section 196.9, observable only)

- Scenario: Backlog paragraph becomes outcome. Given `docs/touch-parity-pattern.md` after this story, when the Sizes section is read, then the old backlog paragraph is gone, replaced by the fourteen post-fix rects, the four pages touched, and one three-row exception table with arithmetic per row.
- Scenario: Third exception named honestly. Given the exception table, when read, then Wordfire keys, Minesweeper cells, and EMPTY HANDS end coins each show measured ceilings, the coin row names #265 and 26x52, and the rule that the harness enumerates the declared set is stated.
- Scenario: Rest of doc untouched. Given the rest of the doc, when diffed, then the rule, the twelve rows, the Session 80 tables, and the future-resize rule are unchanged in meaning.
- Scenario: Docs-only change. Given git diff on the rider branch, when `website/` is inspected, then zero bytes changed.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to any file under `website/`); no edit to the rule, the twelve rows, the Session 80 five-control tables, or the forward-correction notes; no removal of old text without the forward note; no editing the Session 80 outcome numbers; no touching `dev/` proof files, the poster, any cron, jobs/, or jobs-refactor-team/; no issue closes (#265 stays open and is named; #259, #238, #237 stay open and untouched); no stale-PR merges; no version tag, blog, Bluesky stage, website deploy, or release chain by this story.

## Proof required in the dev record

PROOF: diff of `docs/touch-parity-pattern.md` showing exactly the backlog paragraph replaced by the Session 81 outcome with the three-row table; every number in the rider verified against a harness-printed measurement (14/14 rects match, 3/3 ceilings match, #265 named once); `git diff --stat` on `website/` empty; new copy has no em dash or emoji.
