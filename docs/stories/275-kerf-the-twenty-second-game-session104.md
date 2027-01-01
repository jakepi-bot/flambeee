# Story 275: KERF, the twenty-second game (Session 104, P0)

**Status:** Ready for development (Session 104, 2027-01-01).
**Author:** Quinn, Business Analyst (transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 1).
**Priority:** P0, user-visible.
**Assigned to:** Riven (frontend, single new file build).
**Files touched:** `website/games/kerf.html` ONLY (new), in the same Riven PR as Story 276. Riven does not edit `dev/`, `docs/`, any other `website/` file, or `flambeee-team/` in this story.
**Depends on:** `flambeee-team/design-handoff.md` Session 104 sections 0 and 1 (Rook, binding); `flambeee-team/session-plan.md` Session 104 (jakebot ruling A, scope decision item 1); base `d28a164` (`release(session103): v0.80.0 HAUL, the twenty-first game`; origin/main). Story 276 (hub card, capture, cache) ships in the same PR; Story 277 (Kai proof harness) verifies this file. Release target: v0.81.0, one cut only, earned only if every gate passes.

## Summary

KERF is Game 22 (`website/games/kerf.html`, new, self-contained, zero dependencies, zero network after load, no account). One plank carries marked cut points. The only move saws one remaining piece at one of its marks, and each cut costs that piece's current length in saw time, so the player spends a fixed saw-time budget by choosing which piece to cut next. The set of cuts is fixed by the deal, so the order of cuts is the entire puzzle: cutting a long piece now costs its full length, while cutting the same mark later, after its neighbors are cut, costs much less. Win by finishing every cut with total cost inside the budget. No game in games 1 to 21 charges cost equal to the current length of the piece being split, and none makes the order of mandatory cuts its whole decision space.

## Scope

- New single file `website/games/kerf.html`: TITLE, RUN, END on one screen, no timer anywhere.
- Seeded deal generator (exact algorithm below) and pure `expert(seed)` probe `window.__kerf` version `kerf-v1`, read-only except `expert(seed)`.
- Exact copy, readable piece and price reading, and status lines below. Palette owns visuals; this story owns behavior and readable state.
- At most one sanitized localStorage key `flambeee-kerf-best` (best score only), per `docs/play-counter-pattern.md`. No plays counter, no second key.
- 44 px mark targets on the short axis, keyboard parity for every pointer verb, zero horizontal overflow at 375x667 and 320x568, 120 ms commit guard, `e.repeat` suppressed.

## Out of scope

