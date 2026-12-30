# Story 273: HAUL proof harness and roster pins (Session 103, P0c)

**Status:** Ready for development (Session 103, 2026-12-30).
**Author:** Quinn, Business Analyst (transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 3).
**Priority:** P0c, tooling.
**Assigned to:** Kai (backend and tooling, harness and pins). One Kai PR; Riven peer-reviews. Kai never edits `website/`; Riven never edits a harness to make the game pass.
**Files touched:** `dev/haul-proof.py` (new) and the roster pin sweep across existing `dev/*-proof.py` files (counts only). No `website/`, `docs/`, or `flambeee-team/` file.
**Depends on:** Stories 271 and 272 built (game file, hub card, capture, cache 61, precache 34, sitemap 28, hero twenty-one); `flambeee-team/design-handoff.md` Session 103 sections 1 and 3 (binding); base `2011eb7`. The red anchor commit (base tree without the game) is part of the evidence.

## Summary

A player should never have to take HAUL on trust. This story adds a proof harness that checks the game the way a player meets it: the file obeys the contract, a second independent implementation deals the identical stones, the deals are hard in the right way (an expert always wins, cheap shortcuts almost never do), and a real browser plays full wins and losses at desktop and phone sizes with real taps and keys. On a tree without the game the harness must fail loudly and name what is missing, so a green run can never hide an empty page. The same PR sweeps every harness pin to the new 21-game roster so no stale count survives.

## Scope

- New `dev/haul-proof.py` with four legs: static contract leg, independent Python mirror leg, balance leg, real-browser legs. Exit discipline on every run: PASS 0 / FAIL 1 / RED 2 / SKIP 3. A leg that cannot run is SKIP 3 with the leg named; SKIP is never PASS and the wave does not cut on SKIP.
- Red anchor: a commit at base `2011eb7` without the game (or with the game file removed) must exit 2 naming the missing findings (game file, probe, hub card, capture, hero twenty-one, cache 61, precache 34, sitemap 28). The anchor is never cut to save time; its hash, finding count, and verbatim lines are recorded in the story evidence.
- Mirror parity: the Python mirror implements mulberry32, the deal (caps (7,6,6,4,4,2,2), totals 12 to 19, BFS depth band 5 to 8, dealSeed increment reseed with a fresh stream per candidate), the move rule, and BFS (source ascending, neighbor ascending, comma-joined piles key) bit-exactly. Fields per seed: `piles`, `dealSeed`, `tries`, `optimal`, `budget`, `moves`, `score`, `outcome`. Seeds 1 to 200 must match the page probe 200/200; pinned vectors 7, 42, 1371 must match field for field including worked pile sequences.
- Balance leg: four policies (expert, greedy, naive, seeded random) over balance seeds 1 to 2000 (one run each per policy, 8000 policy runs), thresholds below verbatim. Any miss is FAIL 1, never a silent re-pin; bands move only by a written amendment to contract section 1.11 before code changes.
- Real-browser legs at 1280x800, 375x667, and 320x568 with real taps and keys (no state drivers on the play path): full win paths (seed 7 vector via keys and via taps), budget-out lose, dead-board lose, undo ok and empty, illegal pick, deselect, non-neighbor reselect, reload to TITLE with best persisted, blocked storage (`No best score yet.`, no console error), keyboard parity, double-commit guard (one gesture, one move), zero horizontal overflow in TITLE, RUN, and END at all three viewports, 44 px site targets on the short axis, zero post-load network requests, zero page errors. Capture leg re-opens `website/assets/game-haul.png` and asserts IHDR 1280x800.
- Roster pin sweep: every dev harness pin to 21 games, 6 apps, 28 pages, 27 hub cards, sitemap 28 locs, `CACHE_VERSION` 61, precache 34 (haul after oneway). Grep gate: no live cache-60 pin and no live 20-game pin remains in `dev/` (docs and decision history exempt; red-anchor fixtures excluded only by an explicit path list). Re-run `dev/discovery-proof.py` static S4 explicitly after the cache/precache bump; S4 must pin the haul-after-oneway insertion.
- Browser-cache note (carried from Session 102): if the default Playwright cache is absent, export `PLAYWRIGHT_BROWSERS_PATH` or use the system-chromium fallback; a skipped browser leg is SKIP 3, never a pass.

## Out of scope

- No `website/` edits, no game retuning, no threshold changes in code. If the mirror drifts or balance misses, fix the game or the mirror to the contract; never patch a pinned vector.
- No harness flag invention beyond what Kai needs (contract binds exit codes and leg contents, not flag spelling).
- No docs, decision, or team-file edits in the Kai PR.

## Balance pass thresholds (binding, contract section 1.11)

Prototype measurement (seeds 1 to 200, 800 runs): expert win rate 1.0000, mean 500.0 pts; greedy win rate 0.0000, mean 15.0 pts; naive win rate 0.0000, mean 0.0 pts; seeded random win rate 0.0100, mean 37.6 pts. Binding thresholds over seeds 1 to 2000:

