# Story 260: FULCRUM hub card, capture, and cache (Session 100, P0b)

**Status:** Ready for development (Session 100, 2026-12-23).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 2).
**Priority:** P0b, user-visible.
**Assigned to:** **Riven** (frontend, website files). Riven owns every byte in this section: `website/index.html` (one new card plus the hero line), `website/sw.js` line 21 and the one precache insertion, `website/sitemap.xml`, and the capture PNG. Kai never edits these files; Story 261 verifies them.
**Files touched:** `website/index.html` (FULCRUM card after SLUICE + hero line), `website/sw.js` line 21 (`CACHE_VERSION` 57 to 58) and the one precache insertion only, `website/sitemap.xml` (one loc), `website/assets/game-fulcrum.png` (new). No `website/games/` file other than the new `fulcrum.html` of Story 259; no What's New edit in dev PRs. Same PR as Story 259.
**Depends on:** Story 259 (Riven, `website/games/fulcrum.html`); `flambeee-team/design-handoff.md` Session 100 section 2 (Rook, binding); base `11ac4bc` (release(session99)). Roster after this story: 18 games, 6 apps, 25 pages.

## Summary

The hub gains its eighteenth game card, its real capture, the eighteen hero, and the one-line cache bump that makes the new page ship. Placement is immediately after the SLUICE card inside the same `.game-grid`, same card structure as every shipped card (`img.game-shot`, `.game-name`, `.game-desc`, `a.play-btn`). No other card moves. No glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for FULCRUM. What's New is untouched in dev PRs; it moves to v0.77.0 in the release commit only (02:55 wave).

## Scope / functional requirements

FR-1 (hub card, exact, binding, contract section 2.1).

- Name: `FULCRUM`
- **Description:** `Five stones, hidden weights. Put any stones on each pan, weigh, and narrow the possible orders to one.` (contract-stated 109 characters; the harness asserts the exact string, not a measured length)
- Image alt: `FULCRUM balance screen showing five stones split across two pans with a weighing history`
- Play link: `games/fulcrum.html`
- Page title and meta (in `fulcrum.html` `<head>`, SLUICE shape): title `FULCRUM - Flambeee`, canonical `https://flambeee.com/games/fulcrum.html`, og:title `FULCRUM - Flambeee`, og:description identical to the card description, JSON-LD `VideoGame` name `FULCRUM - Flambeee` with the same description. Exactly the standing 7 head elements, nothing else.

No other card moves. No glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for FULCRUM.

FR-2 (capture, binding, contract section 2.1). `website/assets/game-fulcrum.png`: a real 1280x800 capture from the shipped game in RUN with stones on both pans and at least one history row visible (not in `PRECACHE_URLS`). IHDR must read 1280x800. Synthetic or drawn captures are forbidden (standing rule). The capture is network-only like every shipped game shot.

FR-3 (hero, cache, precache, sitemap, exact strings and counts, contract sections 2.1 and 2.2).

- Hub card appears after the SLUICE card (after line 788 `</div>` of the SLUICE card at base `11ac4bc`) as the eighteenth game card, twenty-fourth card overall (18 game cards + 6 app cards).
- Hero line (`website/index.html` line 682 at base): replace `Seventeen games, one arcade. All free, all in your browser.` with exactly `Eighteen games, one arcade. All free, all in your browser.` One line, nothing else on the line changes.
- `website/sw.js` line 21: `CACHE_VERSION` 57 to 58 on exactly one line. No other line of `sw.js` changes except the precache insertion below.
- `PRECACHE_URLS`: 30 to 31 entries; insert `./games/fulcrum.html` immediately after `./games/sluice.html` (line 54 at base, becomes second to last). Order otherwise byte-identical.
- `website/sitemap.xml`: 24 to 25 locs; insert `<url><loc>https://flambeee.com/games/fulcrum.html</loc></url>` immediately after the sluice loc line (line 19 at base).
- Roster after this story: 18 games, 6 apps, 25 pages, sitemap 25, cache 58, precache 31. Hub About counts are catalog-derived and need no authored number edit beyond the hero line and the new card (verify, do not hand-edit counts).
- What's New: untouched in dev PRs. It moves to v0.77.0 in the release commit only.

