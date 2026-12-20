# Story 247: Echo Rounds auto-pause on tab hidden and window blur (Session 97, P0)

**Status:** Ready for development (Session 97, 2026-12-20).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 1).
**Priority:** P0, user-visible.
**Assigned to:** **Riven** (frontend, single file build).
**Files touched:** `website/games/echo-rounds.html` ONLY (Riven never edits `dev/`, `website/sw.js`, `docs/`, or any other website file).
**Depends on:** `flambeee-team/design-handoff.md` Session 97 section 1 (Rook, binding, subsections 1.1 through 1.6); `flambeee-team/session-plan.md` Session 97 (jakebot ruling B, scope decision item 1); base `bb47f1f` (Session 96 release fix; HEAD == origin/main). Story 248 (Kai verification) follows from this one. Release target: v0.75.1 patch only if the slice lands as a working playable artifact.
**Hardware caveat:** The physical gamepad gate stays **OPEN-BLOCKED-ON-HARDWARE** (decision 003, as amended Session 96). No hardware claim may appear anywhere. The only allowed wording is verbatim: `Controller support is new and unverified on physical hardware.` The gamepad code path (`pollPad`, Start latch, trigger repeat) stays byte-identical; the auto-pause predicate may READ `padConnected` state, which is a read, not a behavior change.

## Summary

Echo Rounds is the shipped FPS (`website/games/echo-rounds.html`, 1,505 lines at `bb47f1f`). Session 97 closes the interruption path the shipped pause sub-state does not cover: today the `blur` and `visibilitychange` handlers at lines 838-841 call `clearHeld()` and nothing else, so a hidden tab or an alt-tab during RUN leaves `paused` false and the 180 s run clock keeps draining in wall time. This story auto-pauses a RUN when the window loses focus (`window` `blur`) or the tab becomes hidden (`visibilitychange` with `document.hidden === true`), reusing the shipped `canPause`/`pauseGame` path, so the run clock freezes exactly across the interruption. The auto-pause edge additionally requires a resume path to be present, so no state is created that the player cannot exit. Returning visible or focused never resumes the run; the player resumes with `P` or pad Start, from the exact remaining time. No new state variable, no new clock term, no new tuning constant, no copy change, no probe change.

## Scope / functional requirements

FR-1 (states, inputs, transitions, exact, contract section 1.1). Model: `paused` is the shipped boolean sub-state of RUN (line 150: `paused`, `pausedAt`, `pausedMs`). The underlying state machine TITLE / RUN / TRANSITION / WIN / LOSE is unchanged. No new state variable is introduced. Shipped invariants I1 to I3 from Session 96 stand unchanged: `paused` and `transitionActive` are never both true; `paused` and `over` are never both true; `paused` is false whenever `started` is false.

Validity predicates. `canPause(now)` is shipped at lines 845-847 and is byte-identical after this story:

```
canPause(now) = started && !over && !transitionActive && !paused
                && activeMs(now) < RUN_MS            (ms, RUN_MS = 180000)
```

The resume-path predicate is new logic built only from shipped variables (no new state variable):

```
resumePathPresent = (!touchCapable) || padConnected || (inputMode !== 'touch')
canAutoPause(now) = canPause(now) && resumePathPresent
```

Terms, all shipped: `touchCapable = ('ontouchstart' in window)` (line 197); `padConnected` (line 205, maintained by `pollPad` and the gamepadconnected handler; the predicate only reads it); `inputMode` (line 161, starts `'keyboard'`, set to `'keyboard'`/`'mouse'`/`'pad'`/`'touch'` by the shipped handlers). Read the predicate plainly:

- Non-touch-capable device: keyboard/focus path exists. `P` resumes after refocus. Auto-pause may fire.
- Touch-capable device with a pad connected at the edge instant: pad Start (button 9, rising edge) resumes. Auto-pause may fire.
- Touch-capable device, no pad, and the session has been driven by keyboard or mouse (`inputMode` is `'keyboard'` or `'mouse'`): `P` resumes. Auto-pause may fire.
- Touch-only session (`touchCapable` true, `padConnected` false, `inputMode === 'touch'`): no resume path exists. Auto-pause must NOT fire. The session keeps today's behavior exactly (hidden/blur clears held input, clock keeps running). This is the named limitation in decision 029; it is never worked around with a new button.

The predicate is evaluated once, at the edge instant, with a single `performance.now()` read (`now`) used for both the `canPause` predicate and the `pauseGame(now)` timestamp. `resumePathPresent` reads no clock.

FR-2 (edge handler composition, binding, contract section 1.1). Both edges route through one helper. The shipped listener lines 838-841 are replaced by logic equivalent to:

