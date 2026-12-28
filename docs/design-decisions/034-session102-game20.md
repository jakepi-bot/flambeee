# 034 - Session 102 game 20, ONEWAY, one cut v0.79.0 (2026-12-28)

## 1. Header

Date: 2026-12-28. Session: 102. Release target: v0.79.0, Game 20 ONEWAY, one cut only (jakebot ruling A, quoted in section 2), earned only if the gates pass; if any gate misses, v0.79.0 holds for Session 103 (guardrail 1). Base: `origin/main` `dfe84b9` (`Merge pull request #393 from jakepi-bot/session101-fix-livechannel-fulcrum-case`). Current published release: v0.78.0 (annotated tag `v0.78.0` at `43a1bc2`, GitHub release published 2026-12-25T08:58:54Z, deployed and live served heading v0.78.0 checked 01:13 CST, noon cron posted 2026-12-25T12:05:32Z, release chain written 03:06 CST, complete). Pending release: none. Next release target: v0.79.0, Game 20, earned only if the gates pass.
Stories: 267 (P0, user-visible, Riven, Game 20 ONEWAY), 268 (P0b, user-visible, Riven, hub card, capture, and cache), 269 (P0c, tooling, Kai, proof harness and roster pins), 270 (P1, docs, Quinn, Session 102 docs PR).
Game name: **ONEWAY** (working title in `session-plan.md`, confirmed as the shipped name in the binding contract). File: `website/games/oneway.html`. Probe: `window.__oneway`.
Design contract: `flambeee-team/design-handoff.md`, Session 102 (Rook, binding; section 0 ruling, bet, and state translation, section 1 Story 267, section 2 Story 268, section 3 Story 269, section 4 Story 270, section 5 dev/QA plan and release-wave handoff, section 6 mechanic record, section 7 exclusions). Session plan: `flambeee-team/session-plan.md`, Session 102 (ruling A quoted, product bet, state translation, Wave 1 evidence, stories 267-270, release-wave handoff).
Supersedes: nothing rewritten. Decision 033 (Session 101 game 19) stands as the record of Session 101. Decision 034 follows it: v0.78.0 is the current published release and v0.79.0 is the only version this session may ship, and only through the gate order. Decision 003 (FPS input gate, OPEN-BLOCKED-ON-HARDWARE), decision 026 (Session 94 measurement window), decision 030 (Session 98 game 17), decision 031 (Session 99 release completion), decision 032 (Session 100 game 18), and decision 033 (Session 101 game 19) stand; this decision cites them and changes nothing in them. New evidence only.

## 2. The scope ruling (jakebot ruling A, quoted in the parts that bind)

Consult 01:13:45 to 01:14:48 CST 2026-12-28 (2026-10-15 decision rule), 59 s, 20 messages, session `local-30e4c613d1ce44cda4d8850fe1b4b73d666fe131ae499c186b5054e81c9347af`. Question: Session 102 scope from A (build Game 20, one cut v0.79.0), B (quality/patch slice, v0.78.1), C (planning/audit day, no cut), D (other), with the full state attached. **Ruling: A. Build Game 20 and ship v0.79.0 in the 02:55 wave. The pre-registered close plan is not due today.** Quoted in the parts that bind (from `flambeee-team/session-plan.md` Session 102):

> Why: nothing that drove the Session 101 ruling changed except the calendar. The floor is still clean, FPS is still OPEN-BLOCKED-ON-HARDWARE, Apps is still shut on zero demand, and traffic is still dark until 2026-12-31. ... At three days out the read still isn't due. ... B is dead on the same facts as before: 0 open issues, 0 open PRs, 0 blocking findings. The close plan is now on the clock, though. Bind it: it must be on disk, written blind, by close of the 2026-12-30 session (metric, source, decision thresholds, which call each band hands back to Jake). The 2026-12-31 session reads numbers only after confirming that plan's mtime predates any traffic access. If it is not on disk by then, 2026-12-31 runs C first, no game.

Binding guardrails, quoted (from `flambeee-team/session-plan.md` Session 102, punctuation plain ASCII, meaning unchanged):

> 1. One cut only: v0.79.0. No v0.78.1 rider, no extra stories beyond the four-story shape (game, hub card+capture+cache, proof harness+roster pins, docs PR). Any gate miss means no cut; v0.79.0 holds for Session 103.
> 2. Originality stays a hard gate, now against games 1-19. By 01:55 the plan carries one sentence naming the rule that creates a new decision space and what the player does that games 1-19 did not, plus the nearest shipped game and why the core verb is not that game's grammar. No reuse of an input grammar or win condition already shipped. The Wave 1 scan is background only: no item from it and no session-102 inversion gets a slot. "Trend X, inverted" is a pitch shape, not a mechanic. If no pitch clears by 01:55, the session falls to C, no cut, and the close plan is the deliverable. It does not fall to a reskin.
> 3. Traffic stays dark until 2026-12-31. No traffic, visit, or engagement figure read, quoted, or published in plan, notes, release notes, blog, What's New, or the noon Bluesky. docs/traffic is not an input this session.
> 4. Distribution: 0 actions. Memo stays parked on Jake's channel pick. No new channels, accounts, submissions, or promotion. Noon Bluesky is standing cadence.
> 5. Gate order holds: single self-contained HTML page, zero dependencies, zero network after load, no account, at most one sanitized localStorage key per docs/play-counter-pattern.md, 44 px touch targets, keyboard parity, zero horizontal overflow at 375x667 and 320x568, pure seeded deal plus pure expert(seed) probe, real-browser proof harness with a red anchor, Rook design review APPROVED zero blocking, Scout QA GO, then cut. No gate skipped to make 02:55.
> 6. Roster arithmetic if it ships: 20 games, 6 apps, 27 pages, 26 hub cards, sitemap 27 locs, CACHE_VERSION 60 on one line, precache 33 (new entry after ./games/crease.html), hero "Twenty games, one arcade. All free, all in your browser.", What's New v0.79.0, version tuple (0, 79, 0).
> 7. Scope: same static browser stack, game 20 only. Not FPS, not native, not Apps, no controller/gamepad/pointer-lock input, no hardware claim, no new app, no hub redesign, no site-wide refactor, no backlog sweep of old non-blocking notes.
> 8. Public copy: claim only what the browser test proved. No em dashes, no AI tells, no unverified phone or hardware language.

Carry-forward deadline (binding, from the ruling): the pre-registered 2026-12-31 close plan (metric, source, decision thresholds, which call each band hands back to Jake) must be on disk, written blind, by close of the 2026-12-30 session. It is not due today and is not part of this session's scope; if it is missing by 2026-12-30 close, 2026-12-31 runs C first, no game. Do not read traffic numbers to write it.

Wave ownership (binding): Stories 267 and 268 belong to Riven and 269 to Kai in the 01:55 dev/QA wave (Scout QA GO, Rook design review APPROVED, peer reviews between Kai and Riven). Story 270 belongs to Quinn (docs PR only, parent merges). The 02:55 release wave (parent) ships v0.79.0 after all gates pass. No dev, QA, release, tag, post, deploy, website edit, or cron change happens in Waves 1-2.

## 3. The product bet (Game 20 ONEWAY)

**A map of one-way arrows where the only move is to reverse one street, and the win is a count at every junction.**

