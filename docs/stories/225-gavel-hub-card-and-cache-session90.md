# Story 225: GAVEL hub card and cache (Session 90, P0b)

**Status:** Ready for development (Session 90, 2026-12-13).
**Author:** Quinn, Business Analyst.
**Priority:** P0b, user-visible.
**Assigned to:** **Riven** (frontend, hub plus cache).
**Files touched:** `website/index.html` (one card, one hub line), `website/assets/game-gavel.png` (new, real capture), `website/sw.js` (one-line version bump plus one precache entry).
**Depends on:** Story 224 (the game file the card links to); `flambeee-team/design-handoff.md` Session 90 (Rook, binding); decision `docs/design-decisions/022-gavel-session90.md`.

## Context

Game 15 is only real when the hub says so and the service worker serves it. This story puts GAVEL on the front door directly after TRIVET with the exact contracted copy, a genuine 1280x800 gameplay capture, the hub count line moved to fifteen, and the single cache bump the release carries (50 to 51, precache 27 to 28). Stories 224 and 225 ship as one PR and one bump: v0.73.0, cache 51, precache 28. No second bump. Nothing else on the hub moves: no GAME_ORDER change, no modal change, no DAILY_ORDER change, no Play-today change, no seventh app.

## Functional requirements

FR-1 (card placement and copy, exact). One new `.game-card` in `website/index.html` inside `#games .game-grid`, immediately after the TRIVET card (after `games/trivet.html`, before the closing grid markup), in document order so the hub-truth registry reads Wordfire through TRIVET then GAVEL. Exact card bytes:

- Image: `<img class="game-shot" src="assets/game-gavel.png" alt="GAVEL auction screen showing a lot with its condition tag, repair bill, bid stepper, and BID and PASS buttons">`.
- Name: `<div class="game-name">GAVEL</div>`.
- Description: `Ten sealed-bid lots against three rivals. Read the repair bill, name your price, take the hammer.`
- Play link: `<a class="play-btn" href="games/gavel.html">Play</a>`.

FR-2 (screenshot asset, exact). `website/assets/game-gavel.png` is a real 1280x800 gameplay capture of `website/games/gavel.html` (a LOT state showing tag, repair bill, bid stepper, BID and PASS), not a mock and not a resized phone shot. The hub-truth harness asserts naturalWidth greater than 0 at both viewports, so the file must decode as a real image.

FR-3 (hub count line, exact). The `#games .section-head` paragraph that reads `Fourteen games, one arcade. All free, all in your browser.` becomes `Fifteen games, one arcade. All free, all in your browser.` on exactly one line. The About stats row follows the card count (15 games, 6 apps) per the hub-truth leg A rule.

FR-4 (service worker, exact). In `website/sw.js`, `CACHE_VERSION` moves 50 to 51 on exactly one line, and `PRECACHE_URLS` grows 27 to 28 entries with `./games/gavel.html` appended immediately after `./games/trivet.html` (the last entry). One bump, no second.

FR-5 (untouched, exact). No change to any GAME_ORDER list, no modal markup or copy change, no DAILY_ORDER change, no Play-today block change, no What's New edit in this story (the release wave writes What's New v0.73.0), no app card change, no game file byte change outside Story 224.

## Acceptance criteria (BDD)

1. Given the hub at 1280x800, when the games grid is read in document order, then the GAVEL card renders immediately after the TRIVET card with the exact name, description, Play href, image src, and alt text from FR-1.
2. Given the hub at 375x667, when the games grid is read, then the same GAVEL card renders in the same position with the same copy, and document width equals viewport width.
3. Given `website/assets/game-gavel.png`, when it is loaded at both viewports, then naturalWidth is greater than 0, alt text is non-empty, and the pixels are a genuine LOT-state capture at 1280x800.
4. Given the hub section head, when the count line is read, then it reads exactly `Fifteen games, one arcade. All free, all in your browser.`
5. Given the About stats, when the numbers are read, then games reads 15 and apps reads 6, each equal to its rendered card count.
6. Given `website/sw.js`, when it is read, then `CACHE_VERSION = 51` appears on exactly one line and `PRECACHE_URLS` holds 28 entries with `./games/gavel.html` immediately after `./games/trivet.html`.
7. Given the hub offline (network blocked, cache cleared first), when the page loads from the service worker cache, then the GAVEL card image fires data-fallback true with a placeholder currentSrc like every other card image, and card height stays within 2 px of online.
8. Given the hub source, when the modal, GAME_ORDER, DAILY_ORDER, and Play-today blocks are diffed against base 03b78d2, then they are byte-identical.
9. Given the GAVEL Play button, when it is clicked, then `games/gavel.html` loads with HTTP 200 and zero console errors.

## Out of scope

OUT OF SCOPE: no game logic change (Story 224 owns `gavel.html`); no copy change beyond FR-1 and FR-3 (any other wording needs Palette approval); no GAME_ORDER, modal, DAILY_ORDER, Play-today, or What's New change; no seventh app and no Apps work; no second cache bump; no FPS work; no proof harness (Story 226); no deploy, tag, blog, post, or release chain by this story.

## Files

- `website/index.html`: one card after TRIVET (FR-1), one hub line to Fifteen (FR-3). Nothing else.
- `website/assets/game-gavel.png` (new): real 1280x800 capture (FR-2).
- `website/sw.js`: `CACHE_VERSION` 50 to 51 on one line, `PRECACHE_URLS` 27 to 28 with `./games/gavel.html` after trivet (FR-4).

## Proof required in the dev record

PROOF: `dev/hub-truth-proof.py` exits 0 with 15 games, 6 apps, cache 51, precache 28, 19 offline slots (15 cards plus banner, modal, and 2 brand marks), 18 images with src online, and the GAVEL registry row (name, description, Play href) matching FR-1 exactly; `dev/site-smoke.py --local` exits 0 at 22/22 pages with cache 51/51 and precache 28/28; the red anchors for both harnesses still exit 2 for their own pre-change reasons; `git diff --stat` shows only `gavel.html`, `index.html`, `sw.js`, the new asset, the harness files, and the named docs.
