# Story 240: STOW hub card, capture, and cache (Session 95, P0b)

**Status:** Ready for development (Session 95, 2026-12-18).
**Author:** Quinn, Business Analyst.
**Priority:** P0b, user-visible.
**Assigned to:** **Riven** (frontend, hub plus cache).
**Files touched:** `website/index.html` (one card, one hero line), `website/sitemap.xml` (one loc), `website/sw.js` (one-line version bump plus one precache entry), `website/assets/game-stow.png` (new, real capture). `website/games/stow.html` arrives from Story 239 in the same PR.
**Depends on:** Story 239 (the game file the card links to and the capture shows); `flambeee-team/design-handoff.md` Session 95 (Rook, binding, section 2); `flambeee-team/session-plan.md` Session 95 (scope decision item 2); decision `docs/design-decisions/027-session95-game16.md`.

## Summary

Game 16 is only real when the hub says so and the service worker serves it. This story puts STOW on the front door immediately after GAVEL with the exact contracted copy, a genuine 1280x800 gameplay capture, the hub hero moved to sixteen games, the sitemap loc added, and the single cache bump this release carries (CACHE_VERSION 53 to 54 on one line, PRECACHE_URLS 28 to 29 with `./games/stow.html` right after `./games/gavel.html`). Stories 239 and 240 ship as one PR and one bump. Nothing else on the hub moves: no `GAME_ORDER`, no modal, no `DAILY_ORDER`, no Play-today row, no change to the 15 existing cards or the 6 apps. What's New stays at v0.73.2 in the dev PR; the release wave moves it to v0.74.0 in the release commit.

## Scope / functional requirements

FR-1 (card placement and copy, exact, contract section 2.1). Insert one card in `#games` immediately after the GAVEL card (after its closing `</div>`, before the grid closes). Structure identical to the GAVEL card:
- Image: `assets/game-stow.png`, class `game-shot`, alt exactly: `STOW packing screen showing the hold with placed pieces, the current piece ghost, and the ROTATE button`
- Name: `STOW`
- Description (104 chars, exact): `Fourteen pieces, one small hold. Rotate each piece, tap a square to set it down, fill a row to clear it.`
- Play link: `games/stow.html`, label `Play`

Hero line (replaces the Fifteen line, one line): `Sixteen games, one arcade. All free, all in your browser.`

FR-2 (capture spec, exact, contract section 2.2).
- File: `website/assets/game-stow.png`. A real 1280x800 screenshot of the shipped game in RUN state with at least one piece placed and the next piece's ghost visible. Natural width 1280 and natural height 800 proven by the harness (PNG IHDR). No mockups, no synthesized images, no placeholder art. Capture tooling: the existing hub capture path (`dev/capture-hub-shots.py`) or an equivalent real-browser capture in the same PR; either way the bytes must be a browser screenshot of `stow.html`.
- The capture PNG is NOT added to `PRECACHE_URLS` (roster precedent: screenshots are network-only; offline slots show the drawn fallback).

FR-3 (cache and precache, exact, contract section 2.3). `website/sw.js`:
- `CACHE_VERSION` 53 to 54 on exactly one line (line 21).
- `PRECACHE_URLS` 28 to 29 entries: insert `./games/stow.html` immediately after `./games/gavel.html` (last entry). No other entry moves, is added, or is removed. robots.txt and sitemap.xml stay out of precache (standing rule).

FR-4 (sitemap and leaf head, exact, contract section 2.3). `website/sitemap.xml`: insert exactly one line after the gavel loc: `<url><loc>https://flambeee.com/games/stow.html</loc></url>` (22 to 23 locs). The stow page itself carries, inside `<head>` before `</head>`, the standing 7 head elements of every leaf (canonical to `https://flambeee.com/games/stow.html`, og:title, og:description, og:url, og:type `website`, twitter:card `summary`, one JSON-LD `VideoGame` block named STOW). `og:image` omitted, per the roster rule.

FR-5 (what must NOT change, exact, contract section 2.4):
- No `GAME_ORDER` change, no modal/`GAMES` entry, no `DAILY_ORDER` change, no Play-today row for STOW.
- No change to the 15 existing games, the 6 apps, or any existing card, copy, or href. The GAVEL card stays byte-identical; the STOW card is appended after it.
- What's New stays at v0.73.2 in the dev PR; the release wave moves it to v0.74.0 in the release commit (standing rule, GAVEL precedent).
- No share line for STOW this release (no Copy button, no share text in the page). The 4-game share-line suite is untouched.
- `website/robots.txt` unchanged. `manifest.webmanifest` unchanged.

FR-6 (tuning/pin table, exact, contract section 2.5):

| Name | Live value | Base value (5f4509f) | Single location |
|---|---|---|---|
| CACHE_VERSION | 54 | 53 | `website/sw.js:21` |
| PRECACHE_URLS count | 29 | 28 | `website/sw.js` PRECACHE_URLS |
| Stow precache position | after `./games/gavel.html` | n/a | `website/sw.js` last entry |
| Hero | Sixteen games... | Fifteen games... | `website/index.html` hero paragraph |
| Game cards in #games | 16 | 15 | `website/index.html` |
| Sitemap locs | 23 | 22 | `website/sitemap.xml` |
| Capture | `website/assets/game-stow.png` 1280x800 | absent | `website/assets/` |

