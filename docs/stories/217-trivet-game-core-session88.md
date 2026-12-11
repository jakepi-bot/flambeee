# Story 217: TRIVET game core (Session 88, P0)

**Status:** Ready for development (Session 88, 2026-12-11).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (the session bet; if the single-button loop cannot be played end to end by the dev cutoff, cut the whole game per the kill conditions, no partial ship).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/games/trivet.html` (new single file). No other files. Zero changes to any existing game file, the hub, the service worker, or any doc.
**Depends on:** `flambeee-team/design-handoff.md` Session 88 contract (Rook, binding, sections 1-10); `flambeee-team/session-plan.md` scope, kill conditions, and cut order; Story 218 (same-PR hub and cache rider, Riven); Story 219 (proof floor, Kai, green run required before merge).

## Context

Thirteen games ship today and none of them is a one-button hold-and-release timing game about setting down a hot tray. SALTLINE holds to charge and releases to push (hold time converts into push strength, capped). TRIVET inverts the sign: hold time never becomes effect strength, there is no charge variable anywhere, and longer holds only widen the sway that makes late releases worse. The scored variable is tray phase at release, which the player picks by choosing the moment to let go. Five trays, five presses, five set-downs, run total out of 500, zero persistence. This story is the full loop. Copy strings below are final; Rook delegated all user-facing copy to Quinn in contract section 10 and the strings here win over any placeholder in dev notes.

## Functional requirements

FR-1 (file, exact). New file `website/games/trivet.html`, single HTML file, zero dependencies, no network fetch after load. All tuning lives in one `CONFIG` block at the top of the script. No other file is created or changed by this story.

FR-2 (states, exact). States: TITLE, READY, CARRY, SETTLE, DROPSETTLE, END, plus boot which renders TITLE. Sway exists only inside CARRY; the sway clock starts at press (t = 0), never while waiting. Transitions, verbatim from the contract:
- TITLE + press HOLD (pointerdown) or Space keydown (no repeat) or tap Start = CARRY round 1, first pickup press, grip latches, sway clock starts at t = 0, phi0 drawn from run RNG.
- READY round N + press HOLD or Space keydown (no repeat) = CARRY round N, fresh pickup press per tray, sway clock starts at t = 0, phi0 already drawn when the round armed. No auto-hold. CARRY is unreachable except by a press that begins inside READY.
- CARRY + keep holding = CARRY, position follows the sway formula, amplitude grows with t, at MAX_HOLD auto-release fires (grip slips).
- CARRY + release HOLD (pointerup) or Space keyup = SETTLE with points if |x| <= DROP_X, else DROPSETTLE with 0 and clatter copy. Exactly one set-down per press.
- SETTLE or DROPSETTLE + 600 ms timer elapses = READY next round, or END after round 5. All press and release input is ignored while SETTLE or DROPSETTLE is active. No double-fire path. The next tray waits unmoving in READY with no sway until its fresh press latches.
- END + press HOLD or Space or Enter, or tap Again = CARRY round 1 of a fresh run with a fresh run seed. Totals reset, nothing carried over.
- CARRY + pointercancel on the latched pointer = SETTLE or DROPSETTLE treated as a release at current x. Exactly one set-down, never a void round.
- CARRY + second finger pointerdown while latched = CARRY unchanged, extra pointer id ignored, latch stays with the first id.
- CARRY + pointerup with no latch (untracked id, or release after settle) = no change, zero set-downs.
- CARRY holding + tab hidden (visibilitychange) = CARRY frozen, sway clock pauses, on visible resumes from the frozen t. No auto-fail, no auto-release.
- CARRY holding + keydown Space with e.repeat true = CARRY unchanged, held-key auto-repeat never starts a second latch.
- Any state + Space keyup with no latch = no change, ignored.
- END + tab blur or reload = TITLE or END as rendered, nothing stored, so a reload always boots to TITLE with totals at 0. Specified behavior, not data loss.

FR-3 (input map, exact). One control: a single HOLD surface (the tray region plus one labeled hold button, one control, min 44 px short axis at both phone viewports). All input goes through it or the keyboard. pointerdown latches exactly one round; pointerup releases exactly one set-down. Five presses per run, five set-downs. Space keydown/keyup parity with e.repeat ignored. pointercancel counts as release. Second finger ignored. Tab hidden freezes the clock. Forced slip at MAX_HOLD. 600 ms settle lock. Zero-length hold (down and up within one frame) is a legal set-down at near-start phase and scores what it scores. A tap during READY latches CARRY and immediately sets the tray down at near-start phase: legal, exactly one set-down. A finger still down across the SETTLE boundary does not pre-latch the next round; the next press must begin inside READY after the lock clears. Release with no latch in READY is ignored with zero set-downs and the round stays armed.

FR-4 (formulas, exact, units stated). Time t in seconds from press (performance.now delta, wall-clock so frame rate cannot change positions). Distance in CSS px. Points in integer pts.
- Sway: x(t) = A(t) * sin(2 * pi * FREQ * t + phi0) + n(t), clamped to [-FIELD_HALF, FIELD_HALF].
- Amplitude: A(t) = min(A0 + GROW * t, AMAX), in px.
- Wobble (deterministic in t, no RNG after the round starts): n(t) = WOB * 0.5 * (sin(2 * pi * 0.83 * t + 0.6) + sin(2 * pi * 1.31 * t + 2.1)), in px, bounded by [-WOB, WOB].
- Start phase: phi0 = rng() * 2 * pi per round, rng is mulberry32 seeded once per run (seed from Date.now() at run start, or ?seed=N when present, harness-only). Five draws per run, one per round.
- Scoring per round: pts = round(100 * max(0, 1 - |x| / DROP_X)). 100 max, 0 at or beyond DROP_X. A miss (|x| > DROP_X) scores 0 and shows clatter copy.
- Run total: TOTAL = sum of 5 round pts, range 0 to 500.
- Forced slip: if t reaches MAX_HOLD while latched, set-down fires automatically at x(MAX_HOLD) with the same scoring.
- Settle lock: SETTLE_MS = 600 ms of input lock after every set-down.
- Worked check at defaults: at t = 1.0 s, A = 90 + 12 = 102 px; at t = 8.0 s, A = min(90 + 96, 150) = 150 px. A center crossing caught within 10 px scores round(100 * (1 - 10/130)) = 92 pts.

FR-5 (tuning table, exact; single file location `website/games/trivet.html`, CONFIG block; devs change numbers only there).

| Name | Default | Min | Max | Unit and notes |
|---|---|---|---|---|
| ROUNDS | 5 | 3 | 8 | count of trays per run |
| FREQ | 0.5 | 0.3 | 0.8 | Hz, sway frequency; period 2.0 s at default so crossings come every 1.0 s |
| A0 | 90 | 60 | 120 | px, sway amplitude at press |
| GROW | 12 | 6 | 24 | px/s, amplitude growth while held (the cost of waiting) |
| AMAX | 150 | 120 | 180 | px, amplitude cap; stays below FIELD_HALF |
| WOB | 6 | 0 | 12 | px, deterministic wobble amplitude bound |
| DROP_X | 130 | 100 | 160 | px, miss threshold from center |
| FIELD_HALF | 160 | 160 | 160 | px, frozen clamp on tray travel |
| MAX_HOLD | 8.0 | 5.0 | 12.0 | s, grip slip auto-release |
| SETTLE_MS | 600 | 300 | 1200 | ms, input lock after set-down |
| SCORE_MAX | 100 | 100 | 100 | pts per round, frozen by the formula |
| HOLD_MIN_PX | 44 | 44 | 44 | px, short-axis floor of the HOLD control |

Geometry sanity at defaults: AMAX 150 < FIELD_HALF 160, so the clamp binds only via wobble overshoot (150 + 6 = 156, still inside). DROP_X 130 < AMAX 150, so late holds can genuinely miss, which is the teeth of the cost.

FR-6 (zero persistence, exact). No localStorage, no sessionStorage, no IndexedDB, no cookie access anywhere in the file: no read, no write, no key. The play counter pattern (`docs/play-counter-pattern.md`) is explicitly out of scope for TRIVET: the session ruling fixes zero persistence and the counter needs a jakebot consult that was not sought, so TRIVET ships no `flambeee-trivet-plays` key and no best key. A reload boots to TITLE with totals at 0. This is specified, not a bug.

FR-7 (network and layout, exact). Zero network requests after load: no fetch, no XHR, no beacon, no socket, no external URL. Layout: zero horizontal overflow (scrollWidth equals viewport width, 0 px) at 375x667 and 320x568 in every state (TITLE, READY, CARRY, SETTLE, DROPSETTLE, END). One HOLD surface with short axis at least 44 px at both viewports. prefers-reduced-motion: sway stays (it is the mechanic, not decoration); all non-essential animation is disabled and the slip warning becomes text only.

FR-8 (readable state, exact copy). Every string below is byte-exact ASCII. No em dashes, no heavy emoji.
- TITLE: game name plus the line `TRIVET. Hold the hot tray. Let go over the center.` plus the hold instruction `Press and hold to pick up the tray. Let go to set it down.` plus the single HOLD control plus a Start affordance. No score shown (nothing scored yet).
- READY: round line `Tray N of 5. Total T.` (N is 1..5, T is the running total), HOLD control in its unpressed indication, tray rendered at rest at center. No sway, no timer running, nothing to time until the press.
- CARRY: tray marker moving side to side, a fixed center mark on the trivet, round line `Tray N of 5. Total T.`, a held/not-held indication, and a slip warning in the last 2 s before MAX_HOLD reading `Grip slipping. Let go now.` The player reads phase (where the tray is now) and urgency (amplitude visibly wider, slip warning near the cap).
- SETTLE: frozen tray at landing spot, per-round line `Set down +12 px from center. 91 pts.` with the true signed distance and true pts, running total. (Example numbers; the format `Set down {signed}px from center. {pts} pts.` is exact.)
- DROPSETTLE: same layout with 0 pts and the miss line `Clatter. Missed the trivet. 0 pts.`
- Forced slip: the slip line `Grip slipped at 8.0 s. The tray went down where it was.` shown with the scored set-down and its per-round line.
- END: five per-round results, total out of 500, one verdict line naming the total in the exact form `You set 5 trays for 487 of 500.` (example total; the format `You set 5 trays for {total} of 500.` is exact), Again affordance labeled exactly `Again`.
- Palette owns all visual direction: colors, type, and art. Nothing in this story constrains colors, type, or art beyond the legible state lines above.

## Acceptance criteria (BDD)

1. Given TITLE at 375x667, when the HOLD control rect is measured, then its short axis is at least 44 px.
2. Given TITLE, when Space is pressed once, then round 1 of CARRY begins and the tray moves.
3. Given SETTLE after any round except round 5, when the 600 ms lock elapses, then the next round waits in READY with the tray at rest and no sway until a fresh press latches.
4. Given a full run, when presses are counted, then exactly five presses produce exactly five set-downs, one press per tray.
5. Given READY with no latch, when a release event arrives with no preceding press, then it is ignored and no set-down is recorded.
6. Given CARRY with the hold kept down, when tray position is sampled at 0.5 s and at 3.0 s, then the 3.0 s swing envelope is wider than the 0.5 s envelope.
7. Given CARRY, when HOLD is released, then exactly one per-round line appears naming a distance in px and a points value, and the running total rises by that value.
8. Given CARRY, when release happens with the tray beyond the trivet edge, then the round scores 0 and the miss line `Clatter. Missed the trivet. 0 pts.` shows.
9. Given CARRY held with no release, when 8.0 s elapses, then a forced set-down fires once with the slip line `Grip slipped at 8.0 s. The tray went down where it was.` shown.
10. Given CARRY with one finger latched, when a second finger presses and releases, then round count and total are unchanged by the second finger.
11. Given CARRY, when the pointer cancels mid-hold, then exactly one set-down is recorded for that press.
12. Given END showing a total out of 500, when Again is tapped or Space is pressed, then a fresh run starts at round 1 with total 0.
13. Given END at 375x667 and 320x568, when scrollWidth is read, then overflow is 0 px at both viewports.
14. Given a novice policy (release at a random moment between 0.2 s and 3.0 s) and an expert policy (release at a center crossing) each played over seeded runs, when mean totals are compared, then the expert mean exceeds the novice mean by at least 80 points out of 500.
15. Given the shipped file, when it is scanned for storage and network, then there is zero localStorage, sessionStorage, IndexedDB, and cookie access and zero post-load network requests.
16. Given TITLE, READY, CARRY, SETTLE, DROPSETTLE, and END, when each state renders, then its exact copy line from FR-8 appears with the true numbers and no em dash appears anywhere in the file.

## Design acceptance criteria (from Rook's contract, section 7)

- Scenario: Hold floor. Given TITLE at 375x667, when the HOLD control rect is measured, then its short axis is at least 44 px.
- Scenario: Keyboard start. Given TITLE, when Space is pressed once, then round 1 of CARRY begins and the tray moves.
- Scenario: Armed wait. Given SETTLE after any round except round 5, when the 600 ms lock elapses, then the next round waits in READY with the tray at rest and no sway until a fresh press latches.
- Scenario: Five for five. Given a full run, when presses are counted, then exactly five presses produce exactly five set-downs, one press per tray.
- Scenario: Stray release. Given READY with no latch, when a release event arrives with no preceding press, then it is ignored and no set-down is recorded.
- Scenario: Widening swing. Given CARRY with the hold kept down, when tray position is sampled at 0.5 s and at 3.0 s, then the 3.0 s swing envelope is wider than the 0.5 s envelope.
- Scenario: Scored set-down. Given CARRY, when HOLD is released, then exactly one per-round line appears naming a distance in px and a points value, and the running total rises by that value.
- Scenario: Miss. Given CARRY, when release happens with the tray beyond the trivet edge, then the round scores 0 and the line names the miss.
- Scenario: Forced slip. Given CARRY held with no release, when 8.0 s elapses, then a forced set-down fires once with the slip line shown.
- Scenario: Second finger. Given CARRY with one finger latched, when a second finger presses and releases, then round count and total are unchanged by the second finger.
- Scenario: Cancel. Given CARRY, when the pointer cancels mid-hold, then exactly one set-down is recorded for that press.
- Scenario: Again. Given END showing a total out of 500, when Again is tapped or Space is pressed, then a fresh run starts at round 1 with total 0.
- Scenario: No overflow. Given END at 375x667 and 320x568, when scrollWidth is read, then overflow is 0 px at both viewports.
- Scenario: Skill gradient. Given a novice policy and an expert policy each played over seeded runs, when mean totals are compared, then the expert mean exceeds the novice mean by at least 80 points out of 500.

## Out of scope

OUT OF SCOPE: no second file, dependency, framework, or network request; no storage key of any kind (no play counter, no best); no Play today row, no GAMES modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no share line or share image, no daily seed or variation, no score polish beyond the FR-8 lines, no mobile polish beyond first-playable at the two phone viewports, no sound; no change to any existing game file, the hub, or the service worker (Story 218 owns those); no probe or DOM-id promise beyond what Story 219 names (Kai names the probe surface he asserts); no Palette-owned visual choice (colors, type, art); no version tag, blog, Bluesky stage, deploy, or release chain by this story.

## Proof required in the dev record

PROOF: full green `dev/trivet-proof.py` run on the integration tree owned by Story 219 (this story never merges without it): core verb reaches SETTLE with real input at both phone viewports; one press equals one set-down; double-fire yields one result; END reachable in 5 rounds; forced slip at 8.0 s; miss path at 0 pts with the exact miss line; zero storage writes with storage blocked; keyboard Space parity; deterministic ?seed=7 total 487 and ?seed=42 total 492; overflow 0 px at both viewports; HOLD short axis at least 44 px at both viewports.
