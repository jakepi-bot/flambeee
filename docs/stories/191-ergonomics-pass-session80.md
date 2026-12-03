# Story 191: Ergonomics pass, five controls to 44x44 (Session 80, P0)

**Status:** Ready for development (Session 80, 2026-12-03).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (the five Start-sized controls are the exact buttons a first-time phone player must hit).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/games/saltline.html`, `website/games/2048.html`, `website/games/afterglow.html`, `website/games/typewreck.html`, `website/games/cinder.html`, `website/games/wordfire.html` (CSS only, height/min-height, no layout redesign); `website/sw.js` (`CACHE_VERSION` 41 to 42, exactly one line). `website/games/minesweeper.html` gets no change at all: its cells stay at their layout maxima and are measured by Story 192, not resized. `PRECACHE_URLS` stays 25 entries byte-identical. No other file.
**Depends on:** `flambeee-team/design-handoff.md` Story 191 contract (Session 80, Rook); `flambeee-team/session-plan.md` scope and all five jakebot binding constraints as assertions; red-anchor base `176773c`; `docs/design-decisions/015-layout-bound-exceptions-session80.md` (accepted exception class); Story 192 red leg as the gate (the red log must exist before this merges); Story 193 docs rider corrects the pattern doc.

## Context

`docs/touch-parity-pattern.md` names seven existing controls under the 44x44 CSS px floor and leaves them "for a future day". Today is that day. Measured 2026-12-03 01:10-01:20 CST in Playwright Chromium touch contexts at 375x667 and 320x568, repo tree served on loopback, all 12 pages at `load + 400 ms`: five controls are pure height deficits of 5-12 px on the single control that starts or restarts the game, and reach a true 44x44 with a height-only CSS change; two are geometry-bound (Wordfire ten-key rows, Minesweeper square board cells) and get the short axis to 44 with widths at layout-max under decision 015. All 12 pages have zero horizontal overflow at both viewports today (Wordfire is 320 exactly at 320x568, so the v0.65.0 fix holds), and every touched page keeps it.

## Functional requirements

FR-1 (TRUE-44, five controls, height only, both viewports). Post-fix rectangles in CSS px by `getBoundingClientRect`, widths layout-untouched:

- SALTLINE `#startBtn`: 131.8x37 to 131.8x44 at 375x667 and 320x568 (delta h +7).
- 2048 `#restart`: 97.6x32 to 97.6x44 at both viewports (delta h +12).
- Afterglow `#btn-start`: 70.1x39 to 70.1x44 at both viewports (delta h +5).
- Typewreck `#startBtn`: 148.7x39 at 375 and 148.7x37 at 320 to 148.7x44 at both viewports (delta h +5 / +7).
- Cinder `#promptInput`: 334.6x34 at 375 and 279.6x34 at 320 to 334.6x44 / 279.6x44 (delta h +10).

FR-2 (LAYOUT-BOUND, short axis to 44, long axis layout-max, gaps and fonts byte-identical):

- Wordfire `.key` letters: 32x42 to 32x44 at 375; 26.1x42 to 26.1x44 at 320 (delta h +2). Wide keys (enter, back): 52.7x42 to 52.7x44 at 375; 38.2x42 to 38.2x44 at 320. Wide keys at 375 meet 44 on both axes post-fix but stay in the exception class because the class is per-control-kind, not per-viewport. The fix lives in the `@media (max-width: 420px)` override (base `.key` already says `height: 44px`; the override sets `height: 42px`, which is what both phone viewports render). The `@media (max-width: 360px)` flex-shrink row (`gap: 3px`, `.key` `flex: 1 1 0`, `.wide` `flex: 1.5 1 0`) is what keeps 320 overflow-free and must not be touched.
- Minesweeper `.cell`: unchanged square 34x34 at 375 and 28x28 at 320. No CSS change at all: 34/28 are the layout maxima (FR-6 arithmetic). Medium's 16-column board already clamps to the 18 px `MIN_CELL` and scrolls inside `.board-scroll` while the page itself keeps zero overflow.

FR-3 (sibling inheritance, one shared `min-height`, no redesign). Siblings in the same per-page button rule inherit the fix and each reaches 44 h without moving anything else:

