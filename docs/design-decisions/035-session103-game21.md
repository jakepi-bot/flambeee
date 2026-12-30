# Decision 035: Session 103, Game 21 HAUL, one cut (v0.80.0)

**Date:** 2026-12-30 (Wednesday), Session 103.
**Decided by:** jakebot ruling A (2026-10-15 decision rule, consult 01:16-01:22 CST, 50 s, 14 messages, session `local-28e7d4bd33a7df80ba3c996b19f0de9eabc758cf5aa481059af2f4061677d6a6`), translated by the parent in `flambeee-team/session-plan.md` and bound by Rook's contract in `flambeee-team/design-handoff.md`. Stories 271 to 274 transcribe the contract for the dev wave.
**Base:** `origin/main` `2011eb7` (`Merge pull request #397 from jakepi-bot/session102-fix-livechannel-oneway`). Current release v0.79.0 (annotated tag at `1f9788a`, published 2026-12-28T09:01:00Z). Next and only release target: v0.80.0, earned only if every gate passes.

## Ruling A (quoted in the parts that bind)

> Why: nothing changed except the calendar. Floor is clean (0 open issues, 0 open PRs), FPS still OPEN-BLOCKED-ON-HARDWARE, Apps still shut, traffic still dark until 12-31. B is dead on the same facts. The close plan is a Wave 1-2 docs deliverable, not a dev-wave one, so it does not buy a day off from the build. But it is the one non-negotiable artifact of this session.
>
> - Close plan owner is Quinn, in the docs PR, committed to main at docs/close-plan-2026-12-31.md. Merged to main before the 01:55 dev wave. Not in flambeee-team scratch, not left in an open PR, not written by the release wave. It carries the four required pieces: metric, source, decision thresholds, and which call each band hands back to Jake.
> - Written blind. docs/traffic is not read, opened, quoted, or cited today. The plan's mtime on main must predate any traffic access, because the 2026-12-31 session checks that before reading numbers. Once written it is pre-registered: no threshold moves after the numbers are seen.
> - If the plan is not on main by 01:55, the dev wave does not start and Session 103 itself falls to C, no cut. If it is still missing at session close, 2026-12-31 runs C first, no game.
> - Wave 1 market scan (docs/ember-candidates-session103.json) is background only. No item from it and no session-103 inversion gets a slot. "Trend X, inverted" is a pitch shape, not a mechanic.
> - Originality stays a hard gate against games 1-20. By 01:55 the plan carries one sentence naming the rule that creates a new decision space, what the player does that games 1-20 did not, the nearest shipped game, and why the core verb is not that game's grammar. If no pitch clears by 01:55, the session falls to C, no cut, and the close plan is the deliverable. Never a reskin.
> - One cut only: v0.80.0. No v0.79.1 rider. Same four-story shape. Any gate miss means no cut. Strict gate order holds.
> - Distribution: 0 actions. Memo stays parked on Jake's channel pick. No accounts, submissions, posts, or paid promotion.
> - Do not touch today: docs/traffic (blind window), the FPS/gamepad path or any hardware claim (gate stays OPEN-BLOCKED-ON-HARDWARE), Flambeee Apps or any seventh app, native Windows/Mac/Linux, src/, cron/config, Tailscale Serve, the existing 20 games and 6 apps (except what a new game requires: hub card, cache bump), the carried Session 94 non-blockers, and release-gate.py stays untracked outside the repo.
> - No traffic, visit, or engagement figure in the plan, notes, release notes, blog, What's New, or noon Bluesky. No em dashes, no AI tells, no unverified phone or hardware language.

Wave ownership: Stories 271 and 272 Riven, Story 273 Kai, Story 274 Quinn (docs PR only, parent merges). Dev/QA wave 01:55, release wave 02:55. No dev, QA, release, tag, post, deploy, website edit, or cron change in Waves 1 and 2.

## The product bet

**A map of sites with piles of stones where the only move spends two stones at one site to send one stone along a road, and the win is one stone delivered to the goal site before the move budget runs out.**

