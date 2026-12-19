# 003 - Echo Rounds FPS input gate: physical gamepad verification protocol, Session 56 (2026-11-09)

Date: 2026-11-09. Session: 56 (NEW-GAME day). Status: OPEN-BLOCKED-ON-HARDWARE.
Story: 129 (Kai). Design contract: flambeee-team/design-handoff.md, Story 129 sections 1-7.

## Context

Session 56 ships Echo Rounds as a first-person shooter with pointer lock, keyboard, and gamepad input. The harness at `dev/echo-fps-proof.py` proves the first-person renderer, the pointer lock cycle, the lit-hit gate, keyboard-only play, and the gamepad code path end to end in headless chromium 156. The gamepad legs inject a synthetic `navigator.getGamepads` before page scripts. That proves polling, mapping, deadzone, fire, and disconnect handling in code. It proves nothing about a physical controller.

## The gate, stated plainly

**TODAY'S SYNTHETIC RUN IS NOT HARDWARE.** Every harness run prints `NOT HARDWARE` on its own line. The synthetic pad leg is a code-structure proof: axes, buttons, connect, disconnect, and the status line are exercised against a fake pad object. Zero physical pads are attached to the build box, and zero non-empty `getGamepads` samples have ever come from real hardware.

**Gate status: OPEN-BLOCKED-ON-HARDWARE.** The gate closes only when a human with a physical gamepad completes every step below in one session and the record block is filled in with PASS on all five steps. Until then, no public copy may state or imply that a controller is verified, tested, or supported on hardware. The allowed wording stays: controller support is new and unverified on physical hardware, plus the detected-controller line when a pad is present.

## Session record (fill in during the protocol run)

