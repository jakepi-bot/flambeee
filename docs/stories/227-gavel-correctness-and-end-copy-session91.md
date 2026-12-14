# Story 227: GAVEL correctness and END copy (Session 91, P0)

**Status:** ACTIVE (Session 91, 2026-12-14).
**Author:** Quinn, Business Analyst.
**Priority:** P0, user-visible (ships in the single patch PR with Story 228; Story 229 rides the same PR with no served bytes).
**Assigned to:** **Riven** (website, `website/games/gavel.html`, `website/sw.js`).
**Files touched:** `website/games/gavel.html` (END copy, CONFIG_MIN/CONFIG_MAX, probe bounds access; no expert logic change), `website/sw.js` (cache bump only).
**Depends on:** `flambeee-team/design-handoff.md` Session 91 (Rook, binding, sections 227.1 through 227.4); `docs/design-decisions/023-session91-patch-scope.md` (expert-order ruling, tab-hidden exclusion).

## Summary

GAVEL shipped in v0.73.0 with three correctness defects on the game file: the END screen prints `Best bank: 0.` when no record exists, the CONFIG tuning table has defaults only with no machine-checkable bounds, and the expert helper's clamp-before-margin order contradicts its written contract. This story fixes the copy, adds the bounds, and records the order ruling. No new game, no new element, no layout change, no storage key change.

## Defects served, with file:line evidence

1. END no-record copy (player-visible). `website/games/gavel.html:613` reads `endBestEl.textContent = 'Best bank: ' + loadBest() + '.';` and `:418-427` `loadBest()` returns `memBest` (0) when the key is absent or unreadable. TITLE already handles this correctly at `:481` (`b > 0 ? ... : ''`), so END is inconsistent with TITLE.
2. Missing CONFIG_MIN/MAX (probe-visible). `website/games/gavel.html:180-215`: CONFIG holds 32 keys (`LOTS` through `BEST_KEY`), no bounds object anywhere in the file.
3. Expert order vs contract (probe-visible). `website/games/gavel.html:346-347`: `bid = clamp(..., 0, bank)` then `pass = (bid < 1) || ((L.ev - bid - L.repair) < CONFIG.EXP_MARGIN)`. The margin test runs on the clamped bid. The Session 90 contract listed the test first. Resolution: the contract is amended to the shipped clamp-first order (decision 023); no code change to `expertPure`.

## Functional requirements

FR-1 (END copy, exact). Replace the END best line with the single shared predicate `loadBest() > 0`:
- No record exists: `No best bank yet.`
- Record exists with value N: `Best bank: N.` (byte-identical to the current stored-record line; no change on this path)

The `#end-best` element stays in the DOM and always carries text. No numeric best is ever displayed when no record exists. The strings `Best bank: 0.` and any bare `0` in the best line are gone on the no-record path.

FR-2 (TITLE agreement, exact). TITLE keeps its current behavior byte-identical (`best-line` empty when no record exists, `Best bank so far: N.` when one exists). TITLE and END agree in the binding sense: neither displays a number when no record exists. All three readouts (TITLE, HUD, END) use the single shared predicate, so they can never disagree again.

FR-3 (HUD, exact). No change. The HUD best indicator reads `Best -` with no record stored (the `b > 0 ? b : '-'` branch), which is already correct.

FR-4 (CONFIG_MIN/CONFIG_MAX, exact). Two new objects in the CONFIG block at the top of the script (same convention as today). BEST_KEY is a string and is excluded: MIN/MAX cover numeric keys only. Full 31-row numeric table (defaults are the shipped v0.73.0 values, byte-identical; bounds are the Session 90 contract ranges, adopted unchanged):

| Name | Default | Min | Max |
|---|---|---|---|
| LOTS | 10 | 8 | 12 |
| BANK_START | 1000 | 500 | 2000 |
| RIVAL_BANK | 450 | 300 | 700 |
| POOR_LO | 40 | 0 | 200 |
| POOR_HI | 140 | 50 | 400 |
| FAIR_LO | 120 | 0 | 400 |
| FAIR_HI | 260 | 100 | 600 |
| GOOD_LO | 220 | 100 | 600 |
| GOOD_HI | 420 | 200 | 800 |
| MINT_LO | 350 | 200 | 800 |
| MINT_HI | 600 | 300 | 999 |
| POOR_REP_LO | 60 | 0 | 200 |
| POOR_REP_HI | 120 | 20 | 300 |
| FAIR_REP_LO | 30 | 0 | 150 |
| FAIR_REP_HI | 70 | 10 | 200 |
| GOOD_REP_LO | 10 | 0 | 100 |
| GOOD_REP_HI | 40 | 0 | 150 |
| MINT_REP_LO | 0 | 0 | 60 |
| MINT_REP_HI | 20 | 0 | 100 |
| F_CORA | 0.55 | 0.30 | 0.80 |
| F_BRAM | 0.65 | 0.40 | 0.90 |
| F_MIM | 0.58 | 0.30 | 0.80 |
| MIM_BUMP | 10 | 0 | 30 |
| MIM_CAP_F | 0.85 | 0.60 | 1.00 |
| JIT_C | 10 | 0 | 20 |
| JIT_B | 45 | 0 | 60 |
| EXP_F | 0.72 | 0.50 | 0.90 |
| EXP_MARGIN | 12 | 0 | 40 |
| STEP | 5 | 1 | 25 |
| PRESET_A | 25 | 5 | 100 |
| PRESET_B | 100 | 25 | 500 |

