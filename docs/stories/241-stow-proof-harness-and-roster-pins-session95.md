# Story 241: STOW proof harness and roster pins (Session 95, P0c)

**Status:** Ready for development (Session 95, 2026-12-18).
**Author:** Quinn, Business Analyst.
**Priority:** P0c, tooling (zero served bytes).
**Assigned to:** **Kai** (backend, harness plus roster pins; Riven peer-verifies the game side).
**Files touched:** `dev/stow-proof.py` (new) plus the mechanical roster pins in `dev/hub-truth-proof.py`, `dev/discovery-proof.py`, `dev/touch-parity-proof.py`, `dev/ergonomics-proof.py`, `dev/live-channel-proof.py`, `dev/empty-hands-proof.py`, `dev/gavel-proof.py`, `dev/trivet-proof.py`, `dev/tint-proof.py`. `dev/site-smoke.py` is verify-only (already dynamic).
**Depends on:** Story 239 (the game the harness proves); Story 240 (the card, capture, and cache the roster pins assert); `flambeee-team/design-handoff.md` Session 95 (Rook, binding, sections 1 and 3).

## Summary

A harness written after the mechanism agrees with itself proves nothing (decision 021). This story specifies the proof before the build: `dev/stow-proof.py` with legs A (static contract), B (independent Python mirror), C (pure-vector through the page probe), and D (real-browser play), a red anchor against base `5f4509f` that must exit 2 naming the seven pre-fix findings, the mechanical roster pin sweep (15 to 16 games, cache 53 to 54, precache 28 to 29, sitemap 22 to 23), and the binding grep gate that no live CACHE_VERSION pin to 53 survives under `dev/`. Zero served bytes.

## Scope / functional requirements

FR-1 (new file and discipline, exact, contract section 3.1). New `dev/stow-proof.py` only, zero served bytes. Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3. SKIP only for a named environment lack (no Playwright/browser), printed with its reason; FAIL dominates SKIP. Port discipline per the standing harnesses: preflight bind, spawned-child cleanup only, no `fuser -k`, no `pkill`.

FR-2 (Leg A, static contract, exact). `website/games/stow.html` exists; exactly one CONFIG block with the 15 numeric keys of contract section 1.7 equal to the defaults plus `BEST_KEY` `'flambeee-stow-best'`; CONFIG_MIN and CONFIG_MAX cover exactly the 15 numeric keys with min <= default <= max for every key; the dealt-bag order in code matches contract section 1.4; mulberry32 present in canonical form; forbidden-token scan (no external URL outside the stripped head meta block, no `fetch`, no `XMLHttpRequest`, no `WebSocket`, no `localStorage` key other than via `CONFIG.BEST_KEY`); probe members present (version/config/bounds/state/board/piece/score/placed/clears/best/expert); hub truth pins: 16 cards, hero Sixteen, STOW card after GAVEL with pinned copy and alt, `game-stow.png` present with IHDR 1280x800, CACHE_VERSION 54, precache 29 with stow after gavel, sitemap 23 locs.

FR-3 (Leg B, independent mirror, exact). A from-scratch Python transcription (mulberry32 with 32-bit masking, deal, rotations, placements, row clear, expert tuple) sharing no code with the page. It must reproduce: the three pinned deals (contract section 1.4), the three pinned expert vectors with full move lists (contract section 1.5), and the contract section 1.8 simulation thresholds over seeds 1..2000 for all three policies (expert, first-fit, random with `mulberry32(seed xor 0x9E3779B9)`). A one-cell drift in a shape table or a tie-break flip must turn this leg red (mutation control: run one deliberate drift in a scratch copy and assert FAIL; the drifted copy never ships).

FR-4 (Leg C, pure-vector, exact). Through the page probe in a real browser: `__stow.expert(7)`, `expert(42)`, `expert(1371)` equal the pinned vectors exactly (score, placed, clears, full, pieces, and every move record); `expert(s)` equals the mirror for seeds 1..200 (score/placed/clears at minimum, full moves for the three pins); `bounds()` min <= config <= max key-by-key; deals for seeds 7/42/1371 equal contract section 1.4.

