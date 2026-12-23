# Story 259: FULCRUM, the eighteenth game (Session 100, P0)

**Status:** Ready for development (Session 100, 2026-12-23).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 1).
**Priority:** P0, user-visible.
**Assigned to:** **Riven** (frontend, single new file build).
**Files touched:** `website/games/fulcrum.html` ONLY (new). Riven never edits `dev/`, `docs/`, any other `website/` file, or `flambeee-team/` in this story.
**Depends on:** `flambeee-team/design-handoff.md` Session 100 section 1 (Rook, binding, subsections 1.0 through 1.12); `flambeee-team/session-plan.md` Session 100 (jakebot ruling A, scope decision item 1); base `11ac4bc` (`release(session99): v0.76.0 SLUICE, the seventeenth game`; origin/main). Story 260 (hub card and cache) ships in the same PR; Story 261 (proof harness) verifies this file. Release target: v0.77.0 (single cut) only if Game 18 lands as a working playable artifact and every gate passes; otherwise it holds for Session 101 (guardrail 5).

## Summary

FULCRUM is Game 18 (`website/games/fulcrum.html`, new, self-contained). Five stones labelled A, B, C, D, E carry hidden weights dealt as a permutation of 1, 2, 3, 4, 5. The player's only verb is to choose an experiment: put any two disjoint non-empty groups of stones on the left and right pans of a balance and commit one weighing; the scale answers lighter, balanced, or heavier. The board is the set of total weight orders still consistent with every answer so far (120 orders at run start). Win when exactly one order remains inside a solver-derived budget; lose when the budget runs out with more than one order still possible. No timer, no account, zero dependencies, zero network after load, exactly one sanitized localStorage best-score key (`flambeee-fulcrum-best`), no inline handler attributes, 44 px hit targets on the short axis, zero horizontal overflow at 375x667 and 320x568, keyboard parity for every pointer verb, a deterministic seeded probe `window.__fulcrum` with pure `expert(seed)`, a commit guard on weigh inputs, and exact copy with no em dashes and no AI tells.

**Erratum 2026-12-23 (Rook AMENDMENT section 9, binding):** the FR-8 seeded measured figures and FR-9 pinned vectors below are the corrected section 9.2 and 9.3 values. The originally printed transcription was unreachable under the FR-3 deal rule; the shipped page, the Python mirror and the harness all reproduce the corrected values. Algorithms, tuning constants and thresholds are unchanged.

## Scope / functional requirements

FR-1 (originality falsification test, binding, contract section 1.0). The mechanic claim is falsifiable and stated plainly so the dev wave and the design review can test it: the player's only verb is to choose an experiment (any two disjoint groups of the five dealt weights, 90 canonical weighings), receives a real third outcome (balanced) that no higher/lower query in the roster has, and wins on certainty (the uncertainty set collapsing to one order) rather than on reaching a position, clearing a board, surviving a clock, or matching a target. No shipped game uses a group-weighing input grammar or an uncertainty-set win condition. The 17-row falsification table in the contract (Wordfire, Minesweeper, Simon, 2048, Cinder, Afterglow, Echo Rounds, Typewreck, SALTLINE, Empty Hands, LIGHTFARE, TRACE, TINT, TRIVET, GAVEL, STOW, SLUICE) is the binding record; no row meets the reskin test (same input grammar producing the same state object under a new skin). Three shipped games FULCRUM is explicitly not a reskin of: **GAVEL** (numeric bending against rivals, not comparison queries; no stepper, no bid, no rival bank, the player never names a number), **SLUICE** (pour transfers over known amounts, not hidden-order deduction; weights never shown until END, nothing moves), and **Minesweeper** (reveals fixed cells, not chosen experiments; information exists only in the comparison the player composes). Nearest ancestors, named honestly: classic balance-scale puzzles (counterfeit coin, 12-coin weighings) and comparison-sorting exercises. Distinct shipped form: no counterfeit or odd coin, all weights distinct, arbitrary disjoint groups may be weighed (not one coin per pan, not equal-count pans), the win is the complete order of all five objects, the budget comes from an exact greedy minimax decision tree over the 120 candidate orders on the seeded board, and there is no timer. Banned patterns not used: timed pressure of any kind, memory-phase recall, hidden-information cell tapping, sealed-bid numeric stepping, hold-and-release timing, pointer-lock aim and fire, stroke authoring, slide-all merging, visible-amount transfer planning. If a future reviewer shows the input grammar, state object, and win predicate all pre-exist in one shipped game, directive 6 fails retroactively and the correct response is to retire FULCRUM, not to reskin it.

FR-2 (states, inputs, transitions, exact, contract section 1.1). States on one screen: `TITLE`, `RUN`, `END`. `RUN` substates: `BUILD` (composing a weighing, nothing committed), `LOCK` (the 120 ms commit guard after a committed weighing). There is no pause state; tab hidden or window blur during RUN changes nothing, costs nothing, and replays nothing.

