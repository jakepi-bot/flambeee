# Story 268: ONEWAY hub card, capture, and cache (Session 102, P0b)

**Status:** Ready for development (Session 102, 2026-12-28).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 2).
**Priority:** P0b, user-visible.
**Assigned to:** **Riven** (frontend, website files). Riven owns every byte in this section: `website/index.html` (one new card plus the hero line), `website/sw.js` (cache line and the one precache insertion), `website/sitemap.xml`, and the capture PNG. Kai never edits these files; Story 269 verifies them.
**Files touched:** `website/index.html` (ONEWAY card after CREASE + hero line), `website/sw.js` (`CACHE_VERSION` 59 to 60) and the one precache insertion only, `website/sitemap.xml` (one loc), `website/assets/game-oneway.png` (new). No `website/games/` file other than the new `oneway.html` of Story 267; no What's New edit in dev PRs. Same PR as Story 267.
**Depends on:** Story 267 (Riven, `website/games/oneway.html`); `flambeee-team/design-handoff.md` Session 102 section 2 (Rook, binding); base `dfe84b9` (`Merge pull request #393 from jakepi-bot/session101-fix-livechannel-fulcrum-case`; origin/main). Roster after this story: 20 games, 6 apps, 27 pages.

## Summary

The hub gains its twentieth game card, its real capture, the twenty hero, and the one-line cache bump that makes the new page ship. Placement is immediately after the CREASE card inside the same `.game-grid`, same card structure as every shipped card (`img.game-shot`, `.game-name`, `.game-desc`, `a.play-btn`). No other card moves. No glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for ONEWAY. What's New is untouched in dev PRs; it moves to v0.79.0 in the release commit only (02:55 wave).

## Scope / functional requirements

FR-1 (hub card, exact, binding, contract section 2.1).

- Name: `ONEWAY`
- **Description:** `Nine junctions, thirteen one-way streets. Reverse a street to move its count, and match every badge before the flips run out.`
- Image alt: `ONEWAY game screen showing a street map with arrows, junction counts, and a badge line`
- Play link: `games/oneway.html`
- Page title and meta (in `oneway.html` `<head>`, CREASE shape): title `ONEWAY - Flambeee`, canonical `https://flambeee.com/games/oneway.html`, og:title `ONEWAY - Flambeee`, og:description identical to the card description, JSON-LD `VideoGame` name `ONEWAY - Flambeee` with the same description. Exactly the standing 7 head elements, nothing else.

No other card moves. No glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for ONEWAY.

FR-2 (capture, binding, contract section 2.1). `website/assets/game-oneway.png`: a real 1280x800 capture from the shipped game in RUN mid-sequence (at least three flips committed, history rows visible, badge line visible; IHDR 1280x800; not in `PRECACHE_URLS`; synthetic or drawn captures forbidden). The capture is network-only like every shipped game shot.

FR-3 (hero, cache, precache, sitemap, exact strings and counts, contract sections 2.1 and 2.2).

- Hub card appears immediately after the CREASE card's closing element (DOM order after the CREASE card) as the twentieth game card, twenty-sixth card overall (20 game cards + 6 app cards).
- Hero line (`website/index.html` hero paragraph): replace `Nineteen games, one arcade. All free, all in your browser.` with exactly `Twenty games, one arcade. All free, all in your browser.` One line, nothing else on the line changes.
- `website/sw.js` line 21: `CACHE_VERSION` 59 to 60 on exactly one line. No other line of `sw.js` changes except the precache insertion below.
- `PRECACHE_URLS`: 32 to 33 entries; insert `./games/oneway.html` immediately after `./games/crease.html`. Order otherwise byte-identical.
- `website/sitemap.xml`: 26 to 27 locs; insert one loc `https://flambeee.com/games/oneway.html`, consistent with the shipped loc shape; count verified by counting locs, never by hand-asserted total alone in copy.
- Roster after this story: 20 games, 6 apps, 27 pages, sitemap 27, cache 60, precache 33. Hub About counts are catalog-derived and need no authored number edit beyond the hero line and the new card (verify, do not hand-edit counts).
- What's New: untouched in dev PRs. It moves to v0.79.0 in the release commit only.

FR-4 (roster formulas and counts, binding, contract section 2.2).

