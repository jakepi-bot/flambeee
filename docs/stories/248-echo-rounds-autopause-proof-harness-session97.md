# Story 248: Echo Rounds auto-pause proof harness and cache pins (Session 97, P0b)

**Status:** Ready for development (Session 97, 2026-12-20).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 2).
**Priority:** P0b, tooling (zero served bytes beyond `website/sw.js` line 21).
**Assigned to:** **Kai** (backend, harness and pins; the same or a parallel dev PR to Riven's Story 247, able to verify Story 247).
**Files touched:** `dev/*.py` harness files and pin constants ONLY, plus `website/sw.js` line 21 (`CACHE_VERSION` 55 to 56, exactly one line, `PRECACHE_URLS` 29 entries byte-identical), plus the `dev/discovery-proof.py` `ECHO_BODY_ANCHOR` re-pin. Kai never edits `website/games/echo-rounds.html` or any other `website/` file.
**Depends on:** Story 247 (the behavior under proof, Riven's file, `website/games/echo-rounds.html` only); `flambeee-team/design-handoff.md` Session 97 sections 2 and 3.3 (Rook, binding, subsections 2.1 through 2.6 and 3.3); base `bb47f1f` (red anchor). Release target: v0.75.1 patch only if the slice lands.
**Hardware caveat:** The physical gamepad gate stays **OPEN-BLOCKED-ON-HARDWARE** (decision 003, as amended Session 96). Every harness run prints its `NOT HARDWARE` line unchanged; no run makes a controller-support claim. Synthetic pad proof closes nothing.

## Summary

Real-browser proof for Story 247 plus the earned cache bump. Extend `dev/echo-fps-proof.py` (desktop context) and `dev/echo-touch-proof.py` (touch context) with binding autopause legs: a real hidden-tab leg gated on a proven precondition, a synthetic hidden sub-leg, a window-blur leg, predicate sub-cases, an expiry-wins leg, a held-input leg, and a touch-only no-strand leg. Red anchor `--red-anchor bb47f1f` exits 2 naming exactly `autopause-01`, `autopause-02`, `autopause-03` (resume-path sub-case), and `autopause-05`. Sweep live cache pins 55 to 56 across the 8 dev files of contract section 3.3, bump `website/sw.js` line 21 from 55 to 56 on exactly one line (precache 29 byte-identical), and re-pin `ECHO_BODY_ANCHOR` to the sanctioned merged echo commit. Harness-only evidence is never presented as a real-browser proof.

## Scope / functional requirements

FR-1 (legs, states, inputs, transitions, exact, contract section 2.1). Extend `dev/echo-fps-proof.py` (desktop context) and `dev/echo-touch-proof.py` (touch context). New leg names are binding:

| Leg | File | Procedure (observable steps) | Pass assertions |
|---|---|---|---|
| `autopause-01-hidden-tab` | `dev/echo-fps-proof.py` | Start RUN (`?time=180` default). Attempt a real hide via CDP (lifecycle frozen, then background-tab focus steal). Precondition gate BEFORE trusting any freeze number: `document.hidden === true` AND the probe `frames` counter stops advancing over a 500 ms window (rAF throttled; the FR-9 frozen-delta evidence). Then hold hidden 0.7 s / 2.5 s / 10 s across cycles, return visible | `paused === true`; status exactly `Paused. P or Start to resume.` (+ shipped non-standard suffix only if applicable); `secUsed`/`activeMs` delta exactly 0 across each hidden interval; no expiry while hidden; stays paused on visible (no auto-resume); `P` resumes; `secLeft` at resume equals `secLeft` at pause (mid-second sampling); zero page errors. If `document.hidden` never becomes true on this box: leg records SKIP naming the bound, and the synthetic sub-leg below runs instead |
| `autopause-01-hidden-synthetic` | `dev/echo-fps-proof.py` | Same assertions, but the hidden edge is produced by forcing `document.hidden` true and dispatching `visibilitychange` from the page. Labelled synthetic in all output; never counted as the real-tab proof | handler-level proof only: paused, freeze math, no auto-resume, exact resume. Runs whenever the real leg SKIPs; also runs alongside a real PASS as a cheap repeat |
| `autopause-02-window-blur` | `dev/echo-fps-proof.py` | Start RUN, acquire pointer lock if available. Produce a real window blur (focus steal to a second page, with a harness-side blur-event counter injected before page scripts proving the event fired; synthetic `window` blur dispatch as labelled fallback only if focus steal cannot be observed). Return focus | `paused === true` sampled only after `paused === true` is confirmed (Session 96 `pause-03` sampling rule); freeze delta 0; pointer lock released when it was held; status row 1 exact; `inputMode` unchanged across the edge; no auto-resume on focus; `P` resumes with exact remaining; zero page errors |
| `autopause-03-predicate` | `dev/echo-fps-proof.py` | Sub-cases: (a) resume path present (desktop) pauses on blur; (b) non-RUN states TITLE, TRANSITION, WIN, LOSE: blur/hidden never pauses (clearHeld only, `paused` stays false, status never row 1 from the edge); (c) blur while already paused (manual `P` pause): stays paused, `pausedAt`/`pausedMs` unchanged by the edge, latches preserved (proven by `autopause-05`); (d) repeated edges: blur+hidden pair and triple-fire are idempotent, identical probe state after each | every sub-case green; (b) each of the 4 states checked, not sampled |
| `autopause-04-expiry-wins` | `dev/echo-fps-proof.py` | `?time=3` (RUN_MS 3000). In-page synchronous dispatch: busy-check `__echo.secUsed` inside one evaluate and dispatch the blur edge in the same evaluate at/after the boundary (deterministic; no cross-process race). Accept-side control at `secUsed` in [2.95, 3.0) | refused side: `paused` stays false, round resolves lose/`timer` with no grace; accepted side: `paused` true, resume continues the remaining <50 ms to expiry. 3 runs each, identical |
| `autopause-05-held-input` | `dev/echo-fps-proof.py` | Synthetic pad (existing injection, `NOT HARDWARE` line preserved). Hold trigger, then blur-edge auto-pause; return; resume with `P` while trigger still held; then release and re-press. Separately: Start held through auto-pause; A held through auto-pause; W held through auto-pause | held trigger: zero shots for >=300 ms post-resume, fires only after release+re-press; held Start: no phantom resume (stays paused >=500 ms); held A: no phantom start/advance; held W: `moveSteps` frozen while paused, no drift; pointer lock released; status row 1 exact; zero page errors |
| `autopause-touch-01-no-strand` | `dev/echo-touch-proof.py` | Touch context (touchCapable, session driven by real touch path so `inputMode === 'touch'`, no pad): start via touch START, move/fire by touch, then blur + forced-hidden edges. Positive controls in the same file: (i) same touch context WITH synthetic pad connected auto-pauses and pad Start resumes; (ii) touch context driven by keyboard (`inputMode === 'keyboard'`) auto-pauses and `P` resumes | touch-only: `paused` stays false after edges, clock keeps today's behavior (`secUsed` advances), touch stick zeroes (clearHeld ran), touch move/fire still work after return; controls (i)/(ii): auto-pause fires and the named resume input exits it. All 35 existing checks unchanged and green, including `copy-01`/`copy-02` (397/187), `layout-01`, `touch-07`, frozen-span check vs `d2632b8` |

Existing legs stay byte-compatible and green unchanged: `pause-01` to `pause-05`, `pad-01`/`pad-01b`/`pad-02`, `round-01`, `--balance` 3/3 in the fps harness; all 35 checks in the touch harness. `NOT HARDWARE` lines print on every run of both harnesses, unchanged.

FR-2 (red anchor, binding, contract section 2.1). `--red-anchor bb47f1f` on the pre-fix base exits 2, naming exactly these missing-fix findings: `autopause-01` (hidden edge does not pause at base), `autopause-02` (blur edge does not pause at base), `autopause-03` resume-path-present sub-case (no auto-pause at base), `autopause-05` (no auto-paused state to hold input through at base). By design `autopause-04` and `autopause-touch-01` pass at base (they guard overreach: expiry refusal and touch no-stranding are already true pre-fix) and must not appear in the red list. The Session 96 red anchor (`RED_BASE '107a06c'`, findings R1 to R9) is unchanged.

FR-3 (formulas and tolerances, exact, contract section 2.2).

| Quantity | Formula / tolerance | Units |
|---|---|---|
| Freeze oracle | `secUsed(after) - secUsed(before) = 0` across each autopause interval, sampled after `paused === true` is confirmed | s, delta exactly 0 |
| Sample-after-pause rule | assert `paused === true` before sampling freeze state (Session 96 `pause-03` lesson) | - |
| Resume continuity | `secLeft` at resume equals `secLeft` at pause when sampled mid-second; external-poll resume sampling latency <= 250 ms (Session 96 NB-3, carried) | s / ms |
| Paused accumulation | after resume, probe `pausedMs` increased by the hidden/blurred wall duration (tolerance: harness sampling, +/-50 ms) | ms |
| Expiry boundary | RUN_MS 3000 ms at `?time=3`; refused iff edge-time `activeMs >= 3000` | ms |
| Held-trigger window | zero shots for >=300 ms post-resume while trigger held (Session 96 Step 6 threshold, carried) | ms |
| Real-hidden precondition | `document.hidden === true` AND probe `frames` delta 0 over 500 ms, both proven before any freeze assertion is trusted | boolean / count |

FR-4 (tuning constants and pins, binding table, contract section 2.3).

| Name | Default | Min | Max | Single file location | Status |
|---|---|---|---|---|---|
| `CACHE_VERSION` | 56 (was 55) | strictly increasing | - | `website/sw.js` line 21 (exactly one line) | changed by this story, Kai only |
| `PRECACHE_URLS` entries | 29 | 29 | 29 | `website/sw.js` lines 24-54 (echo-rounds.html already line 44) | frozen, byte-identical |
| `EXPECTED_CACHE` / `CACHE_VERSION_EXPECTED` / `SW_CACHE_EXPECTED` | 56 (was 55) | 56 | 56 | the 8 dev files in contract section 3.3, one pinning constant each | swept by this story |
| `ECHO_BODY_ANCHOR` | sanctioned merged `echo-rounds.html` commit (was `"7b84338"`) | must equal the merged Story 247 commit | - | `dev/discovery-proof.py` line 43 | re-pinned by this story after merge; unexpected body edits still fail S5 |
| Autopause red base | `'bb47f1f'` | fixed SHA | - | `dev/echo-fps-proof.py` (`--red-anchor` base for the new legs) | new, this story |
| Exit discipline | PASS 0 / FAIL 1 / RED 2 / SKIP 3 | exact | exact | both harnesses | frozen, unchanged |
| Hidden-cycle durations | 0.7 s / 2.5 s / 10 s | - | - | `dev/echo-fps-proof.py` new legs | harness parameters, this story |
| Repeat counts | hidden 5x, blur 5x, fps green 3x identical, touch green 2x identical | - | - | run procedure, contract section 2.6 | binding thresholds |

FR-5 (cache pin sweep 55 to 56 and grep gate, binding, contract section 3.3). Sweep these live pins (verified by grep on 2026-12-20 at `bb47f1f`; Kai re-greps at dev time and sweeps any additional live hit):

| File | Live 55 pin to move to 56 |
|---|---|
| `dev/hub-truth-proof.py` | `CACHE_VERSION_EXPECTED = 55` (line 88) and its docstring mention |
| `dev/empty-hands-proof.py` | `SW_CACHE_EXPECTED = 55` (line 1300) and detail strings |
| `dev/tint-proof.py` | `EXPECTED_CACHE = 55` (line 121) |
| `dev/gavel-proof.py` | `!= 55` served check (line 616) and detail strings |
| `dev/trivet-proof.py` | `!= 55` served check (line 328) and detail strings |
| `dev/stow-proof.py` | `!= 55` served check (line 695) and detail strings |
| `dev/discovery-proof.py` | `EXPECTED_CACHE = 55` (line 44); `ECHO_BODY_ANCHOR` line 43 handled in FR-4. Leave the fixed historical base-52 red-anchor logic (lines 527-541) untouched |
| `dev/live-channel-proof.py` | `EXPECTED_CACHE = 55` (line 47) and its `!= 55` guard (lines 148-149) |

Grep gate (paste into the PR): search `dev/*.py` for live cache-55 pins (`EXPECTED_CACHE = 55`, `CACHE_VERSION_EXPECTED = 55`, `SW_CACHE_EXPECTED = 55`, `!= 55`, `= 55` assignments, `cache 55` detail strings). Zero live pins may remain. Classified exceptions, named in writing in the PR: (a) historical red-anchor expectations of cache 54 at old bases (must stay; they are red-side truths, not live pins); (b) hub-copy checks that read shipped website text, which move in the release commit with the What's New v0.75.1 edit: `dev/live-channel-proof.py` hub cache-version text check and `HUB_VERSION = "v0.75.0"` pins in `dev/live-channel-proof.py` / `dev/discovery-proof.py` S7. Those release-wave edits are not Story 248 sweeps and must not be smuggled into the dev PR by editing `website/`.

FR-6 (edge cases F1-F6 and failure modes, exact, contract section 2.4).

- **F1. Headless Chromium cannot hide a tab.** Known bound, proven by TRIVET (`dev/trivet-proof.py` lines 87-92: lifecycle-frozen and background-tab both leave `document.hidden` false on headless Chromium 156). `autopause-01` tries both methods, asserts the precondition, and on failure records SKIP (exit discipline per-leg) naming the bound, plus runs `autopause-01-hidden-synthetic`. The release claim for the real hidden tab then rests on Rook's real-browser design review run at 1280x800 (guardrail 8) and Scout GO on the merged artifact. A synthetic PASS is never reported as a real-tab PASS.
- **F2. Blur not observable via focus steal.** Fall back to dispatched `window` blur, labelled synthetic in output, with the harness-side event counter still proving handler entry. The freeze/no-resume assertions are identical either way.
- **F3. Expiry-boundary flake.** Cross-process timing at the boundary is racy; the in-page synchronous dispatch (FR-1) removes it. If a run still differs, it is FAIL (exit 1), root-caused before any re-pin. Retry-to-green is forbidden.
- **F4. Cache-pin stragglers.** Any live 55 pin left behind reds its harness at merge. The grep gate in FR-5 is run and pasted into the PR; every hit is either swept or classified in writing.
- **F5. Discovery anchor trap (Session 96 DEF-1 repeat).** Re-pin `ECHO_BODY_ANCHOR` to the sanctioned merged echo commit only, after Story 247 merges. Mutation sanity: a one-byte echo body edit must still fail S5; verify once and record it.
- **F6. Harness race like Session 96 `pause-03`.** Sample freeze state only after `paused === true` is confirmed by probe poll.

**Plan B (unhappy path, in cut order).**

1. Hidden real leg SKIP path (F1) with synthetic sub-leg: acceptable shipping state given the binding real-browser design-review run.
2. Blur leg synthetic fallback (F2): acceptable, labelled.
3. Repeat counts 5x to 3x for hidden/blur legs if wall budget forces it (600 s default ceiling stands; the 10 s cycle is the last item that may be cut, to 2.5 s). Never cut: touch no-strand leg, expiry leg, held-input leg, red anchor, `NOT HARDWARE`, exit discipline, grep gate, any existing `pause-*`/`pad-*`/`round-01`/touch leg.

FR-7 (balance rationale and simulation plan, exact, contract section 2.6). Claim: this story changes no gameplay numbers; its "balance" obligation is determinism. Auto-pause confers no advantage (contract section 1.6), and the harness must prove that identically on every run.

- Seeds/parameters: fixed `?time=` values {180 default, 3 expiry}, fixed hidden durations {0.7 s, 2.5 s, 10 s}, existing `--balance` mirror seeds 1..500 and browser seeds 7/42 unchanged.
- Run count: hidden 5x, blur 5x, expiry 3x per side, fps harness green 3x identical, touch harness green 2x identical, red anchor 1x exit 2, `--balance` 1x exit 0 (3/3).
- Pass thresholds: identical counts and findings across repeats; flake tolerance 0. Any non-identical run blocks the release wave until root-caused (harness race vs game defect named in the PR).

## BDD scenarios

**Scenario 1: Real hidden tab freezes the clock.**
Given a RUN in progress with the precondition proven (`document.hidden === true` and the probe `frames` counter stalled over 500 ms), when the tab stays hidden for 0.7 s / 2.5 s / 10 s and returns visible, then `paused` is true, status reads exactly `Paused. P or Start to resume.`, `secUsed`/`activeMs` delta is exactly 0 across each interval, no expiry occurred while hidden, the run stays paused on visible, and `P` resumes with `secLeft` equal to the pause-time value, with zero page errors.

**Scenario 2: Synthetic hidden leg is honestly labelled.**
Given a box where `document.hidden` never becomes true, when the real hidden leg runs, then it records SKIP naming the bound, the `autopause-01-hidden-synthetic` sub-leg runs and is labelled synthetic in all output, and no synthetic PASS is counted as a real-tab PASS.

**Scenario 3: Window blur freezes and releases pointer lock.**
Given a RUN with pointer lock held, when a real window blur fires (harness event counter proves the event), then `paused === true` sampled only after confirmation, freeze delta is 0, pointer lock is released, status row 1 is exact, `inputMode` is unchanged, focus return does not auto-resume, `P` resumes with exact remaining, and page errors are zero.

**Scenario 4: Predicate non-RUN and idempotence sub-cases.**
Given TITLE, TRANSITION, WIN, and LOSE each on screen, when blur/hidden edges fire, then `paused` stays false and status never renders row 1 from the edge (clearHeld only); and given an already-paused run, when blur fires again or a blur+hidden pair/triple fires, then `pausedAt`/`pausedMs` are unchanged and probe state is identical after each edge.

**Scenario 5: Expiry wins at the boundary.**
Given `?time=3` (RUN_MS 3000), when the blur edge is dispatched in-page synchronously at `secUsed >= 3.0`, then `paused` stays false and the round resolves lose/`timer` with no grace; when dispatched at `secUsed` in [2.95, 3.0), then `paused` is true and resume continues the remaining <50 ms to expiry; 3 runs each side identical.

**Scenario 6: Held input produces no phantom effects.**
Given a synthetic pad with the trigger held through a blur-edge auto-pause, when the player resumes with `P` while still held, then zero shots fire for >=300 ms and firing resumes only after release+re-press; Start held `stays paused >=500 ms` with no phantom resume; A held produces no phantom start/advance; W held leaves `moveSteps` frozen while paused with no drift; pointer lock released; row 1 exact; zero page errors.

**Scenario 7: Touch-only session is never stranded.**
Given a touch context driven by real touch (`inputMode === 'touch'`, no pad) in RUN, when blur + forced-hidden edges fire, then `paused` stays false, `secUsed` advances (today's behavior), the touch stick zeroes, and touch move/fire still work after return; positive controls (same context with synthetic pad; keyboard-driven touch context) auto-pause and exit via the named resume input.

**Scenario 8: Red anchor names exactly the missing findings.**
Given the pre-fix base `bb47f1f`, when `--red-anchor bb47f1f` executes, then it exits 2 and names `autopause-01`, `autopause-02`, `autopause-03` (resume-path sub-case), and `autopause-05`, naming nothing else; `autopause-04` and `autopause-touch-01` pass at base and must not appear.

**Scenario 9: Cache bump and grep gate.**
Given the merged tree, when `website/sw.js` line 21 is read and the grep gate runs over `dev/*.py`, then `CACHE_VERSION` is 56 on exactly one line, `PRECACHE_URLS` is 29 entries byte-identical, no live cache-55 pin remains (classified exceptions in writing in the PR), and `ECHO_BODY_ANCHOR` equals the sanctioned merged echo commit while a one-byte echo body edit still fails S5.

## Acceptance criteria

- **AC-1.** All seven binding legs named in FR-1 exist with the stated procedures and pass assertions; existing `pause-01`..`pause-05`, `pad-01`/`pad-01b`/`pad-02`, `round-01`, `--balance` 3/3, and all 35 touch checks stay byte-compatible and green unchanged; `NOT HARDWARE` lines print on every run unchanged.
- **AC-2.** Freeze oracle: `secUsed(after) - secUsed(before) = 0` sampled after `paused === true` confirmed; resume continuity `secLeft` equal mid-second (external latency <= 250 ms); `pausedMs` increase within +/-50 ms harness sampling; expiry boundary refused iff edge-time `activeMs >= 3000` at `?time=3`; held-trigger zero shots >=300 ms post-resume; real-hidden precondition (`document.hidden === true` AND `frames` delta 0 over 500 ms) proven before any freeze assertion is trusted.
- **AC-3.** Red anchor `--red-anchor bb47f1f` exits 2 naming exactly `autopause-01`, `autopause-02`, `autopause-03` (resume-path sub-case), `autopause-05`; `autopause-04` and `autopause-touch-01` absent from the red list; Session 96 anchor `107a06c` R1-R9 unchanged.
- **AC-4.** Cache: `website/sw.js` line 21 `CACHE_VERSION` 55 to 56 on exactly one line (Kai only); `PRECACHE_URLS` 29 byte-identical (`echo-rounds.html` already line 44); live pins swept to 56 in the 8 files of FR-5; grep gate clean with classified exceptions named in the PR; `ECHO_BODY_ANCHOR` re-pinned to the sanctioned merged echo commit after Story 247 merges, one-byte mutation still fails S5.
- **AC-5.** Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3 in both harnesses; SKIP only with its bound named (F1 real hidden tab), never a PASS; synthetic legs labelled synthetic in all output.
- **AC-6.** Repeat determinism per FR-7: hidden 5x, blur 5x, expiry 3x per side, fps green 3x identical, touch green 2x identical, red anchor 1x exit 2, `--balance` 1x exit 0 (3/3); flake tolerance 0; any differing run is FAIL (exit 1) root-caused, never retried to green.
- **AC-7.** Zero served bytes beyond `website/sw.js` line 21: Kai never edits `website/games/echo-rounds.html` or any other `website/` file (release-wave What's New / `HUB_VERSION` edits are not Story 248 sweeps).

## Design acceptance criteria (Rook, observable BDD, contract section 2.5, kept separate)

These are Rook's design acceptance criteria from contract section 2.5, transcribed verbatim. They are distinct from the functional criteria above. Rook reviews the proof against these; Scout turns them into test cases.

- **AC248-1.** Given the pre-fix base `bb47f1f`, When the red-anchor run executes, Then it exits 2 and names `autopause-01`, `autopause-02`, `autopause-03` (resume-path sub-case), and `autopause-05` as the missing auto-pause findings, and names nothing else.
- **AC248-2.** Given the merged tree, When `dev/echo-fps-proof.py` runs three times, Then every run exits 0 with identical PASS counts (20 shipped checks + 5 new autopause legs), prints `NOT HARDWARE`, and reports zero page errors.
- **AC248-3.** Given the merged tree, When `dev/echo-touch-proof.py` runs twice, Then every run exits 0, identical counts (35 shipped checks + `autopause-touch-01`), copy legs still byte-exact at 397 and 187 characters, frozen-span check intact.
- **AC248-4.** Given a real hidden tab (precondition proven: `document.hidden === true`, frames stalled), When the leg executes, Then the asserted freeze numbers are the game's, with delta exactly 0; if the precondition cannot be proven, the leg reports SKIP with the bound named instead of PASS.
- **AC248-5.** Given the cache sweep, When the grep gate runs, Then no live cache-55 pin remains in `dev/` (classified historical red-anchor 54s and the release-wave hub-copy items of section 3.3 excepted, in writing).

## Plan B (binding, contract section 2.4, cut order)

1. Hidden real leg SKIP path (F1) with synthetic sub-leg: acceptable shipping state given the binding real-browser design-review run.
2. Blur leg synthetic fallback (F2): acceptable, labelled.
3. Repeat counts 5x to 3x for hidden/blur legs if wall budget forces it (600 s default ceiling stands; the 10 s cycle is the last item that may be cut, to 2.5 s).

Never cut: touch no-strand leg, expiry leg, held-input leg, red anchor, `NOT HARDWARE`, exit discipline, grep gate, any existing `pause-*`/`pad-*`/`round-01`/touch leg.

## Dependencies and collision notes

- Story 248 (Kai) may touch ONLY `dev/*.py` harnesses and pin constants; `website/sw.js` line 21 (`CACHE_VERSION` 55 to 56); `dev/discovery-proof.py` `ECHO_BODY_ANCHOR` re-pin to the sanctioned merged echo commit. Kai never edits `website/games/echo-rounds.html` or any other `website/` file. Kai owns `dev/*.py` + `website/sw.js` line 21 + discovery `ECHO_BODY_ANCHOR`.
- Story 247 (Riven) touches ONLY `website/games/echo-rounds.html`. Story 248 must be able to verify Story 247 in the same or a parallel PR.
- `website/sw.js` line 21 belongs to Story 248/Kai (single owner), not Riven.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing; flag discrepancies to Rook before the PR opens.

## Out of scope (explicit)

OUT OF SCOPE: no game file edit (Story 247 owns `website/games/echo-rounds.html`); no other `website/` byte beyond `sw.js` line 21; no new harness file; no gameplay tuning change; no probe change; no copy change; no game 17, no seventh app, no distribution action, no traffic interpretation before 2026-12-31, no hardware claim (gate stays OPEN-BLOCKED-ON-HARDWARE), no release-wave hub-copy sweep smuggled into the dev PR, no `src/` work, no cron or config change, no docs edit (Story 249).

## Files touched

- Modified: `dev/echo-fps-proof.py` (autopause legs + red anchor), `dev/echo-touch-proof.py` (`autopause-touch-01-no-strand`), the 8 cache-pin files of FR-5 (`dev/hub-truth-proof.py`, `dev/empty-hands-proof.py`, `dev/tint-proof.py`, `dev/gavel-proof.py`, `dev/trivet-proof.py`, `dev/stow-proof.py`, `dev/discovery-proof.py`, `dev/live-channel-proof.py`), and `website/sw.js` line 21 only.
- No other file is touched by this story.

## Proof required in the dev record

PROOF: on the merged tree, `dev/echo-fps-proof.py` exits 0 three times with identical counts (20 shipped + 5 new autopause legs), `NOT HARDWARE` printed, zero page errors; `dev/echo-touch-proof.py` exits 0 twice identical (35 shipped + `autopause-touch-01`, copy 397/187 byte-exact, frozen-span intact); red anchor `bb47f1f` exits 2 naming exactly `autopause-01`/`autopause-02`/`autopause-03`/`autopause-05`; `--balance` 1x exit 0 (3/3); grep gate output pasted into the PR with zero live cache-55 pins and classified exceptions named; `ECHO_BODY_ANCHOR` mutation sanity recorded (one-byte echo edit fails S5); pin harnesses green at cache 56 (`hub-truth`, `site-smoke --local` after tag, `discovery`, `touch-parity`, `ergonomics`, `share-line`, `daily-loop`, per-game harnesses). Rook design review APPROVED in real Chromium at 1280x800, 375x667, 320x568 including a real hidden-tab run; Scout GO on the merged artifact. No hardware claim anywhere.
