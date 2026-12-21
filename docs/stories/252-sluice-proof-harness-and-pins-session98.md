# Story 252: SLUICE proof harness and roster pins (Session 98, P0c)

**Status:** Ready for development (Session 98, 2026-12-21).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 3).
**Priority:** P0c, tooling (zero served bytes beyond reading the tree).
**Assigned to:** **Kai** (backend/tooling). Kai owns `dev/*.py` only in this story, plus re-pinning the roster constants listed in FR-5. Kai never edits `website/games/sluice.html`, `website/index.html`, `website/sw.js`, or `website/sitemap.xml` (Riven's files, Story 251).
**Files touched:** New `dev/sluice-proof.py`; roster pin constants in the `dev/*.py` files of FR-5 (hub-truth, site-smoke, touch-parity, ergonomics, discovery-proof, live-channel-proof as applicable, plus empty-hands, tint, gavel, trivet, stow proof pins per the binding table). No `website/` file, no `docs/` file, no `flambeee-team/` script.
**Depends on:** Stories 250 and 251 (Riven); `flambeee-team/design-handoff.md` Session 98 sections 1, 2, and 3 (Rook, binding); base `479afd7` for the red anchor. Story 252 must be able to verify Stories 250 and 251 in the same or a parallel PR; Kai never edits the game or hub to make a leg pass.

## Summary

New `dev/sluice-proof.py`, stdlib plus the house Playwright pattern, zero served bytes beyond reading the tree. It proves SLUICE four ways: a static contract leg, an independent Python mirror that must reproduce the page `expert(seed)` bit for bit, a balance simulation over seeds 1..2000 with the thresholds of contract section 1.8, and real-browser legs at 1280x800, 375x667, and 320x568 driven by real taps and keys. The red anchor at base `479afd7` exits 2 naming exactly 7 findings. Exit discipline is frozen: PASS 0 / FAIL 1 / RED 2 / SKIP 3. The roster pin sweep moves every live pin to 17 games, 24 pages, cache 57, precache 30, sitemap 24, and the grep gate proves zero live cache-56 pins remain.

## Scope / functional requirements

FR-1 (legs, states, inputs, transitions, exact, contract section 3.1). Leg names are binding.

**Static leg:** `sluice.html` exists; single self-contained file (no external script, stylesheet, font, or image URL); zero network tokens in game code (`fetch`, `XMLHttpRequest`, `WebSocket`, `sendBeacon`, dynamic import of a URL); no inline handler attributes (`onclick=` and siblings); exactly one CONFIG block with the 14 keys of contract section 1.3 and matching `CONFIG_MIN`/`CONFIG_MAX` covering every numeric key with min <= default <= max; canonical mulberry32 text present; storage key `flambeee-sluice-best` is the only localStorage key; exact copy strings of contract section 1.5 present byte-for-byte, including zero em dash characters in shipped copy; probe `window.__sluice` with the 11 members of contract section 1.6; cache 57, precache 30 with position, sitemap 24, hero seventeen, card after STOW, capture exists (the Story 251 surface, read here, owned there).

**Mirror leg:** independent Python mulberry32 (32-bit wrapping at every op), deal generation, BFS, and expert replay written from contract sections 1.1, 1.2, and 1.6 without reading the game file's logic. Assertions: page `expert(seed)` equals mirror `expert(seed)` field by field for seeds 1..200; pinned vectors of contract section 1.9 exact through the page probe (all fields including pours and final amounts); `bounds()` ranges contain every CONFIG default.

**Balance leg:** mirror over seeds 1..2000, policies expert, greedy, random as defined in contract section 1.8; thresholds exactly as section 1.8. Tie to the contract number: expert 1.000 / 539.6 / 540 / 440..670, greedy 0.009 / 60.2, random 0.013 / 27.6.

**Browser legs** (real Chromium, real taps and keys, no gameplay drivers on the path; `touchscreen.tap` or CDP touch at phone viewports, keyboard and mouse at desktop):

- `play-1280-win`: 1280x800, `?seed=42`, TITLE to START, execute the 8 pinned pours by tap-pick plus POUR LEFT/RIGHT taps; assert amounts after every pour against the mirror trace, END win, `Score: 520.`, Moves 8, poursLeft 4 at END.
- `play-375-win`: 375x667 touch, same seed and pours by real taps; assert zero horizontal overflow (`scrollWidth == innerWidth`, 0 px), every chrome control (START, POUR LEFT, POUR RIGHT, UNDO, each jug) at least 44 px on its short axis, scrollY pinned at 0 during taps.
- `play-320-lose`: 320x568 touch, a fixed legal-but-wrong pour sequence (mirror-chosen, hard-coded in the harness from the deal) spending the budget without both marks exact; assert `Out of pours.` with the correct exactness line, score equal to the mirror score for that sequence, 0 px overflow, 44 px chrome.
- `illegal-pours`: zero-transfer pour, path-end pour, and no-selection pour each leave amounts and poursLeft unchanged with the exact status strings of contract section 1.5.
- `keyboard-parity`: full win by keys only (`1`-`4`, `A`, `D`, Space) for seed 42 at 1280x800; held-key auto-repeat pours count once; UNDO by `U` restores the pre-pour tuple.
- `commit-guard`: two taps on POUR inside `ANIM_MS` execute exactly one pour; two Again taps from END start exactly one run.
- `persistence`: fresh storage shows `No best score yet.`; a stored best below the closing score is replaced at END only; a stored best above is kept; corrupt values (`"abc"`, `-5`, `12.5`, `1e20`, JSON object) sanitize to no-record display; blocked storage (throws on set/get) completes a full win with zero page errors and the in-memory best shown for the session.
- `again-redeals`: after END, AGAIN re-deals seed-identical amounts, targets, and budget (probe equality before START effects).
- `undo-leg`: pour, UNDO, amounts and poursLeft restored; second UNDO reads `Nothing to take back.`
- `network`: post-load request count 0 across a full win at 1280x800 and 375x667 (block after load, prove the block, then play).
- `ergonomics-overflow`: at 375x667 and 320x568 in TITLE, RUN READY, RUN PICKED, END win, END lose: 0 px horizontal overflow, all declared controls at least 44 px short axis, no control clipped.

**Red anchor (binding):** `--red-anchor 479afd7` exits 2 and names exactly 7 findings: missing game file `website/games/sluice.html`; missing hub card for SLUICE after STOW; missing capture `website/assets/game-sluice.png`; hero still sixteen; `CACHE_VERSION` still 56; precache still 29 with no `./games/sluice.html` entry; sitemap still 23 locs. (STOW precedent: exactly 7 findings.) No other finding may appear in the red list.

Exit discipline (frozen): PASS 0, FAIL 1, RED 2, SKIP 3. SKIP only with its bound named in output; the legs above have no anticipated SKIP on this box. A busy port refuses before spawn, kills nothing, exits 1 (house port-ownership pattern). Wall budget 300 s.

FR-2 (formulas and tolerances, exact, contract section 3.2). Mirror equality is bit-exact: integer amounts, pour lists, budgets, and scores must match the page exactly for seeds 1..200 and the three pinned vectors. Float means in the balance leg compare to 0.1, rates to 0.001 (contract section 1.8). Browser assertions are exact strings and tuples from contract sections 1.5 and 1.9; overflow tolerance is 0 px; chrome tolerance is >= 44 px measured by `getBoundingClientRect` short axis.

FR-3 (tuning constants and pins, binding table, contract section 3.3).

| Name | Default | Min | Max | Single file location |
|---|---|---|---|---|
| Balance seed range | 1..2000 | exact | exact | `dev/sluice-proof.py` balance leg |
| Mirror-equality seed range | 1..200 | exact | exact | `dev/sluice-proof.py` mirror leg |
| Expert win gate | >= 1.000 required (equals 1.000) | exact | exact | `dev/sluice-proof.py` balance leg |
| Expert mean gate | >= 480 (measured 539.6) | exact | exact | `dev/sluice-proof.py` balance leg |
| Greedy / random gates | win <= 0.10 each; means <= 150 / <= 80 | exact | exact | `dev/sluice-proof.py` balance leg |
| Red anchor base | `479afd7` | fixed SHA | fixed SHA | `dev/sluice-proof.py` constants |
| Exit discipline | PASS 0 / FAIL 1 / RED 2 / SKIP 3 | exact | exact | `dev/sluice-proof.py` |
| Harness port | one house port, preflight-bound | - | - | `dev/sluice-proof.py` constants |

FR-4 (balance thresholds, exact, contract section 1.8, enforced by the balance leg). Expert win rate over seeds 1..2000 equals 1.000 (construction gate; any unsolved deal FAILs). Expert mean score >= 480 (measured 539.6); expert median >= 500 (measured 540); expert minimum score >= 250 (measured 440); every seed has solution length in [4, 10] and `E0 >= 4` (asserted 2000/2000). Greedy win rate <= 0.10 (measured 0.009) and greedy mean <= 150 (measured 60.2). Random win rate <= 0.10 (measured 0.013) and random mean <= 80 (measured 27.6). Expert mean minus greedy mean >= 350 (measured 479.4); expert mean greater than greedy mean greater than random mean (539.6 > 60.2 > 27.6). Generation attempts <= 400 for every seed 1..2000 (measured max 36). Win-rate ordering between the two baselines is not asserted (greedy 0.009 vs random 0.013 is a measured local-minimum property, not a mirror bug). If the mirror disagrees with any measured value in contract section 1.8 beyond rounding (means to 0.1, rates to 0.001), the mirror is wrong until proven otherwise against section 1.9.

FR-5 (roster pin sweep, binding, contract section 3.4; every row moves in this story's PR).

| File | Pin(s) to move |
|---|---|
| `dev/hub-truth-proof.py` | `GAMES_EXPECTED` 16 to 17; `CACHE_VERSION_EXPECTED` 56 to 57; `PRECACHE_EXPECTED` 29 to 30; hero sixteen to seventeen; screenshot expectation 17 shots; docstring counts |
| `dev/site-smoke.py` | `PAGE_COUNT` 23 to 24; sluice page added to the page list; docstring counts |
| `dev/touch-parity-proof.py` | 16 games / 32 touch probes / 36 checks to 17 games / 34 probes / 38 checks; SLUICE leg added (core verb: pick jug then POUR, at 375x667 and 320x568) |
| `dev/ergonomics-proof.py` | SLUICE added to the measured-overflow page set; POUR LEFT, POUR RIGHT, UNDO classified TRUE-44 with measured rects; sluice in the chrome control declarations |
| `dev/discovery-proof.py` | `EXPECTED_CACHE` 56 to 57; `EXPECTED_PRECACHE` 29 to 30; `URL_COUNT` 23 to 24; 24 canonical URLs with sluice after stow; head-block leg counts 24 pages; S7 live hero pin to seventeen (release-wave classified, FR-6) |
| `dev/live-channel-proof.py` | `EXPECTED_PAGES` 22 to 23 (leaf rows); `EXPECTED_GAMES` 16 to 17; `EXPECTED_GAME_CARDS` 16 to 17; `EXPECTED_CACHE` 56 to 57; `EXPECTED_PRECACHE` 29 to 30; `HUB_VERSION` and What's New text checks move in the Gate 2 release commit only (FR-6) |
| `dev/empty-hands-proof.py` | `SW_CACHE_EXPECTED` 56 to 57 and its detail string |
| `dev/tint-proof.py` | `EXPECTED_CACHE` 56 to 57; live hero pin parameter to seventeen (historical red-anchor hero pins stay at their bases) |
| `dev/gavel-proof.py` | `!= 56` served check to `!= 57`; live hero-seventeen string; cache/precache detail strings |
| `dev/trivet-proof.py` | `!= 56` served check to `!= 57`; live hero-seventeen string; detail strings |
| `dev/stow-proof.py` | `!= 56` served check to `!= 57`; live roster strings (cache 57, precache 30, sitemap 24, hero seventeen) where they assert the live tree; its own red-anchor base expectations stay at their historical bases |

Kai re-greps at dev time and sweeps any additional live hit in the same pattern; the table is the floor, not a ceiling.

**Grep gate (binding; paste output into the PR):** search `dev/*.py` for live cache-56 pins (`EXPECTED_CACHE = 56`, `CACHE_VERSION_EXPECTED = 56`, `SW_CACHE_EXPECTED = 56`, `!= 56`, `cache 56` live detail strings) and for live roster pins (`16 games`, `PAGE_COUNT = 23`, `URL_COUNT = 23`, `PRECACHE_EXPECTED = 29`, hero sixteen as a live expectation). Zero live cache-56 pins and zero live 16-game pins may remain after the sweep. Classified exceptions, named in writing in the PR: (a) historical red-anchor expectations pinned to their own bases (including the new sluice red anchor naming cache 56, precache 29, sitemap 23 at `479afd7`); (b) release-wave-only items in FR-6.

FR-6 (release-wave classified items, do not sweep in the dev PR, contract section 3.5).

| Item | Moves when |
|---|---|
| `website/index.html` What's New heading to v0.76.0 | Gate 2 release commit only |
| `dev/live-channel-proof.py` `HUB_VERSION` to `v0.76.0` and hub-cache text check | Gate 2 release commit only |
| `dev/discovery-proof.py` S7 served-heading check to v0.76.0 | Gate 2 release commit only |
| Gate 1 analogues (What's New v0.75.1, `HUB_VERSION` v0.75.1) | Gate 1 release commit (branch `session97-release-pending` contents), before any Gate 2 work |

FR-7 (edge cases F1-F5 and failure modes, exact, contract section 3.6).

- **F1. Mirror drift.** Any field mismatch on seeds 1..200 or the three pins is FAIL exit 1. First suspect is BFS neighbour order, second is 32-bit wrapping, third is rng draw order in the deal. Root-cause before re-pinning; never edit the contract vectors to match a wrong mirror.
- **F2. Balance threshold miss.** If measured mirror values land outside contract section 1.8 thresholds, the harness FAILs and the tuning constants are not silently moved. Either the generation rule in the contract is amended in writing with re-measured vectors, or the story holds.
- **F3. Focused-button double fire.** Space/Enter on a focused START or AGAIN button activating twice is a known roster defect class; the keyboard-parity and commit-guard legs assert single-fire at both viewports with real key events.
- **F4. Pin stragglers.** Any live cache-56 or 16-game pin left behind reds its harness. The grep gate output goes in the PR; every hit is swept or classified in writing.
- **F5. Port conflict.** Preflight bind before spawn; refusal prints the contract line, exits 1, spawns and kills nothing.

FR-8 (balance rationale for this story, contract section 3.8). This story changes no gameplay numbers; its obligation is proof fidelity. The balance evidence lives in contract section 1.8 and is re-derived here by an independent mirror. Determinism gates: mirror equality seeds 1..200 bit-exact, pins exact, balance seeds 1..2000 within the section 1.8 thresholds. Any run-to-run difference in the harness is FAIL exit 1, root-caused, never retried to green.

## BDD scenarios

**Scenario 1: Red anchor names exactly the 7 missing pieces at base.**
Given the pre-fix base `479afd7`, when the red-anchor run executes, then it exits 2 naming exactly the 7 findings of FR-1 (missing game file, missing hub card, missing capture, hero still sixteen, `CACHE_VERSION` still 56, precache still 29 with no `./games/sluice.html` entry, sitemap still 23 locs). No other finding appears in the red list.

**Scenario 2: Full green run on the merged tree.**
Given the merged tree, when `dev/sluice-proof.py` runs, then it exits 0 with every leg PASS, prints its check counts, and reports zero page errors and zero post-load requests in the network leg.

**Scenario 3: Pinned vectors match through the page probe.**
Given seeds 7, 42, 1371 through the page probe, when compared to contract section 1.9, then every field matches exactly, including pour lists and final amounts (seed 7 score 560, seed 42 score 520, seed 1371 score 570).

**Scenario 4: Balance leg re-derives the contract numbers.**
Given the balance leg over seeds 1..2000, when it completes, then expert gates and baseline gates of FR-4 all pass with the measured numbers printed (expert 1.000 / 539.6 / 540 / 440..670; greedy 0.009 / 60.2; random 0.013 / 27.6; expert mean minus greedy mean 479.4; generation attempts max 36 against the 400 bound).

**Scenario 5: Real taps win and lose at phone viewports.**
Given a real Chromium browser, when `play-375-win` drives the pinned seed-42 pours by real taps at 375x667 and `play-320-lose` spends the budget with a fixed wrong sequence at 320x568, then the win shows `Both marks hit.` with `Score: 520.` and the lose shows `Out of pours.` with the mirror-equal score, both with 0 px horizontal overflow and every chrome control at least 44 px on its short axis.

**Scenario 6: Illegal, keyboard, guard, persistence, and network legs hold.**
Given the merged tree, when `illegal-pours`, `keyboard-parity`, `commit-guard`, `persistence`, `again-redeals`, `undo-leg`, `network`, and `ergonomics-overflow` run, then amounts and poursLeft are unchanged by illegal pours with exact status strings, keys alone reach the same END state as pointers, a double tap inside `ANIM_MS` executes exactly one pour, blocked and corrupt storage complete a full run with zero console errors, AGAIN re-deals seed-identical state, post-load request count is 0, and overflow is 0 px at 375x667 and 320x568 in every state.

**Scenario 7: Roster sweep leaves no live old pin.**
Given the grep gate output in the PR, when read, then no live cache-56 pin and no live 16-game pin remains in `dev/`, with classified exceptions named (historical red-anchor bases and the release-wave items of FR-6), and the swept harnesses (hub-truth, site-smoke, touch-parity, ergonomics, discovery, live-channel, empty-hands, tint, gavel, trivet, stow) run green against the 17-game roster. Busy port preflight refuses before spawn, kills nothing, exits 1.

## Acceptance criteria

- **AC-1.** `dev/sluice-proof.py` exists with the static leg of FR-1 passing on the merged tree: single self-contained game file, zero network tokens, no inline handlers, exactly one CONFIG with 14 keys and matching bounds, canonical mulberry32 present, `flambeee-sluice-best` the only storage key, section 1.5 copy byte-for-byte with zero em dashes, probe with 11 members, cache 57, precache 30 with position, sitemap 24, hero seventeen, card after STOW, capture exists.
- **AC-2.** Mirror leg passes bit-exact: page `expert(seed)` equals mirror `expert(seed)` field by field for seeds 1..200; the three pinned vectors exact through the page probe (all fields including pours and final amounts); `bounds()` contains every CONFIG default.
- **AC-3.** Balance leg passes every FR-4 threshold over seeds 1..2000 with measured numbers printed; expert win rate equals 1.000; any miss is FAIL exit 1 with tuning constants unmoved (F2).
- **AC-4.** All 11 browser legs of FR-1 pass by real taps/keys with no gameplay drivers: `play-1280-win`, `play-375-win`, `play-320-lose`, `illegal-pours`, `keyboard-parity`, `commit-guard`, `persistence`, `again-redeals`, `undo-leg`, `network`, `ergonomics-overflow`; zero page errors; zero post-load requests; overflow tolerance 0 px; chrome >= 44 px short axis.
- **AC-5.** Red anchor `--red-anchor 479afd7` exits 2 naming exactly the 7 findings of FR-1 and no other finding.
- **AC-6.** Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3; SKIP only with its bound named; busy-port refusal before spawn exits 1 killing nothing; wall budget 300 s.
- **AC-7.** Every pin row of FR-5 moved in this story's PR to 17 games, 24 pages, cache 57, precache 30, sitemap 24; grep gate output pasted in the PR shows zero live cache-56 pins and zero live 16-game pins, with classified exceptions named in writing.
- **AC-8.** Release-wave items of FR-6 untouched in the dev PR. Zero `website/`, zero `docs/`, zero `flambeee-team/` script bytes touched by this story.

## Design acceptance criteria (Rook, observable BDD, contract section 3.7, kept separate)

These are Rook's design acceptance criteria from contract section 3.7, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

- **AC252-1.** Given the pre-fix base `479afd7`, When the red-anchor run executes, Then it exits 2 naming exactly the 7 findings of section 3.1.
- **AC252-2.** Given the merged tree, When `dev/sluice-proof.py` runs, Then it exits 0 with every leg PASS, prints its check counts, and reports zero page errors and zero post-load requests in the network leg.
- **AC252-3.** Given seeds 7, 42, 1371 through the page probe, When compared to section 1.9, Then every field matches exactly, including pour lists and final amounts.
- **AC252-4.** Given the balance leg over seeds 1..2000, When it completes, Then expert gates and baseline gates of section 1.8 all pass with the measured numbers printed.
- **AC252-5.** Given the grep gate output in the PR, When read, Then no live cache-56 pin and no live 16-game pin remains in `dev/`, with classified exceptions named.

## Plan B (binding, contract section 3.6, in cut order)

(1) balance leg policy set drops random (greedy stays; thresholds for expert and greedy unchanged). (2) Mirror equality range 200 to 50 seeds (pins 7/42/1371 never drop). (3) Repeat counts on browser legs drop to single runs (assertions never reduced). Never cut: the static contract leg, mirror equality on the three pins, the balance thresholds of contract section 1.8, the red anchor, exit discipline, the grep gate, the win/lose/illegal/keyboard/persistence browser legs, or any roster pin row in FR-5. Harness Plan B from contract section 1.4 also stands: if a real-browser leg cannot drive the pinned win in-wave, the harness ships with that leg SKIP naming its bound, and the release does not cut until a real-browser full win exists (no SKIP converted to PASS on a code assertion).

## Dependencies and collision notes

- Story 252 (Kai) touches ONLY `dev/sluice-proof.py` (new) and the roster pin constants in the `dev/*.py` files of FR-5. Kai never edits `website/` (all files incl. `sw.js`), `docs/`, or `flambeee-team/` scripts. `website/sw.js` line 21 belongs to Story 251/Riven; Story 252 reads the bump, never writes it.
- Story 252 must be able to verify Stories 250 and 251 in the same or a parallel PR; Kai never edits the game or hub to make a leg pass, Riven never edits a harness to make the game pass.
- Plan B cuts (drop random policy, mirror range 200 to 50, single browser runs) are recorded in the PR if taken; pins 7/42/1371 never drop.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing.

## Out of scope (explicit)

OUT OF SCOPE: any `website/` byte (game, hub, `sw.js`, sitemap, capture all belong to Riven); any `docs/` byte; any `flambeee-team/` script byte (the release gate is Story 254); the release-wave classified items of FR-6 in the dev PR; editing contract vectors to match a wrong mirror (F1); silently moving tuning constants on a threshold miss (F2); changes to the other 16 games, the 6 apps, FPS, controller, app, native, `src/`, cron, or config work; distribution action; traffic interpretation before 2026-12-31; hardware claims; combined release cut; history rewrite, force push, or force tag in the dev wave (01:55 merges nothing; only the 02:55 wave merges).

## Files touched

- New: `dev/sluice-proof.py`.
- Modified: roster pin constants in `dev/hub-truth-proof.py`, `dev/site-smoke.py`, `dev/touch-parity-proof.py`, `dev/ergonomics-proof.py`, `dev/discovery-proof.py`, `dev/live-channel-proof.py`, `dev/empty-hands-proof.py`, `dev/tint-proof.py`, `dev/gavel-proof.py`, `dev/trivet-proof.py`, `dev/stow-proof.py` (FR-5 rows only), plus any additional live hit found by the dev-time re-grep in the same pattern, named in the PR.
- No other file is touched by this story. Zero served bytes beyond reading the tree.

## Proof required in the dev record

PROOF: `dev/sluice-proof.py` exit 0 on the merged tree with every leg PASS and check counts printed (static, mirror seeds 1..200 bit-exact, pins 7/42/1371 exact, balance seeds 1..2000 thresholds of FR-4 with measured numbers, all 11 browser legs by real taps/keys, zero page errors, zero post-load requests); red anchor `--red-anchor 479afd7` exit 2 naming exactly the 7 findings; grep gate output pasted in the PR showing zero live cache-56 pins and zero live 16-game pins with classified exceptions named; swept harnesses green (hub-truth 17/57/30, site-smoke 24 pages, touch-parity 17 games / 34 probes / 38 checks, ergonomics SLUICE TRUE-44, discovery 57/30/24, live-channel 17/17/57/30 roster rows); no run retried to green (any run-to-run difference is FAIL exit 1, root-caused). Rook design review APPROVED with zero blocking findings; Scout QA GO on the merged artifact.
