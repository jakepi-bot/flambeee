# 033 - Session 101 game 19, CREASE, one cut v0.78.0 (2026-12-25)

## 1. Header

Date: 2026-12-25. Session: 101. Release target: v0.78.0, Game 19 CREASE, one cut only (jakebot ruling A, quoted in section 2), earned only if the gates pass; if any gate misses, v0.78.0 holds for Session 102 (guardrail 5). Base: `origin/main` `887c8f9` (`release(session100): v0.77.0 FULCRUM, the eighteenth game (blog, roadmap, What's New, docs erratum)`). Current published release: v0.77.0 (annotated tag `v0.77.0` at `887c8f9`, GitHub release published 2026-12-23T09:06:09Z, deployed and live served heading v0.77.0, noon cron posted 2026-12-23T12:05:32Z, release chain written 03:08 CST, complete). Pending release: none. Next release target: v0.78.0, Game 19, earned only if the gates pass.
Stories: 263 (P0, user-visible, Riven, Game 19 CREASE), 264 (P0b, user-visible, Riven, hub card, capture, and cache), 265 (P0c, tooling, Kai, proof harness and roster pins), 266 (P1, docs, Quinn, Session 101 docs PR).
Game name: **CREASE** (working title in `session-plan.md`, confirmed as the shipped name in the binding contract). File: `website/games/crease.html`. Probe: `window.__crease`.
Design contract: `flambeee-team/design-handoff.md`, Session 101 (Rook, binding; section 0 ruling, bet, and state translation, section 1 Story 263, section 2 Story 264, section 3 Story 265, section 4 Story 266, section 5 dev/QA plan and release-wave handoff, section 6 mechanic record, section 7 exclusions). Session plan: `flambeee-team/session-plan.md`, Session 101 (ruling A quoted, product bet, state translation, Wave 1 evidence, stories 263-266, release-wave handoff).
Supersedes: nothing rewritten. Decision 032 (Session 100 game 18) stands as the record of Session 100. Decision 033 follows it: v0.77.0 is the current published release and v0.78.0 is the only version this session may ship, and only through the gate order. Decision 003 (FPS input gate, OPEN-BLOCKED-ON-HARDWARE), decision 026 (Session 94 measurement window), decision 030 (Session 98 game 17), decision 031 (Session 99 release completion), and decision 032 (Session 100 game 18) stand; this decision cites them and changes nothing in them. New evidence only.

**Erratum 2026-12-25 (Rook AMENDMENT section 9, binding):** the worked Example 4 in section 4 below printed the second starting strip as `AB|C|D|FE`; the corrected start is `A|B|D|FE`, which yields the printed `BD|AFE` under fold `c=2, L`. The fold rule, deal, solver, pinned vectors and shipped page were always correct; the example now carries the corrected start. No code changed.

## 2. The scope ruling (jakebot ruling A, quoted in the parts that bind)

Consult 2026-12-25 01:15 CST (2026-10-15 decision rule), 2m 18s, 29 messages, session `local-9a53432046ebd27f36270369a2843587c22fd46161f0d16feb3d192fc4da5d1e`. Question: Session 101 scope from A (build Game 19, one cut v0.78.0), B (quality/patch slice, v0.77.1), C (planning/audit day, no cut), D (other), with the full state attached. **Ruling: A. Build Game 19, one cut v0.78.0, strict gate order.** Quoted in the parts that bind (from `flambeee-team/session-plan.md` Session 101):

> The pitch clears the originality gate or the session falls to C with a named no-cut deliverable. ...
> - B has nothing to fix. 0 open issues, 0 open PRs, no named defect, last release 0 blocking findings. Sweeping a clean floor is manufactured work. Session 93 ruled B dead on these exact facts.
> - C is closed or premature on all three examples. FPS gate is OPEN-BLOCKED-ON-HARDWARE, no controller in hand, and S93 already ruled C out for that reason. Apps one-pager gate is shut on zero demand; don't reopen it. The measurement window runs to 2026-12-31, 6 days out, and traffic numbers are off-limits, so "close prep" now would either read a partial window or write a plan for a read that isn't due.
> - Directive 7 expansion stands and small web games stay. With the floor clean and the gated roads blocked, game 19 is the one productive default. The window bars reading and publishing traffic numbers, not building.

Binding guardrails, quoted (from `flambeee-team/session-plan.md` Session 101, punctuation plain ASCII, meaning unchanged):

> 1. Originality, hard constraint on the mechanic pitch. By 01:55 the plan carries one sentence naming the rule that creates a new decision space and what the player does that games 1-18 did not, plus the nearest shipped game and why the core verb is not that game's grammar. It must not reuse an input grammar or win condition already shipped. The Wave 1 scan is background only: no item from docs/ember-candidates-session101.json and no session-101 inversion (60-second Slime, shared-map neonarcade, reverse-loop WebFrontline) gets a slot. "Trend X, inverted" is a pitch shape, not a mechanic. If no pitch clears by 01:55, the session falls to C, no cut, deliverable = pre-registered close plan for the 2026-12-31 read (metric, source, decision thresholds, which call each band hands back to Jake), written without reading traffic numbers. It does not fall to a reskin.
> 2. Traffic stays dark until 2026-12-31. No traffic, visit, or engagement figure read, quoted, or published in plan, notes, release notes, blog, What's New, or the noon Bluesky. docs/traffic is not an input this session.
> 3. Distribution: 0 actions. Memo stays parked on Jake's channel pick. No new channels, accounts, submissions, or promotion. The noon Bluesky post is standing cadence, not a distribution action.
> 4. Gate order holds: single self-contained HTML page, zero dependencies, zero network after load, no account, at most one sanitized localStorage key per docs/play-counter-pattern.md, 44 px touch targets, keyboard parity, zero horizontal overflow at 375x667 and 320x568, pure seeded deal plus pure expert(seed) probe, real-browser proof harness with red anchor, Rook design review APPROVED zero blocking, Scout QA GO, then cut. No gate skipped to make 02:55.
> 5. One cut only: v0.78.0. No v0.77.1 rider, no extra stories beyond the four-story shape (game, hub card+capture+cache, proof harness+roster pins, docs+decision 033). If any gate misses, no cut; v0.78.0 holds for Session 102, same as SLUICE S98 to S99. Do not rush the red anchor or the review to hit the window.
> 6. Roster arithmetic to hit if it ships: 19 games, 6 apps, 26 pages, 25 hub cards, sitemap 26 locs, CACHE_VERSION 59 on one line, precache 32 (new entry after ./games/fulcrum.html), hero "Nineteen games, one arcade. All free, all in your browser.", What's New v0.78.0.
> 7. Scope: same static browser stack, game 19 only. Not FPS, not native, not Apps, no controller/gamepad/pointer-lock input, no hardware claim, no new app, no hub redesign, no site-wide refactor, no backlog sweep of old non-blocking notes.
> 8. Public copy: claim only what the browser test proved; no em dashes, no AI tells, no unverified phone or hardware language.

Wave ownership (binding): Stories 263 and 264 belong to Riven and 265 to Kai in the 01:55 dev/QA wave (Scout QA GO, Rook design review APPROVED, peer reviews between Kai and Riven). Story 266 belongs to Quinn (docs PR only, parent merges). The 02:55 release wave (parent) ships v0.78.0 after all gates pass. No dev, QA, release, tag, post, deploy, website edit, or cron change happens in Waves 1-2.

## 3. The product bet (Game 19 CREASE)

