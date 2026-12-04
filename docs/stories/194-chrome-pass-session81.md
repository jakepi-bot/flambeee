# Story 194: Chrome pass, fourteen controls to a 44 px short axis (Session 81, P0)

**Status:** Ready for development (Session 81, 2026-12-04).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (the chrome backlog is the named written promise from v0.66.0; this closes it).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/games/wordfire.html`, `website/games/minesweeper.html`, `website/games/simon.html`, `website/games/2048.html` (CSS only, min-height, no rule change); `website/sw.js` (`CACHE_VERSION` 42 to 43, exactly one line). `PRECACHE_URLS` stays 25 entries byte-identical. EMPTY HANDS gets zero bytes. No other file.
**Depends on:** `flambeee-team/design-handoff.md` Story 194 contract (Session 81, Rook); `flambeee-team/session-plan.md` scope and all five jakebot binding constraints as assertions; red-anchor base `57dceae`; Story 195 red leg as the gate (the red log must exist before this merges); Story 196 docs rider lands in this PR.

## Context

`docs/touch-parity-pattern.md` left the chrome backlog measured "for a future chrome day". Today is that day. Measured 2026-12-04 in Playwright Chromium touch contexts at 375x667 and 320x568, repo tree served on loopback, five pages at `load + 400 ms`: fourteen declared chrome controls sit under a 44 px short axis (heights 15 to 40 px), identical at both viewports. Fourteen get a short-axis-only raise to 44 with widths byte-identical; three classes stay layout-bound with measured ceilings and zero CSS change (Wordfire `.key`, Minesweeper `.cell`, EMPTY HANDS `.coin.end` tied to open #265). All five measured pages have zero horizontal overflow today (`scrollWidth == innerWidth` at both viewports), and every touched page keeps it.

## Functional requirements

FR-1 (Wordfire, five controls, short axis to 44, widths unchanged, both viewports). Post-fix rects in CSS px by `getBoundingClientRect`:

- `#stdBtn`: 88.9x40 to 88.9x44 at 375x667 and 320x568 (delta h +4).
- `#hardBtn`: 59.5x40 to 59.5x44 at both viewports (delta h +4).
- `#dailyBtn`: 68.4x30 to 68.4x44 at both viewports (delta h +14).
- `#practiceBtn`: 86x30 to 86x44 at both viewports (delta h +14).
- `label.colorblind-toggle`: 209.6x15 to 209.6x44 at both viewports (delta h +29). The label is the tap surface. The 13x13 input inside stays 13x13 as the visual marker. A 44 px checkbox glyph is never required, and measuring the input fails review.

FR-2 (Minesweeper, five controls, short axis to 44, widths unchanged, both viewports):

- `button[data-diff="easy"]`: 95x29 to 95x44 (delta h +15).
- `button[data-diff="medium"]`: 128.2x29 to 128.2x44 (delta h +15).
- `button[data-diff="hard"]`: 109.3x29 to 109.3x44 (delta h +15).
- `#flagMode`: 142.9x29 to 142.9x44 (delta h +15).
- `#resetBtn`: 46x33 to 46x44 (delta h +11, width 46 already).

FR-3 (Simon, three controls, short axis to 44, widths unchanged, both viewports):

- `button[data-diff="easy"]`: 60.2x29 to 60.2x44 (delta h +15).
- `button[data-diff="classic"]`: 73.8x29 to 73.8x44 (delta h +15).
- `button[data-diff="hard"]`: 59.5x29 to 59.5x44 (delta h +15).

FR-4 (2048, one control, centred in an already-44 row). `#size` select: 121x36 to 121x44 at both viewports (delta h +8), vertically centred in the same control row. Row height stays 44 (restart 131..175, select 135..171 pre-fix). Board top unmoved. Zero row growth: `44 - 44 = 0` px.

FR-5 (prohibition, binding). No width changes, no gap changes, no font changes, no margin growth. Minesweeper 6 px flex gaps and 12 px margins byte-identical. Never shrink gaps or font to buy height where a page fits. A control that cannot reach 44 without squeezing moves to LAYOUT-BOUND with a Rook amendment before merge, never a silent pass. `min-height`, never `height`, so wrapping labels grow the control instead of clipping it.

FR-6 (fold geometry preserved, both viewports):

- Minesweeper at 320x568: pre-fix board top 240, board bottom 508, viewport 568, slack `568 - 508 = 60` px. Growth `15 + 15 + 15 + 11 = 56` px (two difficulty rows at +15 each at 320, Flag Mode +15, Reset +11). Post board bottom `508 + 56 = 564 <= 568`, 4 px inside the fold.
- Minesweeper at 375x667: difficulty row is one row, growth `15 + 15 + 11 = 41` px. Board bottom `527 + 41 = 568 <= 667`, 99 px slack.
- 2048 at 320x568: control row height stays 44, board top unmoved (FR-4).
- Simon at 320x568: pre page 629 against 568, scroll `629 - 568 = 61` px, Start at 565..609. Post `61 + 15 = 76` px scroll (page 644). Accepted delta, not a fold fix. At 375x667 the page is 667 with 58 px of slack below Start, so +15 keeps it at 667.
- Wordfire at both viewports: page is 1055 tall and already scrolls. Growth `4 + 14 + 29 = 47` px (diff row +4, mode row +14, colorblind label +29) moves the keyboard down, breaks no fold promise.

FR-7 (overflow gate). `documentElement.scrollWidth == innerWidth` on all four touched pages plus EMPTY HANDS (five measured pages) at both viewports. Any excess fails the story with named offenders.