FR-5 (Leg D, real-browser play, exact). At 1280x800 and 375x667, plus 320x568 overflow: TITLE renders with pinned copy; START by tap and by Space; expert replay for `?seed=1371` driven by real taps on anchor cells ends `All stowed.` Score 1570; expert replay for `?seed=7` ends `No room.` Score 820; one illegal tap leaves board/score/placed unchanged with `No fit there.`; ROTATE cycles 4 orientations on a T piece and is a no-op on O; arrow-key anchor move plus Space placement commits exactly once under held-key repeat; AGAIN re-deals the identical sequence; fresh-storage END shows `No best score yet.`; stored-record END shows `Best score: N.`; corrupt storage seeds (negative, fractional, string garbage, huge) sanitize to 0; blocked storage keeps an in-memory best with zero page errors; zero requests after load; zero console/page errors; START/ROTATE/AGAIN measure >= 44 px short axis at 375x667 and 320x568; horizontal overflow 0 px in TITLE/RUN/END at all three viewports.

FR-6 (red anchor, exact). `--red-anchor` against base `5f4509f` exits 2, naming the pre-fix findings: game file absent, hub card absent, capture absent, hero Fifteen, CACHE_VERSION 53, precache 28, sitemap 22 locs. Found on the base tree, gone on the merged tree. Red is never a status on the live tree (decision 018 stands). Fewer or different findings is itself a FAIL.

FR-7 (roster pin sweep, exact and mechanical, contract section 3.2):

| File | Change |
|---|---|
| `dev/hub-truth-proof.py` | CACHE_VERSION_EXPECTED 53 to 54; games 15 to 16; hero pin Fifteen to Sixteen; precache 28 to 29; card count and offline-slot count +1 by its own counting |
| `dev/discovery-proof.py` | EXPECTED_CACHE 53 to 54; URL_COUNT 22 to 23; canonical list gains the stow URL after gavel; VideoGame count 15 to 16 |
| `dev/touch-parity-proof.py` | Games 15 to 16; add STOW leg at 375x667 and 320x568 (core verb: tap a square to set the piece down; assert placed +1 per tap; ROTATE tap advances orientation); desktop keyboard regression leg unchanged in shape |
| `dev/ergonomics-proof.py` | Measured pages 15 to 16; STOW START/ROTATE/AGAIN TRUE-44 at both phones; overflow pages +1 |
| `dev/site-smoke.py` | Dynamic already; verify only (expect 23 pages, cache 54, precache 29) |
| `dev/live-channel-proof.py` | EXPECTED_CACHE 53 to 54 including its self-check guard (`!= 53` becomes `!= 54`); live labels updated |
| `dev/empty-hands-proof.py` | SW_CACHE_EXPECTED 53 to 54 and its want-string (line ~1331) |
| `dev/gavel-proof.py` | Cache pins 53 to 54 (`!= 53` checks, docstring, hero/cache label) |
| `dev/trivet-proof.py` | Cache pins 53 to 54 (`!= 53` checks, docstrings, labels) |
| `dev/tint-proof.py` | EXPECTED_CACHE 53 to 54; live hero pin Fifteen to Sixteen (historical red-anchor hero pins stay at their fixed-base values) |

Untouched by design: `dev/share-line-proof.py` (STOW has no share line; the 4-game suite stands), `dev/daily-loop-proof.py` (no Play-today row). Files that merely contain the digits 53 without pinning the cache (`dev/lightfare-proof.py`, `dev/src-consumer-manifest.py` hits): Kai classifies each hit; a hit that pins live CACHE_VERSION must move to 54, a hit that is not a cache pin stays and is named in the PR.

Grep gate (binding): after the sweep, `grep -rn "53" dev/*.py` returns zero hits that pin live CACHE_VERSION to 53. Pins that name 53 as the expected value on a red-anchor base (base tree `5f4509f` or older) are allowed only inside red-anchor expected-finding text, mirroring the tint historical-hero precedent. The gate command and its full output go in the PR.

FR-8 (tuning/pin table, exact, contract section 3.3):

