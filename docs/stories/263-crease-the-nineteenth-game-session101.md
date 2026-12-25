# Story 263: CREASE, the nineteenth game (Session 101, P0)

**Status:** Ready for development (Session 101, 2026-12-25).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 1).
**Priority:** P0, user-visible.
**Assigned to:** **Riven** (frontend, single new file build).
**Files touched:** `website/games/crease.html` ONLY (new). Riven never edits `dev/`, `docs/`, any other `website/` file, or `flambeee-team/` in this story.
**Depends on:** `flambeee-team/design-handoff.md` Session 101 section 1 (Rook, binding, subsections 1.0 through 1.12); `flambeee-team/session-plan.md` Session 101 (jakebot ruling A, quoted in decision 033, scope decision item 1); base `887c8f9` (`release(session100): v0.77.0 FULCRUM, the eighteenth game`; origin/main). Story 264 (hub card and cache) ships in the same PR; Story 265 (proof harness) verifies this file. Release target: v0.78.0 (single cut) only if Game 19 lands as a working playable artifact and every gate passes; otherwise it holds for Session 102 (guardrail 5).

## Summary

CREASE is Game 19 (`website/games/crease.html`, new, self-contained). Six tiles labelled A, B, C, D, E, F start flat in that order. The player's only move is a fold: pick a crease between two adjacent positions and pick which side flips over the other. The folded side mirrors about the crease, lands on top of the stationary side, every folded stack reverses its layer order, and a longer folded side overhangs past the far edge. The visible state is the ordered stack of layers at each remaining position. Win when the strip has collapsed to one position whose top-to-bottom layer order matches the seeded target order; lose when it collapses with a different order or the fold budget runs out. No timer, no account, zero dependencies, zero network after load, exactly one sanitized localStorage best-score key (`flambeee-crease-best`), no inline handler attributes, 44 px hit targets on the short axis, zero horizontal overflow at 375x667 and 320x568, keyboard parity for every pointer verb, a deterministic seeded probe `window.__crease` with pure `expert(seed)`, a commit guard on fold inputs, and exact copy with no em dashes and no AI tells.

**Erratum 2026-12-25 (Rook AMENDMENT section 9, binding):** FR-3 Example 4 printed the second starting strip as `AB|C|D|FE`; the corrected start is `A|B|D|FE`, which yields the printed `BD|AFE` under fold `c=2, L`. The fold rule, deal, solver, pinned vectors and shipped page were always correct; the example below carries the corrected start. No code changed.

## Scope / functional requirements

FR-1 (originality falsification test, binding, contract section 1.0). The mechanic claim is falsifiable and stated plainly so the dev wave and the design review can test it: the player's only move is a fold (crease plus side on a seeded strip of six distinct labeled tiles A to F, dealt flat in that order), the folded side mirrors about the crease and lands on top of the stationary side, every folded stack reverses its layer order, and when the folded side is longer its overhang extends past the far edge; the visible state is the ordered stack at each remaining position; the win is the collapsed single stack matching the target order dealt from the same seed. The move changes the shape of the board itself by reflection, and the state that matters is layer order inside a stack. No shipped game has a fold operator, a stack-of-layers state, or a layer-order win condition. The 18-row falsification table in the contract (Wordfire, Minesweeper, Simon, 2048, Cinder, Afterglow, Echo Rounds, Typewreck, SALTLINE, Empty Hands, LIGHTFARE, TRACE, TINT, TRIVET, GAVEL, STOW, SLUICE, FULCRUM) is the binding record; no row meets the reskin test (same input grammar producing the same state object under a new skin). Three shipped games CREASE is explicitly not a reskin of: **STOW** (places dealt polyominoes on a fixed 6x5 grid with rotations and wins on placement and row clears; CREASE never places on a grid, never rotates a piece, never clears a row, and folds the board itself), **TRACE** (draws a stroke that becomes walls, then walks a maze; CREASE draws nothing and walks nothing, the crease plus side choice is the whole input, and the result is a shorter strip of stacks, not a navigable maze), and **SLUICE** (pours known quantities between four fixed jugs clamped by capacities; CREASE has no quantities, no capacities, and no neighbour transfer, and a fold reflects a whole segment and reverses every stack it carries). Nearest ancestors, named honestly: stamp-folding (map-folding) combinatorics, where a strip stamped 1 to n is folded and the layer order at each position is counted; and origami/paper-fold puzzle apps, which ask the player to fold a 2D sheet to fit a shape. Distinct shipped form: one-dimensional with a seeded target order dealt by a reverse scramble from the same seed, the player must reproduce the exact stack order in a solver-derived fold budget with undo for one step, scoring rewards exact-match positions on a lose, and there is no timer and no 2D shape fitting. Stamp folding counts layers; it does not ask a player to steer a strip to a dealt order. Origami apps fit outlines; CREASE matches a layer permutation. Neither ancestor ships a seeded deal, a pure `expert(seed)` probe, or a best-score key. Banned patterns not used: timed pressure of any kind, memory-phase recall, hidden-information tapping, sealed-bid numeric stepping, hold-and-release timing, pointer-lock aim and fire, stroke authoring, slide-all merging, visible-amount transfer planning, group-weighing queries, rotate-and-place on a fixed grid. If a future reviewer collapses this mechanic into "a folding puzzle" and shows the input grammar, state object, and win predicate all pre-exist in one shipped game, directive 6 fails retroactively and the correct response is to retire CREASE, not to reskin it. No such row exists in the table.

FR-2 (states, inputs, transitions, exact, contract section 1.5). States on one screen: `TITLE`, `RUN`, `END`. `RUN` substates: `BUILD` (choosing crease and side, nothing committed), `LOCK` (the 120 ms commit guard after a committed fold). There is no pause state; tab hidden or window blur during RUN changes nothing, costs nothing, and replays nothing.

Objects: the strip of positions left to right, each position showing its top tile large with the full stack beneath in order and a depth count. The player sees, at all times in RUN: the strip with every stack readable top-first, the target line, `Folds left: N. Positions: M.`, the history, the armed crease and side named in the status line, and crease chips numbered left to right.