FR-8 (cache version, exactly one line). `website/sw.js` `CACHE_VERSION` 42 to 43 on exactly one line. `PRECACHE_URLS` parses to 25 entries before and after, byte-identical list. Any second changed line in `sw.js` fails review.

FR-9 (untouched classes, binding). Zero CSS change to Wordfire `.key` rows, Minesweeper `.cell` board, and EMPTY HANDS `.coin.end` (26x52, tied to open #265). Zero website bytes to EMPTY HANDS. End-screen buttons are not in the declared set and stay a named follow-up, never a quiet add. No game rule, timing, scoring, storage key, `GAME_ORDER`, GOTW, or hub copy change. No dependency, no new network request, no em dash or emoji in new user-facing copy, all controls keep accessible labels.

## Acceptance criteria (BDD, plain language)

1. Given Wordfire at either viewport with touch emulation, when the page settles after load, then `#stdBtn` measures 88.9x44, `#hardBtn` 59.5x44, `#dailyBtn` 68.4x44, `#practiceBtn` 86x44, and `label.colorblind-toggle` 209.6x44, with widths unchanged and the inner input still 13x13.
2. Given Wordfire at either viewport, when each of the five declared controls is tapped with real touch input, then Standard/Hard change mode or `aria-pressed`, Daily/Practice change mode or `aria-pressed`, and the colorblind label toggles the wrapped checkbox `checked`.
3. Given Minesweeper at 320x568 with touch emulation, when the page settles after load, then all five declared controls measure at least 44 px on the short axis with widths unchanged, and the board bottom sits at or above 568 (564 expected, 4 px inside).
4. Given Minesweeper at either viewport, when a difficulty button is tapped, then the board cell count changes; when Flag Mode is tapped, its text toggles; when Reset is tapped, the clock restarts.
5. Given Simon at either viewport with touch emulation, when a difficulty button is tapped, then it measures at least 44 px tall and the active class moves to it, and the 320 scroll reads at most 76 px.
6. Given 2048 at 320x568 with touch emulation, when the size select is changed, then it measures 121x44, the control row stays 44 tall, the board geometry changes, and the board top is unmoved.
7. Given all five measured pages at both viewports, when overflow is read from the DOM, then `scrollWidth` equals `innerWidth` on every page.
8. Given the shipped diff, when `website/` is compared, then only the four game pages plus the one `sw.js` line changed, gaps and fonts are byte-identical, EMPTY HANDS is untouched, and `CACHE_VERSION` moved 42 to 43 with `PRECACHE_URLS` at 25 byte-identical.

## Design acceptance criteria (from Rook's contract, Story 194 section 194.9, observable only)

- Scenario: Wordfire chrome reaches thumb height. Given Wordfire at 375x667 with touch emulation, when each of the five declared chrome controls settles after load, then each measures at least 44 px on the short axis with width unchanged, and a real tap on each fires its mode or toggle action.
- Scenario: Minesweeper chrome fits the fold. Given Minesweeper at 320x568 with touch emulation, when the page settles after load, then all five declared controls measure at least 44 px on the short axis, a difficulty tap changes the board cell count, Flag Mode toggles its text, Reset restarts the clock, and the board bottom sits at or above 568.
- Scenario: Simon difficulty proves by active class. Given Simon at either viewport with touch emulation, when a difficulty button is tapped, then it measures at least 44 px tall and the active class moves to it.
- Scenario: 2048 select centres without moving the board. Given 2048 at 320x568 with touch emulation, when the size select is changed, then it measures 121x44, the control row stays 44 tall, and the board geometry changes with the board top unmoved.
- Scenario: Overflow stays zero everywhere. Given all five measured pages at both viewports, when overflow is read from the DOM, then scrollWidth equals innerWidth on every page.
- Scenario: Layout-bound grids untouched. Given the three layout-bound classes, when viewed at either viewport, then Wordfire keys keep height 44 with layout-max widths, Minesweeper cells keep their square side, EMPTY HANDS coins stay 26x52 open under #265, and no chrome change reflows any of the three grids.

## Out of scope

OUT OF SCOPE: no change to Wordfire `.key` rows, Minesweeper `.cell` board, or EMPTY HANDS `.coin.end` (26x52 stays open under #265); no EMPTY HANDS website bytes at all; no end-screen button resize (named follow-up); no game rule, timing, scoring, storage key, `GAME_ORDER`, GOTW, or hub copy change; no width, gap, font, or margin change anywhere; no shrinking gaps or font to squeeze 44 in; no change to `dev/` proof files (Story 195 owns the harness; `dev/touch-parity-proof.py` untouched at 28/28); no change to the poster, any cron, jobs/, or jobs-refactor-team/; no issue closes (#265, #259, #238, #237 stay open); no stale-PR merges; no version tag, blog, Bluesky stage, website deploy, or release chain by this story.

## Proof required in the dev record

PROOF: Story 195 harness green on the fixed tree (14/14 TRUE-44 at both viewports with measured rects, 3/3 LAYOUT-BOUND with ceilings, 5/5 pages zero overflow, one real tap or activation per raised control with its state assertion at both viewports, fold legs green: Minesweeper 320 board bottom <= 568, 2048 row == 44, Simon 320 scroll <= 76); red log against `57dceae` exists before merge; `git diff --stat` shows only the four game pages plus the one `sw.js` line; per-control tap budgets held; `dev/touch-parity-proof.py` still 28/28 on the merged tree.
