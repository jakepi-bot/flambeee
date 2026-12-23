# Story 261: FULCRUM proof harness and roster pins (Session 100, P0c)

**Status:** Ready for development (Session 100, 2026-12-23).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 3).
**Priority:** P0c, tooling (zero served bytes beyond reading the tree).
**Assigned to:** **Kai** (backend/tooling). Kai owns `dev/*.py` only in this story, plus re-pinning the roster constants listed in FR-5. Kai never edits `website/games/fulcrum.html`, `website/index.html`, `website/sw.js`, or `website/sitemap.xml` (Riven's files, Stories 259 and 260). Riven never edits a harness to make the game pass.
**Files touched:** New `dev/fulcrum-proof.py`; roster pin constants in the `dev/*.py` files of FR-5. No `website/` file, no `docs/` file, no `flambeee-team/` script.
**Depends on:** Stories 259 and 260 (Riven); `flambeee-team/design-handoff.md` Session 100 sections 1, 2, and 3 (Rook, binding); base `11ac4bc` for the red anchor. Story 261 must be able to verify Stories 259 and 260 in the same or a parallel PR; Kai never edits the game or hub to make a leg pass. Merge order: Riven's Stories 259+260 PR (cache 58) merges before Kai's Story 261 PR (pins 58), exactly as PR #383 preceded PR #384 in Session 99.

## Summary

New `dev/fulcrum-proof.py`, stdlib plus the house Playwright pattern, zero served bytes beyond reading the tree. It proves FULCRUM five ways: a static contract leg, an independent Python mirror (mulberry32 bit-exact, deal, greedy minimax solver) that must reproduce the page `expert(seed)` field for field, a balance simulation over seeds 1..2000 with the thresholds of contract section 1.8, real-browser legs at 1280x800, 375x667, and 320x568 driven by real taps and keys, and a roster pin sweep with a grep gate. The red anchor at base `11ac4bc` exits 2 naming exactly 7 findings. Exit discipline is frozen: PASS 0 / FAIL 1 / RED 2 / SKIP 3. Wall budget 300 s. The roster pin sweep moves every live pin to 18 games, 6 apps, 25 pages, sitemap 25, cache 58, precache 31, and the grep gate proves zero live cache-57 pins remain.

**Erratum 2026-12-23 (Rook AMENDMENT section 9, binding):** the measured figures and pinned-vector expectations below are the corrected section 9.2 and 9.3 values; the harness pins them at head 7163178. Algorithms, tuning constants and thresholds are unchanged.

## Scope / functional requirements

FR-1 (legs, states, inputs, transitions, exact, contract section 3.1). Leg names are binding. Legs run in this order: `static`, `mirror`, `balance`, `browser`, `roster`.

**Static leg:** the contract surface in `fulcrum.html` (single self-contained file: no external script, stylesheet, font, or image URL; zero network tokens in game code: `fetch`, `XMLHttpRequest`, `WebSocket`, `sendBeacon`, dynamic import of a URL; no inline handler attributes; exactly one CONFIG block with the 6 keys of Story 259 FR-4 and matching `CONFIG_MIN`/`CONFIG_MAX` covering every numeric key with min <= default <= max; canonical mulberry32 text present verbatim; storage key `flambeee-fulcrum-best` the only localStorage key; frozen structural constants `N` 5 and weights `[1, 2, 3, 4, 5]` present), hub card, hero, cache, precache, sitemap, exact copy, zero em dashes in shipped copy, CONFIG/bounds equality with Story 259 FR-4, probe member set equality with Story 259 FR-7 (13 members). The Story 260 surface (card after SLUICE, hero eighteen, cache 58, precache 31 with position, sitemap 25 with position, capture IHDR 1280x800) is read here, owned there.

**Mirror leg:** independent Python mulberry32 (32-bit wrapping after every add/multiply, `Math.imul` semantics as low-32 signed multiplication re-wrapped unsigned) + deal + solver written from contract sections 1.1 and 1.2 without reading the game file's logic. Assertions: page `expert(seed)` equals mirror `expert(seed)` field by field for seeds 1..200 (`seed`, `weights0`, every weighing group and outcome, `depth`, `budget`, `score`, `solved`, `order`); pinned vectors of Story 259 FR-9 exact through the page probe (seeds 7, 42, 1371, every field); `bounds()` ranges contain every CONFIG default.

**Balance leg:** mirror over seeds 1..2000, policies expert, random, pairwise mergesort as defined in Story 259 FR-8; thresholds exactly as FR-8 (below). The harness also asserts the exhaustive depth bounds (every depth in [4, 5], every budget in [6, 7]) over the seeded runs and, as a cheap pure-mirror check, over all 120 permutations directly (no browser, pure Python).

**Browser legs** (real Chromium, real taps and keys, no gameplay drivers on the path; drivers may read probe state only to assert, never to move stones; `touchscreen.tap` or CDP touch at phone viewports with `maxTouchPoints` asserted, keyboard and mouse at desktop):

- `play-1280-win`: seed 7 pinned win at 1280x800 by taps (the 4 pinned weighings of Story 259 FR-9 as amended by contract section 9.2); assert END `Order found.`, `Light to heavy: E B C A D.`, `Weighings used: 4 of 6.`, score 340.
- `play-375-win`: seed 7 pinned win at 375x667 by CDP touch taps, `maxTouchPoints` asserted; 0 px horizontal overflow, every RUN control at least 44 px on its short axis.
- `play-320-lose`: seed 42 driven to budget expiry with a deliberately repeated uninformative weighing at 320x568; END lose copy exact (`Out of weighings.`, `Orders still possible: R.` with R greater than 1, true order revealed), score equal to the mirror score for that sequence, 0 px overflow, 44 px chrome.
- `illegal-weigh`: empty-pan WEIGH is free (exact status `Put stones on both pans first.`, weighLeft and history unchanged).
- `keyboard-parity`: seed 1371 win composed by keys only at 1280x800 (`1`-`5`, `Q`, `W`, `Enter`, `Backspace`, `U`, Space), identical end state to the tap path.
- `commit-guard`: double WEIGH tap inside 120 ms spends once (one budget unit, one history row); Space auto-repeat spends once; Space/Enter on a focused button fires once only.
- `persistence`: fresh storage shows `No best score yet.`; a stored best below the closing score is replaced at END only (strict beat); a stored best above is kept; corrupt values (`"abc"`, `-5`, `12.5`, `1e20`, JSON object) sanitize to no-record display and never display a fabricated 0; blocked storage (throws on set/get) completes a full win with zero page errors and the in-memory best shown for the session. `Best score: N.` only with a real record.
- `again-redeals`: after END, AGAIN re-deals the boot seed identically (same `weights0`, budget, first-weighing outcome, by probe equality).
- `undo-leg`: one UNDO restores budget/candidates/history/groups exactly (status `Weighing taken back.`); second UNDO reads `Nothing to take back.` and changes nothing.
- `network`: post-load request count 0 across a full win at 1280x800 and 375x667 (block after load, prove the block, then play); 0 console errors, 0 page errors.
- `ergonomics-overflow`: at 375x667 and 320x568 in TITLE, RUN/BUILD, RUN with history, and END: 0 px horizontal overflow, all declared controls at least 44 px short axis, no control clipped.

**Red anchor (binding):** `--red-anchor 11ac4bc` exits 2 naming exactly 7 findings (missing game file, missing hub card, missing capture, hero still seventeen, `CACHE_VERSION` still 57, precache still 30 with no `./games/fulcrum.html` entry, sitemap still 24 locs). The anchor is proven against base `11ac4bc` before the dev PRs merge; a red anchor that passes or names the wrong findings is itself a FAIL (E261-5). No other finding may appear in the red list.

Exit discipline (frozen): PASS 0, FAIL 1, RED 2, SKIP 3. SKIP only with its bound named in output, never PASS on a code assertion. A busy `DEFAULT_PORT` refuses before spawn, kills nothing, exits 1, spawns nothing, prints the contract lines (SLUICE precedent). Wall budget 300 s; Kai picks a fresh `DEFAULT_PORT` outside 8947 and states it in the harness header.

FR-2 (formulas and tolerances, exact, contract section 3.2). Mirror equality is bit-exact: integer weights, weighing groups and outcomes, depths, budgets, scores, and orders must match the page exactly for seeds 1..200 and the three pinned vectors. Solver cost: per step, 90 canonical weighings x `|C|` outcome evaluations (max 90 x 120 = 10,800 sign computations per step, at most 5 steps per deal, so at most 54,000 per deal; seeds 1..2000 balance run therefore bounded near 108M elementary ops in the worst case, well inside the 300 s budget in CPython when buckets are built once per step and reused; Kai measures wall time and reports it, and must not trade correctness for speed). Float means in the balance leg compare to 0.1 pts, rates to 0.001 (Story 259 FR-8). Browser assertions are exact strings and tuples from Story 259 FR-6 and FR-9; overflow tolerance is 0 px; chrome tolerance is >= 44 px measured by `getBoundingClientRect` short axis.

FR-3 (tuning constants and pins, binding table, contract sections 3.3 and 3.4 plus Story 259 FR-8 thresholds).

| Name | Default | Min | Max | Location |
|---|---|---|---|---|
| `RUN_BUDGET_S` | 300 | 300 | 300 | `dev/fulcrum-proof.py` |
| `VIEWPORT_DESKTOP` | (1280, 800) | exact | exact | `dev/fulcrum-proof.py` |
| `VIEWPORT_A` | (375, 667) | exact | exact | `dev/fulcrum-proof.py` |
| `VIEWPORT_B` | (320, 568) | exact | exact | `dev/fulcrum-proof.py` |
| `DEFAULT_PORT` | Kai-picked, not 8947 | stated in header | stated in header | `dev/fulcrum-proof.py` |
| `BALANCE_SEEDS` | 1..2000 | exact | exact | `dev/fulcrum-proof.py` |
| `MIRROR_SEEDS` | 1..200 | exact | exact | `dev/fulcrum-proof.py` |
| `RED_BASE` | `11ac4bc` | exact | exact | `dev/fulcrum-proof.py` |
| Expert win gate | equals 1.000 over seeds 1..2000 | exact | exact | `dev/fulcrum-proof.py` balance leg |
| Expert mean / median / min gates | >= 300 / >= 300 / >= 300 (measured 313.2 / 300 / 300) | exact | exact | balance leg |
| Random gates | win <= 0.20 (measured 0.097); mean <= 220 (measured 188.7) | exact | exact | balance leg |
| Pairwise gates | win in [0.25, 0.65] (measured 0.446); mean <= 250 (measured 216.4) | exact | exact | balance leg |
| Ordering gate | expert mean > pairwise mean > random mean (313.2 > 216.4 > 188.7) | exact | exact | balance leg |
| Depth / budget bounds | every depth in [4, 5] and budget in [6, 7], asserted 2000/2000 | exact | exact | balance leg |
| First-weighing gates | expert first weighing 2 vs 2 on >= 99% of seeds 1..2000; balanced first rate in [0.10, 0.30] (measured 0.200) | exact | exact | balance leg |

FR-4 (balance thresholds, exact, Story 259 FR-8, enforced by the balance leg). Expert win rate over seeds 1..2000 equals 1.000. Every seed depth in [4, 5] and budget in [6, 7] asserted 2000/2000. Expert mean >= 300 pts (measured 313.2); expert median >= 300 (measured 300); expert min >= 300 (measured 300). Random win rate <= 0.20 (measured 0.097) and random mean <= 220 (measured 188.7). Pairwise win rate in [0.25, 0.65] (measured 0.446) and pairwise mean <= 250 (measured 216.4). Ordering: expert mean > pairwise mean > random mean (313.2 > 216.4 > 188.7). Expert first weighing is 2 vs 2 on >= 99% of seeds 1..2000 (measured 120/120 permutations). Balanced first-expert-weighing rate in [0.10, 0.30] (measured 0.200 exhaustively). If the mirror disagrees with any measured value beyond rounding (means to 0.1 pts, rates to 0.001), the mirror is wrong until proven otherwise against the pinned vectors and the exhaustive 120-permutation depth table. Seeds and run count: balance seeds 1..2000 (2,000 deals, one run each per policy, 6,000 policy runs total), mirror equality seeds 1..200, pinned vectors seeds 7, 42, 1371. The measured figures above are the corrected section 9.3 values (Rook AMENDMENT 2026-12-23); thresholds are unchanged.

FR-5 (roster pin sweep, binding file list, contract section 3.4). Sweep live pins to **18 games, 6 apps, 25 pages, sitemap 25, cache 58, precache 31** in: `dev/fulcrum-proof.py` (new), `dev/hub-truth-proof.py`, `dev/site-smoke.py` (dynamic page count, verify 25/25), `dev/touch-parity-proof.py` (18 games, FULCRUM touch leg added), `dev/ergonomics-proof.py` (18 measured pages, FULCRUM controls TRUE-44), `dev/live-channel-proof.py` (cache 58 pin; `HUB_VERSION` and hero move in the release commit only, FR-6), `dev/discovery-proof.py` (cache 58, sitemap 25, served-heading v0.77.0 in the release commit only), `dev/sluice-proof.py`, `dev/stow-proof.py`, `dev/gavel-proof.py`, `dev/trivet-proof.py`, `dev/tint-proof.py`, `dev/empty-hands-proof.py` (cache 57 to 58 pins where pinned). `dev/share-line-proof.py` (85 checks, four-game suite) and `dev/daily-loop-proof.py` (five rows) carry no roster counts and stay untouched. `dev/trace-proof.py`, `dev/echo-fps-proof.py`, `dev/echo-touch-proof.py` carry no cache-57 live pins at base (verify by grep; sweep only what grep proves live).

The sweep list above is exhaustive for this contract; Kai greps base `11ac4bc` pin by pin and reports the before/after count per file in the PR body. Any live pin found outside this list is added to the list in the PR body with its file named, never silently skipped. Merge order matters: Riven's Stories 259+260 PR (cache 58) merges before Kai's Story 261 PR (pins 58), exactly as PR #383 preceded PR #384 in Session 99.

**Grep gate (binding; paste output into the PR):** search `dev/*.py` for live cache-57 pins and live 17-game pins. Zero live cache-57 pins and zero live 17-game pins may remain after the sweep. Classified exceptions, named in writing in the PR: (a) historical red-anchor bases including the new fulcrum anchor at `11ac4bc`; (b) the release-wave items of FR-6.

FR-6 (release-wave classified items, do not sweep in the dev PR, contract sections 3.4 and 6.2).

| Item | Moves when |
|---|---|
| `website/index.html` What's New heading to v0.77.0 | Release commit only (02:55 wave) |
| `dev/live-channel-proof.py` `HUB_VERSION` to v0.77.0 and hero pin to eighteen | Release commit only |
| `dev/discovery-proof.py` S7 served-heading check to v0.77.0 | Release commit only |

FR-7 (edge cases and failure modes, exact, contract section 3.5).

- **E261-1. Mirror disagrees on any seed 1..200 field.** FAIL 1 naming seed and field. Never average or forgive.
- **E261-2. Balance threshold misses (FR-4).** FAIL 1. Fix the game or the mirror against the pinned vectors; never widen thresholds silently (re-pin requires a contract amendment in the same PR).
- **E261-3. Browser leg cannot drive the pinned win by real input.** SKIP 3 naming its bound (driver limitation), never PASS on a code assertion. The release does not cut until a real-browser full win exists (Story 259 Plan B).
- **E261-4. Busy port.** Refuses before spawn, exits 1, spawns nothing, kills nothing, prints the contract lines (SLUICE precedent).
- **E261-5. Red anchor names wrong findings.** FAIL: the anchor must name exactly the 7 findings of FR-1 against `11ac4bc`.
- **E261-6. Live cache-57 pin survives the sweep.** FAIL via the grep gate (zero tolerance outside classified exceptions).
- **E261-7. Harness edits `website/` to pass.** Scope violation: Kai's PR touches only `dev/fulcrum-proof.py` and the FR-5 pin files.

FR-8 (balance rationale for this story, contract section 3.7). This story changes no gameplay numbers; its obligation is proof fidelity. The balance evidence lives in Story 259 FR-8 and is re-derived here by an independent mirror. Determinism gates: mirror equality seeds 1..200 bit-exact, pins exact, balance seeds 1..2000 within the FR-4 thresholds. Any run-to-run difference in the harness is FAIL exit 1, root-caused, never retried to green.

## BDD scenarios

**Scenario 1: Red anchor names exactly the 7 missing pieces at base.** Given the pre-fix base `11ac4bc`, when `dev/fulcrum-proof.py --red-anchor 11ac4bc` runs, then exit is 2 and the output names exactly the 7 findings of FR-1 (missing game file, missing hub card, missing capture, hero still seventeen, `CACHE_VERSION` still 57, precache still 30 with no `./games/fulcrum.html` entry, sitemap still 24 locs) and nothing else. A red anchor that passes or names the wrong findings is itself a FAIL.

**Scenario 2: Full green run on the merged tree.** Given the merged dev tree, when `dev/fulcrum-proof.py` runs with no flags, then it exits 0 with every leg PASS, including seeds 1..200 mirror equality, pins 7/42/1371 exact, balance thresholds (FR-4), and all 11 browser legs at 1280x800, 375x667, and 320x568, with zero page errors and zero post-load requests in the network leg.

**Scenario 3: Pinned vectors match through the page probe.** Given seeds 7, 42, 1371 through the page probe, when compared to Story 259 FR-9, then every field matches exactly (`weights0`, all weighings with outcomes, depth, budget, score, solved, order).

**Scenario 4: Balance leg re-derives the contract numbers.** Given the balance leg over seeds 1..2000, when it completes, then the gates of FR-4 all pass with the measured numbers printed (expert 1.000 / 313.2 / 300 / 300..340; random 0.097 / 188.7; pairwise 0.446 / 216.4; every depth in [4, 5] and budget in [6, 7]).

**Scenario 5: Real taps win and lose at phone viewports.** Given a real Chromium browser, when `play-375-win` drives the pinned seed-7 weighings by real CDP touch taps at 375x667 and `play-320-lose` drives seed 42 to budget expiry with a repeated uninformative weighing at 320x568, then the win shows `Order found.` with score 340 and the lose shows `Out of weighings.` with the exact END copy and mirror-equal score, both with 0 px horizontal overflow and every RUN control at least 44 px on its short axis.

**Scenario 6: Illegal, keyboard, guard, persistence, again, undo, and network legs hold.** Given the merged tree, when `illegal-weigh`, `keyboard-parity`, `commit-guard`, `persistence`, `again-redeals`, `undo-leg`, `network`, and `ergonomics-overflow` run, then the empty-pan weigh is free with the exact status, keys alone reach the same END state as pointers, a double tap inside `ANIM_MS` spends once, blocked and corrupt storage complete a full run with zero console errors, AGAIN re-deals seed-identical state, one UNDO restores exactly and a second reads `Nothing to take back.`, post-load request count is 0, and overflow is 0 px at 375x667 and 320x568 in every state.

**Scenario 7: Roster sweep leaves no live old pin.** Given the grep gate output in the PR, when read, then no live cache-57 pin and no live 17-game pin remains in `dev/`, with classified exceptions named (historical red-anchor bases including the fulcrum anchor at `11ac4bc`, and the release-wave items of FR-6), and the swept harnesses run green against the 18-game roster (hub-truth, site-smoke 25/25, touch-parity 18 games with FULCRUM leg, ergonomics 18 pages with FULCRUM TRUE-44, discovery 58/25, live-channel cache 58). Busy port preflight refuses before spawn, kills nothing, exits 1, and the stranger process is still serving untouched afterwards.

## Acceptance criteria

- **AC-1.** `dev/fulcrum-proof.py` exists with the static leg of FR-1 passing on the merged tree: single self-contained game file, zero network tokens, no inline handlers, exactly one CONFIG with 6 keys and matching bounds, canonical mulberry32 present, `flambeee-fulcrum-best` the only storage key, Story 259 FR-6 copy byte-for-byte with zero em dashes, probe with 13 members, cache 58, precache 31 with position, sitemap 25, hero eighteen, card after SLUICE, capture exists at IHDR 1280x800.
- **AC-2.** Mirror leg passes bit-exact: page `expert(seed)` equals mirror `expert(seed)` field by field for seeds 1..200; the three pinned vectors exact through the page probe (all fields including every weighing group and outcome); `bounds()` contains every CONFIG default.
- **AC-3.** Balance leg passes every FR-4 threshold over seeds 1..2000 with measured numbers printed; expert win rate equals 1.000; any miss is FAIL exit 1 with tuning constants unmoved (E261-2).
- **AC-4.** All 11 browser legs of FR-1 pass by real taps/keys with no gameplay drivers: `play-1280-win`, `play-375-win`, `play-320-lose`, `illegal-weigh`, `keyboard-parity`, `commit-guard`, `persistence`, `again-redeals`, `undo-leg`, `network`, `ergonomics-overflow`; zero page errors; zero post-load requests; overflow tolerance 0 px; chrome >= 44 px short axis.
- **AC-5.** Red anchor `--red-anchor 11ac4bc` exits 2 naming exactly the 7 findings of FR-1 and no other finding.
- **AC-6.** Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3; SKIP only with its bound named; busy-port refusal before spawn exits 1 killing nothing; wall budget 300 s.
- **AC-7.** Every pin row of FR-5 moved in this story's PR to 18 games, 6 apps, 25 pages, sitemap 25, cache 58, precache 31; grep gate output pasted in the PR shows zero live cache-57 pins and zero live 17-game pins, with classified exceptions named in writing.
- **AC-8.** Release-wave items of FR-6 untouched in the dev PR. Zero `website/`, zero `docs/`, zero `flambeee-team/` script bytes touched by this story.

## Design acceptance criteria (Rook, observable BDD, contract section 3.8, kept separate)

These are Rook's design acceptance criteria from contract section 3.8, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

- **261-D1:** Given base `11ac4bc`, when `dev/fulcrum-proof.py --red-anchor 11ac4bc` runs, then exit is 2 and the output names exactly the 7 missing findings of contract section 3.1 and nothing else.
- **261-D2:** Given the merged dev tree, when `dev/fulcrum-proof.py` runs with no flags, then every leg passes (exit 0), including seeds 1..200 mirror equality, pins 7/42/1371 exact, balance thresholds (contract section 1.8), and all 11 browser legs at 1280x800, 375x667, and 320x568.
- **261-D3:** Given the page probe, when `expert(7)`, `expert(42)`, and `expert(1371)` are read field by field, then each matches contract section 9.2 (Amendment 2026-12-23, superseding section 1.9) exactly (`weights0`, all weighings with outcomes, depth, budget, score, solved, order).
- **261-D4:** Given the swept tree, when grep runs over `dev/` for live cache-57 pins, then zero remain outside the classified exceptions named in contract section 3.4.
- **261-D5:** Given a busy `DEFAULT_PORT`, when the harness starts, then it exits 1 before spawning, and the stranger process is still serving untouched afterwards.

## Plan B (binding, contract section 3.6, in cut order)

(1) **Balance leg narrows, never vanishes**: if seeds 1..2000 exceed the wall budget on the dev box, the balance leg runs seeds 1..500 in the default run with 501..2000 behind a `--balance-full` flag, and the release gate requires the full 1..2000 run green before the cut (recorded wall time, no threshold change). Thresholds never move to fit the clock. (2) **A browser leg at 320x568 cannot fit the RUN layout**: ships SKIP with its measured overflow number named, and the 02:55 gate does not pass until the leg is green or Rook waives it in writing with the number recorded. Zero overflow is a shipped-game requirement (Story 259), not a harness preference. Never cut: the independent mirror, the red anchor, seeds 1..200 equality, the pinned vectors, the real-browser win and lose paths, or the exit discipline.

## Dependencies and collision notes

- Story 261 (Kai) touches ONLY `dev/fulcrum-proof.py` (new) and the roster pin constants in the `dev/*.py` files of FR-5. Kai never edits `website/` (all files incl. `sw.js`), `docs/`, or `flambeee-team/` scripts. `website/sw.js` line 21 belongs to Story 260/Riven; Story 261 reads the bump, never writes it.
- Story 261 must be able to verify Stories 259 and 260 in the same or a parallel PR; Kai never edits the game or hub to make a leg pass, Riven never edits a harness to make the game pass.
- Merge order is binding: Riven's Stories 259+260 PR merges before Kai's Story 261 PR (contract section 3.4). Plan B cuts (balance narrowing behind `--balance-full`, honest 320 SKIP) are recorded in the PR if taken; pins 7/42/1371 never drop.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing.

## Out of scope (explicit)

OUT OF SCOPE: any `website/` byte (game, hub, `sw.js`, sitemap, capture all belong to Riven); any `docs/` byte; any `flambeee-team/` script byte (the release gate stays untracked outside the repo); the release-wave classified items of FR-6 in the dev PR; editing contract vectors to match a wrong mirror (E261-1); silently moving tuning constants or thresholds on a threshold miss (E261-2); converting a SKIP to PASS on a code assertion (E261-3); changes to the other 17 games, the 6 apps, FPS, controller, app, native, `src/`, cron, or config work; distribution action; traffic interpretation before 2026-12-31; hardware claims; a second cut.

## Files touched

- New: `dev/fulcrum-proof.py`.
- Modified: roster pin constants in `dev/hub-truth-proof.py`, `dev/site-smoke.py`, `dev/touch-parity-proof.py`, `dev/ergonomics-proof.py`, `dev/live-channel-proof.py`, `dev/discovery-proof.py`, `dev/sluice-proof.py`, `dev/stow-proof.py`, `dev/gavel-proof.py`, `dev/trivet-proof.py`, `dev/tint-proof.py`, `dev/empty-hands-proof.py` (FR-5 rows only), plus any additional live hit found by the dev-time re-grep in the same pattern, named in the PR. `dev/share-line-proof.py` and `dev/daily-loop-proof.py` stay untouched.
- No other file is touched by this story. Zero served bytes beyond reading the tree.

## Proof required in the dev record

PROOF: `dev/fulcrum-proof.py` exit 0 on the merged tree with every leg PASS and check counts printed (static, mirror seeds 1..200 bit-exact, pins 7/42/1371 exact, balance seeds 1..2000 thresholds of FR-4 with measured numbers, all 11 browser legs by real taps/keys, zero page errors, zero post-load requests); red anchor `--red-anchor 11ac4bc` exit 2 naming exactly the 7 findings; grep gate output pasted in the PR showing zero live cache-57 pins and zero live 17-game pins with classified exceptions named and before/after counts per file; swept harnesses green (hub-truth 18/58/31, site-smoke 25/25, touch-parity 18 games with FULCRUM leg, ergonomics 18 pages with FULCRUM TRUE-44, discovery 58/25, live-channel cache 58 roster row); no run retried to green (any run-to-run difference is FAIL exit 1, root-caused). Rook design review APPROVED with zero blocking findings; Scout QA GO on the merged artifact.