Objects: five stones labelled `A`, `B`, `C`, `D`, `E` left to right across the pans area. Labels are fixed to slots for the whole run; the hidden weights are dealt to slots. The player never sees weights or the candidate list. The player sees, at all times in RUN: the two pans with their current groups, the stones not on either pan, the outcome history (each committed weighing with its answer), the weighings left, the candidate count line (`Candidates: N of 120`), and the status line.

Inputs (pointer and keyboard parity, normative):

| Input | Pointer | Keyboard | Effect |
|---|---|---|---|
| Start / Again | START / AGAIN button | Space / Enter (non-repeat) | TITLE to RUN (fresh deal of the boot seed); END to RUN (re-deal the boot seed identically). Boot, reload, and Again never change the seed mid-session |
| Put focused stone on left pan | Tap LEFT after selecting a stone, or tap the left pan zone | `Q` | Focused stone moves to the left pan group |
| Put focused stone on right pan | Tap RIGHT after selecting a stone, or tap the right pan zone | `W` | Focused stone moves to the right pan group |
| Toggle stone by number | Tap the stone (bench to armed pan; panned to bench) | `1` to `5` for stones A to E | Bench stone enters the armed pan; panned stone returns to the bench. Armed pan is left by default; `Q`/`W` re-arms it |
| Remove stone | Tap the stone in the pan | `1` to `5` (same toggle) | Stone returns to the bench; the other pan is untouched |
| Commit weighing | WEIGH button | `Enter` (non-repeat) in RUN | Legal only with both pans non-empty; spends one budget unit, appends one history row, filters candidates, checks win then budget |
| Clear pans | CLEAR button | `Backspace` | Both pans return to the bench; no budget spent; history untouched |
| Undo | UNDO button | `U` | Restores the exact pre-weighing snapshot (groups, history, candidates, budget) for one step only (E5) |

Keyboard model, exact: stones are selected in bench order with `Tab` / `Shift+Tab` moving focus; `Q` puts the focused stone on the left pan, `W` puts it on the right pan; `1` to `5` toggle stones A to E between bench and the armed pan. The armed pan is shown in the status line and by pan marking (readable state, FR-6). Stone letters A to E are names, never game keys. Every pointer action has a keyboard equivalent with identical state effect; no keyboard-only state exists.

Transitions:

1. `TITLE` on START (Space/Enter or tap): deal `weights0` from the boot seed, compute `budget`, enter `RUN/BUILD` with candidates 120, history empty, both pans empty, weighings used 0.
2. `RUN/BUILD` on WEIGH with either pan empty: **no transition, no budget spent**, status exactly `Put stones on both pans first.` (edge E2).
3. `RUN/BUILD` on WEIGH with both pans non-empty: compute the outcome from the hidden weights, append `leftSum - rightSum` sign row, filter the candidate set, decrement `weighLeft`, increment `used`, enter `RUN/LOCK` for `ANIM_MS` 120 ms, then return to `RUN/BUILD` with both pans cleared to the bench (groups never carry over a commit).
4. Win check, before budget check: if the filtered candidate count is 1, transition to `END` with outcome win immediately (even on the last budget unit; win on the budget-th weighing is WIN, edge E6). The full winning order is revealed on END.
5. Budget check: else if `weighLeft` reaches 0, transition to `END` with outcome lose. All weights and the true order are revealed on END.
6. `RUN/BUILD` on CLEAR: pans empty, status `Pans cleared.`; no counters change. On UNDO with a snapshot: restore it, status `Weighing taken back.`; with no snapshot: status exactly `Nothing to take back.` and no state change.
7. `END` on AGAIN: re-deal the boot seed identically, enter `RUN/BUILD`. Reload restarts at `TITLE` with a fresh boot seed; best persists (edge E9).

`e.repeat` ignored for weigh, toggle, clear, undo, and start/again. Ctrl/Cmd/Alt never drive the game. Space/Enter on a focused button fires once only (no double fire through the button plus the handler). The commit guard ignores weigh inputs for `ANIM_MS` 120 ms after a committed weighing; placement, clear, and undo stay live inside the guard window. A second WEIGH tap inside the guard is fully ignored (no second budget spend, no second history row). No timer exists anywhere. `Date` is read once at boot for the seed and never during play.

Seed convention (binding): canonical mulberry32, every intermediate op wrapped to 32 bits (`website/games/stow.html` lines 195-203 are the reference text, copied verbatim). Boot seed: `?seed=N` harness path first (negative seeds legal, coerced with `| 0`), else `(Date.now() | 0)`. AGAIN re-deals the boot seed identically. No daily mode, no `Date` read after boot, no new randomness at start or restart.

FR-3 (formulas with units, exact, contract section 1.2). Board shape (frozen, not tuning): `N` = 5 stones. Hidden weights are a permutation of the values 1, 2, 3, 4, 5 (units, `WT` 1 unit each). Every weight is distinct by construction; balanced outcomes are reachable because distinct small integers admit equal disjoint subset sums (for example 1+4 = 2+3). Candidate orders at run start: 5! = 120.