- No timer, no daily mode, no stock selection, no piece placement, no optional cuts, no fixed per-cut price. Any of those would void the originality call in the contract.
- No other game, app, website, harness, or docs change. No `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change. What's New stays v0.80.0 in the dev PR (Story 276 and the release commit own it).
- No traffic numbers, no hardware or controller claim, no distribution action.

## Functional requirements (exact numbers)

Units: all lengths and costs are integer saw-time units, written "units" in formulas. A plank of length `L` units carries `C` marked cut points at integer ruler positions `0 < m1 < m2 < ... < mC < L`. Final pieces are the gaps `g0 = m1 - 0`, `gi = m(i+1) - mi`, `gC = L - mC`; `sum(gi) = L` always. Length is conserved; nothing is consumed except saw time.

Move (exact): choose one remaining mark `m`. Let `(a, b)` be the current piece containing `m`. The cut costs `b - a` units (the piece's current length), splits `(a, b)` into `(a, m)` and `(m, b)`, removes `m` from the remaining marks, and adds its cost to `spent`. Marks cannot be added, moved, skipped, or cut twice. Pieces cannot be joined, moved, or discarded. Cutting the same mark twice is impossible, not an error state.

Worked example (binding, seed 7 deal): `L = 71`, marks `[7, 16, 25, 34, 49, 54, 62]`, gaps `[7, 9, 9, 9, 15, 5, 8, 9]`. Cutting 34 first costs 71 (piece 0-71), leaving pieces 0-34 and 34-71. Cutting 62 next would cost 37 (piece 34-71). The full optimal order `[34, 16, 7, 25, 49, 62, 54]` costs `[71, 34, 16, 18, 37, 22, 13]`, total 211. Left-to-right `[7, 16, 25, 34, 49, 54, 62]` costs `[71, 64, 55, 46, 37, 22, 17]`, total 312. Same cuts, 101 units apart: the order is the game.

Deal (exact, pure function of seed): `rng = mulberry32(seed | 0)` (canonical block copied verbatim from `website/games/stow.html` lines 195-203, also `haul.html` lines 252-260; every intermediate op wraps to 32 bits). Canonical check: `mulberry32(7)` first three draws are `0.011704753153026104`, `0.06195825757458806`, `0.97690763277933`. Per attempt, in exact draw order (the rng stream continues across attempts; there is no reseed): (1) `attempts += 1`; (2) draw cut count `C = CUTS_MIN + floor(rng() * (CUTS_MAX - CUTS_MIN + 1))` (6 to 8 cuts); (3) draw plank length `L = PLANK_MIN + floor(rng() * (PLANK_MAX - PLANK_MIN + 1))` (56 to 80 units); (4) start every gap at `MIN_GAP` (4 units), `gaps = [4] x (C + 1)`, `R = L - (C + 1) * MIN_GAP` (>= 0 in range), repeat `R` times: draw `idx = floor(rng() * (C + 1))`, `gaps[idx] += 1` (every gap at least 4, gaps sum to `L` by construction, zero-length pieces impossible); (5) marks are the prefix sums, ascending by construction; (6) solve for `optimal` and the expert order; (7) compute left-to-right excess by simulating "always cut the smallest remaining mark"; (8) compute middle-piece excess by simulating "among pieces that still contain a remaining mark, take the lower-middle such piece (index `(k - 1) // 2` of `k` mark-bearing pieces left to right), then within it the mark minimizing `|2m - (a + b)|`, ties to the smallest mark"; (9) accept iff left excess >= `LEFT_EXCESS_MIN` (40 units) and middle-piece excess >= `MID_EXCESS_MIN` (2 units), else repeat from step 1. More than `MAX_ATTEMPTS` (1000) attempts is FAIL, never a silent fallback seed (measured over seeds 1 to 2000: mean 11.93 attempts, max 94). `deal(seed)` returns `{attempts, cuts, plank, gaps, marks, optimal, budget, order}`. Boot seed: `?seed=N` harness path first (negative seeds legal, coerced `| 0`), else `(Date.now() | 0)`. AGAIN re-deals the boot seed identically. No daily mode, no `Date` read after boot, no new randomness at start or restart.

Solver and budget: interval DP over sorted points `p0 = 0 < p1 < ... < pC < p(C+1) = L`. `dp[i][i+1] = 0`. For span increasing: `dp[i][j] = (p_j - p_i) + min over i < k < j of dp[i][k] + dp[k][j]`. Tie-break: the smallest `k` wins (scan `k` ascending, replace only on a strictly smaller total). `optimal = dp[0][C+1]`. Expert order: preorder reconstruction (root cut first, then the left subproblem's order, then the right subproblem's), as ruler positions. All arithmetic is exact integer arithmetic in units; no floating point enters solver parity. Budget: `budget = optimal + SLACK`, `SLACK = 6` units (budget range over seeds 1 to 2000 measured: 161 to 262 units; optimal 155 to 256). The player sees the budget at run start in the status line. `spent` starts at 0 and increases by the cut cost per committed cut; there is no refund except UNDO. The expert plays its order and spends exactly `optimal`, never touching slack.

