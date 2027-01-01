# Story 276: KERF hub card, capture, and cache (Session 104, P0b)

**Status:** Ready for development (Session 104, 2027-01-01).
**Author:** Quinn, Business Analyst (transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 2).
**Priority:** P0b, user-visible.
**Assigned to:** Riven (frontend, hub and service-worker surfaces), same PR as Story 275.
**Files touched:** `website/index.html` (one card after HAUL, hero line), `website/assets/game-kerf.png` (new, real capture), `website/sw.js` (one cache line, one precache line), `website/sitemap.xml` (one loc), plus the `kerf.html` head elements in Story 275's file. Riven never edits `dev/`, `docs/`, other games, or `flambeee-team/` in this story.
**Depends on:** Story 275 shipped file (capture is taken from it); `flambeee-team/design-handoff.md` Session 104 section 2 (binding); base `d28a164`. Story 277 (Kai) pins the roster counts this story sets. What's New moves to v0.81.0 only in the release commit, never here.

## Summary

The hub gains KERF as the twenty-second game card, immediately after HAUL, so a visitor finds the new game exactly where the roster order says it belongs. The card opens the KERF TITLE screen. The hero line counts twenty-two games, the offline cache moves from 61 to 62 with the kerf page precached after haul, and the sitemap gains one loc. Nothing else on the hub moves.

## Scope