Deal generation (pure function of `seed`): `rng = mulberry32(seed | 0)`. Fisher-Yates shuffle of `[1, 2, 3, 4, 5]` from the last index down: for `i` = 4, 3, 2, 1, draw `j = min(i, floor(rng() * (i + 1)))`, swap positions `i` and `j`. The result is `weights0[0..4]` in stone order A to E. Every deal is accepted; there is no rejection loop, no attempts cap, and no fallback seed, because every permutation is solvable inside its budget by construction (the solver terminates for all 120 permutations, proven exhaustively in FR-8). The deal is fully determined by the seed and the shuffle order; the Python mirror must reproduce it bit-exactly (Story 261).

Weighing rule: a weighing is a pair of disjoint non-empty groups (`L`, `R`), each a non-empty subset of the five stones, `L` intersect `R` empty. Stones on neither pan are off the scale. The outcome is the sign of `sum(weights[i] for i in L) - sum(weights[i] for i in R)`: positive reads `Left heavier.`, zero reads `Balanced.`, negative reads `Right heavier.` The outcome depends only on the hidden weights, never on group sizes: a single stone may outweigh three stones.

Canonical weighing count: assignments of each stone to left, right, or bench with both pans non-empty give `3^5 - 2*2^5 + 1 = 180` ordered weighings; swapping the pans inverts the outcome sign and adds no information, so the solver enumerates the 90 canonical forms (first used stone, lowest index among `L union R`, is on the left). The player may commit any of the 180 ordered forms; outcomes are identical information under swap. Legality never depends on the canonical form.

Candidate filtering (the state the player plays against): the live candidate set `C` starts as all 120 permutations (each permutation is a weight assignment `w`, stone order A to E). After each committed weighing `(L, R)` with outcome `o`, `C` becomes `{w in C : sign(sum_L(w) - sum_R(w)) == o}`. `C` is never shown as a list; the player sees only `|C|` (the Candidates line) and the history. Win is `|C| == 1`. Because the true weights are always in `C` by construction, `|C|` never reaches 0 (edge E10 asserts this as an invariant in the harness).

Solver and budget (the expert): the expert policy is greedy minimax over the canonical 90 weighings, recomputed from the live candidate set at each step:

```
expertStep(C):
  best = argmin over canonical (L, R) with >= 2 non-empty buckets of
         (maxBucketSize, -nonEmptyBuckets, L, R lexicographic)
  where buckets are C partitioned by sign outcome (-1, 0, +1),
  L/R compared by stone-index tuples (A=0 ... E=4), shorter tuple first
  on a common prefix.
```

Lexicographic tie-break over `(L, R)` makes `expert(seed)` deterministic and mirror-reproducible; bucket sizes are integers, so no floating point ever enters solver parity. `expert(seed)` deals `weights0`, then plays `expertStep` against the true outcomes until `|C| == 1`. `depth(seed)` is the number of weighings used. Measured exhaustively over all 120 permutations: depth is 4 or 5, mean 4.67 weighings. Every deal is therefore certified solvable inside its budget before the player ever sees it.

Budget: `budget(seed) = depth(seed) + SLACK` weighings, `SLACK` = 2 weighings. Budget range over all deals: 6 to 7 weighings. The player sees `budget` at run start as exactly `Weighings left: N` and it decrements by 1 per committed weighing, including redundant or uninformative ones (a weighing that splits `C` into a single bucket still costs budget; edge E4). No weighing is refunded except through UNDO.

Scoring (all scores are unitless points except overage, which is counted in candidate orders):

- `used` = weighings committed this run (integer, 0..budget, weighings).
- `remaining` = `|C|` at END (integer candidate orders, 1 on a win, 2..120 on a lose).
- Win score: `score = PTS_WIN_BASE - PTS_WIN_PER_WEIGH * used` (pts). Defaults `PTS_WIN_BASE` 500 pts, `PTS_WIN_PER_WEIGH` 40 pts per weighing: expert scores 300 pts (depth 5) or 340 pts (depth 4).
- Lose score: `score = floor(PTS_LOSE_MAX * (TOTAL - remaining) / (TOTAL - 1))` (pts), `TOTAL` = 120 candidate orders, `PTS_LOSE_MAX` = 200 pts. A lose with 2 candidates left scores 198 pts; a lose with no information gained (120 left) scores 0 pts. Lose score is strictly increasing as `remaining` falls and pays partial credit for narrowed uncertainty without ever reaching win scores (max lose 198 < min win 300).

Score is computed once at END from the final state only. Mid-run standings are never scored; the HUD shows budget and candidates, never points.

Why this shape: the budget is earned, not guessed: the solver proves each seed solvable in `depth` weighings, and `SLACK` 2 buys the player two mistakes beyond optimal play. Measured baselines (FR-8): uniform random legal weighings win 9.7% of seeds inside budget; a strict pairwise-only mergesort (1 vs 1 weighings only, the sorting-exercise strategy) wins 44.6% and typically needs 7 to 8 weighings against budgets of 6 to 7. Group weighings are therefore load-bearing: playing only pairs usually loses, and playing to the balanced outcome (which only groups can produce) is part of optimal play. The expert's first weighing is always 2 vs 2 stones (measured 120/120 deals), and balanced occurs on the first expert weighing in 20.0% of deals (24/120).

