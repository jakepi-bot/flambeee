# Story 239: STOW, the sixteenth game (Session 95, P0)

**Status:** Ready for development (Session 95, 2026-12-18).
**Author:** Quinn, Business Analyst.
**Priority:** P0, user-visible.
**Assigned to:** **Riven** (frontend, single file build).
**Files touched:** `website/games/stow.html` (new, the only served byte this story adds).
**Depends on:** `flambeee-team/design-handoff.md` Session 95 (Rook, binding, section 1, subsections 1.1 through 1.11); `flambeee-team/session-plan.md` Session 95 (jakebot ruling A, scope decision item 1); decision `docs/design-decisions/027-session95-game16.md`.
**Contract file-name note:** Rook's contract section 4.1 names this file `239-stow-the-sixteenth-game-session95.md`; the Session 95 task list names it `239-stow-game16-session95.md`. Content is identical either way and the naming variance is recorded in Story 242 and in `flambeee-team/requirements-handoff.md`. The contract wins on content.

## Summary

Session 95 ships game 16 under jakebot ruling A: one self-contained `website/games/stow.html` holding a genuinely original, untimed spatial packing puzzle. The player packs a dealt sequence of 14 polyomino pieces into a 6 by 5 hold, one piece at a time: ROTATE or R to turn the piece, tap a square to set it down at that anchor. Filling a row clears it, cells above stay put, there is no gravity, no clock, no memory phase and no hidden payoff. The run ends "All stowed." when all 14 pieces land or "No room." when the current piece fits nowhere. Score is placement points plus row-clear points, exact integer arithmetic, deterministic from a seed. Two verbs (rotate, place), full information, zero timing. The falsification test against the 15 shipped games and the 2026 market-scan breakouts passed in writing in the contract section 0; the nearest ancestors are named honestly as free-placement polyomino packing puzzles and, at a greater distance, Tetris.

## Scope / functional requirements

FR-1 (file shape, exact). One self-contained `website/games/stow.html`. Zero dependencies, zero network after load, no account. One storage key only (`flambeee-stow-best`, the mechanic needs a best score). All chrome buttons at least 44 px on the short axis. Zero horizontal overflow at 375x667 and 320x568. Deterministic seeded probe `window.__stow` with a pure `expert(seed)`. No timers run in any state; `visibilitychange` is a no-op.

FR-2 (states, exact, contract section 1.1). States `TITLE`, `RUN`, `END`. One screen, like the roster.

| From | Input | To | Effect |
|---|---|---|---|
| TITLE | START tap/click, Space, Enter | RUN | Deal 14 pieces from the boot seed. Present piece 1 at orientation 0, anchor bottom-left cell (0, ROWS-1-bh). Score 0, placed 0, clears 0. |
| RUN | Tap/click a board cell (the anchor cell) | RUN or END | If the piece at that anchor is fully in board and on empty cells: write cells, score += PTS_CELL per cell, clear every full row, score += PTS_CLEAR per cleared row, placed += 1. Then: if placed == PIECES, END (full). Else if next piece fits nowhere in any orientation at any anchor, END (stuck). Else present next piece orientation 0, anchor bottom-left. If illegal (off-board or overlap): nothing changes except the status line reads `No fit there.` |
| RUN | ROTATE tap/click, R key | RUN | Orientation advances to the next distinct rotation (wrapping). Anchor is kept, then clamped into the board: `ax = min(ax, COLS-bw)`, `ay = min(ay, ROWS-bh)` for the new bounding box. If the piece then overlaps filled cells, no ghost is drawn and the status line reads `No fit there. Rotate or tap another square.` Rotate never scores and never ends a run. |
| RUN | Arrow keys | RUN | Move the anchor 1 cell (Left/Right/Up/Down), clamped to the legal anchor range for the current orientation. No other effect. |
| RUN | Space or Enter | RUN | Place at the current anchor (same rule as tap). `e.repeat` ignored, so a held key places exactly once. |
| RUN | Any tap on a filled or off-piece cell | RUN | Re-anchor only if the tapped cell is a legal anchor for placement. Tapping a filled cell still re-anchors if placement there is legal for the shape cells (cells may extend over empty neighbors); placement legality is judged on shape cells, not on the anchor cell alone. If illegal: status `No fit there.`, board and score unchanged. |
| END | AGAIN tap/click, Space, Enter | RUN | Fresh run from the same boot seed (same 14 pieces, same order). Score, placed, clears reset. Best record kept. |
| RUN | Second finger tap | RUN | Ignored if within ANIM_MS of the last accepted placement (commit guard, FR-5). Outside the guard, treated as a normal tap. |

