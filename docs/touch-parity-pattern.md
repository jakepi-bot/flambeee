# Touch-parity pattern (Session 79, Story 190; Session 80 ergonomics outcome, Story 193)

Status: normative for game 13 and every future game. Shipped as the docs
rider in the Story 188 PR (v0.65.0). Updated by the Story 193 rider in
the Session 80 ergonomics PR. Zero website bytes: this file only.

## The rule

Every game page must reach its declared core verb by touch at 375x667
and 320x568, with touch emulation on, proven by
`dev/touch-parity-proof.py`. A game counts as touch-optimized only when
its harness leg PASSes at both viewports. A game that cannot be driven
is marked UNPROVEN with a reason; UNPROVEN never blocks the other games
and never reads as PASS.

Proof lives in the harness, not in prose. Each leg spends taps within
its declared tap budget from the first screen to the core verb, uses
only real touch input (`touchscreen.tap` or CDP
`Input.dispatchTouchEvent`, `maxTouchPoints > 0` asserted), and asserts
state, never the string "it worked."

## The twelve rows

One row per game. Verb, touch control, and proof check per leg. The
UNPROVEN column is honest: it matches the harness report.

| # | Game | Core verb | Touch control | Proof check | Status |
|---|---|---|---|---|---|
| 1 | 2048 | swipe-merge | `touchstart`/`touchend` swipe on the board | tile matrix moves or merges after the swipe | proven |
| 2 | Afterglow | tap-to-act | `touchstart` tap on canvas (start, then board) | state leaves TITLE on start tap; board acts on board tap | proven |
| 3 | Cinder | open-menu-row | delegated `click` on a menu row (name typed into the real `#promptInput`, soft-keyboard equivalent) | menu advances or encounter state changes | proven |
| 4 | Echo Rounds | stick-move-and-fire | touch layer: stick drag plus FIRE plus START | START enters play; stick displacement above 0; FIRE decrements ammo by exactly 1 | proven |
| 5 | Empty Hands | choose-ending | real buttons for Start then an end choice | row or purse value changes after the end choice | proven |
| 6 | Lightfare | pad-move | Start button then on-screen pad | player cell changes after a pad tap | proven |
| 7 | Minesweeper | reveal-and-flag | tap plus long-press on a cell | tap reveals a cell; long-press sets a flag | proven |
| 8 | SALTLINE | push-back | Start button then `#pushBtn` tap | `pushes` increases by exactly 1 after one PUSH tap | proven (Story 188; the worked example below) |
| 9 | Simon | pad-press | pad `click` handlers | registered input count rises by 1 per pad tap (observable: tapped pad `.lit` or active styling plus round or player index) | proven |
| 10 | TRACE | draw-forge-move | `touchstart`/`pointerdown` draw plus forge plus on-screen pad | ink length above 0 after draw | proven on 2026-12-02 by the harness (CDP touch draw produced ink, inkCells 5, forge walls 40, pad moves); if a future CDP touch draw cannot produce ink, that leg must report UNPROVEN with the reason and never substitute a mouse-driven pass |
| 11 | Typewreck | aim-and-fire | Start button then canvas tap | a shot is fired after the canvas tap | proven |
| 12 | Wordfire | key-letters | on-screen `.key` buttons | the entered letter appears in the guess after key taps on fully visible keys, at both viewports | proven (Session 80): verb proven by taps AND the zero-horizontal-overflow gate green at both viewports, with post-v0.65.0 measurements (`scrollWidth` 320 == 320 at 320x568; keyboard fits via the shipped flex-shrink row) |

SALTLINE worked example: one real `<button id="pushBtn"
type="button">PUSH</button>`, visible only in RUN, one binding writing
the existing `pushQueued` flag, focus-seam guard outside the keydown
handler, hit area at least 44x44 CSS px at both viewports, zero rect
overlap with the sea strip and the HUD, zero horizontal overflow.

## Forward correction

The v0.63 "eleven of twelve" sentence was wrong: it was a human eyeball,
not a test, and SALTLINE shipped with no touch control while being
counted among the eleven. SALTLINE was the gap. v0.65.0 closes it with
the PUSH button (Story 188) and the committed harness (Story 189). The
old post is never edited; the Session 77 section of BLOG.md is unchanged.

Session 80 correction: the old row 12 text above (OPEN GAP, scrollWidth
344 vs 320, 24 px overflow, keyboard 368 wide, edge keys clipped)
described the defect v0.65.0 fixed and was stale from the Session 79
ship. The shipped tree already measured scrollWidth 320 exactly at
320x568 through the flex-shrink row, and this doc's own rule says the
shipped file wins, so the row is corrected forward to proven. The old
text is kept in this paragraph, never silently deleted.

## Game-13 rule

For game 13 and every future game, in order:

1. Declare the core verb by name before building touch input.
2. Build the touch control: real buttons or touch/pointer handlers.
   Canvas games use non-passive `preventDefault` touch paths that never
   summon pointer lock.
3. Add the game leg to `dev/touch-parity-proof.py` with a tap budget;
   the leg asserts state, never prose.
4. No game ships or counts as touch-optimized until its leg PASSes at
   both viewports. A game that cannot be driven is marked UNPROVEN with
   a reason; UNPROVEN never blocks the other games and never reads as
   PASS.

