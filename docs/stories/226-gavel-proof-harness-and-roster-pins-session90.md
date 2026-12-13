# Story 226: GAVEL proof harness and roster pins (Session 90, P0c)

**Status:** Ready for development (Session 90, 2026-12-13).
**Author:** Quinn, Business Analyst.
**Priority:** P0c, tooling (ships in the same PR: a harness with no served bytes).
**Assigned to:** **Kai** (backend, harness plus roster pins).
**Files touched:** `dev/gavel-proof.py` (new) plus the mechanical roster pins in `dev/hub-truth-proof.py`, `dev/site-smoke.py`, `dev/touch-parity-proof.py`, `dev/ergonomics-proof.py`, `dev/trivet-proof.py`, `dev/tint-proof.py`, `dev/empty-hands-proof.py`.
**Depends on:** Story 224 (the game the harness proves); Story 225 (the card and cache the roster pins assert); `flambeee-team/design-handoff.md` Session 90 (Rook, binding, sections 3 through 10: formulas, tuning table, seeds, probe shape, balance rationale).

## Context

A harness written after the mechanism agrees with itself instead of proving anything (Session 89 decision 021: harness agreement is not proof of the mechanism). So this story is written first and built first: the static, instrument, and browser legs are specified here before the game mechanism lands, and the red anchor against base 03b78d2 must bite (exit 2 naming exactly what is missing). The roster pins are mechanical: every harness that counts games, pages, or cache versions moves by exactly the GAVEL delta, and the arithmetic below is honest because it was read from the harness sources, not guessed. Share-line and daily-loop totals are untouched: share-line covers only wordfire, trace, cinder, and afterglow, and daily-loop covers only the daily games, so neither gains a GAVEL row.

## Honest roster arithmetic (read from the harness sources)

- Touch-parity (`dev/touch-parity-proof.py`): today 14 games in GAME_ORDER, TAP_BUDGET, GAME_FILE, and LEG_FNS, times 2 phone viewports equals 28 touch probes, plus 3 keyboard assertions plus 1 frozen-span check equals 32 checks (header lines 42 to 43). GAVEL adds one GAME_ORDER row, one TAP_BUDGET row (Kai names the budget inside the existing table 189.2 range 3 to 12; current tap sum over 14 games is 77), one GAME_FILE row, and one `leg_gavel` wired into LEG_FNS. Result: 15 games, 30 probes, 34 checks. Green is 34/34.
- Hub-truth (`dev/hub-truth-proof.py`): GAMES_EXPECTED 14 to 15, APPS_EXPECTED stays 6. OFFLINE_SLOTS_EXPECTED 18 to 19 (15 cards plus banner, modal, and 2 brand marks), OFFLINE_LOAD_SLOTS 17 to 18 (minus the modal, whose src is set on open), ONLINE_IMAGES_WITH_SRC 17 to 18. CACHE_VERSION_EXPECTED 50 to 51, PRECACHE_EXPECTED 27 to 28. BASE_GAMES gains the GAVEL row (name, description, Play href from Story 225 FR-1) immediately after the TRIVET row. RED_ANCHOR_BASE stays 3f18607; that anchor is the hub harness's own and is not re-based.
- Site-smoke (`dev/site-smoke.py`): PAGE_COUNT 21 to 22. GAME_PAGES gains `games/gavel.html` after `games/trivet.html`. GAME_ANCHORS gains the gavel row (Kai mirrors the trivet row shape). PRECACHE_EXPECTED 27 to 28. MOBILE_SAMPLE stays hub plus the same 3 fixed games (4 mobile pages). The `PAGES %d/21` print strings move to 22. Cache version is compared served versus repo (no hardcoded pin), so only the precache count pins.
- Ergonomics (`dev/ergonomics-proof.py`): GAME_FILE, GAME_ORDER, and TAP_BUDGET each gain gavel (14 to 15 entries), adding one new measured gavel page leg. CHROME_PAGES stays 5 (2048, empty-hands, minesweeper, simon, wordfire). The fourteen TRUE-44 chrome controls list is unchanged, as are SHORT_AXIS_FLOOR 44.0 and the viewport floors.
- Cache pins moving 50 to 51 (every harness that pins the version, complete list): `dev/trivet-proof.py` static leg (CACHE_VERSION 50 to 51, precache 27 to 28, HERO_LINE fourteen to fifteen; the card-after-TINT order check is unchanged and must stay green), `dev/tint-proof.py` (EXPECTED_CACHE 50 to 51, EXPECTED_PRECACHE 27 to 28), `dev/empty-hands-proof.py` (SW_CACHE_EXPECTED 50 to 51, SW_PRECACHE_EXPECTED 27 to 28), plus hub-truth and site-smoke above. Grep gate after the wave: no `= 50` cache pin and no `!= 50` cache assertion remains under `dev/`; no `27` precache expectation remains where 28 belongs.
- Share-line and daily-loop: totals unchanged, zero GAVEL rows.