`expert(seed)` returns `{seed, attempts, cuts, plank, gaps, marks, optimal, budget, order, costs, score, outcome}` where `marks` and `gaps` are ascending integer arrays, `order` is the expert cut order (ruler positions), `costs` is the per-cut price in expert order (integer units, sums to `optimal`), `score` is 500 (the win score at excess 0), and `outcome` is the string `'win'` for every deal by construction. `expert(seed)` derives everything from the seed alone; it never reads the live run, the DOM, or storage.

Probe (`window.__kerf`, version string `'kerf-v1'`, read-only except `expert`): `version`; `config()` (fresh copy of CONFIG: numeric keys plus `BEST_KEY`); `bounds()` (fresh `{min, max}` per numeric key); `state()` (`'TITLE'` / `'RUN'` / `'END'`); `plank()` (integer `L` of the boot deal, present from boot for the TITLE preview; `null` only if no deal exists yet); `marks()` (fresh copy of all dealt marks ascending, same boot-deal rule); `remaining()` (fresh copy of remaining marks ascending); `pieces()` (fresh copy of current pieces as `[a, b]` pairs left to right; on TITLE the single boot piece `[[0, L]]`); `spent()` (integer units spent this run); `budget()` (integer budget units); `left()` (integer `budget - spent`; negative only on the END-lose screen, where the overrun is shown exactly); `done()` (integer cuts committed this run); `history()` (fresh copy of committed mark positions in commit order); `best()` (sanitized stored best integer, 0 when no valid record); `expert(seed)` (pure, above). Nothing in RUN renders probe-only data beyond player-visible plank, marks, pieces, prices, and counters, which are also on screen.

Scoring (points, computed once at END from the final state only): `excess = spent - optimal` (integer units, >= 0 on any win). Win score: `score = max(0, SCORE_MAX - WIN_PENALTY * excess)` pts (`SCORE_MAX` 500 pts, `WIN_PENALTY` 20 pts per excess unit). Expert (excess 0) scores 500. A win spending the full slack (excess 6) scores `500 - 120 = 380`, the minimum possible win. Lose score: `score = max(0, floor(LOSE_MAX * done / C))` pts (`LOSE_MAX` 200 pts, `C` = dealt cut count). Losing when the budget breaks on the final cut (`done = C`) scores 200; losing at half the cuts on a 6-cut deal (`done = 3`) scores `floor(200 * 3 / 6) = 100`. Maximum lose (200 pts) is strictly below every win. The HUD shows saw time left and counts, never points.

Tuning constants, single location: the `CONFIG` block at the top of the game script in `website/games/kerf.html`; `CONFIG_MIN` / `CONFIG_MAX` cover numeric keys only; `BEST_KEY` excluded; `bounds()` exposes the same table. Defaults: `CUTS_MIN` 6 cuts (3 to 8), `CUTS_MAX` 8 cuts (6 to 12), `PLANK_MIN` 56 units (40 to 72), `PLANK_MAX` 80 units (64 to 110), `MIN_GAP` 4 units (2 to 8), `MID_EXCESS_MIN` 2 units (0 to 6), `LEFT_EXCESS_MIN` 40 units (0 to 80), `SLACK` 6 units (0 to 20), `SCORE_MAX` 500 pts (300 to 800), `WIN_PENALTY` 20 pts per excess unit (0 to 50), `LOSE_MAX` 200 pts (0 to 250), `COMMIT_GUARD_MS` 120 ms (0 to 300), `MAX_ATTEMPTS` 1000 attempts (100 to 10000), `BEST_KEY` `flambeee-kerf-best` (exact string). Frozen beside CONFIG (not tuning): the DP recurrence and tie-break, the draw order, the policy definitions used only inside deal rejection and the balance leg. Changing any default after the proof runs requires re-pinning the deal, scoring, balance, and pinned-vector sections in the same PR; silent reuse of pinned vectors or balance figures is forbidden.

