# Story 180: Echo Rounds touch controls (Session 77, P0)

**Status:** Ready for development (Session 77, 2026-11-30).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (input parity; must ship).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/games/echo-rounds.html` only, plus the one-line `CACHE_VERSION` 38 to 39 bump in `website/sw.js` (shared with 181, same PR; 25 precache entries byte-identical). No other files.
**Depends on:** `flambeee-team/design-handoff.md` Section 1 (Session 77) and session-plan.md cut order; jakebot ruling A (Session 77 Echo Rounds parity day); prior decisions referenced and not reopened (GOTW rotation 002, FPS input gate 003, play counter pattern).

## Context

Echo Rounds is the catalog's only first-person shooter and it is unplayable on phones. At 375x667 with touch, the canvas renders at 351x220 CSS with zero button elements; a tap starts the round but a real 120 px finger drag changes nothing (yaw, pitch, player, shots all fixed), while a synthetic mouse drag looks fine. A phone player is invited in, the round starts, and then they cannot move, aim, or fire. This story adds additive touch input: a left-zone virtual stick moves, a right-zone drag looks, an on-screen FIRE control fires, and a start/advance button replaces Space/click on touch. Touch never requests pointer lock. All keyboard, gamepad, and pointer-lock handlers and constants stay byte-identical.

## Functional requirements

FR-1 (additive only). Touch is a new input source. No existing state is removed and no existing transition is re-routed. The handlers `keydown`, `keyup`, `mousemove`, `pointerlockchange`, `pointerlockerror`, canvas `mousedown`, `gamepadconnected`/`gamepaddisconnected`, `pollPad`, `applyLook`, `applyMove`, `dz`, and `clearHeld` behavior for keyboard/pad stay byte-identical to base d2632b8. `inputMode` gains one value, `touch`, set only on a handled touchstart. Frozen constants (byte-identical, never tuned here): `MOVE_SPEED` 180, `MOUSE_SENS` 0.0025 rad/px, `ARROW_YAW_RATE` 1.8 rad/s, `ARROW_PITCH_RATE` 1.2 rad/s, `PAD_DEADZONE` 0.15, `PAD_YAW_RATE` 2.5 rad/s, `PAD_PITCH_RATE` 1.8 rad/s, `PAD_TRIGGER_THRESHOLD` 0.25, `PITCH_MAX` 1.2 rad, `FIRE_COOLDOWN_MS` 150 ms.

FR-2 (tap to start, never locks). A canvas tap on TITLE, WIN, LOSE, or TRANSITION starts the run (`startRun()`) or advances (`advanceTransition()`), sets `inputMode` to `touch`, and calls `preventDefault()` so no synthetic `mousedown` follows. No touch path calls `requestPointerLock`. Touch works whether or not pointer lock is held and never requests or exits lock.

FR-3 (stick moves at walking parity). A `touchstart` in the left 45 percent of the canvas records an origin; moves clamp to `STICK_RADIUS_PX` 56, ignore deflections under `STICK_DEADZONE_PX` 12, and drive movement at full `MOVE_SPEED` through the existing per-frame step (keyboard math untouched). Release or cancel zeroes the vector. A full-deflection 1 s hold travels about 180 world units (4.5 cells of 40).

FR-4 (drag looks with touch gain). A `touchstart` in the right 55 percent of the canvas records a last point; each move applies `TOUCH_LOOK_SENS` 0.0042 rad/px (`yaw += dx * 0.0042`, `pitch -= dy * 0.0042`) through the existing `clampLook()` (PITCH_MAX 1.2, yaw wrap). A 120 px drag turns about 0.50 rad; a full-width swipe stays under a quarter turn (1.47 rad at 351 px, 1.24 rad at 296 px).

FR-5 (FIRE repeats on hold through the same gate). Tapping the FIRE button calls `fire()` once and arms a repeat timer at `FIRE_REPEAT_MS` 150 ms; release disarms. Every repeat goes through `fire()`, so the existing cooldown, ammo decrement, reveal, and lit gate apply unchanged. Hold 1 s fires at most 7 to 8 shots, bounded by the same gate desktop clicks use and the 40-round budget.

FR-6 (start/advance button). One DOM button below the canvas follows state: TITLE `START`, TRANSITION `NEXT ROOM`, WIN/LOSE `PLAY AGAIN`, RUN `RUNNING` (disabled, no-op). Touch on it never locks and never fires. START and FIRE are real `button` elements with `click` handlers, so keyboard and assistive activation work (touchstart suppression must never be the only activation path).

FR-7 (exact user-facing copy, normative, plain ASCII). Buttons: `START`, `NEXT ROOM`, `PLAY AGAIN`, `RUNNING`, `FIRE`. Touch hint line (replaces the WASD paragraph on touch): `Left stick moves. Drag right side to look. FIRE shoots.` Touch status strings (at most 40 chars each): `Tap START to play.` / `Room {n} of 3. {c} of 15 cleared.` / `Room clear. Tap NEXT ROOM.` / `RUN CLEAR. Every echo answered.` / `OUT OF LIGHT. {reason}.` Canvas overlay on touch TITLE: `Tap to enter the dark room.` (desktop string byte-identical otherwise).

FR-8 (layout, no scroll). Canvas keeps desktop CSS (width 100 percent, backing store 960x600). Controls row below the canvas holds START/NEXT (195 px at 375x667, 170 px at 320x568) and FIRE (144 px at 375x667, 116 px at 320x568), row height 48. Vertical budgets: 538 of 667 at 375x667 (129 margin), 542 of 568 at 320x568 (26 margin). Every touch target is at least 44 px on both axes; no hover dependence; no new dependency; no network after load. Plan B if 320x568 overflows on real font metrics: shorten the tagline to one line, then drop the hint line, then shrink buttons to 44 high. Never shrink the canvas, never overlay controls on it, never use fixed positioning.

FR-9 (edge cases). A fourth concurrent touch is ignored; tracked fingers keep their roles if they slide zones. `touchcancel`/`pointercancel` act as release. Resize or orientation change clears tracked touches; the round keeps running. Touches tracked at TRANSITION start clear; only NEXT ROOM counts during TRANSITION. `SUPPRESS_MOUSE_MS` 500 ms is the latch window the harness uses to assert no mouse-path side effect. Every touchstart listener is non-passive and calls `preventDefault()`.

FR-10 (cache bump). `website/sw.js` `CACHE_VERSION` 38 to 39, exactly one line, 25 precache entries byte-identical. Same PR and same single bump as 181.

## Acceptance criteria (BDD, contract-verbatim where numbers/copy are concerned)

1. Given the game at TITLE on a touch phone, when the player taps the canvas, then the round starts, `inputMode` reads `touch`, and pointer lock was never requested.
2. Given a running round, when the player pushes the stick to full deflection for 1 s, then the player moves 150 to 210 world units in the stick direction, and releasing the stick stops movement within 200 ms.
3. Given a running round, when the player drags 120 px horizontally in the look zone, then yaw changes 0.40 to 0.60 rad in the drag direction, and vertical drags keep pitch inside +-1.2 rad.
4. Given a running round with ammo A, when the player taps FIRE, then shots rise by 1, ammo reads A minus 1, and a reveal is showing; holding FIRE 1 s fires at most 8 shots total.
5. Given a touch tap that started the round, when 500 ms pass, then shots are still 0, ammo is still full, and `inputMode` is not `mouse`.
6. Given viewport 375x667 or 320x568 with touch, when the page renders, then scrollY is 0, the document fits the viewport height, and every button is at least 44 px on both axes.
7. Given the shipped file against base d2632b8, when compared, then the frozen handlers and constants of FR-1 match byte for byte, and keyboard move, arrow look, mouse drag look, pointer lock, and synthetic pad legs all pass at desktop thresholds.

## Out of scope

OUT OF SCOPE: no change to any frozen handler or constant in FR-1; no pointer lock on any touch path; no new rooms, targets, weapons, scoring, or timers (no FPS content); no controller work; no GOTW admission and no `GAME_ORDER` change; no reordering and no promotion language; no new game, no new app, no version tag, no blog, no Bluesky, no deploy; no change to `dev/echo-fps-proof.py` thresholds, `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron.

## Proof required in the dev record

PROOF: live run of the Story 183 harness in a real browser with emulated CDP touch at 375x667 and 320x568 (tap-start, stick move of at least one cell-equivalent, drag look, fire with ammo drop and reveal, at least one lit target cleared, scrollY 0, zero overflow, zero page errors), the desktop regression legs green at desktop thresholds, the frozen-span byte check against base d2632b8, and the additive check (touch drag changes no shots/ammo through the mouse path). Report the artifact path on its own line; no green summary without it.

## Notes

Normative source is contract Section 1 (1.1 states/transitions, 1.2 formulas/units, 1.3 tuning table with `TOUCH_LOOK_SENS` 0.0042 rad/px, `STICK_RADIUS_PX` 56, `STICK_DEADZONE_PX` 12, `FIRE_REPEAT_MS` 150 ms, 1.4 layout rectangles, 1.5 edge cases, 1.6 copy, 1.7 Plan B, 1.8 BDD, 1.9 determinism rationale).
Cut order: this story must ship; 182 cuts first, then the 181 screenshot asset. Same PR and same single cache bump as 181.