FR-4 (tuning constants, binding table, contract section 1.5). Single file location for every constant: the `CONFIG` block at the top of the game script in `website/games/fulcrum.html`, beside frozen structural constants (`N` 5, weight values `[1, 2, 3, 4, 5]`, canonical mulberry32) that are not tuning and never change without a new contract. `CONFIG_MIN` / `CONFIG_MAX` cover numeric keys only (STOW precedent); `BEST_KEY` is excluded. `window.__fulcrum.bounds()` exposes the same table.

| Name | Default | Min | Max | Unit | Location |
|---|---|---|---|---|---|
| `SLACK` | 2 | 1 | 3 | weighings | `website/games/fulcrum.html` CONFIG |
| `PTS_WIN_BASE` | 500 | 300 | 800 | pts | `website/games/fulcrum.html` CONFIG |
| `PTS_WIN_PER_WEIGH` | 40 | 20 | 80 | pts per weighing | `website/games/fulcrum.html` CONFIG |
| `PTS_LOSE_MAX` | 200 | 100 | 250 | pts | `website/games/fulcrum.html` CONFIG |
| `ANIM_MS` | 120 | 80 | 250 | ms commit guard | `website/games/fulcrum.html` CONFIG |
| `BEST_KEY` | `flambeee-fulcrum-best` | exact string | exact string | storage key | `website/games/fulcrum.html` CONFIG |

FULCRUM has no deal-rejection loop (every deal is accepted), so no attempts-cap key exists. `N` = 5 stones and the weight values `[1, 2, 3, 4, 5]` are frozen structural constants beside CONFIG, not keys, with the same status as SLUICE `CAPS`. Changing any default after the proof runs requires re-pinning FR-8 and FR-9 in the same PR; silent reuse of pinned vectors is forbidden.

FR-5 (edge cases and failure modes, exact, contract section 1.4).

- **E1. Stone already on a pan tapped.** Returns it to the bench; the other pan is untouched. Tap a bench stone arms it to the currently armed pan (left by default); `Q`/`W` re-arms without moving placed stones.
- **E2. WEIGH with either pan empty.** Illegal, free: no budget spent, no history row, status exactly `Put stones on both pans first.`
- **E3. Overlap attempt (same stone offered to both pans).** Impossible by construction: a stone has exactly one location (bench, left, or right) at all times; moving it replaces its location, never duplicates it. The probe asserts disjointness after every input.
- **E4. Uninformative weighing (all candidates give one outcome).** Legal and charged: budget decrements by 1 weighing, history row appended, `|C|` unchanged. No error copy. This is the player's cost for a wasted experiment.
- **E5. UNDO.** Single level only. Restores the exact pre-weighing snapshot (candidate set, history, budget, pan groups as they were before the commit). Spam UNDO toggles between two states at most; a second UNDO with no new weighing reads `Nothing to take back.`. UNDO never crosses END and never refunds beyond the last weighing.
- **E6. Win on the budget-th weighing.** WIN. Win is checked before budget expiry on every commit.
- **E7. Double-fire (double tap, Space auto-repeat, focused-button Enter).** Collapses to one weighing per gesture: `e.repeat` suppressed, weigh inputs locked for `ANIM_MS` 120 ms after each commit, Space/Enter on a focused button fires once only.
- **E8. Storage denied, corrupt, fractional, negative, or oversized.** Sanitized silently to no record; one key only (FR-6 storage rules). No error copy, no console error, gameplay unaffected.
- **E9. Reload mid-run.** Restarts at `TITLE` with a fresh boot seed; partial weighing progress is lost by design; best persists. No run state is ever persisted.
- **E10. Candidate set reaches 0.** Impossible by construction (true weights always satisfy every outcome). Treated as a blocking defect if observed: the harness asserts `|C| >= 1` after every commit on every tested seed. A 0-candidate state in the shipped page means the filter or the deal transcribes wrong; do not ship.
- **E11. Solver order drift (JS vs Python mirror tie-break).** FAIL tripwired by pinned vectors (FR-9) and seeds 1..200 mirror equality (Story 261). Any drift is a mirror or page bug until proven otherwise against the pins.
- **E12. mulberry32 transcription slip.** Desynchronises every deal; guarded by seeds 1..200 mirror equality and the three pinned vectors. A slip that keeps scores plausible but moves one weight is still a FAIL: the harness asserts full `weights0` equality, not score equality.

Storage (binding, contract section 1.6): one key only: `flambeee-fulcrum-best`, value `JSON.stringify(integer)`, accepted range finite integers in [0, 99999999], written at END only when the closing score strictly beats the stored best. Read/write wrapped in try/catch with an in-memory fallback; corrupt, fractional, negative, or oversized values sanitize to 0 and never display; denial is silent (no error copy, no console error). `hasBest()` is the single predicate for every best display; no display ever prints a fabricated 0. Fresh END copy is exactly `No best score yet.`; with a record, `Best score: N.` No plays counter, no second key.

FR-6 (exact copy and readable states, binding, contract section 1.7; plain punctuation, no em dashes). Every state the player must distinguish is readable without colour alone; Palette decides presentation, this contract decides that the distinction exists in text or position.

