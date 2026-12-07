# Story 204: TINT hub integration and cache (Session 84, P0b)

**Status:** Ready for development (Session 84, 2026-12-07).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (same PR as 203; the cache bump lands once, with the game it serves).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/index.html` (one TINT card plus the hero count word), `website/assets/game-tint.png` (new real capture), `website/sw.js` (exactly one `CACHE_VERSION` line plus one precache entry), `docs/share-line-pattern.md` (forward correction naming TINT as the fifth share-line game). No other files. No game-file change outside `website/games/tint.html` (Story 203).
**Depends on:** Story 203 (the card needs the shipped page for its screenshot; the cache bump serves the new page); `flambeee-team/design-handoff.md` Story 204 contract (Session 84, Rook); `flambeee-team/session-plan.md` scope and cut order.

## Context

Twelve game cards ship today and the hub hero reads "Twelve games, one arcade." TINT is the thirteenth game in the same release wave as its page. The hub must gain exactly one card in the existing pattern, the hero count word must move to thirteen, and the service worker must bump once so the new page is precached. The share-line pattern doc must be forward-corrected to name TINT as the fifth share-line game while the 85-check harness stays the four-game regression suite. No rotation, no modal, no Play today row: TINT is discoverable by card only this release.

## Functional requirements

FR-1 (card, exact). Append one TINT card after TRACE in `#games`, last in the grid. Card carries: a real `website/assets/game-tint.png` 1280x800 capture of the shipped game page rendered through `img.game-shot` with non-empty alt; name `TINT`; exact desc `See a color, then mix it back from memory. Five rounds, one palette a day.`; Play link `games/tint.html`. Card reuses the existing card pattern. Card count moves 12 to 13 rendered `.game-card` entries in `#games`.

FR-2 (screenshot provenance). Real Playwright capture of the shipped page at 1280x800, command and sha recorded in the dev record. Never a synthetic image. Never a glyph card: any `#games .game-icon` fails review. If no faithful capture is obtainable, capture a different real state (TITLE, MIX, or REVEAL); if no real capture at all is possible, cut the card and the game together.

FR-3 (hero copy, exact). Line 675 `Twelve games, one arcade.` becomes `Thirteen games, one arcade.`. One word changes. No other hero copy moves.

FR-4 (rotation and rows frozen). No GAMES modal entry for TINT. No `GAME_ORDER` change (stays six entries cinder, wordfire, minesweeper, simon, 2048, afterglow). No Play today row for TINT this release. Any of these fails review.

FR-5 (service worker, exact). `website/sw.js`: `CACHE_VERSION` 45 to 46 on exactly one line; `PRECACHE_URLS` 25 to 26 entries with one new entry `'./games/tint.html'` appended after the trace line (the trace line gains a trailing comma as part of that append). `git diff main -- website/sw.js` must show the version line, the trace comma, and the one added precache line, and nothing else. Card image stays network-only by design: precache gains no image entry, the hub fallback placeholder covers it offline.

FR-6 (docs rider). `docs/share-line-pattern.md` forward-corrected to name TINT as the fifth game with a share line, covered by `dev/tint-proof.py`. `dev/share-line-proof.py` stays the four-game 85-check regression suite, unchanged. `dev/daily-loop-proof.py` stays four rows, unchanged.

FR-7 (same PR as 203). This story lands in the same PR as Story 203 so the cache bump lands once with the page it serves. The bump never lands without the page, and the page never lands without the bump.

## Acceptance criteria (BDD)

1. Given the hub loads, when the player scrolls the games grid, then a TINT card appears after TRACE with a real screenshot, the name TINT, the exact desc `See a color, then mix it back from memory. Five rounds, one palette a day.`, and a Play link to `games/tint.html`.
2. Given the hub header, when it renders, then it reads `Thirteen games, one arcade.`
3. Given the landed tree, when `website/sw.js` is diffed against main, then `CACHE_VERSION` reads 46 (was 45) on exactly one line and `PRECACHE_URLS` holds 26 entries with `'./games/tint.html'` appended after trace, and no other sw.js line changed.
4. Given the landed tree, when the grid is counted, then `#games` holds 13 rendered `.game-card` entries, no `#games .game-icon` exists, and the TINT image is `img.game-shot` with non-empty alt and naturalWidth 1280.
5. Given the hub with a warm cache and the network blocked, when the player opens the TINT page, then it loads and plays with no network.
6. Given the landed tree, when `GAME_ORDER`, the GAMES modal map, and the Play today block are inspected, then TINT appears in none of them.
7. Given the landed tree, when `docs/share-line-pattern.md` is read, then TINT is named as the fifth share-line game covered by `dev/tint-proof.py`, and `dev/share-line-proof.py` still gates four games and 85 checks.

## Design acceptance criteria (from Rook's contract, Story 204)

- Scenario: Card appears. Given the hub loads, when the player scrolls the games grid, then a TINT card appears after TRACE with a real screenshot, the name TINT, the exact description `See a color, then mix it back from memory. Five rounds, one palette a day.`, and a Play link to `games/tint.html`.
- Scenario: Hero count. Given the hub header, when it renders, then it reads `Thirteen games, one arcade.`
- Scenario: Offline page. Given the hub offline with a warm cache, when the player opens the TINT page, then it loads and plays with no network.

## Out of scope

OUT OF SCOPE: no GAMES modal entry, no `GAME_ORDER` change, no Play today row, no change to any existing game file or card, no nav/Apps/modal change, no precache entry for the card image, no second cache bump, no change to `dev/share-line-proof.py` or `dev/daily-loop-proof.py` counts, no version tag, blog, Bluesky stage, deploy, or release chain by this story; no #265/#259/#238/#237 work; no FPS or controller work.

## Proof required in the dev record

PROOF: Playwright capture command and sha256 of `website/assets/game-tint.png` with naturalWidth 1280 asserted; hub legs at 1280x800 and 375x667 showing 13 cards with TINT after TRACE, hero `Thirteen games, one arcade.`, zero overflow, Play link 200; offline leg with warm cache loading `games/tint.html` with no network; `git diff main -- website/sw.js` showing the version line 45 to 46 plus the one added precache line; green `dev/hub-truth-proof.py` 13-game run and green `dev/site-smoke.py` 20-page run on the integration tree (Story 206 owns those runs; this story never merges red against either).