Storage: one key only, `flambeee-kerf-best`, value `JSON.stringify(integer)`, accepted range finite integers in [0, 99999999], written at END only when the closing score strictly beats the stored best. Read/write wrapped in try/catch with an in-memory fallback; corrupt, fractional, negative, or oversized values sanitize to 0 and never display; denial is silent (no error copy, no console error). `hasBest()` is the single predicate for every best display; no display ever prints a fabricated 0. Fresh END copy is exactly `No best score yet.`; with a record, `Best score: N.` No plays counter, no second key. This follows `docs/play-counter-pattern.md` (single best-score key shape; the plays family and its counting rule are not used here, and no search-count or run-count line is rendered).

States and inputs: states on one screen: `TITLE`, `RUN`, `END`. RUN substates: `BUILD` (choosing a cut, nothing committed) and `LOCK` (the 120 ms commit guard after a committed cut). No pause state; tab hidden or window blur during RUN changes nothing and replays no input on return. No timer exists in any state. RUN presentation: the plank is one horizontal bar whose segments are the current pieces, widths proportional to piece length; remaining marks are controls below the bar. Each remaining mark control shows two lines: ruler position on top, current cut price (its piece length) below, and carries accessible name exactly `Cut at P. Piece A to B costs Len.` Piece lengths are also readable in words: the status line and post-cut line name piece bounds and prices in text, so no state is readable by colour or by bar width alone.

Inputs (pointer and keyboard parity, normative): every pointer action has a keyboard equivalent with identical state effect. DOM buttons are natively focusable (Tab reaches every mark control; Enter/Space on a focused button cuts it once). `e.repeat` is ignored for cut, undo, and start/again. Ctrl/Cmd/Alt never drive the game. Start / Again (button `Start` / `Again`; `Space`/`Enter` non-repeat while TITLE/END focused). Cut mark (tap or click its mark control; keys `1` to `8` cut the remaining marks left to right by index among remaining marks: `1` = smallest remaining mark, `2` = next, and so on; a number key beyond the remaining count is a no-op; the index-among-remaining reading is binding, not ruler position; the keys line says so in words). Undo (UNDO button, `U`; single level only; restores the exact pre-cut snapshot including remaining marks, pieces, spent, done, and history; never crosses END). Targets: every mark control is at least 44 px wide and 44 px tall at 375x667 and 320x568, laid out in a wrapping row below the plank, so narrow mark spacing on the proportional bar never creates overlapping or sub-44 targets. Start, Again, and Undo controls are at least 44 px on the short axis. Zero horizontal overflow at 375x667 and 320x568 in TITLE, RUN, and END.

Commit guard: cut inputs are ignored for `COMMIT_GUARD_MS` 120 ms after a committed cut (`LOCK` substate). Undo stays live inside the guard window. Guard expiry returns to `BUILD` with the default status line.

Transitions: TITLE on Start: deal `bootSeed`, enter RUN/BUILD with one piece `(0, L)`, spent 0, done 0, history empty, snapshot empty. RUN cut (remaining mark): snapshot the pre-cut state (single level, replaces any previous snapshot), append the mark to history, charge the piece length, split the piece, remove the mark; enter RUN/LOCK, then resolve END checks in this order: (a) if spent > budget, END lose immediately, including when that cut was the final mark (a final cut that breaks the budget loses; it does not win); (b) else if no marks remain, END win (spent <= budget holds); (c) else RUN/BUILD. A win at spent exactly equal to budget wins (score 380). RUN undo (snapshot present): restore the snapshot exactly (remaining marks, pieces, spent, done, history); clear the snapshot (undo never pushes a new snapshot; a second UNDO reads the empty line). Undo inside the guard window is legal and ends the lock. Undo with no snapshot changes nothing and shows `Nothing to take back.` END on Again: re-deal the boot seed identically, enter RUN/BUILD as above. END has no other exit; reload returns to TITLE with the boot deal preview. Boot preview: the boot deal is computed at boot and shown on TITLE as a static preview (plank length and marks line, not playable). TITLE mark ticks are not controls.

