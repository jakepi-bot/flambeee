# Story 267: ONEWAY, the twentieth game (Session 102, P0)

**Status:** Ready for development (Session 102, 2026-12-28).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 1).
**Priority:** P0, user-visible.
**Assigned to:** **Riven** (frontend, single new file build).
**Files touched:** `website/games/oneway.html` ONLY (new). Riven never edits `dev/`, `docs/`, any other `website/` file, or `flambeee-team/` in this story.
**Depends on:** `flambeee-team/design-handoff.md` Session 102 section 1 (Rook, binding, subsections 1.0 through 1.12); `flambeee-team/session-plan.md` Session 102 (jakebot ruling A, quoted in decision 034, scope decision item 1); base `dfe84b9` (`Merge pull request #393 from jakepi-bot/session101-fix-livechannel-fulcrum-case`; origin/main). Story 268 (hub card and cache) ships in the same PR; Story 269 (proof harness) verifies this file. Release target: v0.79.0 (single cut) only if Game 20 lands as a working playable artifact and every gate passes; otherwise it holds for Session 103 (guardrail 1).

## Summary

ONEWAY is Game 20 (`website/games/oneway.html`, new, self-contained). The board is a fixed small graph of 9 junctions joined by 13 streets. Every street carries one arrow (its direction). Every junction shows a badge: the number of streets that must point out of it. The only move is to reverse one street's arrow. Reversing a street changes the outgoing count of exactly its two endpoints by one each (one loses an outgoing arrow, the other gains one), so every move transfers one unit of out-degree along one edge. Win when every junction's outgoing arrow count equals its badge; lose when the flip budget runs out. No timer, no account, zero dependencies, zero network after load, exactly one sanitized localStorage best-score key (`flambeee-oneway-best`), no inline handler attributes, 44 px hit targets on the short axis, zero horizontal overflow at 375x667 and 320x568, keyboard parity for every pointer verb, a deterministic seeded probe `window.__oneway` with pure `expert(seed)`, a commit guard on flip inputs, and exact copy with no em dashes and no AI tells.

## Scope / functional requirements

FR-1 (originality falsification test, binding, contract section 1.0). The mechanic claim is falsifiable and stated plainly so the dev wave and the design review can test it: the board is a fixed graph of 9 junctions and 13 streets; every street carries one arrow; every junction shows a badge, the number of arrows that must point out of it; the only move reverses one street's arrow, which transfers one unit of outgoing count from one endpoint to the other; the win is every junction's outgoing count equals its badge; the flips budget is the solver depth plus slack; no timer. What the player does that games 1-19 did not: reverses edge directions in a fixed graph to satisfy per-vertex out-degree counts. No shipped game has directed edges, an edge-reversal verb, or an out-degree target as the win condition. The 19-row falsification table in the contract (Wordfire, Minesweeper, Simon, 2048, Cinder, Afterglow, Echo Rounds, Typewreck, SALTLINE, Empty Hands, LIGHTFARE, TRACE, TINT, TRIVET, GAVEL, STOW, SLUICE, FULCRUM, CREASE) is the binding record; no row meets the reskin test (same input grammar producing the same state object under a new skin). Three shipped games ONEWAY is explicitly not a reskin of: **FULCRUM** (deduces a hidden unique order; ONEWAY satisfies visible counts, has a graph with edges and direction, and several arrow maps win the same deal), **SLUICE** (pours amounts between fixed jugs clamped by capacities on a path of four jugs; ONEWAY has no amounts, no capacities, and no jugs, and a flip moves one unit of out-degree between the two endpoints of one edge under the fixed total of 13), and **TRACE** (draws a stroke that becomes walls, then walks a maze; ONEWAY authors no stroke, the graph never changes shape, and the result is an orientation, not a navigable maze). Nearest ancestors, named honestly: graph orientation theory (Eulerian orientations and out-degree-constrained orientations); the research-grade browser visualizer "Graph Orientation Playground" (2026), a deduction worksheet for partial orientations; and grid arrow-rotation puzzles, where arrows rotate to point along a chain to an exit. ONEWAY differs from all ancestors in shipped form: the badges are dealt from a seeded hidden target orientation (FR-3), the player starts from a scrambled orientation and must reach any satisfying orientation in a solver-derived flip budget with undo for one step, scoring rewards matched junctions on a lose, and there is no timer and no worksheet mode. No ancestor ships a seeded deal, a pure `expert(seed)` probe, or a best-score key. Banned patterns not used: timed pressure of any kind, memory-phase recall, hidden-information tapping, sealed-bid numeric stepping, hold-and-release timing, pointer-lock aim and fire, stroke authoring, slide-all merging, visible-amount transfer planning, group-weighing queries, rotate-and-place on a fixed grid, strip folding. If a future reviewer collapses this mechanic into one shipped game's input grammar, state object, and win predicate, directive 6 fails retroactively and the correct response is to retire ONEWAY, not to reskin it. No such row exists in the table.

FR-2 (states, inputs, transitions, exact, contract section 1.5). States on one screen: `TITLE`, `RUN`, `END`. `RUN` substates: `BUILD` (choosing a street to flip, nothing committed), `LOCK` (the 120 ms commit guard after a committed flip). There is no pause state; tab hidden or window blur during RUN changes nothing, costs nothing, and replays nothing.

Objects: the fixed map of 9 junctions and 13 streets with an arrow on every street. The player sees, at all times in RUN: the arrow map, the badge line, per-junction count lines, `Flips left: N. Matched: M of 9.`, and the history. After a committed flip the status line names the transferred unit (FR-6) until the next input.

Inputs (pointer and keyboard parity, normative):

| Input | Pointer | Keyboard | Effect |
|---|---|---|---|
| Start / Again | Start / Again button | Space / Enter (non-repeat) while TITLE/END focused | TITLE to RUN (deal the boot seed); END to RUN (re-deal the boot seed identically). Boot, reload, and Again never change the seed mid-session |
| Flip street `i` (edges 0 to 12) | Tap the street line or its arrowhead | Keys `1` to `9`, `0`, `Q`, `W`, `E` select edges 0 to 12 in edge index order: `1`=edge0, `2`=edge1, `3`=edge2, `4`=edge3, `5`=edge4, `6`=edge5, `7`=edge6, `8`=edge7, `9`=edge8, `0`=edge9, `Q`=edge10, `W`=edge11, `E`=edge12. Letter case is ignored (`q` = `Q`) | Commits exactly one flip of that street. `e.repeat` ignored, so a held key commits once. Street keys outside RUN/BUILD are no-ops (E2) |
| Undo | Undo button | `U` | Single level only; restores the exact pre-flip snapshot including heads, counts, used, flips left, history, and matched count; never crosses END |

