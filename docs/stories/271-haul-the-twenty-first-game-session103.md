# Story 271: HAUL, the twenty-first game (Session 103, P0)

**Status:** Ready for development (Session 103, 2026-12-30).
**Author:** Quinn, Business Analyst (transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 1).
**Priority:** P0, user-visible.
**Assigned to:** Riven (frontend, single new file build).
**Files touched:** `website/games/haul.html` ONLY (new), in the same Riven PR as Story 272. Riven does not edit `dev/`, `docs/`, any other `website/` file, or `flambeee-team/` in this story.
**Depends on:** `flambeee-team/design-handoff.md` Session 103 sections 0 and 1 (Rook, binding); `flambeee-team/session-plan.md` Session 103 (jakebot ruling A, scope decision item 1); base `2011eb7` (`Merge pull request #397 from jakepi-bot/session102-fix-livechannel-oneway`; origin/main). Story 272 (hub card, capture, cache) ships in the same PR; Story 273 (Kai proof harness) verifies this file. Release target: v0.80.0, one cut only, earned only if every gate passes.

## Summary

HAUL is Game 21 (`website/games/haul.html`, new, self-contained, zero dependencies, zero network after load, no account). The board is a fixed map of 8 sites joined by 11 roads. Each site holds a pile of stones. The only move spends exactly two stones at one site to place one stone on a neighboring site; the other stone is spent on the road, so the map total falls by one stone on every move. Win when a stone reaches the goal site (site 8 in player numbers) before the move budget runs out. Carrying one stone two roads from a single pile needs four stones, so pooling stones at intermediate sites before crossing is the whole puzzle. This lossy two-for-one transfer is new to the roster: no game in games 1 to 20 has a stone total that falls with every move or a delivery-by-burning win.

## Scope

- New single file `website/games/haul.html`: TITLE, RUN, END on one screen, no timer anywhere.
- Seeded deal generator (exact algorithm below) and pure `expert(seed)` probe `window.__haul` version `haul-v1`, read-only except `expert(seed)` and `bounds()`.
- Exact copy, pile reading, and status lines below. Palette owns visuals; this story owns behavior and readable state.
- At most one sanitized localStorage key `flambeee-haul-best` (best score only), per `docs/play-counter-pattern.md`. No plays counter, no second key.
- 44 px site targets on the short axis, keyboard parity for every pointer verb, zero horizontal overflow at 375x667 and 320x568, 120 ms commit guard, `e.repeat` suppressed.

## Out of scope