FR-7 (edge cases and failure modes, exact, contract section 2.6):
- Missing capture file: dev PR must not merge. The harness (Story 241) checks file presence, PNG dimensions, and the card referencing it.
- Precache entry before the game file exists: install skips failed entries by design (sw.js policy), but the PR order is file-first; the harness checks every precache URL resolves on disk.
- Offline returning profile at cache 53: the bump to 54 activates on next load (skipWaiting/claim, standing semantics); old cache deletes; no stale mixing. Verified by the roster harnesses' returning-profile legs.

## BDD scenarios

**Scenario 1: Card lands after GAVEL with exact copy.**
Given the hub at 1280x800, when the games grid is read in document order, then the STOW card renders immediately after the GAVEL card with the exact name `STOW`, the 104-character description from FR-1, the Play href `games/stow.html`, the image src `assets/game-stow.png`, and the exact alt text from FR-1.

**Scenario 2: Card holds at the phone viewport.**
Given the hub at 375x667, when the games grid is read, then the same STOW card renders in the same position with the same copy, and document width equals viewport width (0 px horizontal overflow).

**Scenario 3: Capture is real and correctly sized.**
Given `website/assets/game-stow.png`, when it is decoded, then natural width is exactly 1280 and natural height exactly 800 (PNG IHDR), the pixels are a browser screenshot of `stow.html` in RUN state with at least one piece placed and the next piece's ghost visible, and the alt text is non-empty. No mockup, no synthesis, no placeholder.

**Scenario 4: Hero reads sixteen.**
Given the hub section head, when the count line is read, then it reads exactly `Sixteen games, one arcade. All free, all in your browser.` on one line.

**Scenario 5: Service worker bumps once.**
Given `website/sw.js`, when it is read, then `CACHE_VERSION = 54` appears on exactly one line, `PRECACHE_URLS` holds 29 entries, and `./games/stow.html` sits immediately after `./games/gavel.html` with every other entry byte-identical to base `5f4509f`.

**Scenario 6: Sitemap gains exactly one loc.**
Given `website/sitemap.xml`, when it is read, then it contains exactly 23 `<loc>` entries and the new line `<url><loc>https://flambeee.com/games/stow.html</loc></url>` sits immediately after the gavel loc, with all other locs unchanged.

**Scenario 7: Leaf head elements are the standing seven.**
Given the stow page `<head>`, when it is read, then it carries exactly 7 elements before `</head>`: canonical, og:title, og:description, og:url, og:type `website`, twitter:card `summary`, and one JSON-LD `VideoGame` block named STOW, with no `og:image`.

**Scenario 8: Returning profile serves the new shell offline.**
Given a returning browser profile on cache 53, when the hub reloads after this release, then cache 54 serves the new hub and `stow.html` offline, `./games/stow.html` is present in the precache, and no other entry changed.

**Scenario 9: Nothing else on the hub moved.**
Given the hub source, when the modal, `GAME_ORDER`, `DAILY_ORDER`, Play-today, What's New, and the 15 existing cards are diffed against base `5f4509f`, then they are byte-identical, and the GAVEL card is untouched.

**Scenario 10: Play opens the game.**
Given the STOW card, when Play is clicked, then `games/stow.html` loads with HTTP 200 and zero console errors.

## Acceptance criteria

- **AC-1.** One new card in `#games` immediately after GAVEL with the exact image src, class `game-shot`, alt text, name, 104-character description, and Play href of FR-1. Card count in `#games` reads 16.
- **AC-2.** Hero paragraph reads exactly `Sixteen games, one arcade. All free, all in your browser.` on one line. About stats follow the card count (16 games, 6 apps) per the hub-truth leg A rule.
- **AC-3.** `website/assets/game-stow.png` is a real 1280x800 browser capture of the shipped game in RUN state (naturalWidth 1280, naturalHeight 800, PNG IHDR), referenced by the card, and NOT in `PRECACHE_URLS`.
- **AC-4.** `website/sw.js`: `CACHE_VERSION` 53 to 54 on exactly one line (line 21); `PRECACHE_URLS` 28 to 29 with `./games/stow.html` immediately after `./games/gavel.html`; no other entry added, removed, or moved; robots.txt and sitemap.xml stay out of precache.
- **AC-5.** `website/sitemap.xml`: exactly one new loc after the gavel loc, 22 to 23 total, every loc still returning 200.
- **AC-6.** The stow leaf carries the standing 7 head elements with canonical `https://flambeee.com/games/stow.html` and one `VideoGame` JSON-LD block named STOW; 0 `og:image`.
- **AC-7.** Untouched: `GAME_ORDER`, modal/`GAMES`, `DAILY_ORDER`, Play-today, What's New (v0.73.2 until the release commit), `website/robots.txt`, `manifest.webmanifest`, the 15 existing games, the 6 apps, every existing card and href, and the 4-game share-line suite.
- **AC-8.** Verification plan: 1 hub-truth run at 16 games / 6 apps / cache 54 / precache 29; 1 site-smoke run at 23 pages with cache 54 and precache 29; 1 capture decode check (1280x800); 1 diff of the untouched blocks against `5f4509f`; 1 returning-profile offline leg. Pass thresholds: cards = 16, locs = 23, cache = 54, precache = 29, capture = 1280x800, untouched diffs = 0 bytes. Any single miss = not green.
- **AC-9.** One cache bump only: 53 to 54 in this PR, no second bump anywhere in the wave.
- **AC-10.** Culture and scope: plain punctuation, exact numbers, no em dashes, no invented figures; zero code bytes (Story 241 owns `dev/`), zero docs bytes (Story 242 owns `docs/`).

