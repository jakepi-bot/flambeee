# Story 250: SLUICE, the seventeenth game (Session 98, P0)

**Status:** Ready for development (Session 98, 2026-12-21).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 1).
**Priority:** P0, user-visible.
**Assigned to:** **Riven** (frontend, single new file build).
**Files touched:** `website/games/sluice.html` ONLY (new). Riven never edits `dev/`, `docs/`, any other `website/` file, or `flambeee-team/` in this story.
**Depends on:** `flambeee-team/design-handoff.md` Session 98 section 1 (Rook, binding, subsections 1.0 through 1.9); `flambeee-team/session-plan.md` Session 98 (jakebot ruling A and sequencing ruling, scope decision item 1); base `479afd7` (Session 97 dev merges, PRs #380 #381; HEAD == origin/main). Story 251 (hub card and cache) and Story 252 (proof harness) verify this file. Release target: v0.76.0 (feature cut) only if Game 17 lands as a working playable artifact, and only in Gate 2 after Gate 1 verifies.

## Summary

SLUICE is Game 17 (`website/games/sluice.html`, new, self-contained). Four jugs stand in a row, each with a fixed capacity and a current amount. Two of the four jugs carry a target mark. The player picks one jug, then pours it left or right into its immediate neighbour only; each pour moves exactly the fill amount bounded by what the source holds and what the neighbour can still take. Match both marks exactly before the pour budget runs out. No timer, no hidden information, no dice after the deal. Zero dependencies, zero network after load, no account, at most one sanitized localStorage key (best score only, `flambeee-sluice-best`), no inline `onclick` or other inline handler attributes, 44 px hit targets on the short axis, zero horizontal overflow at 375x667 and 320x568, keyboard parity for every pointer verb, a deterministic seeded probe `window.__sluice` with pure `expert(seed)`, a commit guard on pour inputs, a full state machine, and exact copy with no em dashes and no AI tells.

## Scope / functional requirements

FR-1 (originality falsification test, binding, contract section 1.0). Before code is reviewed as complete, the 17-row input-by-input table in the contract stands as the falsification record: for each of the 16 shipped games (2048, Afterglow, Cinder, Echo Rounds, Empty Hands, GAVEL, Lightfare, Minesweeper, SALTLINE, Simon, STOW, TINT, TRACE, TRIVET, TYPEWRECK, WORDFIRE), SLUICE's input grammar (pick one of four vessels, then a binary neighbour pour direction, at most one pour per tap), its state object (four amounts plus two marked targets on a path graph), and its win predicate (two exact amount equalities reached by clamped neighbour transfers within a budget) differ. Nearest ancestor is the classic water-jug measuring puzzle family; the novel shipped form is the two-mark path-graph neighbour constraint with a dealt start, a BFS-proven bounded solution, and error-reduction partial credit. Three shipped games SLUICE is explicitly not a reskin of: **STOW** (no rotation, no placement, no row clear), **TRIVET** (no measured hold duration exists in SLUICE; every input is a discrete tap), and **GAVEL** (no numeric stepper, no bid, no rival, no hidden value). Banned patterns not used: hold-and-release timing (TRIVET), sealed-bid numeric stepping (GAVEL), timed pressure of any kind (SALTLINE, Simon, TYPEWRECK, WORDFIRE patterns), memory-phase recall (Simon, TINT, Afterglow), hidden-information deduction (Minesweeper, Empty Hands), pointer-lock aim and fire (Echo Rounds), stroke authoring (TRACE), slide-all merging (2048). No doom-like misread; no FPS work; no controller work. If design review returns a reskin verdict, the story does not ship; a reskin is never shipped under Plan B.

FR-2 (states, inputs, transitions, exact, contract section 1.1). Static geometry (frozen, one place in the file): four jugs on a path, indices 0, 1, 2, 3 left to right. Capacities `CAPS = [12, 10, 14, 11]` units. Legal pours are the six directed neighbour pairs, in this fixed order everywhere (UI order, BFS order, mirror order): `(0,1), (1,0), (1,2), (2,1), (2,3), (3,2)`. A pour from `s` to `d` moves `t = min(amount[s], CAPS[d] - amount[d])` units. Total water is conserved by every pour; amounts never go negative and never exceed capacity.

States (one screen, no timers):

- `TITLE`: shows the deal button and how-to copy. No amounts are scored.
- `RUN`: substate `selected` is `null` (READY) or a jug index 0..3 (PICKED). `moves` counts executed pours; `poursLeft = budget - moves`.
- `END`: `outcome` is `win` or `lose`. Reached the moment both marks are exact (win, even with pours unspent) or the moment `moves` reaches `budget` with any mark inexact (lose).

Inputs (pointer and keyboard parity, exhaustive):

| Input | Pointer form | Keyboard form | Effect |
|---|---|---|---|
| Start / Again | START or AGAIN button | Space or Enter (non-repeat) | TITLE to RUN, or END to RUN, same boot seed re-dealt |
| Pick jug | Tap a jug | Keys `1` `2` `3` `4` | Sets `selected`; tapping the picked jug again clears it to READY |
| Pour left | POUR LEFT button | `A` or Left arrow (non-repeat) | Pours `selected` into `selected - 1`; illegal at jug 0 or when transfer is 0 |
| Pour right | POUR RIGHT button | `D` or Right arrow (non-repeat) | Pours `selected` into `selected + 1`; illegal at jug 3 or when transfer is 0 |
| Undo | UNDO button | `U` (non-repeat) | Restores the amounts from before the last pour, `moves -= 1`, clears selection |
| (ignored) | Tap during `ANIM_MS` guard | Modifier keys, key repeat for pours | No state change |

Transition rules (binding, contract section 1.1 rules 1 to 9):

1. TITLE, Start: deal(seed), `moves = 0`, `selected = null`, state RUN. `errorStart` is computed from the deal and stored for scoring.
2. RUN READY, pick jug `s`: `selected = s` (PICKED). RUN PICKED, pick jug `s` again: `selected = null`. RUN PICKED, pick jug `t` (t not s): `selected = t` (re-pick, no pour).
3. RUN PICKED, pour toward neighbour `d`: if `selected == null`, or `d` is outside the path, or `t == 0`, the pour is illegal: amounts, moves, and poursLeft unchanged, status reads exactly `That pour moves nothing.` If legal: apply transfer, `moves += 1`, push the pre-pour amounts onto the undo slot (single level; a new pour overwrites it), clear selection to READY, start the `ANIM_MS` commit guard on pour inputs. Then check win: both target jugs exact means END win immediately. Else if `moves == budget`: END lose. Else stay RUN READY.
4. RUN, pour with no selection: treated as illegal, but status reads exactly `Pick a jug first.` (amounts and counters unchanged).
5. RUN, Undo with `moves > 0` and an undo snapshot present: restore the snapshot, `moves -= 1`, clear selection, status reads exactly `Pour taken back.` Undo with no snapshot: no-op, status reads exactly `Nothing to take back.` Undo never crosses END.
6. END, Again (button) or Space/Enter: RUN with the same boot seed re-dealt identically (`amounts`, `targets`, `budget` byte-equal to the finished run's deal). No new randomness is drawn at start or restart.
7. Keyboard guard: `e.repeat` is ignored for pour, pick, undo, and start/again keys. Ctrl, Cmd, and Alt modified keys never drive the game. Space/Enter on a focused button must fire once only (blur the button on pointer activation or guard so one physical press equals one transition; the harness asserts single-fire at both viewports).
8. Commit guard: pour inputs (both verbs, pointer and keyboard) are ignored for `ANIM_MS` 120 ms after an executed pour. Pick and Undo are not pours and stay live, but Undo inside the guard window still restores the pre-pour snapshot exactly once.
9. Tab hidden or window blur during RUN: no state change and no penalty; there is no clock to freeze. Any in-flight pour animation completes; no input is replayed on return.

Seed convention (binding, STOW precedent): canonical mulberry32, every intermediate op wrapped to 32 bits (`website/games/stow.html` lines 195-203 are the reference text). Boot seed: `?seed=N` harness path first (negative seeds legal, coerced with `| 0`), else `(Date.now() | 0)`. The deal consumes the rng stream in the exact order of section 1.2. AGAIN re-deals the boot seed. There is no daily mode and no `Date` read after boot.

FR-3 (formulas with units, exact, contract section 1.2).

Pour transfer (units of water, integer):

```
t(s,d) = min(amount[s], CAPS[d] - amount[d]);  legal iff t > 0 and (s,d) is a neighbour pair
amount[s] -= t;  amount[d] += t;  moves += 1
```

Deal generation (pure function of `seed`; CAPS frozen `[12, 10, 14, 11]`):

```
rng = mulberry32(seed | 0)
loop attempt = 1, 2, ... (cap GEN_MAX_ATTEMPTS = 400 per level, see fallback)
  W = W_MIN + floor(rng() * W_SPAN)                     // water units, 18..28
  amt = [0,0,0,0]
  repeat W times:
    do idx = floor(rng() * 4) while amt[idx] >= CAPS[idx]
    amt[idx] += 1
  t1 = floor(rng() * 4)
  do t2 = floor(rng() * 4) while t2 == t1
  v1 = 1 + floor(rng() * (CAPS[t1] - 1))                // mark in 1..CAPS[t]-1
  v2 = 1 + floor(rng() * (CAPS[t2] - 1))
  E0 = |amt[t1] - v1| + |amt[t2] - v2|                   // start error, units
  sol = BFS(amt, targets ((t1,v1),(t2,v2)), maxDepth BFS_MAX = 12)
  accept iff sol exists and SOL_MIN (4) <= |sol| <= SOL_MAX (10) and E0 >= E0_MIN (4)
return amounts amt, targets, pours sol, budget = |sol| + SLACK (4)
```

Fallback (totality): if 400 attempts at one seed level yield no accepted deal, restart the loop with `rng = mulberry32((seed + 1) | 0)`, then `seed + 2`, and so on. The fallback never triggered for seeds 1..2000 (measured max attempts 36, section 1.8); the mirror implements the same rule so `expert(seed)` stays pure and total.

Breadth-first search (binding): queue of amount tuples; visited set keyed by the tuple; neighbours expanded in the fixed six-pair order of section 1.1; illegal pours (`t == 0`) skipped; depth capped at `BFS_MAX`; the first goal state dequeued in that order wins; the pour path is reconstructed from parents. Goal predicate: `amount[t1] == v1` and `amount[t2] == v2`. The start state is never a goal (accepted deals have `E0 >= 4`).

Error and scoring (exact integer arithmetic, no randomness):

```
E(state)   = |amount[t1] - v1| + |amount[t2] - v2|       // units, 0 at win
exact(state) = (amount[t1] == v1 ? 1 : 0) + (amount[t2] == v2 ? 1 : 0)
score = PTS_MARK * exact + PTS_ERR * max(0, E0 - E)
      + (exact == 2 ? max(0, PTS_WIN_BASE - PTS_WIN_PER_POUR * moves) : 0)
```

Defaults: `PTS_MARK` 100 points per exact mark, `PTS_ERR` 10 points per unit of error reduced, `PTS_WIN_BASE` 400 points, `PTS_WIN_PER_POUR` 20 points deducted per pour used on a win. Worked range over seeds 1..2000 for the expert: score 440 to 670 (section 1.8). A lose can still score: one exact mark plus error reduction pays without the win bonus.

Budget: `budget = |sol| + SLACK` pours. The player always has at least the proven solution plus 4 spare pours; expert play wins in `|sol|` pour and never touches the slack.

FR-4 (tuning constants, binding table, contract section 1.3). All numeric tuning lives in the single `CONFIG` block at the top of the game script in `website/games/sluice.html`, with `CONFIG_MIN` and `CONFIG_MAX` beside it and a `bounds()` probe accessor. CONFIG carries 14 keys total: 13 numeric plus `BEST_KEY`. Frozen structural constants (`CAPS`, the six neighbour pairs, jug count 4) live next to CONFIG in the same file and are not tuning.

| Name | Default | Min | Max | Single file location |
|---|---|---|---|---|
| `W_MIN` | 18 units | 12 | 24 | `website/games/sluice.html` CONFIG |
| `W_SPAN` | 11 units (W in 18..28) | 1 | 17 | `website/games/sluice.html` CONFIG |
| `SOL_MIN` | 4 pours | 2 | 6 | `website/games/sluice.html` CONFIG |
| `SOL_MAX` | 10 pours | 6 | 12 | `website/games/sluice.html` CONFIG |
| `E0_MIN` | 4 units | 1 | 8 | `website/games/sluice.html` CONFIG |
| `SLACK` | 4 pours | 2 | 8 | `website/games/sluice.html` CONFIG |
| `BFS_MAX` | 12 pours | 10 | 16 | `website/games/sluice.html` CONFIG |
| `GEN_MAX_ATTEMPTS` | 400 attempts per seed level | 100 | 2000 | `website/games/sluice.html` CONFIG |
| `PTS_MARK` | 100 pts per exact mark | 50 | 200 | `website/games/sluice.html` CONFIG |
| `PTS_ERR` | 10 pts per unit of error reduced | 5 | 20 | `website/games/sluice.html` CONFIG |
| `PTS_WIN_BASE` | 400 pts | 200 | 600 | `website/games/sluice.html` CONFIG |
| `PTS_WIN_PER_POUR` | 20 pts per pour used | 10 | 40 | `website/games/sluice.html` CONFIG |
| `ANIM_MS` | 120 ms commit guard | 80 | 250 | `website/games/sluice.html` CONFIG |
| `BEST_KEY` | `flambeee-sluice-best` | exact string | exact string | `website/games/sluice.html` CONFIG |

`BEST_KEY` is excluded from `CONFIG_MIN`/`CONFIG_MAX` (STOW precedent). Changing any default after the proof runs requires re-pinning sections 1.8 and 1.9 in the same PR; silent reuse of pinned vectors is forbidden.

FR-5 (edge cases E1-E12 and failure modes, exact, contract section 1.4).

- **E1. Zero-transfer pour.** Source empty or neighbour full: `t == 0`, pour illegal, status `That pour moves nothing.`, `moves` and `poursLeft` unchanged, selection kept. The player is never charged for a pour that moves nothing.
- **E2. Pour at the path ends.** Jug 0 pour left and jug 3 pour right are illegal with the same `That pour moves nothing.` line. No wrap-around pour exists anywhere in the game.
- **E3. Pour with no selection.** Status `Pick a jug first.`, nothing changes. Two-step grammar is taught by the status line, not by a modal.
- **E4. Double-fire taps.** The `ANIM_MS` 120 ms guard plus `e.repeat` suppression make one physical gesture equal one pour. A second tap inside the guard is ignored entirely (no queued pour, no status change beyond the executed pour's normal READY status).
- **E5. Undo abuse.** Undo is single-level and restores the exact pre-pour tuple; it cannot create water (conservation holds across undo because the snapshot is a previously legal state). Undo spam toggles between two states at most; budget is restored only for the pour undone.
- **E6. Win on the last pour.** If the budget-th pour makes both marks exact, the result is WIN (win check precedes the budget check, section 1.1 rule 3). A budget-th pour that leaves any mark inexact is LOSE.
- **E7. Exact mark broken later.** Marks are scored at END from final amounts only. Making a mark exact mid-run pays nothing until the run ends; the HUD counter `Marks: X of 2` shows live exactness so the player sees a mark break.
- **E8. Storage denial and corruption.** Best-score read/write is wrapped in try/catch with an in-memory fallback; corrupt, fractional, negative, or oversized stored values sanitize to 0 and never display. Denial is silent (no error copy, no console error). One key only: `flambeee-sluice-best`, value `JSON.stringify(integer)`, accepted range finite integers in [0, 99999999], written at END only when the closing score strictly beats the stored best. `hasBest()` is the single predicate for every best display; no display ever prints a fabricated 0.
- **E9. Reload mid-run.** Reload restarts at TITLE with a fresh boot seed (`?seed=` path excepted). Mid-run progress loss on reload is accepted and matches the roster pattern; best score persists.
- **E10. Degenerate deals.** Generation rejects any deal whose start is already solved (`E0 >= 4`), whose marks coincide (v1 or v2 at capacity or 0 is impossible by construction), or whose BFS solution is outside 4..10 pours. Every accepted deal is solvable inside budget by construction; an unsolvable shipped deal is a blocking defect.
- **E11. Failure mode: BFS order drift.** JS and the Python mirror must expand neighbours in the identical six-pair order and reconstruct the identical first-goal path, or `expert(seed)` pour lists diverge. The pinned vectors in section 1.9 are the tripwire; any divergence is FAIL.
- **E12. Failure mode: mulberry32 transcription.** The rng text is copied from STOW lines 195-203 with every op wrapped to 32 bits. A single missing `| 0` or wrong shift desynchronises every deal; seeds 1..200 mirror equality in Story 252 is the guard.

FR-6 (exact copy, binding, contract section 1.5; plain punctuation, no em dashes).

- Document title: `SLUICE - Flambeee`
- Heading: `SLUICE`
- TITLE tagline: `Four jugs. Two marks. Every pour counts.`
- TITLE how line: `Pick a jug, then pour it left or right into its neighbour. Match both marked jugs exactly before your pours run out.`
- TITLE status: `Press START to play.`
- START button: `START`; AGAIN button: `AGAIN`; pour buttons: `POUR LEFT` and `POUR RIGHT`; undo button: `UNDO`.
- READY status: `Pick a jug, then pour left or right.`
- PICKED status: `Jug {S} picked. Pour left or right.` where S is the 1-based jug number (1 to 4).
- No-selection pour status: `Pick a jug first.`
- Zero-transfer pour status: `That pour moves nothing.`
- Undo status: `Pour taken back.` / `Nothing to take back.`
- HUD: `Pours left: {B}`, `Moves: {M}`, `Marks: {X} of 2`, one per line or one row; exact strings are binding, layout is Palette's.
- WIN heading: `Both marks hit.` WIN status: `All {N} pours counted.` where N is moves used.
- LOSE heading: `Out of pours.` LOSE status: `One mark hit.` when exactly one mark is exact at END, else `No marks hit.`
- END score line: `Score: {S}.` Best line: `Best score: {B}.` or, with no stored record, `No best score yet.`
- Controls line (keyboard parity help, one line): `Keys: 1 to 4 pick a jug. A or Left pours left. D or Right pours right. U takes a pour back. Space starts.`
- Jug labels: each jug shows its 1-based number and `cap {C}` (capacity in units) and its current amount; marked jugs additionally show `mark {V}`. Readable state is behavior, and this contract pins the numbers; glyphs and colours are Palette's.

FR-7 (probe, binding, contract section 1.6). `window.__sluice`, version `1`, read-only except `expert`:

- `version`: the number 1.
- `config()`: fresh copy of CONFIG (14 keys).
- `bounds()`: fresh copy of `CONFIG_MIN` and `CONFIG_MAX` as `{min, max}` per numeric key, in the GAVEL/STOW shape.
- `state()`: `'TITLE'`, `'RUN'`, or `'END'`.
- `amounts()`: fresh copy of the four current amounts.
- `targets()`: fresh copy `[[jug, mark], [jug, mark]]` for the deal.
- `selected()`: `null` or jug index 0..3.
- `poursLeft()`: integer, `budget - moves`.
- `moves()`: integer pours executed this run.
- `best()`: stored best integer (sanitized), 0 when no valid record.
- `expert(seed)`: pure; returns `{seed, score, moves, budget, solved, amounts0, targets, pours}` where `pours` is the BFS solution list of `[s, d]` pairs, `amounts0` the dealt amounts, `score` the score of playing `pours` exactly, `solved` is `true` for every accepted deal. No DOM access, no storage access, no mutation of live state.

FR-8 (balance rationale and simulation plan, binding for Story 252, contract section 1.8). Balance claim: the deal is always solvable (BFS-proven, solution 4 to 10 pours, budget solution + 4), never already solved (`E0 >= 4`), and the win requires planning pour chains rather than greedy error chasing. A greedy policy that always takes the pour minimizing immediate error traps in local minima: measured over seeds 1..2000 it wins only 0.9 percent of deals, below even random legal play on win rate (1.3 percent) though above it on score. The expert (BFS solution replay) wins 100 percent by construction.

Measured values (computed 2026-12-21 from sections 1.1 and 1.2 exactly; baselines: greedy = legal pour minimizing `(errorAfter, -transfer, s, d)` until budget spent or won; random = uniform legal pour via `mulberry32(seed + 1000003)` until budget spent or won):

| Policy | Win rate | Mean score | Median | Min | Max | SD |
|---|---|---|---|---|---|---|
| expert | 1.000 | 539.6 | 540 | 440 | 670 | 45.9 |
| greedy | 0.009 | 60.2 | 40 | 0 | 640 | 74.5 |
| random | 0.013 | 27.6 | 0 | 0 | 640 | 72.4 |

Expert solution length over seeds 1..2000: mean 6.76 pours, max 10, generation attempts max 36 (bound 400), zero generation failures.

Pass thresholds (set with margin against the measured values): Expert win rate over seeds 1..2000 equals 1.000; Expert mean score >= 480 (measured 539.6); expert median >= 500 (measured 540); expert minimum score >= 250 (measured 440); every seed has solution length in [4, 10] and `E0 >= 4` (asserted 2000/2000); Greedy win rate <= 0.10 (measured 0.009) and greedy mean <= 150 (measured 60.2); Random win rate <= 0.10 (measured 0.013) and random mean <= 80 (measured 27.6); Expert mean minus greedy mean >= 350 (measured 479.4); expert mean greater than greedy mean greater than random mean (539.6 > 60.2 > 27.6); Generation attempts <= 400 for every seed 1..2000 (measured max 36). Win-rate ordering between the two baselines is not asserted: greedy traps below random on wins while scoring higher, which is a measured property of the puzzle, recorded so it is not mistaken for a mirror bug.

FR-9 (pinned deterministic vectors, binding, contract section 1.9). `expert(seed)` returns, exactly (amounts0 in jug order 0..3; targets as `[jug, mark]` pairs in generation order; pours as `[source, destination]` pairs in BFS order; CAPS `[12, 10, 14, 11]`):

- `expert(7)`: amounts0 `[5, 4, 8, 6]`, targets `[[1, 1], [0, 2]]`, pours `[[2,1],[1,0],[1,2],[0,1],[1,2]]`, moves 5, budget 9, score 560, solved true. Start error 6; final amounts `[2, 1, 14, 6]`.
- `expert(42)`: amounts0 `[5, 6, 5, 3]`, targets `[[0, 8], [2, 10]]`, pours `[[1,2],[2,3],[2,1],[1,0],[3,2],[2,1],[2,3],[1,2]]`, moves 8, budget 12, score 520, solved true. Start error 8; final amounts `[8, 6, 10, 4]`.
- `expert(1371)`: amounts0 `[6, 4, 11, 3]`, targets `[[1, 3], [2, 3]]`, pours `[[1,2],[1,0],[2,1],[3,2],[1,2],[2,3]]`, moves 6, budget 10, score 570, solved true. Start error 9; final amounts `[7, 3, 3, 11]`.

Score check for each: `200 + 10 * E0 + (400 - 20 * moves)` gives 560 (seed 7), 520 (seed 42), 570 (seed 1371).

## BDD scenarios

**Scenario 1: First pour lands by tap.**
Given TITLE at 375x667, when the player taps START, picks jug 2 by tap, then taps POUR RIGHT, then the amounts change by exactly the clamped transfer, `Moves: 1` shows, poursLeft drops by 1, and zero page errors appear.

**Scenario 2: Illegal pours are free and teach the grammar.**
Given a picked jug whose neighbour is full, when the player pours toward it, then the status reads `That pour moves nothing.`, amounts and `Pours left` are unchanged, and the jug stays picked. Given RUN with nothing picked, when the player taps POUR LEFT, then the status reads `Pick a jug first.` and no amount changes.

**Scenario 3: Path constraint holds at both ends.**
Given jug 1 (leftmost) picked, when the player taps POUR LEFT, then nothing moves; there is no wrap-around pour from jug 1 to jug 4 at any viewport. Given jug 4 (rightmost) picked, when the player taps POUR RIGHT, then nothing moves with the same line.

**Scenario 4: Win path is reachable on the pinned seed.**
Given `?seed=42` at 1280x800, when the player executes the 8 expert pours from section 1.9 by real taps or keys, then END shows `Both marks hit.`, `Score: 520.`, and moves used 8 of budget 12. The same pours by real taps win at 375x667 with zero horizontal overflow.

**Scenario 5: Lose path pays partial credit honestly.**
Given any seed, when the player spends the whole budget without both marks exact, then END shows `Out of pours.` with `One mark hit.` when exactly one mark is exact at END, else `No marks hit.`, and the score equals the contract scoring formula for the final amounts (one exact mark plus error reduction pays without the win bonus; no mark pays error reduction only).

**Scenario 6: Undo restores exactly once.**
Given one pour executed, when the player taps UNDO (or presses `U`), then amounts return to the exact pre-pour tuple and `Pours left` increases by 1 with status `Pour taken back.`; a second UNDO reads `Nothing to take back.` and changes nothing. Undo never crosses END.

**Scenario 7: Double tap is one pour; keys are single-fire.**
Given a legal pour set up, when two taps land inside one `ANIM_MS` 120 ms window, then exactly one pour executes. Given a focused START or AGAIN button, when Space/Enter is pressed once, then exactly one transition fires; held-key auto-repeat pours count once because `e.repeat` is ignored.

**Scenario 8: Full keyboard parity.**
Given RUN at 1280x800, when the player drives pick, pour, undo, and Again using only keys `1`-`4`, `A`, `D`, `U`, Space, then the run reaches the same END state as the pointer path on the same seed.

**Scenario 9: Best score is honest under denial and corruption.**
Given no stored record, when a run ends, then the best line is `No best score yet.` before any record and `Best score: {B}.` only after a real stored score; blocked storage still completes the full run with zero console errors; corrupt values sanitize to no-record display and never display a fabricated 0.

**Scenario 10: Probe determinism.**
Given `window.__sluice` version 1, when `expert(7)`, `expert(42)`, and `expert(1371)` are called, then every field matches section 1.9 exactly, including pour lists and final amounts, and calling `expert` mutates no live state, reads no DOM, and touches no storage.

## Acceptance criteria

- **AC-1.** File `website/games/sluice.html` exists as one new self-contained file: zero dependencies, zero network after load, no account, no inline handler attributes, exactly one CONFIG block with the 14 keys of FR-4 and matching `CONFIG_MIN`/`CONFIG_MAX`, canonical mulberry32 text from `website/games/stow.html` lines 195-203 present, storage key `flambeee-sluice-best` the only localStorage key, zero em dash characters in shipped copy.
- **AC-2.** States, inputs, and transitions are exactly FR-2 rules 1 to 9, including the exact status strings `That pour moves nothing.`, `Pick a jug first.`, `Pour taken back.`, and `Nothing to take back.`, the 120 ms `ANIM_MS` commit guard on pour inputs only, `e.repeat` suppression, and win-before-budget ordering (win on the budget-th pour is WIN).
- **AC-3.** Deal, BFS, and scoring follow FR-3 exactly: CAPS `[12, 10, 14, 11]`, six neighbour pairs in fixed order `(0,1), (1,0), (1,2), (2,1), (2,3), (3,2)`, budget `|sol| + SLACK` (4), total water conserved, fallback restarting at `seed + 1` after 400 attempts.
- **AC-4.** Every exact copy string of FR-6 appears byte-for-byte, including document title `SLUICE - Flambeee`, tagline `Four jugs. Two marks. Every pour counts.`, HUD strings, WIN/LOSE headings and status lines, score and best lines, and the controls line `Keys: 1 to 4 pick a jug. A or Left pours left. D or Right pours right. U takes a pour back. Space starts.`
- **AC-5.** Probe `window.__sluice` version 1 exposes exactly the 11 members of FR-7; `expert(seed)` is pure and returns `{seed, score, moves, budget, solved, amounts0, targets, pours}` with `solved` true for every accepted deal.
- **AC-6.** Pinned vectors match FR-9 field by field: seed 7 score 560 in 5 moves of budget 9; seed 42 score 520 in 8 moves of budget 12; seed 1371 score 570 in 6 moves of budget 10.
- **AC-7.** Touch and layout: 44 px hit targets on the short axis for every chrome control at 375x667 and 320x568, zero horizontal overflow at both viewports, real taps drive the full win/lose paths.
- **AC-8.** Originality: the 17-row falsification table passes; SLUICE is not a reskin of STOW, TRIVET, or GAVEL (named in FR-1); no banned pattern is used; no FPS or controller work exists in the file.

## Design acceptance criteria (Rook, observable BDD, contract section 1.7, kept separate)

These are Rook's design acceptance criteria from contract section 1.7, transcribed verbatim. They are distinct from the functional criteria above. Rook reviews the build against these; Scout turns them into test cases. On conflict, the contract wins until amended in writing.

- **AC250-1 (first pour lands).** Given TITLE at 375x667, When the player taps START, picks jug 2 by tap, then taps POUR RIGHT, Then the amounts change by exactly the clamped transfer, `Moves: 1` shows, poursLeft drops by 1, and zero page errors appear.
- **AC250-2 (illegal pours are free).** Given a picked jug whose neighbour is full, When the player pours toward it, Then the status reads `That pour moves nothing.`, amounts and `Pours left` are unchanged, and the jug stays picked.
- **AC250-3 (two-step grammar taught).** Given RUN with nothing picked, When the player taps POUR LEFT, Then the status reads `Pick a jug first.` and no amount changes.
- **AC250-4 (path constraint).** Given jug 1 (leftmost) picked, When the player taps POUR LEFT, Then nothing moves; there is no wrap-around pour from jug 1 to jug 4 at any viewport.
- **AC250-5 (win path reachable).** Given `?seed=42` at 1280x800, When the player executes the 8 expert pours from section 1.9 by real taps or keys, Then END shows `Both marks hit.`, `Score: 520.`, and moves used 8 of budget 12.
- **AC250-6 (lose path reachable).** Given any seed, When the player spends the whole budget without both marks exact, Then END shows `Out of pours.` with the correct exactness line and partial score.
- **AC250-7 (undo restores).** Given one pour executed, When the player taps UNDO, Then amounts return to the exact pre-pour tuple and `Pours left` increases by 1; a second UNDO reads `Nothing to take back.`
- **AC250-8 (double tap is one pour).** Given a legal pour set up, When two taps land inside one `ANIM_MS` window, Then exactly one pour executes.
- **AC250-9 (keyboard parity).** Given RUN at 1280x800, When the player drives pick, pour, undo, and Again using only keys `1`-`4`, `A`, `D`, `U`, Space, Then the run reaches the same END state as the pointer path on the same seed.
- **AC250-10 (best score honesty).** Given no stored record, When a run ends, Then the best line is `No best score yet.` before any record and `Best score: {B}.` only after a real stored score; blocked storage still completes the full run with zero console errors.

## Plan B (binding, contract section 1.4, cut order)

**Plan B cut order (if the full contract cannot be built in one dev wave, cut in this order and nothing else):** (1) UNDO drops entirely (button, key, snapshot; status copy removed; pinned vectors unchanged because expert never undoes). (2) The `PTS_ERR` partial-credit term drops to a constant 0 for loses (one-mark loses score 100, no-mark loses score 0); vectors and balance thresholds are re-measured and re-pinned in the same PR, never silently reused. (3) `SLACK` drops 4 to 2 (budget tightens; re-pin). Never cut: the neighbour-only two-step pour grammar, both exact marks, the BFS-proven deal, the seeded pure `expert(seed)` probe, the commit guard, `e.repeat` suppression, the single sanitized best key with `hasBest()` copy, 44 px chrome, or zero overflow at 375x667 and 320x568. If `expert(seed)` cannot be built pure, the story does not ship; a live-only score is not a Plan B. Harness Plan B is owned by Story 252 (a real-browser leg that cannot drive the pinned win ships SKIP naming its bound, and the release does not cut until a real-browser full win exists; no SKIP converted to PASS on a code assertion).

## Dependencies and collision notes

- Story 250 (Riven) touches ONLY `website/games/sluice.html` (new). Riven never edits `dev/`, `docs/`, any other `website/` file (including `website/index.html`, `website/sw.js`, `website/sitemap.xml`; those are Story 251), or `flambeee-team/`.
- Story 251 (Riven) owns the hub card, capture, hero, cache 56 to 57, precache, and sitemap. Story 252 (Kai) verifies this file and never edits it to make a leg pass; Riven never edits a harness to make the game pass.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing; flag discrepancies to Rook before the PR opens.
- Palette owns appearance (glyphs, colours, layout); this story owns behavior, readable state, and the exact numbers and strings above.

## Out of scope (explicit)

OUT OF SCOPE: no changes to the other 16 games or the 6 apps; no FPS work, no Echo Rounds change, no controller or gamepad work of any kind; no seventh app, no Flambeee Apps one-pager, no native Windows/Mac/Linux work, no `src/` work, no cron or config change; no distribution action (0 accounts, 0 submissions, 0 forum posts, 0 paid promo; memo stays parked on Jake's pick); no traffic-zero interpretation before 2026-12-31 and zero measurement numbers in any release-facing copy; no hardware claim anywhere (physical gamepad gate stays OPEN-BLOCKED-ON-HARDWARE; allowed hardware wording only, verbatim: `Controller support is new and unverified on physical hardware.`; SLUICE ships no controller copy); no `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change; no hub card, hero, cache, precache, or sitemap edit (Story 251); no dev harness edit (Story 252); no combined release cut; no history rewrite, no force push, no force tag; no unrelated cleanup of carried non-blockers (Session 94 items, all-broke unsold SKIP, tab-hidden SKIP, zero-bid tie-break note); no timer, no hidden information, no daily mode in SLUICE.

## Files touched

- New: `website/games/sluice.html` ONLY.
- No other file is touched by this story. Rook reviews the built artifact for mechanic fidelity, never code style.

## Proof required in the dev record

PROOF: `dev/sluice-proof.py` (Story 252) green on the merged tree with static, mirror, balance, and browser legs PASS (or an honest SKIP naming its bound under the Story 252 Plan B, never converted to PASS on a code assertion); pinned vectors for seeds 7, 42, 1371 exact through the page probe; real-browser full win at 1280x800 and by real taps at 375x667; lose path at 320x568; zero page errors; zero post-load requests; zero horizontal overflow at 375x667 and 320x568; red anchor `479afd7` exits 2 naming exactly the 7 findings of Story 252. Rook design review APPROVED with zero blocking findings in real Chromium at 1280x800, 375x667, 320x568; Scout QA GO on the merged artifact. No claim of physical hardware verification anywhere.