Inputs (pointer and keyboard parity, normative):

| Input | Pointer | Keyboard | Effect |
|---|---|---|---|
| Start / Again | START / AGAIN button | Space / Enter (non-repeat) while TITLE/END focused | TITLE to RUN (fresh deal of the boot seed); END to RUN (re-deal the boot seed identically). Boot, reload, and Again never change the seed mid-session |
| Arm crease `k` (1 to `L`-1) | Tap the crease gap between positions `k`-1 and `k`, or the adjacent position's crease chip; tapping the armed crease again disarms to none | Keys `1` to `5` arm creases 1 to 5 left to right over current positions | Exactly one crease armed, or none. Arming highlights the two positions it sits between and names crease and side in the status line. Crease numbers beyond the current position count are no-ops with status `That crease is gone.` (E2) |
| Fold side toggle | Tap `Left over` or `Right over` buttons | `Q` = Left over, `W` = Right over (also Tab-focus the side buttons and activate) | Side is a persistent setting for the run; it does not reset after a fold. Default at run start: `Left over` |
| Commit fold | FOLD button | `Enter` (non-repeat) in RUN | Legal only with a crease armed and `L >= 2`; spends one budget unit, pushes one undo snapshot, appends one history row, applies FR-3, checks win then budget. After a commit the crease disarms to none; the side setting persists |
| Undo | UNDO button | `U` | Single level only; restores the exact pre-fold snapshot including folds-used, budget, history, and the disarmed-crease state; never crosses END |
| Clear crease | Tap the armed crease again (disarm) | `Backspace` | Crease none, side unchanged, no budget spent |

Keyboard model, exact: `1` to `5` arm creases over current positions; `Q` sets Left over, `W` sets Right over; `Enter` commits the fold; `U` undoes one step; `Backspace` clears the armed crease. Every pointer action has a keyboard equivalent with identical state effect; no keyboard-only state exists.

Transitions:

1. `TITLE` on Start: deal the boot seed, enter `RUN/BUILD` with the flat strip, crease none, side `Left over`, folds used 0, folds left = budget, history empty.
2. `RUN/BUILD` fold with no crease armed: **no transition, no budget spent**, status exactly `Pick a crease first.` (edge E1).
3. `RUN/BUILD` fold with a crease armed: commit per FR-3, enter `RUN/LOCK` for `ANIM_MS` 120 ms, then return to `RUN/BUILD` with the crease disarmed. Windows: `L' = max(c, L-c)` positions remain.
4. Win check, before budget check: if the fold collapses to one position whose stack equals `target0`, transition to `END` win immediately, even on the budget-th fold (win on the budget-th fold is WIN, edge E6).
5. Budget check: else if folds used reaches budget with `L > 1`, or `L == 1` with a mismatched stack, transition to `END` lose. Note `L == 1` mismatch always ends the run whether or not budget remains (no folds remain legal).
6. `END` on Again: re-deal the boot seed identically, enter `RUN/BUILD`. Reload restarts at `TITLE` with a fresh boot seed; best persists (edge E9).

`e.repeat` is ignored for fold, undo, and start/again. Ctrl/Cmd/Alt never drive the game. Space/Enter on a focused button fires once only (no double fire through the button plus the handler). The commit guard ignores fold inputs for `ANIM_MS` 120 ms after a committed fold; crease arming, side toggle, clear, and undo stay live inside the guard window. Rapid FOLD taps inside the guard are ignored, not queued. No timer exists anywhere. `Date` is read once at boot for the seed and never during play.

Seed convention (binding): canonical mulberry32, every intermediate op wrapped to 32 bits (`website/games/stow.html` lines 195-203 are the reference text, copied verbatim). Boot seed: `?seed=N` harness path first (negative seeds legal, coerced with `| 0`), else `(Date.now() | 0)`. AGAIN re-deals the boot seed identically. No daily mode, no `Date` read after boot, no new randomness at start or restart.

FR-3 (formulas with units, exact, contract sections 1.1, 1.2, 1.3, 1.4). Board shape (frozen, not tuning): `N` = 6 tiles labelled `A`, `B`, `C`, `D`, `E`, `F` (letters are the tile faces; ids 0 to 5 in code). The strip starts flat: position `i` (left to right, `i` = 0..5) holds the single-tile stack `[tile i]`, top first. The target is a permutation of the six tiles, dealt per seed by reverse scramble below. Win needs an exact match; nothing else wins.

Fold rule (exact): a fold is a pair `(c, side)` where `c` is the left-segment length in current positions (`1 <= c <= L-1`, `L` = current position count) and `side` is `L` or `R`.

- `side = R` ("Right over"): the right segment (positions `c..L-1`) flips left over the crease and lands on top of the stationary left segment (positions `0..c-1`). Moving position `c+m` (`m` = 0 closest to the crease) mirrors onto stationary position `c-1-m`. Every moving stack reverses its layer order and is placed on top of the stationary stack it lands on (or stands alone where it overhangs).
- `side = L` ("Left over"): the left segment (positions `0..c-1`) flips right over the crease and lands on top of the stationary right segment (positions `c..L-1`). Moving position `c-1-m` (`m` = 0 closest to the crease) mirrors onto stationary position `c+m`. Every moving stack reverses its layer order and is placed on top of the stationary stack it lands on (or stands alone where it overhangs).

Stack reversal (exact): a stack written top-first `[t1, t2, ...]` (`t1` on top) in the moving segment becomes `[..., t2, t1]` after the fold (bottom tile on top), and that reversed list is concatenated on top of the stationary stack: new stack = `reversed(moving) ++ stationary`. Stationary stacks keep their layer order unchanged. Tiles never leave the board: the multiset union of all stacks is always `{A, B, C, D, E, F}`.