```
GAMES = 20
APPS = 6 (unchanged)
PAGES = 1 + GAMES + APPS = 27
HUB_CARDS = GAMES + APPS = 26
SITEMAP_LOCS = 27
CACHE_VERSION = 59 + 1 = 60 (one bump, one line, rides Story 268)
PRECACHE_ENTRIES = 32 + 1 = 33 (./games/oneway.html after ./games/crease.html)
HERO = "Twenty games, one arcade. All free, all in your browser."
VERSION = (0, 79, 0) for v0.79.0
```

Version heading regex `<h3>v(\d+)\.(\d+)\.(\d+)` must parse to (0, 79, 0) in repo after the release commit and served after deploy. Hub About counts are catalog-derived (count rendered cards); verify, do not hand-edit.

| Surface | At base `dfe84b9` | After Story 268 (dev PR) | After release commit |
|---|---|---|---|
| Games | 19 | 20 | 20 |
| Apps | 6 | 6 | 6 |
| Pages | 26 | 27 | 27 |
| Hub cards | 25 | 26 | 26 |
| Sitemap locs | 26 | 27 | 27 |
| Cache | 59 | 60 | 60 |
| Precache | 32 | 33 | 33 |
| Hero | Nineteen | Twenty | Twenty |
| What's New heading | v0.78.0 | v0.78.0 (unchanged in dev PR) | v0.79.0 |
| Version tuple | (0, 78, 0) | (0, 78, 0) | (0, 79, 0) |

FR-5 (tuning constants, binding table, contract section 2.4). These are frozen counts, not tuning. Changing any of them is a story amendment, not a constant tweak.

| Name | Default | Min | Max | Unit | Location |
|---|---|---|---|---|---|
| `GAMES` | 20 | 20 | 20 | games | `website/index.html` (rendered game cards) |
| `APPS` | 6 | 6 | 6 | apps | `website/index.html` (rendered app cards) |
| `PAGES` | 27 | 27 | 27 | pages | derived `1 + GAMES + APPS` (harness pin, Story 269) |
| `HUB_CARDS` | 26 | 26 | 26 | cards | derived `GAMES + APPS` (harness pin, Story 269) |
| `SITEMAP_LOCS` | 27 | 27 | 27 | locs | `website/sitemap.xml` |
| `CACHE_VERSION` | 60 | 60 | 60 | version integer | `website/sw.js` line 21 (one line) |
| `PRECACHE_ENTRIES` | 33 | 33 | 33 | entries | `website/sw.js` `PRECACHE_URLS` |
| `HERO_WORD` | `Twenty` | exact | exact | hero string | `website/index.html` hero paragraph |

Formulas with units: `PAGES [pages] = 1 [hub page] + GAMES [games] + APPS [apps]`; `HUB_CARDS [cards] = GAMES + APPS`; `PRECACHE_ENTRIES [entries] = 32 [entries at base] + 1 [entry, ./games/oneway.html after ./games/crease.html]`. Capture dimensions: 1280 px wide by 800 px tall (IHDR). The harness asserts the exact description and alt strings, never a measured length alone.

FR-6 (edge cases and Plan B, contract section 2.5).