- No timer, no daily mode, no same-seed redeal on AGAIN (AGAIN deals a fresh boot seed).
- No arrows, no badge targets, no reversal move, no capped piles in play.
- No other game, app, website, harness, or docs change. No `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change. What's New stays v0.79.0 in the dev PR (Story 272 and release commit own it).
- No traffic numbers, no hardware or controller claim, no distribution action.

## Functional requirements (exact numbers)

Board (frozen): `NSITES` 8 sites numbered 0 to 7 in code, shown as 1 to 8; `GOAL_SITE` 7. Roads, in exact order: (0,1), (0,2), (1,3), (2,3), (2,4), (3,4), (3,5), (4,5), (4,6), (5,7), (6,7). Adjacency sorted ascending: 0:[1,2], 1:[0,3], 2:[0,3,4], 3:[1,2,4,5], 4:[2,3,5,6], 5:[3,4,7], 6:[4,7], 7:[5,6].

Move (exact): choose source `s` and neighbor `t` with `piles[s] >= 2`; then `piles[s] -= 2`, `piles[t] += 1`, `movesUsed += 1`. Total falls by exactly 1 per move. Piles have no upper cap in play (caps bound deal draws only) and never go negative.

Deal (exact, pure function of seed): `rng = mulberry32(seed >>> 0)` (canonical block copied verbatim from `website/games/stow.html` lines 195-203). Caps per site 0 to 6: `CAP = (7, 6, 6, 4, 4, 2, 2)`; `piles[s] = floor(rng() * (CAP[s] + 1))`, one draw per site in order 0 to 6; site 7 always 0. Reject candidate if total (`TOTAL_MIN` 12 to `TOTAL_MAX` 19 stones) is outside band, or BFS optimal is null, below `DEPTH_MIN` 5 moves, or above `DEPTH_MAX` 8 moves. On reject: `dealSeed = (dealSeed + 1) >>> 0`, fresh stream, repeat. On accept: `budget = optimal + SLACK` with `SLACK` 2 moves (range 7 to 10 moves). More than 1000 candidates in either implementation is FAIL, never a fallback deal. Boot seed: `(Date.now() >>> 0)` unless injected by `?seed=N` (coerced `>>> 0`).

Solver and budget: BFS from dealt piles, legal moves enumerated source ascending 0 to 7 then neighbor ascending; first goal state (`piles[7] >= 1`) dequeued wins. `expert(seed)` returns `{seed, dealSeed, piles, optimal, budget, outcome: "win", used: optimal, score: 500, moves: [[s,t], ...]}` derived from the seed alone (no DOM, storage, clock, or live state).

Scoring (points, computed once at END): win `max(0, 500 - 20 * max(0, used - optimal))`; optimal win 500 pts, win on budget edge 460 pts. Lose `max(0, floor(200 * (initDist - bestDist) / initDist))`, distances in roads; e.g. distance 2 to 1 scores 100 pts, 3 to 1 scores 133 pts, no progress 0 pts. Every win scores strictly above every lose (max lose 200 pts).

Tuning constants, single location: the `CONFIG` block at the top of the game script in `website/games/haul.html`. Defaults: `SLACK` 2 moves (0 to 4), `SCORE_MAX` 500 pts (100 to 1000), `WIN_PENALTY` 20 pts per wasted move (0 to 50), `LOSE_MAX` 200 pts (0 to 500), `TOTAL_MIN` 12 stones (6 to 24), `TOTAL_MAX` 19 stones (12 to 30), `DEPTH_MIN` 5 moves (3 to 8), `DEPTH_MAX` 8 moves (5 to 12), `CAP_0` 7, `CAP_1` 6, `CAP_2` 6, `CAP_3` 4, `CAP_4` 4, `CAP_5` 2, `CAP_6` 2 stones (each 0 to 12), `COMMIT_GUARD_MS` 120 ms (0 to 300), `BEST_KEY` `flambeee-haul-best` (exact string). Frozen beside CONFIG (not tuning): `NSITES` 8, `GOAL_SITE` 7, road list, draw order, BFS neighbor order.

Storage: one key only, value `JSON.stringify(integer)`, integers in [0, 99999999], written at END only when the closing score strictly beats the stored best. Corrupt or blocked storage sanitizes silently to no record; play and END copy are identical. Fresh END copy `No best score yet.`; with a record, `Best score: N.`

States and inputs: TITLE on Start deals the boot seed and enters RUN (`movesUsed` 0, moves left = budget, `bestDist = initDist`). In RUN, tapping or keying a site with at least 2 stones selects it as source; tapping a neighbor commits the move; tapping the selected site again or `Esc` deselects. Keys `1` to `8` select/commit by player site number; Left/Right move focus through sites; Enter/Space on the focused site acts as a tap; `U` or the Undo button takes back one move (single level, restores exact pre-move snapshot, never crosses END). Win is checked before budget. Budget out gives END lose `Out of moves.`; no legal move with goal empty gives END lose `No moves left.` Blocked inputs are status lines, never modals. Reload returns to TITLE; best persists if already written.

Exact copy (plain punctuation): TITLE heading `HAUL`, tagline `Spend two stones to send one along a road.`, how-to lines `Each site shows how many stones it holds.` / `Pick a site with two or more stones, then pick a neighboring site: two are spent, one arrives.` / `Carrying one stone two roads takes four stones, so pool stones before you cross.` / `Win when a stone reaches the goal. Lose when the moves run out.`, button `Start hauling`. RUN site reading `Site K: N stones.` (singular `1 stone.`); goal reads `Site 8: goal. N stones.`; selected source suffix ` Selected.`; legal destinations suffix ` Reachable.`. RUN status defaults `Moves left: N. Pick a site with two or more stones.` and `Moves left: N. Now pick a neighboring site.` Post-move status `Two spent, one sent. Site A now X, site B now Y.` Illegal pick `That site has fewer than two stones.` Undo button `Undo`; ok `Move taken back.`; empty `Nothing to take back.` History rows `1. Two spent at site 2, one sent to site 4.` END win `Delivered.`, `Solved in U moves. Optimal was O.`, `Final piles: P0 P1 P2 P3 P4 P5 P6 P7.`, score line, button `Haul again`. END lose (budget) `Out of moves.`, final piles line, `Moves used: U of B.`, score line. END lose (dead board) `No moves left.` with the same lines.

## Acceptance criteria summary (functional)

The scenarios below are Quinn's functional criteria. Rook's design criteria are kept in the separate block that follows and are not restated here.

1. Deal and budget: any seed deals piles with site 7 at 0, total 12 to 19 stones, optimal 5 to 8 moves, budget optimal plus 2, and the same seed always deals the same piles in the page, the probe, and the mirror.
2. Move rule: a legal commit removes exactly 2 from the source, adds exactly 1 to the neighbor, leaves every other site unchanged, and lowers the total by exactly 1; a site with fewer than 2 stones never moves.
3. Selection: source selection, neighbor commit, tap-again and `Esc` deselect, non-neighbor reselect (or clear with the fewer-than-two line), and selection clearing on commit, undo, END, and reload all behave per the contract; selection never persists across a commit.
4. Win and lose: a stone reaching site 8 wins immediately even on the budget-th move; budget exhausted with the goal empty loses with `Out of moves.`; a dead board loses with `No moves left.`; scores match the formulas (optimal win 500 pts, budget-edge win 460 pts, lose by distance progress).
5. Undo and guard: single-level undo restores the exact pre-move snapshot; a second consecutive undo is a no-op with `Nothing to take back.`; moves inside the 120 ms guard are ignored, undo stays live, and held keys commit once.
6. Storage: only `flambeee-haul-best` is written, at END only, only when strictly beaten; corrupt or blocked storage plays identically and shows `No best score yet.`; no display ever prints a fabricated 0.
7. Parity and layout: tap, number-key, focus-arrow plus Enter/Space, `U` undo, and `Esc` paths reach identical states; zero horizontal overflow at 375x667 and 320x568 in TITLE, RUN, and END; site targets at least 44 px on the short axis; zero network after load; no timer exists.
8. Pinned vectors: `expert(7)` piles `[2, 6, 2, 0, 2, 0, 0, 0]`, dealSeed 24, optimal 5, budget 7, score 500; `expert(42)` piles `[0, 6, 5, 1, 1, 0, 0, 0]`, dealSeed 121, optimal 5, budget 7, score 500; `expert(1371)` piles `[4, 5, 5, 1, 0, 0, 0, 0]`, dealSeed 1405, optimal 6, budget 8, score 500. Each replays to `piles[7] >= 1` in exactly optimal moves under the move rule.

### Functional BDD scenarios

```text
Given a fresh TITLE screen, when I start the game, then a deal shows
site 8 (the goal) empty, every other site showing its pile count,
Moves left equal to the budget (optimal plus 2), and no timer anywhere.