**A one-dimensional folding puzzle where the board you fold is the state, and the win is the order of the stack.**

- **The rule that creates a new decision space:** the player's only move is a fold. Pick a crease between two adjacent tiles of a seeded strip of distinct labeled tiles and pick which side flips over the other. The folded side mirrors about the crease and lands on top of the stationary side; every folded stack reverses its layer order, and when the folded side is longer its overhang extends past the far edge. The visible state is the ordered stack of layers at each remaining position. Win when the strip has collapsed to one position whose top-to-bottom layer order matches the target order dealt for that seed; lose when it collapses to one position with a different order. No timer.
- **What the player does that games 1-18 did not:** the move changes the shape of the board itself by reflection, and the state that matters is layer order (a stack), not a position, a quantity, a candidate set, or a score. No shipped game has a fold operator, a stack-of-layers state, or a layer-order win condition.
- **Nearest shipped games, named honestly:** STOW places dealt polyominoes on a fixed 6x5 grid with rotations but never reflects or stacks the board and wins on placement; TRACE draws a stroke that becomes walls, not a fold; SLUICE moves quantities between four fixed jugs, no layers. Global ancestors: stamp-folding (map-folding) combinatorics and origami/paper-fold puzzle apps (2D shape fitting, not a seeded stack-order target).
- **Player problem:** the roster has no game where the board itself changes shape on your move and the thing you reason about is the order of layers. 18 games have fixed boards and move things on them; CREASE folds the board.
- **Bar if it ships:** single self-contained `website/games/crease.html` (working name `crease.html`), zero dependencies, zero network after load, no account, at most one sanitized localStorage best-score key following `docs/play-counter-pattern.md`, 44 px touch targets, keyboard parity, zero horizontal overflow at 375x667 and 320x568, a pure deterministic seeded deal generator and a pure `expert(seed)` probe, no timer, no hardware or controller claim.

Rook confirms the bet. The mechanic in section 6 is the contract implementation of this bet with no scope added. If Rook could not state an original mechanic for this bet, the contract would say so and the session would fall to C. It can, and section 5 proves it.

## 4. The state translation (verified from disk and GitHub, 01:10-01:18 CST)