- **E268-1 (card order):** card anywhere but immediately after CREASE is FAIL (static leg asserts DOM order; capture leg asserts visible order at 1280x800).
- **E268-2 (capture):** IHDR not 1280x800, or capture not from the shipped RUN screen (synthetic/drawn, TITLE-only, or stale map), is FAIL. Re-capture from the built page; never reuse another game's shot.
- **E268-3 (cache line):** bump must touch exactly one line (`CACHE_VERSION = 60`) and one precache insertion after crease. A second bump, a bump in the game PR without the hub PR (or vice versa), or cache 59 surviving anywhere live is FAIL (grep gate, Story 269 section 3.4).
- **E268-4 (What's New):** v0.79.0 in the dev PR is FAIL. It moves only in the release commit.
- **E268-5 (modal/order leakage):** any `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today diff is FAIL and reverts the PR.
- **Failure mode:** served proof still shows nineteen/cache 59 after merge means the deploy or precache insertion missed; the release wave does not cut until live verify passes (contract section 5).
- **Plan B:** if the real capture cannot be produced in-wave (page not RUN-stable at 1280x800), Story 268 holds: no card, no cache bump, no precache entry ships without its capture (partial hub states are forbidden; a card pointing at a missing or fake image is worse than no card). The game PR (Story 267) may still merge alone; v0.79.0 waits for Session 103. Never cut: card-after-CREASE order, real capture, one-line cache 60, precache-after-crease, sitemap 27, hero twenty.

**Balance rationale (hub surface, contract section 2.7):** no gameplay balance is introduced by the hub surface; the rationale is counts discipline. Seeds/run count: none (deterministic counts). Pass thresholds: the FR-4 table holds exactly on the merged tree (20/6/27/26/27/60/33, hero twenty) as asserted by Story 269 legs; any off-by-one is FAIL 1. Competing baseline: the CREASE-day counts (19/6/26/25/26/59/32) must not survive anywhere live (grep gate, Story 269 section 3.4). This mirrors the Session 100 lesson: roster arithmetic is proved by counting rendered cards and locs, never by hand-edited totals.

## BDD scenarios

**Scenario 1: Twenty cards render in shipped order with ONEWAY after CREASE.** Given the hub at 1280x800 in DEV state, when the games grid renders, then 20 game cards appear in shipped order with ONEWAY immediately after CREASE as the twentieth game card, its description and alt text byte-equal to FR-1, its image loads as a real RUN capture at 1280x800, and Play opens `games/oneway.html` to TITLE with heading ONEWAY, with zero console errors and zero post-load network requests.

**Scenario 2: Hero reads twenty exactly, What's New still v0.78.0 in DEV.** Given the hub hero, when read, then it reads exactly `Twenty games, one arcade. All free, all in your browser.` and What's New still reads v0.78.0 (DEV state; v0.79.0 moves only in the release commit). The nineteen string appears nowhere in the served hub hero.

**Scenario 3: Cache, precache, and sitemap counts land by one line each.** Given the shipped tree, when `website/sw.js` line 21 is read, then `CACHE_VERSION = 60`, the precache list has 33 entries with `./games/oneway.html` immediately after `./games/crease.html`, and the sitemap has 27 locs including exactly one oneway loc.

**Scenario 4: Capture is real and sized.** Given `website/assets/game-oneway.png`, when its IHDR dimensions are read, then width is 1280 and height is 800, and the image was taken from the shipped `website/games/oneway.html` in RUN mid-sequence with at least three flips committed, history rows visible, and the badge line visible. The capture is not in `PRECACHE_URLS`.

**Scenario 5: Game plays offline; hub capture may placeholder.** Given blocked network after load on `oneway.html`, then the game plays fully offline (the hub capture may placeholder offline by the shipped shared handler; the game may not).

**Scenario 6: Dev PR touches nothing else.** Given the dev PR diff, when inspected, then sw.js changes are exactly cache 59 to 60 on one line plus one precache entry after `./games/crease.html` (33 total), sitemap gains exactly one loc (27 total), What's New (still v0.78.0), `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry are byte-identical to base `dfe84b9`; no other card moved.

## Acceptance criteria

- **AC-1.** Hub card after CREASE with name `ONEWAY`, the description of FR-1 byte-equal, alt text byte-equal, image `assets/game-oneway.png`, Play link `games/oneway.html` with link text `Play`, inside the same `.game-grid` and card structure (`img.game-shot`, `.game-name`, `.game-desc`, `a.play-btn`). Head elements in `oneway.html` match FR-1 exactly (7 elements, exact strings).
- **AC-2.** Hero line replaced with exactly `Twenty games, one arcade. All free, all in your browser.` on one line; nothing else on that line changes.
- **AC-3.** `website/sw.js` line 21 `CACHE_VERSION` 59 to 60, exactly one line changed there; `PRECACHE_URLS` 32 to 33 with `./games/oneway.html` immediately after `./games/crease.html` and order otherwise byte-identical; no live cache-59 string remains in served bytes.
- **AC-4.** `website/sitemap.xml` 26 to 27 locs with exactly one `https://flambeee.com/games/oneway.html` loc, consistent with the shipped loc shape; count verified by counting locs.
- **AC-5.** Capture `website/assets/game-oneway.png` is a real 1280x800 capture from the shipped game (RUN mid-sequence, at least three flips committed, history rows visible, badge line visible), proven by IHDR; not synthesized, drawn, placeholder, TITLE-only, stale, or cropped; not in `PRECACHE_URLS`.
- **AC-6.** Roster after this story: 20 games, 6 apps, 27 pages, 26 hub cards, sitemap 27, cache 60, precache 33. Hub About counts verified catalog-derived, never hand-edited.
- **AC-7.** What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry byte-identical to base `dfe84b9` in the dev PR. What's New moves to v0.79.0 in the release commit only.
- **AC-8.** Only the five owned files change: `website/games/oneway.html` (new, Story 267, same PR), `website/index.html` (card + hero), `website/sw.js` (line 21 + one precache insertion), `website/sitemap.xml` (one loc), `website/assets/game-oneway.png` (new). No other `website/` file, no `dev/`, no `docs/` byte.

## Design acceptance criteria (Rook, observable BDD, contract section 2.6, kept separate)

These are Rook's design acceptance criteria from contract section 2.6, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

```text
Given the hub at 1280x800 in DEV state, when I scan the game cards,
then ONEWAY appears immediately after CREASE as the twentieth game
card, with description and alt text exactly as section 2.1, and its
image loads as a real RUN capture at 1280x800.

Given the hub hero, when I read it, then it reads "Twenty games, one
arcade. All free, all in your browser." and What's New still reads
v0.78.0 (DEV state; v0.79.0 moves only in the release commit).

Given the Play link on the ONEWAY card, when activated by tap or
keyboard, then the ONEWAY TITLE screen opens with heading ONEWAY.
```

## Plan B (binding, contract section 2.5)

If the real capture cannot be produced in-wave (page not RUN-stable at 1280x800), Story 268 holds: no card, no cache bump, no precache entry ships without its capture (partial hub states are forbidden; a card pointing at a missing or fake image is worse than no card). The game PR (Story 267) may still merge alone; v0.79.0 waits for Session 103. Never cut: card-after-CREASE order, real capture, one-line cache 60, precache-after-crease, sitemap 27, hero twenty.

## Dependencies and collision notes

- Story 268 (Riven) owns `website/index.html` (ONEWAY card after CREASE + hero line), `website/sw.js` line 21 (59 to 60) and the one precache insertion, `website/sitemap.xml` (one loc), `website/assets/game-oneway.png`. `website/sw.js` line 21 belongs to Story 268/Riven this session (single owner); Story 269 reads the bump, never writes it. Kai never edits these files.
- Story 267 (Riven, same PR) owns `website/games/oneway.html` only; the capture is taken from that shipped file after it freezes (E268-2).
- Merge order (contract section 5.2): Riven's Stories 267+268 PR (cache 60) merges before Kai's Story 269 PR (pins 60).
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing.

## Out of scope (explicit)

OUT OF SCOPE: no edit to any `website/games/` file beyond the new `oneway.html` (Story 267); no glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for ONEWAY; no What's New edit in dev PRs; no capture in `PRECACHE_URLS`; no new offline fallback code for ONEWAY; no `dev/` edit (Story 269), no `docs/` edit (Story 270); no hand-edited hub About counts; no change to the other 19 games, the 6 apps, FPS, controller, app, native, `src/`, cron, or config work; no distribution action; no traffic numbers before 2026-12-31; no hardware claim; no second cut.

## Files touched

- Modified: `website/index.html` (one new card after CREASE + hero line only), `website/sw.js` (line 21 cache 59 to 60 + one precache insertion after `./games/crease.html` only), `website/sitemap.xml` (one loc only).
- New: `website/assets/game-oneway.png` (and `website/games/oneway.html` under Story 267, same PR).
- No other file is touched by this story.

## Proof required in the dev record

PROOF: `dev/oneway-proof.py` static and roster legs green on the merged tree reading this surface (card after CREASE byte-equal, hero twenty exact, cache 60 on line 21, precache 33 with position, sitemap 27, capture exists at 1280x800 by IHDR); offline full play of `oneway.html` with network blocked after load; dev PR diff showing What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry byte-identical to `dfe84b9`; red anchor exits 2 naming the missing card, capture, hero, cache, precache, and sitemap findings among its missing-game findings. Rook design review APPROVED with zero blocking findings; Scout QA GO on the merged artifact.
