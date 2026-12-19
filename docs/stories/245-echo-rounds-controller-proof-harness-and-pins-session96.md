# Story 245: Echo Rounds controller proof harness and roster pins (Session 96, P0c)

**Status:** Ready for development (Session 96, 2026-12-19).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 3).
**Priority:** P0c, tooling (zero served bytes except the one-line `sw.js` cache bump).
**Assigned to:** **Kai** (backend, harness and pins; the same or a parallel dev PR to Riven's, able to verify Stories 243 and 244).
**Files touched:** `dev/*.py` harness files ONLY, plus `website/sw.js` line 21 (`CACHE_VERSION` 54 to 55, single line, `PRECACHE_URLS` stays 29 unchanged). Kai never edits `website/games/echo-rounds.html`.
**Depends on:** Stories 243 and 244 (the behavior under proof, Riven's file); `flambeee-team/design-handoff.md` Session 96 section 3 (Rook, binding, subsections 3.1 through 3.10); base `107a06c` (red anchor). Release target: v0.75.0 only if the slice lands.
**Hardware caveat:** The physical gamepad gate stays **OPEN-BLOCKED-ON-HARDWARE** (decision 003). Every harness run prints its `NOT HARDWARE` line in every mode; no run makes a controller-support claim.

## Summary

Extend the two existing Echo harnesses (no new harness file) for the Session 96 controller-complete slice: pause and pad-parity legs into `dev/echo-fps-proof.py`, touch-device status, copy and overflow legs into `dev/echo-touch-proof.py`, a red anchor against base `107a06c` that exits 2 naming nine missing findings, a mutation control that proves the new legs bite, a real-browser keyboard/mouse full round on the changed head, and the mechanical cache pin sweep 54 to 55 across `dev/` with the one-line `website/sw.js` bump. Roster counts do not move: 16 games, 6 apps, 23 pages, sitemap 23 locs, precache 29.

## Scope / functional requirements

FR-1 (harness modes and exit discipline, exact, contract section 3.1). Existing harnesses are extended; no new harness file is created (`dev/echo-fps-proof.py` gains the pause and pad legs; `dev/echo-touch-proof.py` gains the touch-status, copy and overflow legs). Exit discipline is binding for both harnesses: **PASS 0 / FAIL 1 / RED 2 / SKIP 3**. SKIP only for a named environment lack or an explicit narrowing flag, printed with its reason (`SKIPPED: <what> (reason: <flag>)` before checks); FAIL dominates SKIP; a red run that passes is a FAIL (RED did not reproduce).

| Mode (state) | Input (flag) | Next state | Exit code |
|---|---|---|---|
| Green run | `--target <path>` (default) | run every non-skipped check | 0 if all PASS; 1 if any FAIL (FAIL dominates SKIP) |
| Red anchor | `--red-anchor` (new on `echo-fps-proof.py`) | serve base `107a06c`, run the new-feature checks against it | 2 when >= 1 named finding; 1 if the base unexpectedly passes (RED did not reproduce) |
| Balance | `--balance` (new on `echo-fps-proof.py`) | mirror arms plus browser balance tiers of 2.4/2.10 | 0/1 by thresholds above |
| Narrowed | `--skip-touch` / `--skip-desktop` (existing on `echo-touch-proof.py`; any new narrowing flag on `echo-fps-proof.py`) | loud `SKIPPED: <what> (reason: <flag>)` line before checks | 3 |
| No Playwright | environment | loud line, zero fabricated PASS | 3 |
| Missing target | `--target` absent | `FATAL:` line | 1 |

`NOT HARDWARE` prints on every run in every mode (green, red, balance, narrowed), verbatim:

```
NOT HARDWARE: gamepad legs inject a synthetic navigator.getGamepads before page scripts. Structural proof only. This run does not verify any pad on real hardware and makes no controller-support claim.
```

The existing `LIMITATION` line about Playwright `movementX` stays as shipped (round-01 inherits it). Port discipline per the standing harnesses; wall budgets: each default run <= 600 s, `--balance` <= 1800 s.

FR-2 (harness legs, binding check names, contract section 3.2). `dev/echo-fps-proof.py`, new checks (existing check-00 to check-10 and legs main/win/denied/pad/mobile stay green with no threshold edits apart from the `pad-01b` amendment):

| Check | Asserts (observable) |
|---|---|
| `pause-01-keyboard-toggle` | `KeyP` pauses: `paused` true, exact pause line, pointer lock released (`pointerLockElement` null, `locked` false); held W produces zero movement and zero `moveSteps` for 2 s while paused; F, canvas click, mousemove and Space ignored while paused (counters frozen); second `P` resumes with `secLeft` exactly the pre-pause value; no shot for 300 ms after resume with trigger held; position delta 0 for 500 ms after resume with all input released |
| `pause-02-pad-start-toggle` | synthetic button 9 edge pauses; holding Start 2 s does not resume (one edge, one toggle); release and press resumes; trigger held through pause fires no shot on resume; stick held through pause produces no movement while paused and none after resume until the stick is re-centered; non-standard mapping Start works with index 9 |
| `pause-03-clock-freeze` | 3 runs x 10 mixed pauses (700/1500/2500 ms): `activeMs` delta 0 while paused at 100 Hz sampling; `secLeft` delta 0; `pausedMs` within +/- 25 ms of wall pause duration; `target(i).lit` flags identical across every pause; `startRun()` after an ended run resets `paused` false and `pausedMs` 0 |
| `pause-04-race-at-zero` | 12 runs of `?time=5` with pause spam in the final 2 s: 12/12 resolve lose/timer with `activeMs` in `[RUN_MS, RUN_MS + 50]`, `paused` false at end |
| `pause-05-probe-additive` | `paused` and `pausedMs` present and read-only; every `REQUIRED_PROBE` member still present with unchanged semantics; `version` still `'128'`; no setter/control member added |
| `pad-01-trigger-hold-repeat` | press edge fires once; 3 s hold: every gap >= 150 ms, >= 90 percent of gaps <= 166.7 ms, mean gap in [150, 175] ms; 40-round drain at default budget in [5850, 7000] ms; stops verified for release, pause, transition, end and disconnect (no shot in the 500 ms after each stop); suppressed attempts cost no ammo; non-standard mapping repeat works |
| `pad-01b-check09-cadence-band` | Mandatory amendment to the shipped check-09 in BOTH harnesses (`dev/echo-fps-proof.py:1141`, `dev/echo-touch-proof.py:1270`): the ~350 ms trigger hold currently asserts `shots == s0+1` and `ammoLeft == a0-1`. Under hold-repeat the correct band is shots delta in [1, 3] (edge at 0 ms, repeats at +150/+300 ms) with ammo delta == shots delta. Amend those two assertions to the band; every other check-09 bar (move, look, disconnect drift < 1.5 wu / < 0.05 rad, non-standard line, forbidden-claim scan) is unchanged. Without this amendment the correct Story 244 build FAILs check-09; the band is derived from 2.5 arithmetic, not a loosened bar. The fallback equivalent (hold reduced to <= 140 ms so exactly one shot lands either way) is permitted only if recorded in the PR as a deliberate cadence-blind narrowing; the band form is preferred because it also bites a repeat regression |
| `pad-02-f-edge-only` | F held 2.0 s produces exactly 1 shot |
| `round-01-keyboard-mouse-full-round` | real pointer lock acquired, mouse-aimed look (synthetic `MouseEvent` per the standing LIMITATION), fire by click or F, aim-move-fire-lit-hit through all three rooms to WIN at default budget: 15 lit hits, `unlitHits` 0, outcome win, zero page errors |
| `balance-01-mirror-arms` (`--balance`) | mirror of 2.10 reproduces T1 to T5 over seeds 1..500 |
| `balance-02-pause-neutrality` (`--balance`) | tier C of 1.10 over seeds 1..12 |
| `balance-03-discipline-vs-spray` (`--balance`) | 4 full rounds of 2.10 |

`dev/echo-touch-proof.py`, new checks (existing 30 checks, the `frozen-span-check`, and `--red-anchor` against `d2632b8` stay green apart from the re-baseline in FR-7):

| Check | Asserts (observable) |
|---|---|
| `touch-07-pad-status` | at 375x667 touch context with synthetic pad: connect line exact within 1 s; non-standard suffix appended; fall-through to the touch run/title line within 250 ms after `PAD_STATUS_MS` (4000 +/- 500 ms); disconnect line exact within 1 s then falls through; pad Start pause renders the pause line over both (row 1 precedence) |
| `copy-01-keys-line` | `.keys` `textContent` equals the 397-char string exactly; caveat sentence exactly once; forbidden claim absent; `.keys` still `display: none` on touch and visible on desktop |
| `copy-02-touch-hint` | `#touchHint` `textContent` equals the 187-char string exactly; class `on` on touch; caveat exactly once; forbidden claim absent |
| `layout-01-copy-overflow` | 0 px horizontal overflow at 375x667 and 320x568 in TITLE, RUN and paused; `#touchStartBtn`/`#touchFireBtn` rects unchanged from base (>= 44 px short axis) |

Mutation control (binding, the stow precedent): one deliberate revert in a scratch copy of the game file (for example remove the `paused` gate from `fire()`) must turn the named check FAIL with exit 1; the drifted copy never ships. This proves the new legs bite the old behavior.

FR-3 (red anchor, binding, contract section 3.3). `dev/echo-fps-proof.py --red-anchor` stages base `107a06c` (git staging, the `echo-touch-proof.py` `RED_BASE` pattern) and runs the new-feature checks against it. It must exit 2 naming exactly these nine missing findings (all nine are absent at base):

| # | Finding name |
|---|---|
| R1 | missing probe getter `paused` |
| R2 | missing probe getter `pausedMs` |
| R3 | missing status line `Paused. P or Start to resume.` |
| R4 | missing keyboard `KeyP` pause toggle |
| R5 | missing pad Start (button 9) pause toggle |
| R6 | missing trigger hold-repeat (no second shot while trigger held 300 ms) |
| R7 | missing controller status on touch-capable viewport (no connect line at 375x667) |
| R8 | missing controller bindings in `.keys` |
| R9 | missing pause mention in `#touchHint` |

Found on the base tree, gone on the merged tree. Red is never a status on the live tree (decision 018 stands). `echo-touch-proof.py --red-anchor` against `d2632b8` is untouched.

FR-4 (cache and roster pin sweep, mechanical and binding, contract section 3.4). `website/sw.js`: `var CACHE_VERSION = 54;` to `var CACHE_VERSION = 55;` on exactly one line (line 21). `PRECACHE_URLS` byte-identical at 29 entries (echo-rounds.html already precached). No other served byte in this story.

Live cache pins move 54 to 55 in exactly these files (grep-verified at dev time; each occurrence re-checked by classification, not blind replace):

| File | Tokens (current) |
|---|---|
| `dev/hub-truth-proof.py` | `CACHE_VERSION_EXPECTED = 54` (line 88) plus its docstring label (line 26) |
| `dev/empty-hands-proof.py` | `SW_CACHE_EXPECTED = 54` (line 1300) and the want-string (line 1331) |
| `dev/tint-proof.py` | `EXPECTED_CACHE = 54` (line 121) |
| `dev/gavel-proof.py` | live fail `CACHE_VERSION != 54` (line 617), docstring (line 10), live label (line 2535); the red-anchor expectation at line 2459 is classified, not blind-replaced |
| `dev/trivet-proof.py` | live fail (line 329), docstring (line 6), live label (line 367), record label (line 2469); red-anchor text at line 2449 classified |
| `dev/stow-proof.py` | live fail (line 696), live labels (lines 731, 734) |
| `dev/discovery-proof.py` | `EXPECTED_CACHE = 54` (line 36) and its prose/self-check uses; trap: line ~519 derives a red-anchor base value as `EXPECTED_CACHE - 2` (currently 52 for anchor `c755e24`) - after the bump that expression yields 53 and breaks the anchor, so it must be re-pointed to its fixed anchor base 52 instead of the derived expression |
| `dev/live-channel-proof.py` | `EXPECTED_CACHE = 54` (line 47), self-check guard `!= 54` (lines 148-149), hub cache-prose checks (lines 683, 685). `HUB_VERSION` and What's New prose are release-copy pins owned by the release wave, not cache pins; named in the PR |

Classification rule (tint historical-hero precedent): every occurrence that pins the live served `CACHE_VERSION` moves to 55; every occurrence that encodes a red-anchor base tree's value (bases `107a06c` and older serve 54) stays and is named in the PR; occurrences that are not cache pins stay and are named. Grep gate (binding): after the sweep, `grep -rn "54" dev/*.py` is reviewed line by line, zero hits pin live `CACHE_VERSION` to 54, and the command plus its full output go in the PR. `dev/site-smoke.py` is dynamic (verify only: 23 pages, cache 55, precache 29 after the bump); `dev/share-line-proof.py` and `dev/daily-loop-proof.py` are untouched (no share line, no Play-today row); neither Echo harness currently pins the cache and neither gains one. Roster counts stay: 16 games, 6 apps, 23 pages, sitemap 23 locs, precache 29.

FR-5 (formulas and pin arithmetic, exact, contract section 3.5).

| Quantity | Value | Unit / note |
|---|---|---|
| `CACHE_VERSION` after this story | 54 + 1 = 55, exactly one changed line in `website/sw.js` | integer |
| Precache entries | 29 unchanged (no add, no remove, no reorder) | count |
| Roster | 16 games, 6 apps, 23 pages, 23 sitemap locs, all unchanged | count |
| Red findings | 9 named (R1..R9), exit 2 | count |
| Green runs | 3 identical runs, exit 0, identical PASS counts | run count |
| Red runs | 3 runs, exit 2, same 9 findings each | run count |
| Mutation control | 1 run, exit 1, naming the mutated check | run count |
| Roster sweep | 8 pin files x 1 run + site-smoke x 1 + grep gate x 1, all clean | run count |
| Shot gap band (asserted) | >= 150 ms always; <= 166.7 ms in >= 90 percent; mean in [150, 175] ms | ms |
| Pause freeze tolerance | +/- 25 ms per pause cycle, 0 s `activeMs` delta | ms |
| `PAD_STATUS_MS` asserted | 4000 +/- 500 ms, fall-through within 250 ms | ms |
| Exit codes | PASS 0 / FAIL 1 / RED 2 / SKIP 3 | integer |

FR-6 (tuning and pin table, exact, contract section 3.6).

| Name | Default | Min | Max | Single location |
|---|---|---|---|---|
| Exit PASS / FAIL / RED / SKIP | 0 / 1 / 2 / 3 | 0 | 3 (the fixed code set) | discipline block of both harnesses |
| `RED_BASE` (new) | `107a06c` | n/a (fixed SHA, exact) | n/a (fixed SHA, exact) | `dev/echo-fps-proof.py` constants |
| Red findings | 9 (R1..R9) | 9 | 9 (exact; all absent at base) | red-anchor block, `dev/echo-fps-proof.py` |
| `CACHE_VERSION` served | 55 | 55 | 55 (frozen this story; base serves 54) | `website/sw.js:21` |
| Live cache pins in `dev/` | 55 | 55 | 55 (frozen; classified red-anchor hits excluded) | the 8 files in 3.4 |
| `PRECACHE_URLS` | 29 | 29 | 29 (frozen) | `website/sw.js` |
| Games / apps / pages / sitemap | 16 / 6 / 23 / 23 | 16 / 6 / 23 / 23 | 16 / 6 / 23 / 23 (frozen) | roster harnesses |
| `PAD_STATUS_MS` asserted | 4000 | 3500 | 4500 (assertion band) | `dev/echo-touch-proof.py` `touch-07` |
| Balance seeds (mirror / browser) | 1..500 / 1..12 | 100 / 6 (Plan B floor) | 500 / 12 | `dev/echo-fps-proof.py --balance` |
| Green / red / mutation run counts | 3 / 3 / 1 | 3 / 3 / 1 | 3 / 3 / 1 (exact) | PR evidence |
| Wall budget (default / balance) | 600 s / 1800 s | n/a (ceiling) | 600 s / 1800 s | both harnesses |

FR-7 (edge cases and failure modes, exact, contract section 3.7).

- Playwright missing: SKIP 3 with the reason printed before any check; `echo-fps-proof.py` gains this discipline (it currently has no SKIP 3 path); never a fabricated PASS.
- Red mode run against the merged tree by mistake: red always stages `107a06c` by SHA, never the working tree; if the base unexpectedly shows the features, exit 1 with `RED did not reproduce`.
- One pin file missed by the sweep: the grep gate catches it; a missed file is a FAIL for the story, not a follow-up.
- The `discovery-proof.py` derived-base trap (3.4): blind replace breaks its red anchor; classified replacement keeps it green.
- Frozen-span check fails because this story legitimately changes `keydown`, `mousemove`, `canvas mousedown`, `pollPad`, `updateStatus`, `fire` gating, `clearHeld` and the two copy strings: `dev/echo-touch-proof.py` freezes 12 handler spans + 6 constant lines byte-identical vs base `d2632b8` (`FROZEN_SPANS` lines 105-132, check at line 1726). Binding re-baseline: the four spans this contract must edit (`keydown`, `mousemove`, `canvas mousedown`, `pollPad`) are removed from `FROZEN_SPANS` and the detail string's counts corrected (12 to 8 spans), OR those four spans are re-extracted against the merged Session-96 head as their new base; either way the harness must not demand byte-identity with pre-pause handlers. The surviving 8 spans + 6 constant lines stay frozen, and the `requestPointerLock` call-line equality check (touch-proof line ~1753) stands unchanged: the pause lock release adds no `requestPointerLock` call site. Every span not named in this contract stays byte-identical to base and still fails on drift.
- Shipped check-09 asserts an edge-only trigger (`shots == s0+1` after a ~350 ms hold) in both harnesses; hold-repeat makes [1, 3] the correct outcome (`pad-01b` above). Amending the assertion is required by 2.5, and the red anchor R6 re-asserts the new band so the base still reds.
- `NOT HARDWARE` line dropped by a refactor: asserted present on every run in every mode, including red and balance.
- New legs push the wall budget over: cut balance browser runs first (Plan B), never the default-path legs.
- A balance threshold missed: FAIL 1 and a design finding for Rook; no threshold is loosened in the harness to force green.
- Cross-harness confusion: new check names are prefixed by domain (`pause-`, `pad-`, `round-`, `balance-`, `touch-`, `copy-`, `layout-`) and never collide with the existing `check-NN` series.

FR-8 (balance rationale and simulation plan for this story, exact, contract section 3.10). Rationale: this story ships zero served bytes, so its "balance" is harness trust. A green that cannot fail is worthless: the red anchor must bite the base (9/9 findings), the mutation control must fail the merged tree when one gate is removed, the roster sweep must be internally consistent at 55 across all eight files, and the grep gate must be clean. The statistical claims the harness carries (the 2.10 mirror gates and the 2.10/1.10 browser tiers) are the evidence behind the release's balance statements, so their run counts and thresholds are pinned here rather than left to the wave.

| Item | Seeds | Run count | Pass threshold |
|---|---|---|---|
| Green runs, both harnesses | `--seed` 0 (label only) | 3 each | exit 0, identical PASS counts, `NOT HARDWARE` present |
| Red anchor | n/a (fixed base SHA) | 3 | exit 2, same 9 findings each run |
| Mutation control | n/a | 1 | exit 1, mutated check named |
| Roster sweep + grep gate | n/a | 8 + 1 + 1 | all exit 0 / gate clean at cache 55, precache 29, 16/6/23/23 |
| Mirror gates T1..T5 (2.10) | 1..500 | 1500 mirror runs | thresholds as stated, exit 0 |
| Pause tiers A/B (1.10) | deterministic | 3 + 12 browser runs | 30/30 freeze cycles, 12/12 race resolutions |
| Pause neutrality tier C (1.10) | 1..12 | 24 browser runs | >= 11/12 outcome equality, >= 10/12 on deltas |

If any row misses its threshold, the story fails (exit 1) and Rook re-reviews before merge; numbers are never loosened to force green.

## BDD scenarios

**Scenario 1: Red anchor bites the base.**
Given base `107a06c`, when `dev/echo-fps-proof.py --red-anchor` runs, then it exits 2 and names findings R1 through R9 (pause surface, trigger repeat, touch status, both copy strings).

**Scenario 2: Full green on the merged tree (FPS harness).**
Given merged main, when `dev/echo-fps-proof.py` runs unfiltered, then it exits 0 with check-00 through check-10 and every new `pause-*`, `pad-*` and `round-*` check PASS, `NOT HARDWARE` printed, and zero FAIL.

**Scenario 3: Full green on the merged tree (touch harness).**
Given merged main, when `dev/echo-touch-proof.py` runs unfiltered, then it exits 0 with all existing checks plus `touch-07`, `copy-01`, `copy-02` and `layout-01` PASS, and its own red anchor against `d2632b8` still exits 2.

**Scenario 4: Mutation control proves the legs bite.**
Given a scratch copy with the `paused` gate removed from `fire()`, when the new legs run, then `pause-01` (or the combined pause leg) FAILs and the harness exits 1 naming that check.

**Scenario 5: Green and red runs are repeatable.**
Given three consecutive green runs and three consecutive red runs, when compared, then exit codes and PASS counts are identical within each group (0/0/0 and 2/2/2 with the same nine findings).

**Scenario 6: Cache pin sweep is grep-clean.**
Given the pin sweep, when `grep -rn "54" dev/*.py` is reviewed, then zero hits pin live `CACHE_VERSION` to 54, every remaining hit is a classified red-anchor or non-cache occurrence named in the PR, and the gate output is attached.

**Scenario 7: Served cache is 55 with the roster unchanged.**
Given `website/sw.js` after the dev PR, when read, then `CACHE_VERSION` is 55 on exactly one line, `PRECACHE_URLS` has 29 entries byte-identical, and the roster harnesses (hub-truth, discovery, touch-parity, ergonomics, site-smoke) all exit 0 at 16 games, 6 apps, 23 pages, 23 sitemap locs, cache 55, precache 29.

**Scenario 8: Balance mode passes its gates.**
Given the `--balance` mode on a clean tree, when it runs, then the mirror gates T1 to T5 and the pause-neutrality tiers pass at the stated seeds and thresholds, exit 0.

**Scenario 9: No hardware claim in any mode.**
Given any harness run in any mode, when its output is read, then it contains the `NOT HARDWARE` sentence and no controller-hardware claim.

## Acceptance criteria

- **AC-1.** Both harnesses implement the full mode set of FR-1 with exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3: green exit 0 only when every check passes; FAIL dominates SKIP; narrowed or no-Playwright runs exit 3 with the reason printed before any check; missing `--target` exits 1 with a `FATAL:` line; zero fabricated PASS. `NOT HARDWARE` (verbatim, FR-1) prints on every run in every mode, and the standing `LIMITATION` line stays. Default wall budget <= 600 s, `--balance` <= 1800 s.
- **AC-2.** `dev/echo-fps-proof.py` gains (or extends with) the binding legs of FR-2: `pause-01`, `pause-02`, `pause-03` (30/30 cycles, `activeMs` delta 0 at 100 Hz, `pausedMs` within +/- 25 ms), `pause-04` (12/12 lose/timer, `activeMs` in `[RUN_MS, RUN_MS + 50]`), `pause-05` (probe additive, `version` `'128'`), `pad-01` (gaps >= 150 ms, >= 90 percent <= 166.7 ms, mean in [150, 175] ms; 40-round drain in [5850, 7000] ms; all five stop conditions; suppressed attempts cost no ammo), `pad-02` (exactly 1 shot), `round-01` (WIN, 15 lit hits, `unlitHits` 0, zero page errors), plus `--balance` legs `balance-01`, `balance-02`, `balance-03`. Existing check-00 to check-10 and legs main/win/denied/pad/mobile stay green with no threshold edits apart from `pad-01b`.
- **AC-3.** `pad-01b-check09-cadence-band` amends the shipped check-09 in BOTH harnesses (`dev/echo-fps-proof.py:1141`, `dev/echo-touch-proof.py:1270`) to shots delta in [1, 3] with ammo delta == shots delta; every other check-09 bar (move, look, disconnect drift < 1.5 wu / < 0.05 rad, non-standard line, forbidden-claim scan) is unchanged. The `<= 140` ms fallback is used only if recorded in the PR as a deliberate cadence-blind narrowing; the band form is preferred.
- **AC-4.** `dev/echo-touch-proof.py` gains `touch-07-pad-status` (connect line exact within 1 s; suffix appended; fall-through within 250 ms after `PAD_STATUS_MS` 4000 +/- 500 ms; disconnect line within 1 s; row 1 pause precedence over both), `copy-01-keys-line` (397-char string exact, caveat exactly once, forbidden claim absent, still hidden on touch), `copy-02-touch-hint` (187-char string exact, class `on`, caveat exactly once), and `layout-01-copy-overflow` (0 px at 375x667 and 320x568 in TITLE, RUN and paused; rects unchanged, >= 44 px). Existing 30 checks and the `--red-anchor` against `d2632b8` stay green.
- **AC-5.** Red anchor: `dev/echo-fps-proof.py --red-anchor` stages base `107a06c` by SHA (never the working tree) and exits 2 naming exactly findings R1 to R9 of FR-3; a base that unexpectedly shows the features exits 1 (`RED did not reproduce`). Red is never a status on the live tree.
- **AC-6.** Mutation control: one scratch-copy revert (for example removing the `paused` gate from `fire()`) makes the named check FAIL with exit 1; the drifted copy never ships.
- **AC-7.** Frozen-span re-baseline: the four spans this slice must edit (`keydown`, `mousemove`, `canvas mousedown`, `pollPad`) are removed from `FROZEN_SPANS` with the counts corrected (12 to 8 spans), OR re-extracted against the merged Session-96 head as their new base, so the harness never demands byte-identity with pre-pause handlers; the surviving 8 spans + 6 constant lines stay frozen, and the `requestPointerLock` call-line equality check stands unchanged (no new call site). Every span not named in the contract stays byte-identical to base and still fails on drift.
- **AC-8.** Cache and roster: `website/sw.js` line 21 becomes `var CACHE_VERSION = 55;` (exactly one line changed; `PRECACHE_URLS` byte-identical at 29). Live pins move 54 to 55 in the 8 files of FR-4 by classification (the `discovery-proof.py` derived-base trap re-pointed to fixed 52; `gavel`/`trivet` red-anchor occurrences classified, not blind-replaced; `live-channel` `HUB_VERSION`/What's New prose named for the release wave). After the sweep, `grep -rn "54" dev/*.py` shows zero hits pinning live `CACHE_VERSION` to 54, with the command and full output in the PR. Roster holds at 16 games, 6 apps, 23 pages, sitemap 23, precache 29; `dev/site-smoke.py` verifies dynamically; `dev/share-line-proof.py` and `dev/daily-loop-proof.py` untouched; neither Echo harness pins the cache.
- **AC-9.** Repeatability and balance evidence: 3 identical green runs (exit 0, identical PASS counts, both harnesses), 3 identical red runs (exit 2, same 9 findings), 1 mutation run (exit 1); `--balance` mirror T1 to T5 over seeds 1..500 (1500 runs), pause tiers A/B (30/30, 12/12), tier C (>= 11/12 outcome equality, >= 10/12 deltas, seeds 1..12). Any missed threshold is a FAIL 1 and a design finding for Rook; no threshold is loosened to force green. Wall budgets: default <= 600 s, `--balance` <= 1800 s.
- **AC-10.** Culture and scope: plain punctuation, exact numbers, no em dashes, no PII; `NOT HARDWARE` preserved on every run and no controller-hardware claim in any output; zero served bytes beyond `website/sw.js` line 21; zero bytes in `website/games/echo-rounds.html` (Riven owns it); roster counts unchanged.

## Design acceptance criteria (Rook, observable BDD, contract section 3.9, kept separate)

These are Rook's design acceptance criteria from contract section 3.9, copied as observable scenarios. They are distinct from the functional criteria above. Rook reviews the build against these; Scout turns them into test cases.

- Given base `107a06c`, when `dev/echo-fps-proof.py --red-anchor` runs, then it exits 2 and names findings R1 through R9 (pause surface, trigger repeat, touch status, both copy strings).
- Given merged main, when `dev/echo-fps-proof.py` runs unfiltered, then it exits 0 with check-00 through check-10 and every new `pause-*`, `pad-*` and `round-*` check PASS, `NOT HARDWARE` printed, and zero FAIL.
- Given merged main, when `dev/echo-touch-proof.py` runs unfiltered, then it exits 0 with all existing checks plus `touch-07`, `copy-01`, `copy-02` and `layout-01` PASS, and its own red anchor against `d2632b8` still exits 2.
- Given a scratch copy with the `paused` gate removed from `fire()`, when the new legs run, then `pause-01` (or the combined pause leg) FAILs and the harness exits 1 naming that check (mutation control bites).
- Given three consecutive green runs and three consecutive red runs, when compared, then exit codes and PASS counts are identical within each group (0/0/0 and 2/2/2 with the same nine findings).
- Given the pin sweep, when `grep -rn "54" dev/*.py` is reviewed, then zero hits pin live `CACHE_VERSION` to 54, every remaining hit is a classified red-anchor or non-cache occurrence named in the PR, and the gate output is attached.
- Given `website/sw.js` after the dev PR, when read, then `CACHE_VERSION` is 55 on exactly one line, `PRECACHE_URLS` has 29 entries byte-identical, and the roster harnesses (hub-truth, discovery, touch-parity, ergonomics, site-smoke) all exit 0 at 16 games, 6 apps, 23 pages, 23 sitemap locs, cache 55, precache 29.
- Given the `--balance` mode on a clean tree, when it runs, then the mirror gates T1 to T5 and the pause-neutrality tiers pass at the stated seeds and thresholds, exit 0.
- Given any harness run in any mode, when its output is read, then it contains the `NOT HARDWARE` sentence and no controller-hardware claim.

## Plan B (binding, contract section 3.8, cut order)

If the full contract cannot be built in one dev wave, cut in this order and nothing else:

1. Balance mirror seeds 500 to 100 (T1 to T5 thresholds unchanged).
2. `balance-02` seeds 12 to 6 and `balance-03` spray half dropped (thresholds as in 2.10 Plan B).
3. Merge `pause-01` and `pause-02` into one combined pause leg if check count or wall time demands it; the assertions are never reduced.

Never cut: the red anchor against `107a06c` exiting 2 with the nine named findings, `NOT HARDWARE` on every run, the exit discipline, the cache pin sweep plus grep gate, the one-line `sw.js` bump to 55 with precache 29, `pad-01`, `touch-07`, `copy-01`, `copy-02`, `layout-01`, the full-round `round-01` on the changed head, and the existing desktop regression legs byte-compatible.

## Dependencies and collision notes

- Stories 243 and 244 ship in Riven's ONE dev PR touching ONLY `website/games/echo-rounds.html`; this story verifies both and may land in the same or a parallel PR.
- COLLISION OWNERSHIP (binding): Story 245 is Kai's PR touching ONLY `dev/*.py` harness files and `website/sw.js` line 21 (`CACHE_VERSION` 54 to 55, single line, `PRECACHE_URLS` stays 29 unchanged). Kai never edits `website/games/echo-rounds.html`. This resolves the session-plan dependency-line ambiguity (it listed `sw.js` under Riven); the design-handoff section 3 and story table assign the `sw.js` bump to Story 245/Kai, so Kai owns `website/sw.js` line 21.
- Riven never edits `dev/`, `website/sw.js`, `docs/`, or any other website file; no file is edited by both devs.
- Story 246 (Quinn) is docs-only on the Session 96 docs PR and must land on main before the 01:55 dev wave.
- Contract is binding: if a story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing; flag the discrepancy to Rook before the PR opens.

## Out of scope (explicit)

OUT OF SCOPE: no new harness file (the two existing Echo harnesses are extended; a focused `dev/echo-controller-proof.py` is the permitted alternative named in the session plan, not a third harness); no game bytes (Stories 243/244 own `website/games/echo-rounds.html`); no hub, hero, card, sitemap, or roster change (16 games, 6 apps, 23 pages, sitemap 23, precache 29 hold); no What's New or `HUB_VERSION` release-copy pin edit (release wave owns them, named in the PR); no seventh app; no distribution action; no traffic-zero interpretation before 2026-12-31; no hardware claim (gate stays OPEN-BLOCKED-ON-HARDWARE); no native work or new dependency; no `src/` work; no cron or config change; no Tailscale action; no docs, stories, or decisions (Story 246); no release, tag, blog, post or deploy by this story.

## Files touched

- Modified: `dev/echo-fps-proof.py` (new `pause-*`, `pad-*`, `round-*` and `--balance` legs, `--red-anchor` against `107a06c`, the missing SKIP 3 discipline, the `pad-01b` check-09 band amendment), `dev/echo-touch-proof.py` (new `touch-07`, `copy-01`, `copy-02`, `layout-01` legs, the frozen-span re-baseline, the `pad-01b` band amendment), and the 8 pin files of FR-4 (`dev/hub-truth-proof.py`, `dev/empty-hands-proof.py`, `dev/tint-proof.py`, `dev/gavel-proof.py`, `dev/trivet-proof.py`, `dev/stow-proof.py`, `dev/discovery-proof.py`, `dev/live-channel-proof.py`).
- Modified (one line): `website/sw.js` line 21 (`CACHE_VERSION` 54 to 55). `PRECACHE_URLS` byte-identical at 29.
- No other file is touched by this story. Kai never edits `website/games/echo-rounds.html`.

## Proof required in the dev record

PROOF: `dev/echo-fps-proof.py` exits 0 unfiltered on the merged tree (check-00 to check-10 plus every `pause-*`, `pad-*`, `round-*` PASS, `NOT HARDWARE` printed, zero FAIL), `dev/echo-touch-proof.py` exits 0 unfiltered (existing checks plus `touch-07`, `copy-01`, `copy-02`, `layout-01` PASS; its `--red-anchor` against `d2632b8` still exits 2); `dev/echo-fps-proof.py --red-anchor` against `107a06c` exits 2 naming R1 to R9; 3 identical green runs and 3 identical red runs per harness; 1 mutation-control run exits 1 naming the mutated check; `--balance` mirror T1 to T5 and pause tiers pass at the stated seeds (exit 0); the 8 pin files plus `site-smoke` exit 0 at cache 55, precache 29, 16/6/23/23, and the `grep -rn "54" dev/*.py` gate output is attached to the PR showing zero live-54 pins. Rook's design review is APPROVED with zero blocking findings before release; Scout GO on the merged artifact. No claim of physical hardware verification anywhere.
