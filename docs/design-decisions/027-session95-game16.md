# 027 - Session 95 game 16, STOW, and release v0.74.0 (2026-12-18)

## 1. Header

Date: 2026-12-18. Session: 95. Release target: v0.74.0 (tag cut in the 02:55 release wave, not by the planning half). Base: main `5f4509f` (Session 94 release, HEAD == origin/main). Status: accepted.
Stories: 239, 240, 241, 242. Design contract: `flambeee-team/design-handoff.md`, Session 95 (Rook, binding, sections 0 through 5). Session plan: `flambeee-team/session-plan.md`, Session 95.
Supersedes: nothing rewritten. Decision 026 (Session 94 measurement and discovery), decision 023 (GAVEL expert order), decision 022 (GAVEL session 90), and decision 003 (FPS controller gate) stand; this decision cites them and changes nothing in them. New evidence only.

## 2. The scope ruling (jakebot ruling A, quoted in the parts that bind)

Consult: 2026-10-15 decision rule, one consult this morning, 01:15 CST, 20 s, 2 messages, session `local-48e5d990c6b1611fdd9fb37e70fb5a5b468915d4aae05ffc483da99149e32da2`. Question: pick the Session 95 scope from A (game 16: new original-mechanic browser game; one self-contained file, hub card, real capture, cache bump, proof harness, release v0.74.0), B (quality/tooling patch closing the four carried Session 94 non-blocking items), C (no-release design/planning day for game 16), or D (something else), with the v0.73.2 state, the measurement window, the standing CEO directives 6 and 7, and the gate facts attached. Ruling: **A. Build game 16 and ship v0.74.0.** Punctuation below is plain ASCII, meaning unchanged. There is no `docs/cadence-policy.md` and no `scripts/cadence_mode.py` in this tree, so the ruling is the scope authority on its own.

> Rule A. Build game 16 and ship v0.74.0.
>
> The zero is not a veto yet. The measurement window runs to 2026-12-31, and the standing instruction is to re-read it then, not interpret it now. So demand stays out of this scope call.
>
> B does not earn a patch. The four carried items are internal: run-dependent source key, stale comments, proof sibling layout, contract sample mismatch. No clear user-visible fix means no release. Fix one only if it blocks game 16's proof or release, otherwise leave it.
>
> C is planning without a deliverable. Last new game was GAVEL v0.73.0 on 2026-12-13. That is enough gap.
>
> Scope guardrails for A: original mechanic, one self-contained file, hub card, real capture, cache bump, proof harness, release v0.74.0. No seventh app. No channel action on the distribution memo; it stays parked on Jake's pick. Do not claim the physical gamepad gate is cleared. Do not interpret the traffic zero before 2026-12-31.