- The rule that creates a new decision space: a small map of sites joined by roads, each site holding a pile. The only move takes exactly two stones from one site and places one on a neighboring site (the other is spent on the road). The player spends a finite, shrinking resource to fund one delivery. Where ONEWAY's move is reversible and preserves the total, HAUL's move is lossy and irreversible: every road costs half the pile that crosses it, and the puzzle is when and where to pool stones before a crossing.
- What the player does that games 1 to 20 did not: spends two stones at a site to move one stone along a road, choosing how to burn a pile to fund a single delivery to the goal. No shipped game has a lossy two-for-one transfer verb, a stone total that falls with every move, or a delivery-by-burning win.
- Nearest shipped game, named honestly: ONEWAY (same map-of-sites feel). Its grammar is not this grammar: ONEWAY reverses a street's arrow, preserves the total out-degree, and wins when every junction's count matches its badge. HAUL has no arrows and no badge targets; its move consumes stones 2-for-1 and its win is one stone arriving at the goal.
- Global ancestors: graph pebbling (Chung, 1989). The nearest shipped browser game found 2026-12-30 is Whole-Pile Halving Network: whole-pile floor-halving on a directed acyclic graph, fixed authored five-action challenge, no seed, no budget score, no best key. HAUL differs on each axis (exactly two stones, undirected cyclic map, seeded deal with optimal-move budget and best key). Section 1.0 of the contract states this distinction honestly; if it could not be stated cleanly, the bet would not clear.
- Player problem: the roster has no game where the resource you spend is the same thing you are trying to deliver. Carrying one stone two roads needs four stones, so pooling and route choice are the whole puzzle.

## State translation (base, verified 01:10-01:23 CST)

Repo `origin/main` `2011eb7`, local main equal, GitHub clean (0 open issues, 0 open PRs, no CI). Roster at base: 20 games, 6 apps, 27 pages, sitemap 27 locs, `CACHE_VERSION` 60, precache 33 (oneway last), 26 hub cards, hero "Twenty games, one arcade. All free, all in your browser.", What's New v0.79.0. After a v0.80.0 cut: 21 games, 6 apps, 28 pages, 27 hub cards, sitemap 28 locs, cache 61, precache 34 (haul after oneway), hero twenty-one, What's New v0.80.0 in the release commit, version tuple (0, 80, 0). Carried gates stand: traffic dark until 2026-12-31; distribution memo parked on Jake's channel pick (0 actions); FPS gate OPEN-BLOCKED-ON-HARDWARE; Apps gate shut; directives 6 and 7 stand; Story 254 `release-gate.py` untracked outside the repo; Session 94 non-blockers untouched. New this session: the blind close plan at `docs/close-plan-2026-12-31.md` must be on main before 01:55, and its mtime must predate any traffic access.

Wave 1 market scan (background only, no slot): Tic Tac Cheat inverted as Cheat in Reverse; Hitofude Hanabi 2 inverted as Hitofude Together; One in 8 Billion inverted as The 100-Hour Billion. The four artifacts ride the Session 103 docs PR byte-identical (sha256 values recorded in `session-plan.md` and the contract section 0.3). Community signal: nothing new (0 open issues, 0 open PRs; same standing Bluesky set; no Vigil violations).

## Originality call (contract section 1.0, binding)

Verdict: PASS, with the gap named. The falsifiable claim: the only move spends exactly two stones at one site to place one stone on a neighbor, so every move permanently shrinks the map total by one and the player must decide when and where to pool stones before a crossing. No game in 1 to 20 lets the player burn a pile two-for-one to fund a single delivery, carry one stone two roads from four stones, or win by arriving at one goal site with a diminishing total.

20-row falsification table (summary; full table in contract section 1.0). A reskin verdict would require the same input grammar producing the same state object under a new skin. No row meets it: Wordfire (timed typing, guessed letters), Minesweeper (hidden cells revealed), Simon (sequence recall), 2048 (slide-and-merge grid), Cinder (typed daily quest with stats), Afterglow (blind maze from memory), Echo Rounds (pointer-lock aim and fire), Typewreck (timed typing), SALTLINE (timed wind push), Empty Hands (coins given to hands in a row), LIGHTFARE (dark maze spending light), TRACE (authored stroke then walk), TINT (memory colour mixing), TRIVET (hold-and-release timing), GAVEL (sealed bids against rivals), STOW (rotate-and-place polyominoes clearing rows), SLUICE (conserved pouring to two exact marks in capped jugs), FULCRUM (weighing to narrow a hidden order), CREASE (folding a strip to a stack order), ONEWAY (reversing arrows to badge counts, total preserved). HAUL is visible-count spending along undirected roads with a shrinking total and one arrival win; none of the twenty shares that grammar.

Three shipped games HAUL is explicitly not a reskin of:

1. ONEWAY shares only the small-graph surface. It reverses arrows, preserves out-degree, needs no pooling, and wins on a count match at every junction. HAUL has no arrows or targets, doubles cost as it spends, and wins on one stone at the goal. A reversal habit solves nothing here.
2. SLUICE pours conserved amounts between capped jugs toward two exact marks. HAUL destroys one stone per move, has no caps and no marks, and wins on arrival at a single goal. Capping piles or conserving the total would collapse HAUL toward SLUICE; both are excluded.
3. STOW places fixed shapes into a bounded hold and scores cleared rows. HAUL has no shapes, no hold, no row clear, and no fit test. (2048 is the fourth named comparison: it merges equals upward into doubles; HAUL halves piles downward by spending. Opposite direction, no grid, no spawn.)

The named gap, honestly: abstract graph pebbling is a known 1989 mathematics game (Chung; MathWorld and Wikipedia carry the exact two-pebbles-for-one rule). HAUL does not claim invention of pebbling. The claim that clears is narrower: no roster game uses a lossy two-for-one verb, a shrinking total, or a delivery-by-burning win, and against Whole-Pile Halving Network HAUL differs on all three defining axes (exactly two stones against whole-pile floor-halving; undirected cyclic map against directed acyclic graph; seeded deal with per-seed BFS optimal budget and best key against a fixed authored challenge). If a future reviewer judges a classic mathematics ancestor alone disqualifying, directive 6 fails retroactively for this bet and the correct response is to retire HAUL and fall to C, not to reskin it. Banned patterns not used: timed pressure, memory recall, hidden-information tapping, sealed bids, hold timing, pointer-lock aim, stroke authoring, slide merging, conserved pouring, weighing queries, grid placement, strip folding, edge reversal.

## Mechanic record (summary, contract sections 1.1 to 1.11)

Board: `NSITES` 8 sites (0 to 7 in code, 1 to 8 to the player), `GOAL_SITE` 7, roads in exact order (0,1), (0,2), (1,3), (2,3), (2,4), (3,4), (3,5), (4,5), (4,6), (5,7), (6,7). Adjacency 0:[1,2], 1:[0,3], 2:[0,3,4], 3:[1,2,4,5], 4:[2,3,5,6], 5:[3,4,7], 6:[4,7], 7:[5,6]. Graph distances to goal: site 7 is 0, sites 5 and 6 are 1, sites 3 and 4 are 2, sites 1 and 2 are 3, site 0 is 4. Carrying cost: placing 1 stone `k` roads from a single pile needs `2^k` stones (k=1: 2, k=2: 4, k=3: 8, k=4: 16); pooling beats it.

Move: source `s` with `piles[s] >= 2`, neighbor `t`: `piles[s] -= 2`, `piles[t] += 1`, `movesUsed += 1`. Total falls by exactly 1 per move; no caps in play; no other move exists.

Deal: pure function of seed, `mulberry32(seed >>> 0)` (canonical block from `stow.html` lines 195-203). Caps (7,6,6,4,4,2,2) for sites 0 to 6, goal fixed 0; reject on total outside 12 to 19 or BFS optimal outside 5 to 8; reseed by incrementing dealSeed with a fresh stream. Budget = optimal + 2 moves (7 to 10). More than 1000 candidates is FAIL. Boot seed `(Date.now() >>> 0)` unless `?seed=N`.

Solver: BFS, moves enumerated source ascending then neighbor ascending, first `piles[7] >= 1` dequeued wins. `expert(seed)` is pure and returns deal, optimal, budget, outcome win, used = optimal, score 500, and the move list. Probe `window.__haul` version `haul-v1`.

Scoring: win `max(0, 500 - 20 * max(0, used - optimal))` pts; lose `max(0, floor(200 * (initDist - bestDist) / initDist))` pts (distances in roads). Storage: one key `flambeee-haul-best`, written at END only when strictly beaten, sanitized silently. States TITLE, RUN, END; 120 ms commit guard; single-level undo; win checked before budget; dead board and budget-out both lose. Exact copy, readable pile lines, and history rows per contract section 1.10.

Balance (prototype, seeds 1 to 200): expert win rate 1.0000, mean 500.0 pts; greedy 0.0000, mean 15.0 pts; naive 0.0000, mean 0.0 pts; seeded random 0.0100, mean 37.6 pts. Binding thresholds over seeds 1 to 2000 are in contract section 1.11 (expert 1.0000 win and mean in [490, 500]; greedy and naive win rates at most 0.0500; seeded random at most 0.1000; every deal optimal in [5, 8], total in [12, 19], tries at most 1000).

Pinned vectors (verbatim; harness asserts every field and the worked pile sequences):