Exact copy (plain ASCII, no em dashes, no AI tells): TITLE heading `KERF`, tagline `Cut every mark. Pay the piece length each time.` How-to lines exactly: `One plank, marked cuts. Every mark must be cut.` / `A cut costs the length of the piece you saw through.` / `Cut near the middle first, then keep dividing the long pieces. Win inside the saw time budget. Lose when it runs out.` START button `Start`. RUN status default: `Saw time left: N. Cuts left: M of C.` (N = budget minus spent, M = remaining marks, C = dealt cuts.) Mark preview (on focus or hover before any tap commits): `Piece A to B. Cut at P costs Len.` Restores to the default or post-cut line when focus leaves. Post-cut status (exact pattern): `Cut at {P}. Piece {A} to {B} cost {Len}. Saw time left: {N}.` Mark controls: visible ruler position and current price (two lines); accessible name exactly `Cut at P. Piece A to B costs Len.` UNDO button: `Undo`. Undo ok status exactly `Cut taken back.` Undo empty status exactly `Nothing to take back.` History rows: one per committed cut in commit order: `1. Cut at 34. Cost 71.` (1-based). Visible in RUN and on END. Keys line (exact): `Keys: 1 to 8 cut the remaining marks left to right. U undoes. Enter or Space starts.` END win: title `Plank cut.` then `Saw time used: U of B.` then `Best possible: O. Time over best: E.` then the score line per storage above, then history, then AGAIN button `Again`. U = spent, B = budget, O = optimal, E = excess. END lose (budget out): title `Out of saw time.` then `Saw time used: U of B.` then `Cuts finished: D of C.` then the score line, then history, then `Again`. U may exceed B on this screen; that is the overrun shown exactly, never clamped in copy (the probe `left()` is likewise exact). There is no other END branch.

Onboarding order (first 30 seconds, binding): TITLE how-to (3 lines) then Start; first RUN screen shows the plank bar (one piece), the mark controls with positions and prices (every first cut costs `L`, shown on every control), `Saw time left: B. Cuts left: C of C.` The first cut needs no tutorial overlay; the post-cut line names the mark, the piece, and its price before the next input. Blocked inputs are silent no-ops, never a modal.

Edge cases (binding behaviors): cut already made is impossible by construction (a committed mark leaves the remaining set; its control is removed; no error copy exists or is shown). Inputs outside RUN/BUILD are no-ops that spend nothing and show no error copy (E2). Undo refunds the exact price by restoring `spent`; undo never crosses END (after a budget-breaking cut the run is already END lose, so there is no undo-after-budget-out path; the player restarts with Again); undo with no snapshot reads `Nothing to take back.`; undo never pushes a snapshot. Zero-length pieces are impossible (`MIN_GAP` >= 2 in bounds, 4 shipped; every price is positive). One cut left: cutting it wins iff spent after the charge is <= budget, else loses. Budget exactly equal to spent wins; both boundaries (spent exactly `optimal`, spent exactly `budget`) are harness legs. Double-fire: one cut per gesture (`e.repeat` suppressed, 120 ms lock, focused-button single fire); rapid taps inside the guard are ignored, never charged twice. Ties in DP: smallest `k`; the probe, mirror, and player score all use the same `optimal` total, so a tie never affects win, budget, or score. Corrupt or blocked storage: identical play; END shows `No best score yet.` unless an in-memory best was set by an earlier END on the same page load. Number key beyond remaining marks: no-op; indices always address the current remaining set left to right, so after a cut the same key addresses a different (next) mark. Reload mid-run: returns to TITLE with a fresh boot deal; the interrupted run is not preserved and no play is counted (there is no counter). Deal exhaustion (more than `MAX_ATTEMPTS` attempts) is a FAIL of the deal contract, never a fallback seed and never a shortened rejection.

## Acceptance criteria summary (functional)

The scenarios below are Quinn's functional criteria. Rook's design criteria are kept in the separate block that follows and are not restated here.