- TITLE: heading `FULCRUM`, tagline `Five stones. Hidden weights. Weigh, narrow the order to one.` How-to lines, exactly: `Put stones on the left and right pans, then weigh.` / `Left heavier, balanced, or right heavier narrows the orders still possible.` / `Win when exactly one order remains. Lose when the weighings run out.` START button `Start`.
- RUN status line defaults: `Weighings left: N. Candidates: M of 120.` Pan labels `Left pan`, `Right pan`, bench label `Stones`. Stone buttons carry their letter (`A` to `E`) as their accessible name at all times.
- Outcome status, exactly: `Left heavier.` / `Balanced.` / `Right heavier.` Shown until the next placement changes the pans or the next commit replaces it; it persists across CLEAR (clearing pans never erases the last answer).
- Illegal weigh: `Put stones on both pans first.` Clear: `Pans cleared.` Undo with snapshot: `Weighing taken back.` Undo without: `Nothing to take back.` Arming a pan: status names the armed pan (`Left pan armed.` / `Right pan armed.`) in addition to the counters line.
- History rows, one per committed weighing, in commit order: `1. A+B vs C+D: right heavier.` (1-based, groups in stone order A to E, outcome words exactly `left heavier`, `balanced`, `right heavier`). History is visible in RUN and on END.
- END win: `Order found.` then the revealed order line `Light to heavy: E B C A D.` (letters space separated, stone order by ascending true weight), then `Weighings used: W of B.` END lose: `Out of weighings.` then `Orders still possible: R.` then the revealed order line as above. Score line follows (storage rules above). AGAIN button `Again`.
- Feedback timing: every tap or key press produces its visible state change within one frame of the input handler (no artificial delay except the `ANIM_MS` 120 ms weigh lock, which never delays the outcome display itself). The outcome and the new candidate count appear in the same commit as the lock starts.

FR-7 (probe, binding, contract section 1.10). `window.__fulcrum`, version `1`, read-only except `expert`. Members:

| Member | Returns |
|---|---|
| `version` | the number 1 |
| `config()` | fresh copy of CONFIG (5 numeric keys + `BEST_KEY`) |
| `bounds()` | fresh `{min, max}` per numeric key |
| `state()` | `'TITLE'` / `'RUN'` / `'END'` |
| `weights()` | fresh copy of the hidden weights in stone order, or `null` on TITLE before the first deal (never shown to the player in RUN; probe only) |
| `candidates()` | integer `|C|` (120 at run start, 1 at win) |
| `weighLeft()` | integer budget remaining in weighings |
| `used()` | integer weighings committed |
| `history()` | fresh copy of `[{l: [...], r: [...], o: -1|0|1}]` in commit order |
| `groups()` | fresh `{left: [...], right: [...], bench: [...]}` stone letters now |
| `order()` | fresh ascending-weight stone letters (probe only; END displays the same) |
| `best()` | sanitized stored best integer, 0 when no valid record |
| `expert(seed)` | pure; returns `{seed, weights0, weighings, depth, budget, score, solved, order}`; no DOM access, no storage access, no mutation of live state |

`config()` and `bounds()` key sets must match the FR-4 table exactly (plus the frozen structural constants exposed read-only as values, not keys). `weights()` and `order()` exist for harness verification only; nothing in RUN renders them (E10 and the hidden-information rule).

FR-8 (balance rationale and simulation plan, binding for Story 261, contract section 1.8). Computed from FR-2 and FR-3 exactly (greedy minimax expert with the lexicographic tie-break; random = uniform over the 90 canonical weighings via `mulberry32(seed + 1000003)`, charged per commit including uninformative draws; pairwise = strict 1-vs-1 mergesort through the same filter, scored by candidates remaining at budget expiry).

Exhaustive depth proof (all 120 permutations, no sampling): expert depth min 4, max 5, mean 4.67 weighings. Expert first weighing is 2 vs 2 on 120/120 deals; balanced occurs first on 24/120 deals (20.0%).

Seeded balance over seeds 1..2000 (deal via the FR-3 shuffle, budget = depth + `SLACK` 2):

| Policy | Win rate | Mean score (pts) | Median (pts) | Min | Max |
|---|---|---|---|---|---|
| expert | 1.000 | 313.2 | 300 | 300 | 340 |
| random | 0.097 | 188.7 | 189 | 0 | 340 |
| pairwise mergesort | 0.446 | 216.4 | 198 | 196 | 340 |

Pairwise comparison count (1-vs-1 only): mean 7.16, max 8 weighings, against budgets of 6 to 7. The pairwise strategy therefore loses more often than it wins, which is the balance intent: group weighings, including the balanced outcome, are the skill. Random play wins about one seed in ten, mostly by luck plus partial-credit narrowing; it never outscores the expert mean.

Pass thresholds (Story 261 balance leg, set with margin against the measured values; any threshold miss is FAIL 1, never a silent re-pin):