Probe access through `window.__gavel` (extend `config()` output or add a `bounds()` method; either satisfies the contract as long as the harness can read all three objects live from the page). Key count settled: 31 numeric CONFIG keys plus BEST_KEY.

FR-5 (expert order, exact). No code change. The shipped clamp-first order is binding from v0.73.1:

```
desired = floor(EXP_F * ev - 0.50 * repair)
bid = clamp(desired, 0, bank)
pass = (bid < 1) || ((ev - bid - repair) < EXP_MARGIN)
```

The Session 90 contract listing (margin test first) is superseded. Restated pinned vectors, unchanged from Session 90 (zero divergent seeds in 1..2000): expert(7) closes at exactly 1127 with 2 lots won over 10 lots; expert(42) closes at exactly 1105 with 2 lots won over 10 lots; expert(1371) closes at exactly 1411 over 10 lots with rival Mim at minus 1.

FR-6 (cache, exact). `CACHE_VERSION` 51 to 52 on exactly one line in `website/sw.js`. `PRECACHE_URLS` unchanged at 28 entries, order unchanged, gavel entry still immediately after trivet. Line count 724 plus the contracted delta only.

## Acceptance criteria (BDD)

1. Given a fresh browser profile with empty storage, when the player finishes any run, then END shows exactly `No best bank yet.` and no `0` appears in the best line.
2. Given a profile that already holds a best of 1127, when the player finishes any run, then END shows exactly `Best bank: 1127.`
3. Given a fresh profile, when the player sits on TITLE, then the best line is empty, and when the same profile finishes a run, then END shows the no-record sentence: no number in either place.
4. Given any run in progress, when the player looks at the HUD with no record stored, then it reads `Best -`, unchanged from v0.73.0.
5. Given a run that ends insolvent with no prior record, when END renders, then the best line reads `No best bank yet.`, never a zero or negative bank.
6. Given the shipped page, when the console reads the probe bounds objects, then all 31 numeric keys are present in CONFIG, CONFIG_MIN and CONFIG_MAX with min <= default <= max, BEST_KEY is excluded, and there are no extra keys.
7. Given any future tuning edit, when a default leaves its bounds or a key goes missing, then the harness fails loudly naming the key (no silent drift).
8. Given seed 7 played by the expert policy, when the run completes, then the closing bank is exactly 1127 with 2 lots won over 10 lots (same for seed 42 at 1105, seed 1371 at 1411 with Mim at minus 1).
9. Given any seed from 1 to 2000, when the expert policy plays it, then the closing bank equals the clamp-first simulation (no contract-first divergence).
10. Given the shipped worker, when read, then CACHE_VERSION is 52 on exactly one line and PRECACHE_URLS holds 28 entries.

## Edge cases

1. Blocked storage with no session best: `loadBest()` returns memBest (0), END shows `No best bank yet.` The game plays on silently, same as today.
2. Blocked storage with a session best (memBest above 0 from an earlier run this session): END shows `Best bank: N.` with the in-memory N. Correct, because a session best does exist.
3. Insolvent run with no prior record: the losing bank is not saved (saveBestIfBeats only saves above memBest, and a bank at or below 0 never beats 0), so END shows `No best bank yet.` A zero or negative bank is never displayed as a best.
4. Corrupt stored value: sanitizeBest maps it to 0, END shows `No best bank yet.` Same as TITLE today.
5. Stored zero edge: a stored `0` can never exist (nothing ever saves 0), so `loadBest() > 0` false always means no record. No separate stored-zero path is needed.
6. Float bounds keys compare with 1e-9 tolerance; int keys compare exact. A default outside its bounds is a harness red (FAIL), not a clamp.

## Out of scope

OUT OF SCOPE: no expert logic change (the order ruling amends the contract, not the code); no TITLE, HUD, scoring, payoff, or timing change; no new element, no layout change, no storage key change; no GAME_ORDER, DAILY_ORDER, modal, or Play-today change; no hero or What's New change; no second defect beyond the three named here (TRIVET history and tab-hidden belong to Story 228; the live legs belong to Story 229); no deploy, tag, blog, post, or release chain by this story. Rook's Plan B cut order applies to the expert vectors, not the copy: if the bounds work cannot land cleanly, the bounds ride separately and defect 2 stays open; the copy fix never waits on the harness.

## Files

- `website/games/gavel.html`: END best line via the shared predicate (FR-1, FR-2), CONFIG_MIN/CONFIG_MAX plus probe bounds access (FR-4), no expert logic change (FR-5).
- `website/sw.js`: `CACHE_VERSION` 51 to 52 on one line, precache byte-identical at 28 (FR-6).

## Proof required in the dev record

PROOF: `dev/gavel-proof.py` fresh-storage leg asserts `#end-best` reads exactly `No best bank yet.` on an empty profile; stored-record leg asserts exactly `Best bank: N.`; bounds leg reads all three objects live from `window.__gavel` and asserts the full invariant list; order-plus-vectors leg asserts the clamp-first shape and the three restated vectors; cache legs read 52 on one line and 28 precache entries.