FR-4 (roster formulas and counts, binding, contract section 2.2).

```
GAMES = 18
APPS = 6 (unchanged)
PAGES = 1 + GAMES + APPS = 25
SITEMAP_LOCS = 25
CACHE_VERSION = 57 + 1 = 58 (one bump, one line, rides Story 260)
PRECACHE_ENTRIES = 30 + 1 = 31 (./games/fulcrum.html after ./games/sluice.html)
HERO = "Eighteen games, one arcade. All free, all in your browser."
VERSION = (0, 77, 0) for v0.77.0
```

Version heading regex `<h3>v(\d+)\.(\d+)\.(\d+)` must parse to (0, 77, 0) in repo after the release commit and served after deploy. Hub About counts are catalog-derived (count rendered cards); verify, do not hand-edit.

| Surface | At base `11ac4bc` | After Story 260 (dev PR) | After release commit |
|---|---|---|---|
| Games | 17 | 18 | 18 |
| Apps | 6 | 6 | 6 |
| Pages | 24 | 25 | 25 |
| Sitemap locs | 24 | 25 | 25 |
| Cache | 57 | 58 | 58 |
| Precache | 30 | 31 | 31 |
| Hero | Seventeen | Eighteen | Eighteen |
| What's New heading | v0.76.0 | v0.76.0 (unchanged in dev PR) | v0.77.0 |
| Version tuple | (0, 76, 0) | (0, 76, 0) | (0, 77, 0) |

FR-5 (tuning constants, binding table, contract section 2.4). These are contract literals, not tuning. Changing any of them is a story amendment, not a constant tweak.

| Name | Default | Min | Max | Location |
|---|---|---|---|---|
| `HERO_EIGHTEEN` | `Eighteen games, one arcade. All free, all in your browser.` | exact string | exact string | `website/index.html` hero paragraph (line 682 at base) |
| `CACHE_VERSION` | 58 | 58 | 58 | `website/sw.js` line 21 |
| `PRECACHE_URLS` length | 31 entries | 31 | 31 | `website/sw.js` |
| Card description | section 2.1 string | exact string | exact string | `website/index.html` FULCRUM card |
| Card alt | section 2.1 string | exact string | exact string | `website/index.html` FULCRUM card |

No player-felt formulas exist beyond the roster counts above (counts are unitless integers; cache version is a unitless integer bumped by exactly +1 per release that changes served bytes). Capture dimensions: 1280 px wide by 800 px tall (IHDR). Description length is contract-stated (109 characters; budget: at or under 110 characters so the card fits the standing card layout; the harness asserts the exact string, Story 261).

FR-6 (edge cases and Plan B, contract sections 2.5 and 2.6).

