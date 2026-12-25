# Story 264: CREASE hub card, capture, and cache (Session 101, P0b)

**Status:** Ready for development (Session 101, 2026-12-25).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 2).
**Priority:** P0b, user-visible.
**Assigned to:** **Riven** (frontend, website files). Riven owns every byte in this section: `website/index.html` (one new card plus the hero line), `website/sw.js` (cache line and the one precache insertion), `website/sitemap.xml`, and the capture PNG. Kai never edits these files; Story 265 verifies them.
**Files touched:** `website/index.html` (CREASE card after FULCRUM + hero line), `website/sw.js` (`CACHE_VERSION` 58 to 59) and the one precache insertion only, `website/sitemap.xml` (one loc), `website/assets/game-crease.png` (new). No `website/games/` file other than the new `crease.html` of Story 263; no What's New edit in dev PRs. Same PR as Story 263.
**Depends on:** Story 263 (Riven, `website/games/crease.html`); `flambeee-team/design-handoff.md` Session 101 section 2 (Rook, binding); base `887c8f9` (`release(session100): v0.77.0 FULCRUM, the eighteenth game`; origin/main). Roster after this story: 19 games, 6 apps, 26 pages.

## Summary

The hub gains its nineteenth game card, its real capture, the nineteen hero, and the one-line cache bump that makes the new page ship. Placement is immediately after the FULCRUM card inside the same `.game-grid`, same card structure as every shipped card (`img.game-shot`, `.game-name`, `.game-desc`, `a.play-btn`). No other card moves. No glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for CREASE. What's New is untouched in dev PRs; it moves to v0.78.0 in the release commit only (02:55 wave).

## Scope / functional requirements

FR-1 (hub card, exact, binding, contract section 2.1).

- Name: `CREASE`
- **Description:** `Six tiles in a strip. Fold at a crease, mirror one side over the other, and stack the tiles into the target order before the folds run out.`
- Image alt: `CREASE folding screen showing a six tile strip with stacks forming and a target order line`
- Play link: `games/crease.html`
- Page title and meta (in `crease.html` `<head>`, FULCRUM shape): title `CREASE - Flambeee`, canonical `https://flambeee.com/games/crease.html`, og:title `CREASE - Flambeee`, og:description identical to the card description, JSON-LD `VideoGame` name `CREASE - Flambeee` with the same description. Exactly the standing 7 head elements, nothing else.

No other card moves. No glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for CREASE.

FR-2 (capture, binding, contract section 2.1). `website/assets/game-crease.png`: a real 1280x800 capture from the shipped game in RUN mid-fold-sequence (at least two folds committed, history rows visible, target line visible; IHDR 1280x800; not in `PRECACHE_URLS`; synthetic or drawn captures forbidden). The capture is network-only like every shipped game shot.

FR-3 (hero, cache, precache, sitemap, exact strings and counts, contract sections 2.1 and 2.2).

- Hub card appears immediately after the FULCRUM card's closing element (DOM order after the FULCRUM card) as the nineteenth game card, twenty-fifth card overall (19 game cards + 6 app cards).
- Hero line (`website/index.html` line 682 at base): replace `Eighteen games, one arcade. All free, all in your browser.` with exactly `Nineteen games, one arcade. All free, all in your browser.` One line, nothing else on the line changes.
- `website/sw.js` line 21: `CACHE_VERSION` 58 to 59 on exactly one line. No other line of `sw.js` changes except the precache insertion below.
- `PRECACHE_URLS`: 31 to 32 entries; insert `./games/crease.html` immediately after `./games/fulcrum.html` (line 55 at base, becomes second to last). Order otherwise byte-identical.
- `website/sitemap.xml`: 25 to 26 locs; insert one loc `https://flambeee.com/games/crease.html`, consistent with the shipped loc shape; count verified by counting locs, never by hand-asserted total alone in copy.
- Roster after this story: 19 games, 6 apps, 26 pages, sitemap 26, cache 59, precache 32. Hub About counts are catalog-derived and need no authored number edit beyond the hero line and the new card (verify, do not hand-edit counts).
- What's New: untouched in dev PRs. It moves to v0.78.0 in the release commit only.

FR-4 (roster formulas and counts, binding, contract section 2.2).

