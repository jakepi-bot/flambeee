# Story 218: TRIVET site integration (Session 88, P0b)

**Status:** Ready for development (Session 88, 2026-12-11).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (same PR as 217; the cache bump lands once, with the game it serves).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/index.html` (one TRIVET card plus the hero count word), `website/assets/game-trivet.png` (new real capture), `website/sw.js` (exactly one `CACHE_VERSION` line plus one precache entry). No other files. No game-file change outside `website/games/trivet.html` (Story 217).
**Depends on:** Story 217 (the card needs the shipped page for its screenshot; the cache bump serves the new page); `flambeee-team/design-handoff.md` Session 88 contract (Rook); `flambeee-team/session-plan.md` scope and cut order.

## Context

Thirteen game cards ship today and the hub hero reads `Thirteen games, one arcade. All free, all in your browser.` TRIVET is the fourteenth game in the same release wave as its page. The hub gains exactly one card in the existing pattern after TINT, the hero count word moves to fourteen, and the service worker bumps once so the new page is precached. No rotation, no modal, no Play today row: TRIVET is discoverable by card only this release. What is New stays v0.71.0 in the dev wave; the release wave owns v0.72.0.

## Functional requirements

FR-1 (card, exact). Append one TRIVET card after TINT in `#games`, last in the grid. Card carries: a real `website/assets/game-trivet.png` 1280x800 capture of the shipped game page rendered through `img.game-shot` with non-empty alt; name exactly `TRIVET`; exact desc `Hold the hot tray while it sways, then let go over the center. Five trays, no saves.`; Play link exactly `games/trivet.html`. Card reuses the existing card pattern (`.game-card`, `.game-name`, `.game-desc`, `.play-btn`). Card count moves 13 to 14 rendered `.game-card` entries in `#games`.

FR-2 (screenshot provenance, exact). Real Playwright capture of the shipped page at 1280x800, command and sha256 recorded in the dev record. naturalWidth 1280 asserted. Never a synthetic image. Never a glyph card: any `#games .game-icon` fails review. Exact alt text: `TRIVET game with a swaying tray above the trivet center mark and the hold button below`. If no faithful capture is obtainable, capture a different real state (TITLE, CARRY, or END); if no real capture at all is possible, cut the card and the game together per the cut order (share image is cut first, never faked).

FR-3 (hero copy, exact). The section-head line `Thirteen games, one arcade. All free, all in your browser.` becomes exactly `Fourteen games, one arcade. All free, all in your browser.` One word changes. No other hero copy moves.

FR-4 (frozen lists, exact). No GAMES modal entry for TRIVET. No `GAME_ORDER` change (stays six entries cinder, wordfire, minesweeper, simon, 2048, afterglow). No `DAILY_ORDER` change (stays five rows cinder, wordfire, trace, afterglow, tint). No Play today row for TRIVET this release. What is New stays v0.71.0 in this story. Any of these fails review.

FR-5 (service worker, exact). `website/sw.js`: `CACHE_VERSION` 48 to 49 on exactly one line; `PRECACHE_URLS` 26 to 27 entries with one new entry `'./games/trivet.html'` appended after the tint line (the tint line gains a trailing comma as part of that append). `git diff main -- website/sw.js` must show the version line, the tint comma, and the one added precache line, and nothing else. Card image stays network-only by design: precache gains no image entry, the hub fallback placeholder covers it offline.

FR-6 (same PR as 217). This story lands in the same PR as Story 217 so the cache bump lands once with the page it serves. The bump never lands without the page, and the page never lands without the bump. Release v0.72.0 is cut by the release wave, not here.

## Acceptance criteria (BDD)

1. Given the hub loads, when the player scrolls the games grid, then a TRIVET card appears after TINT with a real screenshot, the name `TRIVET`, the exact desc `Hold the hot tray while it sways, then let go over the center. Five trays, no saves.`, and a Play link to `games/trivet.html`.
2. Given the hub header, when it renders, then it reads exactly `Fourteen games, one arcade. All free, all in your browser.`
3. Given the landed tree, when `website/sw.js` is diffed against main, then `CACHE_VERSION` reads 49 (was 48) on exactly one line and `PRECACHE_URLS` holds 27 entries with `'./games/trivet.html'` appended after tint, and no other sw.js line changed.
4. Given the landed tree, when the grid is counted, then `#games` holds 14 rendered `.game-card` entries, no `#games .game-icon` exists, and the TRIVET image is `img.game-shot` with the exact alt text and naturalWidth 1280.
5. Given the hub with a warm cache and the network blocked, when the player opens the TRIVET page, then it loads and plays with no network.
6. Given the landed tree, when `GAME_ORDER`, the GAMES modal map, `DAILY_ORDER`, and the Play today block are inspected, then TRIVET appears in none of them, and What is New still names v0.71.0.
7. Given the landed tree, when the card image file is inspected, then `website/assets/game-trivet.png` is a real 1280x800 capture (naturalWidth 1280) with a recorded capture command and sha256, never synthesized.

## Design acceptance criteria (from Rook's contract)

- Scenario: Card appears. Given the hub loads, when the player scrolls the games grid, then a TRIVET card appears after TINT with a real screenshot, the name `TRIVET`, the exact description, and a Play link to `games/trivet.html`.
- Scenario: Hero count. Given the hub header, when it renders, then it reads `Fourteen games, one arcade. All free, all in your browser.`
- Scenario: Offline page. Given the hub offline with a warm cache, when the player opens the TRIVET page, then it loads and plays with no network.

## Out of scope

OUT OF SCOPE: no GAMES modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play today row, no What is New change (the release wave owns v0.72.0), no change to any existing game file or card, no nav/Apps/modal change, no precache entry for the card image, no second cache bump, no version tag, blog, Bluesky stage, deploy, or release chain by this story.

## Proof required in the dev record

PROOF: Playwright capture command and sha256 of `website/assets/game-trivet.png` with naturalWidth 1280 asserted; hub legs at 1280x800 and 375x667 showing 14 cards with TRIVET after TINT, hero `Fourteen games, one arcade. All free, all in your browser.`, zero overflow, Play link 200; offline leg with warm cache loading `games/trivet.html` with no network; `git diff main -- website/sw.js` showing the version line 48 to 49 plus the one added precache line; green `dev/hub-truth-proof.py` 14-game run and green `dev/site-smoke.py` 21-page run on the integration tree (Story 219 owns those runs; this story never merges red against either).