Overhang (exact): when the moving segment is longer than the stationary segment, the excess moving positions have no stationary partner. They extend past the far edge in mirror order: for `side = R`, moving position `c+m` with `m >= c` lands at line position `-(m-c+1)` relative to the leftmost stationary position (further left as `m` grows); for `side = L`, moving position `c-1-m` with `m >= L-c` lands past the rightmost stationary position. Overhang stacks are reversed moving stacks standing alone. After the fold, positions are renumbered contiguously left to right (`0..L'-1`) preserving line order; tile identities and stack orders are unaffected by renumbering. The player never sees line coordinates, only the left-to-right strip.

Worked fold examples (binding; the harness asserts these byte for byte). Stacks are written top-first, positions joined by `|`, tiles as letters.

- *Example 1 (no stacks yet, right over):* start `A|B|C|D|E|F`, fold `c=4, R` (right segment `E,F` over stationary `A,B,C,D`): `E` lands on `D` reversed to `[E]` on top, `F` lands on `C`. Result: `A|B|FC|ED`. Positions 4.
- *Example 2 (overhang, right over):* start `A|B|C|D|E|F`, fold `c=1, R`: stationary `[A]`; moving `B` (m=0) lands on `A` giving `BA`; `C` (m=1), `D` (m=2), `E` (m=3), `F` (m=4) overhang left in that order. Result left to right: `F|E|D|C|BA`. Positions 5.
- *Example 3 (stack reversal on landing):* from state `ABC|D|E|F` (stack `ABC` top-first at position 0), fold `c=1, R`: stationary `ABC` stays; moving `D` lands on top giving `DABC`; `E`, `F` overhang. Result: `F|E|DABC`. The reversed moving stacks here are singletons; Example 4 shows a multi-tile reversal.
- *Example 4 (multi-tile stack reversal):* from state `AB|C|D|E|F`, fold `c=1, R`: stationary `AB` stays (top `A`); moving `C` lands on top giving `CAB`. Result: `F|E|D|CAB`. And from state `A|B|D|FE` (stack `FE` top-first), fold `c=2, L` ("left over" onto stationary `D|FE` renumbered): moving closest `B` lands on `D` giving `BD`; moving `A` lands on `FE` reversed-moving `[A]` on top giving `AFE`. Result: `BD|AFE`. (See the pinned vectors in FR-9 for multi-step sequences reaching a single stack.)

Collapse: each fold reduces or keeps the position count: `L' = max(c, L-c)` positions. Play ends exactly when `L' = 1` (a single stack of six tiles). No fold is offered at `L = 1`; the run is already in END.

Reachability (measured exhaustively for the contract, no sampling): from the flat start, the fold graph at `N` = 6 has 449 reachable states and 144 distinct single-stack orders (of 720 permutations). Expert depth (shortest fold sequence to each target) over all 144: min 3 folds, max 5 folds; distribution: depth 3 on 24 targets, depth 4 on 90 targets, depth 5 on 30 targets. Every dealt target (below) is in this reachable set by construction, and every reachable target is solvable inside its budget.

Deal generation (exact, pure): pure function of `seed`. `rng = mulberry32(seed | 0)`.

1. Build the flat strip: six singleton stacks `A|B|C|D|E|F`.
2. Scramble: while positions remain (`L > 1`), draw `c = 1 + floor(rng() * (L - 1))` (1..L-1), then draw `side = (floor(rng() * 2) == 0) ? 'L' : 'R'`, and fold `(c, side)` by the rule above. Record each scramble fold. Stop at one position; its single stack (top-first) is `target0`.
3. Solve: run the expert BFS (below) from the flat start to `target0`. `depth = |expert path|`, `budget = depth + SLACK`.
4. Accept the deal unconditionally. There is no rejection loop, no attempts cap, and no fallback seed: every scramble ends at a reachable target and every reachable target is solvable (reachability above), so `expert(seed)` always returns `solved: true`. `deal(seed)` returns `{target0, scrambleMoves, expertMoves, depth, budget}`.

The scramble uses a variable number of rng draws (two per scramble fold); mirror parity is on `target0`, `depth`, and `expertMoves`, asserted field for field (Story 265).

Identity-target note (measured, stated so review does not relitigate it): 10 of seeds 1..2000 deal the identity target `A B C D E F` (expert depth 3). An identity deal is a legal run (the player must still fold the strip to one stack in that exact order); it is not rejected and never re-dealt. Pinned vectors avoid it.

Solver and budget (the expert): breadth-first search from the flat start over the fold graph to the goal `L` = 1 with stack equal to `target0`. Neighbours expand in this fixed order everywhere (UI-independent; JS, mirror, and hints all agree): for `c = 1, 2, ..., L-1`: move `(c, 'L')`, then move `(c, 'R')`. Visited is keyed by the canonical state string (positions joined by `|`, each stack its tile letters top-first joined by nothing, e.g. `AB|C|D`). First goal dequeued wins; the path is reconstructed from parents. The state space is tiny (449 states), so BFS runs in well under a millisecond and `expert(seed)` is pure with no DOM access, no storage access, and no mutation of live state. Tie-breaking is therefore deterministic and mirror-reproducible; no floating point enters solver parity (all comparisons are integer folds and string keys over letters A to F).

Budget: `budget(seed) = depth(seed) + SLACK` folds (units: folds), `SLACK` = 2 folds. Budget range over all deals: 5 to 7 folds (depth 3 to 5). The player sees the budget at run start as exactly `Folds left: N` and it decrements by 1 per committed fold, including folds that make no progress. No fold is refunded except through UNDO. `expert(seed)` plays its solved path and never touches the slack.

Scoring (all scores are unitless points (pts) except `matches`, which is counted in tiles (0..6)):