Quinn enforces step 4 at story review. If a shipped file and this doc
ever disagree, the shipped file wins; fix the doc, never the game.

## Sizes: Session 80 outcome (five raised, two layout-bound)

New and edited touch controls are at least 44x44 CSS px at both
viewports (SALTLINE's PUSH was the first). Controls never overlap the
play surface or the status readouts they annotate (PUSH vs sea vs HUD
is the worked example). Zero horizontal overflow on every game page at
both viewports.

Session 80 resized the existing catalog that Session 79 recorded. The
seven named controls below are the full pre-fix catalog, measured
2026-12-03 in Playwright Chromium touch contexts at load plus 400 ms
(375x667 / 320x568). Five reached a true 44x44 with height-only CSS.
Two are layout-bound and keep measured ceilings instead.

Pre-fix rects (CSS px, getBoundingClientRect):

| # | Control | Pre 375x667 | Pre 320x568 |
|---|---|---|---|
| 1 | SALTLINE `#startBtn` | 131.8x37 | 131.8x37 |
| 2 | 2048 `#restart` | 97.6x32 | 97.6x32 |
| 3 | Afterglow `#btn-start` | 70.1x39 | 70.1x39 |
| 4 | Typewreck `#startBtn` | 148.7x39 | 148.7x37 |
| 5 | Cinder `#promptInput` | 334.6x34 | 279.6x34 |
| 6 | Wordfire `.key` letters / `.key.wide` | 32x42 / 52.7x42 | 26.1x42 / 38.2x42 |
| 7 | Minesweeper `.cell` (square) | 34x34 | 28x28 |

Post-fix TRUE-44 numbers (both viewports, heights via min-height only,
widths layout-untouched):

| Control | Post 375x667 | Post 320x568 | Delta h |
|---|---|---|---|
| SALTLINE `#startBtn` | 131.8x44 | 131.8x44 | +7 |
| 2048 `#restart` | 97.6x44 | 97.6x44 | +12 |
| Afterglow `#btn-start` | 70.1x44 | 70.1x44 | +5 |
| Typewreck `#startBtn` | 148.7x44 | 148.7x44 | +5 / +7 |
| Cinder `#promptInput` | 334.6x44 | 279.6x44 | +10 |

Siblings inherit through the shared per-page button rule: Afterglow
Daily, Free play, and Restart run reach 44 h; Typewreck Random Wall,
Restart wall, Change wall, Replay wall, and the fifth button under the
same rule reach 44 h; SALTLINE Again reaches 44 h on the end screen;
2048 Play Again reaches 44 h through its own `.overlay button` rule.

LAYOUT-BOUND classes with measured ceilings (short axis 44, long axis
layout-max, gaps and fonts byte-identical):

| Class | Post 375x667 | Post 320x568 | Ceiling rule |
|---|---|---|---|
| Wordfire `.key` letters | 32x44 | 26.1x44 | width stays layout-max |
| Wordfire `.key.wide` | 52.7x44 | 38.2x44 | width stays layout-max |
| Minesweeper `.cell` | 34x34 square | 28x28 square | side stays layout-max, no CSS change |

Arithmetic: the Wordfire ten-key row cannot hold 44-wide keys because
10 x 44 + 9 x 5 = 485 px, and 485 is wider than the 375 px phone, so
letter widths stay 32 at 375 and 26.1 at 320 with height 44. The
Minesweeper Easy board cannot hold 44-wide cells because 9 x 44 = 396,
and 396 is wider than 375. At 320 the available width is 284 px and the
shipped formula gives floor((284 - 12 - 16) / 9) = floor(256 / 9) = 28,
measured 28. Medium (16 columns) clamps to MIN_CELL 18 px and scrolls
inside `.board-scroll` while the page keeps zero overflow.

Chrome backlog, measured and left for a future chrome day (never a fail
gate): Wordfire Standard/Hard 40 h, Daily/Practice 30 h, colorblind
checkbox 13x13; Minesweeper difficulty 29 h, Flag Mode 29 h, Reset
46x33; Simon difficulty 29 h; 2048 size select 36 h; EMPTY HANDS coin
end buttons 26x52 (tied to open #265).

Future-resize rule: 44 on both axes where the grid allows, 44 on the
short axis plus layout-max on the long axis otherwise; never shrink gaps
or font to squeeze 44 in; proof by real tap at both viewports.

Exception rule, stated plainly: 44 on both axes where the grid allows,
44 on the short axis plus layout-max on the long axis for keyboard and
board classes; a widened pass definition is never the fix.

## Cross-references

- Rule source: `flambeee-team/design-handoff.md` (Session 79, Rook),
  Story 190 contract; Session 80 update in the same file, Stories
  191-193 contracts.
- Build spec: `docs/stories/190-touch-parity-pattern-session79.md`;
  Session 80 specs `docs/stories/191-ergonomics-pass-session80.md`
  and `docs/stories/193-pattern-doc-ergonomics-session80.md`.
- Proof script: `dev/touch-parity-proof.py` (Story 189, Kai).
- Worked example: `website/games/saltline.html` `#pushBtn`
  (Story 188).
