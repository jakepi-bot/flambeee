# Story 229: Proof harness and roster pins (Session 91, P0c)

**Status:** ACTIVE (Session 91, 2026-12-14).
**Author:** Quinn, Business Analyst.
**Priority:** P0c, tooling (ships in the same PR as Stories 227 and 228; a harness with no served bytes).
**Assigned to:** **Kai** (backend, harness plus roster pins).
**Files touched:** `dev/gavel-proof.py`, `dev/trivet-proof.py`, plus the mechanical cache pins in `dev/hub-truth-proof.py`, `dev/tint-proof.py`, `dev/empty-hands-proof.py`. `dev/site-smoke.py`, `dev/touch-parity-proof.py`, and `dev/ergonomics-proof.py` are asserted in the acceptance summary but carry no pin change this session (no hardcoded cache pin in site-smoke; touch and ergonomics pin no cache version).
**Depends on:** Story 227 (the copy, bounds, and expert order the legs assert); Story 228 (the history isolation and tab-hidden disposition the trivet legs assert); `flambeee-team/design-handoff.md` Session 91 (Rook, binding, sections 229.1 through 229.6); `docs/design-decisions/023-session91-patch-scope.md` (all-broke bounds, tab-hidden exclusion).

## Summary

Session 90 proved GAVEL by construction on two paths and left the bounds, order, copy, and TRIVET isolation unasserted. This story adds seven new live legs that prove the Session 91 patch honestly, moves every cache pin from 51 to 52, and re-pins every red anchor to base d0756cb so the new legs bite the shipped defects. Zero served bytes. Exit discipline unchanged everywhere: PASS 0 / FAIL 1 / RED 2 / SKIP 3.

## Defect served, with file:line evidence

Defect 4 (live proof gap) plus the assertions for defects 1-3 and 5. `dev/gavel-proof.py` has no leg that drives a fresh-storage END, a stored-record END, a bid-0 win, an all-broke unsold end, a CONFIG bounds probe read, or an expert order shape check. `dev/trivet-proof.py` has no isolation leg (the `#history` persistence is asserted only by the missing leg) and its `tab-hidden` leg at `:1664-1667` records SKIP, which must stay SKIP with the exclusion written down.

## Honest harness arithmetic (read from the harness sources)

Verified against the harness sources on main d0756cb (not guessed); only the listed pins move:

- Cache pins moving 51 to 52 (every harness that pins the version, complete list): `dev/hub-truth-proof.py` (`CACHE_VERSION_EXPECTED` 51 to 52, line 88; `PRECACHE_EXPECTED` stays 28, line 89), `dev/tint-proof.py` (`EXPECTED_CACHE` 51 to 52, line 122; `EXPECTED_PRECACHE` stays 28, line 123), `dev/empty-hands-proof.py` (`SW_CACHE_EXPECTED` 51 to 52, line 1300; `SW_PRECACHE_EXPECTED` stays 28, line 1301), `dev/gavel-proof.py` (the `CACHE_VERSION != 51` check and its messages, lines 580-584; the gavel red-anchor message `CACHE_VERSION still 50 (want 51)` becomes `CACHE_VERSION still 51 (want 52)` since its base moves), `dev/trivet-proof.py` (the cache 51 check and its messages). Precache expectations stay 28 everywhere. Grep gate after the change: no cache pin 51 remains under `dev/` (grep the pin identifiers, not every `51` in a file). A stale pin is a red.
- Roster counts this session: hub-truth pins 15 games (`GAMES_EXPECTED`, line 76), 6 apps (`APPS_EXPECTED`, line 77), 19 offline slots (`OFFLINE_SLOTS_EXPECTED`, line 84), 18 load slots (line 85), 18 images with src (`ONLINE_IMAGES_WITH_SRC`, line 86), cache 52, precache 28. Site-smoke pins 22 pages (`PAGE_COUNT`, line 32) with precache 28 and no hardcoded cache pin (served versus repo comparison). Touch-parity pins 15 games, 30 probes, 34 checks (`GAME_ORDER` with the gavel row, `TAP_BUDGET` gavel row, `GAME_FILE` gavel row, `leg_gavel` wired into `LEG_FNS`). Ergonomics pins 15 measured pages with `CHROME_PAGES` staying 5 and the fourteen TRUE-44 chrome controls unchanged.
- Share-line and daily-loop totals are unchanged: share-line covers only wordfire, trace, cinder, and afterglow, and daily-loop covers only the daily games, so neither gains a GAVEL row.