- `used` = folds committed this run (integer folds, 0..budget).
- `matches` = number of positions `i` (0..5, top-to-bottom) where the final single stack's tile equals `target0[i]` (integer tiles, 0..6; equals 6 exactly on a win).
- Win score: `score = max(0, PTS_WIN_BASE - PTS_WIN_PER_FOLD * used)` pts. Defaults `PTS_WIN_BASE` 500 pts, `PTS_WIN_PER_FOLD` 20 pts per fold: expert scores 440 pts (depth 3), 420 pts (depth 4), 400 pts (depth 5).
- Lose score: `score = max(0, floor(PTS_LOSE_MAX * (matches - 1) / (N - 1)))` pts, `N` = 6 tiles, `PTS_LOSE_MAX` = 200 pts. The `max(0, ...)` guard is load-bearing: `matches` = 0 yields 0 pts, never a negative score. A lose with 6 matches is a win and never scored here. Lose with 5 matches scores `floor(200 * 4 / 5)` = 160 pts; 4 matches 120 pts; 3 matches 80 pts; 2 matches 40 pts; 0 or 1 match 0 pts. Max lose 160 pts < min win 400 pts (expert) and < any player win inside budget (worst in-budget win at budget 7 scores 360 pts).

Score is computed once at END from the final state only; the HUD shows folds left and positions, never points. Best-score persistence per FR-6 storage rules.

Why this shape: the budget is earned, not guessed: the solver proves each seed solvable in `depth` folds, and `SLACK` 2 buys the player two mistakes beyond optimal play. Measured baselines (FR-8): the greedy one-ply competitor wins 3.35% of seeds; random and naive balanced-fold each win 1.65%. Winning requires reasoning about mirror and reversal, not collapsing the strip any way that reaches one stack.

FR-4 (tuning constants, binding table, contract section 1.7). Single file location for every constant: the `CONFIG` block at the top of the game script in `website/games/crease.html`. `CONFIG_MIN` / `CONFIG_MAX` cover numeric keys only; `BEST_KEY` is excluded; `bounds()` exposes the same table. `N` = 6 tiles, the flat start `A|B|C|D|E|F`, the scramble draw order, and the BFS neighbour order are frozen structural constants beside CONFIG, not keys.

| Name | Default | Min | Max | Unit | Location |
|---|---|---|---|---|---|
| `SLACK` | 2 | 1 | 3 | folds | `website/games/crease.html` CONFIG |
| `PTS_WIN_BASE` | 500 | 300 | 800 | pts | `website/games/crease.html` CONFIG |
| `PTS_WIN_PER_FOLD` | 20 | 10 | 40 | pts per fold | `website/games/crease.html` CONFIG |
| `PTS_LOSE_MAX` | 200 | 100 | 250 | pts | `website/games/crease.html` CONFIG |
| `ANIM_MS` | 120 | 80 | 250 | ms commit guard | `website/games/crease.html` CONFIG |
| `BEST_KEY` | `flambeee-crease-best` | exact string | exact string | storage key | `website/games/crease.html` CONFIG |

Changing any default after the proof runs requires re-pinning FR-8, FR-9, and the Story 265 mirror/balance pins in the same PR; silent reuse of pinned vectors or balance figures is forbidden (Session 100 erratum precedent).

FR-5 (edge cases and failure modes, exact, contract section 1.8).

- **E1 (illegal fold, no crease):** FOLD with no crease armed spends nothing (status `Pick a crease first.`, no budget, no history row, no snapshot pushed; UNDO after it still undoes the last committed fold).
- **E2 (crease beyond board):** arming crease `k > L-1` is a no-op with status `That crease is gone.` (reachable only via keys after a fold shrinks the strip; pointer crease chips only exist for live creases).
- **E3 (side default and persistence):** side defaults to `Left over` at run start and persists across folds within the run; only `Q`/`W` or the side buttons change it. Reset only on a new run (Start/Again).
- **E4 (uninformative fold):** a fold that does not reduce mismatches is legal and charged (budget decrements, history appended). No error copy. The player can always spend budget badly; END lose scores by matches (FR-3).
- **E5 (undo):** single-level only. Undo restores the exact pre-fold snapshot (strip, folds used, history length, crease none). Spam toggles at most two states. Undo with no snapshot reads `Nothing to take back.` and changes nothing. Undo never crosses END (END has no undo binding) and never refunds a fold except by restoring the snapshot.
- **E6 (win on budget-th fold):** WIN (win checked before budget, FR-2). A win at `used = budget` scores `max(0, 500 - 20 * budget)` (360..400 pts by budget 5..7), still above max lose 160 pts.
- **E7 (double-fire):** collapses to one fold per gesture (`e.repeat` suppressed, 120 ms fold lock, focused-button single fire). Rapid FOLD taps inside the guard are ignored, not queued.
- **E8 (storage):** denial/corruption sanitizes silently to no record (one key only, no error copy, no console error; FR-6).
- **E9 (reload):** reload mid-run restarts at TITLE with a fresh boot seed; partial progress lost by design; best persists if already written at a prior END; no run state persisted.
- **E10 (tile conservation invariant):** every stack in every state partitions `{A..F}` exactly once. A state violating this is a blocking defect (the harness asserts conservation after every fold on every tested seed; do not ship). Symmetric impossible-state guard to FULCRUM E10.
- **E11 (solver / mirror drift):** BFS neighbour-order or fold-model drift between JS and the Python mirror is FAIL tripwired by the pinned vectors (FR-9) and seeds 1..200 equality (Story 265).
- **E12 (mulberry32 slip):** desynchronises every deal; guarded by seeds 1..200 equality and the three pinned vectors (full `target0`, `depth`, `expertMoves`, `budget`, `score` equality asserted, not score alone).

Failure modes (what the player sees when things go wrong):

- *Wrong final order:* END lose copy (FR-6) shows the target order top to bottom, then the player's order top to bottom, then the match count. No partial reveal earlier; target is shown from run start (FR-6) so a lose is legible as "you built a different stack," never as hidden information.
- *Budget exhausted with strip unfolded:* END lose with the same reveal; matches computed on the single stack only if `L == 1`, else 0 (unfolded strip scores 0 pts; copy says `Strip left unfolded.` in place of the player-order line).
- *Storage blocked:* identical play; END shows `No best score yet.` (or the in-memory best only if a prior END this page-load wrote one; in-memory fallback never fabricates a persisted record across loads).
- *Tab hidden mid-run:* no state change, no penalty, no input replay.