- expert win rate equals 1.000 over seeds 1..2000.
- Every seed depth in [4, 5] and budget in [6, 7] asserted 2000/2000.
- Expert mean >= 300 pts (measured 313.2); expert median >= 300 (measured 300); expert min >= 300 (measured 300).
- Random win rate <= 0.20 (measured 0.097) and random mean <= 220 (measured 188.7).
- Pairwise win rate in [0.25, 0.65] (measured 0.446) and pairwise mean <= 250 (measured 216.4). The band asserts both that pairs alone are insufficient and that they are not hopeless.
- Ordering: expert mean > pairwise mean > random mean (313.2 > 216.4 > 188.7).
- Expert first weighing is 2 vs 2 on >= 99% of seeds 1..2000 (measured 120/120 permutations; seeded deals are a subset).
- Balanced first-expert-weighing rate in [0.10, 0.30] (measured 0.200 exhaustively).

Seeds and run count: balance seeds 1..2000 (2,000 deals, one run each per policy, 6,000 policy runs total), mirror equality seeds 1..200, pinned vectors seeds 7, 42, 1371. If the mirror disagrees with any measured value beyond rounding (means to 0.1 pts, rates to 0.001), the mirror is wrong until proven otherwise against the pinned vectors and the exhaustive 120-permutation depth table.

FR-9 (pinned deterministic vectors, binding, contract section 9.2 as amended 2026-12-23; supersedes the printed section 1.9 erratum). Deal via FR-3 (Fisher-Yates, `i` = 4..1, `j = min(i, floor(rng() * (i+1)))`). `weights0` in stone order A, B, C, D, E. Each weighing is `[L, R, outcome]` with outcome -1 (right heavier), 0 (balanced), +1 (left heavier). `order` is ascending true weight, light to heavy.

- **`expert(7)`**: `weights0` [4, 2, 3, 5, 1], weighings `[["A","B"],["C","D"],-1]`, `[["A","C"],["B","D"],0]`, `[["A","B"],["C"],+1]`, `[["A"],["B","E"],+1]`; depth 4, budget 6, score 340, solved true, order `E B C A D`.
- **`expert(42)`**: `weights0` [1, 5, 3, 2, 4], weighings `[["A","B"],["C","D"],+1]`, `[["A","C"],["B","D"],-1]`, `[["A","D"],["B","C"],-1]`, `[["A","C"],["E"],0]`, `[["A"],["C"],-1]`; depth 5, budget 7, score 300, solved true, order `A D C E B`.
- **`expert(1371)`**: `weights0` [3, 2, 1, 4, 5], weighings `[["A","B"],["C","D"],0]`, `[["A","C"],["B","E"],-1]`, `[["A","C"],["B"],+1]`, `[["A"],["B"],+1]`; depth 4, budget 6, score 340, solved true, order `C B A D E`.

Score check: `500 - 40 * depth` gives 340 (seeds 7, 1371) and 300 (seed 42). The harness asserts every field (`weights0`, each weighing group and outcome, depth, budget, score, solved, order), not score alone.

## BDD scenarios

**Scenario 1: First weighing lands by tap.** Given TITLE at 375x667, when the player taps Start, then the player sees five stones A to E, empty pans, `Weighings left: 6` or `7`, `Candidates: 120 of 120`, and no weights anywhere on screen. When the player places stones on both pans and taps WEIGH, then one of `Left heavier.`, `Balanced.`, `Right heavier.` appears, one history row is appended (for example `1. A+B vs C+D: right heavier.`), the Candidates count falls or holds, and Weighings left falls by exactly 1.

**Scenario 2: Balanced is a real outcome.** Given seed 7 played with the pinned weighings, when the second weighing commits (A+C vs B+D), then the status reads `Balanced.` and the Candidates count drops. Balanced is reachable in ordinary play, not a dead outcome.

**Scenario 3: Illegal weigh costs nothing.** Given an empty pan in RUN, when the player commits WEIGH, then the status reads `Put stones on both pans first.`, Weighings left is unchanged, and history gains no row.

**Scenario 4: Win on certainty.** Given seed 7, when the four pinned weighings commit in order, then END reads `Order found.` with `Light to heavy: E B C A D.` and `Weighings used: 4 of 6.`, before any fifth weighing is offered.

**Scenario 5: Lose on expiry with ambiguity.** Given repeated uninformative weighings until the budget ends, when the last weighing commits with more than one candidate left, then END reads `Out of weighings.` and `Orders still possible: R.` with R greater than 1, and the true order is revealed.

**Scenario 6: Groups are free.** Given RUN, when the player places three stones left and one right (or one left and three right), then WEIGH is legal and charged. No equal-count rule exists.

**Scenario 7: Undo restores exactly once.** Given one weighing committed, when the player taps UNDO (or presses `U`), then the pre-weighing snapshot returns (groups, history, candidates, budget) with status `Weighing taken back.`; a second UNDO with no new weighing reads `Nothing to take back.` and changes nothing. Undo never crosses END.

**Scenario 8: Double-fire collapses to one weighing.** Given both pans loaded, when two taps land inside one `ANIM_MS` 120 ms window, then exactly one weighing executes (one budget spend, one history row). Given a focused START or AGAIN button, when Space/Enter is pressed once, then exactly one transition fires; held-key auto-repeat counts once because `e.repeat` is ignored.