```
GAMES = 19
APPS = 6 (unchanged)
PAGES = 1 + GAMES + APPS = 26
HUB_CARDS = GAMES + APPS = 25
SITEMAP_LOCS = 26
CACHE_VERSION = 58 + 1 = 59 (one bump, one line, rides Story 264)
PRECACHE_ENTRIES = 31 + 1 = 32 (./games/crease.html after ./games/fulcrum.html)
HERO = "Nineteen games, one arcade. All free, all in your browser."
VERSION = (0, 78, 0) for v0.78.0
```

Version heading regex `<h3>v(\d+)\.(\d+)\.(\d+)` must parse to (0, 78, 0) in repo after the release commit and served after deploy. Hub About counts are catalog-derived (count rendered cards); verify, do not hand-edit.

| Surface | At base `887c8f9` | After Story 264 (dev PR) | After release commit |
|---|---|---|---|
| Games | 18 | 19 | 19 |
| Apps | 6 | 6 | 6 |
| Pages | 25 | 26 | 26 |
| Hub cards | 24 | 25 | 25 |
| Sitemap locs | 25 | 26 | 26 |
| Cache | 58 | 59 | 59 |
| Precache | 31 | 32 | 32 |
| Hero | Eighteen | Nineteen | Nineteen |
| What's New heading | v0.77.0 | v0.77.0 (unchanged in dev PR) | v0.78.0 |
| Version tuple | (0, 77, 0) | (0, 77, 0) | (0, 78, 0) |

FR-5 (tuning constants, binding table, contract section 2.4). These are frozen counts, not tuning. Changing any of them is a story amendment, not a constant tweak.

| Name | Default | Min | Max | Unit | Location |
|---|---|---|---|---|---|
| `GAMES` | 19 | 19 | 19 | games | `website/index.html` (rendered game cards) |
| `APPS` | 6 | 6 | 6 | apps | `website/index.html` (rendered app cards) |
| `PAGES` | 26 | 26 | 26 | pages | derived `1 + GAMES + APPS` (harness pin, Story 265) |
| `HUB_CARDS` | 25 | 25 | 25 | cards | derived `GAMES + APPS` (harness pin, Story 265) |
| `SITEMAP_LOCS` | 26 | 26 | 26 | locs | `website/sitemap.xml` |
| `CACHE_VERSION` | 59 | 59 | 59 | version integer | `website/sw.js` line 21 (one line) |
| `PRECACHE_ENTRIES` | 32 | 32 | 32 | entries | `website/sw.js` `PRECACHE_URLS` |
| `HERO_WORD` | `Nineteen` | exact | exact | hero string | `website/index.html` hero paragraph |

Formulas with units: `PAGES [pages] = 1 [hub page] + GAMES [games] + APPS [apps]`; `HUB_CARDS [cards] = GAMES + APPS`; `PRECACHE_ENTRIES [entries] = 31 [entries at base] + 1 [entry, ./games/crease.html after ./games/fulcrum.html]`. Capture dimensions: 1280 px wide by 800 px tall (IHDR). The harness asserts the exact description and alt strings, never a measured length alone.

FR-6 (edge cases and Plan B, contract section 2.5).