- **E260-1. Card inserted in the wrong position.** FAIL: the FULCRUM card must immediately follow the SLUICE card; Play link `games/fulcrum.html` resolves to the shipped file.
- **E260-2. Capture is not a real 1280x800 screenshot.** FAIL: IHDR dimensions asserted; capture taken from the shipped game in RUN (FR-2), never drawn or synthesized.
- **E260-3. Cache bumped twice or precache entry duplicated.** FAIL: exactly one `CACHE_VERSION` line at 58; `./games/fulcrum.html` appears exactly once, after `./games/sluice.html`.
- **E260-4. What's New edited in the dev PR.** FAIL: What's New stays v0.76.0 until the release commit (section 6 of the contract). A dev-PR What's New edit is a scope violation.
- **E260-5. `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today touched.** FAIL: zero diff outside the five Story 260 files (`fulcrum.html` new, `index.html`, `sw.js`, `sitemap.xml`, `game-fulcrum.png`).
- **E260-6. Hero count edited as a number without the card.** FAIL: hero eighteen and the eighteenth card land together; catalog-derived About counts follow automatically.

**Plan B:** (1) Capture falls back to a later dev-wave leg: if the RUN-state capture cannot be taken in the first pass (pan layout, history visibility), widen the capture moment to any RUN frame with both pans non-empty. IHDR 1280x800 and real-screenshot provenance never drop. Never ship a synthesized image, a TITLE-only capture, or a cropped capture. (2) Nothing else drops. Card, hero, cache, precache, and sitemap are one atomic roster move; landing half of them breaks every pin in Story 261. Never cut: the card position, the exact copy, the single-line cache bump, the precache/sitemap insertions, or the What's New freeze in the dev PR.

**Balance rationale (hub surface, contract section 2.7):** no gameplay numbers change in Story 260; the page bytes change (new game, new card), which is why the cache bump exists. Balance evidence is Story 259 FR-8, unchanged. Simulation plan for this story: static roster assertions only (Story 261): counts 18/6/25/25/58/31, card position, capture IHDR, hero string, zero `GAME_ORDER`/modal/`DAILY_ORDER` diff. Pass threshold: every static assertion exact; any miss is FAIL 1 in Story 261, never a hand-wave.

## BDD scenarios

**Scenario 1: Eighteen cards render in shipped order with FULCRUM after SLUICE.** Given the hub at 1280x800, when the games grid renders, then 18 game cards appear in shipped order with FULCRUM immediately after SLUICE, its description and alt text byte-equal to FR-1, and Play opens `games/fulcrum.html` with zero console errors and zero post-load network requests.

**Scenario 2: Hero reads eighteen exactly.** Given the hub hero, when read, then it reads exactly `Eighteen games, one arcade. All free, all in your browser.` The seventeen string appears nowhere in the served hub.

**Scenario 3: Cache, precache, and sitemap counts land by one line each.** Given the shipped tree, when `website/sw.js` line 21 is read, then `CACHE_VERSION = 58`, the precache list has 31 entries with `./games/fulcrum.html` immediately after `./games/sluice.html`, and the sitemap has 25 locs including the fulcrum loc after sluice.

**Scenario 4: Capture is real and sized.** Given `website/assets/game-fulcrum.png`, when its IHDR dimensions are read, then width is 1280 and height is 800, and the image was taken from the shipped `website/games/fulcrum.html` in RUN with stones on both pans and at least one history row visible. The capture is not in `PRECACHE_URLS`.

**Scenario 5: Game plays offline; hub capture may placeholder.** Given blocked network after load on `fulcrum.html`, then the game plays fully offline (the hub capture may placeholder offline by the shipped shared handler; the game may not).

**Scenario 6: Dev PR touches nothing else.** Given the dev PR diff, when inspected, then What's New (still v0.76.0), `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry are byte-identical to base `11ac4bc`; exactly one cache line changed in `sw.js` plus the one precache insertion; no other card moved.

## Acceptance criteria

- **AC-1.** Hub card after SLUICE with name `FULCRUM`, the description of FR-1 byte-equal, alt text byte-equal, image `assets/game-fulcrum.png`, Play link `games/fulcrum.html` with link text `Play`, inside the same `.game-grid` and card structure (`img.game-shot`, `.game-name`, `.game-desc`, `a.play-btn`). Head elements in `fulcrum.html` match FR-1 exactly (7 elements, exact strings).
- **AC-2.** Hero line replaced with exactly `Eighteen games, one arcade. All free, all in your browser.` on one line; nothing else on that line changes.
- **AC-3.** `website/sw.js` line 21 `CACHE_VERSION` 57 to 58, exactly one line changed there; `PRECACHE_URLS` 30 to 31 with `./games/fulcrum.html` immediately after `./games/sluice.html` and order otherwise byte-identical; no live cache-57 string remains in served bytes.
- **AC-4.** `website/sitemap.xml` 24 to 25 locs with `<url><loc>https://flambeee.com/games/fulcrum.html</loc></url>` immediately after the sluice loc line.
- **AC-5.** Capture `website/assets/game-fulcrum.png` is a real 1280x800 capture from the shipped game (RUN, stones on both pans, at least one history row visible), proven by IHDR; not synthesized, drawn, placeholder, TITLE-only, or cropped; not in `PRECACHE_URLS`.
- **AC-6.** Roster after this story: 18 games, 6 apps, 25 pages, sitemap 25, cache 58, precache 31. Hub About counts verified catalog-derived, never hand-edited.
- **AC-7.** What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry byte-identical to base `11ac4bc` in the dev PR. What's New moves to v0.77.0 in the release commit only.
- **AC-8.** Only the five owned files change: `website/games/fulcrum.html` (new, Story 259, same PR), `website/index.html` (card + hero), `website/sw.js` (line 21 + one precache insertion), `website/sitemap.xml` (one loc), `website/assets/game-fulcrum.png` (new). No other `website/` file, no `dev/`, no `docs/` byte.