**Scenario 9: No timer.** Given RUN idle for 60 seconds with no input, when the player returns, then Weighings left, Candidates, pans, and history are byte-identical to the idle moment. Nothing expires. Tab hidden or window blur during RUN likewise changes nothing.

**Scenario 10: Touch and keyboard parity.** Given 375x667, when the same weighing is composed by taps and then (after UNDO) by keys, then groups, outcome, Candidates, and Weighings left are identical in both paths.

**Scenario 11: Best score is honest under denial and corruption.** Given no stored record, when a run ends, then the best line is `No best score yet.` before any record and `Best score: N.` only after a real stored score; blocked storage still completes the full run with zero console errors; corrupt values sanitize to no-record display and never display a fabricated 0.

**Scenario 12: Probe determinism.** Given `window.__fulcrum` version 1, when `expert(7)`, `expert(42)`, and `expert(1371)` are called, then every field matches FR-9 exactly, including every weighing group and outcome, and calling `expert` mutates no live state, reads no DOM, and touches no storage.

## Acceptance criteria

- **AC-1.** File `website/games/fulcrum.html` exists as one new self-contained file: zero dependencies, zero network after load, no account, no inline handler attributes, exactly one CONFIG block with the 6 keys of FR-4 and matching `CONFIG_MIN`/`CONFIG_MAX` for the 5 numeric keys, canonical mulberry32 text from `website/games/stow.html` lines 195-203 present, storage key `flambeee-fulcrum-best` the only localStorage key, frozen structural constants (`N` 5, weights `[1, 2, 3, 4, 5]`) beside CONFIG, zero em dash characters in shipped copy.
- **AC-2.** States, inputs, and transitions are exactly FR-2, including the exact status strings `Put stones on both pans first.`, `Pans cleared.`, `Weighing taken back.`, and `Nothing to take back.`, the 120 ms `ANIM_MS` commit guard on weigh inputs only, `e.repeat` suppression, and win-before-budget ordering (win on the budget-th weighing is WIN).
- **AC-3.** Deal, solver, and scoring follow FR-3 exactly: Fisher-Yates of `[1, 2, 3, 4, 5]` with `j = min(i, floor(rng() * (i + 1)))`, 180 ordered / 90 canonical weighings, candidate filtering over the 120 orders, budget `depth + SLACK` (2) giving 6 to 7, every deal accepted with no rejection loop.
- **AC-4.** Every exact copy string of FR-6 appears byte-for-byte, including document title `FULCRUM - Flambeee`, tagline `Five stones. Hidden weights. Weigh, narrow the order to one.`, the three how-to lines, HUD counters, the three outcome lines, history row shape, END win/lose lines, score and best lines, and `Start` / `Again` buttons.
- **AC-5.** Probe `window.__fulcrum` version 1 exposes exactly the 13 members of FR-7; `expert(seed)` is pure and returns `{seed, weights0, weighings, depth, budget, score, solved, order}` with `solved` true for every deal.
- **AC-6.** Pinned vectors match FR-9 field by field (Amendment section 9.2): seed 7 depth 4, budget 6, score 340, order `E B C A D`; seed 42 depth 5, budget 7, score 300, order `A D C E B`; seed 1371 depth 4, budget 6, score 340, order `C B A D E`.
- **AC-7.** Touch and layout: 44 px hit targets on the short axis for every chrome control at 375x667 and 320x568, zero horizontal overflow at both viewports in TITLE, RUN/BUILD, RUN with history, and END, real taps and keys drive the full win/lose paths.
- **AC-8.** Originality: the 17-row falsification table passes; FULCRUM is not a reskin of GAVEL, SLUICE, or Minesweeper (named in FR-1); no banned pattern is used; no FPS or controller work exists in the file.

## Design acceptance criteria (Rook, observable BDD, contract section 1.12, kept separate)

These are Rook's design acceptance criteria from contract section 1.12, transcribed verbatim. They are distinct from the functional criteria above. Rook reviews the build against these; Scout turns them into test cases. On conflict, this block wins for mechanic fidelity.