| Name | Default (live) | Base (5f4509f) | Single location |
|---|---|---|---|
| Harness exit PASS | 0 | 0 | `dev/stow-proof.py` discipline block |
| Harness exit FAIL | 1 | 1 | same |
| Harness exit RED | 2 | 2 | same |
| Harness exit SKIP | 3 | 3 | same |
| Games pin | 16 | 15 | each roster harness listed in FR-7 |
| Apps pin | 6 | 6 | unchanged everywhere |
| Cache pin | 54 | 53 | each harness listed in FR-7 |
| Precache pin | 29 | 28 | `dev/hub-truth-proof.py`, `dev/discovery-proof.py` legs |
| Sitemap/discovery URLs | 23 | 22 | `dev/discovery-proof.py` |
| Expert full-rate gate | >= 0.50 | n/a | `dev/stow-proof.py` leg B |
| Expert mean gate | >= 1100 | n/a | same |
| Separation gate | >= 500 | n/a | same |

FR-9 (edge cases and failure modes, exact, contract section 3.4):
- Playwright missing: SKIP 3 with the reason printed, static legs still reported. Never a fabricated PASS.
- Busy port: preflight refusal, FAIL 1, stranger process untouched (the lightfare-proof precedent).
- Expert replay desync (page vs mirror): leg C is the detector; a mismatch is FAIL 1 with the seed and first divergent move named. No threshold loosening to force green.
- Balance thresholds failing after a Plan B cut (contract section 1.10): the cut ships only with re-measured numbers and re-pinned vectors in the same PR.

## BDD scenarios

**Scenario 1: Red anchor bites on the base tree.**
Given base `5f4509f`, when `dev/stow-proof.py --red-anchor` runs, then it exits 2 and names the missing game file, card, capture, hero Fifteen, CACHE_VERSION 53, precache 28, and sitemap 22 locs findings, and nothing else.

**Scenario 2: Full green on merged main.**
Given merged main, when `dev/stow-proof.py` runs unfiltered, then it exits 0 with legs A, B, C, D all PASS and zero FAIL.

**Scenario 3: Static leg pins the contract.**
Given `website/games/stow.html`, when leg A runs, then it finds exactly one CONFIG block with the 15 numeric keys at their defaults plus `BEST_KEY`, CONFIG_MIN and CONFIG_MAX covering exactly those 15 keys with min <= default <= max, the contract bag order, canonical mulberry32, zero forbidden tokens, all 11 probe members, and the hub truth pins (16 cards, hero Sixteen, card after GAVEL, capture 1280x800, cache 54, precache 29, sitemap 23).

**Scenario 4: The mirror bites on a mutation.**
Given a one-cell mutation of a shape in a scratch copy, when leg B runs, then it FAILs naming the divergent seed (the mirror bites), and the drifted copy never ships.

**Scenario 5: Balance thresholds hold.**
Given leg B over seeds 1..2000, when the three policies are simulated, then expert full-run rate is at least 0.50, expert mean at least 1100, expert median at least 1200, expert minus random at least 500, gradient order random < first-fit < expert, random full-run at most 0.10, random mean at most 600, and expert minimum at least 100.

**Scenario 6: Probe vectors match the mirror.**
Given `window.__stow` in a real browser, when `expert(7)`, `expert(42)`, and `expert(1371)` are read, then each equals the pinned vector exactly including every move record, and `expert(s)` equals the mirror for seeds 1..200.

**Scenario 7: Real-browser play reproduces the run ends.**
Given `?seed=1371` driven by real taps, when the run ends, then END reads `All stowed.` with Score 1570. Given `?seed=7` driven by real taps, when piece 11 fits nowhere, then END reads `No room.` with Score 820.

**Scenario 8: Chrome, overflow, and network legs are clean.**
Given the page at 1280x800, 375x667, and 320x568, when measured, then horizontal overflow is 0 px in TITLE/RUN/END, START/ROTATE/AGAIN are at least 44 px on the short axis at both phone viewports, zero requests occur after load, and zero console or page errors occur.