## Design acceptance criteria (Rook, observable BDD, contract section 2.8, kept separate)

These are Rook's design acceptance criteria from contract section 2.8, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

- **260-D1:** Given the hub at base plus Story 260, when the games grid renders, then 18 game cards appear in order with FULCRUM immediately after SLUICE, and the hero reads exactly `Eighteen games, one arcade. All free, all in your browser.`
- **260-D2:** Given the FULCRUM card, when the player taps Play, then `games/fulcrum.html` loads at 1280x800 with zero console errors and zero post-load network requests.
- **260-D3:** Given the precache list, when inspected, then it holds 31 entries with `./games/fulcrum.html` immediately after `./games/sluice.html`, and `CACHE_VERSION` reads 58 on one line.
- **260-D4:** Given What's New in the dev PR, when read, then it still names v0.76.0. It names v0.77.0 only after the release commit (contract section 6).

## Plan B (binding, contract section 2.6)

(1) Capture falls back to a later dev-wave leg: widen the capture moment to any RUN frame with both pans non-empty; IHDR 1280x800 and real-screenshot provenance never drop. Never ship a synthesized image, a TITLE-only capture, or a cropped capture. (2) Nothing else drops. Card, hero, cache, precache, and sitemap are one atomic roster move. Never cut: the card position, the exact copy, the single-line cache bump, the precache/sitemap insertions, or the What's New freeze in the dev PR.

## Dependencies and collision notes

- Story 260 (Riven) owns `website/index.html` (FULCRUM card after SLUICE + hero line), `website/sw.js` line 21 (57 to 58) and the one precache insertion, `website/sitemap.xml` (one loc), `website/assets/game-fulcrum.png`. `website/sw.js` line 21 belongs to Story 260/Riven this session (single owner); Story 261 reads the bump, never writes it. Kai never edits these files.
- Story 259 (Riven, same PR) owns `website/games/fulcrum.html` only; the capture is taken from that shipped file after it freezes (E260-2).
- Merge order (contract section 3.4): Riven's Stories 259+260 PR (cache 58) merges before Kai's Story 261 PR (pins 58), exactly as PR #383 preceded PR #384 in Session 99.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing.

## Out of scope (explicit)

OUT OF SCOPE: no edit to any `website/games/` file beyond the new `fulcrum.html` (Story 259); no glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for FULCRUM; no What's New edit in dev PRs; no capture in `PRECACHE_URLS`; no new offline fallback code for FULCRUM; no `dev/` edit (Story 261), no `docs/` edit (Story 262); no hand-edited hub About counts; no change to the other 17 games, the 6 apps, FPS, controller, app, native, `src/`, cron, or config work; no distribution action; no traffic numbers before 2026-12-31; no hardware claim; no second cut.

## Files touched

- Modified: `website/index.html` (one new card after SLUICE + hero line only), `website/sw.js` (line 21 cache 57 to 58 + one precache insertion after `./games/sluice.html` only), `website/sitemap.xml` (one loc after sluice only).
- New: `website/assets/game-fulcrum.png` (and `website/games/fulcrum.html` under Story 259, same PR).
- No other file is touched by this story.

## Proof required in the dev record

PROOF: `dev/fulcrum-proof.py` static and roster legs green on the merged tree reading this surface (card after SLUICE byte-equal, hero eighteen exact, cache 58 on line 21, precache 31 with position, sitemap 25 with position, capture exists at 1280x800 by IHDR); offline full play of `fulcrum.html` with network blocked after load; dev PR diff showing What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry byte-identical to `11ac4bc`; red anchor `11ac4bc` exits 2 naming the missing card, capture, hero, cache, precache, and sitemap findings among its exactly 7. Rook design review APPROVED with zero blocking findings; Scout QA GO on the merged artifact.