- **259-D1 (first thirty seconds):** Given a fresh profile on TITLE, when the player taps Start, then the player sees five stones A to E, empty pans, `Weighings left: 6` or `7`, `Candidates: 120 of 120`, and no weights anywhere on screen.
- **259-D2 (weighing answers in three):** Given both pans holding stones in RUN, when the player commits WEIGH, then one of `Left heavier.`, `Balanced.`, `Right heavier.` appears, one history row is appended, the Candidates count falls or holds, and Weighings left falls by exactly 1.
- **259-D3 (balanced is real):** Given seed 7 played with the pinned weighings, when the second weighing commits (A+C vs B+D), then the status reads `Balanced.` and the Candidates count drops. Balanced is reachable in ordinary play, not a dead outcome.
- **259-D4 (illegal weigh costs nothing):** Given an empty pan in RUN, when the player commits WEIGH, then the status reads `Put stones on both pans first.`, Weighings left is unchanged, and history gains no row.
- **259-D5 (win on certainty):** Given seed 7, when the four pinned weighings commit in order, then END reads `Order found.` with `Light to heavy: E B C A D.` and `Weighings used: 4 of 6.`, before any fifth weighing is offered.
- **259-D6 (lose on expiry with ambiguity):** Given repeated uninformative weighings until the budget ends, when the last weighing commits with more than one candidate left, then END reads `Out of weighings.` and `Orders still possible: R.` with R greater than 1, and the true order is revealed.
- **259-D7 (groups are free):** Given RUN, when the player places three stones left and one right (or one left and three right), then WEIGH is legal and charged. No equal-count rule exists.
- **259-D8 (no timer, no hidden clock):** Given RUN idle for 60 seconds with no input, when the player returns, then Weighings left, Candidates, pans, and history are byte-identical to the idle moment. Nothing expires.
- **259-D9 (touch and keyboard parity):** Given 375x667, when the same weighing is composed by taps and then (after UNDO) by keys, then groups, outcome, Candidates, and Weighings left are identical in both paths.

## Plan B (binding, contract section 1.11, cut order)

Cut in this order, re-measuring balance and re-pinning FR-8 and FR-9 in the same PR on every step, never silently reusing pins:

1. **UNDO drops entirely** (button, key, snapshot state excluded; status copy removed). Pinned vectors unchanged because the expert never undoes.
2. **Lose partial credit flattens**: `PTS_LOSE_MAX` drops to 0 effect (every lose scores 0 pts). Win scores and vectors unchanged; balance lose means become 0 and thresholds re-measured. This only fires if the lose formula itself rounds or displays wrong.
3. **`SLACK` drops 2 to 1** (budget 5 to 6 weighings; re-pin). Only if play testing in the dev wave shows budgets trivially loose; the measured random (0.097) and pairwise (0.446) rates argue against needing this.

Never cut: the any-two-disjoint-groups weighing grammar with the balanced outcome, distinct weights 1 to 5, the solver-derived budget, the pure deterministic deal, the pure `expert(seed)` probe, the win-on-unique-order predicate, the commit guard, `e.repeat` suppression, the single sanitized best key with `hasBest()` copy, 44 px chrome, or zero overflow at 375x667 and 320x568. If `expert(seed)` cannot be built pure and mirror-exact, the story does not ship; a live-only score is not a Plan B. Harness Plan B (Story 261): a real-browser leg that cannot drive the pinned win ships SKIP naming its bound, and the release does not cut until a real-browser full win exists (no SKIP converted to PASS on a code assertion).

## Dependencies and collision notes

- Story 259 (Riven) touches ONLY `website/games/fulcrum.html` (new). Riven never edits `dev/`, `docs/`, any other `website/` file (including `website/index.html`, `website/sw.js`, `website/sitemap.xml`; those are Story 260), or `flambeee-team/`.
- Story 260 (Riven, same PR) owns the hub card, capture, hero, cache 57 to 58, precache, and sitemap. Story 261 (Kai) verifies this file and never edits it to make a leg pass; Riven never edits a harness to make the game pass.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing; flag discrepancies to Rook before the PR opens.
- Palette owns all visual direction and presentation; this story owns behavior, readable states, and the exact numbers and strings above.

## Out of scope (explicit)

OUT OF SCOPE: no changes to the other 17 games or the 6 apps; no FPS work, no controller or gamepad work of any kind; no seventh app, no Flambeee Apps work, no native work, no `src/` work, no cron or config change; no distribution action (memo stays parked, 0 actions); no traffic numbers before 2026-12-31 (measurement window runs to 2026-12-31); no hardware claim anywhere (physical gamepad gate stays OPEN-BLOCKED-ON-HARDWARE; allowed hardware wording only, verbatim: `Controller support is new and unverified on physical hardware.`; FULCRUM ships touch and keyboard copy only); no `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change; no hub card, hero, cache, precache, or sitemap edit (Story 260); no dev harness edit (Story 261); no daily mode, no timer; no second cut; no history rewrite, no force push, no force tag; no unrelated cleanup of carried non-blockers (Session 94 items, all-broke unsold SKIP, tab-hidden SKIP, zero-bid tie-break note).

## Files touched

- New: `website/games/fulcrum.html` ONLY.
- No other file is touched by this story. Rook reviews the built artifact for mechanic fidelity, never code style.

## Proof required in the dev record

PROOF: `dev/fulcrum-proof.py` (Story 261) green on the merged tree with static, mirror, balance, and browser legs PASS (or an honest SKIP naming its bound under the Story 261 Plan B, never converted to PASS on a code assertion); pinned vectors for seeds 7, 42, 1371 exact through the page probe; real-browser full win at 1280x800 and by real taps at 375x667; lose path at 320x568; zero page errors; zero post-load requests; zero horizontal overflow at 375x667 and 320x568; red anchor `11ac4bc` exits 2 naming exactly the 7 findings of Story 261. Rook design review APPROVED with zero blocking findings in real Chromium at 1280x800, 375x667, 320x568; Scout QA GO on the merged artifact. No claim of physical hardware verification anywhere.