Storage (binding, contract section 1.6): one key only: `flambeee-crease-best`, value `JSON.stringify(integer)`, accepted range finite integers in [0, 99999999], written at END only when the closing score strictly beats the stored best. Read/write wrapped in try/catch with an in-memory fallback; corrupt, fractional, negative, or oversized values sanitize to 0 and never display; denial is silent (no error copy, no console error). `hasBest()` is the single predicate for every best display; no display ever prints a fabricated 0. Fresh END copy is exactly `No best score yet.`; with a record, `Best score: N.` No plays counter, no second key. This follows `docs/play-counter-pattern.md` (single best-score key shape; the plays family is not used here).

FR-6 (exact copy and readable states, binding, contract section 1.10; plain punctuation, no em dashes). Every state the player must distinguish is readable without colour alone; stacks read top tile first with a depth count, the armed crease and side are named in the status line, and END reveals both orders in words. Palette owns all visual direction and presentation; this contract decides that the distinction exists in text or position.

- TITLE: heading `CREASE`, tagline `Fold the strip. Match the stack order.` How-to lines, exactly: `Pick a crease, then fold one side over.` / `The folded side mirrors and stacks on top. Longer sides overhang.` / `Win when one stack matches the target order. Lose when it folds to a different order.` START button `Start`.
- RUN status defaults: `Folds left: N. Positions: M.` (N = budget remaining folds, M = current position count). Target line, visible for the whole run: `Target top to bottom: D C B A F E.` (letters space separated, dealt `target0`).
- Crease/side status: `Pick a crease.` (none armed) / `Crease after position K. Left over.` / `Crease after position K. Right over.` Side buttons exactly `Left over` and `Right over`. FOLD button `Fold`. UNDO button `Undo`.
- Illegal / feedback status, exactly: `Pick a crease first.` (E1) / `That crease is gone.` (E2) / `Fold taken back.` (undo ok) / `Nothing to take back.` (undo empty) / `Crease cleared.` (clear).
- History rows, one per committed fold in commit order: `1. Crease after 2, left over.` (1-based; crease number and side words exactly `left over` / `right over`). Visible in RUN and on END.
- Stack reading: each position shows its top tile large with the full stack beneath in order and a count (e.g. stack `DCBAFE` reads top `D` then `C B A F E`). Tile buttons/chips carry their letter (`A` to `F`) as accessible name at all times; crease chips carry `Crease K` as accessible name (K 1-based left to right).
- END win: `Order matched.` then `Top to bottom: D C B A F E.` then `Folds used: W of B.` Score line per storage rules above (`No best score yet.` / `Best score: N.`). AGAIN button `Again`.
- END lose (collapsed, mismatched): `Different order.` then `Target top to bottom: D C B A F E.` then `You folded: E D C F B A.` then `Matching tiles: M of 6.` then the score line. AGAIN `Again`.
- END lose (budget out, strip unfolded): `Out of folds.` then `Strip left unfolded.` then the target line and match line as above (matches 0, score 0 pts unless a prior best displays). No player-order line in this branch.

Onboarding order (first 30 seconds, binding): TITLE how-to (3 lines above) then Start; first RUN screen shows flat strip, target line, `Folds left` HUD, and `Pick a crease.` with crease chips numbered left to right. The first fold needs no tutorial overlay; the status line names crease and side before commit. Blocked folds (E1, E2) speak in the status line only, never a modal.

FR-7 (probe, binding, contract section 1.3). `window.__crease`, version `1`, read-only except `expert`. Members:

| Member | Returns |
|---|---|
| `version` | the number 1 |
| `config()` | fresh copy of CONFIG (5 numeric keys + `BEST_KEY`) |
| `bounds()` | fresh `{min, max}` per numeric key |
| `state()` | `'TITLE'` / `'RUN'` / `'END'` |
| `strip()` | fresh copy of current stacks, each top-first tile letters, left to right, or the flat start on TITLE before the first deal |
| `target()` | fresh copy of `target0` top-to-bottom, or `null` on TITLE before the first deal |
| `crease()` | integer `c` armed, 0 for none |
| `side()` | `'L'` / `'R'` |
| `foldsLeft()` | integer budget remaining |
| `used()` | integer folds committed |
| `history()` | fresh copy of `[{c, side}]` in commit order |
| `best()` | sanitized stored best integer, 0 when no valid record |
| `expert(seed)` | pure; returns `{seed, target0, scrambleMoves, expertMoves, depth, budget, score, solved}`; no DOM access, no storage access, no mutation of live state |

`config()` and `bounds()` key sets must match the FR-4 table exactly. `expert(seed)` derives `target0` from the seed alone; it never reads the live run. Nothing in RUN renders probe-only data beyond the player-visible strip and target, which are also on screen.

FR-8 (balance rationale and simulation plan, binding for Story 265, contract section 1.11). Computed from FR-2 and FR-3 exactly (expert = BFS shortest path; random = uniform over legal `(c, side)` pairs at each step via `mulberry32((seed + 1000003) | 0)`, charged per commit until `L` = 1, scored with the FR-3 formulas using its fold count (win score clamped at 0); naive = always fold at the crease minimizing `|L - 2c|` (ties: smallest `c`), folding the shorter side over (equal halves: `Left over`), played to collapse, scored as random; greedy = one-ply match maximizer preferring a fold reaching `L` = 1 with the most target matches (ties: BFS neighbour order), else preferring the fold minimizing `10 * L' + |L - 2c|` (ties: BFS order), played to collapse, scored as random).

Exhaustive over all 144 reachable targets: expert depth min 3, max 5, mean 4.04 folds (24 targets depth 3, 90 depth 4, 30 depth 5).

Seeded balance over seeds 1..2000 (`budget = depth + SLACK` 2):

| Policy | Win rate | Mean score (pts) | Median (pts) | Min | Max |
|---|---|---|---|---|---|
| expert | 1.000 | 427.1 | 420 | 400 | 440 |
| random | 0.0165 | 22.7 | 0 | 0 | 440 |
| naive balanced-fold | 0.0165 | 23.1 | 0 | 0 | 440 |
| greedy one-ply | 0.0335 | 44.2 | 40 | 0 | 440 |