## Functional requirements

FR-1 (new live legs in `dev/gavel-proof.py`, exact).

1. Fresh-storage END copy. New browser profile, empty storage, play any seed to END: assert `#end-best` reads exactly `No best bank yet.` and no `0` appears in the best line. Then read TITLE best line on a fresh load: assert empty. This is the defect-1 close.
2. Stored-record END copy. Seed storage with a best (play a run that sets one, or write the key through the page context), finish a run: assert END reads exactly `Best bank: N.` with the exact number. Assert TITLE and END agree (both numeric, same number).
3. Bid-0 win, reached by bounded seed search. Bound: seeds 1..2000. Predicate: lot 1 with lastWin null where all three live rival bids equal 0. First hit at seed 707 (POOR, value 125, repair 114, rivals 0/0/0; verified tonight by real run of the transcribed logic). Live leg: load `?seed=707`, bid exactly 0 on lot 1, assert the player wins, assert the bank moves from 1000 to exactly 1011 (delta exactly value minus repair minus 0, i.e. +11). On a miss (no hit inside 1..2000): SKIP with the bound printed (`bid-0: SKIP, no lot-1 all-zero seed in 1..2000`), item stays open, never PASS by construction.
4. All-broke unsold, reached by bounded seed search. Bounds: seeds 1..200000 under always-pass, plus seeds 1..20000 under the copycat-trap policy (win lot 1 with a big-but-solvent bid, then pass everything). Predicate: all three rival banks at or below 0 with lots remaining, then a live pass produces `unsold` (revealed, no bank changes). Evidence tonight: zero hits in both searches (200000 pass-only, 20000 trap); lowest rival banks ever seen are Cora 360, Bram 37, Mim 260, so the state is unreachable in practice. On a miss: SKIP with both bounds printed, item stays open in the notes. Converting either path to a pass on a code assertion is forbidden.
5. CONFIG bounds through the probe. Read CONFIG, CONFIG_MIN, CONFIG_MAX live from `window.__gavel`; assert the full invariant list from Story 227 FR-4 (every one of the 31 numeric keys in all three, min <= default <= max, no extra keys, LO below HI, EV rank, equal rival banks). Source-text checks alone do not satisfy this leg.
6. Expert order plus restated vectors. Assert the order shape live (desired equals floor(0.72 * ev - 0.50 * repair); placed equals clamp(desired, 0, bank); pass if and only if placed below 1 or ev minus placed minus repair below 12) and assert the restated vectors exactly: expert(7) 1127 with 2 won over 10, expert(42) 1105 with 2 won over 10, expert(1371) 1411 over 10 with Mim at minus 1.
7. TRIVET history isolation (in `dev/trivet-proof.py`). Play a full run to END (assert 5 rows plus verdict), start a second run, assert `#history` holds 0 rows at READY; play the second run to END, assert exactly 5 rows, every row from the second run, zero rows from the first. Keep every amendment-2 persistence leg byte-identical.

FR-2 (tab-hidden leg, exact, in `dev/trivet-proof.py`). Keeps the current implementation: prove `document.hidden` true first, else SKIP with the attempts named. SKIP stays SKIP, never PASS. No scoring, timing, or copy change in trivet.html.

FR-3 (red anchors re-pinned to base d0756cb, exact). Every red anchor moves to d0756cb (the v0.73.0 release commit) so the new legs prove they bite the shipped defects. Each must exit 2 naming its pre-fix findings:

- `dev/gavel-proof.py` (RED_BASE 03b78d2 to d0756cb): exit 2 naming the no-record END copy (`Best bank: 0.`), the missing CONFIG_MIN/CONFIG_MAX and probe bounds, the unasserted expert order, and the missing live legs (fresh-storage copy, stored-record copy, bid-0 win, all-broke unsold, bounds; history isolation is trivet-side).
- `dev/trivet-proof.py` (RED_BASE fe4c6f4 to d0756cb): exit 2 naming the cross-run `#history` persistence (old code rebuilds the list only on END) and the missing isolation leg; tab-hidden still SKIP, named as exclusion.
- `dev/hub-truth-proof.py` (RED_ANCHOR_BASE 3f18607 to d0756cb): exit 2 naming cache 51 (want 52).
- `dev/tint-proof.py` (RED_ANCHOR 92f8c2f to d0756cb): exit 2 naming cache 51 (want 52).
- `dev/empty-hands-proof.py` (RED_BASE_SHA f0fec35 to d0756cb): exit 2 naming cache 51 (want 52).