- KERF card immediately after the HAUL card in `website/index.html`, with the exact name, description, alt text, and play link below. Description exactly: `One plank, marked cuts. Saw a piece and pay its length in time, so the order you cut decides the bill.` Image alt exactly: `KERF game screen showing a plank with marked cuts, remaining pieces, and saw time left`. Play link `games/kerf.html`. The card is the twenty-second game card, twenty-eighth card overall (22 game cards + 6 app cards). No other card moves.
- Real 1280x800 capture `website/assets/game-kerf.png` from the shipped game file in RUN mid-sequence: load `?seed=7`, commit the first three expert cuts (34, 16, 7) by real taps or keys, capture with history rows visible, remaining marks 25, 49, 54, 62 priced 18, 37, 37, 37 (pieces 16-34 and 34-71; 22 and 13 are the future expert costs of cuts 62 and 54), and status showing saw time left 96 of 217 after the third cut's post-cut line has been replaced by the default line (capture after the 120 ms guard). IHDR 1280x800. Synthetic or drawn captures are forbidden. The capture file is not added to `PRECACHE_URLS` (roster precedent).
- Hero line to twenty-two games: `Twenty-two games, one arcade. All free, all in your browser.` (exactly; no other hero change). `CACHE_VERSION` 61 to 62 on exactly one line (`website/sw.js`). `PRECACHE_URLS` 34 to 35 entries with `./games/kerf.html` immediately after `./games/haul.html`. Sitemap 28 to 29 locs with one loc added, `https://flambeee.com/games/kerf.html`, in the shipped loc shape; count verified by counting locs.
- `kerf.html` head elements (in Story 275's file): title `KERF - Flambeee`, canonical `https://flambeee.com/games/kerf.html`, og:title `KERF - Flambeee`, og:description identical to the card description, og:url, og:type `website`, twitter:card `summary`, one JSON-LD `VideoGame` block (name `KERF - Flambeee`, same description): the standing 7 head elements, 0 `og:image`.

## Out of scope

- No `GAME_ORDER` change, no modal/`GAMES` entry change beyond nothing (KERF gets no modal stats row this cut), no `DAILY_ORDER` change, no Play-today change. No reordering of any existing card.
- What's New still reads v0.80.0 in the dev PR; it moves to v0.81.0 in the release commit only. Version tuple stays (0, 80, 0) in this PR and becomes (0, 81, 0) only after the release commit.
- Hub About counts are catalog-derived (count rendered cards); verify, do not hand-edit.

## Roster counts (binding)

`GAMES` 22, `APPS` 6 (unchanged), `PAGES` = 1 + 22 + 6 = 29, `HUB_CARDS` = 22 + 6 = 28, `SITEMAP_LOCS` 29, `CACHE_VERSION` 62, `PRECACHE_ENTRIES` 35, hero `Twenty-two games, one arcade. All free, all in your browser.`

| Surface | At base `d28a164` | After this story (dev PR) | After release commit |
|---|---|---|---|
| Games | 21 | 22 | 22 |
| Apps | 6 | 6 | 6 |
| Pages | 28 | 29 | 29 |
| Hub cards | 27 | 28 | 28 |
| Sitemap locs | 28 | 29 | 29 |
| Cache | 61 | 62 | 62 |
| Precache | 34 | 35 | 35 |
| Hero | Twenty-one | Twenty-two | Twenty-two |
| What's New heading | v0.80.0 | v0.80.0 (unchanged here) | v0.81.0 |
| Version tuple | (0, 80, 0) | (0, 80, 0) | (0, 81, 0) |

Card placement is DOM order immediately after the HAUL card's closing element. The cache bump touches exactly one line plus one precache insertion; a second bump, or cache 61 surviving anywhere live, is FAIL.

## Acceptance criteria summary (functional)

1. Card position and copy: KERF is the twenty-second game card (twenty-eighth overall), immediately after HAUL, with description `One plank, marked cuts. Saw a piece and pay its length in time, so the order you cut decides the bill.` and alt `KERF game screen showing a plank with marked cuts, remaining pieces, and saw time left`.
2. Capture: the image loads, is a real RUN capture from the shipped game (seed 7 after the first three expert cuts 34, 16, 7, with history rows visible, remaining marks 25, 49, 54, 62 priced 18, 37, 37, 37 (pieces 16-34 and 34-71; 22 and 13 are the future expert costs of cuts 62 and 54), and saw time left 96 of 217), never synthetic, drawn, TITLE-only, or another game's shot, and its IHDR is 1280x800.
3. Play link: activating `games/kerf.html` from the card by tap or keyboard opens the KERF TITLE screen with heading KERF.
4. Counts: hero reads twenty-two, cache 62 on one line, precache 35 with kerf immediately after haul, sitemap 29 locs including the kerf loc; counting locs and cards verifies, never a hand-asserted total alone.
5. No leakage: no diff to `GAME_ORDER`, modal map, `DAILY_ORDER`, Play-today, or What's New in the dev PR; no other card moves.

### Functional BDD scenarios

```text
Given the hub after this story, when I scan the game cards in order,
then KERF follows HAUL immediately as the twenty-second game card
and no other card has moved.

Given the KERF card image, when it loads, then it shows the seed 7
RUN state after the first three expert cuts, with history rows
visible and saw time left 96 of 217 (a real capture at 1280x800),
never a drawn or reused image.

Given the card Play link, when I activate it by tap, click, or
keyboard, then the KERF TITLE screen opens with heading KERF.

Given the hub hero and service worker, when I read them, then the
hero counts twenty-two games, CACHE_VERSION is 62 on one line, and
the precache list places kerf immediately after haul at 35 entries.

Given the sitemap, when I count locs, then there are 29 including
the kerf loc.

Given this dev PR diff, when I inspect it, then What's New still
reads v0.80.0 and there is no GAME_ORDER, modal, DAILY_ORDER, or
Play-today change.
```

## Rook's design acceptance criteria (separate block, contract section 2)

Kept separate from Quinn's functional criteria above (contract section 4 rule).

```text
Given the hub at 1280x800 and 375x667, when the games grid is read
top to bottom, then KERF is the card immediately after HAUL with
the exact name, description, alt, and Play href in section 2.

Given website/sw.js, then CACHE_VERSION is 62 on one line and
./games/kerf.html follows ./games/haul.html in a 35-entry
precache.

Given website/sitemap.xml, then loc count is 29 including the kerf
loc.

Given the capture file, then IHDR reads 1280x800 and the image
shows the seed 7 RUN state in section 2.

Given the hero, then it reads twenty-two exactly and no
GAME_ORDER, modal map, DAILY_ORDER, or Play-today bytes differ
from base d28a164.
```

## Erratum (Session 104 release wave, 2027-01-01)

Rook's `design-review.md` (2027-01-01 02:15 CST) adjudicated the design contract section 2 capture narrative as a non-blocking contract-wording erratum. The binding section 1.1 cut rule produces, after expert cuts 34, 16 and 7, remaining pieces 16-34 and 34-71: mark 25 costs 18, and marks 49, 54 and 62 each cost 37. The numbers 22 and 13 in the printed list are the future expert costs of cuts 62 and 54 in expert order `[71, 34, 16, 18, 37, 22, 13]`, not current prices in the capture state. The shipped `website/games/kerf.html` and the shipped capture both follow section 1.1; no vector was re-pinned and no game code changed. The two capture lines above are corrected to the wording Rook recorded, and a release-wave erratum note is appended to `flambeee-team/design-handoff.md`.
