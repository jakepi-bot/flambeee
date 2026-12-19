# Story 243: Echo Rounds pause state (Session 96, P0)

**Status:** Ready for development (Session 96, 2026-12-19).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 1).
**Priority:** P0, user-visible.
**Assigned to:** **Riven** (frontend, single file build; Stories 243 and 244 ship in Riven's ONE dev PR).
**Files touched:** `website/games/echo-rounds.html` ONLY (Riven never edits `dev/`, `website/sw.js`, `docs/`, or any other website file).
**Depends on:** `flambeee-team/design-handoff.md` Session 96 section 1 (Rook, binding, subsections 1.1 through 1.10); `flambeee-team/session-plan.md` Session 96 (jakebot ruling C, scope decision item 1); base `107a06c` (Session 95 release; HEAD == origin/main). Story 244 (same PR) and Story 245 (Kai verification) follow from this one. Release target: v0.75.0 only if the slice lands as a working playable artifact.
**Hardware caveat:** The physical gamepad gate stays **OPEN-BLOCKED-ON-HARDWARE** (decision 003). No hardware claim may appear anywhere. The only allowed wording is verbatim: `Controller support is new and unverified on physical hardware.`

## Summary

Echo Rounds is the shipped FPS (`website/games/echo-rounds.html`, 1,386 lines). Session 96 completes its controller code path under jakebot ruling C (FPS web viability Phase 1, translated to the controller-complete Echo Rounds slice in decision 028). This story adds a real pause sub-state of RUN, reachable from keyboard `P` and pad Start (standard button index 9): the run clock freezes exactly, held input clears, pointer lock releases, and nothing in the world advances while paused. One new status string (`Paused. P or Start to resume.`), two new read-only probe getters (`paused`, `pausedMs`), no new gameplay constant, no tuning change.

## Scope / functional requirements

FR-1 (model and invariants, exact, contract section 1.1). `paused` is a boolean sub-state of RUN. The underlying state machine TITLE / RUN / TRANSITION / WIN / LOSE is unchanged; `paused == true` means RUN is suspended. Three invariants, all asserted by the harness:

- **I1:** `paused` and `transitionActive` are never both true. Pause is refused during TRANSITION, and `enterTransition()` is unreachable while paused (fire() is gated, the expiry branch is skipped, Space/Enter/A/canvas and touch primary actions are gated).
- **I2:** `paused` and `over` are never both true. `endRound()` is unreachable while paused for the same reasons, and defensively clears `paused` if ever called.
- **I3:** `paused` is false whenever `started` is false (pause is refused on TITLE; `startRun()` resets it).

Validity predicates, each evaluated with a single `performance.now()` read (`now`) used for both the predicate and the timestamp:

```
canPause(now)  = started && !over && !transitionActive && !paused && activeMs(now) < RUN_MS
canResume(now) = paused
```

FR-2 (transition table, exact, contract section 1.1). Every row is exhaustive for the pause feature:

| From | Input | To | Effect (exact) |
|---|---|---|---|
| RUN, not paused, `canPause` true | `keydown` `KeyP` with `e.repeat` false | PAUSED | `paused := true; pausedAt := now`; clear intent input (`keys = {}`, `clearTouches()` which stops the touch FIRE interval); `document.exitPointerLock()` if `document.pointerLockElement === canvas`; `updateStatus()` renders `Paused. P or Start to resume.`; no `inputMode` change |
| RUN, not paused, `canPause` true | pad button 9 rising edge (`pressed || value > 0.5`, latched by `startHeld`) | PAUSED | identical to the KeyP row; `inputMode` unchanged |
| PAUSED | `keydown` `KeyP` with `e.repeat` false | RUN | `pausedMs += now - pausedAt; paused := false; pausedAt := 0`; clear intent input again (`keys = {}`, `clearTouches()`); `updateStatus()` re-evaluates the precedence table of section 2.2; no pointer lock is requested (the player clicks to re-lock); clock continues from remaining time, never restarts |
| PAUSED | pad button 9 rising edge (requires a prior release; `startHeld` mirrors physical state every poll) | RUN | identical to the KeyP resume row |
| TITLE / TRANSITION / WIN / LOSE | `KeyP` or pad button 9 edge | unchanged | ignored entirely: no state, no status, no counter changes |
| PAUSED | `KeyF` (any repeat), `Space`, `Enter`, `KeyR`, arrows, WASD | PAUSED | ignored: arrows, Space and Enter still call `preventDefault()` (no page scroll); no key is stored in `keys`; no `inputMode`, no `lookEvents`, no `fire()` |
| PAUSED | canvas `mousedown` | PAUSED | ignored before any state write: no `inputMode`, no `requestLock()`, no `startRun()`, no `fire()` |
| PAUSED | `mousemove` | PAUSED | ignored before any state write: no look, no `lookEvents`, no `inputMode` |
| PAUSED | touch on canvas, FIRE button, or START button | PAUSED | consumed with `preventDefault()`/`stopPropagation()` as shipped; no tracking, no `touchStarts++`, no `inputMode`, no `fire()`, no `touchPrimaryAction()` |
| PAUSED | frame loop | PAUSED | `pollPad(dt)` still runs (latch mirror, connect/disconnect, status); `applyLook`, `applyTouchMove`, `applyMove`, transition advance, timer expiry and `updateTime` are all skipped; one frozen frame is drawn per rAF; rAF keeps running |
| PAUSED | `blur` / `visibilitychange` hidden | PAUSED | `clearHeld()` runs as shipped; pause persists; no auto-resume on refocus |
| PAUSED | `startRun()` or `endRound()` (unreachable while paused; defensive) | fresh RUN / END | `startRun()`: `paused := false; pausedAt := 0; pausedMs := 0` alongside the existing `frozenMs = 0`. `endRound()`: `paused := false; pausedAt := 0`; `pausedMs` keeps the run's accumulated value until the next `startRun()` |
| any | pad connect / disconnect while paused | unchanged | `padMsg`/`padMsgAt` update; the pause line still renders (row 1 of 2.2); after resume the pad line renders only if still fresh |

FR-3 (edge-latch rule, binding, contract section 1.1). The pad edge latches `triggerHeld`, `startHeld`, `aHeld` mirror the physical pad state on every `pollPad()` in every state, including while paused (this is also shipped behavior for `triggerHeld`). `clearHeld()` may zero them at the pause instant, but the next completed poll re-mirrors them before any resume can occur. Consequences, all required:

- Start held through the pause press does not resume (one edge, one toggle; release then press resumes).
- Trigger held through pause fires no shot on resume; the player must release and re-press.
- Button A held through pause produces no phantom start edge.
- Physically-held keyboard keys do not re-register during pause (nothing is stored while paused); after resume a still-held key re-registers through its own repeat `keydown` (normal browser behavior), a released key never re-registers, so nothing sticks.
- A touch held through pause is not re-tracked after resume (the player re-touches). This matches the shipped TRANSITION rule (`enterTransition` calls `clearTouches()`).

Keyboard edge rule: the `keydown` handler ignores `e.repeat` for `KeyP` (OS auto-repeat can never double-toggle) and, while paused, stores no keys at all, so auto-repeat cannot repopulate `keys`.

FR-4 (pause-at-zero race and timer-expiry ordering, exact, contract section 1.2). Within `step(now)`, in this order:

1. `pollPad(dt)` runs. A pad Start edge may set `paused` only if `canPause(now)` holds.
2. If `paused` is now true: skip `applyLook`, `applyTouchMove`, `applyMove`, the transition-advance branch, the timer-expiry check and `updateTime`; draw the frozen frame; schedule the next rAF.
3. If not paused: the shipped order runs unchanged, including the expiry check `activeMs(performance.now()) >= RUN_MS` with its existing J9 E2 precedence (a room clear resolved on the expiry frame wins, else LOSE `timer`).

Keyboard `KeyP` arrives between frames and uses the same `canPause` predicate with its own single `performance.now()` read, so both input sources behave identically regardless of event timing.

Race rule (binding): expiry wins the tie. A pause edge is refused when `activeMs(now) >= RUN_MS` at the moment the edge is evaluated; the run then resolves on the next frame through the shipped expiry branch. A pause edge evaluated while `activeMs(now) < RUN_MS` is accepted and freezes the remaining time exactly as computed; there is no minimum-remaining requirement (a player who pauses with 1 ms left keeps 1 ms, which is inherent to a paused single-player run with no leaderboard). A run can therefore never lose time to pause, and never dodge an expiry it already reached: total active time before resolution always reaches `RUN_MS`.

FR-5 (formulas with units, exact, contract section 1.3). All quantities in milliseconds unless noted. `now` is a `performance.now()` reading taken once per evaluation.

| Quantity | Formula | Units |
|---|---|---|
| Pause capture | `paused := true; pausedAt := now` | ms epoch (performance clock) |
| Paused accumulation | on resume: `pausedMs := pausedMs + (now - pausedAt)`; `pausedMs` is 0 until the first resume and resets to 0 in `startRun()` | ms |
| Live paused delta | `pausedDelta(now) = paused ? (now - pausedAt) : 0` | ms |
| Transition delta (unchanged) | `transDelta(now) = transitionActive ? (now - transEnterAt) : 0` | ms |
| Run clock (new term in bold) | `activeMs(now) = 0` if `!started`; else `max(0, now - startAt - frozenMs - pausedMs - pausedDelta(now) - transDelta(now))` | ms |
| Remaining time | `secLeft(now) = over ? endSecLeft : max(0, ceil((RUN_MS - activeMs(now)) / 1000))` (unchanged form) | s |
| Used time | `secUsed(now) = over ? endSecUsed : activeMs(now) / 1000` (unchanged form) | s |
| Clock freeze while paused | `activeMs` is constant for all `now` while `paused` is true, because `now - pausedDelta(now) = pausedAt` | ms, delta 0 |
| Play clock (world timing) | `playNow(now) = now - pausedMs - pausedDelta(now)` | ms, wall origin minus total pause |
| Fire cooldown | fire allowed iff `playNow - lastShotAt >= FIRE_COOLDOWN_MS` (150 ms); `lastShotAt` is captured in play time | ms |
| Reveal ring | `visibleUntil = playNow + REVEAL_MS` (600); ring drawn while `playNow < visibleUntil` | ms |
| Pulse boost | `litBoostUntil = playNow + PULSE_TTL` (500) | ms |
| Light cycle | `litAt(t, playNow)` / `litNow(t, playNow)`: the `now - startAt` term of the shipped `litAt()` is evaluated at `playNow` | ms |
| Timer expiry | `activeMs(now) >= RUN_MS`, evaluated only when `started && !over && !transitionActive && !paused` | ms |

Two clocks, stated plainly: the run clock (`activeMs`, drives the timer, `secLeft`, `TIME_BONUS`) excludes TRANSITION and pause time; the play clock (`playNow`, drives the light cycle, reveal, pulse boosts and the fire cooldown) excludes pause time only, so TRANSITION behavior is byte-identical to base. With `pausedMs == 0` (a run with no pause) both clocks reduce exactly to the shipped expressions; every shipped proof leg must stay green unchanged.

Observable freeze guarantees while paused, all required: `activeMs` delta 0; `secLeft` unchanged; `target(i).lit` unchanged across samples; the reveal ring does not advance; a primed pulse does not expire; the fire cooldown does not tick. Pausing therefore cannot skip a DARK window, wait out a reveal, or burn a prepared pulse; it buys thinking time only.

FR-6 (readable-state spec, behavior only, contract section 1.4; Palette owns appearance).

- The status line `Paused. P or Start to resume.` is the contract's pause carrier and must be present in `#status` for the whole pause on every device class.
- Any additional pause overlay Riven and Palette add is optional and must be readable without color alone (Session 95 rule). The canvas keeps drawing the frozen frame; no new button, no new control, no layout rule change.
- Touch controls while paused: `#touchStartBtn` stays label `RUNNING` and disabled (the shipped `started` branch of `renderTouchControls()`); `#touchFireBtn` stays visible and inert.

FR-7 (probe additions, additive only, contract section 1.5). Two new read-only getters on `window.__echo`, no other probe change:

| Member | Returns |
|---|---|
| `paused` | boolean, true exactly while the pause sub-state is active |
| `pausedMs` | number, accumulated paused milliseconds for the current run; 0 on TITLE before any run; resets to 0 in `startRun()`; retains its value after `endRound()` until the next run |

Every pre-existing member keeps its name, type and semantics; `version` stays `'128'`; no setter or control method is added (a write to either new getter must not change game state).

FR-8 (tuning constants table, exact, contract section 1.6). Single file for every row: `website/games/echo-rounds.html`. "Frozen" means min = max = default: any deviation is a new contract with Rook, not a tuning decision.

| Name | Default | Min | Max | Single location |
|---|---|---|---|---|
| `PAUSE_LINE` (new string constant) | `Paused. P or Start to resume.` | n/a (string, exact) | n/a (string, exact) | constants block, next to `DENIED_LINE`/`CONNECT_LINE` |
| Pause key | `KeyP` (non-repeat) | n/a | n/a | `keydown` handler |
| Pause pad button | standard index 9 | 9 | 9 (frozen) | `pollPad()` |
| `RUN_MS` | 180000 | 180000 | 180000 (frozen; `?time=` is a labeled instrument for named legs only) | `RUN_MS` line, constants block |
| `RUN_AMMO_BUDGET` | 40 | 40 | 40 (frozen) | `RUN_AMMO_BUDGET` line |
| `FIRE_COOLDOWN_MS` | 150 | 150 | 150 (frozen) | constants block |
| `TRANSITION_MS` | 2500 | 2500 | 2500 (frozen) | constants block |
| `PAD_DEADZONE` | 0.15 | 0.15 | 0.15 (frozen; also the shipped axis threshold used by `dz()`) | constants block |
| `LIT_MS` / `DARK_MS` / `PULSE_TTL` / `REVEAL_MS` | 1400 / 1400 / 500 / 600 | frozen | frozen | constants block |
| Probe `paused` | `false` | read-only | read-only | `window.__echo` |
| Probe `pausedMs` | `0` | `>= 0`, read-only | read-only | `window.__echo` |

No new numeric gameplay constant exists in Story 243 by design.

FR-9 (edge cases and failure modes, exact, contract section 1.7).

Edge cases (each has an acceptance scenario in the design block below):

- Pause at the expiry boundary: refused when `activeMs >= RUN_MS`; the shipped expiry branch resolves the run that same frame (section 1.2).
- Held `KeyP` (OS auto-repeat) and held pad Start: exactly one toggle per physical press; release and press again toggles back.
- Pause while pointer lock is mid-acquisition: a pending request may still land; look input stays disabled until resume (mousemove gated), the pause line stays rendered (row 1), and resume leaves the player locked with `LOCKED_LINE` once `updateStatus()` re-evaluates.
- Pad disconnect while paused: pause line still shows; after resume the disconnect line shows (freshness rules of 2.2 apply on touch-capable devices).
- Tab hidden or window blurred while paused: `clearHeld()` runs, pause persists, no auto-resume, no expiry while paused.
- Double-tap `P` quickly: pause then immediate resume; `pausedMs` accumulates the tiny span; clock continuity preserved.
- `P` pressed in the same burst as Space that starts the run: run starts, then pauses; legal (`canPause` holds).
- Start button pressed on TITLE, WIN, LOSE or during TRANSITION: ignored (Start never starts or advances a run; A, Space, Enter, click and touch START keep those jobs).
- Non-standard pad mapping: button 9 pause works with the same index (decision 003 indices hold for non-standard layouts); the ` non-standard layout.` suffix rule of 2.2 still applies.
- Reload mid-pause: nothing persists (no pause storage); a fresh load is TITLE with `paused` false and `pausedMs` 0.
- `?ammo=` / `?time=` instruments: unaffected; pause works under both.

Failure modes and their guards:

- Clock drift across pause (paused time double-counted or dropped): single accumulation formula of 1.3, single `performance.now()` read per action; harness samples `secLeft`/`activeMs` at 100 Hz across pauses with a 25 ms tolerance.
- Pause-at-zero exploited to dodge a loss: the `canPause` race term; harness `pause-04` drives the final second and requires 12/12 LOSE `timer` resolutions.
- Phantom shot or movement on resume: edge-latch mirror rule of 1.1; harness asserts shots and position unchanged across resume with trigger and stick held.
- Stale pause leaking into a new run: `startRun()`/`endRound()` reset lines; probe assertions after every restart.
- Status line clobbered during pause (pointerlockchange clears `padMsg` and calls `updateStatus()`): row 1 precedence; harness holds a pause 1.5 s across a lock release and re-reads the exact pause string.
- Auto-refill of `keys` by key repeat during pause: no storage while paused; harness holds W through a 2 s pause and requires position delta 0 while paused and no movement for 500 ms after resume with the key released during pause.
- Light cycle or reveal advancing while paused (screen looks alive): play clock of 1.3; harness samples `target(i).lit` every 100 ms across a 1.5 s pause and requires identical flags.

FR-10 (balance rationale and simulation plan, exact, contract section 1.10). Rationale: pause is a breather, not a skip. Every clock the player feels is frozen by the same pause term, so pause cannot buy active time (run clock), a DARK window skip or a reveal wait-out (play clock), or a burned pulse. Scoring derives only from `activeMs` and run facts, and no run competes on wall time (no leaderboard, no daily tie), so unlimited thinking time costs nothing and gains nothing measurable. The only economy touched is patience.

Simulation plan (three tiers; tiers A and B are in the default harness path, tier C is opt-in behind `--balance` on `dev/echo-fps-proof.py`):

| Tier | What | Seeds / schedule | Run count | Pass thresholds |
|---|---|---|---|---|
| A, `pause-03-clock-freeze` | exact freeze across mixed `P` and Start pauses of 700/1500/2500 ms, sampled at 100 Hz | deterministic schedule, no seed | 3 runs x 10 cycles = 30 cycles | `pausedMs` within +/- 25 ms of wall pause duration 30/30; `secLeft` delta 0 at 30/30; position delta 0 at 30/30; zero frames where `activeMs` advanced while paused |
| B, `pause-04-race-at-zero` | pause spam in the final 2 s of a `?time=5` run | deterministic, no seed | 12 runs | 12/12 resolve lose/timer with `activeMs` in `[RUN_MS, RUN_MS + 50]` and `paused` false at the end |
| C, `balance-02-pause-neutrality` | full round with three scripted 2 s pauses at 25/50/75 percent active time vs the same-seed no-pause control; state-driven aim (aim at current target, wait for lit) with seeded look jitter | mulberry32(seed) aim jitter, seeds 1..12 | 24 runs (12 paused + 12 control), `?time=45` | outcome identical in >= 11/12 seed pairs; abs(runScore delta) <= 150 in >= 10/12; abs(ammoLeft delta) <= 2 in >= 10/12 |

Wall budgets: default path adds about 4 minutes (tiers A and B use short `?time` instruments); `--balance` is bounded at 1800 s. If tier C misses a threshold, that is a design finding for Rook before merge, not a harness number to loosen. Plan B for the balance work: tier C seeds drop 12 to 6 (thresholds scale to >= 5/6 and >= 4/6); tiers A and B are never cut.

## BDD scenarios

**Scenario 1: P pauses and releases the pointer lock.**
Given a run in progress with pointer lock active, when the player presses `P` once, then `window.__echo.paused` reads true, `#status` reads exactly `Paused. P or Start to resume.`, `document.pointerLockElement` is null and `locked` is false.

**Scenario 2: Held W produces no movement while paused.**
Given paused with the W key physically held from before the pause, when the game runs for 2.0 s while paused, then `player.x`/`player.y` and `moveSteps` do not change and no shot is fired.

**Scenario 3: Clock and light cycle freeze exactly.**
Given paused, when 1500 ms of wall time passes, then `secLeft` is unchanged, `pausedMs` increased by 1500 +/- 25 ms, and `target(i).lit` sampled every 100 ms is identical for every uncleared target throughout.

**Scenario 4: All inputs are inert while paused.**
Given paused, when the player clicks the canvas, moves the mouse, presses F, taps the canvas, or holds the FIRE button, then `ammoLeft`, `shots`, `lookEvents` and `player` are all unchanged.

**Scenario 5: Trigger held through pause fires no shot on resume.**
Given paused with the right trigger held down, when the player resumes, then `shots` stays unchanged for at least 300 ms after resume.

**Scenario 6: Resume continues the remaining time exactly.**
Given paused, when the player presses `P` again (or releases and presses pad Start), then `paused` is false, `pausedMs` keeps its accumulated value, `secLeft` equals the exact pre-pause value, and movement, look and fire work again.

**Scenario 7: Pause at expiry is refused (expiry wins the tie).**
Given a run whose clock has already reached `RUN_MS`, when `P` or pad Start is pressed, then the pause is refused, `paused` stays false, and the round resolves on that frame with `outcome` lose and `loseReason` timer.

**Scenario 8: Repeated variable instruments still end on active time.**
Given a run via the `?time=5` instrument, when the player pauses and resumes three times before expiry, then the round still ends LOSE timer with `secUsed` at expiry within 100 ms of 5 s and wall duration extended by exactly the paused spans.

**Scenario 9: Pause inputs are ignored outside RUN.**
Given TITLE, WIN or LOSE, when `P` or pad Start is pressed, then nothing changes: `paused` false, `pausedMs` 0 (TITLE) or unchanged (end), status string unchanged.

**Scenario 10: Pad disconnect while paused keeps the pause line.**
Given paused and a pad disconnect, when the status is read, then the pause line still renders; after resume the disconnect line renders (and on a touch-capable device it ages out after `PAD_STATUS_MS` per 2.2).

**Scenario 11: A new run starts unpaused.**
Given a fresh page load and a run started after a previous paused run ended, when probed, then `paused` is false and `pausedMs` is 0 at TITLE and after `startRun()`.

**Scenario 12: Probe is additive and read-only.**
Given the probe surface compared against base `107a06c`, when every pre-existing `window.__echo` member is read, then names, types and values match base for the same game facts, `version` is still `'128'`, and `paused`/`pausedMs` are read-only (assigning to them changes no game state).

**Scenario 13: No-pause behavior is unchanged.**
Given a no-pause full run at 1280x800 on the changed head, when compared to the base behavior, then the timer, scoring, lit gate and status strings are unchanged (regression: the existing `echo-fps-proof` and `echo-touch-proof` desktop legs stay green with no threshold edits).

## Acceptance criteria

- **AC-1.** PAUSED is a sub-state of RUN only: `canPause(now) = started && !over && !transitionActive && !paused && activeMs(now) < RUN_MS`; invariants I1, I2, I3 hold (never paused with transitionActive, never paused with over, never paused on TITLE). Pause inputs on TITLE, TRANSITION, WIN and LOSE change nothing.
- **AC-2.** Both toggles work: keyboard `KeyP` (non-repeat) and pad Start button index 9 rising edge (latched by `startHeld`, mirroring physical state every poll). One physical press, one toggle; held Start or held `KeyP` never re-toggles.
- **AC-3.** On pause: `pausedAt := now`; held input cleared (`keys = {}`, `clearTouches()` stopping the touch FIRE interval); pointer lock released when locked; `#status` reads exactly `Paused. P or Start to resume.` on every device class; no `inputMode` change.
- **AC-4.** While paused: `activeMs` delta 0 exactly; `secLeft` unchanged; `target(i).lit` identical across samples; reveal ring does not advance; primed pulse does not expire; fire cooldown does not tick; no movement, look, fire, touch move/fire, transition advance, canvas click effect, mousemove effect, or timer expiry; `ammoLeft`, `shots`, counters and room state unchanged.
- **AC-5.** On resume: `pausedMs += now - pausedAt; paused := false; pausedAt := 0`; held input cleared again; status re-evaluates the section 2.2 precedence table; no pointer lock is requested; the run clock continues from the remaining time and never restarts; `secLeft` equals the exact pre-pause value.
- **AC-6.** Race rule: a pause edge with `activeMs(now) >= RUN_MS` is refused and the round resolves lose/`timer` on the next frame; a pause edge with `activeMs(now) < RUN_MS` is accepted with no minimum-remaining requirement. Total active time before resolution always reaches `RUN_MS`.
- **AC-7.** No phantom input: trigger held through pause fires no shot on resume for at least 300 ms (release and re-press required); stick held through pause produces no movement; button A held through pause produces no phantom start; keys held through pause store nothing and a key released during pause never re-registers; a touch held through pause is not re-tracked after resume.
- **AC-8.** `startRun()` resets `paused := false; pausedAt := 0; pausedMs := 0` alongside `frozenMs = 0`; `endRound()` defensively clears `paused`/`pausedAt` and keeps `pausedMs` until the next `startRun()`; `pausedMs` is 0 on TITLE before any run.
- **AC-9.** Probe: `paused` (boolean) and `pausedMs` (number, >= 0) are read-only getters on `window.__echo`; every pre-existing member keeps its name, type and semantics; `version` stays `'128'`; no setter or control method is ever added.
- **AC-10.** Constants frozen per FR-8: `RUN_MS` 180000, `RUN_AMMO_BUDGET` 40, `FIRE_COOLDOWN_MS` 150, `TRANSITION_MS` 2500, `PAD_DEADZONE` 0.15, `LIT_MS`/`DARK_MS`/`PULSE_TTL`/`REVEAL_MS` 1400/1400/500/600; `PAUSE_LINE` equals `Paused. P or Start to resume.` exactly; pause key `KeyP`; pause pad button index 9. Any deviation is a new contract with Rook.
- **AC-11.** Verification plan: `pause-01-keyboard-toggle`, `pause-02-pad-start-toggle`, `pause-03-clock-freeze` (30/30 cycles within +/- 25 ms), `pause-04-race-at-zero` (12/12 lose/timer), `pause-05-probe-additive` (Story 245) all PASS; tiers A and B thresholds of FR-10 hold in the default path; existing `echo-fps-proof` check-00 to check-10 and `echo-touch-proof` desktop legs stay green with no threshold edits apart from the Story 245 frozen-span re-baseline. Tier C (`balance-02-pause-neutrality`, `--balance`): outcome identical >= 11/12, score delta <= 150 >= 10/12, ammo delta <= 2 >= 10/12. Any single miss = not green; a missed tier C threshold is a design finding for Rook, never a loosened number.
- **AC-12.** Culture and scope: plain punctuation, exact numbers, no em dashes, no PII; the sentence `Controller support is new and unverified on physical hardware.` is the only hardware wording and the gate stays OPEN-BLOCKED-ON-HARDWARE; zero bytes outside `website/games/echo-rounds.html` for this story (Story 244 shares the file in the same PR; Story 245 owns `dev/` and `website/sw.js` line 21).

## Design acceptance criteria (Rook, observable BDD, contract section 1.9, kept separate)

These are Rook's design acceptance criteria from contract section 1.9, copied as observable scenarios. They are distinct from the functional criteria above. Rook reviews the build against these; Scout turns them into test cases.

- Given a run in progress with pointer lock active, when the player presses `P` once, then `window.__echo.paused` reads true, `#status` reads exactly `Paused. P or Start to resume.`, `document.pointerLockElement` is null and `locked` is false.
- Given paused with the W key physically held from before the pause, when the game runs for 2.0 s while paused, then `player.x`/`player.y` and `moveSteps` do not change and no shot is fired.
- Given paused, when 1500 ms of wall time passes, then `secLeft` is unchanged, `pausedMs` increased by 1500 +/- 25 ms, and `target(i).lit` sampled every 100 ms is identical for every uncleared target throughout.
- Given paused, when the player clicks the canvas, moves the mouse, presses F, taps the canvas, or holds the FIRE button, then `ammoLeft`, `shots`, `lookEvents` and `player` are all unchanged.
- Given paused with the right trigger held down, when the player resumes, then `shots` stays unchanged for at least 300 ms after resume.
- Given paused, when the player presses `P` again (or releases and presses pad Start), then `paused` is false, `pausedMs` keeps its accumulated value, `secLeft` equals the exact pre-pause value, and movement, look and fire work again.
- Given a run whose clock has already reached `RUN_MS`, when `P` or pad Start is pressed, then the pause is refused, `paused` stays false, and the round resolves on that frame with `outcome` lose and `loseReason` timer.
- Given a run via the `?time=5` instrument, when the player pauses and resumes three times before expiry, then the round still ends LOSE timer with `secUsed` at expiry within 100 ms of 5 s and wall duration extended by exactly the paused spans.
- Given TITLE, WIN or LOSE, when `P` or pad Start is pressed, then nothing changes: `paused` false, `pausedMs` 0 (TITLE) or unchanged (end), status string unchanged.
- Given paused and a pad disconnect, when the status is read, then the pause line still renders; after resume the disconnect line renders (and on a touch-capable device it ages out after `PAD_STATUS_MS` per 2.2).
- Given a fresh page load and a run started after a previous paused run ended, when probed, then `paused` is false and `pausedMs` is 0 at TITLE and after `startRun()`.
- Given the probe surface compared against base `107a06c`, when every pre-existing `window.__echo` member is read, then names, types and values match base for the same game facts, `version` is still `'128'`, and `paused`/`pausedMs` are read-only (assigning to them changes no game state).
- Given a no-pause full run at 1280x800 on the changed head, when compared to the base behavior, then the timer, scoring, lit gate and status strings are unchanged (regression: the existing `echo-fps-proof` and `echo-touch-proof` desktop legs stay green with no threshold edits).

## Plan B (binding, contract section 1.8, cut order)

If the full contract cannot be built in one dev wave, cut in this order and nothing else:

1. Play-clock freeze cuts to run-clock freeze only. Revert `litAt`/`litNow`/`drawReveal`/pulse/cooldown to wall time; keep the run clock frozen exactly (the `activeMs` term, the race rule, the status line). Named limitation in the PR and decision 028: cells keep cycling and a primed pulse can expire while paused.
2. Nothing else is cuttable in this story.

Never cut: `P` pause and pad Start pause, the exact `activeMs` formula and the pause-at-zero race rule, `Paused. P or Start to resume.`, held-input clearing (keys, touches, fire interval), pointer-lock release on pause, `startRun()`/`endRound()` reset, probe `paused` and `pausedMs`, and zero behavior change in any no-pause run.

## Dependencies and collision notes

- Stories 243 and 244 ship in Riven's ONE dev PR touching ONLY `website/games/echo-rounds.html`. Riven never edits `dev/`, `website/sw.js`, `docs/`, or any other website file.
- Story 245 (Kai, verification) follows in the same or a parallel PR and must be able to verify both 243 and 244; it touches ONLY `dev/*.py` harness files and `website/sw.js` line 21 (`CACHE_VERSION` 54 to 55). Kai never edits `website/games/echo-rounds.html`.
- This resolves the session-plan dependency-line ambiguity (it listed `website/sw.js` under Riven): the design-handoff section 3 and story table assign the `sw.js` bump to Story 245/Kai, so Kai owns `website/sw.js` line 21.
- Story 246 (Quinn) is docs-only on the Session 96 docs PR and must land on main before the 01:55 dev wave.
- Contract is binding: if a story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing; flag the discrepancy to Rook before the PR opens.
- Palette owns colors, type, overlays and decoration; this story owns only behavior and the readable-state requirements. No new button, no new control, no layout rule change.

## Out of scope (explicit)

OUT OF SCOPE: no game 17 and no new game file; no hub card, hero, `GAME_ORDER`, `DAILY_ORDER` or Play-today change; no seventh app and no Apps work; no distribution action; no traffic-zero interpretation before 2026-12-31; no hardware claim (gate stays OPEN-BLOCKED-ON-HARDWARE); no native work, no third-party engine or asset, no new dependency; no changes to the other 15 games or the 6 apps; no `src/` work; no cron or config change; no Tailscale action; no pause for any game other than Echo Rounds; no new touch pause button and no new touch control; no share line, no new storage key, no play-counter change; no tuning, room, target or score change; no proof harness or cache bump (Story 245); no docs or decision (Story 246); no release, tag, blog, post or deploy by this story.

## Files touched

- Modified: `website/games/echo-rounds.html` ONLY (the pause sub-state, the `activeMs` paused term and `playNow`, the `PAUSE_LINE` constant, and the two additive probe getters; Stories 243 and 244 share this one file in Riven's ONE dev PR).
- No other file is touched by this story. Rook reviews the built artifact for mechanic fidelity, never code style.

## Proof required in the dev record

PROOF: `dev/echo-fps-proof.py` (Story 245) exits 0 on the merged tree with `pause-01` through `pause-05`, `pad-01`, `pad-01b`, `pad-02` and `round-01` PASS (its shipped legs main/win/denied/pad/mobile and check-00 to check-10 stay green unchanged apart from the mandated `pad-01b` check-09 band amendment); tiers A and B of FR-10 hold (30/30 freeze cycles within +/- 25 ms, 12/12 race resolutions lose/timer); the red anchor against `107a06c` exits 2 naming findings R1 to R5 for this story (R6 to R9 belong to Story 244); `NOT HARDWARE` present on every run; zero page errors. Rook's design review is APPROVED with zero blocking findings before release; Scout GO on the merged artifact. No claim of physical hardware verification anywhere.