- Expert win rate exactly 1.0000; expert mean score in [490, 500] pts; every accepted deal optimal in [5, 8] moves and total in [12, 19] stones (2000/2000); no deal needs more than 1000 candidates.
- Greedy win rate at most 0.0500 and mean at most 100 pts; naive win rate at most 0.0500 and mean at most 50 pts; seeded random win rate at most 0.1000 and mean at most 100 pts.
- Ordering: expert mean above seeded random, greedy, and naive means; no non-expert mean reaches 150 pts.
- Pinned vectors reproduce field for field; seeds 1 to 200 mirror equality holds 200/200.

Pinned vectors (contract section 1.9): `expert(7)` dealSeed 24, tries 18, piles `[2, 6, 2, 0, 2, 0, 0, 0]`, optimal 5, budget 7, score 500. `expert(42)` dealSeed 121, tries 80, piles `[0, 6, 5, 1, 1, 0, 0, 0]`, optimal 5, budget 7, score 500. `expert(1371)` dealSeed 1405, tries 35, piles `[4, 5, 5, 1, 0, 0, 0, 0]`, optimal 6, budget 8, score 500. Canonical mulberry32 check: `mulberry32(7)` first three draws are `0.011704753153026104`, `0.06195825757458806`, `0.97690763277933`.

## Acceptance criteria summary (functional)

1. Red anchor: on the base tree without the game, the harness exits 2 and names every missing finding; it never exits 0 on an incomplete tree.
2. Static leg: one game file, zero network calls, exactly one storage key literal, CONFIG with 16 numeric keys plus `BEST_KEY` (min at most default at most max asserted), canonical mulberry32 block byte-identical to `stow.html` lines 195-203, frozen road list in order, probe `haul-v1` with every member, exact copy present, no em dash in player copy, 7 head elements.
3. Mirror leg: seeds 1 to 200 match the page on `piles`, `dealSeed`, `tries`, `optimal`, `budget`, `moves`, `score` (200/200); pins 7, 42, 1371 match including worked pile sequences; replayed expert moves reach `piles[7] >= 1` in exactly optimal moves with total falling by exactly 1 after every move and no negative piles.
4. Balance leg: thresholds above verbatim over seeds 1 to 2000; any miss is FAIL 1.
5. Browser legs: full win by taps and by keys, both lose paths, undo, reload, blocked storage, parity, guard, overflow, targets, capture IHDR, zero network after load, zero page errors, at 1280x800, 375x667, and 320x568.
6. Pin sweep: grep gate clean for live cache-60 and 20-game pins in `dev/`; discovery S4 re-run green after the bump; roster reads 21 games, 6 apps, 28 pages, 27 hub cards, sitemap 28, cache 61, precache 34.
7. Plan B placement only: if the balance leg is too slow in-wave, it may run offline over seeds 1 to 2000 while parity seeds 1 to 200 and pins stay in the gate; thresholds still bind and the red anchor, pin sweep, and S4 never drop.

### Functional BDD scenarios

```text
Given the anchor tree (no game file), when haul-proof.py runs, then
it exits 2 and names the missing findings (game file, probe, hub
card, capture, hero, cache, precache, sitemap); it never exits 0.

Given the built tree, when haul-proof.py runs, then it exits 0 with
PASS on the static, mirror (seeds 1 to 200, pins 7, 42, 1371),
balance (seeds 1 to 2000), and real-browser legs at 1280x800,
375x667, and 320x568.

Given PLAY at 320x568, when a site is tapped, then its control
measures at least 44 px on the short axis and the page shows zero
horizontal overflow in TITLE, RUN, and END.

Given the balance leg, when the four policies play seeds 1 to 2000,
then expert wins 2000/2000 with mean in [490, 500] pts, greedy and
naive win rates stay at most 0.0500, seeded random at most 0.1000,
and every deal has optimal in [5, 8] and total in [12, 19].

Given the dev tree after the sweep, when I grep dev/ for live pins,
then no cache-60 or 20-game pin remains outside the explicit
red-anchor fixture path list, and discovery S4 passes on haul after
oneway.

Given a browser leg that cannot run, when the harness runs, then it
exits 3 (SKIP) naming the leg; a SKIP is never counted as PASS.
```

## Rook's design acceptance criteria (separate block, contract section 3.7)

Kept separate from Quinn's functional criteria above (contract section 4.1 rule).

```text
Given the anchor tree (no game file), when dev/haul-proof.py runs,
then it exits 2 and names the missing findings (game file, probe,
hub card, capture, hero, cache, precache, sitemap).

Given the built tree, when dev/haul-proof.py runs, then it exits 0
with PASS on the static, mirror (seeds 1..200, pins 7/42/1371),
balance (seeds 1..2000), and real-browser legs at 1280x800, 375x667,
and 320x568.

Given PLAY at 320x568, when a site is tapped, then its control box
measures at least 44 px on the short axis and the page shows zero
horizontal overflow.
```