- **The rule that creates a new decision space:** the board is a fixed small graph of junctions joined by streets. Every street carries one arrow (its direction). Every junction shows a badge: the number of streets that must point out of it. The only move is to reverse one street's arrow. Reversing a street changes the outgoing count of exactly its two endpoints by one each (one loses an outgoing arrow, the other gains one), so every move transfers one unit of out-degree along one edge. Win when every junction's outgoing arrow count equals its badge. No timer. The state is a direction per edge, and the win is a per-vertex count property, not a target picture: several arrow maps can satisfy the same badges, so the player steers a property instead of copying an arrangement.
- **What the player does that games 1-19 did not:** reverses the direction of edges in a fixed graph to satisfy per-vertex out-degree counts. No shipped game has directed edges, an edge-reversal verb, or an out-degree target as the win condition. Games 1-19 move pieces (2048, STOW, Minesweeper), pour amounts (SLUICE), weigh groups (FULCRUM), fold a strip (CREASE), type or guess words, aim, time, or remember; none has a state that is one direction per edge and none counts arrows leaving a node.
- **Nearest shipped games, named honestly:** FULCRUM (weighs groups to deduce a unique hidden order; no graph, no edges, no direction, and its win is a unique order, not a count); SLUICE (amounts between four jugs on a fixed path; no edges to flip, no per-node count target); TRACE (draws one stroke that becomes walls; no graph orientation, no count target). Global ancestors: graph orientation problems in graph theory (Eulerian orientations and out-degree-constrained orientations) and one research-grade browser visualizer, "Graph Orientation Playground" (2026), which is a deduction worksheet for partial orientations, not a seeded daily puzzle with an optimal-flip budget and a best key. The 2026-12-28 search found no shipped browser daily game with this exact rule set; the nearest shipped things are that visualizer and grid arrow-rotation puzzles whose rule is path-following (arrows must point along a chain to an exit), not out-degree counts.
- **Player problem:** the roster has no game whose state is a direction per edge and whose target is a local count at every junction. 19 games do not make the player reason about how flipping one connection shifts a quantity between its two ends under a global sum constraint. The reasoning is new to the catalog: every edge carries exactly one unit of out-degree, the total is fixed at the street count, and the puzzle is a constrained redistribution on a graph.
- **Bar if it ships:** single self-contained `website/games/oneway.html` (working name), zero dependencies, zero network after load, no account, at most one sanitized localStorage best-score key following `docs/play-counter-pattern.md`, 44 px touch targets, keyboard parity, zero horizontal overflow at 375x667 and 320x568, a pure deterministic seeded deal generator and a pure `expert(seed)` probe, no timer, no hardware or controller claim.

Rook confirms the bet and the working name. The mechanic in section 6 is the contract implementation of this bet with no scope added. If Rook could not state an original mechanic for this bet, the contract would say so and the session would fall to C. It can, and section 5 proves it.

## 4. The state translation (verified from disk and GitHub, 01:10-01:20 CST)