1. Deal and budget: any seed deals a plank 56 to 80 units, 6 to 8 cuts, every gap at least 4 units, `optimal` 155 to 256 units over seeds 1 to 2000, budget `optimal + 6`, and the same seed always deals the same marks in the page, the probe, and the mirror. No deal needs more than 1000 attempts (measured mean 11.93, max 94).
2. Cut rule: a legal cut charges exactly the current piece length, splits exactly that piece at the chosen mark, removes exactly that mark, conserves total length, and lowers every later price inside the two new pieces. The same set of cuts in two different orders costs different totals (seed 7: optimal order 211, left-to-right 312).
3. Readable state: every remaining mark shows its ruler position and current price in words; the post-cut line names the mark, the piece bounds, and the price; the status line shows `Saw time left: N. Cuts left: M of C.` No state is readable by colour or bar width alone.
4. Win and lose: finishing all cuts with spent <= budget wins (win at spent exactly budget wins, score 380; expert win scores 500); spent > budget loses immediately, including on the final cut, with exact overrun shown; scores match the formulas (win `max(0, 500 - 20 * excess)` pts; lose `max(0, floor(200 * done / C))` pts; every win scores strictly above every lose).
5. Undo and guard: single-level undo restores the exact pre-cut snapshot (remaining marks, pieces, spent, done, history); a second undo is a no-op with `Nothing to take back.`; cuts inside the 120 ms guard are ignored, undo stays live, and held keys commit once. Undo never crosses END.
6. Storage: only `flambeee-kerf-best` is written, at END only, only when strictly beaten; corrupt or blocked storage plays identically and shows `No best score yet.`; no display ever prints a fabricated 0.
7. Parity and layout: tap, number-key, focus plus Enter/Space, `U` undo, and Again paths reach identical states; keyboard-only play reaches full win and full lose; zero horizontal overflow at 375x667 and 320x568 in TITLE, RUN, and END; every mark control at least 44 by 44 px; zero network after load; no timer exists.
8. Pinned vectors: `expert(7)` attempts 23, cuts 7, plank 71, gaps `[7, 9, 9, 9, 15, 5, 8, 9]`, marks `[7, 16, 25, 34, 49, 54, 62]`, optimal 211, budget 217, order `[34, 16, 7, 25, 49, 62, 54]`, costs `[71, 34, 16, 18, 37, 22, 13]`, running spent `[71, 105, 121, 139, 176, 198, 211]`, score 500, outcome win. `expert(42)` attempts 13, cuts 6, plank 72, gaps `[12, 6, 5, 18, 12, 10, 9]`, marks `[12, 18, 23, 41, 53, 63]`, optimal 197, budget 203, order `[41, 23, 12, 18, 53, 63]`, costs `[72, 41, 23, 11, 31, 19]`, running spent `[72, 113, 136, 147, 178, 197]`, score 500, outcome win. `expert(1371)` attempts 4, cuts 8, plank 60, gaps `[5, 5, 7, 9, 9, 6, 6, 7, 6]`, marks `[5, 10, 17, 26, 35, 41, 47, 54]`, optimal 190, budget 196, order `[35, 17, 10, 5, 26, 47, 41, 54]`, costs `[60, 35, 17, 10, 18, 25, 12, 13]`, running spent `[60, 95, 112, 122, 140, 165, 177, 190]`, score 500, outcome win. Each vector reproduces by re-dealing from the seed and by replaying the order under the cut rule to the same costs and total.

### Functional BDD scenarios