| Field | Value |
|---|---|
| Device string (exact `id` from `navigator.getGamepads()[0].id`) | |
| Mapping string (`standard` or other) | |
| Browser and version (chrome://version, full version string) | |
| OS and kernel | |
| Harness command and exit code | |
| Date and time (local) | |
| Operator | |
| Result: PASS or FAIL (all five steps) | |

Copy the device string exactly. A truncated or paraphrased id is not a record.

## Setup

1. Open `website/games/echo-rounds.html` in the browser named above, served from the repo (for example `python3 -m http.server` at the repo root, then `http://127.0.0.1:PORT/website/games/echo-rounds.html`).
2. Plug in the physical pad before the page loads so the connect event fires on load. If the pad is already plugged in, reload the page after plugging.
3. Run `env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python dev/echo-fps-proof.py --target website/games/echo-rounds.html --label HARDWARE` and record the command and exit code in the record block. The harness still prints NOT HARDWARE; this protocol, not the harness, closes the gate.
4. Open the in-game status line area so the detected and disconnected messages are visible during the steps.

## Step 1: Device enumeration

Procedure: with the pad connected, read the status line and check `navigator.getGamepads()` in the console.

Pass thresholds, all required:
- At least one non-null pad returned by `navigator.getGamepads()` within 3 seconds of plugging in or of page load.
- Device string is non-empty and is recorded verbatim in the record block above.
- Status line shows `Controller detected. Controller support is new and unverified on physical hardware.`
- If `mapping` is not `standard`, the status line also appends `non-standard layout`, and steps 2 through 5 still pass with the same indices (axes 0/1 move, axes 2/3 look, button 7 fire, button 0 restart).

Fail if: no pad appears within 3 seconds, the device string is empty, or no detected-controller line appears.

## Step 2: Simultaneous move, look, and fire

Procedure: start a round (pad A, Space, or canvas click). In one continuous 2 second action, hold the left stick full forward, hold the right stick full right, and hold the right trigger.

Pass thresholds, all required:
- Player displacement of at least 100 world units during the 2 seconds, in the direction the camera faces (yaw-relative, not screen-relative).
- Yaw increases by at least 1.0 radian during the 2 seconds (right stick right turns right), with no roll and pitch clamped inside plus or minus 1.2 rad.
- Ammunition drops by at least 1 and a shot pulse appears (trigger fired while held).
- At least one lit target hit inside the 0.06 rad hit cone still clears while all three inputs are active.

Fail if: any axis is dead, any axis is inverted, movement is screen-relative instead of yaw-relative, the trigger does not fire, or a lit hit under the crosshair does not clear.

## Step 3: Deadzone

Procedure: in a running round, rest the pad, then make two small stick deflections.

Pass thresholds, all required:
- At rest for 5 seconds: player position drift at most 1 world unit, yaw drift at most 0.01 rad, zero shots fired.
- Deflection of 0.10 on the left stick (under PAD_DEADZONE 0.15) held 2 seconds: no movement, no look change.
- Deflection of 0.20 (above the deadzone) begins moving the player within 200 ms of the deflection.

Fail if: the pad drifts at rest, a sub-deadzone deflection moves the player, or an above-deadzone deflection does not respond within 200 ms.

## Step 4: Disconnect and reconnect

Procedure: during a running round, unplug the pad, wait, then plug it back in.

Pass thresholds, all required:
- Within 1 second of unplugging: status line shows `Controller disconnected. Keyboard and mouse active.` and the round keeps running with the timer on the wall clock.
- With hands off all controls for 2 seconds after disconnect: player position drift at most 1 world unit and yaw drift at most 0.01 rad (no stuck movement or look intent).
- Keyboard still plays immediately after disconnect: one W press moves the player, arrows look.
- Within 3 seconds of replugging: the detected-controller line returns without a page reload, and move, look, and fire all work again.

Fail if: the round stops on disconnect, any input sticks after disconnect, keyboard is dead after disconnect, or reconnect needs a reload.

## Step 5: Restart

Procedure: play a round to ROOM CLEAR or OUT OF LIGHT, then press pad A once.

Pass thresholds, all required:
- A single A press on the end screen restarts within 250 ms: round returns to running, ammo is full, timer resets to the full round, all four cells are standing.
- One press, one restart. A second press within 500 ms does not double-start, crash, or desync the state.
- Restart also works from the pad after a reconnect (step 4) without a reload.

Fail if: A does not restart, restart needs a reload, or a double press breaks the state.

## Verdict and what changes the gate

Gate closes to `VERIFIED-PHYSICAL-HARDWARE` only when all five steps PASS in one session on one recorded device, with the record block complete. Any FAIL reopens the gate as `OPEN-BLOCKED-ON-HARDWARE` with the failing step named.

What would change this record: a completed protocol run on a physical pad (closes the gate), or a change to the pad mapping, deadzone, or fire path in `website/games/echo-rounds.html` (reopens it and forces a rerun).

## Session 96 amendment (2026-12-19): Start pause and trigger hold-repeat

Date: 2026-12-19. Session: 96 (FPS web Phase 1, controller-complete Echo Rounds slice). Stories: 243 (pause state), 244 (controller parity and status), 245 (proof harness), 246 (this amendment). Authority: `flambeee-team/design-handoff.md`, Session 96, sections 1 to 4 (Rook, binding); `flambeee-team/session-plan.md`, Session 96 (jakebot ruling C); `docs/design-decisions/028-session96-fps-phase1.md`. Base: main `107a06c`. This amendment is appended to decision 003; the Session 56 protocol text above (setup, steps 1 to 5, verdict, record block) is unchanged except where this section explicitly records a new pad-map entry, a new protocol step, and an updated rerun condition.

**Gate status: OPEN-BLOCKED-ON-HARDWARE (unchanged).** This amendment makes no hardware claim. The gamepad path at base `107a06c` and after the Session 96 slice is code only; it must not be marked validated. The only allowed hardware wording stays verbatim: `Controller support is new and unverified on physical hardware.` Every harness run keeps its `NOT HARDWARE` line. The gate closes only under the verdict rule below.

### Pad map gains (recorded, code path only)

The shipped pad map at Session 56 (`dev/echo-fps-proof.py` synthetic leg; `website/games/echo-rounds.html` `pollPad()`) gains two entries in Session 96:

- **Start (standard button index 9) for pause.** Keyboard `KeyP` (non-repeat) and pad Start index 9 rising edge (latched by `startHeld`, mirroring physical state every poll including while paused) toggle the pause sub-state of RUN. Validity: `canPause(now) = started && !over && !transitionActive && !paused && activeMs(now) < RUN_MS`; `canResume(now) = paused`. Pause inputs on TITLE, TRANSITION, WIN and LOSE are ignored entirely. On pause: `pausedAt := now`, held input cleared (`keys = {}`, `clearTouches()` stopping the touch FIRE interval), pointer lock released when locked, status `Paused. P or Start to resume.`, no `inputMode` change. While paused: run clock frozen exactly (`activeMs` delta 0; `secLeft` unchanged; `target(i).lit` unchanged; reveal ring does not advance; primed pulse does not expire; fire cooldown does not tick), no movement, look, fire, touch move/fire, transition advance, canvas click effect, mousemove effect, or timer expiry; `ammoLeft`, `shots`, counters and room state unchanged. On resume: `pausedMs += now - pausedAt; paused := false; pausedAt := 0`, held input cleared again, status re-evaluates the section 2.2 precedence table, no pointer lock requested, clock continues from remaining time and never restarts. Race rule (binding): expiry wins the tie. A pause edge with `activeMs(now) >= RUN_MS` is refused and the round resolves lose/`timer`; a pause edge with `activeMs(now) < RUN_MS` is accepted with no minimum-remaining requirement. Held-input rule: Start held through the pause press does not resume; trigger held through pause fires no shot on resume; button A held through pause produces no phantom start; keys held through pause store nothing; a touch held through pause is not re-tracked after resume. Run clock: `activeMs(now) = max(0, now - startAt - frozenMs - pausedMs - pausedDelta(now) - transDelta(now))` (0 when not started), with `pausedDelta(now) = paused ? (now - pausedAt) : 0` and `transDelta(now) = transitionActive ? (now - transEnterAt) : 0`. Probe gains read-only getters `paused` (boolean) and `pausedMs` (number, 0 on TITLE, resets in `startRun()`, retained after `endRound()` until the next run); `version` stays `'128'`; no setter or control method is ever added.
- **Trigger hold-repeat (button 7).** Analog trigger `tv = buttons[7].value` (or 1 when only `pressed`) is active when `tv > PAD_TRIGGER_THRESHOLD` (0.25). The press edge fires exactly once via the unchanged `fire()` when gates `started && !over && !transitionActive && !paused` all pass. While the trigger stays active, every subsequent frame attempts a repeat when `playNow - lastShotAt >= FIRE_REPEAT_MS` (150 ms), always through the single unchanged `fire()` call site with its unchanged gate and its unchanged `FIRE_COOLDOWN_MS` guard (a suppressed attempt costs no ammo). Effective shot gaps at 60 fps are in [150, 166.7] ms; the first repeat delay is in [150, 166.7] ms at 60 fps; the rate ceiling is 6.67 shots/s; a full 40-round drain lands in [5850, 7000] ms. Stop conditions (repeat ceases and does not resume until a fresh press edge): trigger released, pause entered, transition started, round ended, pad disconnected or absent, `blur`/`visibilitychange`. Keyboard F stays edge-only and the touch FIRE hold-repeat path stays byte-identical.

Non-standard mapping: the same indices (7 trigger, 9 Start pause, 0 A) hold; repeat and pause work; the ` non-standard layout.` suffix rule still applies to whatever line renders, on both device classes. Controller status on touch-capable devices: `padMsg` connect/disconnect lines render on touch-capable devices too, inside the `PAD_STATUS_MS` 4000 ms freshness window (min 1000, max 10000; fall-through within 250 ms), with the 12-row precedence whose row 1 is the pause line. Nothing in this amendment changes deadzone, axes, or button indices already recorded in steps 1 to 5.

### Protocol gains a pause step (Step 6, new)

Step 6 is appended after Step 5 (Restart). Steps 1 to 5 stand unchanged, including every threshold above. The gate now requires PASS on all six steps in one session on one recorded device.

Procedure: start a round on the physical pad (A to start, as in Step 2), acquire pointer lock if available, then press pad Start (index 9) once; wait; press Start again (release, then press) to resume; repeat with keyboard `P`; hold Start for 2 s and confirm exactly one toggle per physical press.

Pass thresholds, all required:

- One Start press during RUN: status line reads `Paused. P or Start to resume.` within 500 ms; pointer lock is released (`document.pointerLockElement` null) when it was locked; holding Start for 2 s does not resume (one edge, one toggle); release and press resumes, and `secLeft` equals the exact pre-pause value (clock continues from remaining time, never restarts).
- While paused for 2 s with the left stick held forward: player position drift at most 1 world unit, zero shots fired, `secLeft` unchanged; trigger held through the pause fires no shot within 300 ms after resume (release and re-press required).
- Keyboard `P` toggles pause and resume identically (non-repeat; held `P` never double-toggles).
- Pause at expiry: a Start or `P` press after `activeMs` reaches `RUN_MS` (180000 ms) is refused (`paused` stays false) and the round resolves lose with `loseReason` timer (expiry wins the tie).
- Start pressed on TITLE, during TRANSITION, on WIN, or on LOSE changes nothing (no start, no advance; A, Space, Enter, click and touch START keep those jobs).
- With a non-standard mapping, button 9 pause works with the same index and the status line appends ` non-standard layout.`.

Fail if: Start does not pause or resume, a held Start re-toggles, the clock advances or restarts across a pause, any input sticks or fires across the pause/resume boundary, pointer lock is not released on pause, Start acts outside RUN, or pause dodges an expiry already reached.

The protocol's own freshness checks are unchanged and still covered: connect line visible within 3 s of plugging (Step 1; inside the 4000 ms window), disconnect line within 1 s of unplugging (Step 4), both while the pause line (row 1) wins over `padMsg` whenever paused.

### Rerun condition (updated)

What would change this record: a completed six-step protocol run on a physical pad (closes the gate to `VERIFIED-PHYSICAL-HARDWARE` only when all six steps PASS in one session on one recorded device, with the record block complete; any FAIL, including a Step 6 FAIL, reopens the gate as `OPEN-BLOCKED-ON-HARDWARE` with the failing step named), or a change to the pad mapping (now including Start index 9), deadzone, fire path (now including trigger hold-repeat), pause state, or status rendering in `website/games/echo-rounds.html` (reopens it and forces a rerun). Since Session 56 a change to the pad mapping, deadzone, or fire path already forced a rerun; the Session 96 pad-map and fire-path changes (Start index 9 pause, trigger hold-repeat) are therefore covered by the same rerun condition, and the only protocol change is the added Step 6 with its thresholds above. Synthetic harness runs (green, red, balance, mutation) prove code structure only and never close the gate.

## Code impact

None. This file is documentation only. Zero bytes under `website/`. The harness `dev/echo-fps-proof.py` and this record are the Story 129 file set. Session 96 amendment code impact: none for this file (documentation only, zero bytes under `website/`); the code changes ship under Stories 243, 244, and 245.