Expert depth over seeds 1..2000: depth 3 on 829 seeds, depth 4 on 1053, depth 5 on 118; budgets 5/6/7 respectively. Distinct targets over seeds 1..2000: 137 of 144 reachable. Scramble length distribution: 3 folds 664 seeds, 4 folds 1089, 5 folds 247. Mean final matches: random 1.04 tiles (naive and greedy match means recorded for the harness log; win rate and score are the gated figures).

Pass thresholds (Story 265 balance leg; any miss is FAIL 1, never a silent re-pin):

- Expert win rate equals 1.000 over seeds 1..2000; every seed depth in [3, 5] and budget in [5, 7] asserted 2000/2000; expert mean >= 400 pts (measured 427.1), median >= 400 (measured 420), min >= 400 (measured 400).
- Random win rate <= 0.10 (measured 0.0165) and random mean <= 80 pts (measured 22.7); naive win rate <= 0.10 (measured 0.0165) and naive mean <= 80 pts (measured 23.1); greedy win rate <= 0.15 (measured 0.0335) and greedy mean <= 120 pts (measured 44.2).
- Ordering: expert mean > greedy mean > random mean and expert mean > naive mean (427.1 > 44.2 > 22.7; 427.1 > 23.1).
- Pinned vectors (FR-9) reproduce field for field; seeds 1..200 mirror equality (`target0`, `depth`, `expertMoves`, `budget`, `score`) holds 200/200.

Why these thresholds: the expert never loses (budget proves it), and no cheap policy comes close (best competitor wins 3.35% of seeds). The gap proves the fold grammar is load-bearing: winning requires reasoning about mirror and reversal, not collapsing the strip any way that reaches one stack. `SLACK` 2 buys two mistakes beyond optimal play; thresholds leave headroom for re-measurement noise while still failing a broken deal or solver.

Seeds and run count: balance seeds 1..2000 (2,000 deals, one run each per policy, 6,000 policy runs total); mirror equality seeds 1..200; pinned vectors seeds 7, 42, 1371.

FR-9 (pinned seed vectors, binding, contract section 1.9). Deal via FR-3 (scramble draws `c` then `side` per fold). `target0` written top-to-bottom with spaces. Each expert fold is `[c, side]` (`c` = left-segment length in current positions, `side` `L` = left segment over, `R` = right segment over). States written `stack|stack|...` top-first per stack, left to right. The harness asserts every field, not score alone. Score check: `max(0, 500 - 20 * depth)` gives 420 (depth 4) and 400 (depth 5).

Canonical mulberry32 check (assert in harness static leg): `mulberry32(7)` first three draws are `0.011704753153026104`, `0.06195825757458806`, `0.97690763277933` (seed coerced `| 0`).

- **`expert(7)`**: `target0` `D C B A F E`; `scrambleMoves` `[[1,"L"],[4,"R"],[2,"L"],[1,"L"]]`; `expertMoves` `[[1,"L"],[4,"R"],[2,"L"],[1,"L"]]` (BFS shortest path coincides with the scramble here; both are pinned so the mirror asserts both); depth 4, budget 6, score 420, solved true.
  Worked sequence from flat `A|B|C|D|E|F`:
  - fold `[1,"L"]` (left segment `[A]` over): `AB|C|D|E|F`
  - fold `[4,"R"]` (right segment `[F]` over stationary left): `AB|C|D|FE`
  - fold `[2,"L"]` (left `AB|C` over `D|FE`): `CD|BAFE`
  - fold `[1,"L"]` (left `CD` over `BAFE`): `DCBAFE` (single stack, top-first `D C B A F E` = target0, WIN).
- **`expert(42)`**: `target0` `E D C F B A`; `scrambleMoves` `[[4,"L"],[3,"R"],[1,"R"],[1,"R"]]`; `expertMoves` `[[1,"R"],[2,"L"],[2,"L"],[1,"R"]]`; depth 4, budget 6, score 420, solved true.
  Worked sequence from flat `A|B|C|D|E|F`:
  - fold `[1,"R"]` (right segment over single `[A]`; overhang): `F|E|D|C|BA`
  - fold `[2,"L"]` (left `F|E` over `D|C|BA`): `ED|FC|BA`
  - fold `[2,"L"]` (left `ED|FC` over `BA`): `CFBA|DE`
  - fold `[1,"R"]` (right `DE` over `CFBA`): `EDCFBA` (single stack, top-first `E D C F B A` = target0, WIN).
- **`expert(1371)`**: `target0` `F E D B A C`; `scrambleMoves` `[[5,"R"],[1,"R"],[1,"R"],[1,"L"],[1,"R"]]`; `expertMoves` `[[1,"L"],[1,"L"],[1,"L"],[2,"L"],[1,"L"]]`; depth 5, budget 7, score 400, solved true.
  Worked sequence from flat `A|B|C|D|E|F`:
  - fold `[1,"L"]`: `AB|C|D|E|F`
  - fold `[1,"L"]`: `BAC|D|E|F`
  - fold `[1,"L"]`: `CABD|E|F`
  - fold `[2,"L"]`: `EF|DBAC`
  - fold `[1,"L"]`: `FEDBAC` (single stack, top-first `F E D B A C` = target0, WIN).

Consistency rule for Story 265: these vectors are reproduced by replaying `expertMoves` under FR-3 from the flat start to the single `target0` stack, and by re-running the FR-3 scramble from the same seed to `target0` with the pinned `scrambleMoves`. Any vector that cannot be replayed both ways is a contract defect: fix the contract before building, never patch the vector to fit broken code.

## BDD scenarios

**Scenario 1: First fold lands by tap and overhang is visible.** Given TITLE at 375x667, when the player taps Start, then the player sees six positions A B C D E F left to right, the target line, `Folds left: N. Positions: 6.`, history empty, and `Pick a crease.` When the player arms crease 1 and taps Fold with Right over on seed 42, then the strip reads F|E|D|C|BA left to right, folds left drops by 1, and history row 1 reads `1. Crease after 1, right over.`