```text
Given a fresh TITLE screen, when I start the game, then one plank
bar shows, every mark control shows its position and the full
plank length as its price, and the status reads "Saw time left:
B. Cuts left: C of C." with no timer anywhere.

Given RUN with a remaining mark, when I cut it, then spent rises
by exactly that piece's current length, the piece splits at the
mark, the mark leaves the remaining set, a history row names the
cut, and the status names the mark, the piece bounds, the price,
and the saw time left.

Given the same deal cut in two different orders, when both runs
finish, then the totals differ (seed 7 expert order costs 211,
left-to-right costs 312) and only the order decided the bill.

Given one committed cut, when I press Undo, then remaining marks,
pieces, spent, done count, and history return to the exact
pre-cut state and the status reads "Cut taken back."; pressing
Undo again reads "Nothing to take back." and changes nothing.

Given the final cut spends the budget exactly, when it commits,
then END win shows "Plank cut."; given a cut that pushes spent
over budget (including the final cut), then END lose shows "Out
of saw time." with the exact overrun, never clamped.

Given a finished run that beats the stored best, when END shows,
then the score line reads "Best score: N." and the next visit
still shows that best; given blocked or corrupt storage, then
play is identical and END reads "No best score yet."

Given keyboard-only play, when I cut with keys 1 to 8 (index
among remaining marks, left to right), focus with Tab, cut with
Enter/Space, and undo with U, then every piece, price, spent,
and status value matches the tap path exactly, and a full win
and a full lose are both reachable by keys alone.

Given 375x667 and 320x568 viewports in TITLE, RUN, and END, when
the page is measured, then horizontal overflow is zero and every
mark control measures at least 44 by 44 px.

Given the probe window.__kerf, when I read it after cuts, then
marks, remaining, pieces, and history are fresh copies
(mutating a returned array does not change the game), and
expert(seed) for seeds 7, 42, and 1371 returns the pinned
deals, orders, costs, budgets, and scores above.
```

## Rook's design acceptance criteria (separate block, contract section 1.9)

Kept separate from Quinn's functional criteria above (contract section 4 rule). Scout turns these into test cases.

```text
Given TITLE on seed 7 (?seed=7), when Start is pressed, then RUN
shows plank 71, marks 7, 16, 25, 34, 49, 54, 62, every mark priced
71, and status "Saw time left: 217. Cuts left: 7 of 7."

Given RUN on seed 7, when mark 34 is tapped, then status reads
"Cut at 34. Piece 0 to 71 cost 71. Saw time left: 146.", pieces
are 0-34 and 34-71, and mark 62 now prices 37.

Given RUN on seed 7, when the expert order 34, 16, 7, 25, 49, 62,
54 is played by taps, then END win reads "Plank cut.", "Saw time
used: 211 of 217.", "Best possible: 211. Time over best: 0.",
score 500.

Given RUN on seed 7, when marks are cut left to right (7, 16, 25,
34), then END lose reads "Out of saw time." with "Saw time used:
236 of 217." and "Cuts finished: 4 of 7." (71+64+55+46 = 236 > 217
on the fourth cut), and no UNDO control acts on END.

Given RUN, when a cut is undone with U, then spent, pieces,
marks, and history return to the exact pre-cut values and status
reads "Cut taken back."; a second U reads "Nothing to take
back." and changes nothing.

Given RUN, when two cut inputs land inside 120 ms, then exactly
one cut is committed and spent rises by exactly one price.

Given RUN, when number key 1 is pressed twice with a cut
between, then the first press cuts the smallest remaining mark
and the second cuts the new smallest remaining mark
(index-among-remaining rule).

Given END win at excess 3 (spent = optimal + 3), then score is
440 and "Time over best: 3." is shown; given END win at spent
exactly budget, score is 380.

Given a fresh profile END, then copy reads "No best score yet.";
after reload with a stored best, END reads "Best score: N." with
the stored value; with blocked storage the run completes
identically and silently.

Given 375x667 and 320x568, when TITLE, RUN (first and last cut),
and END are shown, then horizontal overflow is 0 px and every
mark control measures at least 44 x 44 px.

Given RUN, when a mark control receives keyboard focus, then
status previews "Piece A to B. Cut at P costs Len." and Enter
cuts exactly that mark (touch/keyboard parity, full win and full
lose reachable by keys alone).
```