**Scenario 9: Storage legs behave.**
Given fresh storage, corrupt storage seeds (negative, fractional, string garbage, huge), and blocked storage, when END is reached in each case, then fresh shows `No best score yet.`, each corrupt seed sanitizes to 0, blocked storage keeps an in-memory best with zero page errors, and a stored record shows `Best score: N.`

**Scenario 10: Roster sweep lands on the new pins.**
Given the swept roster, when hub-truth, discovery, touch-parity, ergonomics, and site-smoke run, then all exit 0 at 16 games, 6 apps, cache 54, precache 29, and 23 discovery URLs, with the STOW touch leg green at 375x667 and 320x568 and STOW START/ROTATE/AGAIN TRUE-44.

**Scenario 11: The grep gate is clean.**
Given the grep gate command, when it is run on `dev/*.py`, then zero hits pin live CACHE_VERSION to 53, and every remaining mention of 53 is either a red-anchor expected finding or a non-cache hit named in the PR.

**Scenario 12: Untouched harnesses stay green.**
Given `dev/share-line-proof.py` and `dev/daily-loop-proof.py`, when they run, then their totals are unchanged from Session 94 (no STOW row, no Play-today row).

## Acceptance criteria

- **AC-1.** `dev/stow-proof.py` exists with legs A, B, C, D and the `--red-anchor` path; exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3 intact; port preflight with spawned-child cleanup only; zero served bytes.
- **AC-2.** Red anchor against `5f4509f` exits 2 naming exactly the seven findings of FR-6; the same run against merged main exits 0.
- **AC-3.** Leg B reproduces the three pinned deals, the three pinned expert vectors with full move lists, and the section 1.8 thresholds over seeds 1..2000 for expert, first-fit, and random; the mutation control turns leg B FAIL in a scratch copy.
- **AC-4.** Leg C proves the page probe equals the mirror for seeds 1..200 and the three pins exactly; `bounds()` satisfies min <= config <= max key-by-key.
- **AC-5.** Leg D covers all three viewports with the items in FR-5, including both pinned run ends, illegal tap, rotate, held-key single placement, AGAIN replay, storage paths, 0 post-load requests, 0 errors, 44 px chrome, and 0 px overflow.
- **AC-6.** Roster sweep matches FR-7 exactly: 10 named files touched mechanically, share-line and daily-loop untouched, non-cache 53 hits classified and named in the PR, no re-based red anchors.
- **AC-7.** Grep gate output pasted in the PR: zero live cache-53 pins under `dev/`.
- **AC-8.** Roster totals after the sweep: 16 games, 6 apps, cache 54, precache 29, 23 sitemap/discovery URLs, 23 site-smoke pages, ergonomics measured pages 16, touch-parity games 16 with a STOW leg.
- **AC-9.** Verification plan: 1 full `dev/stow-proof.py` run on merged main (exit 0), 1 red-anchor run (exit 2), 1 mutation control (exit 1 in scratch), 1 roster sweep run of hub-truth, discovery, touch-parity, ergonomics, site-smoke (all exit 0), 1 grep gate run (0 hits), share-line and daily-loop unchanged. Any single miss = not green.
- **AC-10.** Culture and scope: plain punctuation, exact numbers, no em dashes, no invented figures; zero `website/` bytes; no Session 94 carried-item fixes unless one blocks this proof.

## Design acceptance criteria (Rook, observable BDD, contract section 3.5, kept separate)

These are Rook's design acceptance criteria from contract section 3.5, copied as observable scenarios. They are distinct from the functional criteria above.

- Given base `5f4509f`, when `dev/stow-proof.py --red-anchor` runs, then it exits 2 and names the missing game file, card, capture, hero, cache 53, precache 28, and sitemap 22 findings.
- Given merged main, when `dev/stow-proof.py` runs unfiltered, then it exits 0 with legs A, B, C, D all PASS and zero FAIL.
- Given a one-cell mutation of a shape in a scratch copy, when leg B runs, then it FAILs naming the divergent seed (the mirror bites).
- Given the swept roster, when hub-truth, discovery, touch-parity, ergonomics, and site-smoke run, then all exit 0 at 16 games, 6 apps, cache 54, precache 29, and 23 discovery URLs.
- Given the grep gate command, when run on `dev/*.py`, then zero hits pin live CACHE_VERSION to 53.

