# Story 269: ONEWAY proof harness and roster pins (Session 102, P0c)

**Status:** Ready for development (Session 102, 2026-12-28).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 3).
**Priority:** P0c, tooling (zero served bytes beyond reading the tree).
**Assigned to:** **Kai** (backend/tooling). Kai owns `dev/*.py` only in this story, plus re-pinning the roster constants listed in FR-5. Kai never edits `website/games/oneway.html`, `website/index.html`, `website/sw.js`, or `website/sitemap.xml` (Riven's files, Stories 267 and 268). Riven never edits a harness to make the game pass.
**Files touched:** New `dev/oneway-proof.py`; roster pin constants in the `dev/*.py` files of FR-5. No `website/` file, no `docs/` file, no `flambeee-team/` script.
**Depends on:** Stories 267 and 268 (Riven); `flambeee-team/design-handoff.md` Session 102 sections 1, 2, and 3 (Rook, binding); base `dfe84b9` for the red anchor. Story 269 must be able to verify Stories 267 and 268 in the same or a parallel PR; Kai never edits the game or hub to make a leg pass. Merge order: Riven's Stories 267+268 PR (cache 60) merges before Kai's Story 269 PR (pins 60).

## Summary

New `dev/oneway-proof.py`, stdlib plus the house Playwright pattern, zero served bytes beyond reading the tree. It proves ONEWAY five ways: a static contract leg, an independent Python mirror (mulberry32 bit-exact, deal, edge reversal simulation, BFS solver) that must reproduce the page `expert(seed)` field for field, a balance simulation over seeds 1..2000 with the thresholds of contract section 1.11, real-browser legs at 1280x800, 375x667, and 320x568 driven by real taps and keys, and a roster pin sweep with a grep gate. Exit discipline is frozen: PASS 0 / FAIL 1 / RED 2 / SKIP 3. The roster pin sweep moves every live pin to 20 games, 6 apps, 27 pages, 26 hub cards, sitemap 27, cache 60, precache 33, and the grep gate proves zero live cache-59 pins remain. `dev/discovery-proof.py` static S4 is re-run explicitly after the cache/precache bump (Session 100 lesson).

## Scope / functional requirements

FR-1 (legs, exact, contract section 3.1). Legs run in this order: static contract leg, independent Python mirror leg, balance leg, real-browser legs, roster pin sweep leg.

**Static contract leg:** single file `website/games/oneway.html` exists; zero network calls (no `fetch`, `XMLHttpRequest`, `sendBeacon`, `WebSocket`, external URL); exactly one localStorage key literal `flambeee-oneway-best`; `CONFIG` block present with the 5 numeric keys and `BEST_KEY` of Story 267 FR-4; canonical mulberry32 check (`mulberry32(7)` first three draws are `0.011704753153026104`, `0.06195825757458806`, `0.97690763277933`, asserted to full double precision); probe `window.__oneway` version 1 with all Story 267 FR-7 members (`version`, `config`, `bounds`, `state`, `badges`, `heads`, `counts`, `used`, `flipsLeft`, `history`, `best`, `expert`); 7 standing head elements of Story 268 FR-1; no inline handler attributes; 44 px targets present in CSS contract; exact TITLE/RUN/END copy strings from Story 267 FR-6 present; zero em dashes in shipped copy. The Story 268 surface (card after CREASE, hero twenty, cache 60, precache 33 with position, sitemap 27, capture IHDR 1280x800) is read here, owned there.

**Independent Python mirror leg:** seeded deal (Story 267 FR-3) bit-exact against the JS page via the probe: `badges`, `start`, `expertMoves`, `depth`, `budget`, `attempts`, `score` field-for-field over seeds 1..200 (200/200) plus pinned vectors 7, 42, 1371 (Story 267 FR-9, full field equality, not score alone). Edge reversal simulation replays `expertMoves` under Story 267 FR-3 and asserts the count predicate; badge counts asserted after every flip; count integrity invariant (E10) asserted in every state.

**Balance leg:** sections 1.11 policies over seeds 1..2000 with the pass thresholds there verbatim (expert 1.0000 / 339.8 mean; random 0.0000 / 59.1; naive 0.0580 / 99.8; greedy 0.2015 / 185.0; ordering expert > greedy > naive > random). Any miss is FAIL 1, never a silent re-pin.

**Real-browser legs at 1280x800, 375x667, and 320x568** (real taps and keys only, no probe-only state injection for win/lose paths): full win path (seed 7 vector via keys and via taps), full lose path (budget exhausted), undo (ok and empty), reload to TITLE, blocked storage (denial silent, `No best score yet.`), keyboard parity (Story 267 design block parity scenario), zero horizontal overflow at all three viewports, 44 px street targets on the short axis (street controls are letter-identical taps: the street tap zone and its accessible name; the harness measures the rendered control boxes). Evidence includes the red anchor run (exit 2, findings named). Roster/hub assertions (card after CREASE, hero twenty, cache 60, precache 33 after crease, sitemap 27, capture IHDR 1280x800) ride the static + browser legs.

**Roster pin sweep leg:** update every harness pin to 20 games / 6 apps / 27 pages / 26 hub cards / sitemap 27 / cache 60 / precache 33 (FR-5); grep gate proving no live cache-59 pin and no live 19-game pin remains in `dev/` after the sweep (historical references in docs and decision records are exempt and must not be rewritten). Re-run `dev/discovery-proof.py` static S4 explicitly after the cache/precache bump (Session 100 lesson: S4 failed on the merged tree because it pinned the sw.js delta; S4 must pin the oneway-after-crease insertion for this session).

**Red anchor (binding):** a red anchor commit (base `dfe84b9` without the game or with the game file removed) must exit 2 naming the missing findings (game file, probe, cache 60, precache 33, card, capture); the harness never exits 0 on an incomplete tree. The anchor commit is then removed from the branch history presented for merge (kept as evidence in the PR body / proof log), never merged as a broken tree. The 01:55 wave does not proceed past Kai's PR without the red anchor recorded.

Exit discipline (frozen, every run): PASS 0 / FAIL 1 / RED 2 / SKIP 3. A leg that cannot bind its browser SKIP-names its bound and does not convert to PASS on a code assertion; SKIP is never PASS. Static/mirror/balance legs never SKIP for environment reasons alone.

FR-2 (mirror specification, binding for Kai, contract section 3.2).

- Python mulberry32: every intermediate op masked to 32 bits (`& 0xFFFFFFFF`); imul as `(a * b) & 0xFFFFFFFF` on unsigned representatives; final draw `((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0`. Canonical check: seed 7 first three draws equal the Story 267 FR-9 values to full double precision.
- Deal, flip, and counts: implement the Story 267 FR-3 deal exactly (draw `K`, then 13 target bits, then `K` Fisher-Yates swaps in edge index order, rejection on BFS depth < 5 with a continued rng stream and no reseed), the flip rule and head-out counts, and the count integrity invariant (E10). Assert Examples 1 to 3 of Story 267 FR-3.
- BFS: neighbour order edge index 0 to 12, canonical comma-joined heads key, first satisfying state dequeued wins. Assert pins 7/42/1371 field for field (Story 267 FR-9), including the worked count sequences. Parity fields per seed: `badges`, `start`, `target`, `scrambleEdges`, `K`, `attempts`, `expertMoves`, `depth`, `budget`, `score`, `solved`. Seeds 1..200 must match 200/200; pinned vectors 7, 42, 1371 must match field for field including worked count sequences. Solver-cost note for the harness author: BFS over at most 8192 states per deal; seeds 1..2000 balance with rejection re-deals runs in about a minute in CPython (measured 54 s for the full contract balance on this box); keep the mirror leg at seeds 1..200 and the balance leg in the mirror itself (no browser) so the harness stays inside the wave budget.

FR-3 (states, inputs, transitions, harness surface, contract section 3.3). Harness states: `RED` (anchor tree, exit 2, findings named), `PASS` (all legs green, exit 0), `FAIL` (a named leg failed, exit 1), `SKIP` (a leg cannot run, exit 3, named). Transitions: any run ends in exactly one exit; SKIP is never PASS. Inputs: harness CLI arguments for seed ranges and viewport legs (Kai owns flag spelling; the contract binds only the exit codes and the leg contents above).

FR-4 (balance thresholds, exact, Story 267 FR-8, enforced by the balance leg). Expert win rate over seeds 1..2000 equals 1.0000 (measured 2000/2000). Every seed depth in [5, 11] and budget in [7, 13] asserted 2000/2000. Expert mean >= 300 pts (measured 339.8); expert median >= 300 (measured 340); expert min >= 260 (measured 280). Random win rate = 0.0000 over seeds 1..2000 (measured 0; any random win is a deal defect signal and fails the leg) and random mean <= 90 pts (measured 59.1); naive win rate <= 0.12 (measured 0.0580) and naive mean <= 150 pts (measured 99.8); greedy win rate <= 0.30 (measured 0.2015) and greedy mean <= 250 pts (measured 185.0). Ordering: expert mean > greedy mean > naive mean > random mean (339.8 > 185.0 > 99.8 > 59.1). Pinned vectors (Story 267 FR-9) reproduce field for field; seeds 1..200 mirror equality (`badges`, `start`, `expertMoves`, `depth`, `budget`, `attempts`, `score`) holds 200/200. Seeds and run count: balance seeds 1..2000 (2,000 deals, one run each per policy, 8,000 policy runs total); mirror equality seeds 1..200; pinned vectors seeds 7, 42, 1371. If the mirror disagrees with any measured value beyond rounding, the mirror is wrong until proven otherwise against the pinned vectors.

FR-5 (roster pin sweep, binding list, contract section 3.4). Sweep across `dev/*.py` harnesses (Kai owns the list; every pin found by grep for 19-game / cache-59 / precache-32 / sitemap-26 / hero-nineteen expectations moves in the same PR):

- Games 19 to 20; pages 26 to 27; hub cards 25 to 26; sitemap 26 to 27; cache 59 to 60; precache 32 to 33; hero `Nineteen` to `Twenty`.
- `dev/discovery-proof.py` S4: precache expectation updated so `oneway.html` follows `crease.html` at cache 60; S4 re-run explicitly on the merged tree (Session 100 discovery S4 note).
- Sanctioned release-wave pins (`dev/live-channel-proof.py` `HUB_VERSION`, `dev/discovery-proof.py` S7 served heading) move to v0.79.0 **in the release commit only**, not in Story 269.
- Grep gate: no live cache-59 pin and no live 19-game pin remains in `dev/` after the sweep; historical references in docs and decision records are exempt and named as such in the leg output.

The sweep list is exhaustive for this contract; Kai greps base `dfe84b9` pin by pin and reports the before/after count per file in the PR body. Any live pin found outside this list is added to the list in the PR body with its file named, never silently skipped. Merge order matters: Riven's Stories 267+268 PR (cache 60) merges before Kai's Story 269 PR (pins 60).

FR-6 (tuning constants and pins, binding table, contract section 3.5).

| Name | Default | Min | Max | Unit | Location |
|---|---|---|---|---|---|
| `BALANCE_SEEDS` | 2000 (seeds 1..2000) | 2000 | 2000 | deals | `dev/oneway-proof.py` |
| `MIRROR_SEEDS` | 200 (seeds 1..200) | 200 | 200 | seeds | `dev/oneway-proof.py` |
| `CACHE_PIN` | 60 | 60 | 60 | version integer | `dev/*-proof.py` roster pins (Story 269 sweep) |
| `PRECACHE_PIN` | 33 | 33 | 33 | entries | `dev/*-proof.py` roster pins (Story 269 sweep) |
| Exit codes | PASS 0 / FAIL 1 / RED 2 / SKIP 3 | exact | exact | exit code | `dev/oneway-proof.py` |

Formulas with units: balance runs `[runs] = (2000 - 1 + 1) [seeds] x 4 [policies] = 8000 [runs]`; mirror equality `[seeds] = 200`; exit codes are unitless integers (0/1/2/3) per FR-1.

FR-7 (edge cases and failure modes, exact, contract section 3.6).

- **E269-1 (red anchor):** anchor run exiting 0, or exiting 2 without naming the missing findings (game file, probe, cache 60, precache 33, card, capture), is FAIL. The anchor is never cut to save time.
- **E269-2 (mirror drift):** any field mismatch on seeds 1..200 or a pinned vector is FAIL 1. Fix the game or the mirror to the contract; never patch a vector (Story 267 FR-9 consistency rule).
- **E269-3 (balance miss):** any Story 267 FR-8 threshold miss is FAIL 1. Re-measure only after a contract-amended deal; silent re-pinning is forbidden.
- **E269-4 (overflow / targets):** horizontal overflow at 375x667 or 320x568, or any street control under 44 px on the short axis, is FAIL 1 (real-browser leg, not a static guess).
- **E269-5 (stale pins):** cache 59 or 19-game pins surviving the sweep in `dev/` are FAIL (grep gate, FR-5). Discovery S4 must be re-run green explicitly.
- **Failure mode:** a leg that cannot run (no browser) is SKIP 3 with the leg named; the wave does not cut on SKIP. A harness that exits 0 without running the browser legs is a blocking defect.
- **Plan B:** if the mirror balance leg is too slow in-wave, run balance in the mirror over seeds 1..2000 offline and keep seeds 1..200 mirror parity plus the three pinned vectors in the harness gate (balance thresholds still bind; only the wall-clock placement moves). Never cut: the red anchor, mirror parity on seeds 1..200 and pins 7/42/1371, the balance thresholds, the roster pin sweep with grep gate, or discovery S4. Kai never edits `website/`; Riven never edits a harness to make the game pass.

## BDD scenarios

**Scenario 1: Red anchor names the missing findings.** Given the anchor tree (no game file), when `dev/oneway-proof.py` runs, then it exits 2 and names the missing findings (game file, probe, cache, precache, card, capture). A red anchor that passes or exits 1/3 is itself a FAIL.

**Scenario 2: Full green run on the shipped tree.** Given the built tree, when `dev/oneway-proof.py` runs, then it exits 0 with PASS on the static, mirror (seeds 1..200, pins 7/42/1371), balance (seeds 1..2000), and real-browser legs at 1280x800, 375x667, and 320x568.

**Scenario 3: Pinned vectors match through the page probe.** Given seeds 7, 42, 1371 through the page probe, when compared to Story 267 FR-9, then every field matches exactly (`badges`, `start`, `target`, `scrambleEdges`, `K`, `attempts`, `expertMoves`, `depth`, `budget`, `score`, `solved`), and both sequences replay to the worked count states flip for flip.

**Scenario 4: Balance leg re-derives the contract numbers.** Given the balance leg over seeds 1..2000, when it completes, then the gates of FR-4 all pass with the measured numbers printed (expert 1.0000 / 339.8 / 340 / 280..400; random 0.0000 / 59.1; naive 0.0580 / 99.8; greedy 0.2015 / 185.0; every depth in [5, 11] and budget in [7, 13]).

**Scenario 5: Real keys and taps win at phone viewports with zero overflow.** Given a real browser at 375x667, when the seed 7 win path is driven with real keys (2, 3, 6, 7, 8, 9, E) and with real taps, then END win shows `Counts matched.` with flips used `7 of 9.`, and horizontal overflow measures zero with every RUN control at least 44 px on its short axis.

**Scenario 6: Lose, undo, reload, and blocked-storage legs hold.** Given the merged tree, when the browser legs run, then the budget-out lose shows the exact END copy of Story 267 FR-6, one Undo restores exactly and a second reads `Nothing to take back.`, reload returns to TITLE, and blocked storage completes a full run with `No best score yet.` and zero page errors.

**Scenario 7: Roster sweep leaves no live old pin, and discovery S4 passes.** Given the merged tree, when the grep gate and `dev/discovery-proof.py` static S4 run, then no live cache-59 pin and no live 19-game pin remains in `dev/` outside the named exemptions, and S4 passes with `oneway.html` after `crease.html` at cache 60 (no stale delta pin).

## Acceptance criteria

- **AC-1.** `dev/oneway-proof.py` exists with the static leg of FR-1 passing on the merged tree: single self-contained game file, zero network calls / zero external URLs, no inline handlers, exactly one CONFIG with 6 keys and matching bounds, canonical mulberry32 present, `flambeee-oneway-best` the only storage key, Story 267 FR-6 copy byte-for-byte with zero em dashes, probe with 12 members, cache 60, precache 33 with position, sitemap 27, hero twenty, card after CREASE, capture exists at IHDR 1280x800.
- **AC-2.** Mirror leg passes bit-exact: page `expert(seed)` equals mirror `expert(seed)` field by field for seeds 1..200; the three pinned vectors exact through the page probe (all fields including every scramble and expert move); `bounds()` contains every CONFIG default; worked intermediate counts reproduced flip for flip.
- **AC-3.** Balance leg passes every FR-4 threshold over seeds 1..2000 with measured numbers printed; expert win rate equals 1.0000; any miss is FAIL exit 1 with tuning constants unmoved (E269-3).
- **AC-4.** Real-browser legs pass by real taps/keys with no probe-only state injection for win/lose paths: full win path, lose path, undo (ok and empty), reload, blocked storage, zero overflow at 1280x800, 375x667, and 320x568, 44 px targets measured, keyboard parity; zero page errors, zero post-load requests.
- **AC-5.** Red anchor (base `dfe84b9` without the game or with the game file removed) exits 2 naming exactly the missing findings (game file, probe, cache 60, precache 33, card, capture); the anchor commit is removed from the merge history and kept as PR evidence.
- **AC-6.** Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3; SKIP only with its bound named; the cut does not proceed on SKIP; a harness exiting 0 without running the browser legs is a blocking defect.
- **AC-7.** Every pin row of FR-5 moved in this story's PR to 20 games, 6 apps, 27 pages, 26 hub cards, sitemap 27, cache 60, precache 33; grep gate output pasted in the PR shows zero live cache-59 pins and zero live 19-game pins with exemptions named in writing; `dev/discovery-proof.py` S4 re-run green on the merged tree.
- **AC-8.** Release-wave pins (`dev/live-channel-proof.py` `HUB_VERSION`, `dev/discovery-proof.py` S7 served heading) untouched in the dev PR. Zero `website/`, zero `docs/`, zero `flambeee-team/` script bytes touched by this story.

## Design acceptance criteria (Rook, observable BDD, contract section 3.7, kept separate)

These are Rook's design acceptance criteria from contract section 3.7, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

```text
Given the anchor tree (no game file), when dev/oneway-proof.py runs,
then it exits 2 and names the missing findings (game file, probe,
cache, precache, card, capture).

Given the built tree, when dev/oneway-proof.py runs, then it exits 0
with PASS on the static, mirror (seeds 1..200, pins 7/42/1371),
balance (seeds 1..2000), and real-browser legs at 1280x800, 375x667,
and 320x568.

Given PLAY at 320x568, when a street is tapped, then its control box
measures at least 44 px on the short axis and the page shows zero
horizontal overflow.
```

## Plan B (binding, contract section 3.6)

If the mirror balance leg is too slow in-wave, run balance in the mirror over seeds 1..2000 offline and keep seeds 1..200 mirror parity plus the three pinned vectors in the harness gate (balance thresholds still bind; only the wall-clock placement moves). Never cut: the red anchor, mirror parity on seeds 1..200 and pins 7/42/1371, the balance thresholds, the roster pin sweep with grep gate, or discovery S4. Kai never edits `website/`; Riven never edits a harness to make the game pass. This story adds no second tuning surface: any threshold change requires a contract amendment by Rook and a re-pin in the same PR. Pass = exit 0 with every Story 267 FR-8 threshold met; anything else is FAIL 1 (or RED 2 / SKIP 3 per FR-1).

## Dependencies and collision notes

- Story 269 (Kai) touches ONLY `dev/oneway-proof.py` (new) and the roster pin constants in the `dev/*.py` files of FR-5. Kai never edits `website/` (all files incl. `sw.js`), `docs/`, or `flambeee-team/` scripts. `website/sw.js` line 21 belongs to Story 268/Riven; Story 269 reads the bump, never writes it.
- Story 269 must be able to verify Stories 267 and 268 in the same or a parallel PR; Kai never edits the game or hub to make a leg pass, Riven never edits a harness to make the game pass.
- Merge order is binding: Riven's Stories 267+268 PR merges before Kai's Story 269 PR (contract section 5.2).
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing.

## Out of scope (explicit)

OUT OF SCOPE: any `website/` byte (game, hub, `sw.js`, sitemap, capture all belong to Riven); any `docs/` byte; any `flambeee-team/` script byte (the release gate stays untracked outside the repo); the release-wave pins (`dev/live-channel-proof.py` `HUB_VERSION`, `dev/discovery-proof.py` S7 served heading to v0.79.0) in the dev PR; editing contract vectors to match a wrong mirror (E269-2); silently moving tuning constants or thresholds on a threshold miss (E269-3); converting a SKIP to PASS on a code assertion; changes to the other 19 games, the 6 apps, FPS, controller, app, native, `src/`, cron, or config work; distribution action; traffic interpretation before 2026-12-31; hardware claims; a second cut.

## Files touched

- New: `dev/oneway-proof.py`.
- Modified: roster pin constants in the `dev/*.py` harnesses of FR-5 (every live 19-game / cache-59 / precache-32 / sitemap-26 / hero-nineteen pin; Kai reports the before/after count per file in the PR body).
- No other file is touched by this story. Zero served bytes beyond reading the tree.

## Proof required in the dev record

PROOF: `dev/oneway-proof.py` exit 0 on the merged tree with every leg PASS and check counts printed (static, mirror seeds 1..200 bit-exact, pins 7/42/1371 exact, balance seeds 1..2000 thresholds of FR-4 with measured numbers, real-browser legs by real taps/keys at 1280x800, 375x667, 320x568, zero page errors, zero post-load requests); red anchor (base `dfe84b9` without the game) exit 2 naming exactly the missing findings, kept as PR evidence and not merged; grep gate output pasted in the PR showing zero live cache-59 pins and zero live 19-game pins with exemptions named and before/after counts per file; `dev/discovery-proof.py` static S4 re-run green on the merged tree with `oneway.html` after `crease.html` at cache 60; no run retried to green (any run-to-run difference is FAIL exit 1, root-caused). Rook design review APPROVED with zero blocking findings; Scout QA GO on the merged artifact.