FR-4 (Plan B, exact). Any new leg that cannot drive a live path ships as SKIP with its bound printed (bid-0, all-broke) or stays FAIL on a true regression. A leg is never converted to a pass on a code assertion, and a red anchor is never left on an old base to fake a green. If the suite cannot go green honestly, the release does not cut (decision 018 standing rule).

## Acceptance criteria (BDD)

1. Given merged main, when `dev/gavel-proof.py` runs, then it exits 0 with every existing leg still passing plus the seven new legs (fresh copy, stored copy, bid-0 win at seed 707 to bank 1011, all-broke SKIP with bounds, bounds, order plus vectors, and the trivet isolation leg in its own file), and the red anchor exits 2 with exactly the named findings.
2. Given merged main, when `dev/trivet-proof.py` runs, then it exits 0 with the isolation leg passing, every persistence leg unchanged, and tab-hidden reporting SKIP with the exclusion text.
3. Given merged main, when the cache pins are grepped, then no pin 51 remains under `dev/` and every harness expects 52 with precache 28.
4. Given each harness run with its red-anchor flag against d0756cb, when it finishes, then it exits 2 naming exactly the findings listed in FR-3.
5. Given merged main, when `dev/hub-truth-proof.py` runs, then it exits 0 at cache 52, precache 28, 15 games, 6 apps.
6. Given merged main, when `dev/site-smoke.py --local` runs, then it exits 0 on all pages with cache 52/52 and precache 28/28.
7. Given merged main, when `dev/touch-parity-proof.py`, `dev/ergonomics-proof.py`, `dev/empty-hands-proof.py`, and `dev/tint-proof.py` run, then each exits 0 on the new pin.

## Edge cases

1. Bid-0 seed 707 is a live play, not a mirror assertion: the harness loads the page at `?seed=707`, bids 0 on lot 1, and reads the resulting bank. If the page ever derives lots differently, the leg fails loudly instead of passing on a stale number.
2. All-broke search bounds are printed on SKIP so a future session can extend the search without guessing what was already covered.
3. A future edit that reorders the expert test fails the order-shape leg loudly; a stale vector fails the vector leg loudly. Neither drifts silently.

## Out of scope

OUT OF SCOPE: zero served bytes (no website, index, hub, card, or sw change by this story); no GAME_ORDER, modal, DAILY_ORDER, or Play-today change; no share-line or daily-loop rows; no seventh app; no FPS work; no refactor outside the legs and pins named here; no re-based anchors beyond the five listed in FR-3; no deploy, tag, blog, post, or release chain by this story. Rook's Plan B cut order applies to the game, not the harness: if the wave runs short, the copycat anchor leg is already out of scope and no new live leg is dropped to fake a green.

## Files

- `dev/gavel-proof.py`: six new live legs (fresh copy, stored copy, bid-0, all-broke, bounds, order plus vectors), cache pin 51 to 52, RED_BASE to d0756cb.
- `dev/trivet-proof.py`: isolation leg, tab-hidden disposition leg, cache pin 51 to 52, RED_BASE to d0756cb.
- `dev/hub-truth-proof.py`: `CACHE_VERSION_EXPECTED` 51 to 52, RED_ANCHOR_BASE to d0756cb.
- `dev/tint-proof.py`: `EXPECTED_CACHE` 51 to 52, RED_ANCHOR to d0756cb.
- `dev/empty-hands-proof.py`: `SW_CACHE_EXPECTED` 51 to 52, RED_BASE_SHA to d0756cb.

## Proof required in the dev record

PROOF: `dev/gavel-proof.py` exits 0 on merged main with the seven new legs green-or-honest-SKIP and exits 2 with exactly the named findings against d0756cb; `dev/trivet-proof.py` exits 0 with isolation PASS and tab-hidden SKIP and exits 2 with exactly the named findings against d0756cb; hub-truth, site-smoke, touch-parity, ergonomics, tint, and empty-hands all exit 0 on the new pin; the `51` pin grep gate is clean; `git diff --stat` for the wave touches only `gavel.html`, `trivet.html`, `sw.js`, the three harness files plus the two mechanical pin files, and the named docs.
