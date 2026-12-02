# Touch-parity pattern (Session 79, Story 190)

Status: normative for game 13 and every future game. Shipped as the docs
rider in the Story 188 PR (v0.65.0). Zero website bytes: this file only.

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
| 12 | Wordfire | key-letters | on-screen `.key` buttons | the entered letter appears in the guess after key taps on fully visible keys, at both viewports | OPEN GAP (second red): verb proven by taps, BUT the page FAILs the 189.5 zero-horizontal-overflow gate at 320x568 (scrollWidth 344 vs 320, overflow 24 px; keyboard 368 wide, edge keys clipped) — not touch-parity clean |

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

## Sizes: floor for new controls, record for existing ones

New and edited touch controls are at least 44x44 CSS px at both
viewports (SALTLINE's PUSH is the first). Controls never overlap the
play surface or the status readouts they annotate (PUSH vs sea vs HUD
is the worked example). Zero horizontal overflow on every game page at
both viewports.

The existing catalog is recorded, not resized. A sub-44 existing
control is a named ergonomics note for a future day, never a reason to
resize the catalog inside a touch session:

- SALTLINE Start 131.8x37, Wordfire keys 32x42, Minesweeper cells
  34x34, 2048 button 97.6x32, Afterglow Start 70.1x39, Typewreck Start
  148.7x39, Cinder name input 334.6x34.

## Cross-references

- Rule source: `flambeee-team/design-handoff.md` (Session 79, Rook),
  Story 190 contract.
- Build spec: `docs/stories/190-touch-parity-pattern-session79.md`.
- Proof script: `dev/touch-parity-proof.py` (Story 189, Kai).
- Worked example: `website/games/saltline.html` `#pushBtn`
  (Story 188).
