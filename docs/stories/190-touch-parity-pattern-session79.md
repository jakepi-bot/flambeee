# Story 190: Touch-parity pattern doc (Session 79, P1)

**Status:** Ready for development (Session 79, 2026-12-02).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (docs rider in the Story 188 PR; cut first if time runs short).
**Assigned to:** **Riven** (docs rider in the 188 PR).
**Files touched:** new `docs/touch-parity-pattern.md` only. Zero website bytes: no change to any file under `website/`.
**Depends on:** `flambeee-team/design-handoff.md` Story 190 contract (Session 79, Rook); `flambeee-team/session-plan.md` scope and all ten jakebot binding constraints as assertions; red-anchor base `f20c9c3`; Story 188 (SALTLINE PUSH is the worked example); Story 189 (`dev/touch-parity-proof.py` is the normative proof reference). Merged as the docs rider inside the 188 PR.

## Context

The touch rule lives in nobody's file. Each game added its own touch path ad hoc, SALTLINE shipped with none, and the v0.63 blog counted eleven of twelve by eye. The next game will repeat this unless the rule is written where game 13's author must read it. This story writes that rule down with one honest row per game.

## Functional requirements

FR-1 (new pattern file, zero website bytes). New file `docs/touch-parity-pattern.md` only. No `website/` byte in the diff. The file states the rule: every game page must reach its declared core verb by touch at 375x667 and 320x568, proven by `dev/touch-parity-proof.py`.

FR-2 (12-row table). One row per game naming the core verb, the touch control, the proof check, and any UNPROVEN gap:

- 2048, swipe-merge, `touchstart`/`touchend` swipe on the board, tile matrix moves or merges after the swipe.
- Afterglow, tap-to-act, `touchstart` tap on canvas (start, then board), state leaves TITLE on start tap and board acts on board tap.
- Cinder, open-menu-row, delegated `click` on a menu row (name typed into the real `#promptInput`, soft-keyboard equivalent), menu advances or encounter state changes.
- Echo Rounds, stick-move-and-fire, touch layer stick drag plus FIRE plus START, START enters play, stick displacement above 0, FIRE decrements ammo by exactly 1.
- Empty Hands, choose-ending, real buttons for Start then an end choice, row or purse value changes after the end choice.
- Lightfare, pad-move, Start button then on-screen pad, player cell changes after a pad tap.
- Minesweeper, reveal-and-flag, tap plus long-press on a cell, tap reveals a cell and long-press sets a flag.
- SALTLINE, push-back, Start button then `#pushBtn` tap, `pushes` increases by exactly 1 after one PUSH tap.
- Simon, pad-press, pad `click` handlers, registered input count rises by 1 per pad tap (observable: tapped pad `.lit` or active styling plus round or player index).
- TRACE, draw-forge-move, `touchstart`/`pointerdown` draw plus forge plus on-screen pad, ink length above 0 after draw (UNPROVEN with reason if CDP touch draw cannot make ink).
- Typewreck, aim-and-fire, Start button then canvas tap, a shot is fired after the canvas tap.
- Wordfire, key-letters, on-screen `.key` buttons, the entered letter appears in the guess after key taps.

Any UNPROVEN cell names the reason and matches the harness report. A row is never dropped or softened to a pass.

FR-3 (forward correction). The doc states forward that the v0.63 "eleven of twelve" sentence was wrong and SALTLINE was the gap, and that v0.65.0 closes it. The Session 77 section of BLOG.md is unchanged (a new post may be prepended above it). The old post is never edited.

FR-4 (game-13 rule). The doc states the rule for game 13 and every future game: (1) declare the core verb by name before building touch input; (2) build the touch control (real buttons or touch/pointer handlers; canvas games use non-passive `preventDefault` touch paths that never summon pointer lock); (3) add the game leg to `dev/touch-parity-proof.py` with a tap budget, asserting state never prose; (4) no game ships or counts as touch-optimized until its leg PASSes at both viewports. A game that cannot be driven is marked UNPROVEN with a reason; UNPROVEN never blocks the other games and never reads as PASS.

FR-5 (44px floor is for new and edited controls). New and edited touch controls are at least 44x44 CSS px at both viewports (SALTLINE's PUSH is the first). The existing catalog is recorded, not resized: Wordfire keys 32x42, Minesweeper cells 34x34, 2048 button 97.6x32, Afterglow Start 70.1x39, Typewreck Start 148.7x39, Cinder input 334.6x34. A sub-44 existing control is a named ergonomics note for a future day, never a reason to resize the catalog inside this session.

FR-6 (Plan B). If the 188 PR must ship before the pattern doc is fully reviewed, in order: (1) merge the 12-row table with verbs, controls, proof checks, and UNPROVEN marks correct even if prose is spare; (2) follow with a docs-only touch-up PR before the release wave writes the v0.65.0 notes; (3) never cut the table or the game-13 rule to save time. Per the session cut order, 190 is cut before 188 and 189, never the reverse.

## Acceptance criteria (BDD, plain language)

1. Given `docs/touch-parity-pattern.md` on main after the 188 PR, when I open it, then it states every game reaches its declared core verb by touch at 375x667 and 320x568, proven by `dev/touch-parity-proof.py`.
2. Given the pattern doc, then it carries one row per game naming the core verb, the touch control, and the proof check, and any UNPROVEN cell names the reason and matches the harness report.
3. Given the pattern doc and the v0.65.0 writeup, then both state the v0.63 eleven-of-twelve sentence was wrong and SALTLINE was the gap, and the Session 77 section of BLOG.md is unchanged.
4. Given the game-13 section, then it states the four-step rule (declare the verb, build the control, add the leg with a tap budget, no touch-optimized claim until the leg passes at both viewports).
5. Given the 190 diff, then no file under `website/` changed.

## Design acceptance criteria (from Rook's contract, Story 190 section 190.8, observable only)

- Scenario: Rule is written where game 13 looks. Given `docs/touch-parity-pattern.md` on main after the 188 PR, when I open it, then it states every game reaches its declared core verb by touch at both viewports proven by `dev/touch-parity-proof.py`.
- Scenario: Twelve honest rows. Given the pattern doc, then it carries one row per game naming the core verb, the touch control, and the proof check, and any UNPROVEN cell names the reason and matches the harness report.
- Scenario: Forward correction present. Given the pattern doc and the v0.65.0 writeup, then both state the v0.63 eleven-of-twelve sentence was wrong and SALTLINE was the gap, and the Session 77 section of BLOG.md is unchanged (a new post may be prepended above it).
- Scenario: Zero website bytes. Given the 190 diff, then no file under `website/` changed.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to any file under `website/`); no `CACHE_VERSION` change and no precache-list change by this story (stays 25 entries); no new game, no new app, no FPS content, no controller work, no daily challenge, no GOTW admission, no `GAME_ORDER` change; no edit to the Session 77 BLOG.md section; no resizing of existing controls (the catalog is recorded, not resized); no change to any `dev/*` proof file, the poster, or any cron; no version tag, blog, Bluesky stage, website deploy, or release chain by this story.

## Proof required in the dev record

PROOF: doc merged in the 188 branch; check counts 4/4 (12 table rows one per game each naming the harness leg, 2 viewport columns referenced, 1 forward-correction paragraph, 1 game-13 rule block); cross-check 12/12 (each row verb and proof check matched against the Story 189 harness source by Quinn at story review; any verb mismatch is a blocking finding); `git diff --stat` shows zero `website/` bytes; pattern file non-empty with the table complete.