```
onBlurHidden():
  if paused: return                       // idempotent no-op, see below
  now = performance.now()                 // single read
  if canAutoPause(now): pauseGame(now)    // auto-pause taken
  else: clearHeld()                       // today's behavior, unchanged
window 'blur'               -> onBlurHidden()
document 'visibilitychange' -> if document.hidden then onBlurHidden()
                               // visible edge: nothing (no auto-resume)
```

Transition table (exhaustive for this mechanic):

| From | Input | To | Effect (exact) |
|---|---|---|---|
| RUN, not paused, `canAutoPause(now)` true | `window` `blur` | PAUSED | `pauseGame(now)`: `paused = true; pausedAt = now`; `keys = {}`; `padPx = padPy = 0`; `trigEngaged = false`; `stickNeutral = true`; `clearTouches()` (stops touch FIRE interval); exit pointer lock if `document.pointerLockElement === canvas`; `updateStatus()` renders row 1. `inputMode` unchanged. `triggerHeld`, `aHeld`, `startHeld`, `trigHoldBlock` untouched by the edge |
| RUN, not paused, `canAutoPause(now)` true | `visibilitychange` with `document.hidden === true` | PAUSED | identical to the blur row |
| RUN, not paused, `canAutoPause(now)` false, not paused | `blur`, or hidden edge | RUN (unchanged) | `clearHeld()` exactly as shipped today: `keys = {}`; `padPx = padPy = 0`; `triggerHeld = aHeld = trigEngaged = false`; `clearTouches()`. No pause. This row covers touch-only sessions, TITLE, TRANSITION, WIN, LOSE, and the expiry-refused edge |
| PAUSED (manual or auto) | `blur`, or hidden edge (including the second of a blur+hidden pair) | PAUSED | pure no-op. No `clearHeld()`, no `pausedAt` rewrite, no status change. Idempotent: repeated edges leave `pausedAt` and accumulated `pausedMs` bit-identical |
| PAUSED | `visibilitychange` to visible, or window `focus` | PAUSED | no auto-resume. Nothing runs. The run stays paused until the player resumes |
| PAUSED | `keydown` `KeyP` non-repeat, or pad Start rising edge | RUN | shipped `resumeGame(now)` unchanged: `pausedMs += now - pausedAt` (the full hidden/blurred interval lands in `pausedMs`); `paused = false; pausedAt = 0`; `keys = {}`; `if (triggerHeld) trigHoldBlock = true`; stick re-center; `clearTouches()`; status re-evaluates. No pointer lock requested. Clock continues from remaining time, never restarts |
| RUN, not paused | `keydown` `KeyP` non-repeat, or pad Start rising edge | PAUSED | shipped manual path unchanged (lines 878-887, `togglePauseWith`); `canPause` only, no resume-path term (a manual press is itself proof a resume input exists) |
| TITLE / TRANSITION / WIN / LOSE | `blur` or hidden edge | unchanged | `clearHeld()` only, as today. No pause line ever renders outside RUN |
| any | pad disconnect while auto-paused | unchanged | shipped `handlePadDisconnect()` runs; the run stays paused. See edge case E6 in FR-5 |

FR-3 (held-input composition, binding, contract section 1.1). Shipped facts: `clearHeld()` (lines 832-837) zeroes `triggerHeld` and `aHeld`; `pauseGame` (lines 848-858) preserves them; `pollPad` mirrors `triggerHeld`, `aHeld`, `startHeld` from physical pad state on every poll in every state; `resumeGame` (line 864) sets `trigHoldBlock` iff `triggerHeld` is true at resume. The pinned composition is the branch table above: on an auto-pause edge, `pauseGame(now)` runs and `clearHeld()` does not run before or after it on that edge. Therefore:

- Trigger held through an auto-pause: `triggerHeld` stays true (the edge preserves it; `pollPad` re-mirrors it on the next poll; in a hidden tab where rAF is throttled and `pollPad` does not run, the preserved latch still holds). On resume, `resumeGame` sets `trigHoldBlock`, and `pollPad` clears `trigHoldBlock` only when the trigger is released. Result: no shot fires on resume; release and re-press is required. Running `clearHeld()` on the auto-pause edge would zero `triggerHeld` and the first post-resume poll would read a phantom press edge and fire. That ordering is forbidden.
- Start held through an auto-pause: `startHeld` is never zeroed by `clearHeld()` or `pauseGame`, and `pollPad` mirrors it every poll, so no rising edge exists on return (one physical press, at most one toggle). Pad Start resume after auto-pause still requires release then press, exactly as shipped.
- Button A held through an auto-pause: `aHeld` is preserved by the edge and re-mirrored by `pollPad` every poll (including while paused), so no phantom start/advance edge can fire on resume. Clearing `aHeld` on the edge while the tab is hidden (no polls run) would manufacture a phantom edge on the first post-resume poll. Forbidden, same as trigger.
- Keys held through an auto-pause: `pauseGame` sets `keys = {}` at the edge; while paused the shipped keydown handler (line 889) stores no keys at all. Nothing is stored during the pause. After resume, a still-held key re-registers only through its own browser repeat `keydown`, which is shipped behavior; a released key never re-registers. Nothing sticks.
- Touch held through an auto-pause: `pauseGame` calls `clearTouches()`; the touch is not re-tracked after resume (player re-touches), matching the shipped TRANSITION rule.
- Already-paused blur/hidden: the no-op row matters. If `clearHeld()` ran while paused after a tab-hide (rAF throttled, no polls to re-mirror latches), the trigger/A guarantees above would break on the next resume. The no-op preserves the latches `resumeGame` depends on. It also makes the blur+hidden pair idempotent by construction.