**Scenario 2: Illegal fold costs nothing.** Given RUN with no crease armed, when the player activates Fold, then the status reads `Pick a crease first.`, folds left is unchanged, and no history row appears (E1).

**Scenario 3: Crease beyond the board is a no-op.** Given a collapsed strip with fewer positions, when the player presses a crease key beyond the current position count, then the status reads `That crease is gone.` and no state changes (E2).

**Scenario 4: Win by matching the stack order.** Given seed 42, when the player folds (1,R), (2,L), (2,L), (1,R) in order, then END win reads `Order matched.`, top to bottom reads `E D C F B A.`, folds used reads `4 of 6.`, and the score line shows the stored best or `No best score yet.` (FR-9 vector).

**Scenario 5: Lose on a wrong collapsed order.** Given a collapsed wrong stack, when END lose shows, then it reads `Different order.`, the target line, a `You folded:` line with the player's order, `Matching tiles: M of 6.`, and Again re-deals the same seed.

**Scenario 6: Lose when the budget runs out unfolded.** Given budget exhausted with the strip unfolded, when END lose shows, then it reads `Out of folds.` and `Strip left unfolded.`, matching tiles 0 of 6, score 0 pts unless a prior best displays.

**Scenario 7: Undo restores exactly once.** Given one committed fold, when the player presses Undo, then the strip, folds left, and history return to the pre-fold state and the status reads `Fold taken back.`; pressing Undo again reads `Nothing to take back.` and changes nothing. Undo never crosses END.

**Scenario 8: Double-fire collapses to one fold.** Given a crease armed, when two taps land inside one `ANIM_MS` 120 ms window, then exactly one fold executes (one budget spend, one history row). Given a focused START or AGAIN button, when Space/Enter is pressed once, then exactly one transition fires; held-key auto-repeat counts once because `e.repeat` is ignored.

**Scenario 9: No timer.** Given RUN idle for 60 seconds with no input, when the player returns, then folds left, positions, strip, and history are byte-identical to the idle moment. Nothing expires. Tab hidden or window blur during RUN likewise changes nothing.

**Scenario 10: Touch and keyboard parity.** Given keyboard-only play (no pointer), when the player arms creases with keys 1 to 5, toggles side with Q/W, folds with Enter, and undoes with U, then every state matches the pointer path exactly (parity).

**Scenario 11: Best score is honest under denial and corruption.** Given no stored record, when a run ends, then the best line is `No best score yet.` before any record and `Best score: N.` only after a real stored score; blocked storage still completes the full run with zero console errors; corrupt values sanitize to no-record display and never display a fabricated 0.

**Scenario 12: Probe determinism.** Given `window.__crease` version 1, when `expert(7)`, `expert(42)`, and `expert(1371)` are called, then every field matches FR-9 exactly, including every fold in `scrambleMoves` and `expertMoves`, and calling `expert` mutates no live state, reads no DOM, and touches no storage.

## Acceptance criteria

- **AC-1.** File `website/games/crease.html` exists as one new self-contained file: zero dependencies, zero network after load, no account, no inline handler attributes, exactly one CONFIG block with the 6 keys of FR-4 and matching `CONFIG_MIN`/`CONFIG_MAX` for the 5 numeric keys, canonical mulberry32 text from `website/games/stow.html` lines 195-203 present, storage key `flambeee-crease-best` the only localStorage key, frozen structural constants (`N` 6, flat start `A|B|C|D|E|F`, scramble draw order, BFS neighbour order) beside CONFIG, zero em dash characters in shipped copy.
- **AC-2.** States, inputs, and transitions are exactly FR-2, including the exact status strings `Pick a crease first.`, `That crease is gone.`, `Fold taken back.`, `Nothing to take back.`, and `Crease cleared.`, the 120 ms `ANIM_MS` commit guard on fold inputs only (arming, side, clear, undo stay live), `e.repeat` suppression, and win-before-budget ordering (win on the budget-th fold is WIN, E6).
- **AC-3.** Deal, solver, and scoring follow FR-3 exactly: reverse scramble by `c` then `side` draws from flat `A|B|C|D|E|F` to a single `target0` stack, BFS neighbour order `(c,'L')` then `(c,'R')` for `c` ascending, budget `depth + SLACK` (2) giving 5 to 7, win `max(0, 500 - 20 * used)` pts, lose `max(0, floor(200 * (matches - 1) / 5))` pts, every deal accepted with no rejection loop.
- **AC-4.** Every exact copy string of FR-6 appears byte-for-byte, including document title `CREASE - Flambeee`, tagline `Fold the strip. Match the stack order.`, the three how-to lines, HUD counters, the target line, crease/side status lines, history row shape, stack reading with depth counts, END win/lose lines (both lose branches), score and best lines, and `Start` / `Again` buttons.
- **AC-5.** Probe `window.__crease` version 1 exposes exactly the 13 members of FR-7; `expert(seed)` is pure and returns `{seed, target0, scrambleMoves, expertMoves, depth, budget, score, solved}` with `solved` true for every deal.
- **AC-6.** Pinned vectors match FR-9 field by field: seed 7 depth 4, budget 6, score 420, `target0` `D C B A F E`; seed 42 depth 4, budget 6, score 420, `target0` `E D C F B A`; seed 1371 depth 5, budget 7, score 400, `target0` `F E D B A C`; both scramble and expert sequences replay to the worked states fold for fold.
- **AC-7.** Touch and layout: 44 px hit targets on the short axis for every chrome control at 375x667 and 320x568, zero horizontal overflow at both viewports in TITLE, RUN/BUILD, RUN with history, and END, real taps and keys drive the full win/lose paths.
- **AC-8.** Originality: the 18-row falsification table passes; CREASE is not a reskin of STOW, TRACE, or SLUICE (named in FR-1); no banned pattern is used; no FPS or controller work exists in the file.