- **Repo base:** `origin/main` = `887c8f9` (`release(session100): v0.77.0 FULCRUM, the eighteenth game (blog, roadmap, What's New, docs erratum)`), `git pull origin main` up to date. Local `main` == `origin/main` == `887c8f9`. Tracked tree clean apart from the Wave 1 market artifacts; untracked carried `dev/proof-logs/*` and `__pycache__/` (do not clean). Wave 1 working changes: `docs/ember-candidates-session101.json` new; `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json` modified (ride Quinn's docs PR, sha256 in Wave 1 evidence below).
- **v0.77.0 status:** annotated tag `v0.77.0` at `887c8f9`, GitHub release published 2026-12-23T09:06:09Z (`isDraft=false`), deployed and live (served heading `v0.77.0`), noon cron posted 2026-12-23T12:05:32Z. Release chain written 03:08 CST, complete.
- **GitHub:** 0 open issues, 0 open PRs. No CI workflows.
- **Roster at base:** 18 games, 6 apps, 25 pages (1 hub + 18 games + 6 apps), sitemap 25 locs, `CACHE_VERSION` 58 (`website/sw.js` line 21), precache 31 entries (`./games/fulcrum.html` last, line 55), 24 hub cards (18 game cards + 6 app cards, verified in `website/index.html`), hero "Eighteen games, one arcade. All free, all in your browser." (line 682 at base), What's New v0.77.0 (line 852, verified in browser source read for this contract).
- **After a v0.78.0 Game 19 cut:** 19 games, 6 apps, pages = 1 + 19 + 6 = 26, hub cards 19 + 6 = 25, sitemap 26 locs, cache 59 (one line, rides the hub PR), precache 32 (new game after `./games/fulcrum.html`), hero "Nineteen games, one arcade. All free, all in your browser.", What's New v0.78.0 in the release commit, version tuple (0, 78, 0).
- **Carried gates (unchanged):** measurement window to 2026-12-31 (no traffic numbers, no distribution call); distribution memo parked on Jake's channel pick (0 actions); FPS physical gamepad gate OPEN-BLOCKED-ON-HARDWARE; Flambeee Apps gate shut on zero demand; directive 6 (originality) and directive 7 (expansion) stand; Story 254 `flambeee-team/release-gate.py` stays untracked outside the repo.

Market scan recorded in Wave 1, explicitly not a scope input (ruling guardrail 1; background only): four `DEFAULT_QUERIES` searches ran 01:11-01:13 CST; `scripts/ember_hot_ideas.py` ranked exactly three hot-idea records against `docs/ember-seen-sources.json` (session 101, date 2026-12-25): Slime Keyboard Escape on Poki (poki.com/blog/2026-on-poki-year-in-review), neonarcade `VIRAL_GAME_IDEAS` catalog (github.com/jverhoeks/neonarcade), and WebFrontline browser RTS (indiedb.com, posted December 23, 2026); `scripts/ember_invert.py` inverted them with explicit distinct axes "session length,social mode,mechanic" (Keyboard in 60 Seconds, neonarcade Together, WebFrontline in Reverse). None of the six gets a slot. Artifacts ride Quinn's docs PR byte-identical: `docs/ember-candidates-session101.json` (new; sha256 `b04323bba16d0f3922b5c1a7deed4439b834807257cd25e319277b4fcee81156`), `docs/ember-hot-ideas.json` (modified; sha256 `55c9eec014b801f15e72c96faf95ce4ac8f7225b30295953c0f620a6d5f05221`), `docs/ember-inverted.json` (modified; sha256 `da0618335752a1d673de8733e18ebbdd79e37d61d53c5e41de1cc03d1ea37b7e`), `docs/ember-seen-sources.json` (modified; sha256 `8452078a0b90c800d2da9e1818dbb2a11e7730a89701ba0fd9fdfcfedb68e455`). Community signal: nothing new from the community (GitHub 0 open issues, 0 open PRs; Bluesky same standing set, 0 unread DMs, 2 conversations read; Vigil no violations). No community input this session.

## 5. The originality call (contract section 1.0)

**Verdict: PASS.** The bet clears directive 6. The claim is falsifiable and stated plainly so the dev wave and the design review can test it:

> **The mechanic:** the player's only move is a fold. Pick a crease between two adjacent positions of a seeded strip of six distinct labeled tiles (A to F, dealt flat in that order) and pick which side flips over the other. The folded side mirrors about the crease and lands on top of the stationary side; every folded stack reverses its layer order, and when the folded side is longer its overhang extends past the far edge. The visible state is the ordered stack at each remaining position. Win when the strip has collapsed to one position whose top-to-bottom layer order equals the target order dealt from the same seed; lose when it collapses with a different order. Fold budget is the solver depth plus slack. No timer.
>
> **What the player does that games 1-18 did not:** changes the shape of the board itself by reflection, and reasons about layer order inside a stack. No shipped game has a fold operator, a stack-of-layers state, or a layer-order win condition.

**18-row falsification table.** A reskin verdict would require the same input grammar producing the same state object under a new skin. No row meets it. Row by row against all 18 shipped games:

| # | Shipped game | Its input grammar and state object | CREASE differs because |
|---|---|---|---|
| 1 | Wordfire | Type whole words against a clock; state is guessed-word letters | No typing, no clock, no word. The input is a crease plus a side; the state is stacks at board positions |
| 2 | Minesweeper | Tap fixed grid cells, flag mines; state is revealed cells and numbers | The board is not fixed: every fold removes positions and stacks layers. Nothing is revealed cell by cell |
| 3 | Simon | Repeat a flashing sequence from memory; state is the recalled sequence | No sequence playback, no memory phase. Every stack stays visible in RUN |
| 4 | 2048 | Slide the whole grid; tiles merge; state is tile values on cells | No slide, no merge, no values gained. A fold mirrors a segment onto the other side and reverses layer order; tiles never combine |
| 5 | Cinder | Type answers to a daily quest; state is quest progress | No typing, no daily quest, no prompt. The player folds the strip |
| 6 | Afterglow | Move through a blind maze from memory; state is position and remaining levels | No movement, no maze, no hidden levels. The strip is fully visible and shrinks by folding |
| 7 | Echo Rounds | Pointer-lock aim and fire in rooms; state is aim, ammo, rooms cleared | No aim, no fire, no rooms, no pointer lock. Inputs are discrete crease and side taps |
| 8 | Typewreck | Timed typing against wreckage; state is typed progress under a clock | No typing, no clock. The budget counts folds, not seconds |
| 9 | SALTLINE | Timed push timing; state is wind and boat position over seconds | No timing verb, no wind, no continuous state. Each fold is a discrete committed move |
| 10 | Empty Hands | Give coins from a row; state is the purse and the row of coins | Coins are given to satisfy a purse. CREASE folds tiles into stacks; nothing is spent, given, or counted as a purse |
| 11 | LIGHTFARE | Move in a dark maze, spend light to look; state is position and light | No maze, no light resource. The full strip and every layer are visible at all times |
| 12 | TRACE | Draw one stroke, then walk the forged maze; state is the stroke and the walk | CREASE draws nothing and walks nothing. The player's stroke is a crease choice, and the board folds instead of becoming walls |
| 13 | TINT | Mix colours from memory daily; state is slider values per round | No sliders, no remembered colour, no daily round. The state is layer order built by reflection |
| 14 | TRIVET | Hold and release one button; state is sway phase and hold duration | No hold duration exists. Every input is a discrete tap or key press |
| 15 | GAVEL | Numeric sealed bid against rivals; state is bank and lot values | No bid, no rival, no bank, no hidden value. The target order is shown in RUN and the player steers stacks to match it |
| 16 | STOW | Rotate and place dealt polyominoes in a fixed 6x5 hold; state is placed cells and cleared rows | STOW places pieces on a fixed grid and clears rows. CREASE never places on a grid, never rotates a piece, and never clears a row; the board itself folds and stacks |
| 17 | SLUICE | Pick a jug, pour to a neighbour; state is four visible amounts and two marks | SLUICE transfers known quantities between fixed jugs. CREASE has no quantities, no capacities, and no neighbour transfer; a fold reflects a whole segment and reverses every stack it carries |
| 18 | FULCRUM | Compose two disjoint groups, weigh; state is the candidate orders still possible | FULCRUM hides weights and narrows an uncertainty set. CREASE shows every tile and every layer; the state is the physical stack order, and the win is matching a shown target order, not eliminating candidates |

**Three shipped games CREASE is explicitly not a reskin of** (per ruling A, nearest roster games named honestly):

1. **STOW** places pieces; CREASE folds the board. STOW never reflects, never stacks layers, and wins on placement and row clears. CREASE has no placement grid, no rotation verb, and no row clear; its only verb reflects one side of the strip over the other.
2. **TRACE** draws a stroke; CREASE folds a strip. TRACE turns player drawing into walls and then walks a maze. CREASE authors no stroke: the crease choice plus side choice is the whole input, and the result is a shorter strip of stacks, not a navigable maze.
3. **SLUICE** pours quantities between fixed jugs; CREASE stacks layers by reflection. SLUICE amounts are numbers clamped by capacities on a path graph. CREASE tiles are distinct labels with no amounts, and a fold's effect is mirror plus stack reversal plus overhang, which has no pour analogue.

**Global ancestors, named honestly:** stamp-folding (map-folding) combinatorics, where a strip stamped 1 to n is folded and the layer order at each position is counted; and origami/paper-fold puzzle apps, which ask the player to fold a 2D sheet to fit a shape. CREASE differs from all ancestors in shipped form: it is one-dimensional with a seeded target order dealt by a reverse scramble from the same seed (section 6), the player must reproduce the exact stack order in a solver-derived fold budget with undo for one step, scoring rewards exact-match positions on a lose, and there is no timer and no 2D shape fitting. Stamp folding counts layers; it does not ask a player to steer a strip to a dealt order. Origami apps fit outlines; CREASE matches a layer permutation. Neither ancestor ships a seeded deal, a pure `expert(seed)` probe, or a best-score key.

**Banned patterns not used:** timed pressure of any kind (Wordfire, Simon, Typewreck, SALTLINE patterns), memory-phase recall (Simon, TINT, Afterglow), hidden-information tapping (Minesweeper), sealed-bid numeric stepping (GAVEL), hold-and-release timing (TRIVET), pointer-lock aim and fire (Echo Rounds), stroke authoring (TRACE), slide-all merging (2048), visible-amount transfer planning (SLUICE), group-weighing queries (FULCRUM), rotate-and-place on a fixed grid (STOW). No doom-like misread, no FPS work, no controller work.

If a future reviewer collapses this mechanic into "a folding puzzle" and shows the input grammar, state object, and win predicate all pre-exist in one shipped game, directive 6 fails retroactively and the correct response is to retire CREASE, not to reskin it. No such row exists in the table above.

## 6. The mechanic record (contract sections 1.1 to 1.9 and 6)

**Board shape (frozen, not tuning):** `N` = 6 tiles labelled `A`, `B`, `C`, `D`, `E`, `F` (the letters are the tile faces; ids 0 to 5 in code). The strip starts flat: position `i` (left to right, `i` = 0..5) holds the single-tile stack `[tile i]`, top first. `N` = 6 is a frozen structural constant beside CONFIG, not a tuning key. The target is a permutation of the six tiles, dealt per seed by reverse scramble below. Win needs an exact match; nothing else wins.

**Fold rule (exact).** A fold is a pair `(c, side)` where `c` is the left-segment length in current positions (`1 <= c <= L-1`, `L` = current position count) and `side` is `L` or `R`:

- `side = R` ("Right over"): the right segment (positions `c..L-1`) flips left over the crease and lands on top of the stationary left segment (positions `0..c-1`). Moving position `c+m` (`m` = 0 for the position closest to the crease) mirrors onto stationary position `c-1-m`. Every moving stack reverses its layer order and is placed on top of the stationary stack it lands on (or stands alone where it overhangs).
- `side = L` ("Left over"): the left segment (positions `0..c-1`) flips right over the crease and lands on top of the stationary right segment (positions `c..L-1`). Moving position `c-1-m` (`m` = 0 closest to the crease) mirrors onto stationary position `c+m`. Every moving stack reverses its layer order and is placed on top of the stationary stack it lands on (or stands alone where it overhangs).

**Stack reversal (exact).** A stack written top-first `[t1, t2, ...]` (`t1` on top) in the moving segment becomes `[..., t2, t1]` after the fold (bottom tile on top), and that reversed list is concatenated on top of the stationary stack: new stack = `reversed(moving) ++ stationary`. Stationary stacks keep their layer order unchanged. Tiles never leave the board: the multiset union of all stacks is always `{A, B, C, D, E, F}`.

**Overhang (exact).** When the moving segment is longer than the stationary segment, the excess moving positions have no stationary partner. They extend past the far edge in mirror order: for `side = R`, moving position `c+m` with `m >= c` lands at line position `-(m-c+1)` relative to the leftmost stationary position (further left as `m` grows); for `side = L`, moving position `c-1-m` with `m >= L-c` lands past the rightmost stationary position. Overhang stacks are reversed moving stacks standing alone. After the fold, positions are renumbered contiguously left to right (`0..L'-1`) preserving line order; tile identities and stack orders are unaffected by renumbering. The player never sees line coordinates, only the left-to-right strip.

**Worked fold examples (binding; the harness asserts these byte for byte).** Stacks are written top-first, positions joined by `|`, tiles as letters.

- *Example 1 (no stacks yet, right over):* start `A|B|C|D|E|F`, fold `c=4, R` (right segment `E,F` over stationary `A,B,C,D`): `E` lands on `D` reversed to `[E]` on top, `F` lands on `C`. Result: `A|B|FC|ED`. Positions 4.
- *Example 2 (overhang, right over):* start `A|B|C|D|E|F`, fold `c=1, R`: stationary `[A]`; moving `B` (m=0) lands on `A` giving `BA`; `C` (m=1), `D` (m=2), `E` (m=3), `F` (m=4) overhang left in that order. Result left to right: `F|E|D|C|BA`. Positions 5.
- *Example 3 (stack reversal on landing):* from state `ABC|D|E|F` (stack `ABC` top-first at position 0), fold `c=1, R`: stationary `ABC` stays; moving `D` lands on top giving `DABC`; `E`, `F` overhang. Result: `F|E|DABC`. The reversed moving stacks here are singletons; Example 4 shows a multi-tile reversal.
- *Example 4 (multi-tile stack reversal):* from state `AB|C|D|E|F`, fold `c=1, R`: stationary `AB` stays (top `A`); moving `C` lands on top giving `CAB`. Result: `F|E|D|CAB`. And from state `A|B|D|FE` (stack `FE` top-first), fold `c=2, L` ("left over" onto stationary `D|FE` renumbered): moving closest `B` lands on `D` giving `BD`; moving `A` lands on `FE` reversed-moving `[A]` on top giving `AFE`. Result: `BD|AFE`. (See the pinned vectors below for multi-step sequences reaching a single stack.)

**Collapse.** Each fold reduces or keeps the position count: `L' = max(c, L-c)` positions. Play ends exactly when `L' = 1` (a single stack of six tiles). No fold is offered at `L` = 1; the run is already in END.

**Reachability (measured exhaustively for the contract, no sampling).** From the flat start, the fold graph at `N` = 6 has 449 reachable states and 144 distinct single-stack orders (of 720 permutations). Expert depth (shortest fold sequence to each target) over all 144: min 3 folds, max 5 folds; distribution: depth 3 on 24 targets, depth 4 on 90 targets, depth 5 on 30 targets. Every dealt target (below) is in this reachable set by construction, and every reachable target is solvable inside its budget.

**Deal generation (exact, pure).** Pure function of `seed`. `rng = mulberry32(seed | 0)` (canonical text, `website/games/stow.html` lines 195-203, copied verbatim; every intermediate op wrapped to 32 bits; the Python mirror in Story 265 must reproduce it bit-exactly).

1. Build the flat strip: six singleton stacks `A|B|C|D|E|F`.
2. Scramble: while positions remain (`L > 1`), draw `c = 1 + floor(rng() * (L - 1))` (1..L-1), then draw `side = (floor(rng() * 2) == 0) ? 'L' : 'R'`, and fold `(c, side)` by the rule above. Record each scramble fold. Stop at one position; its single stack (top-first) is `target0`.
3. Solve: run the expert BFS (below) from the flat start to `target0`. `depth = |expert path|`, `budget = depth + SLACK`.
4. Accept the deal unconditionally. There is no rejection loop, no attempts cap, and no fallback seed: every scramble ends at a reachable target and every reachable target is solvable, so `expert(seed)` always returns `solved: true`. `deal(seed)` returns `{target0, scrambleMoves, expertMoves, depth, budget}`.

Boot seed: `?seed=N` harness path first (negative seeds legal, coerced with `| 0`), else `(Date.now() | 0)`. AGAIN re-deals the boot seed identically. No daily mode, no `Date` read after boot, no new randomness at start or restart. The scramble uses a variable number of rng draws (two per scramble fold); mirror parity is on `target0`, `depth`, and `expertMoves`, asserted field for field (Story 265).

Identity-target note (measured, stated so review does not relitigate it): 10 of seeds 1..2000 deal the identity target `A B C D E F` (expert depth 3). An identity deal is a legal run (the player must still fold the strip to one stack in that exact order); it is not rejected and never re-dealt. Pinned vectors avoid it.

**Solver, budget, and the expert (the pure probe).** Breadth-first search from the flat start over the fold graph to the goal `L` = 1 with stack equal to `target0`. Neighbours expand in this fixed order everywhere (UI-independent; JS, mirror, and hints all agree): for `c = 1, 2, ..., L-1`: move `(c, 'L')`, then move `(c, 'R')`. Visited is keyed by the canonical state string (positions joined by `|`, each stack its tile letters top-first joined by nothing, e.g. `AB|C|D`). First goal dequeued wins; the path is reconstructed from parents. The state space is tiny (449 states), so BFS runs in well under a millisecond and `expert(seed)` is pure with no DOM access, no storage access, and no mutation of live state. Tie-breaking is therefore deterministic and mirror-reproducible; no floating point enters solver parity (all comparisons are integer folds and string keys over letters A to F).

Budget: `budget(seed) = depth(seed) + SLACK` folds (units: folds), `SLACK` = 2 folds. Budget range over all deals: 5 to 7 folds (depth 3 to 5). The player sees the budget at run start as exactly `Folds left: N` and it decrements by 1 per committed fold, including folds that make no progress. No fold is refunded except through UNDO. `expert(seed)` plays its solved path and never touches the slack.

`expert(seed)` return (probe v1, binding): `{seed, target0, scrambleMoves, expertMoves, depth, budget, score, solved}` where `target0`, `scrambleMoves`, and `expertMoves` are tile-letter arrays / `[c, side]` pairs (`side` the string `'L'` or `'R'`), `score` is the scoring rule below of playing `expertMoves`, and `solved` is `true` for every deal by the deal construction above. `expert(seed)` derives `target0` from the seed alone; it never reads the live run.

Probe (`window.__crease`, version `1`, read-only except `expert`). Members: `version` (the number 1); `config()` (fresh copy of CONFIG: 5 numeric keys + `BEST_KEY`); `bounds()` (fresh `{min, max}` per numeric key); `state()` (`'TITLE'` / `'RUN'` / `'END'`); `strip()` (fresh copy of current stacks, each top-first tile letters, left to right, or the flat start on TITLE before the first deal); `target()` (fresh copy of `target0` top-to-bottom, or `null` on TITLE before the first deal); `crease()` (integer `c` armed, 0 for none); `side()` (`'L'` / `'R'`); `foldsLeft()` (integer budget remaining); `used()` (integer folds committed); `history()` (fresh copy of `[{c, side}]` in commit order); `best()` (sanitized stored best integer, 0 when no valid record); `expert(seed)` (pure, above). Nothing in RUN renders probe-only data beyond the player-visible strip and target, which are also on screen.

**Scoring (exact, with units).** All scores are unitless points (pts) except `matches`, which is counted in tiles (0..6). `used` = folds committed this run (integer folds, 0..budget). `matches` = number of positions `i` (0..5, top-to-bottom) where the final single stack's tile equals `target0[i]` (integer tiles, 0..6; equals 6 exactly on a win).

- Win score: `score = max(0, PTS_WIN_BASE - PTS_WIN_PER_FOLD * used)` pts. Defaults `PTS_WIN_BASE` 500 pts, `PTS_WIN_PER_FOLD` 20 pts per fold: expert scores 440 pts (depth 3), 420 pts (depth 4), 400 pts (depth 5).
- Lose score: `score = max(0, floor(PTS_LOSE_MAX * (matches - 1) / (N - 1)))` pts, `N` = 6 tiles, `PTS_LOSE_MAX` = 200 pts. The `max(0, ...)` guard is load-bearing: `matches` = 0 yields 0 pts, never a negative score. A lose with 6 matches is a win and never scored here. Lose with 5 matches scores `floor(200 * 4 / 5)` = 160 pts; 4 matches 120 pts; 3 matches 80 pts; 2 matches 40 pts; 0 or 1 match 0 pts. Max lose 160 pts < min win 400 pts (expert) and < any player win inside budget (worst in-budget win at budget 7 scores 360 pts).

Score is computed once at END from the final state only; the HUD shows folds left and positions, never points. Best-score persistence per the storage rule below.

**States, inputs, transitions (binding).** States on one screen: `TITLE`, `RUN`, `END`. `RUN` substates: `BUILD` (choosing crease and side, nothing committed) and `LOCK` (the commit guard after a committed fold). No pause state; tab hidden or window blur during RUN changes nothing and replays no input on return.

BUILD selection model: the player arms exactly one crease (a boundary between adjacent positions, or none) and a fold side (`Left over` / `Right over`, default `Left over`). Arming a crease highlights the two positions it sits between; the status line reads `Crease after position K. Left over.` / `Crease after position K. Right over.` with `K` 1-based (crease `c` reads `K = c`). With no crease armed the status reads `Pick a crease.` and FOLD does nothing.

Inputs (pointer and keyboard parity, normative). Every pointer action has a keyboard equivalent with identical state effect. `e.repeat` is ignored for fold, undo, and start/again. Ctrl/Cmd/Alt never drive the game. Space/Enter on a focused button fires once only.

- Start / Again (button `Start` / `Again`; `Space`/`Enter` non-repeat while TITLE/END focused).
- Arm crease `k` (tap the crease gap between positions `k-1` and `k`, or the adjacent position's crease chip; keys `1` to `5` arm creases 1 to 5 as numbered left to right over current positions; tapping the armed crease again disarms to none). Crease numbers beyond the current position count are no-ops with status `That crease is gone.`
- Fold side toggle (tap `Left over` / `Right over`, or `Tab`-focus the side buttons and activate; keys `Q` = Left over, `W` = Right over). Side is a persistent setting for the run; it does not reset after a fold. Default at run start: `Left over`.
- Commit fold (FOLD button, `Enter` non-repeat in RUN; legal only with a crease armed and `L >= 2`; spends one budget unit, pushes one undo snapshot, appends one history row, applies the fold rule above, checks win then budget). After a commit the crease disarms to none; the side setting persists.
- Undo (UNDO button, `U`; single level only; restores the exact pre-fold snapshot including folds-used, budget, history, and the disarmed-crease state; never crosses END).
- Clear crease (no dedicated button; tap armed crease again or press `Backspace`; sets crease to none, side unchanged, no budget spent).

Commit guard: fold inputs are ignored for `ANIM_MS` 120 ms after a committed fold (`LOCK` substate). Crease arming, side toggle, clear, and undo stay live inside the guard window. Guard expiry returns to `BUILD` with no copy change.

Transitions:

- TITLE on Start: deal `bootSeed`, enter RUN/BUILD with flat strip, crease none, side `Left over`, folds used 0, folds left = budget, history empty.
- RUN fold with no crease armed: illegal and free (status `Pick a crease first.`, no budget, no history row, no snapshot).
- RUN fold with crease armed: commit per above, enter RUN/LOCK, then RUN/BUILD (or END, below) with crease disarmed.
- Win is checked before budget: if the fold collapses to one position whose stack equals `target0`, enter END win immediately, even on the budget-th fold. Budget expiry (folds used reaches budget with `L > 1`, or `L == 1` with a mismatched stack) enters END lose. Note `L == 1` mismatch always ends the run (no folds remain legal), whether or not budget remains.
- END on Again: re-deal the boot seed identically, enter RUN/BUILD as above. END has no other exit; reload returns to TITLE.

**Storage (exact).** One key only: `flambeee-crease-best`, value `JSON.stringify(integer)`, accepted range finite integers in [0, 99999999], written at END only when the closing score strictly beats the stored best. Read/write wrapped in try/catch with an in-memory fallback; corrupt, fractional, negative, or oversized values sanitize to 0 and never display; denial is silent (no error copy, no console error). `hasBest()` is the single predicate for every best display; no display ever prints a fabricated 0. Fresh END copy is exactly `No best score yet.`; with a record, `Best score: N.` No plays counter, no second key. This follows `docs/play-counter-pattern.md` (single best-score key shape; the plays family is not used here).

**CONFIG table (single file location: the `CONFIG` block at the top of the game script in `website/games/crease.html`; `CONFIG_MIN`/`CONFIG_MAX` cover numeric keys only; `BEST_KEY` excluded; `bounds()` exposes the same table).** `N` = 6 tiles, the flat start `A|B|C|D|E|F`, the scramble draw order, and the BFS neighbour order are frozen structural constants beside CONFIG, not keys.

| Name | Default | Min | Max | Unit | Location |
|---|---|---|---|---|---|
| `SLACK` | 2 | 1 | 3 | folds | `website/games/crease.html` CONFIG |
| `PTS_WIN_BASE` | 500 | 300 | 800 | pts | `website/games/crease.html` CONFIG |
| `PTS_WIN_PER_FOLD` | 20 | 10 | 40 | pts per fold | `website/games/crease.html` CONFIG |
| `PTS_LOSE_MAX` | 200 | 100 | 250 | pts | `website/games/crease.html` CONFIG |
| `ANIM_MS` | 120 | 80 | 250 | ms commit guard | `website/games/crease.html` CONFIG |
| `BEST_KEY` | `flambeee-crease-best` | exact string | exact string | storage key | `website/games/crease.html` CONFIG |

Changing any default after the proof runs requires re-pinning the scoring, edge-case, pinned-vector, and mirror sections in the same PR; silent reuse of pinned vectors or balance figures is forbidden (Session 100 erratum precedent).

**Exact copy (plain punctuation, no em dashes, no AI tells).** Palette owns all visual direction and presentation. The following copy is exact (player-facing strings, punctuation plain ASCII). Every state the player must distinguish is readable without colour alone: stacks read top tile first with a depth count, the armed crease and side are named in the status line, and END reveals both orders in words.

- TITLE: heading `CREASE`, tagline `Fold the strip. Match the stack order.` How-to lines exactly: `Pick a crease, then fold one side over.` / `The folded side mirrors and stacks on top. Longer sides overhang.` / `Win when one stack matches the target order. Lose when it folds to a different order.` START button `Start`.
- RUN status defaults: `Folds left: N. Positions: M.` (N = budget remaining folds, M = current position count). Target line, visible for the whole run: `Target top to bottom: D C B A F E.` (letters space separated, dealt `target0`).
- Crease/side status: `Pick a crease.` (none armed) / `Crease after position K. Left over.` / `Crease after position K. Right over.` Side buttons exactly `Left over` and `Right over`. FOLD button `Fold`. UNDO button `Undo`.
- Illegal / feedback status, exactly: `Pick a crease first.` / `That crease is gone.` / `Fold taken back.` (undo ok) / `Nothing to take back.` (undo empty) / `Crease cleared.` (clear).
- History rows, one per committed fold in commit order: `1. Crease after 2, left over.` (1-based; crease number and side words exactly `left over` / `right over`). Visible in RUN and on END.
- Stack reading: each position shows its top tile large with the full stack beneath in order and a count (e.g. stack `DCBAFE` reads top `D` then `C B A F E`). Tile buttons/chips carry their letter (`A` to `F`) as accessible name at all times; crease chips carry `Crease K` as accessible name (K 1-based left to right).
- END win: `Order matched.` then `Top to bottom: D C B A F E.` then `Folds used: W of B.` Score line per the storage rules above (`No best score yet.` / `Best score: N.`). AGAIN button `Again`.
- END lose (collapsed, mismatched): `Different order.` then `Target top to bottom: D C B A F E.` then `You folded: E D C F B A.` then `Matching tiles: M of 6.` then the score line. AGAIN `Again`.
- END lose (budget out, strip unfolded): `Out of folds.` then `Strip left unfolded.` then the target line and match line as above (matches 0, score 0 pts unless a prior best displays). No player-order line in this branch.

Onboarding order (first 30 seconds, binding): TITLE how-to (3 lines above) then Start; first RUN screen shows flat strip, target line, `Folds left` HUD, and `Pick a crease.` with crease chips numbered left to right. The first fold needs no tutorial overlay; the status line names crease and side before commit. Blocked folds speak in the status line only, never a modal.

**Edge cases E1-E12 (binding).** E1 illegal fold with no crease armed spends nothing (status `Pick a crease first.`, no budget, no history row, no snapshot pushed; UNDO after it still undoes the last committed fold). E2 arming crease `k > L-1` is a no-op with status `That crease is gone.` (reachable only via keys after a fold shrinks the strip; pointer crease chips only exist for live creases). E3 side defaults to `Left over` at run start and persists across folds within the run; only `Q`/`W` or the side buttons change it; reset only on a new run (Start/Again). E4 an uninformative fold is legal and charged (budget decrements, history appended; no error copy; END lose scores by matches). E5 UNDO is single-level only, restores the exact pre-fold snapshot (strip, folds used, history length, crease none), spam toggles at most two states, undo with no snapshot reads `Nothing to take back.` and changes nothing, UNDO never crosses END and never refunds a fold except by restoring the snapshot. E6 win on the budget-th fold is WIN (win checked before budget); a win at `used = budget` scores `max(0, 500 - 20 * budget)` (360..400 pts by budget 5..7), still above max lose 160 pts. E7 double-fire collapses to one fold per gesture (`e.repeat` suppressed, 120 ms fold lock, focused-button single fire; rapid FOLD taps inside the guard are ignored, not queued). E8 storage denial/corruption sanitizes silently to no record (one key only, no error copy, no console error). E9 reload mid-run restarts at TITLE with a fresh boot seed, partial progress lost by design, best persists if already written at a prior END, no run state persisted. E10 every stack in every state partitions `{A..F}` exactly once; a state violating this is a blocking defect (the harness asserts conservation after every fold on every tested seed; do not ship; symmetric impossible-state guard to FULCRUM E10). E11 BFS neighbour-order or fold-model drift between JS and the Python mirror is FAIL tripwired by the pinned vectors and seeds 1..200 equality (Story 265). E12 a mulberry32 slip desynchronises every deal; guarded by seeds 1..200 equality and the three pinned vectors (full `target0`, `depth`, `expertMoves`, `budget`, `score` equality asserted, not score alone).

**Failure modes (what the player sees when things go wrong).** Wrong final order: END lose copy shows the target order top to bottom, then the player's order top to bottom, then the match count; no partial reveal earlier; target is shown from run start so a lose is legible as "you built a different stack," never as hidden information. Budget exhausted with strip unfolded: END lose with the same reveal; matches computed on the single stack only if `L == 1`, else 0 (unfolded strip scores 0 pts; copy says `Strip left unfolded.` in place of the player-order line). Storage blocked: identical play; END shows `No best score yet.` (or the in-memory best only if a prior END this page-load wrote one; in-memory fallback never fabricates a persisted record across loads). Tab hidden mid-run: no state change, no penalty, no input replay.

**Balance numbers (computed for the contract from the mechanic exactly; recorded verbatim, never re-measured differently).** Exhaustive over all 144 reachable targets: expert depth min 3, max 5, mean 4.04 folds (24 targets depth 3, 90 depth 4, 30 depth 5). Seeded balance over seeds 1..2000 (`budget = depth + SLACK` 2; expert = BFS shortest path; random = uniform over legal `(c, side)` pairs at each step via `mulberry32((seed + 1000003) | 0)`, charged per commit until `L` = 1, scored with the formulas above using its fold count (win score clamped at 0); naive = always fold at the crease minimizing `|L - 2c|` (ties: smallest `c`), folding the shorter side over (equal halves: `Left over`), played to collapse, scored as random; greedy = one-ply match maximizer preferring a fold reaching `L` = 1 with the most target matches (ties: BFS neighbour order), else preferring the fold minimizing `10 * L' + |L - 2c|` (ties: BFS order), played to collapse, scored as random):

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
- Pinned vectors reproduce field for field; seeds 1..200 mirror equality (`target0`, `depth`, `expertMoves`, `budget`, `score`) holds 200/200.

Why these thresholds: the expert never loses (budget proves it), and no cheap policy comes close (best competitor wins 3.35% of seeds). The gap proves the fold grammar is load-bearing: winning requires reasoning about mirror and reversal, not collapsing the strip any way that reaches one stack. `SLACK` 2 buys two mistakes beyond optimal play; thresholds leave headroom for re-measurement noise while still failing a broken deal or solver.

Seeds and run count: balance seeds 1..2000 (2,000 deals, one run each per policy, 6,000 policy runs total); mirror equality seeds 1..200; pinned vectors seeds 7, 42, 1371.

**Pinned seed vectors (binding).** Deal via the scramble above (draws `c` then `side` per fold). `target0` written top-to-bottom with spaces. Each expert fold is `[c, side]` (`c` = left-segment length in current positions, `side` `L` = left segment over, `R` = right segment over). States written `stack|stack|...` top-first per stack, left to right. The harness asserts every field, not score alone. Score check: `max(0, 500 - 20 * depth)` gives 420 (depth 4) and 400 (depth 5).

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

Consistency rule for Story 265: these vectors are reproduced by replaying `expertMoves` under the fold rule above from the flat start to the single `target0` stack, and by re-running the scramble from the same seed to `target0` with the pinned `scrambleMoves`. Any vector that cannot be replayed both ways is a contract defect: fix the contract before building, never patch the vector to fit broken code.

**Plan B cut order (unhappy path).** Cut in this order, re-measuring balance and re-pinning the scoring, edge-case, pinned-vector, and mirror sections in the same PR on every step, never silently reusing pins: (1) UNDO drops entirely (button, key, snapshot state excluded; status copy removed; pinned vectors unchanged because the expert never undoes). (2) Lose partial credit flattens (`PTS_LOSE_MAX` effect drops to 0; every lose scores 0 pts; win scores and vectors unchanged; thresholds re-measured; only fires if the lose formula rounds or displays wrong). (3) `SLACK` drops 2 to 1 (budget 4 to 6 folds; re-pin; only if play testing shows budgets trivially loose). Never cut: the crease-plus-side fold grammar with mirror, stack reversal, and overhang; `N` = 6; the scramble deal; the solver-derived budget; the pure deterministic deal; the pure `expert(seed)` probe; the layer-order win predicate; the commit guard; `e.repeat` suppression; the single sanitized best key with `hasBest()` copy; 44 px chrome; or zero overflow at 375x667 and 320x568. If `expert(seed)` cannot be built pure and mirror-exact, the story does not ship; a live-only score is not a Plan B. Onboarding copy above is never cut to save space; shorten how-to lines only by dropping the third line, never by shrinking targets or removing the target display.

**Mechanic record (summary, contract section 6).** Rule: fold = crease `c` (1..L-1) plus side `L`/`R`; mirror about the crease, reverse every folded stack, stack on top of the stationary side, overhang extends past the far edge. Deal: reverse scramble from flat `A|B|C|D|E|F` with mulberry32 draws (`c` then `side`); target = final single stack; budget = BFS depth + 2. Win: collapse to one stack equal to `target0` (top-to-bottom). Lose: collapse mismatched, or budget out. Scores: win `max(0, 500 - 20 * used)` pts; lose `max(0, floor(200 * (matches - 1) / 5))` pts. Pins: seeds 7 (depth 4, score 420), 42 (depth 4, score 420), 1371 (depth 5, score 400) with worked sequences. Balance: expert 427.1 pts mean / 1.000 win; greedy 44.2 / 0.0335; naive 23.1 / 0.0165; random 22.7 / 0.0165 over seeds 1..2000. Roster: 19 games, 6 apps, 26 pages, 25 hub cards, sitemap 26, cache 59, precache 32, hero nineteen.

## 7. The v0.78.0 roster counts (contract section 2.2)

Formulas: `GAMES = 19`. `APPS = 6` (unchanged). `PAGES = 1 + GAMES + APPS = 26`. `HUB_CARDS = GAMES + APPS = 25`. `SITEMAP_LOCS = 26`. `CACHE_VERSION = 58 + 1 = 59` (one bump, one line, `website/sw.js` line 21, rides Story 264). `PRECACHE_ENTRIES = 31 + 1 = 32` (`./games/crease.html` immediately after `./games/fulcrum.html`, line 55 at base). `HERO = "Nineteen games, one arcade. All free, all in your browser."` (`website/index.html` line 682 at base). `VERSION = (0, 78, 0)` for v0.78.0. Version heading regex `<h3>v(\d+)\.(\d+)\.(\d+)` must parse to (0, 78, 0) in repo after the release commit and served after deploy. Hub About counts are catalog-derived (count rendered cards); verify, do not hand-edit.

| Surface | At base `887c8f9` | After Story 264 (dev PR) | After release commit |
|---|---|---|---|
| Games | 18 | 19 | 19 |
| Apps | 6 | 6 | 6 |
| Pages | 25 | 26 | 26 |
| Hub cards | 24 | 25 | 25 |
| Sitemap locs | 25 | 26 | 26 |
| Cache | 58 | 59 | 59 |
| Precache | 31 | 32 | 32 |
| Hero | Eighteen | Nineteen | Nineteen |
| What's New heading | v0.77.0 | v0.77.0 (unchanged in dev PR) | v0.78.0 |
| Version tuple | (0, 77, 0) | (0, 77, 0) | (0, 78, 0) |

Card placement and copy (contract section 2.1, binding): the CREASE card appears immediately after the FULCRUM card (DOM order after the FULCRUM card's closing element) as the nineteenth game card, twenty-fifth card overall (19 game cards + 6 app cards). No other card moves. Name `CREASE`. Description `Six tiles in a strip. Fold at a crease, mirror one side over the other, and stack the tiles into the target order before the folds run out.` Image alt `CREASE folding screen showing a six tile strip with stacks forming and a target order line`. Play link `games/crease.html`. Head elements in `crease.html`: title `CREASE - Flambeee`, canonical `https://flambeee.com/games/crease.html`, og:title `CREASE - Flambeee`, og:description identical to the card description, JSON-LD `VideoGame` name `CREASE - Flambeee` with the same description, exactly the standing 7 head elements. Capture `website/assets/game-crease.png`: a real 1280x800 capture from the shipped game in RUN mid-fold-sequence (at least two folds committed, history rows visible, target line visible; IHDR 1280x800; not in `PRECACHE_URLS`; synthetic or drawn captures forbidden). No `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change. What's New moves to v0.78.0 in the release commit only, never in a dev PR.

Sitemap: one loc added, `https://flambeee.com/games/crease.html`, consistent with the shipped loc shape; count 25 to 26 verified by counting locs, never by hand-asserted total alone in copy.

## 8. Deliberately excluded (contract section 7)

- **No FPS, no controller, no gamepad work, no native build, no seventh app, no Flambeee Apps work.** Scope stays browser, same stack, game 19 (guardrail 7). The physical gamepad gate stays OPEN-BLOCKED-ON-HARDWARE (decision 003 as amended); CREASE ships touch and keyboard copy only and no controller claim anywhere. Allowed hardware wording, verbatim and unused here: `Controller support is new and unverified on physical hardware.`
- **No traffic numbers** in release notes, blog, What's New, or the noon Bluesky post. Measurement window runs to 2026-12-31 (guardrail 2, decision 026 stands).
- **No distribution actions** beyond standing cadence (guardrail 3): memo stays parked, 0 actions, no new channels.
- **No hardware claim** of any kind, including transport claims for the release. Synthetic proof closes nothing.
- **No changes to the other 18 games or the 6 apps.** No `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change. No daily mode in CREASE.
- **No reskin and no inversion:** the Wave 1 scan (Slime Keyboard Escape, neonarcade catalog, WebFrontline and their three inversions) is background only; none of the six is built, adapted, or used as a scope input (guardrail 1; section 5 verdict).
- **No second cut.** v0.78.0 is the only version this session may ship, and only through the section 9 gate order. Miss the gate, no cut (guardrail 5).
- **No adding `release-gate.py` to the repo.** Story 254's `flambeee-team/release-gate.py` stays untracked outside the repo; the release wave runs it and records the exit (section 9 step 8).
- **No unrelated cleanup** of carried non-blockers. No history rewrite, no force push, no force tag. No `src/` work (src retired Session 57). No cron or config change in Waves 1-2.
- **No decision-record rewrite by Rook in this wave.** Decision 033 is Quinn's (Story 266); the contract is its binding input. Decisions 003, 026, 030, 031, 032 stand; this decision cites them and changes nothing in them. No visual decision is made here (Palette owns all visual direction); the copy above specifies behavior and readable state only.

## 9. Release-wave handoff (contract section 5.2; do not do this in Waves 1-2)

One cut only, single version **v0.78.0**, strict order, earned only if the gates pass:

1. Confirm the 01:55 dev PRs are open, MERGEABLE, peer-reviewed APPROVE, `design-review.md` APPROVED with 0 blocking findings, `qa-results.md` GO with 0 blocking defects. If any gate is missing or fails, DO NOT merge, tag, or cut; v0.78.0 holds for Session 102 and the session reports the exact failed gate (guardrail 5).
2. Merge the Game 19 PRs in order: Riven's Stories 263+264 PR first (cache 59, precache 32), then Kai's Story 265 PR (pins 59). Verify merged state on `origin/main` (19 games, 6 apps, 26 pages, 25 hub cards, sitemap 26, cache 59, precache 32, card after FULCRUM, hero nineteen).
3. Release commit on main: BLOG.md Session 101 post prepended, `docs/roadmap.md` v0.78.0 entry, `website/index.html` What's New v0.78.0, sanctioned release-wave pins re-pinned (`dev/live-channel-proof.py` `HUB_VERSION` v0.78.0, `dev/discovery-proof.py` S7 served-heading v0.78.0, and any contract-named pin). Push.
4. Annotated tag `v0.78.0` on the release commit, pushed; `gh release create v0.78.0` published (not draft) with release notes naming Game 19 CREASE, zero traffic numbers, no hardware claim.
5. `scripts/deploy-website.sh` then `--check`; live verify heading v0.78.0, hero nineteen, cache 59, precache 32, sitemap 26, `dev/site-smoke.py` live 26/26 PASS.
6. Vigil PASS on release artifacts before public staging completes; fix and re-run on any block.
7. Stage the Bluesky announcement via `scripts/flambeee-stage-post.py` (validated, `--check` exit 0, under 280 graphemes, includes https://flambeee.com, names Game 19 CREASE, no transport or hardware claim, zero traffic numbers; noon cron posts it).
8. Run `flambeee-team/release-gate.py`, record exit and output verbatim.
9. Write `release-chain.md`, append Session 101 to `SESSION-LOG.md`, write `memory/flambeee-session-2026-12-25.md`, update `docs/roadmap.md`. Tool-call budget truncates from the bottom, never the top: strict priority cut, then deploy, then chain, then log, then memory. Anything unreached is a named open item, never a faked pass.

Version tuple for v0.78.0: (0, 78, 0). What's New moves to v0.78.0 in the release commit only, never in a dev PR.

Dev/QA acceptance plan for the 01:55 wave (contract section 5.1, summarized): Riven, Stories 263+264 (one PR: `website/games/crease.html` new, CREASE hub card after FULCRUM and hero line to nineteen, `website/sw.js` cache 58 to 59 and one precache insertion after `./games/fulcrum.html`, `website/sitemap.xml` one loc, `website/assets/game-crease.png` real 1280x800 RUN capture; Kai peer-reviews). Kai, Story 265 (one PR: `dev/crease-proof.py` new and the contract section 3.4 roster pin sweep only, including discovery S4; Riven peer-reviews; Kai never edits `website/`; Riven never edits a harness to make the game pass). Scout QA GO required with 0 blocking defects, including real-input full win at 1280x800 and 375x667, lose paths at 320x568, and the red anchor evidence (exit 2, findings named). Rook design review APPROVED with 0 blocking findings required, with the red anchor run as part of the evidence. Balance proof: `dev/crease-proof.py` balance leg, seeds 1..2000, thresholds above verbatim; independent Python mirror seeds 1..200 bit-exact plus pins 7/42/1371. Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3 on every harness run in the wave. Gate order (guardrail 4): single HTML page, real-browser harness with red anchor, Rook design review APPROVED zero blocking, Scout QA GO, then the cut. No gate skipped to make 02:55.

## 10. Hardware gate (unchanged)

The physical gamepad gate stays **OPEN-BLOCKED-ON-HARDWARE** (decision 003 six-step protocol as amended Session 96). Allowed wording only, verbatim: `Controller support is new and unverified on physical hardware.` CREASE ships no controller copy and no FPS or controller work exists in this session. No controller hardware claim may appear anywhere: not in page copy, not in release notes, not in the blog, not in Bluesky, not in harness output. Synthetic proof closes nothing. Decision 003 as amended stands; do not relitigate it. The gate closes only when a human with a physical pad runs the decision 003 protocol to completion in one session on one recorded device.

## 11. Definition of done and still-open items

**Definition of done (whole Session 101):** v0.78.0 tagged, released, deployed and live-verified (19 games, 6 apps, 26 pages, 25 hub cards, sitemap 26, cache 59, precache 32, hero nineteen, version tuple (0, 78, 0)), both dev PRs merged with heads verified as ancestors of `origin/main`, Vigil PASS recorded, Bluesky staged (not posted) for the noon cron, `release-gate.py` run with exit recorded. If the budget truncates, the cut and deploy stand and every unreached artifact is a named open item in the last artifact that landed. A partial cut is reported partial, never faked. If any gate is missing or fails, no cut happens: v0.78.0 holds for Session 102 and the session reports the exact failed gate (guardrail 5).

**Story 266 docs completion (this decision):** stories 263-266 in `docs/stories/`, this decision 033, the four Wave 1 market artifacts byte-identical, and `flambeee-team/requirements-handoff.md`; one docs branch `session101-quinn-stories` from `origin/main` `887c8f9`, exactly one docs PR against `main`, opened by Quinn and merged by the parent before the 01:55 wave. Zero code bytes, zero website bytes, zero dev harness bytes.

**Still open after this session (unchanged, not parked questions):** measurement window to 2026-12-31 (no traffic numbers, no distribution call before then); distribution parked on Jake's pick from the memo (0 actions); FPS gate OPEN-BLOCKED-ON-HARDWARE (a human with a physical pad runs the decision 003 protocol); Flambeee Apps gate shut on zero demand; directive 6 (originality) stands; directive 7 (expansion) stands; Story 254 `release-gate.py` stays untracked outside the repo (flag only, do not add this session).

**Open questions:** none blocking. No question is parked on the CEO. Items explicitly deferred by ruling, not gaps: measurement-window read (2026-12-31), distribution channel pick (Jake), FPS hardware protocol (decision 003), Apps demand (gate shut). If the dev wave finds the fold model unbuildable as pure `expert(seed)` + mirror-exact within one wave, that is a gate failure under guardrail 5 (no cut, hold for Session 102), not a license to simplify the fold rule; report the exact failed gate.

Citations: `flambeee-team/session-plan.md` (Session 101, ruling A, product bet, state translation, Wave 1 evidence, stories 263-266, release-wave handoff), `flambeee-team/design-handoff.md` (Session 101, Rook, binding, sections 0-8 including the 18-row falsification table and pinned vectors), `flambeee/team/personas.md` (Rook and Quinn roles), `flambeee/team/culture.md` (no AI tells, exact numbers), `docs/roadmap.md` current state (v0.77.0, 18 games, 6 apps, cache 58, precache 31 at base `887c8f9`), `docs/design-decisions/032-session100-game18.md` (format and precedent: contract sections, tuning tables, pinned vectors, gate discipline; sections 0-9 including the 17-row falsification table), `docs/design-decisions/030-session98-game17.md` and `031-session99-release-completion.md` (SLUICE contract shape, errata precedent, roster pins), `docs/design-decisions/026-session94-measurement-and-discovery.md` (measurement window), `docs/design-decisions/003-fps-input-gate-session56.md` (FPS hardware gate, OPEN-BLOCKED-ON-HARDWARE), `docs/play-counter-pattern.md` (single best-score key shape), `website/games/stow.html` lines 195-203 (canonical mulberry32 reference text), `website/index.html` (hero line, FULCRUM card, What's New v0.77.0), `website/sw.js` (line 21 cache 58, line 55 precache fulcrum).