FR-3 (input plumbing, exact, contract section 1.1; precedents SALTLINE push guard, GAVEL keydown):
- One `keydown` listener. Game keys (arrows, R, Space, Enter) call `preventDefault()` in every state so the page never scrolls. `e.repeat` returns immediately. Ctrl/Meta/Alt-modified keys are ignored entirely.
- Every button calls `blur()` on `pointerdown`, so a focused ROTATE or AGAIN button can never receive a synthetic Space/Enter click on top of the keydown path (one press, one action, the SALTLINE rule).
- Placement commits on the `click` event (tap and mouse alike). Cells use `touch-action: manipulation`. There is no press-and-hold anywhere, so `pointercancel` needs no handling and there is no press state to lose.
- `visibilitychange` is a no-op: RUN has no clock, nothing freezes, nothing is scored by wall time.

FR-4 (board, pieces, placement geometry, exact, contract section 1.2):
- Hold: COLS = 6 columns (x 0..5, left to right), ROWS = 5 rows (y 0..4, top to bottom). Internal logical grid only; rendering is CSS.
- Piece: a polyomino given as cells `[x, y]` relative to its anchor (the shape's minimum-x, minimum-y corner cell in that orientation). The nine shapes, canonical orientation 0 coordinates:

| Name | Cells (canonical) | Cell count | Distinct rotations |
|---|---|---|---|
| I3 | (0,0) (1,0) (2,0) | 3 | 2 |
| V3 | (0,0) (0,1) (1,1) | 3 | 4 |
| I4 | (0,0) (1,0) (2,0) (3,0) | 4 | 2 |
| O | (0,0) (1,0) (0,1) (1,1) | 4 | 1 |
| T | (0,0) (1,0) (2,0) (1,1) | 4 | 4 |
| S | (1,0) (2,0) (0,1) (1,1) | 4 | 2 |
| Z | (0,0) (1,0) (1,1) (2,1) | 4 | 2 |
| L | (0,0) (0,1) (0,2) (1,2) | 4 | 4 |
| J | (1,0) (1,1) (1,2) (0,2) | 4 | 4 |

- Rotation rule (exact, shared by live play, expert, mirror): rotate the cell list by `(x, y) -> (y, -x)`, then normalize by subtracting the minimum x and minimum y. Distinct rotations are collected in generation order (0, 90, 180, 270 degrees), duplicates removed keeping the first. Orientation indices refer to this deduped list. ROTATE on O does nothing (list length 1) and is still a legal input.
- Placement legality: for every shape cell, `0 <= ax+x < COLS`, `0 <= ay+y < ROWS`, and the board cell is empty. Anchors outside the board are illegal by construction because shape cells must be in board.
- Row clear: after a placement, every row with all 6 cells filled is emptied in place. Cells above a cleared row do not fall. One placement can clear at most 2 rows on this board; the code clears however many rows are full, with no cap needed.
- Stuck check: before presenting each new piece (and only then), test all distinct orientations at all anchors. If no legal placement exists, the run ends stuck immediately. Piece 1 can never be stuck (every shape fits an empty 6x5 hold).

FR-5 (formulas with units, exact, contract section 1.3):

| Quantity | Formula | Units |
|---|---|---|
| Placement points | `PTS_CELL x cells_in_piece` (30 for 3-cell pieces, 40 for 4-cell) | points per placement |
| Clear points | `PTS_CLEAR x rows_cleared_by_this_placement` (150 per row) | points per placement |
| Score | `10 x total_cells_placed + 150 x total_rows_cleared` cumulative | points, integer |
| Run length | Exactly PIECES (14) placements if never stuck | pieces |
| One clear vs placement | 150 points = 3.75 four-cell placements at PTS_CELL 10 | points ratio |
| Theoretical max score | Cells dealt per run: 42 to 56 cells; clears at most floor(cells placed / 6) rows if every placed cell survives to a clear, less with stranded cells. Observed expert maximum over seeds 1..2000: 1900 | points |
| Time per move | No budget. No timer exists. | seconds, unbounded |
| Commit guard | ANIM_MS = 120 ms lockout on placement inputs only, after an accepted placement | ms |
| Clear animation | Cleared cells are drawn cleared from the next frame; no staged timeline. ANIM_MS is the input guard only, not a visual delay. | ms |

Score is exact integer arithmetic. No randomness enters scoring. Commit guard: after an accepted placement, tap/click/Space/Enter placement inputs are ignored for ANIM_MS (120 ms default). This covers double-fire from excited double-taps and focused-button Space activation. Rotate and arrow inputs are not guarded (they cannot score).

FR-6 (seeded randomness, exact, contract section 1.4). Canonical mulberry32, copied from the GAVEL precedent (every intermediate op wraps to 32 bits):

```js
function mulberry32(a) {
  return function () {
    a |= 0; a = a + 0x6D2B79F5 | 0;
    var t = Math.imul(a ^ a >>> 15, 1 | a);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
}
```

- Deal: one `rng()` draw per piece, 14 draws in order. Draw `r` selects from the weighted bag: `bag[floor(r * bag.length)]` clamped to the last index. Bag order is fixed: I3, I3, V3, I4, O, O, T, T, S, Z, L, J (weights W_I3 2, W_V3 1, W_I4 1, W_O 2, W_T 2, W_S 1, W_Z 1, W_L 1, W_J 1; bag size 12). Easy pieces (I3, O) are double-weighted so a first run is forgiving; S and Z keep weight 1 because they are the hard fits.
- Seed source: `?seed=N` harness path first (regex `/[?&]seed=(-?\d+)/`, `parseInt(N, 10) | 0`, negative seeds legal), else live path `(Date.now() | 0)`. The seed is read once at boot. AGAIN re-deals the same sequence (deterministic replay, the GAVEL rule). A reload with no `?seed=` deals a fresh sequence.
- Deterministic pinning: `derivePieces(seed)` is a pure function of the seed and the CONFIG weights. The Python mirror in `dev/stow-proof.py` transcribes mulberry32 bit-exactly (32-bit masking on every op) and must reproduce the pinned deals.

Pinned deals (14 pieces each, defaults):
- seed 7: I3, I3, J, S, T, O, O, V3, T, S, I4, I3, Z, T
- seed 42: T, O, L, S, V3, T, I4, T, L, O, V3, L, S, I4
- seed 1371: Z, L, I3, L, I4, T, I3, I4, T, Z, V3, L, I3, O

(Canonical mulberry32 deals, confirmed by the proof harness and design review ruling a. The original draft's seed 42 and 1371 lists were errata; the pinned expert vectors are unchanged.)

FR-7 (`window.__stow` probe, exact, contract section 1.5). Gameplay-neutral (precedents `window.__gavel`, `window.__trivet`). Read-only except `expert`. Version 1.

| Member | Returns |
|---|---|
| `version` | `1` |
| `config()` | Object with all 15 numeric CONFIG keys plus `BEST_KEY` |
| `bounds()` | `{ config, min, max }` (CONFIG, CONFIG_MIN, CONFIG_MAX references, the GAVEL Session 91 shape) |
| `state()` | `'TITLE'` or `'RUN'` or `'END'` |
| `board()` | Copy of the hold: array of 5 strings length 6 over `'0'`/`'1'`, row 0 top. Fresh copy per call; mutating it changes nothing. |
| `piece()` | `{ name, orient, cells: [[x,y],...] }` for the current piece in RUN, else `null`. `cells` are the rotated, normalized shape cells. |
| `score()` | Current score (points, integer) |
| `placed()` | Pieces placed this run (0..14) |
| `clears()` | Rows cleared this run |
| `best()` | Sanitized stored best (0 when no record) |
| `expert(seed)` | Pure deterministic expert run (below). Never reads or writes live state. |

Pure expert policy (binding; this exact order, lexicographic, no weights): enumerate every legal `(orientation, ax, ay)` in loop order orientation ascending, then ay ascending, then ax ascending. For each, apply the placement and the row clear on a copy, then score the tuple `(clears_this_move, rowsum_after, minus_gaps_after, ay, minus_ax, minus_orient)` where `rowsum_after` is the sum of y over all filled cells after the clear (packing low is good, so higher rowsum wins) and `gaps_after` counts empty cells with a filled cell somewhere above them in the same column after the clear (stranded holes are bad, so fewer wins). Keep the first placement whose tuple is strictly greater than the best so far. If no placement is legal, the expert run ends stuck at once. This is the policy the balance numbers in FR-10 were measured with; changing any tie-break changes the pinned vectors and fails the proof.

`expert(seed)` returns `{ seed, score, placed, clears, full, pieces, moves }` where `pieces` is the 14 dealt names and `moves` is one record per placement: `{ piece, orient, ax, ay, clears, scoreAfter }`.

Pinned expert vectors (defaults; the harness must reproduce these exactly, score / placed / clears / full):
- expert(7) = 820 / 10 / 3 / false (stuck on piece 11)
- expert(42) = 650 / 9 / 2 / false (stuck on piece 10)
- expert(1371) = 1570 / 14 / 7 / true

FR-8 (storage, exact, contract section 1.6). The mechanic needs a best score, so exactly one key exists: `flambeee-stow-best`, value `JSON.stringify(integer)`.
- Sanitizer (GAVEL shape, binding): a number or numeric string that is a finite integer in [0, 99999999] is accepted; anything else (negative, fractional, NaN, Infinity, null, absent, corrupt JSON) reads as 0.
- One shared predicate `hasBest()` (`loadBest() > 0`) drives every display: HUD shows `Best N` with a record, `Best -` without. END shows `Best score: N.` with a record, `No best score yet.` without. No display ever prints a fabricated 0 as a record (the Session 91 GAVEL defect does not recur).
- Write rule: at END only, `saveBestIfBeats(score)` writes when the closing score strictly beats the stored best. Mid-run scores never write.
- Denial: every storage access is try/catch-wrapped, silent on exception. An in-memory `memBest` fallback keeps the session display correct when storage is blocked. Blocked storage never shows an error and never blocks play.
- Zero other storage. No play counter (STOW's run is short and replayable; the GAVEL precedent of best-only stands).

FR-9 (CONFIG tuning table, exact, contract section 1.7). Single location for every number: one `CONFIG` block at the top of the script in `website/games/stow.html`, plus `CONFIG_MIN` and `CONFIG_MAX` blocks immediately after it (the Session 91 GAVEL shape: 15 numeric keys in all three objects, `BEST_KEY` string excluded from MIN/MAX, exposed via `bounds()`). Devs tune numbers only there. 16 CONFIG keys total, 15 numeric plus `BEST_KEY`. (Corrected at release per design review ruling b; the tuning table below is the contract.)

| Name | Default | Min | Max | Unit / meaning |
|---|---|---|---|---|
| COLS | 6 | 4 | 8 | columns (cells) |
| ROWS | 5 | 4 | 8 | rows (cells) |
| PIECES | 14 | 10 | 18 | pieces per run |
| PTS_CELL | 10 | 5 | 20 | points per placed cell |
| PTS_CLEAR | 150 | 50 | 300 | points per cleared row |
| ANIM_MS | 120 | 0 | 240 | ms placement-input guard after a commit |
| W_I3 | 2 | 0 | 4 | bag weight, I3 |
| W_V3 | 1 | 0 | 3 | bag weight, V3 |
| W_I4 | 1 | 0 | 3 | bag weight, I4 |
| W_O | 2 | 0 | 4 | bag weight, O |
| W_T | 2 | 0 | 4 | bag weight, T |
| W_S | 1 | 0 | 3 | bag weight, S |
| W_Z | 1 | 0 | 3 | bag weight, Z |
| W_L | 1 | 0 | 3 | bag weight, L |
| W_J | 1 | 0 | 3 | bag weight, J |
| BEST_KEY | `'flambeee-stow-best'` | n/a (string) | n/a (string) | the one storage key |

Derived, not constants: bag size 12 (sum of weights); rowsum maximum 60 (6 columns x (0+1+2+3+4)); per-piece points 30 or 40 at defaults.

FR-10 (layout, chrome, readable states, exact, contract section 1.7 tail). Board pixel size is layout, not tuning: the hold renders at `min(288px, 100% of content width)` wide with square cells (48 px cells at 288 px), so the full board (288 x 240 px) fits the 320x568 content box (288 px) with zero slack to spare. Palette owns colors and type; Riven owns the CSS that realizes these sizes. Readable states Palette must be able to render distinctly without color alone: filled cell, current-piece ghost at the anchor (legal), and the just-cleared row transition. The piece tray shows the current piece name and its cells; ghost on the board is the placement preview. Text must never be the only carrier of legality (ghost cells occupy board squares). When the anchor is illegal there is no ghost, so legality is readable from the board alone.

FR-11 (balance rationale and simulation plan, exact, contract section 1.8). Measured with an independent Python mirror of sections 1.2 to 1.5 (mulberry32 bit-exact, same bag, same rotations, same expert tuple), seeds 1..2000, defaults. The dev harness (Story 241) re-runs this simulation as its pure-vector leg; thresholds below are pass gates with margin under the measured values.

| Policy | Full-run rate | Mean score | Median | SD | Min | Max | Mean clears |
|---|---|---|---|---|---|---|---|
| Expert (FR-7) | 0.617 | 1257.8 | 1420 | 426.8 | 160 | 1900 | 5.31 |
| First-fit scan (first legal placement, ay then ax then orient) | 0.320 | 937.8 | 980 | n/a | n/a | n/a | n/a |
| Random legal placement (mulberry32(seed xor 0x9E3779B9), index into placement list enumerated orient-major, ay, ax) | 0.031 | 422.4 | 360 | 310.8 | 100 | 1590 | 1.12 |

Pass thresholds (seeds 1..2000, harness mirror):
- Expert full-run rate >= 0.50 (measured 0.617).
- Expert mean score >= 1100 (measured 1257.8); expert median >= 1200 (measured 1420).
- Skill separation: expert mean minus random mean >= 500 (measured 835.4).
- Gradient order: random mean < first-fit mean < expert mean (measured 422.4 < 937.8 < 1257.8).
- Random full-run rate <= 0.10 (measured 0.031) and random mean <= 600 (measured 422.4).
- Expert minimum score >= 100 over seeds 1..2000 (measured 160), and every seed places at least 2 pieces.
- First piece fits on an empty hold for 2000/2000 seeds (true by construction; asserted anyway).

Rationale in one line: weights double the easy shapes so a first run survives to a first row clear; 14 pieces on a 30-cell hold with row clears returning about 5 rows to the pool under expert play (measured 5.31 mean clears) keeps the expert ending more often full than stuck; and one row clear (150 points, worth 3.75 four-cell placements at PTS_CELL 10) makes the player pack toward completed rows rather than merely avoiding stuck shapes.

FR-12 (edge cases and failure modes, exact, contract section 1.9):
- Illegal tap (off-board cells or overlap): no board change, no score change, no placed change; status line reads `No fit there. Rotate or tap another square.` The piece, orientation, and anchor are unchanged.
- Rotate at a clamped anchor onto filled cells: orientation changes, anchor clamps into board, ghost hidden, status reads `No fit there. Rotate or tap another square.` Nothing is committed by rotating.
- ROTATE on O (1 distinct rotation): orientation stays 0, anchor unchanged, no message. Legal no-op.
- Double-tap / second finger inside ANIM_MS after a commit: ignored entirely (no second placement, no message).
- Held Space (auto-repeat): `e.repeat` ignored; exactly one placement.
- Focused-button Space: buttons blur on pointerdown; the keydown path is the only Space path. One press, one action.
- Ctrl/Cmd/Alt + game key: ignored (no preventDefault needed; browser shortcuts keep working).
- Stuck detection runs only at piece presentation. A player can never be shown a piece that fits nowhere: END (stuck) replaces presentation.
- Full-board edge: a placement that fills the last row and completes PIECES ends the run full even if the clear empties rows. Full beats stuck; both cannot apply after the final piece.
- Reload mid-run: nothing persists except best. Reload restarts at TITLE with a fresh live seed (or the same `?seed=`). No partial run is saved.
- Blocked or corrupt storage: sanitizer reads 0; writes fail silent into memBest; END copy uses the `hasBest()` predicate; zero console errors.
- Resize during RUN: board reflows by CSS; logical state untouched.
- 320x568: content width 288 px equals the board cap; cells 48 px. Zero horizontal overflow in TITLE, RUN, END.
- Longest status strings fit the 288 px content box at the roster's smallest type; `No fit there. Rotate or tap another square.` wraps to two lines without overflow (wrapping is acceptable; horizontal scrolling is not).

## BDD scenarios

**Scenario 1: TITLE boots clean.**
Given the game page loads at 1280x800, when the player reads TITLE, then the heading reads `STOW`, the instruction says fourteen pieces fill one small hold, and START is visible at least 44 px tall.

**Scenario 2: START enters RUN.**
Given TITLE, when the player taps START, then RUN shows an empty 6 by 5 hold, the first piece's ghost in the bottom-left, Score 0, Piece 1/14, and Best - on a fresh profile. Given TITLE, when the player presses Space instead, then the same RUN appears.

**Scenario 3: Placement scores exactly.**
Given RUN with a piece showing, when the player taps a square where the piece fits, then the piece cells fill, score rises by exactly 30 for a 3-cell piece or exactly 40 for a 4-cell piece, placed rises by exactly 1, and the next piece appears at orientation 0 with its ghost bottom-left.

**Scenario 4: Illegal placement changes nothing.**
Given RUN, when the player taps a square where the piece overlaps or hangs off the hold, then the board, score, and placed count are unchanged and the status line reads `No fit there.`

**Scenario 5: ROTATE cycles distinct rotations.**
Given RUN with a T piece, when the player taps ROTATE once per distinct rotation, then the ghost orientation cycles through 4 orientations and back to the first. Given RUN with an O piece, when the player taps ROTATE, then orientation stays 0, the anchor is unchanged, and no message appears.

**Scenario 6: Row clear scores 150 plus placement points.**
Given RUN, when the player completes a full row of 6, then those 6 cells empty in place, cells above do not fall, clears rises by 1, and score rises by exactly 150 plus the placement points of that move.

**Scenario 7: Full run ends "All stowed." at the pinned score.**
Given `?seed=1371` and expert placements driven by tap, when 14 pieces are placed, then END reads `All stowed.` with Score 1570, Placed 14 of 14, and AGAIN visible.

**Scenario 8: Stuck run ends "No room." at the pinned score.**
Given `?seed=7` played with expert placements, when piece 11 fits nowhere, then END reads `No room.` with Score 820 and Placed 10 of 14, and the player is never shown a piece that cannot be placed.

**Scenario 9: AGAIN replays the same deal.**
Given END on `?seed=7`, when the player taps AGAIN, then a fresh RUN deals the same 14 pieces in the same order as the run that just ended, with score, placed, and clears reset to 0.

**Scenario 10: Best score never fabricates a zero.**
Given a stored best of 500, when a run ends at 400, then END reads `Best score: 500.` Given no stored best, when a run ends, then END reads `No best score yet.` and never `Best score: 0.`

**Scenario 11: Blocked storage stays silent.**
Given storage blocked, when a run ends with a new best, then no error appears, END shows the new best from memory, and a reload shows `Best -`.

**Scenario 12: Corrupt storage sanitizes to 0.**
Given stored values that are negative, fractional, string garbage, or huge, when `best()` is read, then each sanitizes to 0 and the HUD shows `Best -`.

**Scenario 13: Chrome and overflow hold at both phone viewports.**
Given 375x667 and 320x568 in TITLE, RUN, and END, when measured, then horizontal overflow is 0 px and START, ROTATE, and AGAIN measure at least 44 px on the short axis.

**Scenario 14: Commit guard stops double fire.**
Given RUN, when the player holds Space down, then exactly one placement commits. Given RUN, when the player double-taps two squares quickly, then at most one placement commits inside 120 ms, and a second finger tap inside the guard is ignored.

**Scenario 15: Arrow keys move the anchor only.**
Given RUN, when the player presses an arrow key, then the anchor moves 1 cell clamped to the legal range for the current orientation, with no score, no placement, and no page scroll.

**Scenario 16: Probe and pinned vectors are exact.**
Given `window.__stow` in the console, when `expert(7)`, `expert(42)`, and `expert(1371)` are called, then they return 820/10/3/false, 650/9/2/false, and 1570/14/7/true with the full move lists and the three pinned deals matching FR-6, before any visual polish is claimed.

**Scenario 17: Zero network after load.**
Given the page loaded, when the network is cut, then the full run still plays and no fetch, XHR, WebSocket, beacon, or external URL exists in the file outside the stripped head meta block.

## Acceptance criteria

- **AC-1.** `website/games/stow.html` exists as one self-contained file: 0 dependencies, 0 network after load, 0 accounts, 1 storage key (`flambeee-stow-best`), 0 timers in any state.
- **AC-2.** States are exactly TITLE, RUN, END with the eight transition rows of FR-2 implemented verbatim, including the commit guard (ANIM_MS 120 ms on placement inputs only), the arrow-key anchor move, Space/Enter placement with `e.repeat` ignored, and AGAIN re-dealing the boot seed.
- **AC-3.** Geometry: COLS 6, ROWS 5, the nine shapes with the canonical cells in FR-4, rotation by `(x, y) -> (y, -x)` then normalize, dedupe keeping the first, placement legality on shape cells, in-place row clear with no gravity, and the stuck check run only at piece presentation.
- **AC-4.** Scoring is exact integer arithmetic: PTS_CELL 10 per cell (30 or 40 per piece), PTS_CLEAR 150 per cleared row, score = `10 x total_cells_placed + 150 x total_rows_cleared`, no randomness in scoring.
- **AC-5.** CONFIG block at the top of the script carries all 16 keys with the defaults, mins, and maxes of FR-9; `CONFIG_MIN` and `CONFIG_MAX` cover exactly the 15 numeric keys with min <= default <= max; `BEST_KEY` is excluded from MIN/MAX; nothing is hardcoded outside this single location.
- **AC-6.** `window.__stow` exposes exactly the 11 members of FR-7 at version 1; `board()` returns a fresh copy each call; `expert(seed)` is pure (no DOM, no storage, no wall time) and reproduces the three pinned vectors and the three pinned deals exactly.
- **AC-7.** Storage: sanitizer accepts finite integers in [0, 99999999] and reads everything else as 0; writes happen at END only when the closing score strictly beats the stored best; all access try/catch-wrapped with an in-memory fallback; no display ever prints `Best score: 0.`; zero other storage keys and no play counter.
- **AC-8.** Chrome and layout: every chrome button at least 44 px on the short axis; zero horizontal overflow at 375x667 and 320x568 in all three states; board renders at `min(288px, 100%)` with 48 px cells (288 x 240 px); the longest status string wraps without horizontal scrolling.
- **AC-9.** Balance gates from FR-11 hold over seeds 1..2000 in the Story 241 mirror: expert full-run rate >= 0.50, expert mean >= 1100, expert median >= 1200, expert minus random >= 500, gradient order random < first-fit < expert, random full-run <= 0.10, random mean <= 600, expert minimum >= 100, first piece fits 2000/2000.
- **AC-10.** Fidelity: the built artifact passes Rook's design review for mechanic fidelity (a Rook blocking finding means no merge); Scout verifies every BDD scenario above against the live page; no reskin of any of the 15 shipped games and no banned pattern (no press duration, no numeric input).
- **AC-11.** Verification plan: 3 pinned expert vectors reproduced from the page probe; 3 pinned deals reproduced; 1 full real-browser run at 1280x800 and one at 375x667 plus a 320x568 overflow sweep; 1 blocked-storage run; 1 corrupt-storage sweep; 0 post-load requests; 0 console/page errors. Any single miss = not green.
- **AC-12.** Culture and scope: plain punctuation, exact numbers, no em dashes, no invented figures; zero bytes outside `website/games/stow.html` for this story (Story 240 owns the hub and cache, Story 241 owns `dev/`, Story 242 owns docs).

## Design acceptance criteria (Rook, observable BDD, contract section 1.11, kept separate)

These are Rook's design acceptance criteria from contract section 1.11, copied as observable scenarios. They are distinct from the functional criteria above. Rook reviews the build against these; Scout turns them into test cases.

- Given the game page loads at 1280x800, when the player reads TITLE, then the heading reads `STOW`, the instruction says fourteen pieces fill one small hold, and START is visible at least 44 px tall.
- Given TITLE, when the player taps START (and separately, presses Space), then RUN shows an empty 6 by 5 hold, the first piece's ghost in the bottom-left, Score 0, Piece 1/14, and Best - on a fresh profile.
- Given RUN with a piece showing, when the player taps a square where the piece fits, then the piece cells fill, score rises by exactly 30 (3-cell) or 40 (4-cell), placed rises by exactly 1, and the next piece appears.
- Given RUN, when the player taps a square where the piece overlaps or hangs off the hold, then the board, score, and placed count are unchanged and the status line reads `No fit there.`
- Given RUN, when the player taps ROTATE once per distinct rotation of a T piece, then the ghost orientation cycles through 4 orientations and back; for an O piece ROTATE changes nothing.
- Given RUN, when the player completes a full row of 6, then those 6 cells empty, clears rises by 1, and score rises by exactly 150 plus the placement points of that move.
- Given `?seed=1371` and expert placements driven by tap, when 14 pieces are placed, then END reads `All stowed.` with Score 1570 and AGAIN visible.
- Given `?seed=7` played with expert placements, when piece 11 fits nowhere, then END reads `No room.` with Score 820 and Placed 10 of 14.
- Given END, when the player taps AGAIN, then a fresh RUN deals the same 14 pieces in the same order as the run that just ended (same `?seed=`).
- Given a stored best of 500, when a run ends at 400, then END still reads `Best score: 500.` Given no stored best, when a run ends, then END reads `No best score yet.` and never `Best score: 0.`
- Given storage blocked, when a run ends with a new best, then no error appears, END shows the new best from memory, and a reload shows `Best -`.
- Given 375x667 and 320x568 in TITLE, RUN, and END, when measured, then horizontal overflow is 0 px and START, ROTATE, and AGAIN measure at least 44 px on the short axis.
- Given RUN, when the player holds Space down, then exactly one placement commits. Given RUN, when the player double-taps two squares quickly, then at most one placement commits inside 120 ms.

## Plan B (binding, contract section 1.10, cut order)

If the full contract cannot be built in one dev wave, cut in this order and nothing else:
1. The stranded-holes term of the expert tuple (`gaps_after`) drops to a constant 0. The expert weakens; the pinned vectors and thresholds in FR-11 must be re-measured and re-pinned in the same PR, never silently reused.
2. Arrow-key anchor movement drops (tap-to-place and rotate remain). Keyboard parity then rests on Space/Enter placement at the default anchor plus rotate, which is weaker but playable.
3. V3 drops from the bag (weights renormalize to 11; deals re-pinned).

Never cut: tap-to-place, rotate, row clear, stuck and full ENDs, the commit guard, the single sanitized best key with `hasBest()` copy, the `window.__stow` probe with pure `expert(seed)`, 44 px chrome, or zero overflow at 375x667 and 320x568. If the expert cannot be built pure, the story does not ship; a live-only score is not a Plan B.

## Dependencies and collision notes

- Stories 239 and 240 ship in one dev PR (Riven) with one cache bump (53 to 54, precache 28 to 29). The game file alone does not merge without its card and cache lines.
- Story 241 (Kai) verifies 239 and 240: `dev/stow-proof.py` plus the roster pin sweep. It may land in the same PR or a parallel PR, but it must be able to verify both.
- Story 242 (Quinn) is docs-only and rides the one Session 95 docs PR with decision 027 and the four Wave 1 market artifacts; the parent merges it before the 01:55 dev wave.
- No shared file collision: 239 touches only `website/games/stow.html`. `website/index.html`, `website/sw.js`, `website/sitemap.xml`, and `website/assets/` belong to Story 240; `dev/` belongs to Story 241.
- Contract is binding: if a story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing (contract section 4.5); flag the discrepancy to Rook before the PR opens.
- Palette owns colors, type, and decoration; this story owns only behavior and the readable-state requirements.

## Out of scope (explicit)

OUT OF SCOPE: no hub card, hero line, screenshot asset, sitemap line, or cache bump (Story 240); no proof harness or roster pins (Story 241); no docs or decision record (Story 242); no GAME_ORDER, modal, DAILY_ORDER, or Play-today change; no share line; no play counter; no second storage key; no seventh app and no Apps work; no FPS or controller work; no distribution action of any kind; no traffic-zero interpretation before 2026-12-31; no changes to the 15 shipped games or the 6 apps; no Session 94 carried-item fixes; no cron or config change; no release, tag, blog, post, or deploy by this story.

## Files touched

- New: `website/games/stow.html` (the complete game: one CONFIG block plus CONFIG_MIN/CONFIG_MAX at the top of the script, canonical mulberry32, `window.__stow` probe with pure `expert(seed)`, single sanitized best key).
- No other file is touched by this story. Rook reviews the built artifact for mechanic fidelity, never code style.

## Proof required in the dev record

PROOF: `dev/stow-proof.py` (Story 241) exits 0 on merged main with legs A, B, C, D PASS and 0 FAIL; the red anchor against `5f4509f` exits 2 naming the pre-fix findings; the three pinned deals and three pinned expert vectors (820/10/3, 650/9/2, 1570/14/7) reproduce from the page probe; the seeds 1..2000 balance gates in FR-11 hold in the mirror; zero horizontal overflow at 375x667 and 320x568; START/ROTATE/AGAIN at least 44 px short axis; 0 post-load requests; 0 console and page errors. Rook's design review is APPROVED with zero blocking findings before release; Scout GO on the merged artifact.