- **E264-1 (card order):** card anywhere but immediately after FULCRUM is FAIL (static leg asserts DOM order; capture leg asserts visible order at 1280x800).
- **E264-2 (capture):** IHDR not 1280x800, or capture not from the shipped RUN screen (synthetic/drawn, TITLE-only, or stale strip), is FAIL. Re-capture from the built page; never reuse another game's shot.
- **E264-3 (cache line):** bump must touch exactly one line (`CACHE_VERSION = 59`) and one precache insertion after fulcrum. A second bump, a bump in the game PR without the hub PR (or vice versa), or cache 58 surviving anywhere live is FAIL (grep gate, Story 265 section 3.4).
- **E264-4 (What's New):** v0.78.0 in the dev PR is FAIL. It moves only in the release commit.
- **E264-5 (modal/order leakage):** any `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today diff is FAIL and reverts the PR.
- **Failure mode:** served proof still shows eighteen/cache 58 after merge means the deploy or precache insertion missed; the release wave does not cut until live verify passes (contract section 5).
- **Plan B:** if the real capture cannot be produced in-wave (page not RUN-stable at 1280x800), Story 264 holds: no card, no cache bump, no precache entry ships without its capture (partial hub states are forbidden; a card pointing at a missing or fake image is worse than no card). The game PR (Story 263) may still merge alone; v0.78.0 waits for Session 102. Never cut: card-after-FULCRUM order, real capture, one-line cache 59, precache-after-fulcrum, sitemap 26, hero nineteen.

**Balance rationale (hub surface, contract section 2.7):** no gameplay balance is introduced by the hub surface; the rationale is counts discipline. Seeds/run count: none (deterministic counts). Pass thresholds: the FR-4 table holds exactly on the merged tree (19/6/26/25/26/59/32, hero nineteen) as asserted by Story 265 legs; any off-by-one is FAIL 1. Competing baseline: the FULCRUM-day counts (18/6/25/24/25/58/31) must not survive anywhere live (grep gate, Story 265 section 3.4). This mirrors the Session 100 lesson: roster arithmetic is proved by counting rendered cards and locs, never by hand-edited totals.

## BDD scenarios

**Scenario 1: Nineteen cards render in shipped order with CREASE after FULCRUM.** Given the hub at 1280x800 in DEV state, when the games grid renders, then 19 game cards appear in shipped order with CREASE immediately after FULCRUM as the nineteenth game card, its description and alt text byte-equal to FR-1, its image loads as a real RUN capture at 1280x800, and Play opens `games/crease.html` to TITLE with heading CREASE, with zero console errors and zero post-load network requests.

**Scenario 2: Hero reads nineteen exactly, What's New still v0.77.0 in DEV.** Given the hub hero, when read, then it reads exactly `Nineteen games, one arcade. All free, all in your browser.` and What's New still reads v0.77.0 (DEV state; v0.78.0 moves only in the release commit). The eighteen string appears nowhere in the served hub hero.

**Scenario 3: Cache, precache, and sitemap counts land by one line each.** Given the shipped tree, when `website/sw.js` line 21 is read, then `CACHE_VERSION = 59`, the precache list has 32 entries with `./games/crease.html` immediately after `./games/fulcrum.html`, and the sitemap has 26 locs including exactly one crease loc.

**Scenario 4: Capture is real and sized.** Given `website/assets/game-crease.png`, when its IHDR dimensions are read, then width is 1280 and height is 800, and the image was taken from the shipped `website/games/crease.html` in RUN mid-fold-sequence with at least two folds committed, history rows visible, and the target line visible. The capture is not in `PRECACHE_URLS`.

**Scenario 5: Game plays offline; hub capture may placeholder.** Given blocked network after load on `crease.html`, then the game plays fully offline (the hub capture may placeholder offline by the shipped shared handler; the game may not).

**Scenario 6: Dev PR touches nothing else.** Given the dev PR diff, when inspected, then sw.js changes are exactly cache 58 to 59 on one line plus one precache entry after `./games/fulcrum.html` (32 total), sitemap gains exactly one loc (26 total), What's New (still v0.77.0), `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry are byte-identical to base `887c8f9`; no other card moved.

## Acceptance criteria

- **AC-1.** Hub card after FULCRUM with name `CREASE`, the description of FR-1 byte-equal, alt text byte-equal, image `assets/game-crease.png`, Play link `games/crease.html` with link text `Play`, inside the same `.game-grid` and card structure (`img.game-shot`, `.game-name`, `.game-desc`, `a.play-btn`). Head elements in `crease.html` match FR-1 exactly (7 elements, exact strings).
- **AC-2.** Hero line replaced with exactly `Nineteen games, one arcade. All free, all in your browser.` on one line; nothing else on that line changes.
- **AC-3.** `website/sw.js` line 21 `CACHE_VERSION` 58 to 59, exactly one line changed there; `PRECACHE_URLS` 31 to 32 with `./games/crease.html` immediately after `./games/fulcrum.html` and order otherwise byte-identical; no live cache-58 string remains in served bytes.
- **AC-4.** `website/sitemap.xml` 25 to 26 locs with exactly one `https://flambeee.com/games/crease.html` loc, consistent with the shipped loc shape; count verified by counting locs.
- **AC-5.** Capture `website/assets/game-crease.png` is a real 1280x800 capture from the shipped game (RUN mid-fold-sequence, at least two folds committed, history rows visible, target line visible), proven by IHDR; not synthesized, drawn, placeholder, TITLE-only, stale, or cropped; not in `PRECACHE_URLS`.
- **AC-6.** Roster after this story: 19 games, 6 apps, 26 pages, 25 hub cards, sitemap 26, cache 59, precache 32. Hub About counts verified catalog-derived, never hand-edited.
- **AC-7.** What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry byte-identical to base `887c8f9` in the dev PR. What's New moves to v0.78.0 in the release commit only.
- **AC-8.** Only the five owned files change: `website/games/crease.html` (new, Story 263, same PR), `website/index.html` (card + hero), `website/sw.js` (line 21 + one precache insertion), `website/sitemap.xml` (one loc), `website/assets/game-crease.png` (new). No other `website/` file, no `dev/`, no `docs/` byte.

## Design acceptance criteria (Rook, observable BDD, contract section 2.6, kept separate)

These are Rook's design acceptance criteria from contract section 2.6, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

```text
Given the hub at 1280x800 in DEV state, when I scan the game cards,
then CREASE appears immediately after FULCRUM as the nineteenth game
card, with description and alt text exactly as section 2.1, and its
image loads as a real RUN capture at 1280x800.

Given the hub hero, when I read it, then it reads "Nineteen games, one
arcade. All free, all in your browser." and What's New still reads
v0.77.0 (DEV state; v0.78.0 moves only in the release commit).

Given the Play link on the CREASE card, when activated by tap or
keyboard, then games/crease.html opens to TITLE with heading CREASE.

Given the dev PR diff, when inspected, then sw.js changes are exactly
cache 58 to 59 on one line plus one precache entry after
./games/fulcrum.html (32 total), sitemap gains exactly one loc (26
total), and no GAME_ORDER, modal, DAILY_ORDER, or Play-today line
changed.
```

## Plan B (binding, contract section 2.5)

If the real capture cannot be produced in-wave (page not RUN-stable at 1280x800), Story 264 holds: no card, no cache bump, no precache entry ships without its capture (partial hub states are forbidden; a card pointing at a missing or fake image is worse than no card). The game PR (Story 263) may still merge alone; v0.78.0 waits for Session 102. Never cut: card-after-FULCRUM order, real capture, one-line cache 59, precache-after-fulcrum, sitemap 26, hero nineteen.

## Dependencies and collision notes

- Story 264 (Riven) owns `website/index.html` (CREASE card after FULCRUM + hero line), `website/sw.js` line 21 (58 to 59) and the one precache insertion, `website/sitemap.xml` (one loc), `website/assets/game-crease.png`. `website/sw.js` line 21 belongs to Story 264/Riven this session (single owner); Story 265 reads the bump, never writes it. Kai never edits these files.
- Story 263 (Riven, same PR) owns `website/games/crease.html` only; the capture is taken from that shipped file after it freezes (E264-2).
- Merge order (contract section 5.2): Riven's Stories 263+264 PR (cache 59) merges before Kai's Story 265 PR (pins 59).
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing.

## Out of scope (explicit)

OUT OF SCOPE: no edit to any `website/games/` file beyond the new `crease.html` (Story 263); no glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for CREASE; no What's New edit in dev PRs; no capture in `PRECACHE_URLS`; no new offline fallback code for CREASE; no `dev/` edit (Story 265), no `docs/` edit (Story 266); no hand-edited hub About counts; no change to the other 18 games, the 6 apps, FPS, controller, app, native, `src/`, cron, or config work; no distribution action; no traffic numbers before 2026-12-31; no hardware claim; no second cut.

## Files touched

- Modified: `website/index.html` (one new card after FULCRUM + hero line only), `website/sw.js` (line 21 cache 58 to 59 + one precache insertion after `./games/fulcrum.html` only), `website/sitemap.xml` (one loc only).
- New: `website/assets/game-crease.png` (and `website/games/crease.html` under Story 263, same PR).
- No other file is touched by this story.

## Proof required in the dev record

PROOF: `dev/crease-proof.py` static and roster legs green on the merged tree reading this surface (card after FULCRUM byte-equal, hero nineteen exact, cache 59 on line 21, precache 32 with position, sitemap 26, capture exists at 1280x800 by IHDR); offline full play of `crease.html` with network blocked after load; dev PR diff showing What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry byte-identical to `887c8f9`; red anchor exits 2 naming the missing card, capture, hero, cache, precache, and sitemap findings among its missing-game findings. Rook design review APPROVED with zero blocking findings; Scout QA GO on the merged artifact.