FR-4 (formulas with units, exact, contract section 1.2). All quantities in milliseconds unless noted. `now` is one `performance.now()` read per edge evaluation.

| Quantity | Formula | Units |
|---|---|---|
| Auto-pause validity | `canAutoPause(now) = canPause(now) && resumePathPresent` | boolean |
| `canPause(now)` (shipped, unchanged) | `started && !over && !transitionActive && !paused && activeMs(now) < RUN_MS` | boolean |
| Resume path present | `(!touchCapable) \|\| padConnected \|\| (inputMode !== 'touch')`, read at the edge instant | boolean |
| Paused timestamp | `pausedAt := now` (same single read as the predicate) | ms, performance clock |
| Live paused delta (shipped) | `pausedDelta(now) = paused ? (now - pausedAt) : 0` | ms |
| Paused accumulation (shipped) | on resume: `pausedMs := pausedMs + (now - pausedAt)`; resets to 0 in `startRun()` | ms |
| Play clock (shipped) | `playNow(now) = now - pausedMs - pausedDelta(now)` | ms |
| Run clock (shipped) | `activeMs(now) = 0` if `!started`; else `max(0, now - startAt - frozenMs - pausedMs - pausedDelta(now) - transDelta(now))`, `transDelta(now) = transitionActive ? (now - transEnterAt) : 0` | ms |
| Freeze identity | while `paused`, `now - pausedDelta(now) = pausedAt`, constant for all `now`; therefore `activeMs` and `secLeft` are constant across any hidden/blurred interval, however long | ms delta exactly 0 |
| Remaining / used (shipped) | `secLeft = over ? endSecLeft : max(0, ceil((RUN_MS - activeMs(now)) / 1000))`; `secUsed = over ? endSecUsed : activeMs(now) / 1000` | s |
| Hidden interval accounting | a hidden/blurred interval of wall length `D` ms contributes exactly `D` ms to `pausedMs` at resume (`now - pausedAt`), and 0 ms to `activeMs`. No new clock term; `startAt` is never rewritten | ms |
| Expiry race | edge evaluated at `activeMs(now) >= RUN_MS` (180000): refused, `paused` stays false, `clearHeld()` path runs, round resolves lose/`timer` on the next `step()` frame through the shipped expiry branch. Edge at `activeMs(now) < RUN_MS`: accepted, freezes the exact remaining time; no minimum-remaining requirement and no grace window | ms |
| Status row 1 | `paused` renders `Paused. P or Start to resume.` (29 chars) before every other row; suffix ` non-standard layout.` appended iff non-standard pad connected | string |

Two clocks, stated plainly (Session 96, unchanged): the run clock (`activeMs`) excludes TRANSITION and pause time; the play clock (`playNow`, light cycle, reveal, pulse boosts, fire cooldown) excludes pause time only. Auto-pause adds no term to either; it only sets the same `paused`/`pausedAt` the shipped manual pause sets. The predicate is evaluated at the delivery instant of the edge with that instant's single `performance.now()` read. There is no event-timestamp reconstruction and no grace window: a pause edge delivered late (the background-tab throttling case) at `activeMs >= RUN_MS` loses to expiry.

Status (binding, contract section 1.1): `updateStatus()` is shipped and unchanged; paused is row 1 (line 601). An auto-paused run renders exactly `Paused. P or Start to resume.` (`PAUSE_LINE`, line 141, 29 characters), plus the shipped ` non-standard layout.` suffix iff `padConnected && padMapping !== 'standard'` (line 610, applies to whichever row renders). `touchStatus()` independently returns `PAUSE_LINE` first when paused (line 1247). No new string is introduced. `pauseGame` releases pointer lock when locked; the resulting `pointerlockchange` handler (frozen span, shipped) sets `locked = false`, clears `padMsg`, and calls `updateStatus()`, which still renders row 1 because `paused` is true. Either ordering (browser drops lock on blur first, or `pauseGame` exits it) converges to: lock released, pause line rendered. Resume never re-requests pointer lock (shipped Session 96 rule; the player clicks the canvas to re-lock).