## Functional requirements

FR-1 (new file, exact). New file `dev/gavel-proof.py` only. Zero website bytes. Team venv re-exec, RUN_BUDGET_S 300 s, exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3, Playwright-missing prints the contract line, runs zero probes, exits 3 (trivet-proof header convention).

FR-2 (static legs, exact). File exists; single self-contained `gavel.html`; exact CONFIG block (every name, default, min, and max from Story 224 FR-5, including BEST_KEY `flambeee-gavel-best` as a fixed string); banned-token scan for storage beyond the one key (`localStorage`, `sessionStorage`, `indexeddb`, `cookie`) and network (`fetch(`, `xmlhttprequest`, `sendbeacon`, `websocket`, `http://`, `https://`); formula snippets for rival bids, payoff, and EV; ordering invariants (every LO below its HI, EV ranks POOR below FAIR below GOOD below MINT, rival banks equal at run start); hub card pins (CARD_NAME, CARD_DESC, CARD_ALT, `games/gavel.html` after `games/trivet.html`); hero fifteen; cache 51 on exactly one line; precache 28 with `./games/gavel.html` immediately after `./games/trivet.html`.

FR-3 (instrument legs, exact). A pure mirror of the contract formulas (lot derivation, rival bids with the copycat anchor, award and payoff, insolvency) proves: per-lot values over pinned seeds match the in-page expert; `expert(7)` closes exactly 1127 with 2 lots won over 10 lots; `expert(42)` closes exactly 1105 with 2 lots won over 10 lots; `expert(1371)` closes exactly 1411 with rival Mim at minus 1 (natural broke pin); the skill-gradient simulation over seeds 1 to 2000 reproduces the contract separation (expert mean closing at least 1100, expert profit rate at least 0.90, expert-versus-random separation at least 500, expert short-run rate exactly 0). No wall time, no DOM, no storage in the mirror.

FR-4 (browser legs, exact, real Chromium). At 1280x800, 375x667, and 320x568: a full ten-lot run to the exact contracted closing bank for a pinned seed; a PASS path that never moves the bank while still revealing the value and counting the lot played; an overpay lot that drops the bank by exactly bid plus repair minus value; an insolvency path that ends at END with the insolvent flag and unplayed lots unplayed; stepper clamping at 0 and at the bank (bank 40 plus +100 reads 40); Space and Enter each firing BID identically to tap; zero horizontal overflow in every state at both phone viewports; every chrome control at least 44 px on the short axis; exact end-of-run copy fields (closing bank, lots won, lots played, complete or insolvent flag, best bank, Again); Again starting a fresh run. Touch legs use real touchscreen taps or CDP touch sequences in has_touch plus is_mobile contexts; page.mouse as touch is forbidden.

FR-5 (red anchor, exact). Against base 03b78d2 (the Session 89 release commit, pre-GAVEL), the harness exits 2 and names exactly four findings: the missing game file (`website/games/gavel.html` absent), the missing hub card (no GAVEL registry row after TRIVET), the missing cache bump (CACHE_VERSION still 50), and the missing precache entry (27 entries, no `./games/gavel.html`). Fewer or different findings is itself a FAIL.

