# Story 265: CREASE proof harness and roster pins (Session 101, P0c)

**Status:** Ready for development (Session 101, 2026-12-25).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 3).
**Priority:** P0c, tooling (zero served bytes beyond reading the tree).
**Assigned to:** **Kai** (backend/tooling). Kai owns `dev/*.py` only in this story, plus re-pinning the roster constants listed in FR-5. Kai never edits `website/games/crease.html`, `website/index.html`, `website/sw.js`, or `website/sitemap.xml` (Riven's files, Stories 263 and 264). Riven never edits a harness to make the game pass.
**Files touched:** New `dev/crease-proof.py`; roster pin constants in the `dev/*.py` files of FR-5. No `website/` file, no `docs/` file, no `flambeee-team/` script.
**Depends on:** Stories 263 and 264 (Riven); `flambeee-team/design-handoff.md` Session 101 sections 1, 2, and 3 (Rook, binding); base `887c8f9` for the red anchor. Story 265 must be able to verify Stories 263 and 264 in the same or a parallel PR; Kai never edits the game or hub to make a leg pass. Merge order: Riven's Stories 263+264 PR (cache 59) merges before Kai's Story 265 PR (pins 59).

## Summary

New `dev/crease-proof.py`, stdlib plus the house Playwright pattern, zero served bytes beyond reading the tree. It proves CREASE five ways: a static contract leg, an independent Python mirror (mulberry32 bit-exact, deal, fold simulation, BFS solver) that must reproduce the page `expert(seed)` field for field, a balance simulation over seeds 1..2000 with the thresholds of contract section 1.11, real-browser legs at 1280x800, 375x667, and 320x568 driven by real taps and keys, and a roster pin sweep with a grep gate. Exit discipline is frozen: PASS 0 / FAIL 1 / RED 2 / SKIP 3. The roster pin sweep moves every live pin to 19 games, 6 apps, 26 pages, 25 hub cards, sitemap 26, cache 59, precache 32, and the grep gate proves zero live cache-58 pins remain. `dev/discovery-proof.py` static S4 is re-run explicitly after the cache/precache bump (Session 100 lesson).

## Scope / functional requirements

FR-1 (legs, exact, contract section 3.1). Legs run in this order: static contract leg, independent Python mirror leg, balance leg, real-browser legs, roster pin sweep leg.

**Static contract leg:** `crease.html` exists, zero network calls / zero external URLs, CONFIG keys and defaults equal Story 263 FR-4, `BEST_KEY` exact, probe members present (`version`, `config`, `bounds`, `state`, `strip`, `target`, `crease`, `side`, `foldsLeft`, `used`, `history`, `best`, `expert`), mulberry32 canonical text present, no inline handler attributes, 44 px targets present in CSS contract, exact TITLE/RUN/END copy strings from Story 263 FR-6 present, zero em dashes in shipped copy. The Story 264 surface (card after FULCRUM, hero nineteen, cache 59, precache 32 with position, sitemap 26, capture IHDR 1280x800) is read here, owned there.

**Independent Python mirror leg:** mulberry32 bit-exact (first-draw vectors including the Story 263 FR-9 canonical check: `mulberry32(7)` first three draws `0.011704753153026104`, `0.06195825757458806`, `0.97690763277933`, asserted to full double precision), deal vectors (`target0` equality over seeds 1..2000 against the JS deal via probe batch or mirrored reimplementation cross-checked on seeds 1..200 live plus pinned vectors exactly), fold simulation bit-exact (replay `scrambleMoves` and `expertMoves` for seeds 7, 42, 1371 and assert the Story 263 FR-9 worked states fold for fold), expert solver parity (BFS neighbour order `(c,'L')` then `(c,'R')` for `c` ascending; `expertMoves`, `depth`, `budget`, `score` equal on seeds 1..200 and the three pins).

**Balance leg:** seeds 1..2000, policies expert/random/naive/greedy exactly as Story 263 FR-8; assert every threshold there (win rates, means, ordering, depth/budget ranges 2000/2000). Any miss is FAIL 1.

**Real-browser legs at 1280x800, 375x667, 320x568** (real taps/keys only, no probe-only state injection for win/lose paths): full win path (seed 42 expert sequence via crease keys + side keys + Enter), full lose paths (collapsed wrong stack and budget-out unfolded), undo, illegal fold (E1), reload to TITLE, blocked storage (denial silent, game still plays to END), zero horizontal overflow at 375x667 and 320x568, 44 px targets measured, keyboard parity leg (Story 263 design block parity scenario). Roster/hub assertions (card after FULCRUM, hero nineteen, cache 59, precache 32 after fulcrum, sitemap 26, capture IHDR 1280x800) ride the static + browser legs.

**Roster pin sweep leg:** update every harness pin to 19 games / 6 apps / 26 pages / 25 hub cards / sitemap 26 / cache 59 / precache 32 (FR-5); grep gate proving no live cache-58 pin remains in `dev/*.py` (excluding historical decision records and proof logs). Re-run `dev/discovery-proof.py` static S4 explicitly after the cache/precache bump (Session 100 lesson: S4 failed on the merged tree because it pinned the sw.js delta; the new expectation is `crease.html` after `fulcrum.html`, cache 59).

**Red anchor (binding):** a dedicated commit on the harness branch with the game file absent (or the harness pointed at a tree without `crease.html`) exits 2 naming exactly the missing-game findings; the anchor commit is then removed from the branch history presented for merge (kept as evidence in the PR body / proof log), never merged as a broken tree. The 01:55 wave does not proceed past Kai's PR without the red anchor recorded.

Exit discipline (frozen, every run): PASS 0 / FAIL 1 / RED 2 / SKIP 3. A leg that cannot bind its browser SKIP-names its bound and does not convert to PASS on a code assertion. Static/mirror/balance legs never SKIP for environment reasons alone.

FR-2 (mirror specification, binding for Kai, contract section 3.2).

- Python mulberry32: every intermediate op masked to 32 bits (`& 0xFFFFFFFF`); imul as `(a * b) & 0xFFFFFFFF` on unsigned representatives; final draw `((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0`. Canonical check: seed 7 first three draws equal the Story 263 FR-9 values to full double precision.
- Fold function: implement Story 263 FR-3 fold rule exactly (mirror index, stack reversal `reversed(moving) ++ stationary`, overhang extension, renumber left to right). Assert Examples 1 to 4 of Story 263 FR-3 plus the tile-conservation invariant (E10) after every fold.
- BFS: neighbour order `(1,L),(1,R),(2,L),(2,R),...`; visited key = state string; goal = single stack equals `target0`. Assert pins 7/42/1371 field for field (Story 263 FR-9), including the worked intermediate states.

FR-3 (states, inputs, transitions, harness surface, contract section 3.3). Harness states: `RED` (game absent, exit 2, findings named), `FAIL` (game present, any leg red, exit 1), `PASS` (all bound legs green, exit 0), `SKIP` (a leg cannot bind its environment, exit 3 with the bound named). Transitions: RED to FAIL/PASS only by adding the real game; FAIL to PASS only by fixing product or harness (never by loosening a threshold without a contract amendment); any state to SKIP only by naming the unbindable leg (browser missing), never to hide a red leg. Inputs: filesystem tree + optional local server + real browser; no network beyond localhost.

FR-4 (balance thresholds, exact, Story 263 FR-8, enforced by the balance leg). Expert win rate over seeds 1..2000 equals 1.000. Every seed depth in [3, 5] and budget in [5, 7] asserted 2000/2000. Expert mean >= 400 pts (measured 427.1); expert median >= 400 (measured 420); expert min >= 400 (measured 400). Random win rate <= 0.10 (measured 0.0165) and random mean <= 80 pts (measured 22.7); naive win rate <= 0.10 (measured 0.0165) and naive mean <= 80 pts (measured 23.1); greedy win rate <= 0.15 (measured 0.0335) and greedy mean <= 120 pts (measured 44.2). Ordering: expert mean > greedy mean > random mean and expert mean > naive mean (427.1 > 44.2 > 22.7; 427.1 > 23.1). Pinned vectors (Story 263 FR-9) reproduce field for field; seeds 1..200 mirror equality (`target0`, `depth`, `expertMoves`, `budget`, `score`) holds 200/200. Seeds and run count: balance seeds 1..2000 (2,000 deals, one run each per policy); mirror equality seeds 1..200; pinned vectors seeds 7, 42, 1371. If the mirror disagrees with any measured value beyond rounding, the mirror is wrong until proven otherwise against the pinned vectors.

FR-5 (roster pin sweep, binding list, contract section 3.4). Sweep across `dev/*.py` harnesses (Kai owns the list; every pin found by grep for 18-game / cache-58 / precache-31 / sitemap-25 / hero-eighteen expectations moves in the same PR):

- Games 18 to 19; pages 25 to 26; hub cards 24 to 25; sitemap 25 to 26; cache 58 to 59; precache 31 to 32; hero `Eighteen` to `Nineteen`.
- `dev/discovery-proof.py` S4: precache expectation updated so `crease.html` follows `fulcrum.html` at cache 59; S4 re-run explicitly on the merged tree (Session 100 discovery S4 note).
- Sanctioned release-wave pins (`dev/live-channel-proof.py` `HUB_VERSION`, `dev/discovery-proof.py` S7 served heading) move to v0.78.0 **in the release commit only**, not in Story 265.
- Grep gate: `grep -rn "CACHE_VERSION = 58\|cache 58\|precache 31" dev/*.py` (live pins) reads clean after the sweep; historical records under `docs/design-decisions/` and `dev/proof-logs/` are exempt and named as such in the leg output.

The sweep list is exhaustive for this contract; Kai greps base `887c8f9` pin by pin and reports the before/after count per file in the PR body. Any live pin found outside this list is added to the list in the PR body with its file named, never silently skipped. Merge order matters: Riven's Stories 263+264 PR (cache 59) merges before Kai's Story 265 PR (pins 59).

FR-6 (tuning constants and pins, binding table, contract section 3.5).

| Name | Default | Min | Max | Unit | Location |
|---|---|---|---|---|---|
| `BALANCE_SEED_MIN` | 1 | 1 | 1 | seed | `dev/crease-proof.py` |
| `BALANCE_SEED_MAX` | 2000 | 2000 | 2000 | seed | `dev/crease-proof.py` |
| `MIRROR_SEED_MAX` | 200 | 200 | 200 | seed | `dev/crease-proof.py` |
| `PIN_SEEDS` | `7, 42, 1371` | exact | exact | seeds | `dev/crease-proof.py` |
| `RANDOM_SEED_OFFSET` | 1000003 | 1000003 | 1000003 | seed offset | `dev/crease-proof.py` |
| `EXPECT_GAMES` | 19 | 19 | 19 | games | `dev/crease-proof.py` (sweep, FR-5) |
| `EXPECT_PAGES` | 26 | 26 | 26 | pages | `dev/crease-proof.py` |
| `EXPECT_CARDS` | 25 | 25 | 25 | cards | `dev/crease-proof.py` |
| `EXPECT_SITEMAP` | 26 | 26 | 26 | locs | `dev/crease-proof.py` |
| `EXPECT_CACHE` | 59 | 59 | 59 | version | `dev/crease-proof.py` |
| `EXPECT_PRECACHE` | 32 | 32 | 32 | entries | `dev/crease-proof.py` |
| Viewports | `1280x800, 375x667, 320x568` | exact | exact | px | `dev/crease-proof.py` |

Formulas with units: balance runs `[runs] = (2000 - 1 + 1) [seeds] x 4 [policies] = 8000 [runs]`; mirror equality `[seeds] = 200`; exit codes are unitless integers (0/1/2/3) per FR-1.

FR-7 (edge cases and failure modes, exact, contract section 3.6).

- **E265-1 (red anchor):** harness exits 0 without the game file, or exits 1/3 instead of 2, is FAIL of the harness itself. Anchor must name the missing findings (game file, probe, copy, CONFIG).
- **E265-2 (mirror drift):** any seed 1..200 mismatch, any pin field mismatch, or any worked-state mismatch is FAIL 1. Do not re-pin to broken JS; the contract (Story 263) is the reference.
- **E265-3 (balance miss):** any Story 263 FR-8 threshold miss is FAIL 1. Re-pinning thresholds to measured-broken values without a Rook amendment is forbidden.
- **E265-4 (SKIP honesty):** a browser leg that cannot run SKIPs (3) naming its bound (no browser, no display); the cut does not proceed on SKIP. Static/mirror/balance legs never SKIP for environment reasons alone.
- **E265-5 (discovery S4):** if `dev/discovery-proof.py` S4 still pins the pre-bump sw.js delta on the merged tree, Story 265 is incomplete even if `crease-proof.py` is green (Session 100 lesson).
- **Failure mode:** harness green on a tree where the served page differs (stale cache, wrong branch) is caught by the live-verify step in the release wave (contract section 5), not by this harness alone.
- **Plan B:** if a real-browser leg cannot drive the pinned win in-wave (e.g. crease-chip hit areas mismeasured), that leg SKIPs naming its bound and the release does not cut until a real-browser full win exists (no SKIP converted to PASS on a code assertion; SLUICE precedent). Never cut: the mirror leg, the balance leg, the red anchor, exit discipline, or the roster sweep. If the Python mirror cannot reproduce mulberry32 bit-exactly, the harness does not ship and Story 263 does not cut.

## BDD scenarios

**Scenario 1: Red anchor names the missing game.** Given the harness run without `crease.html` present, when it exits, then the exit code is 2 and the output names the missing-game findings (red anchor). A red anchor that passes or exits 1/3 is itself a FAIL.

**Scenario 2: Full green run on the shipped tree.** Given the shipped game tree, when `dev/crease-proof.py` runs, then it exits 0, the balance leg reports seeds 1..2000 with expert win rate 1.000 and mean 427.1 pts, and the mirror leg reports seeds 1..200 equal plus pins 7/42/1371 reproduced fold for fold.

**Scenario 3: Pinned vectors match through the page probe.** Given seeds 7, 42, 1371 through the page probe, when compared to Story 263 FR-9, then every field matches exactly (`target0`, every `scrambleMoves` and `expertMoves` fold, `depth`, `budget`, `score`, `solved`), and both sequences replay to the worked intermediate states.

**Scenario 4: Balance leg re-derives the contract numbers.** Given the balance leg over seeds 1..2000, when it completes, then the gates of FR-4 all pass with the measured numbers printed (expert 1.000 / 427.1 / 420 / 400..440; random 0.0165 / 22.7; naive 0.0165 / 23.1; greedy 0.0335 / 44.2; every depth in [3, 5] and budget in [5, 7]).

**Scenario 5: Real keys win at phone viewports with zero overflow.** Given a real browser at 375x667, when the win path (seed 42 expert sequence) is driven with real keys (crease keys + side keys + Enter), then END win shows `Order matched.` with `E D C F B A.` and `4 of 6.`, and horizontal overflow measures zero with every RUN control at least 44 px on its short axis.

**Scenario 6: Lose, undo, illegal, reload, and blocked-storage legs hold.** Given the merged tree, when the browser legs run, then the collapsed-wrong-stack lose and the budget-out unfolded lose show the exact END copy of Story 263 FR-6, one UNDO restores exactly and a second reads `Nothing to take back.`, the no-crease fold is free with `Pick a crease first.`, reload returns to TITLE, and blocked storage completes a full run with zero page errors.

**Scenario 7: Roster sweep leaves no live old pin, and discovery S4 passes.** Given the merged tree, when the grep gate and `dev/discovery-proof.py` static S4 run, then no live cache-58 pin remains in `dev/*.py` outside the named exemptions, and S4 passes with `crease.html` after `fulcrum.html` at cache 59 (no stale delta pin).

## Acceptance criteria

- **AC-1.** `dev/crease-proof.py` exists with the static leg of FR-1 passing on the merged tree: single self-contained game file, zero network calls / zero external URLs, no inline handlers, exactly one CONFIG with 6 keys and matching bounds, canonical mulberry32 present, `flambeee-crease-best` the only storage key, Story 263 FR-6 copy byte-for-byte with zero em dashes, probe with 13 members, cache 59, precache 32 with position, sitemap 26, hero nineteen, card after FULCRUM, capture exists at IHDR 1280x800.
- **AC-2.** Mirror leg passes bit-exact: page `expert(seed)` equals mirror `expert(seed)` field by field for seeds 1..200; the three pinned vectors exact through the page probe (all fields including every scramble and expert fold); `bounds()` contains every CONFIG default; worked intermediate states reproduced fold for fold.
- **AC-3.** Balance leg passes every FR-4 threshold over seeds 1..2000 with measured numbers printed; expert win rate equals 1.000; any miss is FAIL exit 1 with tuning constants unmoved (E265-3).
- **AC-4.** Real-browser legs pass by real taps/keys with no probe-only state injection for win/lose paths: full win path, both lose paths, undo, illegal fold, reload, blocked storage, zero overflow at 375x667 and 320x568, 44 px targets measured, keyboard parity; zero page errors.
- **AC-5.** Red anchor (harness pointed at a tree without `crease.html`) exits 2 naming exactly the missing-game findings; the anchor commit is removed from the merge history and kept as PR evidence.
- **AC-6.** Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3; SKIP only with its bound named; the cut does not proceed on SKIP.
- **AC-7.** Every pin row of FR-5 moved in this story's PR to 19 games, 6 apps, 26 pages, 25 hub cards, sitemap 26, cache 59, precache 32; grep gate output pasted in the PR shows zero live cache-58 pins with exemptions named in writing; `dev/discovery-proof.py` S4 re-run green on the merged tree.
- **AC-8.** Release-wave pins (`dev/live-channel-proof.py` `HUB_VERSION`, `dev/discovery-proof.py` S7 served heading) untouched in the dev PR. Zero `website/`, zero `docs/`, zero `flambeee-team/` script bytes touched by this story.

## Design acceptance criteria (Rook, observable BDD, contract section 3.7, kept separate)

These are Rook's design acceptance criteria from contract section 3.7, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

```text
Given the harness run without crease.html present, when it exits,
then the exit code is 2 and the output names the missing-game findings
(red anchor).

Given the shipped game tree, when dev/crease-proof.py runs, then it
exits 0, the balance leg reports seeds 1..2000 with expert win rate
1.000 and mean 427.1 pts, and the mirror leg reports seeds 1..200
equal plus pins 7/42/1371 reproduced fold for fold.

Given a real browser at 375x667, when the win path is driven with real
keys, then END win shows and horizontal overflow measures zero.

Given the merged tree, when discovery-proof S4 runs, then it passes
with crease.html after fulcrum.html at cache 59 (no stale delta pin).
```

## Plan B (binding, contract section 3.6)

If a real-browser leg cannot drive the pinned win in-wave (e.g. crease-chip hit areas mismeasured), that leg SKIPs naming its bound and the release does not cut until a real-browser full win exists (no SKIP converted to PASS on a code assertion; SLUICE precedent). Never cut: the mirror leg, the balance leg, the red anchor, exit discipline, or the roster sweep. If the Python mirror cannot reproduce mulberry32 bit-exactly, the harness does not ship and Story 263 does not cut. This story adds no second tuning surface: any threshold change requires a contract amendment by Rook and a re-pin in the same PR. Pass = exit 0 with every Story 263 FR-8 threshold met; anything else is FAIL 1 (or RED 2 / SKIP 3 per FR-1).

## Dependencies and collision notes

- Story 265 (Kai) touches ONLY `dev/crease-proof.py` (new) and the roster pin constants in the `dev/*.py` files of FR-5. Kai never edits `website/` (all files incl. `sw.js`), `docs/`, or `flambeee-team/` scripts. `website/sw.js` line 21 belongs to Story 264/Riven; Story 265 reads the bump, never writes it.
- Story 265 must be able to verify Stories 263 and 264 in the same or a parallel PR; Kai never edits the game or hub to make a leg pass, Riven never edits a harness to make the game pass.
- Merge order is binding: Riven's Stories 263+264 PR merges before Kai's Story 265 PR (contract section 5.2).
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing.

## Out of scope (explicit)

OUT OF SCOPE: any `website/` byte (game, hub, `sw.js`, sitemap, capture all belong to Riven); any `docs/` byte; any `flambeee-team/` script byte (the release gate stays untracked outside the repo); the release-wave pins (`dev/live-channel-proof.py` `HUB_VERSION`, `dev/discovery-proof.py` S7 served heading to v0.78.0) in the dev PR; editing contract vectors to match a wrong mirror (E265-2); silently moving tuning constants or thresholds on a threshold miss (E265-3); converting a SKIP to PASS on a code assertion (E265-4); changes to the other 18 games, the 6 apps, FPS, controller, app, native, `src/`, cron, or config work; distribution action; traffic interpretation before 2026-12-31; hardware claims; a second cut.

## Files touched

- New: `dev/crease-proof.py`.
- Modified: roster pin constants in the `dev/*.py` harnesses of FR-5 (every live 18-game / cache-58 / precache-31 / sitemap-25 / hero-eighteen pin; Kai reports the before/after count per file in the PR body).
- No other file is touched by this story. Zero served bytes beyond reading the tree.

## Proof required in the dev record

PROOF: `dev/crease-proof.py` exit 0 on the merged tree with every leg PASS and check counts printed (static, mirror seeds 1..200 bit-exact, pins 7/42/1371 exact, balance seeds 1..2000 thresholds of FR-4 with measured numbers, real-browser legs by real taps/keys at 1280x800, 375x667, 320x568, zero page errors, zero post-load requests); red anchor (tree without `crease.html`) exit 2 naming exactly the missing-game findings, kept as PR evidence and not merged; grep gate output pasted in the PR showing zero live cache-58 pins with exemptions named and before/after counts per file; `dev/discovery-proof.py` static S4 re-run green on the merged tree with `crease.html` after `fulcrum.html` at cache 59; no run retried to green (any run-to-run difference is FAIL exit 1, root-caused). Rook design review APPROVED with zero blocking findings; Scout QA GO on the merged artifact.