Given RUN with a site holding at least two stones, when I pick that
site and then a neighboring site, then the source loses exactly two
stones, the neighbor gains exactly one stone, the total falls by one,
Moves left falls by one, and a history row names the move.

Given a site holding one stone, when I tap or key it with nothing
selected, then no pile, budget, or history value changes and the
status reads "That site has fewer than two stones."

Given one committed move, when I press Undo, then piles, moves left,
best distance, selection, and history return to the exact pre-move
state and the status reads "Move taken back."; pressing Undo again
reads "Nothing to take back." and changes nothing.

Given the budget-th move delivers a stone to the goal, when the move
commits, then END win shows "Delivered." immediately (win is checked
before budget).

Given the budget exhausted with the goal still empty, when END lose
shows, then it reads "Out of moves.", the final piles line, and
"Moves used: U of B."; given no legal move with the goal empty and
budget remaining, then END lose reads "No moves left."

Given a finished run that beats the stored best, when END shows, then
the score line reads "Best score: N." and the next visit still shows
that best; given blocked or corrupt storage, then play is identical
and END reads "No best score yet."

Given keyboard-only play, when I select with keys 1 to 8, commit with
a neighbor key, deselect with Esc, and undo with U, then every pile,
budget, and status value matches the tap path exactly.

Given 375x667 and 320x568 viewports in TITLE, RUN, and END, when the
page is measured, then horizontal overflow is zero and every site
control measures at least 44 px on the short axis.

Given the probe window.__haul, when I read it after moves, then
piles are a fresh copy (mutating the returned array does not change
the game), and expert(seed) for seeds 7, 42, and 1371 returns the
pinned deals, budgets, and scores above.
```

## Rook's design acceptance criteria (separate block, contract section 1.12)

Kept separate from Quinn's functional criteria above (contract section 4.1 rule). Scout turns these into test cases.

```text
Given the TITLE screen, when I read it, then the heading reads HAUL,
the tagline reads "Spend two stones to send one along a road.", the
four how-to lines match section 1.10 exactly, and Start hauling is
the only action.

Given a RUN screen for seed 7 (harness ?seed=7), when I look at the
sites, then site 2 reads "6 stones", site 1 reads "2 stones", site 8
reads "goal. 0 stones.", and the HUD reads "Moves left: 7. Pick a
site with two or more stones."

Given RUN with nothing selected, when I tap site 2 (key 2), then it
reads "Selected." and sites 1 and 4 read "Reachable.", and the status
reads "Now pick a neighboring site."

Given seed 7 RUN, when I commit moves (1,3), (1,3), (3,5), (4,5),
(5,7) in 0-based ids (player sites 2 to 4, 2 to 4, 4 to 6, 5 to 6,
6 to 8) by taps and again by keys, then END win reads "Delivered.",
"Solved in 5 moves. Optimal was 5.", and the score line shows the
stored best or "No best score yet." (section 1.9 vector).

Given RUN after one committed move, when I press Undo, then piles,
moves left, and history return to the pre-move state and status reads
"Move taken back."; pressing Undo again reads "Nothing to take back."

Given a site holding one stone, when I tap it, then no pile or budget
value changes and the status reads "That site has fewer than two
stones."

Given the budget exhausted with the goal empty, when END lose shows,
then it reads "Out of moves.", the final-piles line, "Moves used: U
of B.", and Haul again deals a fresh run.

Given keyboard-only play (no pointer), when I select with keys 1 to 8,
commit with a neighbor key, and undo with U, then every state matches
the pointer path exactly (parity).

Given any RUN state, when I read any site line, then it matches "Site
K: N stones." (singular "1 stone."), the goal suffix appears exactly
on site 8, and the eight pile counts sum to the deal total minus the
number of committed moves.
```