## Design acceptance criteria (Rook, observable BDD, contract section 1.12, kept separate)

These are Rook's design acceptance criteria from contract section 1.12, transcribed verbatim. They are distinct from the functional criteria above. Rook reviews the build against these; Scout turns them into test cases. On conflict, this block wins for mechanic fidelity.

```text
Given the TITLE screen, when I read it, then the heading reads CREASE,
the tagline reads "Fold the strip. Match the stack order.", the three
how-to lines match section 1.10 exactly, and Start is the only action.

Given a RUN screen, when I look at the strip, then I see six positions
A B C D E F left to right, the target line "Target top to bottom:"
followed by the dealt order, "Folds left: N. Positions: 6.", history
empty, and no crease armed ("Pick a crease.").

Given RUN with a crease armed after position 2 and side Right over,
when I read the status line, then it reads "Crease after position 2.
Right over." and FOLD is enabled.

Given RUN with no crease armed, when I activate Fold, then status
reads "Pick a crease first.", folds left is unchanged, and no history
row appears (E1).

Given seed 42 RUN (harness ?seed=42), when I fold crease 1 Right over,
then the strip reads F|E|D|C|BA left to right (overhang visible),
folds left drops by 1, and history row 1 reads "1. Crease after 1,
right over."

Given seed 42 RUN, when I play folds (1,R), (2,L), (2,L), (1,R) in
order, then END win reads "Order matched.", top to bottom reads
"E D C F B A.", folds used reads "4 of 6.", and the score line shows
the stored best or "No best score yet." (section 1.9 vector).

Given a collapsed wrong stack, when END lose shows, then it reads
"Different order.", the target line, a "You folded:" line with my
order, "Matching tiles: M of 6.", and Again re-deals the same seed.

Given budget exhausted with the strip unfolded, when END lose shows,
then it reads "Out of folds." and "Strip left unfolded.", matching
tiles 0 of 6.

Given RUN after one committed fold, when I press Undo, then the strip,
folds left, and history return to the pre-fold state and status reads
"Fold taken back."; pressing Undo again reads "Nothing to take back."

Given keyboard-only play (no pointer), when I arm creases with keys
1 to 5, toggle side with Q/W, fold with Enter, and undo with U, then
every state matches the pointer path exactly (parity).
```

## Plan B (binding, contract section 1.8, cut order)

Cut in this order, re-measuring balance and re-pinning sections 1.4, 1.8, 1.9, and Story 265 sections 3.2 in the same PR on every step, never silently reusing pins:

1. **UNDO drops entirely** (button, key, snapshot state excluded; status copy removed). Pinned vectors unchanged because the expert never undoes.
2. **Lose partial credit flattens** (`PTS_LOSE_MAX` effect drops to 0; every lose scores 0 pts). Win scores and vectors unchanged; thresholds re-measured. Only fires if the lose formula rounds or displays wrong.
3. **`SLACK` drops 2 to 1** (budget 4 to 6 folds; re-pin). Only if play testing shows budgets trivially loose.

Never cut: the crease-plus-side fold grammar with mirror, stack reversal, and overhang; `N` = 6; the scramble deal; the solver-derived budget; the pure deterministic deal; the pure `expert(seed)` probe; the layer-order win predicate; the commit guard; `e.repeat` suppression; the single sanitized best key with `hasBest()` copy; 44 px chrome; or zero overflow at 375x667 and 320x568. If `expert(seed)` cannot be built pure and mirror-exact, the story does not ship; a live-only score is not a Plan B. Onboarding copy (FR-6) is never cut to save space; shorten how-to lines only by dropping the third line, never by shrinking targets or removing the target display.

## Dependencies and collision notes

- Story 263 (Riven) touches ONLY `website/games/crease.html` (new). Riven never edits `dev/`, `docs/`, any other `website/` file (including `website/index.html`, `website/sw.js`, `website/sitemap.xml`; those are Story 264), or `flambeee-team/`.
- Story 264 (Riven, same PR) owns the hub card, capture, hero, cache 58 to 59, precache, and sitemap. Story 265 (Kai) verifies this file and never edits it to make a leg pass; Riven never edits a harness to make the game pass.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing; flag discrepancies to Rook before the PR opens.
- Palette owns all visual direction and presentation; this story owns behavior, readable states, and the exact numbers and strings above.

## Out of scope (explicit)

OUT OF SCOPE: no changes to the other 18 games or the 6 apps; no FPS work, no controller or gamepad work of any kind; no seventh app, no Flambeee Apps work, no native work, no `src/` work, no cron or config change; no distribution action (memo stays parked, 0 actions); no traffic numbers before 2026-12-31 (measurement window runs to 2026-12-31); no hardware claim anywhere (physical gamepad gate stays OPEN-BLOCKED-ON-HARDWARE; allowed hardware wording only, verbatim: `Controller support is new and unverified on physical hardware.`; CREASE ships touch and keyboard copy only); no `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change; no hub card, hero, cache, precache, or sitemap edit (Story 264); no dev harness edit (Story 265); no daily mode, no timer; no second cut; no history rewrite, no force push, no force tag; no unrelated cleanup of carried non-blockers.

## Files touched

- New: `website/games/crease.html` ONLY.
- No other file is touched by this story. Rook reviews the built artifact for mechanic fidelity, never code style.

## Proof required in the dev record

PROOF: `dev/crease-proof.py` (Story 265) green on the merged tree with static, mirror, balance, and browser legs PASS (or an honest SKIP naming its bound under the Story 265 Plan B, never converted to PASS on a code assertion); pinned vectors for seeds 7, 42, 1371 exact through the page probe; real-browser full win at 1280x800 and by real keys at 375x667; lose paths at 320x568; zero page errors; zero post-load requests; zero horizontal overflow at 375x667 and 320x568; red anchor exits 2 naming exactly the missing-game findings. Rook design review APPROVED with zero blocking findings in real Chromium at 1280x800, 375x667, 320x568; Scout QA GO on the merged artifact. No claim of physical hardware verification anywhere.