## Plan B (binding, contract section 3.4)

- If leg D cannot drive a full expert replay in-wave (for example a browser quirk with tap synthesis), the harness ships legs A/B/C plus partial D with the undriven path as an honest SKIP naming the bound, and the release does not cut until a real-browser full run exists. No leg is ever converted from SKIP to PASS on a code assertion (decision 023 rule).
- Playwright missing: SKIP 3 with the reason printed; never a fabricated PASS.
- Expert replay desync: FAIL 1 naming the seed and first divergent move; no threshold loosening to force green.
- Balance gates failing after a Story 239 Plan B cut: the cut ships only with re-measured numbers and re-pinned vectors in the same PR.
- Rook's Plan B cut order applies to the game, not the harness: if the wave runs short, drop legs in D first with honest SKIPs, never the static contract, mirror, or probe-vector legs.

## Dependencies and collision notes

- Story 241 verifies Stories 239 and 240; it may ship in the same dev PR or a parallel PR, but it must be able to verify both.
- Story 239 owns `website/games/stow.html`; Story 240 owns `website/index.html`, `website/sitemap.xml`, `website/sw.js`, `website/assets/game-stow.png`. This story owns `dev/` only and adds zero served bytes.
- The pin sweep is mechanical: every harness that counts games, pages, or cache versions moves by exactly the Session 95 delta (15 to 16 games, 28 to 29 precache, 53 to 54 cache, 22 to 23 URLs), and the arithmetic was read from the harness sources, not guessed.
- Story 242 (Quinn) is docs-only on the one Session 95 docs PR; the grep gate command and its full output go in the dev PR description instead.
- Red anchors in existing harnesses are not re-based; only the new `dev/stow-proof.py` carries the `5f4509f` anchor.

## Out of scope (explicit)

OUT OF SCOPE: no game logic (Story 239 owns it); no hub copy or asset beyond asserting it (Story 240 owns it); no docs or decision record (Story 242); no GAME_ORDER, modal, DAILY_ORDER, or Play-today change; no share-line or daily-loop rows; no seventh app; no FPS work; no Session 94 carried-item fixes; no re-based red anchors in existing harnesses; no deploy, tag, blog, post, or release chain by this story.

## Files touched

- `dev/stow-proof.py` (new): legs A, B, C, D plus the `5f4509f` red anchor (FR-1 through FR-6).
- `dev/hub-truth-proof.py`: cache 54, games 16, hero Sixteen, precache 29, card and offline-slot counts +1.
- `dev/discovery-proof.py`: cache 54, 23 URLs, stow canonical row after gavel, VideoGame 16.
- `dev/touch-parity-proof.py`: 16 games with a STOW leg at both phones.
- `dev/ergonomics-proof.py`: 16 measured pages, STOW TRUE-44 at both phones, overflow pages +1.
- `dev/live-channel-proof.py`, `dev/empty-hands-proof.py`, `dev/gavel-proof.py`, `dev/trivet-proof.py`, `dev/tint-proof.py`: cache pins 53 to 54 (tint also hero Fifteen to Sixteen for the live tree only).
- `dev/site-smoke.py`: verify only, no pin change expected (23 pages, cache 54, precache 29).
- No other file is touched by this story; zero `website/` bytes.

## Proof required in the dev record

PROOF: `dev/stow-proof.py` exits 0 on merged main with legs A, B, C, D PASS and 0 FAIL, and exits 2 against `5f4509f` naming the seven findings; the mutation control exits 1 in a scratch copy; `dev/hub-truth-proof.py`, `dev/discovery-proof.py`, `dev/touch-parity-proof.py`, `dev/ergonomics-proof.py`, and `dev/site-smoke.py --local` all exit 0 at 16 games, 6 apps, cache 54, precache 29, 23 URLs; `dev/share-line-proof.py` and `dev/daily-loop-proof.py` totals unchanged; the grep gate command and full output pasted in the PR with zero live cache-53 pins; `git diff --stat` shows zero `website/` bytes from this story.