FR-5 (tuning constants, frozen, contract section 1.3). No new tuning constant is needed for this story. The predicate is built from shipped state only. Every constant below is frozen/unchanged and lives in the single file under contract.

| Name | Default | Min | Max | Single file location | Status |
|---|---|---|---|---|---|
| `RUN_MS` | 180000 ms (180 s; `?time=` override, floor 1000 ms) | 1000 ms | unbounded by `?time=` | `website/games/echo-rounds.html` line 121 | frozen, unchanged |
| `FIRE_COOLDOWN_MS` | 150 ms | - | - | `website/games/echo-rounds.html` line 103 | frozen, unchanged |
| `FIRE_REPEAT_MS` | 150 ms | - | - | `website/games/echo-rounds.html` line 109 | frozen, unchanged |
| `PAD_STATUS_MS` | 4000 ms | 1000 ms | 10000 ms | `website/games/echo-rounds.html` line 110 | frozen, unchanged |
| `TRANSITION_MS` | 2500 ms | - | - | `website/games/echo-rounds.html` line 113 | frozen, unchanged |
| `PAUSE_LINE` | `Paused. P or Start to resume.` (29 chars) | exact string | exact string | `website/games/echo-rounds.html` line 141 | frozen, unchanged; reused by auto-pause |
| Probe `version` | `'128'` | exact | exact | `website/games/echo-rounds.html` line 1467 | frozen, unchanged; no member added (`paused`/`pausedMs` shipped lines 1453-1454) |
| `.keys` copy | exact string, 397 chars | byte-identical | byte-identical | `website/games/echo-rounds.html` line 71 | frozen, unchanged |
| `#touchHint` copy | exact string, 187 chars | byte-identical | byte-identical | `website/games/echo-rounds.html` line 70 | frozen, unchanged |

Also frozen by reference (Session 96 contract section 1.3, unchanged): `MOVE_SPEED` 180, `MOUSE_SENS` 0.0025, `ARROW_YAW_RATE` 1.8, `ARROW_PITCH_RATE` 1.2, `PAD_DEADZONE` 0.15, `PAD_YAW_RATE` 2.5, `PAD_PITCH_RATE` 1.8, `PAD_TRIGGER_THRESHOLD` 0.25, `PITCH_MAX` 1.2, `PULSE_TTL` 500, `REVEAL_MS` 600, `LIT_MS` 1400, `DARK_MS` 1400, `PULSE_CONE_HALF` 0.35, `PULSE_RANGE` 700, `HIT_CONE_HALF` 0.06, `RUN_AMMO_BUDGET` 40, `HIT_PTS` 100, `ROOM_BONUS` 250, `AMMO_BONUS` 25, `TIME_BONUS` 5, touch constants, renderer geometry. The touch harness frozen-span check (7 spans vs `d2632b8` + `pointerlockchange` Session-96 re-pin + 6 constant lines) must stay green: this story edits only the blur/visibilitychange listener wiring at lines 838-841 plus the one new helper beside `canPause`/`pauseGame`. `clearHeld()` body (lines 832-837), `pauseGame`, `resumeGame`, `togglePauseWith`, the `KeyP` handler, and `pollPad` stay byte-identical; the composition is achieved by branching, not by editing those functions.

FR-6 (edge cases E1-E12 and failure modes, exact, contract section 1.4).