FR-6 (roster pins, exact). The arithmetic in the Context section is implemented exactly: no silent drift, no extra rows, no re-based anchors (hub-truth RED_ANCHOR_BASE stays 3f18607; the gavel red anchor is the new harness's own against 03b78d2).

## Acceptance criteria (BDD)

1. Given the merged tree, when `dev/gavel-proof.py` runs unflagged, then static, instrument, and browser legs all pass and it exits 0.
2. Given base 03b78d2, when `dev/gavel-proof.py --red-anchor 03b78d2` runs, then it exits 2 naming the missing game, the missing card, the missing cache bump, and the missing precache entry, and nothing else.
3. Given the merged tree, when `dev/hub-truth-proof.py` runs, then it exits 0 with 15 games, 6 apps, cache 51, precache 28, and 19 offline slots.
4. Given the merged tree, when `dev/site-smoke.py --local` runs, then it exits 0 with 22/22 pages, cache 51/51, precache 28/28.
5. Given the merged tree, when `dev/touch-parity-proof.py` runs, then 15 games, 30 probes, and 34/34 checks pass green.
6. Given the merged tree, when `dev/ergonomics-proof.py` runs, then the gavel page is measured with 0 failed and CHROME_PAGES still counts 5.
7. Given the merged tree, when `dev/share-line-proof.py` and `dev/daily-loop-proof.py` run, then their totals are unchanged from Session 89.
8. Given `dev/`, when it is grepped for cache pins, then no `= 50` or `!= 50` cache assertion and no stale `27` precache expectation remains.
9. Given the wave diff, when `git diff --stat` is read, then only `gavel.html`, `index.html`, `sw.js`, the new asset, the harness files, and the named docs changed, with zero existing game bytes.

## Out of scope

OUT OF SCOPE: no game logic (Story 224 owns it); no hub copy or asset beyond asserting it (Story 225 owns it); no GAME_ORDER, modal, DAILY_ORDER, or Play-today change; no seventh app; no share-line or daily-loop rows; no FPS work; no second quality item; no re-based red anchors in existing harnesses; no deploy, tag, blog, post, or release chain by this story. Rook's Plan B cut order applies to the game, not the harness: if the wave runs short, drop the copycat anchor leg first (Mim degrades to a fixed-fraction rival), never the core BID, PASS, reveal, insolvency, or probe legs.

## Files

- `dev/gavel-proof.py` (new): static, instrument, and browser legs plus the 03b78d2 red anchor (FR-1 through FR-5).
- `dev/hub-truth-proof.py`: 15 games, cache 51, precache 28, 19/18/18 slot counts, GAVEL registry row.
- `dev/site-smoke.py`: 22 pages, gavel GAME_PAGES plus GAME_ANCHORS rows, precache 28.
- `dev/touch-parity-proof.py`: gavel TAP_BUDGET, GAME_FILE, GAME_ORDER, `leg_gavel`, LEG_FNS rows (15/30/34).
- `dev/ergonomics-proof.py`: gavel GAME_FILE, GAME_ORDER, TAP_BUDGET rows plus one measured page.
- `dev/trivet-proof.py`: static leg to cache 51, precache 28, hero fifteen (card-after-TINT unchanged).
- `dev/tint-proof.py`, `dev/empty-hands-proof.py`: cache 50 to 51, precache 27 to 28.

## Proof required in the dev record

PROOF: `dev/gavel-proof.py` exits 0 on merged main and exits 2 with the four named findings against 03b78d2; `dev/hub-truth-proof.py`, `dev/site-smoke.py --local`, `dev/touch-parity-proof.py`, and `dev/ergonomics-proof.py` all exit 0 with the totals in the Context section; share-line and daily-loop totals are unchanged; the `= 50` grep gate is clean; `git diff --stat` for the wave touches only the files listed above plus Stories 224 and 225 and the game, hub, and sw bytes.