BUILD selection model: there is no arming step. In RUN/BUILD every street is flippable immediately: tapping a street (or its arrow) commits exactly one flip of that street. The status line in BUILD with no recent commit reads `Flips left: N. Matched: M of 9.` (N = budget remaining flips, M = current matched junctions). After a committed flip the status line names the transferred unit (FR-6) until the next input. No selection highlight exists to persist; the only transient highlight is the post-flip endpoint flash (visual, Palette owns it; the readable-state contract is the counts in words).

Transitions:

1. `TITLE` on Start: deal the boot seed, enter `RUN/BUILD` with the dealt start orientation, used 0, flips left = budget, history empty.
2. `RUN/BUILD` flip (legal street): commit per FR-3 (push one undo snapshot, append one history row, apply the flip rule, update counts), enter `RUN/LOCK` for `ANIM_MS` 120 ms, then return to `RUN/BUILD` (or END, below).
3. Win check, before budget check: if the flip makes every junction matched, transition to `END` win immediately, even on the budget-th flip (win on the budget-th flip is WIN, edge E6).
4. Budget check: else if used reaches budget with at least one junction unmatched, transition to `END` lose. There is no collapse end: the graph never shrinks, so a lose is always the budget branch.
5. `END` on Again: re-deal the boot seed identically, enter `RUN/BUILD`. Reload restarts at `TITLE` with a fresh boot seed; best persists (edge E9).

`e.repeat` is ignored for flip, undo, and start/again. Ctrl/Cmd/Alt never drive the game. Space/Enter on a focused button fires once only (no double fire through the button plus the handler). The commit guard ignores flip inputs for `ANIM_MS` 120 ms after a committed flip; undo stays live inside the guard window. Guard expiry returns to `BUILD` with no copy change. Rapid street taps inside the guard are ignored, not queued. No timer exists anywhere. `Date` is read once at boot for the seed and never during play.

Seed convention (binding): canonical mulberry32, every intermediate op wrapped to 32 bits (`website/games/stow.html` lines 195-203 are the reference text, copied verbatim). Boot seed: `?seed=N` harness path first (negative seeds legal, coerced with `| 0`), else `(Date.now() | 0)`. AGAIN re-deals the boot seed identically. No daily mode, no `Date` read after boot, no new randomness at start or restart.

FR-3 (formulas with units, exact, contract sections 1.1, 1.2, 1.3, 1.4). Board shape (frozen, not tuning): `NV` = 9 junctions numbered 0 to 8 in code, shown to the player as junctions 1 to 9. `E` = 13 streets. The street list is frozen structural data beside CONFIG, not a tuning table (FR-4). Streets are undirected pairs `(min, max)` with this exact edge index order everywhere (deal draws, BFS neighbours, probe moves, history):

| Edge | Endpoints (0-based) | Endpoints (player) |
|---|---|---|
| 0 | (0, 1) | 1-2 |
| 1 | (0, 3) | 1-4 |
| 2 | (0, 8) | 1-9 |
| 3 | (1, 2) | 2-3 |
| 4 | (1, 6) | 2-7 |
| 5 | (2, 3) | 3-4 |
| 6 | (2, 5) | 3-6 |
| 7 | (3, 4) | 4-5 |
| 8 | (4, 5) | 5-6 |
| 9 | (4, 7) | 5-8 |
| 10 | (5, 6) | 6-7 |
| 11 | (6, 7) | 7-8 |
| 12 | (7, 8) | 8-9 |

Degrees (street count per junction, 0-based): junction 0 degree 3, junction 1 degree 3, junction 2 degree 3, junction 3 degree 3, junction 4 degree 3, junction 5 degree 3, junction 6 degree 3, junction 7 degree 3, junction 8 degree 2. Sum of degrees = 26 = 2 * 13. The graph is connected, has no isolated junction, and has no parallel edge. Player-facing junction numbers are 1-based (code + 1).

Orientation (exact): an orientation assigns each street a head endpoint: the junction the arrow points out of. In code, an orientation is an array of 13 integers, `ori[i]` = head of edge `i` (one of its two endpoints). The arrow on street `(u, v)` points out of `u` when `ori[i] == u`, out of `v` when `ori[i] == v`. Head-out is the reading used for every count in this contract: counts count arrows leaving a junction, per the bet ("the number of streets that must point out of it"). Depth or tail notation is banned in code comments, probe output, and player copy; only head-out counts exist.

Counts and badges (exact): `out(v)` = number of streets `i` with `ori[i] == v` (integer arrows, 0..degree(v)). `badge(v)` = dealt required count for junction `v` (integer arrows, 0..degree(v)). Sum identity, load-bearing: `sum over v of out(v) = 13` and `sum over v of badge(v) = 13` in every deal and every legal state. Win predicate: `out(v) == badge(v)` for all 9 junctions. Nothing else wins. A junction with `out(v) == badge(v)` is matched; `matches` = number of matched junctions (integer junctions, 0..9 in RUN, 9 exactly on a win).

Flip rule (exact): a flip selects one street `i` with endpoints `(u, v)`. If `ori[i] == u` the flip sets `ori[i] = v`; else it sets `ori[i] = u`. Effect on counts: the old head loses one outgoing arrow, the new head gains one, and the counts of the other 7 junctions are unchanged. `sum(out)` stays 13. No street is ever added, removed, or re-pointed at a third junction. Flipping the same street twice in a row restores the prior orientation exactly (this is what UNDO also restores; UNDO is the snapshot rule in FR-5, see E5).

Worked flip examples (binding; the harness asserts these). Counts written as 9 integers for junctions 0 to 8. Heads written per edge index 0 to 12.

- *Example 1 (one flip transfers one unit):* orientation heads `[0, 0, 0, 1, 1, 2, 2, 3, 4, 4, 5, 6, 7]` gives counts `out = [3, 2, 2, 1, 2, 1, 1, 1, 0]` (sum 13). Flipping edge 2 `(0, 8)` moves the head from 0 to 8: counts become `[2, 2, 2, 1, 2, 1, 1, 1, 1]`. Only junctions 0 and 8 changed, each by one.
- *Example 2 (flip back restores):* flipping edge 2 again returns heads to `[0, 0, 0, 1, 1, 2, 2, 3, 4, 4, 5, 6, 7]` and counts to `[3, 2, 2, 1, 2, 1, 1, 1, 0]` exactly.
- *Example 3 (multiplicity, not uniqueness):* badges `[1, 1, 3, 1, 2, 2, 0, 1, 2]` (seed 7, FR-9) are satisfied by the dealt target orientation and may be satisfied by other orientations. The harness must never assert a unique winning orientation; it asserts the count predicate only.

