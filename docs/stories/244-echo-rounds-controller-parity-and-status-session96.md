# Story 244: Echo Rounds controller parity, status, and controls copy (Session 96, P0b)

**Status:** Ready for development (Session 96, 2026-12-19).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 2).
**Priority:** P0b, user-visible.
**Assigned to:** **Riven** (frontend, single file build; Stories 243 and 244 ship in Riven's ONE dev PR).
**Files touched:** `website/games/echo-rounds.html` ONLY (Riven never edits `dev/`, `website/sw.js`, `docs/`, or any other website file).
**Depends on:** Story 243 (same PR, same file; the `paused` gate and the status precedence row 1 are shared); `flambeee-team/design-handoff.md` Session 96 section 2 (Rook, binding, subsections 2.1 through 2.10); base `107a06c`. Story 245 (Kai verification) follows. Release target: v0.75.0 only if the slice lands.
**Hardware caveat:** The physical gamepad gate stays **OPEN-BLOCKED-ON-HARDWARE** (decision 003). No hardware claim may appear anywhere. The only allowed wording in page copy is verbatim: `Controller support is new and unverified on physical hardware.`

## Summary

Three deliverables in the shipped FPS (`website/games/echo-rounds.html`, 1,386 lines), under jakebot ruling C (controller-complete Echo Rounds slice, decision 028): (1) trigger hold-repeat parity with touch, so holding the right trigger fires on the press edge and repeats every `FIRE_REPEAT_MS` 150 ms through the unchanged `fire()` gate; (2) controller status visible on touch-capable devices, ending the `updateStatus()` early return that hides connect/disconnect lines on touch laptops and tablets, with a pinned precedence table and a bounded freshness window; (3) controls copy (`.keys` plus `#touchHint`) listing the exact controller bindings and pause, keeping the unverified-on-hardware sentence exactly once per device class. No tuning, room, target, score, probe, or layout change.

## Scope / functional requirements

FR-1 (trigger hold-repeat inputs and transitions, exact, contract section 2.1). Pad fire inputs (standard mapping, `pollPad()` every frame):

- Analog trigger: `tv = buttons[7].value` (or 1 when only `pressed`), active when `tv > PAD_TRIGGER_THRESHOLD` (0.25). Digital pads reporting `pressed` behave identically (shipped coercion).
- Press edge: first active poll with `triggerHeld` false and gates `started && !over && !transitionActive && !paused` all true fires exactly once via the unchanged `fire()` (this is the shipped edge, unchanged).
- Hold: while the trigger stays active, every subsequent frame attempts a repeat when `playNow - lastShotAt >= FIRE_REPEAT_MS` (150 ms).
- All attempts go through the single unchanged `fire()` call site with its unchanged gate (`!started || over || transitionActive || paused` returns false before any state write) and its unchanged `FIRE_COOLDOWN_MS` guard (a suppressed attempt costs no ammo, shipped behavior).

Stop conditions (the repeat ceases and does not resume until a fresh press edge): trigger released (`tv <= PAD_TRIGGER_THRESHOLD`), pause entered, transition started, round ended (`over`), pad disconnected or absent (the no-pad branch), `blur`/`visibilitychange` (intent cleared; the latch re-mirrors the physical state on the next poll, so a trigger still held after a window blur re-edges exactly as it does at base). A transition or pause that interrupts a hold requires a release and re-press after the boundary; the same is already true across TRANSITION at base and for touch (touches are cleared at transition start).

Keyboard `F` stays edge-only: `e.repeat` ignored, one shot per press, no repeat, byte-identical handler apart from the added `&& !paused` gate. Touch FIRE keeps its shipped `setInterval(FIRE_REPEAT_MS)` path byte-identical, with `paused` added to the interval's stop condition as defense (the interval is also cleared by `clearTouches()` at pause).

FR-2 (status precedence table, exact and both device classes, contract section 2.2). `updateStatus()` loses its `touchCapable` early return and becomes one precedence chain. First matching row wins; rows 1 to 6 are shared by both device classes; rows 7 to 10 are device-class tails. The ` non-standard layout.` suffix rule is unchanged and applies to whatever line renders, on both classes.

| Row | Condition | Non-touch-capable device renders | Touch-capable device renders |
|---|---|---|---|
| 1 | `paused` | `Paused. P or Start to resume.` | same |
| 2 | `transitionActive` | `Room {N} clear. Ammo carries, clock held. Space or click pushes on.` | `Room clear. Tap NEXT ROOM.` |
| 3 | `over`, win | `RUN CLEAR. Every echo answered.` | same string |
| 4 | `over`, lose timer | `OUT OF LIGHT. Timer expired.` | same string |
| 5 | `over`, lose ammo | `OUT OF LIGHT. Ammo spent.` | same string |
| 6 | `padMsg` set and fresh (touch) / `padMsg` set (non-touch) | `Controller detected. Controller support is new and unverified on physical hardware.` or `Controller disconnected. Keyboard and mouse active.` | same strings, subject to freshness below |
| 7 | touch tail: `!started` | n/a | `Tap START to play.` |
| 8 | touch tail: RUN | n/a | `Room {N} of 3. {C} of 15 cleared.` |
| 9 | non-touch tail: `lockDenied && !locked` | `Pointer lock unavailable. Arrow keys look.` | n/a |
| 10 | non-touch tail: `!started` | `Click to enter the dark room.` | n/a |
| 11 | non-touch tail: `locked` | `Pointer lock active. Mouse look engaged.` | n/a |
| 12 | non-touch tail: else | `Mouse unlocked. Click the canvas to lock the mouse.` | n/a |
| suffix | `padConnected && padMapping !== 'standard'` | append ` non-standard layout.` to the rendered line | same |

Freshness rule (touch-capable devices only): a `padMsg` line renders only while `performance.now() - padMsgAt < PAD_STATUS_MS` (4000 ms), where `padMsgAt` is stamped whenever `padMsg` is assigned (connect, disconnect; the mapping-change path does not re-stamp). When the window closes, the status falls through to the next applicable row within 250 ms (a single-shot timer or an equivalent periodic refresh; the observable requirement is the 250 ms fall-through, the implementation is Riven's). Non-touch-capable devices keep the shipped persistence exactly (no TTL): `padMsg` is only replaced by connect/disconnect or cleared by the shipped pointerlockchange/denyLock paths. Rationale: on touch-capable devices no pointer-lock event ever fires, so without a bounded window the connect line would permanently hide the run line; the 4000 ms window still covers decision 003's protocol checks (connect line within 3 s of plugging, disconnect line within 1 s of unplugging).

While paused the padMsg clock keeps ticking (wall time); after resume an expired `padMsg` does not render. Exact strings are the shipped constants: `CONNECT_LINE`, `DISCONNECT_LINE`, `DENIED_LINE`, `LOCKED_LINE`, `UNLOCKED_LINE`, plus the six touch strings listed above and the new `PAUSE_LINE`. No existing touch string changes by a single character.

Touch controls text: `#touchStartBtn` labels stay `START` / `NEXT ROOM` / `PLAY AGAIN` / `RUNNING` (disabled while running and while paused). No label change, no disabled-state change, no CSS change.

FR-3 (controls copy, exact strings, binding, contract section 2.3).

`.keys` paragraph (visible on non-touch-capable devices only, hidden on touch exactly as today), 397 characters, exactly one occurrence of the unverified sentence:

```
WASD moves where you face. Arrow keys look. F fires along the crosshair. Space or Enter starts, R restarts. P pauses. Click the canvas to grab pointer lock and look with the mouse. Controller: left stick moves, right stick looks, right trigger fires (hold to repeat), A starts, advances and restarts, Start pauses. Controller support is new and unverified on physical hardware. Firing reveals you.
```

`#touchHint` element (visible on touch-capable devices only, class `on`), 187 characters, exactly one occurrence of the unverified sentence:

```
Left stick moves. Drag right side to look. FIRE shoots. P or Start pauses. Controller status shows in the status line above. Controller support is new and unverified on physical hardware.
```

Design notes: each device class shows exactly one copy of the caveat sentence (desktop in `.keys`, touch in the hint), so the required wording is present on every device class. The hint names both pause inputs (`P` or `Start`) and points at `#status` for controller connect/disconnect lines. The old strings are replaced, not appended to; the sentence `Controller support is new and unverified on physical hardware.` appears byte-identically and exactly once in each new string. The forbidden claim scan in the harnesses (`FORBIDDEN_CLAIM = 'full controller support'`) must stay clean over both new strings.

FR-4 (layout constraints, binding, contract section 2.4).

- Text-only change: zero CSS rule, zero markup structure, zero layout property changes. Both strings wrap within their existing `max-width: 640px` centered paragraphs.
- Zero horizontal overflow on `echo-rounds.html` at 375x667 and 320x568 (measured `scrollWidth - clientWidth == 0` at the document level), in TITLE, RUN and paused states.
- Existing touch controls untouched: `#touchStartBtn` and `#touchFireBtn` keep their shipped rects (48 px height at both viewports, flex bases 144 px / 116 px) and remain >= 44 px on the short axis.
- No pause button is added anywhere (no new control, no new 44 px target).

FR-5 (formulas with units, exact, contract section 2.5).

| Quantity | Formula | Units |
|---|---|---|
| Trigger active | `tv > PAD_TRIGGER_THRESHOLD` (0.25) | axis value, unitless 0..1 |
| Press edge fire | fires once when active && `!triggerHeld` && gates pass; `t0 = playNow` at that frame | ms |
| Repeat attempt | each frame while active and gates pass: attempt `fire()` iff `playNow - lastShotAt >= FIRE_REPEAT_MS` (150) | ms |
| Guard (unchanged) | inside `fire()`: refuse if `playNow - lastShotAt < FIRE_COOLDOWN_MS` (150); refusal costs no ammo | ms |
| Effective shot gap | `gap_k` = first frame at or after `lastShotAt + max(FIRE_REPEAT_MS, FIRE_COOLDOWN_MS)`; at 60 fps `gap_k` in [150, 166.7] ms | ms |
| First repeat delay | first frame at or after `t0 + 150` ms, so [150, 166.7] ms at 60 fps | ms |
| Rate ceiling | `1000 / 150 = 6.67` shots per second, identical for hold, fast tapping and (unchanged) cooldown math | shots/s |
| Full drain of 40 rounds | `t_39` (40th shot) in [5850, 6513] ms at 60 fps; contract band [5850, 7000] ms | ms |
| Ammo per target budget | `40 / 15 = 2.67` rounds per target over a run; unchanged | rounds/target |

FR-6 (tuning constants table, exact, contract section 2.6). Single file for every row: `website/games/echo-rounds.html`.

| Name | Default | Min | Max | Single location |
|---|---|---|---|---|
| `PAD_STATUS_MS` (new) | 4000 | 1000 | 10000 | constants block, one new line next to `FIRE_REPEAT_MS`; touch-capable devices only |
| `PAD_TRIGGER_THRESHOLD` | 0.25 | 0.25 | 0.25 (frozen) | constants block |
| `FIRE_REPEAT_MS` | 150 | 150 | 150 (frozen) | constants block |
| `FIRE_COOLDOWN_MS` | 150 | 150 | 150 (frozen) | constants block |
| Trigger button index | 7 | 7 | 7 (frozen) | `pollPad()` |
| Start button index | 9 | 9 | 9 (frozen) | `pollPad()` |
| A button index | 0 | 0 | 0 (frozen) | `pollPad()` |
| `.keys` copy | the 397-char string of 2.3 | n/a (string, exact) | n/a (string, exact) | `.keys` paragraph in the body markup |
| `#touchHint` copy | the 187-char string of 2.3 | n/a (string, exact) | n/a (string, exact) | `#touchHint` paragraph in the body markup |
| `CONNECT_LINE` / `DISCONNECT_LINE` | shipped strings, unchanged | n/a (string, exact) | n/a (string, exact) | constants block |
| Touch status strings (6) | shipped strings, unchanged | n/a (string, exact) | n/a (string, exact) | `touchStatus()` |
| `PAD_STATUS_MS` fall-through budget | 250 ms | 100 | 1000 | acceptance band, harness `touch-07` |

FR-7 (edge cases and failure modes, exact, contract section 2.7).

Edge cases:

- Analog trigger chatter around 0.25: every crossing to active with the latch false is a new edge; spend is still capped by the 150 ms guard at 6.67 shots/s, so chatter cannot out-shoot the cooldown (no debounce is added; shipped edge semantics preserved).
- Trigger held through pause: no shot on resume until release and re-press (latch mirror rule of 1.1).
- Trigger held through the room-clearing shot (transition starts inside `fire()`): repeat stops during TRANSITION; after advancing, a still-held trigger does not auto-fire (latch mirrored during transition, shipped).
- Trigger held through disconnect: the no-pad branch stops the repeat; a reconnect while still held is a fresh device edge and may fire once (fresh device state, cooldown still caps the rate). This matches plugging in with the trigger already held at base.
- Non-standard mapping: same indices (7/9/0), repeat and pause work, suffix appended to every rendered line including the pause and end lines (shipped suffix rule).
- `padMsg` set while paused: hidden behind row 1; after resume it renders only if still inside its freshness window (touch) or as shipped (non-touch).
- `padMsg` freshness vs the decision 003 protocol: connect line visible within 3 s, disconnect within 1 s, both inside the 4000 ms window; the protocol's own record block is untouched.
- Touch-capable laptop with a mouse: lock lines (rows 9 to 12) still never render on touch-capable devices (shipped behavior, no regression); pad status now does render.
- `.keys` hidden on touch: the hint is the only controller copy on touch, which is why it carries the caveat sentence.
- Longer copy on a 320 px screen: both paragraphs wrap; horizontal overflow stays 0 px; document may grow vertically (allowed, no horizontal or fixed-height constraint exists on these paragraphs).

Failure modes and their guards:

- Repeat bypasses the lit gate or the fire gate: every attempt is the single `fire()` call site; harness `pad-01` asserts `unlitHits` stays 0 on a disciplined leg and that suppressed attempts cost no ammo.
- Phantom double-fire at pause/resume/transition boundaries: latch mirror rule; harness asserts `shots` unchanged across each boundary with input held.
- Touch status strings regress: all six strings asserted byte-exact in `copy-*` and `touch-07` legs; any drift is FAIL 1, never a loosened assertion.
- `padMsg` permanently hiding the run line on touch: freshness window plus the 250 ms fall-through assertion in `touch-07`.
- Copy overflow at 320: `layout-01` measures 0 px at both viewports.
- Hardware claim creeping into new copy: forbidden-claim scan over both new strings plus an exact-count assertion (the caveat sentence exactly once per string).
- `FIRE_REPEAT_MS` or threshold silently changed: frozen rows in 2.6 plus the frozen-span check re-pin (section 3.4).

FR-8 (balance rationale and simulation plan, exact, contract section 2.10). Rationale: hold-repeat changes the floor of fire rate, not the ceiling. The ceiling is `FIRE_COOLDOWN_MS`: 6.67 shots/s, which fast F tapping and fast clicking already reach today, so hold-to-fire grants no rate a skilled tapper lacks; it only removes the tap effort. The budget math is unchanged: 40 rounds, 15 targets, 2.67 rounds per target, full drain in 5.85 s of hold. The light-ammo discipline still punishes spraying, because a shot at a dark in-cone target wastes a round while only its 500 ms pulse primes the next one, and switching targets while holding wastes rounds into empty space. The simulation gates below check exactly that: disciplined hold-play stays winnable at the unchanged budget, spraying stays worse, and hold sits within a hair of fast tapping.

Simulation plan (mirror is a static Python model inside `dev/echo-fps-proof.py --balance`, sharing no code with the page, constants transcribed from `echo-rounds.html`; frame step 16.667 ms, play-time driven, rooms/targets/phases/positions exact, lit gate evaluated at fire time before the shot's own pulse, cooldown 150 ms, aim error per target drawn as `(mulberry32(seed) draw - 0.5) * 0.16` radians with a hit iff `abs(error) <= HIT_CONE_HALF` 0.06 and a fresh draw on a miss):

| Arm | Policy |
|---|---|
| A, disciplined hold | select the nearest uncleared target that is lit now; hold the trigger only while it is lit; retarget on clear; wait when nothing is lit |
| B, naive hold-spray | fixed room/index target order, aim switches only after a clear, trigger held continuously regardless of lit state |
| C, fast tap-spray | same as B but attempts fire every 166.7 ms (a fast human tapper, pre-change equivalent of B) |

| Gate | Threshold | Notes |
|---|---|---|
| T1 | win(A) >= 0.90 over seeds 1..500 | careful play finishes the run at the unchanged budget |
| T2 | mean `ammoLeft` of A at WIN >= 2 | win is not razor-thin |
| T3 | win(A) - win(B) >= 0.30 | discipline pays; spray is punished |
| T4 | mean shots(B) - mean shots(A) >= 6 | spray spends materially more ammo |
| T5 | abs(win(B) - win(C)) <= 0.10 | hold-repeat adds no win rate beyond fast tapping |
| T6 | every successful shot gap >= 150 ms; 40-round drain in [5850, 7000] ms | cadence band, also asserted live by `pad-01` |

Run counts: mirror 500 seeds x 3 arms = 1500 runs (static, seconds); browser cadence 6 runs x 3 s hold plus one 40-round drain (default path, about 1 minute); browser sanity `balance-03-discipline-vs-spray` 4 full rounds (2 disciplined-hold wins with `ammoLeft >= 1` at seeds 7 and 42, 2 naive-spray LOSE ammo at seeds 7 and 42, `?time` instruments allowed).

Plan B for the balance work, in order: (1) drop the spray browser leg (`balance-03` spray half), mirror keeps the spray claim; (2) `balance-02` seeds 12 to 6, thresholds scale to >= 5/6 outcome equality and >= 4/6 on the deltas; (3) mirror seeds 500 to 100 with T1 to T5 unchanged. Never cut: the cadence legs, the F edge-only leg, T1, T3 and T4, and at least one real-browser full round won with hold-fire discipline at `RUN_AMMO_BUDGET` 40 before v0.75.0. A missed T1 to T5 threshold is a design finding for Rook before merge, never a loosened number.

## BDD scenarios

**Scenario 1: Trigger hold repeats at the cooldown cadence.**
Given a run with the right trigger pressed once, when the trigger stays above 0.25 for 3.0 s, then exactly one shot lands on the press edge and further shots land with every gap in [150, 166.7] ms at 60 fps, `ammoLeft` decreases by exactly the shot count, and no gap is ever below 150 ms.

**Scenario 2: Full magazine drains inside the contract band.**
Given the trigger held until the magazine is empty at default budget, when measured, then 40 rounds are spent in [5850, 7000] ms of hold and the round ends with `loseReason` ammo (or earlier WIN).

**Scenario 3: Every stop condition halts the repeat.**
Given the trigger released mid-hold, when 500 ms passes, then no further shot fires; the same stop holds for pause entered, transition started, round ended and pad disconnected.

**Scenario 4: Keyboard F stays edge-only.**
Given keyboard F held down for 2.0 s, when counted, then exactly 1 shot fires (edge-only, unchanged).

**Scenario 5: Touch FIRE cadence is unchanged.**
Given touch FIRE held for 2.0 s, when counted, then the shipped cadence still produces one shot per 150 ms attempt with no regression (existing touch legs green).

**Scenario 6: Connect status renders on a touch-capable viewport, then ages out.**
Given a touch-capable viewport with a synthetic pad connected, when the connect event fires, then `#status` shows `Controller detected. Controller support is new and unverified on physical hardware.` within 1 s; with a non-standard mapping the suffix ` non-standard layout.` is appended; 4000 ms after the event (within 250 ms) the line falls through to `Tap START to play.` or the run line.

**Scenario 7: Disconnect status renders on touch, pause wins over both.**
Given a touch-capable viewport mid-run, when the pad disconnects, then the disconnect line shows within 1 s and the run line returns after the freshness window; while paused, the pause line wins over both.

**Scenario 8: Pause precedence holds on touch-capable devices.**
Given a touch-capable viewport, when pad Start pauses and resumes, then the status precedence of section 2.2 holds at every step with byte-exact strings.

**Scenario 9: Desktop status path is unchanged.**
Given the desktop (non-touch) status path, when compared with base, then rows 2 to 12 render byte-identical strings in the shipped order for the same facts (no regression on any existing `echo-fps-proof` status assertion).

**Scenario 10: Copy, overflow and touch rects hold at both phone viewports.**
Given 375x667 and 320x568, when the page is measured in TITLE, RUN and paused, then horizontal overflow is 0 px, `.keys` text equals the 397-char string exactly once on desktop (hidden on touch), `#touchHint` text equals the 187-char string exactly once on touch (class `on`), and `#touchStartBtn`/`#touchFireBtn` keep their shipped rects (>= 44 px short axis).

**Scenario 11: Caveat sentence appears exactly once per string, no forbidden claim.**
Given the full `.keys` and hint strings, when scanned, then `Controller support is new and unverified on physical hardware.` appears exactly once in each, the phrase `full controller support` appears nowhere, and no other public copy claims hardware verification.

**Scenario 12: A real keyboard/mouse full round wins on the changed head.**
Given a full three-room round driven by keyboard plus real pointer lock with mouse-aimed fire on the changed head, when it completes, then the outcome is WIN with 15 lit hits, `unlitHits` 0, and zero page errors (round-01, alongside the unchanged keyboard-only check-08).

## Acceptance criteria

- **AC-1.** Trigger press edge fires exactly once via the unchanged `fire()`; a continuous hold above `PAD_TRIGGER_THRESHOLD` 0.25 repeats at `FIRE_REPEAT_MS` 150 ms (every gap in [150, 166.7] ms at 60 fps, never below 150 ms), always through the single `fire()` call site with its unchanged gate and `FIRE_COOLDOWN_MS` guard; suppressed attempts cost no ammo. Full 40-round drain lands in [5850, 7000] ms.
- **AC-2.** Repeat stops, with no shot in the following 500 ms, on each of: trigger release, pause entered, transition started, round ended, pad disconnected or absent. A hold interrupted by pause or transition resumes only after release and re-press. Keyboard F stays edge-only (exactly 1 shot for a 2.0 s hold) and the touch FIRE path stays byte-identical.
- **AC-3.** `updateStatus()` renders the 12-row precedence table of FR-2 on every device class: row 1 paused `Paused. P or Start to resume.`; row 2 transition strings; rows 3 to 5 the three end strings; row 6 `padMsg` (connect/disconnect lines); rows 7 to 8 the touch tails; rows 9 to 12 the non-touch tails; the ` non-standard layout.` suffix appended to whatever line renders when `padConnected && padMapping !== 'standard'`, on both classes. No existing touch string changes by a single character, and rows 2 to 12 are byte-identical to base on desktop.
- **AC-4.** Freshness on touch-capable devices: a `padMsg` line renders only while `performance.now() - padMsgAt < PAD_STATUS_MS` (4000 ms; `padMsgAt` stamped on connect/disconnect assignment only); on expiry the status falls through to the next applicable row within 250 ms. Non-touch-capable devices keep shipped persistence (no TTL). While paused the freshness clock keeps ticking in wall time.
- **AC-5.** Copy is byte-exact: `.keys` equals the 397-char string of FR-3 (desktop only, still `display: none` on touch); `#touchHint` equals the 187-char string of FR-3 (class `on` on touch). The sentence `Controller support is new and unverified on physical hardware.` appears exactly once in each; `full controller support` appears nowhere; no other copy claims hardware verification.
- **AC-6.** Layout: zero CSS rule, markup structure, or layout property change; zero horizontal overflow (`scrollWidth - clientWidth == 0`) at 375x667 and 320x568 in TITLE, RUN and paused; `#touchStartBtn`/`#touchFireBtn` keep shipped rects (48 px height, flex bases 144 px / 116 px, >= 44 px short axis); no pause button added anywhere.
- **AC-7.** No change to the light-ammo rule, room layout, `TARGET_POS`/`ROOM_POS_2`/`ROOM_POS_3`, targets, scoring (`HIT_PTS` 100, `ROOM_BONUS` 250, `AMMO_BONUS` 25, `TIME_BONUS` 5), any movement/fire/timer constant, `RUN_AMMO_BUDGET` 40, `RUN_MS` 180000, or any existing probe field. Constants frozen per FR-6 (`PAD_TRIGGER_THRESHOLD` 0.25, `FIRE_REPEAT_MS` 150, `FIRE_COOLDOWN_MS` 150, indices 7/9/0; `PAD_STATUS_MS` 4000 within [1000, 10000]).
- **AC-8.** Balance gates hold: T1 win(A) >= 0.90 (seeds 1..500), T2 mean `ammoLeft` of A at WIN >= 2, T3 win(A) - win(B) >= 0.30, T4 mean shots(B) - mean shots(A) >= 6, T5 abs(win(B) - win(C)) <= 0.10, T6 cadence band; browser sanity `balance-03` 2 disciplined-hold wins with `ammoLeft >= 1` at seeds 7 and 42 and 2 naive-spray LOSE ammo at seeds 7 and 42. A missed T1 to T5 threshold is a design finding for Rook, never a loosened number.
- **AC-9.** Verification plan: `pad-01-trigger-hold-repeat`, `pad-01b-check09-cadence-band` (shots delta in [1, 3] with ammo delta == shots delta in both harnesses), `pad-02-f-edge-only`, `round-01-keyboard-mouse-full-round`, `touch-07-pad-status`, `copy-01-keys-line`, `copy-02-touch-hint`, `layout-01-copy-overflow` (Story 245) all PASS; existing `echo-fps-proof` and `echo-touch-proof` legs stay green with no threshold edits apart from the mandated `pad-01b` band and the frozen-span re-baseline. Any single miss = not green.
- **AC-10.** Culture and scope: plain punctuation, exact numbers, no em dashes, no PII; the gate stays OPEN-BLOCKED-ON-HARDWARE and the only hardware wording is the verbatim caveat sentence; zero bytes outside `website/games/echo-rounds.html` for this story (Story 243 shares the file in the same PR; Story 245 owns `dev/` and `website/sw.js` line 21).

## Design acceptance criteria (Rook, observable BDD, contract section 2.9, kept separate)

These are Rook's design acceptance criteria from contract section 2.9, copied as observable scenarios. They are distinct from the functional criteria above. Rook reviews the build against these; Scout turns them into test cases.

- Given a run with the right trigger pressed once, when the trigger stays above 0.25 for 3.0 s, then exactly one shot lands on the press edge and further shots land with every gap in [150, 166.7] ms at 60 fps, `ammoLeft` decreases by exactly the shot count, and no gap is ever below 150 ms.
- Given the trigger held until the magazine is empty at default budget, when measured, then 40 rounds are spent in [5850, 7000] ms of hold and the round ends with `loseReason` ammo (or earlier WIN).
- Given the trigger released mid-hold, when 500 ms passes, then no further shot fires; the same stop holds for pause entered, transition started, round ended and pad disconnected.
- Given keyboard F held down for 2.0 s, when counted, then exactly 1 shot fires (edge-only, unchanged).
- Given touch FIRE held for 2.0 s, when counted, then the shipped cadence still produces one shot per 150 ms attempt with no regression (existing touch legs green).
- Given a touch-capable viewport with a synthetic pad connected, when the connect event fires, then `#status` shows `Controller detected. Controller support is new and unverified on physical hardware.` within 1 s; with a non-standard mapping the suffix ` non-standard layout.` is appended; 4000 ms after the event (within 250 ms) the line falls through to `Tap START to play.` or the run line.
- Given a touch-capable viewport mid-run, when the pad disconnects, then the disconnect line shows within 1 s and the run line returns after the freshness window; while paused, the pause line wins over both.
- Given a touch-capable viewport, when pad Start pauses and resumes, then the status precedence of section 2.2 holds at every step with byte-exact strings.
- Given the desktop (non-touch) status path, when compared with base, then rows 2 to 12 render byte-identical strings in the shipped order for the same facts (no regression on any existing `echo-fps-proof` status assertion).
- Given 375x667 and 320x568, when the page is measured in TITLE, RUN and paused, then horizontal overflow is 0 px, `.keys` text equals the 397-char string exactly once on desktop (hidden on touch), `#touchHint` text equals the 187-char string exactly once on touch (class `on`), and `#touchStartBtn`/`#touchFireBtn` keep their shipped rects (>= 44 px short axis).
- Given the full `.keys` and hint strings, when scanned, then `Controller support is new and unverified on physical hardware.` appears exactly once in each, the phrase `full controller support` appears nowhere, and no other public copy claims hardware verification.
- Given a full three-room round driven by keyboard plus real pointer lock with mouse-aimed fire on the changed head, when it completes, then the outcome is WIN with 15 lit hits, `unlitHits` 0, and zero page errors (round-01, alongside the unchanged keyboard-only check-08).

## Plan B (binding, contract section 2.8, cut order)

If the full contract cannot be built in one dev wave, cut in this order and nothing else:

1. Hint copy fallback (if the 187-char hint causes any layout or overflow finding that text alone cannot fix): drop the caveat sentence from the hint only, keeping `Left stick moves. Drag right side to look. FIRE shoots. P or Start pauses. Controller status shows in the status line above.` The caveat remains present on touch via `CONNECT_LINE` on pad connect, and byte-exact in `.keys`. This is the only copy cut permitted.
2. `PAD_STATUS_MS` 4000 to 2500 if the 4000 ms window causes any status finding (constant-only change, min 1000 respected).
3. Nothing else is cuttable in this story.

Never cut: trigger hold-repeat (edge plus `FIRE_REPEAT_MS` cadence through the unchanged `fire()` gate), pad status rendering on touch-capable devices (at minimum connect and disconnect lines with the contracted precedence), the sentence `Controller support is new and unverified on physical hardware.` in `.keys`, zero horizontal overflow at 375x667 and 320x568, the 48 px touch controls byte-identical, keyboard F edge-only, and the touch FIRE path byte-identical.

Balance Plan B (contract section 2.10), in order: (1) drop the spray browser leg (`balance-03` spray half), mirror keeps the spray claim; (2) `balance-02` seeds 12 to 6, thresholds scale to >= 5/6 outcome equality and >= 4/6 on the deltas; (3) mirror seeds 500 to 100 with T1 to T5 unchanged. Never cut: the cadence legs, the F edge-only leg, T1, T3 and T4, and at least one real-browser full round won with hold-fire discipline at `RUN_AMMO_BUDGET` 40 before v0.75.0.

## Dependencies and collision notes

- Stories 243 and 244 ship in Riven's ONE dev PR touching ONLY `website/games/echo-rounds.html`. Riven never edits `dev/`, `website/sw.js`, `docs/`, or any other website file. The `paused` gate added to `fire()` in Story 243 and the repeat arithmetic here touch the same call site; land them together.
- Story 245 (Kai, verification) follows in the same or a parallel PR and must be able to verify both 243 and 244; it touches ONLY `dev/*.py` harness files and `website/sw.js` line 21 (`CACHE_VERSION` 54 to 55). Kai never edits `website/games/echo-rounds.html`.
- This resolves the session-plan dependency-line ambiguity (it listed `website/sw.js` under Riven): the design-handoff section 3 and story table assign the `sw.js` bump to Story 245/Kai, so Kai owns `website/sw.js` line 21.
- Story 245 carries the mandated check-09 cadence-band amendment (`pad-01b`) and the frozen-span re-baseline in `dev/echo-touch-proof.py`; without them the correct Story 244 build fails the shipped harnesses.
- Story 246 (Quinn) is docs-only on the Session 96 docs PR and must land on main before the 01:55 dev wave.
- Contract is binding: if a story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing; flag the discrepancy to Rook before the PR opens.
- Palette owns colors, type, and decoration; this story owns only behavior, exact strings, and layout invariants. Zero CSS or markup-structure change.

## Out of scope (explicit)

OUT OF SCOPE: no game 17 and no new game file; no hub card, hero, `GAME_ORDER`, `DAILY_ORDER` or Play-today change; no seventh app; no distribution action; no traffic-zero interpretation before 2026-12-31; no hardware claim (gate stays OPEN-BLOCKED-ON-HARDWARE); no native work or new dependency; no changes to the other 15 games or the 6 apps; no `src/` work; no cron or config change; no Tailscale action; no pause for any game other than Echo Rounds; no new touch pause button or control; no CSS, markup-structure or layout change beyond the two copy strings; no keyboard F repeat; no touch FIRE path change; no share line, storage key or play-counter change; no roster count change (16 games, 6 apps, 23 pages, sitemap 23, precache 29); no proof harness or cache bump (Story 245); no docs or decision (Story 246); no release, tag, blog, post or deploy by this story.

## Files touched

- Modified: `website/games/echo-rounds.html` ONLY (the trigger hold-repeat in `pollPad()`, the `updateStatus()` precedence chain with `PAD_STATUS_MS`, and the two copy strings; Stories 243 and 244 share this one file in Riven's ONE dev PR).
- No other file is touched by this story. Rook reviews the built artifact for mechanic fidelity, never code style.

## Proof required in the dev record

PROOF: `dev/echo-fps-proof.py` (Story 245) exits 0 on the merged tree with `pad-01-trigger-hold-repeat` (gaps >= 150 ms, >= 90 percent <= 166.7 ms, mean in [150, 175] ms; 40-round drain in [5850, 7000] ms; all five stop conditions verified; suppressed attempts cost no ammo), `pad-01b-check09-cadence-band` (shots delta in [1, 3], ammo delta == shots delta, both harnesses), `pad-02-f-edge-only` (exactly 1 shot) and `round-01-keyboard-mouse-full-round` (WIN, 15 lit hits, `unlitHits` 0, zero page errors) PASS, and `dev/echo-touch-proof.py` exits 0 with `touch-07-pad-status` (connect/disconnect lines within 1 s, fall-through within 250 ms after 4000 +/- 500 ms), `copy-01-keys-line` (397 chars, caveat exactly once), `copy-02-touch-hint` (187 chars, caveat exactly once) and `layout-01-copy-overflow` (0 px at 375x667 and 320x568) PASS. The red anchor against `107a06c` exits 2 naming findings R6 to R9 for this story (R1 to R5 belong to Story 243); `NOT HARDWARE` present on every run; zero page errors. Rook's design review is APPROVED with zero blocking findings before release; Scout GO on the merged artifact. No claim of physical hardware verification anywhere.