- Afterglow (rule `button`, `padding: 10px 18px`): Daily 71.8x39, Free play 101.3x39, Restart run 113.1x39 all reach 44 h.
- Typewreck (rule `button`, `padding: 10px 22px`): the five secondary buttons reach 44 h (measured: Random Wall 141.6x39, Restart wall 156.6x39, Change wall 134.6x39, Replay wall 126.7x39, plus the fifth button under the same rule).
- SALTLINE Again: hidden at TITLE, shares Start's class, reaches 44 h when shown on the end screen. Measured on the end screen only; asserting it at TITLE is forbidden (absent element is not a FAIL).
- 2048 Play Again: reaches 44 h through its own `.overlay button` rule (same padding shape as `.restart`), not through a shared class.

FR-4 (prohibition, binding). Never shrink gaps or font sizes to squeeze 44 in. Wordfire row gap 5 px, keyboard gap 6 px (3 px row gap at 320 or below), key font 0.95rem (0.8rem at 320 or below): all frozen. That trades legibility for a number and is the same error as giving up a refresh rate to fix a handshake. A control that cannot reach 44 without squeezing moves to LAYOUT-BOUND with a Rook amendment before merge, never a silent pass.

FR-5 (cache version, exactly one line). `website/sw.js` `CACHE_VERSION` 41 to 42 on exactly one line (line 21). `PRECACHE_URLS` parses to 25 entries before and after, byte-identical list. Any second changed line in `sw.js` fails review.

FR-6 (impossibility arithmetic, why the two exceptions are facts). Wordfire widest row holds 10 keys at gap `g = 5` px: `W_row = 10 x 44 + 9 x 5 = 485` px; `485 > 375`, and 375 is the wider phone, so 44-wide keys are geometrically impossible without a keyboard redesign. Measured maxima 32 px (375) and 26.1 px (320). Minesweeper Easy is 9 columns: `W_board = 9 x 44 = 396 > 375`. At 320 the available width is `innerWidth - 36 = 284` px and the shipped formula gives `floor((284 - 12 - 16) / 9) = floor(256 / 9) = 28` px, measured 28. Medium (16 cols) clamps to `MIN_CELL = 18` px; 16 x 44 = 704 px of scroll is a redesign, not a control.

FR-7 (layout at both viewports). Every touched page keeps zero horizontal overflow at both viewports (`documentElement.scrollWidth == innerWidth`: 375 and 320) and keeps its existing vertical fold behavior. Wordfire keyboard grows 2 px per key row; Afterglow and Typewreck chrome grows 5-7 px per button. Plan B order if a page overflows or the fold breaks: compact margins and padding around the control first, never the control below 44 on the short axis, never gaps or font. `min-height`, never `height`, so wrapping long labels grow the control instead of clipping it.

FR-8 (frozen spans). No game rule, timing, scoring, storage key, `GAME_ORDER`, or hub copy change. SALTLINE frozen game constants (60, 600, 6, 8, 6, 6, 8, 0.40, 0.08, 8) stay pinned; the 189 frozen-span gate still passes. No dependency, no new network request, no em dash or emoji in new user-facing copy, all controls keep accessible labels.