Solvability (exact): every orientation is a state; flipping any street is always legal in RUN (no street is locked). The dealt start is a scrambled orientation (below) and the dealt badges come from a hidden target orientation reachable from the start by flipping exactly the scrambled streets back, so every deal is solvable by construction. Multiple satisfying orientations may exist; the expert finds the nearest one by BFS (below). Tie rule: BFS expands neighbours in edge index order 0 to 12 and the first satisfying state dequeued wins; among shortest paths the BFS order decides, never player input order. No floating point enters solver parity (all comparisons are integer heads, integer counts, and string keys).

Deal generation (exact, pure): pure function of `seed`. `rng = mulberry32(seed | 0)`.

1. `attempts = 0`. Loop:
2. `attempts += 1`.
3. Draw `K = 7 + floor(rng() * 5)` (7..11 streets to scramble, integer).
4. Draw the hidden target orientation: for edge index `i = 0..12` in order, draw `bit = floor(rng() * 2)`; `target[i] = EDGES[i][0]` if `bit == 0` else `EDGES[i][1]`.
5. Draw `K` distinct scramble streets by partial Fisher-Yates on `idx = [0, 1, ..., 12]`: for `j = 0..K-1`, draw `p = j + floor(rng() * (13 - j))`, swap `idx[j]` and `idx[p]`. The scramble set is `idx[0..K-1]` in drawn order.
6. Build the start orientation: for each edge `i`, if `i` is in the scramble set, `start[i]` is the endpoint opposite `target[i]`; else `start[i] = target[i]`.
7. `badges = outCounts(target)` (9 integers summing to 13).
8. Solve: run the expert BFS (below) from `start` to the badge predicate. `depth = |expert path|`.
9. If `depth >= 5`, accept. Else repeat from step 2 (the rng stream continues; there is no reseed). There is no attempts cap in the contract: measured over seeds 1..2000 the loop accepted on attempt 1 for 1888 seeds, attempt 2 for 107 seeds, attempt 3 for 5 seeds, max 3 attempts (FR-8). A deal needing more than 20 attempts in either implementation is a blocking mirror defect (E12), never a silent fallback seed.
10. `budget = depth + SLACK`, `SLACK = 2` flips. `deal(seed)` returns `{badges, start, target, scrambleEdges, K, attempts, expertMoves, depth, budget}`. `target` and `scrambleEdges` are internal and probe-only (the player never sees the hidden target orientation); `badges`, `start`, `expertMoves`, `depth`, and `budget` are the contract surface.

Structural notes: badges are always realisable (they come from a real orientation), so no badge sequence can be impossible; the depth floor 5 rejects only trivially-close scrambles. The start state therefore always has `L1 = sum |out(v) - badge(v)| >= 4` and even (each flip changes L1 by -2, 0, or +2; measured start L1 over seeds 1..2000 ranges 4..20, FR-8). No deal starts already won: `depth >= 5` implies `start` does not satisfy the badges.

Solver and budget (the expert): breadth-first search from the dealt start orientation over the flip graph (13 neighbours per state, one flip each) to the first state satisfying `out(v) == badge(v)` for all `v`. Neighbours expand in edge index order 0 to 12 everywhere (UI-independent; JS, mirror, and hints all agree). Visited is keyed by the canonical state string: heads joined by commas, e.g. `0,0,0,1,1,2,2,3,4,4,5,6,7`. First goal dequeued wins; the path is reconstructed from parents. The state space is 8192 orientations (2^13), so BFS runs in well under a millisecond and `expert(seed)` is pure with no DOM access, no storage access, and no mutation of live state. Tie-breaking is therefore deterministic and mirror-reproducible.

Budget: `budget(seed) = depth(seed) + SLACK` flips (units: flips), `SLACK` = 2 flips. Budget range over seeds 1..2000: 7 to 13 flips (measured depth distribution in FR-8: depth 5 on 173 seeds, 6 on 183, 7 on 518, 8 on 362, 9 on 311, 10 on 247, 11 on 206). The player sees the budget at run start as exactly `Flips left: N` and it decrements by 1 per committed flip, including flips that make no progress. No flip is refunded except through UNDO (FR-2). `expert(seed)` plays its solved path and never touches the slack.

Scoring (all scores are unitless points (pts) except `matches`, which is counted in junctions (0..9)):

- `used` = flips committed this run (integer flips, 0..budget).
- `matches` = number of junctions `v` (0..8) where `out(v) == badge(v)` at END (integer junctions, 0..9; equals 9 exactly on a win).
- Win score: `score = max(0, PTS_WIN_BASE - PTS_WIN_PER_FOLD * used)` pts. Defaults `PTS_WIN_BASE` 500 pts, `PTS_WIN_PER_FOLD` 20 pts per flip: expert scores 400 pts (depth 5), 360 pts (depth 8), 280 pts (depth 11). Range over seeds 1..2000: 280 to 400 pts (FR-8).
- Lose score: `score = max(0, floor(PTS_LOSE_MAX * matches / NV))` pts, `NV` = 9 junctions, `PTS_LOSE_MAX` = 200 pts. Lose with 8 matches scores `floor(200 * 8 / 9)` = 177 pts; 7 matches 155 pts; 6 matches 133 pts; 5 matches 111 pts; 4 matches 88 pts; 3 matches 66 pts; 2 matches 44 pts; 1 match 22 pts; 0 matches 0 pts. Max lose 177 pts < min expert win 280 pts and < any player win inside budget (worst in-budget win at budget 13 scores `max(0, 500 - 20 * 13)` = 240 pts).

Score is computed once at END from the final state only; the HUD shows flips left and matched count, never points. Best-score persistence per FR-6 storage rules.

Why this shape: the budget is earned, not guessed: the solver proves each seed solvable in `depth` flips, and `SLACK` 2 buys the player two mistakes beyond optimal play. Measured baselines (FR-8): the greedy one-ply competitor wins 20.15% of seeds and scores barely half the expert mean; winning requires planning transfers along edges under a fixed total, not fixing the first surplus junction seen (naive 5.80%) or greedily cutting distance.

FR-4 (tuning constants, binding table, contract section 1.7). Single file location for every constant: the `CONFIG` block at the top of the game script in `website/games/oneway.html`. `CONFIG_MIN` / `CONFIG_MAX` cover numeric keys only; `BEST_KEY` is excluded; `bounds()` exposes the same table. `NV` = 9 junctions, `E` = 13 streets, the edge list in FR-3, the deal draw order in FR-3, and the BFS neighbour order in FR-3 are frozen structural constants beside CONFIG, not keys.

