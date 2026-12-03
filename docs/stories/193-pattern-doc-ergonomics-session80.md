# Story 193: Pattern doc correction and ergonomics section (Session 80, P1)

**Status:** Ready for development (Session 80, 2026-12-03).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (docs rider in the 191 PR; cut first if time runs short, but the version cut waits for it).
**Assigned to:** **Riven** (docs rider in the 191 PR).
**Files touched:** `docs/touch-parity-pattern.md` only. Zero website bytes: `git diff --stat -- website/` is empty when this lands.
**Depends on:** `flambeee-team/design-handoff.md` Story 193 contract (Session 80, Rook); `flambeee-team/session-plan.md` scope; Stories 191 and 192 (the seven named controls, the five post-fix numbers, the two exception ceilings, and the harness logs this doc must agree with).

## Context

The normative pattern doc has two defects. First, row 12 (Wordfire) still records the 320 px overflow as OPEN GAP (`scrollWidth` 344 vs 320, 24 px overflow, keyboard 368 wide, edge keys clipped) even though v0.65.0 fixed it: the shipped tree measures `scrollWidth` 320 exactly at 320x568 via the shipped flex-shrink row. The doc's own rule says the shipped file wins, so the doc is wrong, and the new harness (which reads the tree, never the doc) would red on a fixed defect if any gate trusted the row. Second, the Sizes section still promises the existing catalog is "recorded, not resized". Session 80 is the day it gets resized, so the promise must become the outcome: the seven controls, the five post-fix 44 numbers, the two layout-bound classes with ceilings and arithmetic, the chrome backlog, and the rule future resizes follow.

## Functional requirements

FR-1 (row 12 becomes proven, corrected forward). Row 12 reports proven by taps AND the zero-overflow gate green at both viewports, with post-v0.65.0 measurements: `scrollWidth` 320 == 320 at 320x568; keyboard fits via the shipped flex-shrink row (`@media (max-width: 360px)`: keyboard width 100 percent, row gap 3 px, keys `flex: 1 1 0` with `min-width: 0` and 0.8rem type, wide keys `flex: 1.5 1 0` with 0.6rem). Appended forward-correction note, same rule as the v0.63 note: the OPEN GAP text described the defect v0.65.0 fixed and was stale from the Session 79 ship. The old text is corrected forward with that note, never silently deleted without it.

FR-2 (Sizes section replaced with the Session 80 outcome). The "recorded, not resized" paragraph is replaced with:

- The seven named controls with pre-fix rects: SALTLINE `#startBtn` 131.8x37/131.8x37; 2048 `#restart` 97.6x32/97.6x32; Afterglow `#btn-start` 70.1x39/70.1x39; Typewreck `#startBtn` 148.7x39/148.7x37; Cinder `#promptInput` 334.6x34/279.6x34; Wordfire `.key` letters 32x42/26.1x42 and `.key.wide` 52.7x42/38.2x42; Minesweeper `.cell` 34x34/28x28 (375x667 / 320x568).
- The five post-fix 44 numbers: SALTLINE 131.8x44, 2048 97.6x44, Afterglow 70.1x44, Typewreck 148.7x44, Cinder 334.6x44/279.6x44, all at both viewports.
- The two LAYOUT-BOUND classes with measured ceilings: Wordfire letters 32/26.1 wide with h 44, wide keys 52.7/38.2 wide with h 44; Minesweeper square 34/28. Arithmetic: the 485 px row (`10 x 44 + 9 x 5`) and the 396 px board (`9 x 44`), plus the 28 px Easy maximum at 320 from the shipped formula `floor((284 - 12 - 16) / 9)`.
- The chrome backlog table with sizes: Wordfire Standard/Hard 40 h, Daily/Practice 30 h, colorblind checkbox 13x13; Minesweeper difficulty 29 h, Flag Mode 29 h, Reset 46x33; Simon difficulty 29 h; 2048 size select 36 h; EMPTY HANDS coin end buttons 26x52 (tied to open #265).
- The future-resize rule: 44 on both axes where the grid allows, 44 on the short axis plus layout-max on the long axis otherwise; never shrink gaps or font; proof by tap.

FR-3 (exception rule stated plainly, once). The doc states: "44 on both axes where the grid allows, 44 on the short axis plus layout-max on the long axis for keyboard and board classes; a widened pass definition is never the fix."

FR-4 (agreement gate). Every rect in the doc equals the harness-measured rect in CSS px (0.1 px rounding tolerance in prose). Quinn verifies at story review that every number in the doc appears in a Story 192 harness log; any number mismatch is a blocking finding, and the harness log wins: the doc is corrected to it.

FR-5 (discipline). Zero website bytes (`git diff --stat -- website/` empty). `PRECACHE_URLS` untouched; this story never opens `website/sw.js`. The Game-13 rule is unchanged: the Sizes section now tells game 13 exactly what shape compliance takes. No claim that every control in the catalog is 44 px (public copy must say five raised plus two documented exceptions).

FR-6 (Plan B). If this docs rider cannot land before the dev wave, Stories 191+192 still land with the Story 191/192 contracts as the temporary authority, and 193 follows in the next docs PR; the version cut still waits for the doc (binding constraint 5: the doc must say the exceptions before the cut, not after).

## Acceptance criteria (BDD, plain language)

1. Given `docs/touch-parity-pattern.md` on the 193 branch, when row 12 is read, then it reports proven with post-v0.65.0 overflow measurements (`scrollWidth` 320 == 320 at 320x568) and notes the old OPEN GAP text was stale from the Session 79 ship.
2. Given the Sizes section after merge, when read, then it names the seven controls with pre-fix rects, the five post-fix 44 numbers, both exception ceilings with the 485 px row and 396 px board arithmetic, the chrome backlog table with sizes, and the future-resize rule.
3. Given the exception rule line, when read, then it states 44 on both axes where the grid allows and 44 on the short axis plus layout-max otherwise, and that a widened pass definition is never the fix.
4. Given every number in the doc, when checked against the Story 192 harness logs, then each matches within 0.1 px, and any mismatch was corrected toward the log.
5. Given the 193 diff, when `website/` is inspected, then zero bytes changed.

## Design acceptance criteria (from Rook's contract, Story 193 section 193.8, observable only)

- Scenario: Stale row corrected forward. Given `docs/touch-parity-pattern.md` on the 193 branch, when row 12 is read, then it reports proven with post-v0.65.0 overflow measurements and notes the old OPEN GAP text was stale.
- Scenario: Sizes section tells the Session 80 outcome. Given the Sizes section, when read after merge, then it names the seven controls, the five post-fix 44 numbers, both exception ceilings with arithmetic, the chrome backlog with sizes, and the future-resize rule.
- Scenario: Zero website bytes. Given `git diff` on the 193 branch, when `website/` is inspected, then zero bytes changed.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to any file under `website/`); no `CACHE_VERSION` or precache-list change by this story (stays 42 / 25 entries from Story 191); no new game, no new app, no FPS content, no controller work, no daily challenge, no GOTW admission, no `GAME_ORDER` change; no edit to the Session 77 BLOG.md section or any blog post; no change to any `dev/*` proof file, the poster, or any cron; no version tag, Bluesky stage, website deploy, or release chain by this story; the harness never parses this doc (it reads the shipped tree); no silent deletion of the stale row text (forward-correction rule binds).

## Proof required in the dev record

PROOF: doc merged in the 191 branch; number-equality pass between the doc and the Story 192 harness logs (seven pre-fix rects, five post-fix 44 numbers, both ceilings, backlog sizes, all matching within 0.1 px); `git diff --stat` shows zero `website/` bytes and only `docs/touch-parity-pattern.md`; pattern file carries the corrected row 12 with the stale note, the replaced Sizes section, and the plain exception-rule line.