- **E1. Touch-only session (highest design risk).** `touchCapable` true, no pad, `inputMode === 'touch'`: neither edge pauses. The clock drains while hidden exactly as shipped at `bb47f1f`. The player can never be stranded, because the inescapable state is never entered. Named limitation (decision 029 + release notes), never a new button.
- **E2. Touch-capable device with keyboard, driven by touch so far.** `inputMode === 'touch'` and no pad: treated as touch-only (E1) even if a keyboard is physically attached. Conservative direction: the clock drains, the player is never stranded. Once the player presses any key or clicks (`inputMode` becomes `'keyboard'`/`'mouse'`), later edges auto-pause. Accepted residual; recorded here so it is a decision, not a surprise.
- **E3. Blur and visibilitychange overlap/order.** Browsers may fire both for one alt-tab, in either order. First edge pauses via `pauseGame`; second hits the already-paused no-op. `pausedAt` is written exactly once per pause episode. Idempotent by construction.
- **E4. Blur/hidden while already paused (manual or auto).** Pure no-op (section 1.1). In particular `clearHeld()` must not zero `triggerHeld`/`aHeld` while paused: with rAF throttled in a hidden tab no `pollPad` runs to re-mirror them, and zeroing them would break the no-phantom-shot/no-phantom-start guarantees at resume.
- **E5. Non-RUN states.** TITLE, TRANSITION, WIN, LOSE: edge runs `clearHeld()` only, exactly as today. TRANSITION already freezes the run clock via `frozenMs`; auto-pause must not stack on it (`canPause` requires `!transitionActive`).
- **E6. Pad disconnect while auto-paused.** The run stays paused (shipped disconnect handler; no auto-resume). Residual risk: on a touch-capable device where the pad was the only resume path (`inputMode === 'touch'`, pad connected at the edge), disconnecting the pad while paused leaves no resume input. This residual is identical in kind to the shipped manual-pause case (pad Start pause, then disconnect) and is named here as a limitation of the shipped pause design, not introduced by auto-pause. No un-pause-on-disconnect mechanism is added: it would need new state logic and would violate no-auto-resume. Keyboard/mouse resume paths are unaffected.
- **E7. Delayed edge at/after expiry (background throttling).** The edge is evaluated at delivery instant. `activeMs(now) >= RUN_MS` refuses the pause; the round resolves lose/`timer` on the next frame. No grace window, no minimum-remaining rule in the other direction: an edge at `activeMs = RUN_MS - 1` freezes with 1 ms remaining.
- **E8. Pointer lock ordering.** Alt-tab may drop pointer lock at the browser level before or after the blur handler runs; `pauseGame` also exits lock when locked. Both orders converge (section 1.1): lock released, row 1 status, no lock re-requested on resume. A `pointerlockchange` arriving after auto-pause re-renders status but cannot overwrite row 1 while `paused` is true.
- **E9. Repeated and spurious events.** Repeated blur/hidden events while paused are no-ops (E3/E4). A visible-edge `visibilitychange` (`document.hidden === false`) does nothing. Window `focus` has no listener and must not gain one for resume purposes.
- **E10. `inputMode` unchanged.** Neither `pauseGame` nor `clearHeld()` writes `inputMode`; the edge handler must not either. A session stays in its device family across an auto-pause.
- **E11. Failure mode: predicate reads stale `padConnected`.** `padConnected` is refreshed every `pollPad` frame and on connect/disconnect events; in a visible tab it is at most one frame stale at the edge instant. A stale-true read auto-pauses and the pad Start resume path may be absent (falls under E6 wording); a stale-false read merely skips one auto-pause (today's behavior). Both directions fail safe (never strand via a fresh touch-only read).
- **E12. Failure mode: rAF stops while hidden.** `step()` does not run, so no expiry, no transition advance, and no `pollPad` mirroring occur while hidden. This is correct for the freeze (the `pausedDelta` term does the accounting at resume) and is why the latch-preservation rules in section 1.1 are binding rather than cosmetic.

**Plan B (unhappy path, in cut order).**

1. If the `inputMode` term of `resumePathPresent` proves untestable or device-confusing in review, cut it: predicate becomes `(!touchCapable) || padConnected`. Touch-capable keyboard laptops lose auto-pause (named limitation grows by one clause); touch-only safety is unchanged. Nothing else changes.
2. If the hidden-tab real proof cannot be produced in the harness environment (see section 2.4 of the contract), the visibilitychange edge still ships on the strength of the synthetic-dispatch leg plus Rook's real-browser hidden-tab run in design review; the harness leg records SKIP with its bound named. Never relabel a synthetic leg as a real hidden-tab proof.
3. If both edges cannot be proven, cut the visibilitychange edge only (blur edge remains; both share one helper, so the cut is removing one listener branch) and name the hidden-tab limitation in decision 029. Never cut: the no-strand predicate, expiry-wins, no auto-resume, the exact freeze formulas, held-input preservation, row 1 status.

FR-7 (balance rationale and simulation plan, exact, contract section 1.6). Balance claim: auto-pause hands out no advantage. The player cannot act while hidden or blurred (no input reaches the game; rAF is throttled), manual `P` pause already existed in v0.75.0 with identical accounting, and the freeze preserves remaining time exactly: `activeMs` never decreases, never grants time back, and reaches `RUN_MS` exactly as it would have without the interruption (expiry-wins closes the dodge-a-loss hole). Score, ammo, targets, light cycle and cooldowns are driven by `playNow`, which excludes paused time by the same shipped terms. The only asymmetry is device class: touch-only sessions get no freeze (E1), which is the ruling's named tradeoff, not an exploitable gain.

Simulation / seeded check plan (binding for Story 248 legs; Echo has no gameplay RNG seed parameter, so seeds here are fixed harness parameters: `?time=` values and scripted input sequences):

- Repeat counts: hidden leg 5 runs, blur leg 5 runs, fresh page each. Pass threshold: 5/5 each with identical assertions; zero flakes tolerated. Any differing run is FAIL (exit 1) and root-caused, never retried to green.
- Durations: hidden/blur intervals of 0.7 s, 2.5 s, and one 10 s cycle (the ruling's alt-tab example), mirroring Session 96 `pause-03` duration set [0.7, 1.5, 2.5] plus the long case. Freeze oracle: `activeMs`/`secUsed` delta exactly 0 across each interval; `secLeft` equal at pause and at resume when sampled mid-second (Session 96 `pause-01` sampling rule).
- Outcome parity: the scripted keyboard round (start, move, fire at a lit target) run 3 times with a 2.5 s auto-pause inserted mid-run vs 3 times without. Pass: `shots`, `litHits`, `ammoLeft`, `clearedTotal` identical across paired runs; `secLeft` at resume equals `secLeft` at pause.
- Expiry boundary: `?time=3` (RUN_MS 3000). Edge dispatched in-page synchronously at `secUsed >= 3.0` must be refused (lose/`timer`, `paused` false); edge at `secUsed` in [2.95, 3.0) must be accepted. 3 runs each, identical outcomes required.
- Regression floor: existing `--balance` (mirror seeds 1..500, `balance-03` seeds 7/42) and legs `pause-01`..`pause-05`, `pad-01`/`pad-01b`/`pad-02`, `round-01` stay byte-compatible and green; balance thresholds T1 to T6 unchanged from Session 96.

## BDD scenarios

**Scenario 1: Alt-tab freezes the run clock exactly.**
Given a RUN in progress on desktop at 1280x800 with pointer lock held, when the player alt-tabs away for 10 seconds and returns, then the status line reads exactly `Paused. P or Start to resume.`, the Time HUD shows the same seconds as the moment of alt-tab, shots/ammo/cleared are unchanged, and the round has not ended.

**Scenario 2: No auto-resume on return.**
Given the auto-paused run from Scenario 1, when the window regains focus and the tab is visible again, then the game remains paused with the same status line until the player acts.

**Scenario 3: Exact resume continues remaining time.**
Given an auto-paused run, when the player presses `P` (or pad Start), then the timer continues from the exact remaining seconds shown while paused; it never resets toward 180.

**Scenario 4: Pad resume path works.**
Given a connected pad and a RUN in progress, when the tab is hidden, then the run auto-pauses, and a release-then-press of pad Start resumes it from the remaining time.

**Scenario 5: Touch-only session is never stranded.**
Given a touch-only session (touch device, no keyboard, no pad) in RUN, when the app is backgrounded and reopened, then the player is never presented with a pause they cannot exit: touch movement and FIRE work after return, and no `Paused. P or Start to resume.` line appears from the interruption.

**Scenario 6: Non-RUN states are unchanged.**
Given TITLE, TRANSITION, WIN, or LOSE on screen, when the window blurs or the tab hides, then no pause line appears and the screen behaves exactly as shipped before this story.

**Scenario 7: Expiry wins the race.**
Given a run whose 180 s have already elapsed when the blur/hidden edge is delivered, when the edge arrives, then the pause is refused and the round ends lose with `OUT OF LIGHT. Timer expired.`; the player is never frozen past expiry by a late edge.

**Scenario 8: Held trigger fires no shot on resume.**
Given the pad trigger held at the moment of alt-tab auto-pause, when the player returns and resumes with `P`, then no shot fires until the trigger is released and pressed again.

**Scenario 9: Pointer lock is released and not re-requested.**
Given pointer lock active during RUN, when alt-tab auto-pause fires, then the mouse is unlocked and the pause line shows; resuming does not re-lock the mouse by itself.

**Scenario 10: Copy and probe untouched.**
Given the merged build, then the controls copy and touch hint are byte-identical to `bb47f1f` (397 and 187 characters), the probe still reports version `'128'`, and playing a keyboard/mouse round produces zero console errors.

**Scenario 11: Already-paused edge is a pure no-op.**
Given a run already paused (manually or by auto-pause), when a blur or hidden edge arrives, then `pausedAt` and accumulated `pausedMs` are unchanged, `clearHeld()` does not run, and the trigger/A latches `resumeGame` depends on are preserved.

**Scenario 12: Blur and hidden pair is idempotent.**
Given a RUN not paused with a resume path present, when both `blur` and a hidden `visibilitychange` fire for one alt-tab in either order, then `pauseGame` runs exactly once, `pausedAt` is written exactly once, and state after the second edge is bit-identical to state after the first.

## Acceptance criteria

- **AC-1.** Auto-pause validity is exactly `canAutoPause(now) = canPause(now) && resumePathPresent` with `canPause(now) = started && !over && !transitionActive && !paused && activeMs(now) < RUN_MS` (shipped, lines 845-847) and `resumePathPresent = (!touchCapable) || padConnected || (inputMode !== 'touch')`, evaluated once at the edge instant with a single `performance.now()` read used for both predicate and `pauseGame(now)` timestamp.
- **AC-2.** Taken edge: `pauseGame`-only composition. `pauseGame(now)` runs; `clearHeld()` does not run before or after it on that edge. `triggerHeld`, `aHeld`, `startHeld`, `trigHoldBlock` latches are preserved by the edge.
- **AC-3.** Untaken edge (not paused, `canAutoPause` false): `clearHeld()` exactly as shipped (lines 832-837). Already-paused edge: pure no-op, no `clearHeld()`, no `pausedAt` rewrite, `pausedAt`/`pausedMs` bit-identical across repeated edges.
- **AC-4.** Freeze identity holds: while `paused`, `now - pausedDelta(now) = pausedAt` constant, so `activeMs` and `secLeft` delta is exactly 0 across any hidden/blurred interval. A hidden interval of wall length `D` ms contributes exactly `D` ms to `pausedMs` at resume and 0 ms to `activeMs`. No new clock term; `startAt` never rewritten.
- **AC-5.** Status: auto-paused run renders exactly `Paused. P or Start to resume.` (29 chars, row 1, line 601) plus shipped ` non-standard layout.` suffix iff non-standard pad connected. No new string.
- **AC-6.** No auto-resume: visible edge and window `focus` do nothing while paused. Resume is only `P` (non-repeat) or pad Start release-then-press via shipped `resumeGame(now)`, continuing exact remaining time, never restarting, never re-requesting pointer lock.
- **AC-7.** Expiry wins at the delivery instant: edge at `activeMs(now) >= RUN_MS` (180000) is refused (`paused` stays false, `clearHeld()` path, round resolves lose/`timer` next frame). Edge at `activeMs(now) < RUN_MS` is accepted with no minimum-remaining requirement and no grace window.
- **AC-8.** Held input: trigger held through auto-pause fires no shot on resume (release and re-press required); Start held produces no phantom resume; A held produces no phantom start/advance; keys held store nothing while paused; touch held is cleared and not re-tracked after resume.
- **AC-9.** Touch-only sessions never auto-pause (E1): `touchCapable` true, no pad, `inputMode === 'touch'` keeps today's behavior. No new touch button or control.
- **AC-10.** Constants frozen per FR-5 table; probe version `'128'` and member set unchanged; `.keys` 397 chars and `#touchHint` 187 chars byte-identical; tuning, pad mapping, touch controls (48 px) byte-identical. Only listener wiring lines 838-841 plus one helper beside shipped pause functions may change; `clearHeld()`, `pauseGame`, `resumeGame`, `togglePauseWith`, `KeyP` handler, `pollPad` stay byte-identical.
- **AC-11.** Verification plan (Story 248): hidden leg 5/5, blur leg 5/5, durations 0.7 s / 2.5 s / 10 s, freeze delta exactly 0, outcome parity 3 vs 3 identical, expiry boundary 3 runs each side identical, existing `pause-01`..`pause-05`, `pad-01`/`pad-01b`/`pad-02`, `round-01`, `--balance` stay green. Zero flakes tolerated.

## Design acceptance criteria (Rook, observable BDD, contract section 1.5, kept separate)

These are Rook's design acceptance criteria from contract section 1.5, transcribed verbatim. They are distinct from the functional criteria above. Rook reviews the build against these; Scout turns them into test cases.

- **AC247-1 (alt-tab freeze).** Given a RUN in progress on desktop at 1280x800 with pointer lock held, When the player alt-tabs away for 10 seconds and returns, Then the status line reads exactly `Paused. P or Start to resume.`, the Time HUD shows the same seconds as the moment of alt-tab, shots/ammo/cleared are unchanged, and the round has not ended.
- **AC247-2 (no auto-resume).** Given the auto-paused run from AC247-1, When the window regains focus and the tab is visible again, Then the game remains paused with the same status line until the player acts.
- **AC247-3 (exact resume).** Given an auto-paused run, When the player presses `P` (or pad Start), Then the timer continues from the exact remaining seconds shown while paused; it never resets toward 180.
- **AC247-4 (pad resume path).** Given a connected pad and a RUN in progress, When the tab is hidden, Then the run auto-pauses, and a release-then-press of pad Start resumes it from the remaining time.
- **AC247-5 (touch-only never stranded).** Given a touch-only session (touch device, no keyboard, no pad) in RUN, When the app is backgrounded and reopened, Then the player is never presented with a pause they cannot exit: touch movement and FIRE work after return, and no `Paused. P or Start to resume.` line appears from the interruption.
- **AC247-6 (non-RUN unchanged).** Given TITLE, TRANSITION, WIN, or LOSE on screen, When the window blurs or the tab hides, Then no pause line appears and the screen behaves exactly as shipped before this story.
- **AC247-7 (expiry wins).** Given a run whose 180 s have already elapsed when the blur/hidden edge is delivered, When the edge arrives, Then the pause is refused and the round ends lose with `OUT OF LIGHT. Timer expired.`; the player is never frozen past expiry by a late edge.
- **AC247-8 (held trigger).** Given the pad trigger held at the moment of alt-tab auto-pause, When the player returns and resumes with `P`, Then no shot fires until the trigger is released and pressed again.
- **AC247-9 (pointer lock).** Given pointer lock active during RUN, When alt-tab auto-pause fires, Then the mouse is unlocked and the pause line shows; resuming does not re-lock the mouse by itself.
- **AC247-10 (copy and probe untouched).** Given the merged build, Then the controls copy and touch hint are byte-identical to `bb47f1f` (397 and 187 characters), the probe still reports version `'128'`, and playing a keyboard/mouse round produces zero console errors.

## Plan B (binding, contract section 1.4, cut order)

1. predicate grows smaller: cut the `inputMode` term; predicate becomes `(!touchCapable) || padConnected`. Touch-capable keyboard laptops lose auto-pause; touch-only safety unchanged. Named in decision 029.
2. Hidden real proof unavailable in harness: visibilitychange edge ships on synthetic-dispatch leg plus Rook's real-browser hidden-tab run; harness leg records SKIP with its bound named. Never relabel synthetic as real.
3. Both edges unprovable: cut visibilitychange edge only; blur edge remains; name the hidden-tab limitation in decision 029.

Never cut: the no-strand predicate, expiry-wins, no auto-resume, the exact freeze formulas, held-input preservation, row 1 status.

## Dependencies and collision notes

- Story 247 (Riven) touches ONLY `website/games/echo-rounds.html` (listener wiring lines 838-841 + one helper beside shipped pause functions). Riven never edits `dev/`, `website/sw.js`, `docs/`, or any other website file.
- Story 248 (Kai) touches ONLY `dev/*.py` harnesses and pin constants, `website/sw.js` line 21 (`CACHE_VERSION` 55 to 56, single line), and `dev/discovery-proof.py` `ECHO_BODY_ANCHOR` re-pin. Kai never edits `website/games/echo-rounds.html`. Story 248 must be able to verify Story 247 in the same or a parallel PR.
- `website/sw.js` line 21 belongs to Story 248/Kai (single owner), not Riven.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing; flag discrepancies to Rook before the PR opens.
- Palette owns appearance; this story owns behavior and readable state only. This slice changes no visual surface; copy is byte-identical.

## Out of scope (explicit)

OUT OF SCOPE: no game 17 and no new game file; no seventh app and no Flambeee Apps work; no distribution action (0 accounts, 0 submissions, 0 forum posts, 0 paid promotion; memo parked); no traffic-zero interpretation before 2026-12-31 and zero measurement numbers in release notes; no hardware claim (gate stays OPEN-BLOCKED-ON-HARDWARE); no native Windows/Mac/Linux work; no third-party engine or asset dependency; no changes to the other 15 games or the 6 apps; no hub card, hero, `GAME_ORDER`, `DAILY_ORDER` or Play-today change; no copy changes to `.keys` or `#touchHint`; no new touch pause button or control; no pause behavior change for any game other than Echo Rounds; no new state variable or clock term; no probe member changes; no tuning change; no `src/` work; no cron or config change; no deploy in the docs half; no touching Tailscale Serve; no `dev/` or `sw.js` edit (Story 248).

## Files touched

- Modified: `website/games/echo-rounds.html` ONLY (blur/visibilitychange listener wiring at lines 838-841 plus one helper beside `canPause`/`pauseGame`; `clearHeld()` body lines 832-837, `pauseGame`, `resumeGame`, `togglePauseWith`, `KeyP` handler, `pollPad` stay byte-identical).
- No other file is touched by this story. Rook reviews the built artifact for mechanic fidelity, never code style.

## Proof required in the dev record

PROOF: `dev/echo-fps-proof.py` (Story 248) green on the merged tree with legs `autopause-01-hidden-tab` / `autopause-01-hidden-synthetic`, `autopause-02-window-blur`, `autopause-03-predicate`, `autopause-04-expiry-wins`, `autopause-05-held-input` PASS (or honest SKIP with bound named for the real hidden tab only, synthetic sub-leg PASS, never relabelled); `dev/echo-touch-proof.py` green with `autopause-touch-01-no-strand`; existing `pause-01`..`pause-05`, `pad-01`/`pad-01b`/`pad-02`, `round-01` and all 35 touch checks stay green unchanged; freeze delta exactly 0; no auto-resume; exact resume; zero page errors; `NOT HARDWARE` present on every run; red anchor `bb47f1f` exits 2 naming `autopause-01`/`autopause-02`/`autopause-03`/`autopause-05` only. Rook design review APPROVED in real Chromium at 1280x800, 375x667, 320x568 including a real hidden-tab run and a keyboard/mouse round; Scout GO on the merged artifact. No claim of physical hardware verification anywhere.