| Name | Default | Min | Max | Unit | Location |
|---|---|---|---|---|---|
| `SLACK` | 2 | 1 | 3 | flips | `website/games/oneway.html` CONFIG |
| `PTS_WIN_BASE` | 500 | 300 | 800 | pts | `website/games/oneway.html` CONFIG |
| `PTS_WIN_PER_FOLD` | 20 | 10 | 40 | pts per flip | `website/games/oneway.html` CONFIG |
| `PTS_LOSE_MAX` | 200 | 100 | 250 | pts | `website/games/oneway.html` CONFIG |
| `ANIM_MS` | 120 | 80 | 250 | ms commit guard | `website/games/oneway.html` CONFIG |
| `BEST_KEY` | `flambeee-oneway-best` | exact string | exact string | storage key | `website/games/oneway.html` CONFIG |

Changing any default after the proof runs requires re-pinning FR-8, FR-9, and the Story 269 mirror/balance pins in the same PR; silent reuse of pinned vectors or balance figures is forbidden (Session 100 erratum precedent).

FR-5 (edge cases and failure modes, exact, contract section 1.8).

- **E1 (illegal flip):** there is no illegal-flip input in RUN/BUILD: every street key and every street tap is a legal flip, including flipping the same street twice in a row. A flip inside the commit guard is ignored (E7), never charged. No status error exists for a flip; no copy is needed and none is shown.
- **E2 (street key beyond RUN):** street keys (`1`..`9`, `0`, `Q`, `W`, `E`) and `U` outside RUN/BUILD are no-ops (TITLE ignores them; END ignores them). They spend nothing and show no error copy.
- **E3 (undo):** single-level only. Undo restores the exact pre-flip snapshot (heads, counts, used, flips left, history length, matched count). Spam toggles at most two states (flip street back and forth via UNDO alternating with re-flips; UNDO itself never pushes a new snapshot). Undo with no snapshot reads `Nothing to take back.` and changes nothing. Undo never crosses END (END has no undo binding) and never refunds a flip except by restoring the snapshot. Note: flipping the same street a second time is a normal charged flip, not an undo; it appends history and decrements flips left.
- **E4 (uninformative flip):** a flip that increases L1 distance to the badges is legal and charged (flips left decrements, history appended). No error copy. END lose scores by matched junctions (FR-3). The player can always spend budget badly.
- **E5 (matched junction broken):** flipping a street touching a matched junction breaks that match (and may create or break the other endpoint's match). This is legal, charged, and shown in the post-flip status line by the new counts. No warning copy exists; the counts themselves are the warning.
- **E6 (win on budget-th flip):** WIN (win checked before budget, FR-2). A win at `used = budget` scores `max(0, 500 - 20 * budget)` (240..360 pts by budget 13..7), still above max lose 177 pts.
- **E7 (double-fire):** collapses to one flip per gesture (`e.repeat` suppressed, 120 ms flip lock, focused-button single fire). Rapid street taps inside the guard are ignored, not queued.
- **E8 (storage):** denial/corruption sanitizes silently to no record (one key only, no error copy, no console error; FR-6).
- **E9 (reload):** reload mid-run restarts at TITLE with a fresh boot seed; partial progress lost by design; best persists if already written at a prior END; no run state persisted.
- **E10 (count integrity invariant):** in every state, `sum(out) = 13`, each `out(v)` is in [0, degree(v)], and each street head is one of its two endpoints. A state violating any of these is a blocking defect (the harness asserts the invariant after every flip on every tested seed; do not ship). Symmetric impossible-state guard to CREASE E10.
- **E11 (solver / mirror drift):** BFS neighbour-order, deal draw-order, or flip-model drift between JS and the Python mirror is FAIL tripwired by the pinned vectors (FR-9) and seeds 1..200 equality (Story 269).
- **E12 (mulberry32 slip / deal loop):** desynchronises every deal; guarded by seeds 1..200 equality and the three pinned vectors (full `badges`, `start`, `expertMoves`, `depth`, `budget`, `attempts` equality asserted, not score alone). A deal needing more than 20 attempts in either implementation is FAIL (measured max 3 over seeds 1..2000, FR-8).

Failure modes (what the player sees when things go wrong):

- *Budget exhausted short of the counts:* END lose copy (FR-6) shows the badge line, then the final counts line, then the matched count. No partial reveal earlier; badges and counts are shown from run start so a lose is legible as "you ran out of flips with these counts left to fix," never as hidden information.
- *Storage blocked:* identical play; END shows `No best score yet.` (or the in-memory best only if a prior END this page-load wrote one; in-memory fallback never fabricates a persisted record across loads).
- *Tab hidden mid-run:* no state change, no penalty, no input replay.

Storage (binding, contract section 1.6): one key only: `flambeee-oneway-best`, value `JSON.stringify(integer)`, accepted range finite integers in [0, 99999999], written at END only when the closing score strictly beats the stored best. Read/write wrapped in try/catch with an in-memory fallback; corrupt, fractional, negative, or oversized values sanitize to 0 and never display; denial is silent (no error copy, no console error). `hasBest()` is the single predicate for every best display; no display ever prints a fabricated 0. Fresh END copy is exactly `No best score yet.`; with a record, `Best score: N.` No plays counter, no second key. This follows `docs/play-counter-pattern.md` (single best-score key shape; the plays family is not used here).

FR-6 (exact copy and readable states, binding, contract section 1.10; plain punctuation, no em dashes). Every state the player must distinguish is readable without colour alone; each junction shows its current count against its badge in words, each street shows its arrow direction, and END repeats both count lines in words. Palette owns all visual direction and presentation; this contract decides that the distinction exists in text or position.

- TITLE: heading `ONEWAY`, tagline `Reverse one street at a time. Match every count.` How-to lines, exactly: `Each street points out of one junction.` / `Reverse a street to move its count to the other end.` / `Win when every count matches its badge. Lose when the flips run out.` Start button `Start`.
- RUN badge and count reading: badge line, visible for the whole run, exactly `Badges 1 to 9: 1 1 3 1 2 2 0 1 2.` (9 integers, dealt badges in player junction order 1 to 9, space separated). Each junction control reads in words its current count and badge, e.g. junction 3 reads `Junction 3: count 1 of badge 3.` (exact pattern `Junction K: count C of badge B.` with K 1-based, C current out count, B badge). Matched junctions read `Junction K: count C of badge B. Matched.` (suffix ` Matched.` present exactly when C == B).
- RUN status defaults: `Flips left: N. Matched: M of 9.` (N = budget remaining flips, M = current matched junctions).
- Post-flip status (exact): `Street 3-4 reversed. Junction 3 now 2, junction 4 now 1.` Pattern: `Street A-B reversed. Junction A now X, junction B now Y.` with A, B the street endpoints in player numbers (min first), X the new count at A, Y the new count at B. One new count may equal its badge; the line never claims a match beyond the counts shown.
- Street controls: each street carries its endpoint label as accessible name exactly `Street A-B` (A, B player numbers, min first, e.g. `Street 1-4` for edge 1). The direction is readable from the rendered arrow and from the two endpoint count lines; no street control name encodes direction (direction lives in the map and in `heads()`).
- UNDO button: `Undo`. Undo ok status exactly `Flip taken back.` Undo empty status exactly `Nothing to take back.`
- History rows: one per committed flip in commit order: `1. Street 3-4 reversed.` (1-based; endpoints player numbers min first). Visible in RUN and on END.
- END win: `Counts matched.` then `Badges 1 to 9: 1 1 3 1 2 2 0 1 2.` then `Your counts: 1 1 3 1 2 2 0 1 2.` then `Flips used: W of B.` Score line per storage rules above (`No best score yet.` / `Best score: N.`). Again button `Again`.
- END lose (budget out): `Out of flips.` then the badge line as above, then `Your counts: C1 C2 C3 C4 C5 C6 C7 C8 C9.` (final counts, player order), then `Matched junctions: M of 9.` then the score line. Again button `Again`. There is no other END branch.

Onboarding order (first 30 seconds, binding): TITLE how-to (3 lines above) then Start; first RUN screen shows the arrow map, the badge line, per-junction count lines, `Flips left` HUD, and `Matched: M of 9` with M from the dealt start. The first flip needs no tutorial overlay; the post-flip status line names the street and both new counts before the next input. Blocked inputs (E2) are silent no-ops, never a modal.

FR-7 (probe, binding, contract section 1.3). `window.__oneway`, version `1`, read-only except `expert`. Members:

| Member | Returns |
|---|---|
| `version` | the number 1 |
| `config()` | fresh copy of CONFIG (5 numeric keys + `BEST_KEY`) |
| `bounds()` | fresh `{min, max}` per numeric key |
| `state()` | `'TITLE'` / `'RUN'` / `'END'` |
| `badges()` | fresh copy of the 9 dealt badges, or `null` on TITLE before the first deal |
| `heads()` | fresh copy of the 13 current heads, or the dealt start on TITLE after boot deal is shown in preview, else `null` (see note below) |
| `counts()` | fresh copy of the 9 current `out` counts computed from heads, or `null` before the first deal |
| `used()` | integer flips committed |
| `flipsLeft()` | integer budget remaining |
| `history()` | fresh copy of committed edge indices in commit order |
| `best()` | sanitized stored best integer, 0 when no valid record |
| `expert(seed)` | pure; returns `{seed, badges, start, target, scrambleEdges, K, attempts, expertMoves, depth, budget, score, solved}`; no DOM access, no storage access, no mutation of live state |

`config()` and `bounds()` key sets must match the FR-4 table exactly. `expert(seed)` derives everything from the seed alone; it never reads the live run. Nothing in RUN renders probe-only data beyond the player-visible arrow map, counts, and badges, which are also on screen. Note on TITLE: the boot deal is computed at boot for the TITLE preview (badges and start heads shown as a static preview, not playable); `heads()` and `counts()` return that preview until Start commits the same deal into RUN. Before any deal exists (only if boot deal computation is deferred), both return `null`; the harness asserts the preview-present behaviour, not the null branch, on the shipped path.

FR-8 (balance rationale and simulation plan, binding for Story 269, contract section 1.11). Computed from FR-2 and FR-3 exactly. Seeds and run count: balance seeds 1..2000 (2,000 deals, one run each per policy, 8,000 policy runs total); mirror equality seeds 1..200; pinned vectors seeds 7, 42, 1371 (FR-9).

Policies (competing baselines, exact). All non-expert policies play the FR-3 deal for the seed, charge one flip per commit, stop at the deal budget, and score with FR-3 (win checked after each flip). Edge indices below are the FR-3 order.

- *expert:* BFS shortest path (FR-3). Wins 100% by construction inside `budget = depth + SLACK`.
- *random:* uniform over the 13 edge indices via `mulberry32((seed + 1000003) | 0)`, one draw per flip (`m = floor(rng() * 13)`), charged per commit until budget or win.
- *naive (overfull-junction fixer):* at each step, take the lowest-index junction `v` (0-based order) with `out(v) > badge(v)`; flip its lowest-index outgoing street (smallest edge index `i` with `ori[i] == v`); if no junction is overfull, flip edge 0. Charged per commit until budget or win. This is the player who only ever fixes the first surplus they see.
- *greedy (one-ply deficit minimizer):* at each step, among all 13 flips, prefer a flip that wins immediately (ties: lowest edge index); else prefer the flip minimising `L1 = sum |out(v) - badge(v)|` after the flip, preferring flips that strictly reduce L1 over flips that do not, ties by lowest edge index. Charged per commit until budget or win. This is the strongest non-expert competitor and the ordering gate uses it.

Measured results (computed for the contract from the mechanic exactly; recorded verbatim, never re-measured differently). Seeded balance over seeds 1..2000 with `SLACK` 2, depth floor 5, `K` 7..11:

| Policy | Win rate | Mean score (pts) | Median (pts) | Min | Max |
|---|---|---|---|---|---|
| expert | 1.0000 (2000/2000) | 339.8 | 340 | 280 | 400 |
| random | 0.0000 (0/2000) | 59.1 | 66 | 0 | 155 |
| naive overfull-fixer | 0.0580 (116/2000) | 99.8 | 88 | 0 | 400 |
| greedy one-ply | 0.2015 (403/2000) | 185.0 | 155 | 66 | 400 |

Expert depth over seeds 1..2000: depth 5 on 173 seeds, 6 on 183, 7 on 518, 8 on 362, 9 on 311, 10 on 247, 11 on 206; budgets 7/8/9/10/11/12/13 respectively. Distinct badge vectors over seeds 1..2000: 1642. Deal attempts: 1 on 1888 seeds, 2 on 107, 3 on 5 (max 3). Start L1 distance to badges: min 4, distribution 4:16, 6:143, 8:458, 10:641, 12:482, 14:183, 16:59, 18:14, 20:4 (even integers, as FR-3 requires).

Pass thresholds (Story 269 balance leg; any miss is FAIL 1, never a silent re-pin):

- Expert win rate equals 1.0000 over seeds 1..2000; every seed depth in [5, 11] and budget in [7, 13] asserted 2000/2000; expert mean >= 300 pts (measured 339.8), median >= 300 (measured 340), min >= 260 (measured 280).
- Random win rate = 0.0000 over seeds 1..2000 (measured 0; any random win is a deal defect signal and fails the leg) and random mean <= 90 pts (measured 59.1); naive win rate <= 0.12 (measured 0.0580) and naive mean <= 150 pts (measured 99.8); greedy win rate <= 0.30 (measured 0.2015) and greedy mean <= 250 pts (measured 185.0).
- Ordering: expert mean > greedy mean > naive mean > random mean (339.8 > 185.0 > 99.8 > 59.1).
- Pinned vectors (FR-9) reproduce field for field; seeds 1..200 mirror equality (`badges`, `start`, `expertMoves`, `depth`, `budget`, `attempts`, `score`) holds 200/200.

Why these thresholds: the expert never loses (budget proves it), and no cheap policy comes close (best competitor wins 20.15% of seeds and scores barely half the expert mean). The gap proves the orientation grammar is load-bearing: winning requires planning transfers along edges under a fixed total, not fixing the first surplus junction seen (naive 5.80%) or greedily cutting distance (greedy 20.15%). `SLACK` 2 buys two mistakes beyond optimal play; thresholds leave headroom for re-measurement noise while still failing a broken deal or solver.

FR-9 (pinned seed vectors, binding, contract section 1.9). Deal via FR-3 (draws `K`, then 13 target bits, then `K` Fisher-Yates swaps). Badges written for junctions 0 to 8 (player 1 to 9). Heads written per edge index 0 to 12 (0-based junction ids). Each expert move is an edge index (flip that street). Counts written for junctions 0 to 8 after each flip. The harness asserts every field, not score alone. Score check: `max(0, 500 - 20 * depth)` gives 360 (depth 7), 340 (depth 8), and 280 (depth 11).

Canonical mulberry32 check (assert in harness static leg): `mulberry32(7)` first three draws are `0.011704753153026104`, `0.06195825757458806`, `0.97690763277933` (seed coerced `| 0`).

Edge list reminder (index: endpoints): 0:(0,1), 1:(0,3), 2:(0,8), 3:(1,2), 4:(1,6), 5:(2,3), 6:(2,5), 7:(3,4), 8:(4,5), 9:(4,7), 10:(5,6), 11:(6,7), 12:(7,8).

- **`expert(7)`**: attempts 1, K 7, scrambleEdges (drawn order) `[2, 5, 1, 8, 6, 12, 7]`; badges `[1, 1, 3, 1, 2, 2, 0, 1, 2]`; start heads `[0, 0, 0, 2, 1, 3, 5, 3, 4, 4, 5, 7, 7]`; target heads `[0, 3, 8, 2, 1, 2, 2, 4, 5, 4, 5, 7, 8]`; expertMoves `[1, 2, 5, 6, 7, 8, 12]`; depth 7, budget 9, score 360, solved true.
  Worked sequence from start counts `[3, 1, 1, 2, 2, 2, 0, 2, 0]`:
  - flip edge 1 (0,3): counts `[2, 1, 1, 3, 2, 2, 0, 2, 0]`
  - flip edge 2 (0,8): counts `[1, 1, 1, 3, 2, 2, 0, 2, 1]`
  - flip edge 5 (2,3): counts `[1, 1, 2, 2, 2, 2, 0, 2, 1]`
  - flip edge 6 (2,5): counts `[1, 1, 3, 2, 2, 1, 0, 2, 1]`
  - flip edge 7 (3,4): counts `[1, 1, 3, 1, 3, 1, 0, 2, 1]`
  - flip edge 8 (4,5): counts `[1, 1, 3, 1, 2, 2, 0, 2, 1]`
  - flip edge 12 (7,8): counts `[1, 1, 3, 1, 2, 2, 0, 1, 2]` = badges (WIN)
- **`expert(42)`**: attempts 1, K 10, scrambleEdges (drawn order) `[2, 7, 9, 0, 4, 8, 11, 1, 10, 3]`; badges `[1, 1, 1, 1, 3, 1, 2, 2, 1]`; start heads `[1, 0, 0, 2, 1, 2, 5, 3, 5, 7, 5, 6, 7]`; target heads `[0, 3, 8, 1, 6, 2, 5, 4, 4, 4, 6, 7, 7]`; expertMoves `[2, 4, 5, 7, 8, 9, 10, 11]`; depth 8, budget 10, score 340, solved true.
  Worked sequence from start counts `[2, 2, 2, 1, 0, 3, 1, 2, 0]`:
  - flip edge 2 (0,8): counts `[1, 2, 2, 1, 0, 3, 1, 2, 1]`
  - flip edge 4 (1,6): counts `[1, 1, 2, 1, 0, 3, 2, 2, 1]`
  - flip edge 5 (2,3): counts `[1, 1, 1, 2, 0, 3, 2, 2, 1]`
  - flip edge 7 (3,4): counts `[1, 1, 1, 1, 1, 3, 2, 2, 1]`
  - flip edge 8 (4,5): counts `[1, 1, 1, 1, 2, 2, 2, 2, 1]`
  - flip edge 9 (4,7): counts `[1, 1, 1, 1, 3, 2, 2, 1, 1]`
  - flip edge 10 (5,6): counts `[1, 1, 1, 1, 3, 1, 3, 1, 1]`
  - flip edge 11 (6,7): counts `[1, 1, 1, 1, 3, 1, 2, 2, 1]` = badges (WIN)
- **`expert(1371)`**: attempts 1, K 11, scrambleEdges (drawn order) `[12, 5, 7, 8, 6, 4, 0, 11, 9, 3, 1]`; badges `[1, 2, 2, 0, 2, 1, 3, 1, 1]`; start heads `[0, 3, 8, 2, 1, 3, 5, 3, 4, 7, 6, 7, 8]`; target heads `[1, 0, 8, 1, 6, 2, 2, 4, 5, 4, 6, 6, 7]`; expertMoves `[0, 1, 3, 4, 5, 6, 7, 8, 9, 11, 12]`; depth 11, budget 13, score 280, solved true.
  Worked sequence from start counts `[1, 1, 1, 3, 1, 1, 1, 2, 2]`:
  - flip edge 0 (0,1): counts `[0, 2, 1, 3, 1, 1, 1, 2, 2]`
  - flip edge 1 (0,3): counts `[1, 2, 1, 2, 1, 1, 1, 2, 2]`
  - flip edge 3 (1,2): counts `[1, 3, 0, 2, 1, 1, 1, 2, 2]`
  - flip edge 4 (1,6): counts `[1, 2, 0, 2, 1, 1, 2, 2, 2]`
  - flip edge 5 (2,3): counts `[1, 2, 1, 1, 1, 1, 2, 2, 2]`
  - flip edge 6 (2,5): counts `[1, 2, 2, 1, 1, 0, 2, 2, 2]`
  - flip edge 7 (3,4): counts `[1, 2, 2, 0, 2, 0, 2, 2, 2]`
  - flip edge 8 (4,5): counts `[1, 2, 2, 0, 1, 1, 2, 2, 2]`
  - flip edge 9 (4,7): counts `[1, 2, 2, 0, 2, 1, 2, 1, 2]`
  - flip edge 11 (6,7): counts `[1, 2, 2, 0, 2, 1, 3, 0, 2]`
  - flip edge 12 (7,8): counts `[1, 2, 2, 0, 2, 1, 3, 1, 1]` = badges (WIN)

Consistency rule for Story 269: these vectors are reproduced by replaying `expertMoves` under the FR-3 flip rule from `start` to a count-satisfying orientation, and by re-running the FR-3 deal from the same seed to the same `badges`, `start`, and `attempts`. Any vector that cannot be replayed both ways is a contract defect: fix the contract before building, never patch the vector to fit broken code. The harness must not assert that `expertMoves` equals `scrambleEdges` (seed 42 expert path differs from its scramble); it asserts the count predicate and the pinned `expertMoves` exactly.

## BDD scenarios

**Scenario 1: First flip transfers one unit and names both endpoints.** Given TITLE at 375x667, when the player taps Start on seed 7, then the player sees the arrow map, the badge line `Badges 1 to 9: 1 1 3 1 2 2 0 1 2.`, per-junction count lines, `Flips left: 9. Matched: 4 of 9.`, and history empty. When the player flips street 1-4 (edge 1, key 2), then the status reads `Street 1-4 reversed. Junction 1 now 2, junction 4 now 3.`, flips left drops by 1, and history row 1 reads `1. Street 1-4 reversed.`

**Scenario 2: Street keys outside RUN spend nothing.** Given TITLE or END, when the player presses a street key (1 to 9, 0, Q, W, E) or U, then nothing changes, nothing is spent, and no error copy appears (E2).

**Scenario 3: Win by matching every count.** Given seed 7, when the player flips edges 1, 2, 5, 6, 7, 8, 12 in order (keys 2, 3, 6, 7, 8, 9, E), then END win reads `Counts matched.`, the badge line and `Your counts:` line both read `1 1 3 1 2 2 0 1 2`, flips used reads `7 of 9.`, and the score line shows the stored best or `No best score yet.` (FR-9 vector).

**Scenario 4: Lose when the budget runs out.** Given the budget exhausted with counts short, when END lose shows, then it reads `Out of flips.`, the badge line, a `Your counts:` line with the final counts, `Matched junctions: M of 9.`, and Again re-deals the same seed.

**Scenario 5: Undo restores exactly once.** Given one committed flip, when the player presses Undo, then heads, counts, flips left, matched count, and history return to the pre-flip state and the status reads `Flip taken back.`; pressing Undo again reads `Nothing to take back.` and changes nothing. Undo never crosses END.

**Scenario 6: Double-fire collapses to one flip.** Given RUN/BUILD, when two taps land inside one `ANIM_MS` 120 ms window, then exactly one flip executes (one budget spend, one history row), and the second tap is ignored, not queued (E7). Given a focused START or AGAIN button, when Space/Enter is pressed once, then exactly one transition fires; held-key auto-repeat counts once because `e.repeat` is ignored.

**Scenario 7: No timer.** Given RUN idle for 60 seconds with no input, when the player returns, then flips left, matched count, heads, counts, and history are byte-identical to the idle moment. Nothing expires. Tab hidden or window blur during RUN likewise changes nothing.

**Scenario 8: Touch and keyboard parity.** Given keyboard-only play (no pointer), when the player flips streets with keys 1 to 9, 0, Q, W, E and undoes with U, then every state matches the pointer path exactly (parity).

**Scenario 9: Best score is honest under denial and corruption.** Given no stored record, when a run ends, then the best line is `No best score yet.` before any record and `Best score: N.` only after a real stored score; blocked storage still completes the full run with zero console errors; corrupt values sanitize to no-record display and never display a fabricated 0.

**Scenario 10: Probe determinism.** Given `window.__oneway` version 1, when `expert(7)`, `expert(42)`, and `expert(1371)` are called, then every field matches FR-9 exactly, including `scrambleEdges` and `expertMoves`, and calling `expert` mutates no live state, reads no DOM, and touches no storage.

## Acceptance criteria

- **AC-1.** File `website/games/oneway.html` exists as one new self-contained file: zero dependencies, zero network after load, no account, no inline handler attributes, exactly one CONFIG block with the 6 keys of FR-4 and matching `CONFIG_MIN`/`CONFIG_MAX` for the 5 numeric keys, canonical mulberry32 text from `website/games/stow.html` lines 195-203 present, storage key `flambeee-oneway-best` the only localStorage key, frozen structural constants (`NV` 9, `E` 13, edge list and order of FR-3, deal draw order, BFS neighbour order) beside CONFIG, zero em dash characters in shipped copy.
- **AC-2.** States, inputs, and transitions are exactly FR-2, including the exact status strings `Flip taken back.` and `Nothing to take back.`, the 120 ms `ANIM_MS` commit guard on flip inputs only (undo stays live), `e.repeat` suppression, and win-before-budget ordering (win on the budget-th flip is WIN, E6).
- **AC-3.** Deal, solver, and scoring follow FR-3 exactly: draw `K`, then 13 target bits, then `K` Fisher-Yates swaps in edge index order, rejection on BFS depth < 5 with a continued rng stream, BFS edge order 0 to 12 with comma-joined heads keys, budget `depth + SLACK` (2) giving 7 to 13, win `max(0, 500 - 20 * used)` pts, lose `max(0, floor(200 * matches / 9))` pts.
- **AC-4.** Every exact copy string of FR-6 appears byte-for-byte, including document title `ONEWAY - Flambeee`, tagline `Reverse one street at a time. Match every count.`, the three how-to lines, the badge line, per-junction count lines with the ` Matched.` suffix, HUD counters, post-flip status, history row shape, street accessible names `Street A-B`, END win/lose lines, score and best lines, and `Start` / `Again` / `Undo` buttons.
- **AC-5.** Probe `window.__oneway` version 1 exposes exactly the 12 members of FR-7; `expert(seed)` is pure and returns `{seed, badges, start, target, scrambleEdges, K, attempts, expertMoves, depth, budget, score, solved}` with `solved` true for every deal.
- **AC-6.** Pinned vectors match FR-9 field by field: seed 7 depth 7, budget 9, score 360; seed 42 depth 8, budget 10, score 340; seed 1371 depth 11, budget 13, score 280; both scramble and expert sequences replay to the worked counts flip for flip, and the harness never asserts a unique winning orientation.
- **AC-7.** Touch and layout: 44 px hit targets on the short axis for every street control at 375x667 and 320x568, zero horizontal overflow at both viewports in TITLE, RUN/BUILD, RUN with history, and END, real taps and keys drive the full win/lose paths.
- **AC-8.** Originality: the 19-row falsification table passes; ONEWAY is not a reskin of FULCRUM, SLUICE, or TRACE (named in FR-1); no banned pattern is used; no FPS or controller work exists in the file.

## Design acceptance criteria (Rook, observable BDD, contract section 1.12, kept separate)

These are Rook's design acceptance criteria from contract section 1.12, transcribed verbatim. They are distinct from the functional criteria above. Rook reviews the build against these; Scout turns them into test cases. On conflict, this block wins for mechanic fidelity.

```text
Given the TITLE screen, when I read it, then the heading reads ONEWAY,
the tagline reads "Reverse one street at a time. Match every count.",
the three how-to lines match section 1.10 exactly, and Start is the
only action.

Given a RUN screen for seed 7 (harness ?seed=7), when I look at the
junctions, then the badge line reads "Badges 1 to 9: 1 1 3 1 2 2 0 1 2.",
junction 1 reads count 3 of badge 1, junction 3 reads count 1 of badge
3, and the HUD reads "Flips left: 9. Matched: 4 of 9." (junctions 2, 5, 6
and 7 start matched).

Given RUN, when I flip street 1-4 (edge 1, key 2), then the status
reads "Street 1-4 reversed. Junction 1 now 2, junction 4 now 3.",
flips left drops by 1, and history row 1 reads "1. Street 1-4 reversed."

Given seed 7 RUN, when I flip edges 1, 2, 5, 6, 7, 8, 12 in order
(keys 2, 3, 6, 7, 8, 9, E), then END win reads "Counts matched.",
the badge line and "Your counts:" line both read 1 1 3 1 2 2 0 1 2, flips
used reads "7 of 9.", and the score line shows the stored best or
"No best score yet." (section 1.9 vector).

Given the budget exhausted with counts short, when END lose shows,
then it reads "Out of flips.", the badge line, a "Your counts:" line
with my final counts, "Matched junctions: M of 9.", and Again
re-deals the same seed.

Given RUN after one committed flip, when I press Undo, then heads,
counts, flips left, matched count, and history return to the pre-flip
state and status reads "Flip taken back."; pressing Undo again reads
"Nothing to take back."

Given keyboard-only play (no pointer), when I flip streets with keys
1 to 9, 0, Q, W, E and undo with U, then every state matches the
pointer path exactly (parity).

Given any RUN state, when I read any junction line, then it reads
"Junction K: count C of badge B." with the suffix " Matched." present
exactly when C equals B, and the nine counts sum to 13.
```

## Plan B (binding, contract section 1.8, cut order)

Cut in this order, re-measuring balance and re-pinning sections 1.4, 1.8, 1.9, and Story 269 sections 3.2 in the same PR on every step, never silently reusing pins:

1. **UNDO drops entirely** (button, key, snapshot state excluded; status copy removed). Pinned vectors unchanged because the expert never undoes.
2. **Lose partial credit flattens** (`PTS_LOSE_MAX` effect drops to 0; every lose scores 0 pts). Win scores and vectors unchanged; thresholds re-measured. Only fires if the lose formula rounds or displays wrong.
3. **`SLACK` drops 2 to 1** (budget depth+1 flips; re-pin). Only if play testing shows budgets trivially loose.

Never cut: the edge-reversal flip grammar on the fixed 9-junction, 13-street graph; the head-out count reading; the seeded deal with depth floor 5; the solver-derived budget; the pure deterministic deal; the pure `expert(seed)` probe; the count-match win predicate; the commit guard; `e.repeat` suppression; the single sanitized best key with `hasBest()` copy; 44 px letter-identical street targets; or zero overflow at 375x667 and 320x568. If `expert(seed)` cannot be built pure and mirror-exact, the story does not ship; a live-only score is not a Plan B. Onboarding copy (FR-6) is never cut to save space; shorten how-to lines only by dropping the third line, never by shrinking targets or removing the badge and count display.

## Dependencies and collision notes

- Story 267 (Riven) touches ONLY `website/games/oneway.html` (new). Riven never edits `dev/`, `docs/`, any other `website/` file (including `website/index.html`, `website/sw.js`, `website/sitemap.xml`; those are Story 268), or `flambeee-team/`.
- Story 268 (Riven, same PR) owns the hub card, capture, hero, cache 59 to 60, precache, and sitemap. Story 269 (Kai) verifies this file and never edits it to make a leg pass; Riven never edits a harness to make the game pass.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing; flag discrepancies to Rook before the PR opens.
- Palette owns all visual direction and presentation; this story owns behavior, readable states, and the exact numbers and strings above.

## Out of scope (explicit)

OUT OF SCOPE: no changes to the other 19 games or the 6 apps; no FPS work, no controller or gamepad work of any kind; no seventh app, no Flambeee Apps work, no native work, no `src/` work, no cron or config change; no distribution action (memo stays parked, 0 actions); no traffic numbers before 2026-12-31 (measurement window runs to 2026-12-31); no hardware claim anywhere (physical gamepad gate stays OPEN-BLOCKED-ON-HARDWARE; allowed hardware wording only, verbatim: `Controller support is new and unverified on physical hardware.`; ONEWAY ships touch and keyboard copy only); no `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change; no hub card, hero, cache, precache, or sitemap edit (Story 268); no dev harness edit (Story 269); no daily mode, no timer; no second cut; no history rewrite, no force push, no force tag; no unrelated cleanup of carried non-blockers.

## Files touched

- New: `website/games/oneway.html` ONLY.
- No other file is touched by this story. Rook reviews the built artifact for mechanic fidelity, never code style.

## Erratum (Session 102 release wave, 2026-12-28)

Rook's `design-review.md` (2026-12-28 02:30 CST) adjudicated the section 1.12 scenario 2 seed-7 HUD line as a contract transcription error: the binding section 1.1 count definition and the section 1.9 pinned vector give start counts `[3,1,1,2,2,2,0,2,0]` against badges `[1,1,3,1,2,2,0,1,2]`, so junctions 2, 5, 6 and 7 start matched and the correct HUD is `Flips left: 9. Matched: 4 of 9.` The shipped page computes the count from the counts and shows 4 of 9. Scenario 1 and the design acceptance criteria block above are corrected to `Matched: 4 of 9.` and `(junctions 2, 5, 6 and 7 start matched)`; no vector was re-pinned and no game code changed.

## Proof required in the dev record

PROOF: `dev/oneway-proof.py` (Story 269) green on the merged tree with static, mirror, balance, and browser legs PASS (or an honest SKIP naming its bound under the Story 269 Plan B, never converted to PASS on a code assertion); pinned vectors for seeds 7, 42, 1371 exact through the page probe; real-browser full win at 1280x800 and by real keys at 375x667; lose path at 320x568; zero page errors; zero post-load requests; zero horizontal overflow at 375x667 and 320x568; red anchor exits 2 naming exactly the missing-game findings. Rook design review APPROVED with zero blocking findings in real Chromium at 1280x800, 375x667, 320x568; Scout QA GO on the merged artifact. No claim of physical hardware verification anywhere.