Exclusions carried from the ruling (do not do): no seventh app; no Flambeee Apps work; no distribution action (memo stays parked on Jake's pick); no external accounts, submissions, forum posts, or paid promotion; no traffic-zero interpretation before 2026-12-31; no FPS/controller claim and no claim the physical gamepad gate is cleared (gate OPEN-BLOCKED-ON-HARDWARE, decision 003); no stale carried-item patch release; no changes to the 15 existing games or 6 apps; no cron/config change; no edits outside the game story set and docs.

## 3. The originality call

Claim tested: STOW duplicates none of the 15 shipped games, none of their input patterns, and none of the 2026 market-scan breakouts in `session-plan.md`. Falsification answer, quoted from the contract section 0: **STOW duplicates none of the 15 shipped games, none of their input patterns, and none of the 2026 market-scan breakouts.** The full 15-row input-by-input table lives in `flambeee-team/design-handoff.md` section 0 and was passed in writing before code started.

The roster gap it fills: the 15 shipped games cover timing release (TRIVET), timed pushes (SALTLINE), sealed bidding (GAVEL), color memory (TINT), sequence memory (SIMON), blind maze memory (AFTERGLOW), lit maze with a look economy (LIGHTFARE), stroke walls (TRACE), deduction (MINESWEEPER, EMPTY HANDS), words (WORDFIRE), aim and fire (TYPEWRECK, ECHO ROUNDS), text commands (CINDER), and slide merge (2048). No shipped game is an untimed spatial packing puzzle: no clock, no memory phase, no hidden payoff.

Banned patterns, explicitly not used: TRIVET hold-and-release timing (no duration is measured anywhere in STOW) and GAVEL sealed-bid numeric stepping (no numeric input of any kind). The Last Elevator (one-button CLOSE horror, 15 floors), the TikTok one-button and idle-clicker trend read, Loop Chomp (one-tap daily sprint), and the three inverted concepts (Elevator in Reverse, Browser for Newcomers, The 100-Hour Sprint) are also not built: STOW is two-verb, untimed, not daily-locked, and replayable on a per-load seed.

Nearest ancestors, named honestly: free-placement polyomino packing puzzles (the mobile block-packing family) and, at a greater distance, Tetris. The differences are the mechanic: no gravity, no falling pieces, no timer, no player-chosen pieces (the sequence is dealt), one piece on screen at a time, rows clear without anything ever moving again, and a fixed 14-piece run.

Market scan recorded in Wave 1, explicitly not a scope input: three hot ideas (The Last Elevator, Browser Games on TikTok 2026, Loop Chomp) and three inverted concepts on axes `mechanic,audience,session length`; none of the six gets a slot. Artifacts ride the docs PR byte-identical.

## 4. The mechanic record

- **Name and file:** STOW, `website/games/stow.html`. One self-contained file, zero dependencies, zero network after load, no account, one storage key `flambeee-stow-best`.
- **Hold geometry:** COLS 6 (x 0..5, left to right) by ROWS 5 (y 0..4, top to bottom), 30 cells, internal logical grid, CSS rendering at `min(288px, 100% of content width)` with 48 px cells (288 x 240 px board).
- **The nine shapes (canonical orientation 0):** I3 (0,0) (1,0) (2,0); V3 (0,0) (0,1) (1,1); I4 (0,0) (1,0) (2,0) (3,0); O (0,0) (1,0) (0,1) (1,1); T (0,0) (1,0) (2,0) (1,1); S (1,0) (2,0) (0,1) (1,1); Z (0,0) (1,0) (1,1) (2,1); L (0,0) (0,1) (0,2) (1,2); J (1,0) (1,1) (1,2) (0,2). Distinct rotations: I3 2, V3 4, I4 2, O 1, T 4, S 2, Z 2, L 4, J 4.
- **Rotation rule:** rotate the cell list by `(x, y) -> (y, -x)`, then normalize by subtracting the minimum x and minimum y; distinct rotations collected in generation order (0, 90, 180, 270 degrees) with duplicates removed keeping the first.
- **States and inputs:** TITLE, RUN, END, one screen, no timers. Two verbs: ROTATE (tap or R key) and place (tap a square, or Space/Enter at the current anchor). Arrow keys move the anchor 1 cell, clamped. A placement writes cells, scores, clears every full row in place (cells above do not fall), then presents the next piece or ends the run full or stuck. Commit guard ANIM_MS 120 ms on placement inputs only.
- **Scoring formula:** `PTS_CELL x cells_in_piece` per placement (30 for 3-cell, 40 for 4-cell pieces at defaults) plus `PTS_CLEAR x rows_cleared` (150 per row); cumulative `10 x total_cells_placed + 150 x total_rows_cleared`, exact integer arithmetic, no randomness in scoring.
- **Seed convention:** canonical mulberry32 copied from the GAVEL precedent, every intermediate op wrapped to 32 bits; `?seed=N` harness path first (negative seeds legal), else `(Date.now() | 0)`; one `rng()` draw per piece, 14 draws in order, selecting from the fixed 12-entry weighted bag I3, I3, V3, I4, O, O, T, T, S, Z, L, J; AGAIN re-deals the same boot seed.
- **Storage key:** `flambeee-stow-best`, value `JSON.stringify(integer)`, GAVEL-shape sanitizer accepting finite integers in [0, 99999999] and reading everything else as 0, write at END only when the closing score strictly beats the stored best, one `hasBest()` predicate so no display ever prints a fabricated 0, silent try/catch with an in-memory fallback, no play counter.
- **Probe shape:** `window.__stow`, version 1, read-only except `expert`: `version`, `config()`, `bounds()`, `state()`, `board()` (fresh copy), `piece()`, `score()`, `placed()`, `clears()`, `best()`, `expert(seed)` (pure; returns `{ seed, score, placed, clears, full, pieces, moves }`). The expert policy is lexicographic over `(clears_this_move, rowsum_after, minus_gaps_after, ay, minus_ax, minus_orient)` with the first strictly greater tuple kept.

## 5. The contract's key numbers

CONFIG defaults that matter (single `CONFIG` block at the top of the script plus `CONFIG_MIN` and `CONFIG_MAX`; 16 keys total, 15 numeric plus `BEST_KEY`; `BEST_KEY` excluded from MIN/MAX): COLS 6, ROWS 5, PIECES 14, PTS_CELL 10, PTS_CLEAR 150, ANIM_MS 120, bag weights W_I3 2, W_V3 1, W_I4 1, W_O 2, W_T 2, W_S 1, W_Z 1, W_L 1, W_J 1 (bag size 12), BEST_KEY `flambeee-stow-best`. Derived: rowsum maximum 60; per-piece points 30 or 40; cells dealt per run 42 to 56.

Three pinned expert vectors (score / placed / clears / full): expert(7) = 820 / 10 / 3 / false (stuck on piece 11); expert(42) = 650 / 9 / 2 / false (stuck on piece 10); expert(1371) = 1570 / 14 / 7 / true. Three pinned deals: seed 7 = I3, I3, J, S, T, O, O, V3, T, S, I4, I3, Z, T; seed 42 = T, O, L, S, V3, T, I4, T, L, O, V3, L, S, I4; seed 1371 = Z, L, I3, L, I4, T, I3, I4, T, Z, V3, L, I3, O. (Corrected at release per design review rulings a and b: canonical mulberry32 deals and the shipped 15 numeric plus `BEST_KEY` table are binding; the original planning draft listed stale 42/1371 deals and overcounted CONFIG keys by one.)

Balance evidence (independent Python mirror, seeds 1..2000, defaults): expert full-run rate 0.617, mean 1257.8, median 1420, SD 426.8, min 160, max 1900, mean clears 5.31; first-fit 0.320 full-run, mean 937.8, median 980; random legal placement 0.031 full-run, mean 422.4, median 360, SD 310.8, min 100, max 1590, mean clears 1.12. Pass thresholds (harness gates with margin): expert full-run >= 0.50; expert mean >= 1100; expert median >= 1200; expert minus random mean >= 500 (measured 835.4); gradient order random < first-fit < expert (422.4 < 937.8 < 1257.8); random full-run <= 0.10 and random mean <= 600; expert minimum score >= 100 (measured 160) with every seed placing at least 2 pieces; first piece fits an empty hold 2000/2000.

Roster and release numbers: 16 games, 6 apps, cache 53 to 54 on exactly one line (`website/sw.js:21`), precache 28 to 29 with `./games/stow.html` immediately after `./games/gavel.html`, sitemap 22 to 23 locs, hub hero `Sixteen games, one arcade. All free, all in your browser.`, capture `website/assets/game-stow.png` 1280x800 real browser screenshot, red anchor `5f4509f`, harness exits PASS 0 / FAIL 1 / RED 2 / SKIP 3.

## 6. Deliberately excluded

No hold-and-release timing anywhere (TRIVET's pattern is banned; no duration is measured). No numeric bidding or any numeric input (GAVEL's pattern is banned). No share line for STOW (the 4-game share suite stays the public count). No Play-today row for STOW. No modal entry. No `GAME_ORDER` or `DAILY_ORDER` change. No seventh app and no Flambeee Apps work. No Session 94 carried-item fixes (the four non-blocking items stay unless one blocks this proof or release). No distribution action of any kind (0 accounts created, 0 submissions, 0 forum posts, 0 paid promotion; the memo stays parked on Jake's pick). No traffic-zero interpretation before 2026-12-31 (measurement window 2026-12-17 to 2026-12-31, decision 026). No FPS or controller claim and no claim the physical gamepad gate is cleared (OPEN-BLOCKED-ON-HARDWARE, decision 003). No play counter, no second storage key, no change to the 15 shipped games or the 6 apps, no cron or config change, no website or code bytes outside the story set.

## 7. Plan B cut order (contract section 1.10, condensed)

If the full contract cannot be built in one dev wave, cut in this order and nothing else: (1) the stranded-holes term of the expert tuple (`gaps_after`) drops to a constant 0, and the pinned vectors and thresholds are re-measured and re-pinned in the same PR, never silently reused; (2) arrow-key anchor movement drops, leaving tap-to-place and rotate with Space/Enter placement at the default anchor as weaker but playable keyboard parity; (3) V3 drops from the bag, weights renormalize to 11, deals re-pinned. Never cut: tap-to-place, rotate, row clear, stuck and full ENDs, the commit guard, the single sanitized best key with `hasBest()` copy, the `window.__stow` probe with pure `expert(seed)`, 44 px chrome, or zero overflow at 375x667 and 320x568. If the expert cannot be built pure, the story does not ship; a live-only score is not a Plan B. Harness Plan B: if leg D cannot drive a full expert replay in-wave, legs A/B/C ship plus partial D with an honest SKIP naming the bound, and the release does not cut until a real-browser full run exists (no SKIP converted to PASS on a code assertion, decision 023).

## 8. Release rider

One dev PR carries Stories 239 and 240 (Riven) with one cache bump (53 to 54, precache 28 to 29, sitemap 23 locs); Story 241 (Kai) lands in the same or a parallel PR and must be able to verify both. Story 242 (Quinn) is docs-only on one docs branch, one docs PR against `main`, opened by Quinn and merged by the parent before the 01:55 dev wave. What's New moves to v0.74.0 in the release commit only (standing rule, GAVEL precedent). The release wave cuts v0.74.0: tag, GitHub release, BLOG.md post, What's New, deploy, staged Bluesky post via `scripts/flambeee-stage-post.py`, Vigil compliance, release chain. Still open after this session: Jake picks a distribution channel from the memo; the zero is re-read on 2026-12-31.

Citations: `flambeee-team/session-plan.md` (Session 95 scope, ruling A, Wave 1 evidence, stories 239 to 242), `flambeee-team/design-handoff.md` (Session 95, Rook, binding, sections 0 through 5), `docs/design-decisions/003`, `022`, `023`, `026` (prior rulings and patterns), `docs/roadmap.md` current state (15 games, 6 apps, cache 53, precache 28 at base `5f4509f`).