FR-9 (chrome backlog, recorded, out of scope). Measured and left for a future chrome day, never a fail gate: Wordfire Standard/Hard 40 h, Daily/Practice 30 h, colorblind checkbox 13x13; Minesweeper difficulty buttons 29 h, Flag Mode 29 h, Reset 46x33; Simon difficulty buttons 29 h; 2048 size select 36 h; EMPTY HANDS coin end buttons 26x52 (tied to open #265, untouched).

## Acceptance criteria (BDD, plain language)

1. Given SALTLINE at 375x667 with touch emulation, when the page settles after load, then `#startBtn` measures at least 131.8x44 and a real tap enters RUN.
2. Given 2048 at 320x568 with touch emulation, when the New Game control is tapped, then its rect is at least 44x44 and the tile matrix changes.
3. Given Afterglow at either viewport with touch emulation, when Start is tapped, then `#btn-start` is at least 44 px tall, the run leaves TITLE, and the page has no horizontal overflow.
4. Given Typewreck at 320x568 with touch emulation, when Random Wall then Start are tapped, then `#startBtn` measures at least 148.7x44 and the game leaves setup.
5. Given Cinder at either viewport with touch emulation, when a name is typed into the real `#promptInput` and Enter pressed, then the input is at least 44 px tall, shows the typed text, and the town menu renders rows.
6. Given Wordfire at 320x568 with touch emulation, when the keyboard settles after load, then letter keys are at least 44 px tall, letter width stays layout-max near 26.1 px, gaps and font sizes are unchanged, and `scrollWidth` equals 320.
7. Given Wordfire at 375x667 with touch emulation, when the keyboard settles after load, then letter keys measure 32x44, wide keys 52.7x44, and the page has no horizontal overflow.
8. Given Minesweeper at either viewport with touch emulation, when the Easy board settles after load, then cells are square at their layout-maximum (34x34 at 375, 28x28 at 320) with no CSS change, and the page has no horizontal overflow.
9. Given the shipped diff, when `website/sw.js` is compared, then `CACHE_VERSION` moved 41 to 42 on exactly one line and `PRECACHE_URLS` is 25 entries byte-identical, and no game rule, timing, scoring, storage key, `GAME_ORDER`, or hub copy line changed.

## Design acceptance criteria (from Rook's contract, Story 191 section 191.8, observable only)

- Scenario: SALTLINE Start reaches thumb height. Given SALTLINE at 375x667 with touch emulation, when the page settles after load, then `#startBtn` measures at least 44 px tall and a real tap enters RUN.
- Scenario: 2048 restart proves by board change. Given 2048 at 320x568 with touch emulation, when `#restart` is tapped, then its rect is at least 44x44 and the tile matrix changes.
- Scenario: Afterglow Start leaves TITLE cleanly. Given Afterglow at either viewport with touch emulation, when `#btn-start` is tapped, then the run leaves TITLE and no page has horizontal overflow.
- Scenario: Typewreck Start leaves setup. Given Typewreck at 320x568 with touch emulation, when Random Wall then Start are tapped, then `#startBtn` measured at least 44 px tall and the game leaves setup.
- Scenario: Cinder input takes a name at thumb height. Given Cinder at either viewport with touch emulation, when a name is typed into the real `#promptInput` and Enter pressed, then the input is at least 44 px tall and the town menu renders rows.
- Scenario: Wordfire keys gain height, keep width. Given Wordfire at 320x568 with touch emulation, when the keyboard settles after load, then keys are at least 44 px tall, letter width stays layout-max near 26 px, gaps and font sizes are unchanged, and `scrollWidth` equals 320.
- Scenario: Minesweeper cells stay square and untouched. Given Minesweeper at either viewport with touch emulation, when the Easy board settles after load, then cells are square at their layout-maximum and the chrome is unchanged.

## Out of scope

OUT OF SCOPE: no game rule, timing, scoring, storage key, `GAME_ORDER`, or hub copy change; no change to the 12 declared core verbs; no Wordfire keyboard redesign (fewer keys per row is a new story with a new contract); no Minesweeper board redesign (18 px `MIN_CELL`, 38/30/24 `cellSize` values, and the `.board-scroll` rule frozen); no shrinking gaps or font to squeeze 44 in; no resizing of the chrome backlog (Wordfire Standard/Hard 40 h, Daily/Practice 30 h, colorblind checkbox 13x13; Minesweeper difficulty 29 h, Flag Mode 29 h, Reset 46x33; Simon difficulty 29 h; 2048 size select 36 h; EMPTY HANDS coin end buttons 26x52 tied to #265); no change to `dev/*` proof files (Story 192 owns the new harness; `dev/touch-parity-proof.py` untouched); no change to the poster, any cron, jobs/, or jobs-refactor-team/; no issue closes (#265, #259, #238, #237 stay open); no version tag, blog, Bluesky stage, website deploy, or release chain by this story.

## Proof required in the dev record

PROOF: Story 192 harness green on the fixed tree (five TRUE-44 PASS at both viewports, Wordfire and Minesweeper LAYOUT-BOUND with numbers, 12/12 overflow-clean, one real tap or typed input per resized control with its state assertion at both viewports, inside `RUN_BUDGET_S` 300 s); red log against `176773c` exists before merge; `git diff --stat` shows only the seven game pages plus the one `sw.js` line; frozen-span diff shows SALTLINE constants and the keydown handler game logic untouched; per-page tap budgets held (SALTLINE 3, 2048 4, Afterglow 4, Cinder 5, Typewreck 4, Wordfire 6, Minesweeper 5).