## Design acceptance criteria (Rook, observable BDD, contract section 2.7, kept separate)

These are Rook's design acceptance criteria from contract section 2.7, copied as observable scenarios. They are distinct from the functional criteria above.

- Given the hub at 375x667 and 1280x800, when the games grid renders, then 16 game cards show, STOW sits immediately after GAVEL, and the hero reads `Sixteen games, one arcade. All free, all in your browser.`
- Given the STOW card, when its image loads, then the screenshot renders at natural size 1280x800 with the pinned alt text, and Play opens `games/stow.html`.
- Given a returning browser profile on cache 53, when the hub reloads after this release, then cache 54 serves the new hub and stow.html offline, and `./games/stow.html` is present in the precache with no other entry changed.
- Given `https://flambeee.com/sitemap.xml`, when fetched, then it lists 23 locs including `https://flambeee.com/games/stow.html` and every loc returns 200.
- Given the hub before this release (base 5f4509f rendering), when compared, then GAME_ORDER, DAILY_ORDER, Play today rows, the modal, and all 15 older cards are unchanged.

## Plan B (binding, contract section 2.6)

- Missing capture file: the dev PR must not merge. If the capture cannot be produced in-wave, ship nothing from Story 240 (no card without a real screenshot, ever).
- The game file alone does not merge without its card and cache lines: 239 and 240 are one PR by construction.
- Precache entry pointing at a missing file: prevented by the file-first PR order and the harness disk-resolution check; never shipped.
- Returning-profile stale mixing: prevented by the single 53 to 54 bump with skipWaiting/claim semantics; if a harness sees stale mixing, the bump is wrong, not the harness.

## Dependencies and collision notes

- Stories 239 and 240 ship in one dev PR (Riven) with one cache bump; Story 241 (Kai) verifies both and may land in the same or a parallel PR.
- Story 242 (Quinn) is docs-only on the one Session 95 docs PR, merged by the parent before the 01:55 dev wave.
- No file collision with 239: 239 owns only `website/games/stow.html`; 240 owns `website/index.html`, `website/sitemap.xml`, `website/sw.js`, and `website/assets/game-stow.png`.
- The capture tooling (`dev/capture-hub-shots.py` or an equivalent real-browser capture) runs in the dev PR but changes no served bytes; Story 241 owns the `dev/` byte budget.
- What's New is the release wave's edit (release commit only); do not touch it here.

## Out of scope (explicit)

OUT OF SCOPE: no game logic change (Story 239 owns `stow.html`); no proof harness or roster pins (Story 241); no docs or decision record (Story 242); no copy change beyond FR-1 and the hero line (any other wording needs Palette approval); no GAME_ORDER, modal, DAILY_ORDER, or Play-today change; no What's New edit; no share line; no seventh app and no Apps work; no FPS work; no second cache bump; no deploy, tag, blog, post, or release chain by this story.

## Files touched

- `website/index.html`: one card after GAVEL (FR-1), one hero line to Sixteen (FR-1). Nothing else.
- `website/sitemap.xml`: one loc after the gavel loc (FR-4).
- `website/sw.js`: `CACHE_VERSION` 53 to 54 on one line, `PRECACHE_URLS` 28 to 29 with `./games/stow.html` after gavel (FR-3).
- `website/assets/game-stow.png` (new): real 1280x800 capture (FR-2).
- `website/games/stow.html`: arrives from Story 239 in the same PR.
- No other file is touched by this story.

## Proof required in the dev record

PROOF: `dev/hub-truth-proof.py` exits 0 with 16 games, 6 apps, cache 54, precache 29, the STOW registry row (name, description, Play href) matching FR-1 exactly, hero Sixteen, and the capture decoding at 1280x800; `dev/site-smoke.py --local` exits 0 at 23/23 pages with cache 54/54 and precache 29/29; `dev/discovery-proof.py` exits 0 at 23 URLs, cache 54, VideoGame count 16; red anchors still exit 2 for their own pre-change reasons; `git diff --stat` shows only `stow.html`, `index.html`, `sitemap.xml`, `sw.js`, the new asset, the harness files, and the named docs.
