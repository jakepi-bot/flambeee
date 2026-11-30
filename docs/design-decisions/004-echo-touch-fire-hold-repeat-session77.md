# 004 - Echo Rounds touch fire repeats on hold, Session 77 (2026-11-30)

Date: 2026-11-30. Session: 77 (Echo Rounds parity day). Status: accepted.
Stories: 180 (Riven), 183 (Kai). Contract: `flambeee-team/design-handoff.md`, Section 1.2 and 1.8.

## Context

Story 180 adds additive touch controls to `website/games/echo-rounds.html`. Every
desktop shot is a discrete action: a left click through the canvas `mousedown`
handler, or an F press through `keydown`. Neither path auto-repeats, and
`FIRE_COOLDOWN_MS` 150 ms gates both.

A touch fire control has two defensible behaviors. Tap-only mirrors desktop
parity exactly: one touch, one shot. Hold-repeat mirrors the mobile shooter
convention: the button fires while held, bounded by the same gate.

## Decision

FIRE repeats while held at `FIRE_REPEAT_MS` 150 ms, and every repeat call goes
through the unchanged `fire()` function. The existing `FIRE_COOLDOWN_MS` gate,
ammo decrement, reveal, and lit-target predicate therefore apply unchanged.

## Rationale

- Mobile ergonomics: a 48 px button tapped six times per second is a worse
  control than a held button at the same cadence, and the desktop player loses
  nothing because the desktop path is untouched.
- The cost is already bounded: 1000 / 150 = 6.67 shots per second at most, and
  the run carries 40 ammo across 180 s. A one-second hold costs at most 7 rounds,
  identical to seven fast desktop clicks.
- Tap-only would make touch strictly worse at the same maze with no compensating
  desktop benefit.

## Revisit condition

If touch clear times beat the desktop distribution on the same fixed layouts
(3 rooms, 4/5/6 targets), or if the 150 ms repeat produces double-fire on a
device, remove `FIRE_REPEAT_MS` and ship tap-only. That is a one-line change in
the touch block and no other contract change. The Story 183 harness owns the
evidence.

## Code impact

`website/games/echo-rounds.html` touch block only. No frozen constant changes.
`website/sw.js` `CACHE_VERSION` 38 to 39, one line.
