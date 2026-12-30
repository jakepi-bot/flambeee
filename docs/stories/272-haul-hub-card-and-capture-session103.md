# Story 272: HAUL hub card, capture, and cache (Session 103, P0b)

**Status:** Ready for development (Session 103, 2026-12-30).
**Author:** Quinn, Business Analyst (transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 2).
**Priority:** P0b, user-visible.
**Assigned to:** Riven (frontend, hub and service-worker surfaces), same PR as Story 271.
**Files touched:** `website/index.html` (one card after ONEWAY, hero line), `website/assets/game-haul.png` (new, real capture), `website/sw.js` (one cache line, one precache line), `website/sitemap.xml` (one loc), plus the `haul.html` head elements in Story 271's file. Riven never edits `dev/`, `docs/`, other games, or `flambeee-team/` in this story.
**Depends on:** Story 271 shipped file (capture is taken from it); `flambeee-team/design-handoff.md` Session 103 section 2 (binding); base `2011eb7`. Story 273 (Kai) pins the roster counts this story sets. What's New moves to v0.80.0 only in the release commit, never here.

## Summary

The hub gains HAUL as the twenty-first game card, immediately after ONEWAY, so a visitor finds the new game exactly where the roster order says it belongs. The card opens the HAUL TITLE screen. The hero line counts twenty-one games, the offline cache moves from 60 to 61 with the haul page precached after oneway, and the sitemap gains one loc. Nothing else on the hub moves.

## Scope

- HAUL card immediately after the ONEWAY card in `website/index.html`, with the exact name, description, alt text, and play link below.
- Real 1280x800 capture `website/assets/game-haul.png` from the shipped RUN screen (piles visible on at least five sites; IHDR 1280x800; not in precache; synthetic or drawn captures forbidden).
- Hero line to twenty-one games. `CACHE_VERSION` 60 to 61 on exactly one line (`website/sw.js` line 21). `PRECACHE_URLS` 33 to 34 entries with `./games/haul.html` immediately after `./games/oneway.html`. Sitemap 27 to 28 locs with `https://flambeee.com/games/haul.html` after the oneway loc, in per-page order.
- `haul.html` head elements: title `HAUL - Flambeee`, canonical `https://flambeee.com/games/haul.html`, og:title `HAUL - Flambeee`, og:description and JSON-LD `VideoGame` description identical to the card description (7 standing head elements).

## Out of scope

- No `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change. No reordering of any existing card.
- What's New stays v0.79.0 in the dev PR; it moves to v0.80.0 in the release commit only. Version tuple stays (0, 79, 0) in this PR and becomes (0, 80, 0) only after the release commit.
- Hub About counts are catalog-derived (count rendered cards); verify, do not hand-edit.
- No partial hub state: if the real capture cannot be produced in-wave, no card, no cache bump, and no precache entry ship without it (contract Plan B). Story 271 may merge alone; v0.80.0 waits for Session 104.

## Roster counts (binding)

`GAMES` 21, `APPS` 6 (unchanged), `PAGES` = 1 + 21 + 6 = 28, `HUB_CARDS` = 21 + 6 = 27, `SITEMAP_LOCS` 28, `CACHE_VERSION` 61, `PRECACHE_ENTRIES` 34, hero `Twenty-one games, one arcade. All free, all in your browser.`

| Surface | At base `2011eb7` | After this story (dev PR) | After release commit |
|---|---|---|---|
| Games | 20 | 21 | 21 |
| Apps | 6 | 6 | 6 |
| Pages | 27 | 28 | 28 |
| Hub cards | 26 | 27 | 27 |
| Sitemap locs | 27 | 28 | 28 |
| Cache | 60 | 61 | 61 |
| Precache | 33 | 34 | 34 |
| Hero | Twenty | Twenty-one | Twenty-one |
| What's New heading | v0.79.0 | v0.79.0 (unchanged here) | v0.80.0 |
| Version tuple | (0, 79, 0) | (0, 79, 0) | (0, 80, 0) |

Card placement is DOM order immediately after the ONEWAY card's closing element. The cache bump touches exactly one line plus one precache insertion; a second bump, or cache 60 surviving anywhere live, is FAIL.

## Acceptance criteria summary (functional)

1. Card position and copy: HAUL is the twenty-first game card (twenty-seventh overall), immediately after ONEWAY, with description `Eight sites, piles of stones, one road rule: spend two to send one. Pool stones, cross the map, and deliver one stone to the goal before the budget runs out.` and alt `HAUL board: eight sites joined by roads, stone piles on seven sites, empty goal at the far site.`
2. Capture: the image loads, is a real RUN capture from the shipped game (not TITLE-only, not synthetic, not another game's shot), and its IHDR is 1280x800.
3. Play link: activating `games/haul.html` from the card by tap or keyboard opens the HAUL TITLE screen with heading HAUL.
4. Counts: hero reads twenty-one, cache 61 on one line, precache 34 with haul after oneway, sitemap 28 locs with the haul loc after oneway; counting locs and cards verifies, never a hand-asserted total alone.
5. No leakage: no diff to `GAME_ORDER`, modal, `DAILY_ORDER`, Play-today, or What's New in the dev PR; no other card moves.

### Functional BDD scenarios

```text
Given the hub after this story, when I scan the game cards in order,
then HAUL follows ONEWAY immediately as the twenty-first game card
and no other card has moved.

Given the HAUL card image, when it loads, then it shows the RUN
board with piles visible (a real capture at 1280x800), never a drawn
or reused image.

Given the card Play link, when I activate it by tap, click, or
keyboard, then the HAUL TITLE screen opens with heading HAUL.

Given the hub hero and service worker, when I read them, then the
hero counts twenty-one games, CACHE_VERSION is 61 on one line, and
the precache list ends with haul immediately after oneway.

Given the sitemap, when I count locs, then there are 28 and the haul
loc sits after the oneway loc.

Given this dev PR diff, when I inspect it, then What's New still
reads v0.79.0 and there is no GAME_ORDER, modal, DAILY_ORDER, or
Play-today change.
```

## Rook's design acceptance criteria (separate block, contract section 2.6)

Kept separate from Quinn's functional criteria above (contract section 4.1 rule).

```text
Given the hub at 1280x800 in DEV state, when I scan the game cards,
then HAUL appears immediately after ONEWAY as the twenty-first game
card, with description and alt text exactly as section 2.1, and its
image loads as a real RUN capture at 1280x800.

Given the hub hero, when I read it, then it reads "Twenty-one games,
one arcade. All free, all in your browser." and What's New still reads
v0.79.0 (DEV state; v0.80.0 moves only in the release commit).

Given the Play link on the HAUL card, when activated by tap or
keyboard, then the HAUL TITLE screen opens with heading HAUL.
```