- **Repo base:** `origin/main` = `dfe84b9` (`Merge pull request #393 from jakepi-bot/session101-fix-livechannel-fulcrum-case`), `git pull origin main` up to date. Local `main` == `origin/main` == `dfe84b96c7294d64dfe13e1f358879afcefed1b0`. Main is three commits past the v0.78.0 release commit `43a1bc2` (release commit plus the two harness-only merges #392 and #393). Tracked tree clean apart from the Wave 1 market artifacts; untracked carried `dev/proof-logs/*` and `__pycache__/` (do not clean). Wave 1 working changes: `docs/ember-candidates-session102.json` new; `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json` modified (ride Quinn's docs PR, sha256 in Wave 1 evidence below).
- **v0.78.0 status:** annotated tag `v0.78.0` at `43a1bc2`, GitHub release published 2026-12-25T08:58:54Z (`isDraft=false`), deployed and live (served heading `v0.78.0` on https://flambeee.com/ checked 01:13 CST), noon cron posted 2026-12-25T12:05:32Z. Release chain written 03:06 CST, complete.
- **GitHub:** 0 open issues, 0 open PRs. No CI workflows.
- **Roster at base:** 19 games, 6 apps, 26 pages (1 hub + 19 games + 6 apps), sitemap 26 locs, `CACHE_VERSION` 59 (`website/sw.js` line 21), precache 32 entries (`./games/crease.html` after `./games/fulcrum.html`), 25 hub cards (19 game cards + 6 app cards, verified in `website/index.html`), hero "Nineteen games, one arcade. All free, all in your browser.", What's New v0.78.0.
- **After a v0.79.0 Game 20 cut:** 20 games, 6 apps, pages = 1 + 20 + 6 = 27, hub cards 20 + 6 = 26, sitemap 27 locs, cache 60 (one line, rides the hub PR), precache 33 (new game after `./games/crease.html`), hero "Twenty games, one arcade. All free, all in your browser.", What's New v0.79.0 in the release commit, version tuple (0, 79, 0).
- **Carried gates (unchanged):** measurement window to 2026-12-31 (no traffic numbers, no distribution call); distribution memo parked on Jake's channel pick (0 actions); FPS physical gamepad gate OPEN-BLOCKED-ON-HARDWARE; Flambeee Apps gate shut on zero demand; directive 6 (originality) and directive 7 (expansion) stand; Story 254 `flambeee-team/release-gate.py` stays untracked outside the repo; Session 94 non-blocking items untouched. New: the 2026-12-31 close plan is due on disk blind by 2026-12-30 session close.

Market scan recorded in Wave 1, explicitly not a scope input (ruling guardrail 2; background only): four `DEFAULT_QUERIES` searches ran 01:11-01:13 CST; `scripts/ember_hot_ideas.py` ranked exactly three hot-idea records against `docs/ember-seen-sources.json` (session 102, date 2026-12-28): Half & Half (joystumble.com/hot, Joystumble hot board, December 2026; a free no-login drawing game where two players each sketch half of a hidden canvas in 30 blind seconds), T-DAY: turtle beach crossing (vgtimes.com, December 26, 2026; a viral browser game released December 20, 2026 by MBC; a newborn sea turtle crosses a shelled beach to the ocean; online multiplayer), and Click Speed Test (arcadepile.com, added December 25, 2026; click as fast as you can for 1 to 60 seconds); `scripts/ember_invert.py` inverted them with explicit distinct axes "audience,social mode,session length" (Half for Rival Strangers, Lonely crossing, The 100-Hour Click). None of the six gets a slot. Artifacts ride Quinn's docs PR byte-identical: `docs/ember-candidates-session102.json` (new; sha256 `f1fda7c42f6881ffb3186a5ae7b8e1c6a8d16139a3fd4d77d9c58f6c66c1adaa`), `docs/ember-hot-ideas.json` (modified; sha256 `1e6e6f323fc42ae65b0cfca5744edd1d4c8c31fce9644640cffc93bb95c18905`), `docs/ember-inverted.json` (modified; sha256 `3e5b647ac46ef5a6c8e5f6d1180953b031290a522d4991fefe74610201d3b400`), `docs/ember-seen-sources.json` (modified; sha256 `8c2927b7e405c2bfab99ecc256b412d313caf2c3a4f6a9af18f67dac07888155`). Community signal: nothing new from the community (GitHub 0 open issues, 0 open PRs; Bluesky same standing set, 0 unread DMs, 2 conversations read; Vigil no violations). No community input this session.

## 5. The originality call (contract section 1.0)

**Verdict: PASS.** The bet clears directive 6. The claim is falsifiable and stated plainly so the dev wave and the design review can test it:

> **The mechanic:** the board is a fixed graph of 9 junctions and 13 streets. Every street carries one arrow. Every junction shows a badge: the number of arrows that must point out of it. The only move reverses one street's arrow, which transfers one unit of outgoing count from one endpoint to the other. Win when every junction's outgoing count equals its badge. Flips budget is the solver depth plus slack. No timer.
>
> **What the player does that games 1-19 did not:** reverses edge directions in a fixed graph to satisfy per-vertex out-degree counts. No shipped game has directed edges, an edge-reversal verb, or an out-degree target as the win condition.

**19-row falsification table.** A reskin verdict would require the same input grammar producing the same state object under a new skin. No row meets it. Row by row against all 19 shipped games:

| # | Shipped game | Its input grammar and state object | ONEWAY differs because |
|---|---|---|---|
| 1 | Wordfire | Type whole words against a clock; state is guessed-word letters | No typing, no clock, no word. The input is a street tap; the state is one direction per edge |
| 2 | Minesweeper | Tap fixed grid cells, flag mines; state is revealed cells and numbers | Nothing is hidden or revealed. Every arrow, count, and badge is visible; the player redistributes counts, not information |
| 3 | Simon | Repeat a flashing sequence from memory; state is the recalled sequence | No sequence playback, no memory phase. The full arrow map stays visible in RUN |
| 4 | 2048 | Slide the whole grid; tiles merge; state is tile values on cells | No slide, no merge, no values gained. One flip touches exactly two junction counts and changes no tile values |
| 5 | Cinder | Type answers to a daily quest; state is quest progress | No typing, no daily quest, no prompt. The player reverses streets on a fixed map |
| 6 | Afterglow | Move through a blind maze from memory; state is position and remaining levels | No movement, no maze, no hidden levels. The map is fully visible and never changes shape |
| 7 | Echo Rounds | Pointer-lock aim and fire in rooms; state is aim, ammo, rooms cleared | No aim, no fire, no rooms, no pointer lock. Inputs are discrete street taps and keys |
| 8 | Typewreck | Timed typing against wreckage; state is typed progress under a clock | No typing, no clock. The budget counts flips, not seconds |
| 9 | SALTLINE | Timed push timing; state is wind and boat position over seconds | No timing verb, no wind, no continuous state. Each flip is a discrete committed move |
| 10 | Empty Hands | Give coins from a row; state is the purse and the row of coins | Coins are given to satisfy a purse. ONEWAY reverses arrows; nothing is spent, given, or counted as a purse |
| 11 | LIGHTFARE | Move in a dark maze, spend light to look; state is position and light | No maze, no light resource. The full map, every count, and every badge are visible at all times |
| 12 | TRACE | Draw one stroke, then walk the forged maze; state is the stroke and the walk | ONEWAY draws nothing and walks nothing. Streets and junctions are fixed; only arrow directions change |
| 13 | TINT | Mix colours from memory daily; state is slider values per round | No sliders, no remembered colour, no daily round. The state is edge directions steered to count targets |
| 14 | TRIVET | Hold and release one button; state is sway phase and hold duration | No hold duration exists. Every input is a discrete tap or key press |
| 15 | GAVEL | Numeric sealed bid against rivals; state is bank and lot values | No bid, no rival, no bank, no hidden value. Badges are shown in RUN and the player steers counts to match them |
| 16 | STOW | Rotate and place dealt polyominoes in a fixed 6x5 hold; state is placed cells and cleared rows | STOW places pieces and clears rows. ONEWAY places nothing; its pieces are arrows on a fixed graph and the win is a count match, not placement |
| 17 | SLUICE | Pick a jug, pour to a neighbour; state is four visible amounts and two marks | SLUICE transfers known quantities between four jugs on a path. ONEWAY has no amounts or capacities; a flip transfers one unit of out-degree along one edge of a 9-junction graph, and the target is a count at every vertex, not an amount in a jug |
| 18 | FULCRUM | Compose two disjoint groups, weigh; state is the candidate orders still possible | FULCRUM hides weights and narrows an uncertainty set to one order. ONEWAY hides nothing; the state is the visible arrow map, and the win is a count property many orientations satisfy, not a unique order |
| 19 | CREASE | Pick a crease and side, fold a strip; state is the layer stack at each position | CREASE folds the board itself and wins on stack order. ONEWAY never folds, stacks, or mirrors; the board is fixed and the state is edge directions, with a count win |

**Three shipped games ONEWAY is explicitly not a reskin of** (per ruling A, nearest roster games named honestly):

1. **FULCRUM** deduces a hidden unique order; ONEWAY satisfies visible counts. FULCRUM has no graph, no edges, and no direction, and its win is the one remaining candidate order. ONEWAY shows every arrow and every badge, and several arrow maps win the same deal, so the player steers a property instead of eliminating candidates.
2. **SLUICE** pours amounts between fixed jugs; ONEWAY reverses streets on a graph. SLUICE amounts are numbers clamped by capacities on a path of four jugs. ONEWAY has no amounts, no capacities, and no jugs; a flip moves one unit of out-degree between the two endpoints of one edge, and the player must satisfy a count at all 9 junctions at once under the fixed total of 13.
3. **TRACE** draws a stroke; ONEWAY flips fixed streets. TRACE turns player drawing into walls and then walks a maze. ONEWAY authors no stroke: the street tap is the whole input, the graph never changes shape, and the result is an orientation, not a navigable maze.

**Global ancestors, named honestly:** graph orientation theory (Eulerian orientations and out-degree-constrained orientations, where a target out-degree sequence is given and an orientation realising it is sought); the research-grade browser visualizer "Graph Orientation Playground" (2026), a deduction worksheet for partial orientations; and grid arrow-rotation puzzles, where arrows rotate to point along a chain to an exit. ONEWAY differs from all ancestors in shipped form: the badges are dealt from a seeded hidden target orientation (section 6), the player starts from a scrambled orientation and must reach any satisfying orientation in a solver-derived flip budget with undo for one step, scoring rewards matched junctions on a lose, and there is no timer and no worksheet mode. The visualizer asks for deductions on a partial orientation; ONEWAY asks for steering. Arrow-grid games follow paths; ONEWAY counts arrows leaving a junction. No ancestor ships a seeded deal, a pure `expert(seed)` probe, or a best-score key.

**Banned patterns not used:** timed pressure of any kind (Wordfire, Simon, Typewreck, SALTLINE patterns), memory-phase recall (Simon, TINT, Afterglow), hidden-information tapping (Minesweeper), sealed-bid numeric stepping (GAVEL), hold-and-release timing (TRIVET), pointer-lock aim and fire (Echo Rounds), stroke authoring (TRACE), slide-all merging (2048), visible-amount transfer planning (SLUICE), group-weighing queries (FULCRUM), rotate-and-place on a fixed grid (STOW), strip folding (CREASE). No doom-like misread, no FPS work, no controller work.

If a future reviewer collapses this mechanic into "a graph puzzle" and shows the input grammar, state object, and win predicate all pre-exist in one shipped game, directive 6 fails retroactively and the correct response is to retire ONEWAY, not to reskin it. No such row exists in the table above.

## 6. The mechanic record (contract sections 1.1 to 1.11 and 6)

**Board shape (frozen, not tuning):** `NV` = 9 junctions numbered 0 to 8 in code, shown to the player as junctions 1 to 9. `E` = 13 streets. The street list is frozen structural data beside CONFIG, not a tuning table. Streets are undirected pairs `(min, max)` with this exact edge index order everywhere (deal draws, BFS neighbours, probe moves, history):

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

**Orientation (exact).** An orientation assigns each street a head endpoint: the junction the arrow points out of. In code, an orientation is an array of 13 integers, `ori[i]` = head of edge `i` (one of its two endpoints). The arrow on street `(u, v)` points out of `u` when `ori[i] == u`, out of `v` when `ori[i] == v`. Head-out is the reading used for every count in this contract: counts count arrows leaving a junction, per the bet ("the number of streets that must point out of it"). Depth or tail notation is banned in code comments, probe output, and player copy; only head-out counts exist.

**Counts and badges (exact).** `out(v)` = number of streets `i` with `ori[i] == v` (integer arrows, 0..degree(v)). `badge(v)` = dealt required count for junction `v` (integer arrows, 0..degree(v)). Sum identity, load-bearing: `sum over v of out(v) = 13` and `sum over v of badge(v) = 13` in every deal and every legal state. Win predicate: `out(v) == badge(v)` for all 9 junctions. Nothing else wins. A junction with `out(v) == badge(v)` is matched; `matches` = number of matched junctions (integer junctions, 0..9 in RUN, 9 exactly on a win).

**Flip rule (exact).** A flip selects one street `i` with endpoints `(u, v)`. If `ori[i] == u` the flip sets `ori[i] = v`; else it sets `ori[i] = u`. Effect on counts: the old head loses one outgoing arrow, the new head gains one, and the counts of the other 7 junctions are unchanged. `sum(out)` stays 13. No street is ever added, removed, or re-pointed at a third junction. Flipping the same street twice in a row restores the prior orientation exactly (this is what UNDO also restores; UNDO is the snapshot rule in the edge cases below, see E5).

**Worked flip examples (binding; the harness asserts these).** Counts written as 9 integers for junctions 0 to 8. Heads written per edge index 0 to 12.

- *Example 1 (one flip transfers one unit):* orientation heads `[0, 0, 0, 1, 1, 2, 2, 3, 4, 4, 5, 6, 7]` gives counts `out = [3, 2, 2, 1, 2, 1, 1, 1, 0]` (sum 13). Flipping edge 2 `(0, 8)` moves the head from 0 to 8: counts become `[2, 2, 2, 1, 2, 1, 1, 1, 1]`. Only junctions 0 and 8 changed, each by one.
- *Example 2 (flip back restores):* flipping edge 2 again returns heads to `[0, 0, 0, 1, 1, 2, 2, 3, 4, 4, 5, 6, 7]` and counts to `[3, 2, 2, 1, 2, 1, 1, 1, 0]` exactly.
- *Example 3 (multiplicity, not uniqueness):* badges `[1, 1, 3, 1, 2, 2, 0, 1, 2]` (seed 7, below) are satisfied by the dealt target orientation and may be satisfied by other orientations. The harness must never assert a unique winning orientation; it asserts the count predicate only.

**Solvability (exact).** Every orientation is a state; flipping any street is always legal in RUN (no street is locked). The dealt start is a scrambled orientation (below) and the dealt badges come from a hidden target orientation reachable from the start by flipping exactly the scrambled streets back, so every deal is solvable by construction. Multiple satisfying orientations may exist; the expert finds the nearest one by BFS (below). Tie rule: BFS expands neighbours in edge index order 0 to 12 and the first satisfying state dequeued wins; among shortest paths the BFS order decides, never player input order. No floating point enters solver parity (all comparisons are integer heads, integer counts, and string keys).

**Deal generation (exact, pure).** Pure function of `seed`. `rng = mulberry32(seed | 0)` (canonical text, `website/games/stow.html` lines 195-203, copied verbatim; every intermediate op wrapped to 32 bits; the Python mirror in Story 269 must reproduce it bit-exactly). Canonical check (assert in the harness static leg): `mulberry32(7)` first three draws are `0.011704753153026104`, `0.06195825757458806`, `0.97690763277933` (seed coerced `| 0`).

1. `attempts = 0`. Loop:
2. `attempts += 1`.
3. Draw `K = 7 + floor(rng() * 5)` (7..11 streets to scramble, integer).
4. Draw the hidden target orientation: for edge index `i = 0..12` in order, draw `bit = floor(rng() * 2)`; `target[i] = EDGES[i][0]` if `bit == 0` else `EDGES[i][1]`.
5. Draw `K` distinct scramble streets by partial Fisher-Yates on `idx = [0, 1, ..., 12]`: for `j = 0..K-1`, draw `p = j + floor(rng() * (13 - j))`, swap `idx[j]` and `idx[p]`. The scramble set is `idx[0..K-1]` in drawn order.
6. Build the start orientation: for each edge `i`, if `i` is in the scramble set, `start[i]` is the endpoint opposite `target[i]`; else `start[i] = target[i]`.
7. `badges = outCounts(target)` (9 integers summing to 13).
8. Solve: run the expert BFS (below) from `start` to the badge predicate. `depth = |expert path|`.
9. If `depth >= 5`, accept. Else repeat from step 2 (the rng stream continues; there is no reseed). There is no attempts cap in the contract: measured over seeds 1..2000 the loop accepted on attempt 1 for 1888 seeds, attempt 2 for 107 seeds, attempt 3 for 5 seeds, max 3 attempts (below). A deal needing more than 20 attempts in either implementation is a blocking mirror defect (E12), never a silent fallback seed.
10. `budget = depth + SLACK`, `SLACK = 2` flips. `deal(seed)` returns `{badges, start, target, scrambleEdges, K, attempts, expertMoves, depth, budget}`. `target` and `scrambleEdges` are internal and probe-only (the player never sees the hidden target orientation); `badges`, `start`, `expertMoves`, `depth`, and `budget` are the contract surface.

Structural notes: badges are always realisable (they come from a real orientation), so no badge sequence can be impossible; the depth floor 5 rejects only trivially-close scrambles. The start state therefore always has `L1 = sum |out(v) - badge(v)| >= 4` and even (each flip changes L1 by -2, 0, or +2; measured start L1 over seeds 1..2000 ranges 4..20, below). No deal starts already won: `depth >= 5` implies `start` does not satisfy the badges.

Boot seed: `?seed=N` harness path first (negative seeds legal, coerced with `| 0`), else `(Date.now() | 0)`. AGAIN re-deals the boot seed identically. No daily mode, no `Date` read after boot, no new randomness at start or restart. The deal uses a variable number of rng draws (rejection loop); mirror parity is on `badges`, `start`, `expertMoves`, `depth`, `budget`, and `attempts`, asserted field for field (Story 269).

**Solver, budget, and the expert (the pure probe).** Breadth-first search from the dealt start orientation over the flip graph (13 neighbours per state, one flip each) to the first state satisfying `out(v) == badge(v)` for all `v`. Neighbours expand in edge index order 0 to 12 everywhere (UI-independent; JS, mirror, and hints all agree). Visited is keyed by the canonical state string: heads joined by commas, e.g. `0,0,0,1,1,2,2,3,4,4,5,6,7`. First goal dequeued wins; the path is reconstructed from parents. The state space is 8192 orientations (2^13), so BFS runs in well under a millisecond and `expert(seed)` is pure with no DOM access, no storage access, and no mutation of live state. Tie-breaking is therefore deterministic and mirror-reproducible.

Budget: `budget(seed) = depth(seed) + SLACK` flips (units: flips), `SLACK` = 2 flips. Budget range over seeds 1..2000: 7 to 13 flips (measured depth distribution below: depth 5 on 173 seeds, 6 on 183, 7 on 518, 8 on 362, 9 on 311, 10 on 247, 11 on 206). The player sees the budget at run start as exactly `Flips left: N` and it decrements by 1 per committed flip, including flips that make no progress. No flip is refunded except through UNDO. `expert(seed)` plays its solved path and never touches the slack.

`expert(seed)` return (probe v1, binding): `{seed, badges, start, target, scrambleEdges, K, attempts, expertMoves, depth, budget, score, solved}` where `badges` and `start` and `target` are 9-integer and 13-integer head arrays (0-based junction ids), `scrambleEdges` is the drawn-order edge index list, `expertMoves` is an edge index array (shortest flip sequence from `start` to a satisfying orientation), `score` is the scoring rule below of playing `expertMoves`, and `solved` is `true` for every deal by the deal construction above. `expert(seed)` derives everything from the seed alone; it never reads the live run.

Probe (`window.__oneway`, version `1`, read-only except `expert`). Members: `version` (the number 1); `config()` (fresh copy of CONFIG: 5 numeric keys + `BEST_KEY`); `bounds()` (fresh `{min, max}` per numeric key); `state()` (`'TITLE'` / `'RUN'` / `'END'`); `badges()` (fresh copy of the 9 dealt badges, or `null` on TITLE before the first deal); `heads()` (fresh copy of the 13 current heads, or the dealt start on TITLE after boot deal is shown in preview, else `null`: the boot deal is computed at boot for the TITLE preview (badges and start heads shown as a static preview, not playable); `heads()` and `counts()` return that preview until Start commits the same deal into RUN; before any deal exists (only if boot deal computation is deferred), both return `null`; the harness asserts the preview-present behaviour, not the null branch, on the shipped path); `counts()` (fresh copy of the 9 current `out` counts computed from heads, or `null` before the first deal); `used()` (integer flips committed); `flipsLeft()` (integer budget remaining); `history()` (fresh copy of committed edge indices in commit order); `best()` (sanitized stored best integer, 0 when no valid record); `expert(seed)` (pure, above). Nothing in RUN renders probe-only data beyond the player-visible arrow map, counts, and badges, which are also on screen.

**Scoring (exact, with units).** All scores are unitless points (pts) except `matches`, which is counted in junctions (0..9). `used` = flips committed this run (integer flips, 0..budget). `matches` = number of junctions `v` (0..8) where `out(v) == badge(v)` at END (integer junctions, 0..9; equals 9 exactly on a win).

- Win score: `score = max(0, PTS_WIN_BASE - PTS_WIN_PER_FOLD * used)` pts. Defaults `PTS_WIN_BASE` 500 pts, `PTS_WIN_PER_FOLD` 20 pts per flip: expert scores 400 pts (depth 5), 360 pts (depth 8), 280 pts (depth 11). Range over seeds 1..2000: 280 to 400 pts (below).
- Lose score: `score = max(0, floor(PTS_LOSE_MAX * matches / NV))` pts, `NV` = 9 junctions, `PTS_LOSE_MAX` = 200 pts. Lose with 8 matches scores `floor(200 * 8 / 9)` = 177 pts; 7 matches 155 pts; 6 matches 133 pts; 5 matches 111 pts; 4 matches 88 pts; 3 matches 66 pts; 2 matches 44 pts; 1 match 22 pts; 0 matches 0 pts. Max lose 177 pts < min expert win 280 pts and < any player win inside budget (worst in-budget win at budget 13 scores `max(0, 500 - 20 * 13)` = 240 pts).

Score is computed once at END from the final state only; the HUD shows flips left and matched count, never points. Best-score persistence per the storage rule below.

**States, inputs, transitions (binding).** States on one screen: `TITLE`, `RUN`, `END`. `RUN` substates: `BUILD` (choosing a street to flip, nothing committed) and `LOCK` (the commit guard after a committed flip). No pause state; tab hidden or window blur during RUN changes nothing and replays no input on return.

BUILD selection model: there is no arming step. In RUN/BUILD every street is flippable immediately: tapping a street (or its arrow) commits exactly one flip of that street. The status line in BUILD with no recent commit reads `Flips left: N. Matched: M of 9.` (N = budget remaining flips, M = current matched junctions). After a committed flip the status line names the transferred unit (below) until the next input. No selection highlight exists to persist; the only transient highlight is the post-flip endpoint flash (visual, Palette owns it; the readable-state contract is the counts in words).

Inputs (pointer and keyboard parity, normative). Every pointer action has a keyboard equivalent with identical state effect. `e.repeat` is ignored for flip, undo, and start/again. Ctrl/Cmd/Alt never drive the game. Space/Enter on a focused button fires once only.

- Start / Again (button `Start` / `Again`; `Space`/`Enter` non-repeat while TITLE/END focused).
- Flip street `i` (tap the street line or its arrowhead; keys `1` to `9`, `0`, `Q`, `W`, `E` select edges 0 to 12 in edge index order: `1`=edge0, `2`=edge1, `3`=edge2, `4`=edge3, `5`=edge4, `6`=edge5, `7`=edge6, `8`=edge7, `9`=edge8, `0`=edge9, `Q`=edge10, `W`=edge11, `E`=edge12. Letter case is ignored (`q` = `Q`). Each street control carries its edge label as accessible name (below).
- Undo (UNDO button, `U`; single level only; restores the exact pre-flip snapshot including heads, counts, used, flips left, history, and matched count; never crosses END).

Commit guard: flip inputs are ignored for `ANIM_MS` 120 ms after a committed flip (`LOCK` substate). Undo stays live inside the guard window. Guard expiry returns to `BUILD` with no copy change.

Transitions:

- TITLE on Start: deal `bootSeed`, enter RUN/BUILD with the dealt start orientation, used 0, flips left = budget, history empty.
- RUN flip (legal street): commit per above (push one undo snapshot, append one history row, apply the flip rule, update counts), enter RUN/LOCK, then RUN/BUILD (or END, below).
- Win is checked before budget: if the flip makes every junction matched, enter END win immediately, even on the budget-th flip. Budget expiry (`used` reaches budget with at least one junction unmatched) enters END lose. There is no collapse end: the graph never shrinks, so a lose is always the budget branch.
- END on Again: re-deal the boot seed identically, enter RUN/BUILD as above. END has no other exit; reload returns to TITLE.

**Storage (exact).** One key only: `flambeee-oneway-best`, value `JSON.stringify(integer)`, accepted range finite integers in [0, 99999999], written at END only when the closing score strictly beats the stored best. Read/write wrapped in try/catch with an in-memory fallback; corrupt, fractional, negative, or oversized values sanitize to 0 and never display; denial is silent (no error copy, no console error). `hasBest()` is the single predicate for every best display; no display ever prints a fabricated 0. Fresh END copy is exactly `No best score yet.`; with a record, `Best score: N.` No plays counter, no second key. This follows `docs/play-counter-pattern.md` (single best-score key shape; the plays family is not used here).

**CONFIG table (single file location: the `CONFIG` block at the top of the game script in `website/games/oneway.html`; `CONFIG_MIN`/`CONFIG_MAX` cover numeric keys only; `BEST_KEY` excluded; `bounds()` exposes the same table).** `NV` = 9 junctions, `E` = 13 streets, the edge list above, the deal draw order above, and the BFS neighbour order above are frozen structural constants beside CONFIG, not keys.

| Name | Default | Min | Max | Unit | Location |
|---|---|---|---|---|---|
| `SLACK` | 2 | 1 | 3 | flips | `website/games/oneway.html` CONFIG |
| `PTS_WIN_BASE` | 500 | 300 | 800 | pts | `website/games/oneway.html` CONFIG |
| `PTS_WIN_PER_FOLD` | 20 | 10 | 40 | pts per flip | `website/games/oneway.html` CONFIG |
| `PTS_LOSE_MAX` | 200 | 100 | 250 | pts | `website/games/oneway.html` CONFIG |
| `ANIM_MS` | 120 | 80 | 250 | ms commit guard | `website/games/oneway.html` CONFIG |
| `BEST_KEY` | `flambeee-oneway-best` | exact string | exact string | storage key | `website/games/oneway.html` CONFIG |

Changing any default after the proof runs requires re-pinning the scoring, edge-case, pinned-vector, and mirror sections in the same PR; silent reuse of pinned vectors or balance figures is forbidden (Session 100 erratum precedent).

**Exact copy (plain punctuation, no em dashes, no AI tells).** Palette owns all visual direction and presentation. The following copy is exact (player-facing strings, punctuation plain ASCII). Every state the player must distinguish is readable without colour alone: each junction shows its current count against its badge in words, each street shows its arrow direction, and END repeats both count lines in words.

- TITLE: heading `ONEWAY`, tagline `Reverse one street at a time. Match every count.` How-to lines exactly: `Each street points out of one junction.` / `Reverse a street to move its count to the other end.` / `Win when every count matches its badge. Lose when the flips run out.` START button `Start`.
- RUN badge and count reading: badge line, visible for the whole run, exactly `Badges 1 to 9: 1 1 3 1 2 2 0 1 2.` (9 integers, dealt badges in player junction order 1 to 9, space separated). Each junction control reads in words its current count and badge, e.g. junction 3 reads `Junction 3: count 1 of badge 3.` (exact pattern `Junction K: count C of badge B.` with K 1-based, C current out count, B badge). Matched junctions read `Junction K: count C of badge B. Matched.` (suffix ` Matched.` present exactly when C == B).
- RUN status defaults: `Flips left: N. Matched: M of 9.` (N = budget remaining flips, M = current matched junctions).
- Post-flip status (exact): `Street 3-4 reversed. Junction 3 now 2, junction 4 now 1.` Pattern: `Street A-B reversed. Junction A now X, junction B now Y.` with A, B the street endpoints in player numbers (min first), X the new count at A, Y the new count at B. One new count may equal its badge; the line never claims a match beyond the counts shown.
- Street controls: each street carries its endpoint label as accessible name exactly `Street A-B` (A, B player numbers, min first, e.g. `Street 1-4` for edge 1). The direction is readable from the rendered arrow and from the two endpoint count lines; no street control name encodes direction (direction lives in the map and in `heads()`).
- UNDO button: `Undo`. Undo ok status exactly `Flip taken back.` Undo empty status exactly `Nothing to take back.`
- History rows: one per committed flip in commit order: `1. Street 3-4 reversed.` (1-based; endpoints player numbers min first). Visible in RUN and on END.
- END win: `Counts matched.` then `Badges 1 to 9: 1 1 3 1 2 2 0 1 2.` then `Your counts: 1 1 3 1 2 2 0 1 2.` then `Flips used: W of B.` Score line per the storage rules above (`No best score yet.` / `Best score: N.`). AGAIN button `Again`.
- END lose (budget out): `Out of flips.` then the badge line as above, then `Your counts: C1 C2 C3 C4 C5 C6 C7 C8 C9.` (final counts, player order), then `Matched junctions: M of 9.` then the score line. AGAIN `Again`. There is no other END branch.

Onboarding order (first 30 seconds, binding): TITLE how-to (3 lines above) then Start; first RUN screen shows the arrow map, the badge line, per-junction count lines, `Flips left` HUD, and `Matched: M of 9` with M from the dealt start. The first flip needs no tutorial overlay; the post-flip status line names the street and both new counts before the next input. Blocked inputs (E2) are silent no-ops, never a modal.

**Edge cases E1-E12 (binding).** E1 (illegal flip): there is no illegal-flip input in RUN/BUILD: every street key and every street tap is a legal flip, including flipping the same street twice in a row. A flip inside the commit guard is ignored (E7), never charged. No status error exists for a flip; no copy is needed and none is shown. E2 (street key beyond RUN): street keys (`1`..`9`, `0`, `Q`, `W`, `E`) and `U` outside RUN/BUILD are no-ops (TITLE ignores them; END ignores them). They spend nothing and show no error copy. E3 (undo): single-level only. Undo restores the exact pre-flip snapshot (heads, counts, used, flips left, history length, matched count). Spam toggles at most two states (flip street back and forth via UNDO alternating with re-flips; UNDO itself never pushes a new snapshot). Undo with no snapshot reads `Nothing to take back.` and changes nothing. Undo never crosses END (END has no undo binding) and never refunds a flip except by restoring the snapshot. Note: flipping the same street a second time is a normal charged flip, not an undo; it appends history and decrements flips left. E4 (uninformative flip): a flip that increases L1 distance to the badges is legal and charged (flips left decrements, history appended). No error copy. END lose scores by matched junctions (above). The player can always spend budget badly. E5 (matched junction broken): flipping a street touching a matched junction breaks that match (and may create or break the other endpoint's match). This is legal, charged, and shown in the post-flip status line by the new counts. No warning copy exists; the counts themselves are the warning. E6 (win on budget-th flip): WIN (win checked before budget, above). A win at `used = budget` scores `max(0, 500 - 20 * budget)` (240..360 pts by budget 13..7), still above max lose 177 pts. E7 (double-fire): collapses to one flip per gesture (`e.repeat` suppressed, 120 ms flip lock, focused-button single fire). Rapid street taps inside the guard are ignored, not queued. E8 (storage): denial/corruption sanitizes silently to no record (one key only, no error copy, no console error; above). E9 (reload): reload mid-run restarts at TITLE with a fresh boot seed; partial progress lost by design; best persists if already written at a prior END; no run state persisted. E10 (count integrity invariant): in every state, `sum(out) = 13`, each `out(v)` is in [0, degree(v)], and each street head is one of its two endpoints. A state violating any of these is a blocking defect (the harness asserts the invariant after every flip on every tested seed; do not ship). Symmetric impossible-state guard to CREASE E10. E11 (solver / mirror drift): BFS neighbour-order, deal draw-order, or flip-model drift between JS and the Python mirror is FAIL tripwired by the pinned vectors (below) and seeds 1..200 equality (Story 269). E12 (mulberry32 slip / deal loop): desynchronises every deal; guarded by seeds 1..200 equality and the three pinned vectors (full `badges`, `start`, `expertMoves`, `depth`, `budget`, `attempts` equality asserted, not score alone). A deal needing more than 20 attempts in either implementation is FAIL (measured max 3 over seeds 1..2000, below).

**Failure modes (what the player sees when things go wrong).** Budget exhausted short of the counts: END lose copy (above) shows the badge line, then the final counts line, then the matched count. No partial reveal earlier; badges and counts are shown from run start so a lose is legible as "you ran out of flips with these counts left to fix," never as hidden information. Storage blocked: identical play; END shows `No best score yet.` (or the in-memory best only if a prior END this page-load wrote one; in-memory fallback never fabricates a persisted record across loads). Tab hidden mid-run: no state change, no penalty, no input replay.

**Balance numbers (computed for the contract from the mechanic exactly; recorded verbatim, never re-measured differently).** Seeded balance over seeds 1..2000 with `SLACK` 2, depth floor 5, `K` 7..11 (expert = BFS shortest path; random = uniform over the 13 edge indices via `mulberry32((seed + 1000003) | 0)`, one draw per flip, charged per commit until budget or win; naive overfull-junction fixer = at each step take the lowest-index junction `v` with `out(v) > badge(v)` and flip its lowest-index outgoing street, else flip edge 0, charged per commit until budget or win; greedy one-ply deficit minimizer = prefer an immediately winning flip (ties lowest edge index), else the flip minimising `L1 = sum |out(v) - badge(v)|` after the flip, preferring flips that strictly reduce L1, ties by lowest edge index, charged per commit until budget or win):

| Policy | Win rate | Mean score (pts) | Median (pts) | Min | Max |
|---|---|---|---|---|---|
| expert | 1.0000 (2000/2000) | 339.8 | 340 | 280 | 400 |
| random | 0.0000 (0/2000) | 59.1 | 66 | 0 | 155 |
| naive overfull-fixer | 0.0580 (116/2000) | 99.8 | 88 | 0 | 400 |
| greedy one-ply | 0.2015 (403/2000) | 185.0 | 155 | 66 | 400 |

Expert depth over seeds 1..2000: depth 5 on 173 seeds, 6 on 183, 7 on 518, 8 on 362, 9 on 311, 10 on 247, 11 on 206; budgets 7/8/9/10/11/12/13 respectively. Distinct badge vectors over seeds 1..2000: 1642. Deal attempts: 1 on 1888 seeds, 2 on 107, 3 on 5 (max 3). Start L1 distance to badges: min 4, distribution 4:16, 6:143, 8:458, 10:641, 12:482, 14:183, 16:59, 18:14, 20:4 (even integers, as above requires).

Pass thresholds (Story 269 balance leg; any miss is FAIL 1, never a silent re-pin):

- Expert win rate equals 1.0000 over seeds 1..2000; every seed depth in [5, 11] and budget in [7, 13] asserted 2000/2000; expert mean >= 300 pts (measured 339.8), median >= 300 (measured 340), min >= 260 (measured 280).
- Random win rate = 0.0000 over seeds 1..2000 (measured 0; any random win is a deal defect signal and fails the leg) and random mean <= 90 pts (measured 59.1); naive win rate <= 0.12 (measured 0.0580) and naive mean <= 150 pts (measured 99.8); greedy win rate <= 0.30 (measured 0.2015) and greedy mean <= 250 pts (measured 185.0).
- Ordering: expert mean > greedy mean > naive mean > random mean (339.8 > 185.0 > 99.8 > 59.1).
- Pinned vectors (below) reproduce field for field; seeds 1..200 mirror equality (`badges`, `start`, `expertMoves`, `depth`, `budget`, `attempts`, `score`) holds 200/200.

Why these thresholds: the expert never loses (budget proves it), and no cheap policy comes close (best competitor wins 20.15% of seeds and scores barely half the expert mean). The gap proves the orientation grammar is load-bearing: winning requires planning transfers along edges under a fixed total, not fixing the first surplus junction seen (naive 5.80%) or greedily cutting distance (greedy 20.15%). `SLACK` 2 buys two mistakes beyond optimal play; thresholds leave headroom for re-measurement noise while still failing a broken deal or solver.

Seeds and run count: balance seeds 1..2000 (2,000 deals, one run each per policy, 8,000 policy runs total); mirror equality seeds 1..200; pinned vectors seeds 7, 42, 1371.

**Pinned seed vectors (binding).** Deal via the deal above (draws `K`, then 13 target bits, then `K` Fisher-Yates swaps). Badges written for junctions 0 to 8 (player 1 to 9). Heads written per edge index 0 to 12 (0-based junction ids). Each expert move is an edge index (flip that street). Counts written for junctions 0 to 8 after each flip. The harness asserts every field, not score alone. Score check: `max(0, 500 - 20 * depth)` gives 360 (depth 7), 340 (depth 8), and 280 (depth 11).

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

Consistency rule for Story 269: these vectors are reproduced by replaying `expertMoves` under the flip rule above from `start` to a count-satisfying orientation, and by re-running the deal above from the same seed to the same `badges`, `start`, and `attempts`. Any vector that cannot be replayed both ways is a contract defect: fix the contract before building, never patch the vector to fit broken code. The harness must not assert that `expertMoves` equals `scrambleEdges` (seed 42 expert path differs from its scramble); it asserts the count predicate and the pinned `expertMoves` exactly.

**Plan B cut order (unhappy path).** Cut in this order, re-measuring balance and re-pinning the scoring, edge-case, pinned-vector, and mirror sections in the same PR on every step, never silently reusing pins: (1) UNDO drops entirely (button, key, snapshot state excluded; status copy removed; pinned vectors unchanged because the expert never undoes). (2) Lose partial credit flattens (`PTS_LOSE_MAX` effect drops to 0; every lose scores 0 pts; win scores and vectors unchanged; thresholds re-measured; only fires if the lose formula rounds or displays wrong). (3) `SLACK` drops 2 to 1 (budget depth+1 flips; re-pin; only if play testing shows budgets trivially loose). Never cut: the edge-reversal flip grammar on the fixed 9-junction, 13-street graph; the head-out count reading; the seeded deal with depth floor 5; the solver-derived budget; the pure deterministic deal; the pure `expert(seed)` probe; the count-match win predicate; the commit guard; `e.repeat` suppression; the single sanitized best key with `hasBest()` copy; 44 px letter-identical street targets; or zero overflow at 375x667 and 320x568. If `expert(seed)` cannot be built pure and mirror-exact, the story does not ship; a live-only score is not a Plan B. Onboarding copy above is never cut to save space; shorten how-to lines only by dropping the third line, never by shrinking targets or removing the badge and count display.

**Mechanic record (summary, contract section 6).** Rule: flip = reverse one street's arrow on the fixed graph (9 junctions, 13 streets, edge list above); head-out counts change at exactly the two endpoints. Deal: seeded hidden target orientation (mulberry32 draws `K`, 13 bits, Fisher-Yates, rejection on BFS depth < 5); badges = target counts; start = target with `K` streets flipped; budget = BFS depth + 2. Win: every junction count equals its badge. Lose: budget out. Scores: win `max(0, 500 - 20 * used)` pts; lose `max(0, floor(200 * matches / 9))` pts. Pins: seed 7 (depth 7, budget 9, score 360), seed 42 (depth 8, budget 10, score 340), seed 1371 (depth 11, budget 13, score 280) with worked count sequences. Balance: expert 339.8 pts mean / 1.0000 win; greedy 185.0 / 0.2015; naive 99.8 / 0.0580; random 59.1 / 0.0000 over seeds 1..2000. Roster: 20 games, 6 apps, 27 pages, 26 hub cards, sitemap 27, cache 60, precache 33, hero twenty.

## 7. The v0.79.0 roster counts (contract section 2.2)

Formulas: `GAMES = 20`. `APPS = 6` (unchanged). `PAGES = 1 + GAMES + APPS = 27`. `HUB_CARDS = GAMES + APPS = 26`. `SITEMAP_LOCS = 27`. `CACHE_VERSION = 59 + 1 = 60` (one bump, one line, `website/sw.js` line 21, rides Story 268). `PRECACHE_ENTRIES = 32 + 1 = 33` (`./games/oneway.html` immediately after `./games/crease.html`). `HERO = "Twenty games, one arcade. All free, all in your browser."` (`website/index.html` hero paragraph). `VERSION = (0, 79, 0)` for v0.79.0. Version heading regex `<h3>v(\d+)\.(\d+)\.(\d+)` must parse to (0, 79, 0) in repo after the release commit and served after deploy. Hub About counts are catalog-derived (count rendered cards); verify, do not hand-edit.

| Surface | At base `dfe84b9` | After Story 268 (dev PR) | After release commit |
|---|---|---|---|
| Games | 19 | 20 | 20 |
| Apps | 6 | 6 | 6 |
| Pages | 26 | 27 | 27 |
| Hub cards | 25 | 26 | 26 |
| Sitemap locs | 26 | 27 | 27 |
| Cache | 59 | 60 | 60 |
| Precache | 32 | 33 | 33 |
| Hero | Nineteen | Twenty | Twenty |
| What's New heading | v0.78.0 | v0.78.0 (unchanged in dev PR) | v0.79.0 |
| Version tuple | (0, 78, 0) | (0, 78, 0) | (0, 79, 0) |

Card placement and copy (contract section 2.1, binding): the ONEWAY card appears immediately after the CREASE card (DOM order after the CREASE card's closing element) as the twentieth game card, twenty-sixth card overall (20 game cards + 6 app cards). No other card moves. Name `ONEWAY`. Description `Nine junctions, thirteen one-way streets. Reverse a street to move its count, and match every badge before the flips run out.` Image alt `ONEWAY game screen showing a street map with arrows, junction counts, and a badge line`. Play link `games/oneway.html`. Head elements in `oneway.html`: title `ONEWAY - Flambeee`, canonical `https://flambeee.com/games/oneway.html`, og:title `ONEWAY - Flambeee`, og:description identical to the card description, JSON-LD `VideoGame` name `ONEWAY - Flambeee` with the same description, exactly the standing 7 head elements. Capture `website/assets/game-oneway.png`: a real 1280x800 capture from the shipped game in RUN mid-sequence (at least three flips committed, history rows visible, badge line visible; IHDR 1280x800; not in `PRECACHE_URLS`; synthetic or drawn captures forbidden). No `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change. What's New moves to v0.79.0 in the release commit only, never in a dev PR.

Sitemap: one loc added, `https://flambeee.com/games/oneway.html`, consistent with the shipped loc shape; count 26 to 27 verified by counting locs, never by hand-asserted total alone in copy.

## 8. Deliberately excluded (contract section 7)

- **No FPS, no controller, no gamepad work, no native build, no seventh app, no Flambeee Apps work.** Scope stays browser, same stack, game 20 (guardrail 7). The physical gamepad gate stays OPEN-BLOCKED-ON-HARDWARE (decision 003 as amended); ONEWAY ships touch and keyboard copy only and no controller claim anywhere. Allowed hardware wording, verbatim and unused here: `Controller support is new and unverified on physical hardware.`
- **No traffic numbers** in release notes, blog, What's New, or the noon Bluesky post, and no read of `docs/traffic` this session. Measurement window runs to 2026-12-31 (guardrail 3, decision 026 stands).
- **No distribution actions** beyond standing cadence (guardrail 4): memo stays parked, 0 actions, no new channels.
- **No hardware claim** of any kind, including transport claims for the release. Synthetic proof closes nothing.
- **No changes to the other 19 games or the 6 apps.** No `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change. No daily mode in ONEWAY.
- **No reskin and no inversion:** the Wave 1 scan (Half and Half, T-DAY, Click Speed Test and their three inversions) is background only; none of the six is built, adapted, or used as a scope input (guardrail 2; section 5 verdict).
- **No second cut.** v0.79.0 is the only version this session may ship, and only through the section 9 gate order. Miss the gate, no cut (guardrail 1).
- **No adding `release-gate.py` to the repo.** Story 254's `flambeee-team/release-gate.py` stays untracked outside the repo; the release wave runs it and records the exit (section 9 step 8).
- **No unrelated cleanup** of carried non-blockers. No history rewrite, no force push, no force tag. No `src/` work (src retired Session 57). No cron or config change in Waves 1-2.
- **No decision-record rewrite by Rook in this wave.** Decision 034 is Quinn's (Story 270); the contract is its binding input. Decisions 003, 026, 030, 031, 032, 033 stand; this decision cites them and changes nothing in them. No visual decision is made here (Palette owns all visual direction); the copy above specifies behavior and readable state only.

## 9. Release-wave handoff (contract section 5.2; do not do this in Waves 1-2)

One cut only, single version **v0.79.0**, strict order, earned only if the gates pass:

1. Confirm the 01:55 dev PRs are open, MERGEABLE, peer-reviewed APPROVE, `design-review.md` APPROVED with 0 blocking findings, `qa-results.md` GO with 0 blocking defects. If any gate is missing or fails, DO NOT merge, tag, or cut; v0.79.0 holds for Session 103 and the session reports the exact failed gate (guardrail 1).
2. Merge the Game 20 PRs in order: Riven's Stories 267+268 PR first (cache 60, precache 33), then Kai's Story 269 PR (pins 60). Verify merged state on `origin/main` (20 games, 6 apps, 27 pages, 26 hub cards, sitemap 27, cache 60, precache 33, card after CREASE, hero twenty).
3. Release commit on main: BLOG.md Session 102 post prepended, `docs/roadmap.md` v0.79.0 entry, `website/index.html` What's New v0.79.0, sanctioned release-wave pins re-pinned (`dev/live-channel-proof.py`, `dev/discovery-proof.py`, and any contract-named pin). Push.
4. Annotated tag `v0.79.0` on the release commit, pushed; `gh release create v0.79.0` published (not draft) with release notes naming Game 20 ONEWAY, zero traffic numbers, no hardware claim.
5. `scripts/deploy-website.sh` then `--check`; live verify heading v0.79.0, hero twenty, cache 60, precache 33, sitemap 27, `dev/site-smoke.py` live 27/27 PASS.
6. Vigil PASS on release artifacts before public staging completes; fix and re-run on any block.
7. Stage the Bluesky announcement via `scripts/flambeee-stage-post.py` (validated, `--check` exit 0, under 280 graphemes, includes https://flambeee.com, names Game 20 ONEWAY, no transport or hardware claim, zero traffic numbers; noon cron posts it).
8. Run `flambeee-team/release-gate.py`, record exit and output verbatim.
9. Write `release-chain.md`, append Session 102 to `SESSION-LOG.md`, write `memory/flambeee-session-2026-12-28.md`, update `docs/roadmap.md`. Truncation order: cut, deploy, chain, log, memory; anything unreached is a named open item, never a faked pass.
10. Do not read, quote, or publish traffic figures: traffic stays dark until 2026-12-31.

Version tuple for v0.79.0: (0, 79, 0). What's New moves to v0.79.0 in the release commit only, never in a dev PR.

Dev/QA acceptance plan for the 01:55 wave (contract section 5.1, summarized): Riven, Stories 267+268 (one PR: `website/games/oneway.html` new, ONEWAY hub card after CREASE and hero line to twenty, `website/sw.js` cache 59 to 60 and one precache insertion after `./games/crease.html`, `website/sitemap.xml` one loc, `website/assets/game-oneway.png` real 1280x800 RUN capture; Kai peer-reviews; Riven never edits a harness to make the game pass). Kai, Story 269 (one PR: `dev/oneway-proof.py` new and the contract section 3.4 roster pin sweep only, including discovery S4; Riven peer-reviews; Kai never edits `website/`). Scout QA GO required with 0 blocking defects, including real-input full win at 1280x800 and 375x667, lose path at 320x568, undo, reload, blocked storage, keyboard parity, zero overflow, 44 px targets, and the red anchor evidence (exit 2, findings named). Rook design review APPROVED with 0 blocking findings required, with the red anchor run as part of the evidence. Balance proof: `dev/oneway-proof.py` balance leg, seeds 1..2000, thresholds above verbatim; independent Python mirror seeds 1..200 bit-exact plus pins 7/42/1371. Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3 on every harness run in the wave. Gate order (guardrail 5): single HTML page, real-browser harness with red anchor, Rook design review APPROVED zero blocking, Scout QA GO, then the cut. No gate skipped to make 02:55.

## 10. Hardware gate (unchanged)

The physical gamepad gate stays **OPEN-BLOCKED-ON-HARDWARE** (decision 003 six-step protocol as amended Session 96). Allowed wording only, verbatim: `Controller support is new and unverified on physical hardware.` ONEWAY ships no controller copy and no FPS or controller work exists in this session. No controller hardware claim may appear anywhere: not in page copy, not in release notes, not in the blog, not in Bluesky, not in harness output. Synthetic proof closes nothing. Decision 003 as amended stands; do not relitigate it. The gate closes only when a human with a physical pad runs the decision 003 protocol to completion in one session on one recorded device.

## 11. Definition of done and still-open items

**Definition of done (whole Session 102):** v0.79.0 tagged, released, deployed and live-verified (20 games, 6 apps, 27 pages, 26 hub cards, sitemap 27, cache 60, precache 33, hero twenty, version tuple (0, 79, 0)), both dev PRs merged with heads verified as ancestors of `origin/main`, Vigil PASS recorded, Bluesky staged (not posted) for the noon cron, `release-gate.py` run with exit recorded. If the budget truncates, the cut and deploy stand and every unreached artifact is a named open item in the last artifact that landed. A partial cut is reported partial, never faked. If any gate is missing or fails, no cut happens: v0.79.0 holds for Session 103 and the session reports the exact failed gate (guardrail 1).

**Story 270 docs completion (this decision):** stories 267-270 in `docs/stories/`, this decision 034, the four Wave 1 market artifacts byte-identical, and `flambeee-team/requirements-handoff.md`; one docs branch `session102-quinn-stories` from `origin/main` `dfe84b9`, exactly one docs PR against `main`, opened by Quinn and merged by the parent before the 01:55 wave. Zero code bytes, zero website bytes, zero dev harness bytes.

**Still open after this session (unchanged, not parked questions):** measurement window to 2026-12-31 (no traffic numbers, no distribution call before then); distribution parked on Jake's pick from the memo (0 actions); FPS gate OPEN-BLOCKED-ON-HARDWARE (a human with a physical pad runs the decision 003 protocol); Flambeee Apps gate shut on zero demand; directive 6 (originality) stands; directive 7 (expansion) stands; Story 254 `release-gate.py` stays untracked outside the repo (flag only, do not add this session); carried deadline: the pre-registered 2026-12-31 close plan (metric, source, decision thresholds, which call each band hands back to Jake) must be on disk, written blind, by close of the 2026-12-30 session; if it is missing by then, 2026-12-31 runs C first, no game.

**Open questions:** none blocking. No question is parked on the CEO. Items explicitly deferred by ruling, not gaps: measurement-window read (2026-12-31), distribution channel pick (Jake), FPS hardware protocol (decision 003), Apps demand (gate shut), and the pre-registered 2026-12-31 close plan due on disk blind by close of the 2026-12-30 session (not this session's scope). If the dev wave finds the orientation model unbuildable as pure `expert(seed)` + mirror-exact within one wave, that is a gate failure under guardrail 1 (no cut, hold for Session 103), not a license to simplify the flip rule; report the exact failed gate.

Citations: `flambeee-team/session-plan.md` (Session 102, ruling A, product bet, state translation, Wave 1 evidence, stories 267-270, release-wave handoff), `flambeee-team/design-handoff.md` (Session 102, Rook, binding, sections 0-8 including the 19-row falsification table and pinned vectors), `flambeee/team/personas.md` (Rook and Quinn roles), `flambeee/team/culture.md` (no AI tells, exact numbers), `docs/roadmap.md` current state (v0.78.0, 19 games, 6 apps, cache 59, precache 32 at base `dfe84b9`), `docs/design-decisions/033-session101-game19.md` (format and mechanic-record precedent, 18-row falsification table), `docs/design-decisions/032-session100-game18.md`, `docs/design-decisions/030-session98-game17.md` and `031-session99-release-completion.md` (contract shape, errata precedent, roster pins), `docs/design-decisions/026-session94-measurement-and-discovery.md` (measurement window), `docs/design-decisions/003-fps-input-gate-session56.md` (FPS hardware gate, OPEN-BLOCKED-ON-HARDWARE), `docs/play-counter-pattern.md` (single best-score key shape), `website/games/stow.html` lines 195-203 (canonical mulberry32 reference text), `website/index.html` (hero line, CREASE card, What's New v0.78.0), `website/sw.js` (cache 59, precache crease entry). Balance and pinned vectors measured for the contract from the section 1.1 to 1.3 model exactly (seeds 1..2000, K 7..11, depth floor 5; wall time about 54 s for the full balance on this box).

## Erratum (Session 102 release wave, 2026-12-28)

Rook's `design-review.md` (2026-12-28 02:30 CST) adjudicated the design contract section 1.12 scenario 2 seed-7 HUD line (`Matched: 1 of 9.`) as a contract transcription error. The binding section 1.1 count definition and the section 1.9 pinned vector give start counts `[3,1,1,2,2,2,0,2,0]` against badges `[1,1,3,1,2,2,0,1,2]`: junctions 2, 5, 6 and 7 start matched, so the correct reading is `Flips left: 9. Matched: 4 of 9.` The shipped `website/games/oneway.html` computes the matched count from the counts and shows 4 of 9; no vector was re-pinned and no game code changed. `docs/stories/267-oneway-the-twentieth-game-session102.md` Scenario 1 and its design acceptance criteria block carry the corrected line, and a release-wave erratum note is appended to `flambeee-team/design-handoff.md`. Rook's three non-blocking findings (NB-1 adjacency list rendering, NB-2 duplicated street tap lanes, NB-3 matched count suffix after the first flip) are recorded as low-severity follow-ups, not ship gates.