- `expert(7)`: dealSeed 24, tries 18, piles `[2, 6, 2, 0, 2, 0, 0, 0]`, total 12, initDist 2, optimal 5, budget 7, score 500, outcome win. Moves (0-based): (1,3) to `[2, 4, 2, 1, 2, 0, 0, 0]`; (1,3) to `[2, 2, 2, 2, 2, 0, 0, 0]`; (3,5) to `[2, 2, 2, 0, 2, 1, 0, 0]`; (4,5) to `[2, 2, 2, 0, 0, 2, 0, 0]`; (5,7) to `[2, 2, 2, 0, 0, 0, 0, 1]` = WIN.
- `expert(42)`: dealSeed 121, tries 80, piles `[0, 6, 5, 1, 1, 0, 0, 0]`, total 13, initDist 2, optimal 5, budget 7, score 500, outcome win. Moves: (1,3) to `[0, 4, 5, 2, 1, 0, 0, 0]`; (2,4) to `[0, 4, 3, 2, 2, 0, 0, 0]`; (3,5) to `[0, 4, 3, 0, 2, 1, 0, 0]`; (4,5) to `[0, 4, 3, 0, 0, 2, 0, 0]`; (5,7) to `[0, 4, 3, 0, 0, 0, 0, 1]` = WIN.
- `expert(1371)`: dealSeed 1405, tries 35, piles `[4, 5, 5, 1, 0, 0, 0, 0]`, total 15, initDist 2, optimal 6, budget 8, score 500, outcome win. Moves: (1,3) to `[4, 3, 5, 2, 0, 0, 0, 0]`; (1,3) to `[4, 1, 5, 3, 0, 0, 0, 0]`; (2,3) to `[4, 1, 3, 4, 0, 0, 0, 0]`; (3,5) to `[4, 1, 3, 2, 0, 1, 0, 0]`; (3,5) to `[4, 1, 3, 0, 0, 2, 0, 0]`; (5,7) to `[4, 1, 3, 0, 0, 0, 0, 1]` = WIN.

Canonical mulberry32 check: `mulberry32(7)` first three draws `0.011704753153026104`, `0.06195825757458806`, `0.97690763277933`. Tuning constants live in one `CONFIG` block in `website/games/haul.html` (contract section 1.7); changing any default after the proof runs requires re-pinning sections 1.4, 1.9, and 3.2 in the same PR. Plan B cut order (contract section 1.8) never cuts the seeded deal, pure `expert(seed)`, win condition, BFS budget, undo, guard, storage key, 44 px targets, or zero overflow.

## Roster counts

At base `2011eb7`: 20 games, 6 apps, 27 pages, 26 hub cards, sitemap 27 locs, cache 60, precache 33, hero twenty. After Story 272 (dev PR): 21 games, 6 apps, 28 pages, 27 hub cards, sitemap 28 locs, cache 61 (one line), precache 34 (haul after oneway), hero "Twenty-one games, one arcade. All free, all in your browser.", What's New still v0.79.0, version (0, 79, 0). After the release commit: What's New v0.80.0, version (0, 80, 0); all other cells unchanged. Formulas: `PAGES = 1 + GAMES + APPS = 28`; `HUB_CARDS = GAMES + APPS = 27`.

## Close-plan deadline and gate order

The blind close plan (`docs/close-plan-2026-12-31.md`, Quinn, Session 103 docs PR) must be merged to main before the 01:55 dev wave. If it is not on main by 01:55, the dev wave does not start and Session 103 falls to C, no cut. If it is still missing at session close, 2026-12-31 runs C first, no game. Gate order (ruling A): close plan on main first, then the single HTML page, the real-browser harness with red anchor, Rook design review APPROVED with 0 blocking findings, Scout QA GO with 0 blocking defects, then the v0.80.0 cut. Any gate miss means no cut; v0.80.0 holds for Session 104 and the session reports the exact failed gate. One cut only, no v0.79.1 rider.

## Wave 1 artifacts (byte-identical in the docs PR)

`docs/ember-candidates-session103.json` (new), `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`, verified by sha256 against contract section 0.3 at commit time. The market scan is background only; no hot idea and no inversion gets a slot.

Decisions 003, 026, 030, 031, 032, 033, and 034 stand; this record cites them and changes nothing in them. Deliberately excluded: FPS and controller work, native builds, Apps work, `src/`, distribution actions, traffic figures, and any change to the existing 20 games and 6 apps beyond the hub card and cache bump a new game requires.
