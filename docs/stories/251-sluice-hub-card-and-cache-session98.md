# Story 251: SLUICE hub card, capture, and cache (Session 98, P0b)

**Status:** Ready for development (Session 98, 2026-12-21).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 2).
**Priority:** P0b, user-visible.
**Assigned to:** **Riven** (frontend, website files). Riven owns every byte in this section: `website/index.html` (one new card plus the hero line), `website/sw.js` line 21 and the precache list, `website/sitemap.xml`, and the capture PNG. Kai never edits these files; Story 252 verifies them.
**Files touched:** `website/index.html` (SLUICE card after STOW + hero line), `website/sw.js` line 21 (`CACHE_VERSION` 56 to 57) and the one precache insertion only, `website/sitemap.xml` (one loc), `website/assets/game-sluice.png` (new). No `website/games/` file other than the new `sluice.html` of Story 250; no What's New edit in dev PRs.
**Depends on:** Story 250 (Riven, `website/games/sluice.html`); `flambeee-team/design-handoff.md` Session 98 section 2 (Rook, binding); base `479afd7` (Session 97 dev merges). Roster after this story: 17 games, 6 apps, 24 pages.

## Summary

The hub gains its seventeenth game card, its real capture, the seventeen hero, and the one-line cache bump that makes the new page ship. Placement is immediately after the STOW card (the 16th game card, currently the last card in `#games`), inside the same `.game-grid`, same card structure as every shipped card (`img.game-shot`, `.game-name`, `.game-desc`, `a.play-btn`). No other card moves. No glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for SLUICE. What's New is untouched in dev PRs; it moves to v0.76.0 in the Gate 2 release commit only (Gate 1 sets it to v0.75.1 first).

## Scope / functional requirements

FR-1 (hub card, exact, binding, contract section 2.1).

- Name: `SLUICE`
- Description (100 characters): `Four jugs in a row. Pour between neighbours, hit both marks, and spend every pour like it costs you.`
- Image: `assets/game-sluice.png`, alt text exactly: `SLUICE jug screen showing four neighbouring jugs with water levels, two target marks, and the pour buttons`
- Play link: `games/sluice.html`, link text `Play`.

No other card moves. No glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for SLUICE.

FR-2 (capture, binding, contract section 2.2). `website/assets/game-sluice.png`: a real 1280x800 viewport capture taken from the shipped `website/games/sluice.html` in RUN with a jug picked and both marks visible (1280x800 PNG, IHDR width 1280, height 800, proven by the harness reading `naturalWidth`). No synthesized, drawn, or placeholder image. The capture is network-only like every shipped game shot; it is not added to `PRECACHE_URLS`.

FR-3 (hero, cache, precache, sitemap, exact strings and counts, contract section 2.3).

- Hero line (`website/index.html`, games section head, currently line 682): replace `Sixteen games, one arcade. All free, all in your browser.` with exactly `Seventeen games, one arcade. All free, all in your browser.` One line, nothing else on the line changes.
- `website/sw.js` line 21: `CACHE_VERSION` 56 to 57 on exactly one line. No other line of `sw.js` changes except the precache insertion below.
- `PRECACHE_URLS`: 29 to 30 entries; insert `./games/sluice.html` immediately after `./games/stow.html` (currently the last entry; the inserted line takes the trailing position and `stow.html` gains its comma). Order otherwise byte-identical.
- `website/sitemap.xml`: 23 to 24 `<loc>` entries; insert `<url><loc>https://flambeee.com/games/sluice.html</loc></url>` on its own line immediately after the stow loc line and before the apps locs.
- Roster after this story: 17 games, 6 apps, 24 pages. Hub About counts are catalog-derived and need no authored number edit beyond the hero line and the new card (verify, do not hand-edit counts).
- What's New: untouched in dev PRs. It moves to v0.76.0 in the Gate 2 release commit only, with BLOG.md and the roadmap entry (02:55 wave). Gate 1 sets What's New to v0.75.1 first; Gate 2 then sets v0.76.0.

FR-4 (tuning constants, binding table, contract section 2.4).

| Name | Default | Min | Max | Single file location |
|---|---|---|---|---|
| `CACHE_VERSION` | 57 (was 56) | strictly increasing | - | `website/sw.js` line 21 |
| `PRECACHE_URLS` entries | 30 (was 29) | 30 | 30 | `website/sw.js` PRECACHE_URLS list |
| Sitemap `<loc>` entries | 24 (was 23) | 24 | 24 | `website/sitemap.xml` |
| Hero string | `Seventeen games, one arcade. All free, all in your browser.` | exact | exact | `website/index.html` games section head |
| Game count | 17 | 17 | 17 | `website/index.html` `#games` cards (derived) |
| Page count | 24 | 24 | 24 | sitemap locs; `dev/site-smoke.py PAGE_COUNT` (Story 252) |

FR-5 (edge cases C1-C4 and Plan B, contract section 2.5).

- **C1. Capture drift.** A capture taken before the final copy or layout change misrepresents the shipped game. The capture is retaken after the game file freezes, and Story 252 compares card, capture existence, and dimensions against the shipped tree.
- **C2. Precache position.** Inserting at any position other than immediately after `./games/stow.html` fails the byte-order gate in Story 252. The list is append-only in practice; treat position as part of the contract.
- **C3. Hero double-edit.** If Gate 1's release commit also touches the hero area, Gate 2's hero edit must still land exactly once with the exact string. Seventeen is the only sanctioned hero text after Gate 2.
- **C4. Offline image.** Offline, the hub fallback placeholder covers the missing screenshot by the shipped shared handler; no new fallback code is added for SLUICE.

**Plan B:** if the capture cannot be produced in-wave, Story 251 does not ship a stand-in: the card waits with the game (Gate 2 slips to Session 99 whole, per the ruling) rather than shipping a glyph or placeholder card. Never cut: the exact card copy, the 1280x800 real capture, the one-line cache bump, precache position, sitemap loc, or the hero string.

## BDD scenarios

**Scenario 1: Seventeen cards render in shipped order with SLUICE last.**
Given the hub at 1280x800, when the games grid renders, then 17 game cards appear in shipped order with SLUICE last, its description and alt text byte-equal to FR-1, and Play opens `games/sluice.html`.

**Scenario 2: Hero reads seventeen exactly.**
Given the hub hero, when read, then it reads exactly `Seventeen games, one arcade. All free, all in your browser.` The sixteen string appears nowhere in the served hub.

**Scenario 3: Cache, precache, and sitemap counts land by one line each.**
Given the shipped tree, when `website/sw.js` line 21 is read, then `CACHE_VERSION = 57`, the precache list has 30 entries with `./games/sluice.html` immediately after `./games/stow.html`, and the sitemap has 24 locs including the sluice loc after stow.

**Scenario 4: Capture is real and sized.**
Given `website/assets/game-sluice.png`, when its dimensions are read through the harness (`naturalWidth`), then width is 1280 and height is 800, and the image was taken from the shipped `website/games/sluice.html` in RUN with a jug picked and both marks visible. The capture is not in `PRECACHE_URLS`.

**Scenario 5: Game plays offline; hub capture may placeholder.**
Given blocked network after load on `sluice.html`, then the game plays fully offline (the hub capture may placeholder offline by the shipped shared handler; the game may not).

**Scenario 6: Dev PR touches nothing else.**
Given the dev PR diff, when inspected, then What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry are byte-identical to base `479afd7`; exactly one cache line changed in `sw.js` plus the one precache insertion; no other card moved.

## Acceptance criteria

- **AC-1.** Hub card after STOW with name `SLUICE`, the 100-character description of FR-1 byte-equal, alt text byte-equal, image `assets/game-sluice.png`, Play link `games/sluice.html` with link text `Play`, inside the same `.game-grid` and card structure (`img.game-shot`, `.game-name`, `.game-desc`, `a.play-btn`).
- **AC-2.** Hero line replaced with exactly `Seventeen games, one arcade. All free, all in your browser.` on one line; nothing else on that line changes.
- **AC-3.** `website/sw.js` line 21 `CACHE_VERSION` 56 to 57, exactly one line changed there; `PRECACHE_URLS` 29 to 30 with `./games/sluice.html` immediately after `./games/stow.html` and order otherwise byte-identical; no live cache-56 string remains in served bytes.
- **AC-4.** `website/sitemap.xml` 23 to 24 locs with `<url><loc>https://flambeee.com/games/sluice.html</loc></url>` on its own line immediately after the stow loc line and before the apps locs.
- **AC-5.** Capture `website/assets/game-sluice.png` is a real 1280x800 capture from the shipped game (RUN, jug picked, both marks visible), proven by `naturalWidth`; not synthesized, drawn, or placeholder; retaken after the game file freezes; not in `PRECACHE_URLS`.
- **AC-6.** Roster after this story: 17 games, 6 apps, 24 pages. Hub About counts verified catalog-derived, never hand-edited.
- **AC-7.** What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry byte-identical to base `479afd7` in the dev PR. What's New moves to v0.76.0 in the Gate 2 release commit only.
- **AC-8.** Only the four owned files change: `website/index.html` (card + hero), `website/sw.js` (line 21 + one precache insertion), `website/sitemap.xml` (one loc), `website/assets/game-sluice.png` (new). No other `website/` file, no `dev/`, no `docs/` byte.

## Design acceptance criteria (Rook, observable BDD, contract section 2.6, kept separate)

These are Rook's design acceptance criteria from contract section 2.6, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

- **AC251-1.** Given the hub at 1280x800, When the games grid renders, Then 17 game cards appear in shipped order with SLUICE last, its description and alt text byte-equal to section 2.1, and Play opens `games/sluice.html`.
- **AC251-2.** Given the hub hero, When read, Then it reads exactly `Seventeen games, one arcade. All free, all in your browser.`
- **AC251-3.** Given the shipped tree, When `website/sw.js` line 21 is read, Then `CACHE_VERSION = 57`, the precache list has 30 entries with `./games/sluice.html` immediately after `./games/stow.html`, and the sitemap has 24 locs including the sluice loc after stow.
- **AC251-4.** Given blocked network after load on `sluice.html`, Then the game plays fully offline (the hub capture may placeholder; the game may not).
- **AC251-5.** Given the dev PR diff, When inspected, Then What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry are byte-identical to base `479afd7`.

## Plan B (binding, contract section 2.5)

If the capture cannot be produced in-wave, Story 251 does not ship a stand-in: the card waits with the game (Gate 2 slips to Session 99 whole, per the ruling) rather than shipping a glyph or placeholder card. Never cut: the exact card copy, the 1280x800 real capture, the one-line cache bump, precache position, sitemap loc, or the hero string.

## Dependencies and collision notes

- Story 251 (Riven) owns `website/index.html` (SLUICE card after STOW + hero line), `website/sw.js` line 21 (56 to 57) and the one precache insertion, `website/sitemap.xml` (one loc), `website/assets/game-sluice.png`. `website/sw.js` line 21 belongs to Story 251/Riven this session (single owner); Story 252 reads the bump, never writes it. Kai never edits these files.
- Story 250 (Riven) owns `website/games/sluice.html` only; the capture is taken from that shipped file after it freezes (C1).
- Gate ordering: Gate 1 sets What's New to v0.75.1 in its release commit; Gate 2 sets v0.76.0. Dev PRs never touch What's New (C3).
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing.

## Out of scope (explicit)

OUT OF SCOPE: no edit to any `website/games/` file beyond the new `sluice.html` (Story 250); no glyph card, no modal entry, no `GAME_ORDER` change, no `DAILY_ORDER` change, no Play-today row for SLUICE; no What's New edit in dev PRs; no capture in `PRECACHE_URLS`; no new offline fallback code for SLUICE; no `dev/` edit (Story 252), no `docs/` edit (Story 253); no hand-edited hub About counts; no change to the other 16 games, the 6 apps, FPS, controller, app, native, `src/`, cron, or config work; no distribution action; no traffic-zero interpretation before 2026-12-31; no hardware claim; no combined release cut.

## Files touched

- Modified: `website/index.html` (one new card after STOW + hero line only), `website/sw.js` (line 21 cache 56 to 57 + one precache insertion after `./games/stow.html` only), `website/sitemap.xml` (one loc after stow only).
- New: `website/assets/game-sluice.png`.
- No other file is touched by this story.

## Proof required in the dev record

PROOF: `dev/sluice-proof.py` static and browser legs green on the merged tree reading this surface (card after STOW byte-equal, hero seventeen exact, cache 57 on line 21, precache 30 with position, sitemap 24 with position, capture exists at 1280x800 by `naturalWidth`); offline full play of `sluice.html` with network blocked after load; dev PR diff showing What's New, `GAME_ORDER`, `DAILY_ORDER`, Play today, and the modal registry byte-identical to `479afd7`; red anchor `479afd7` exits 2 naming the missing card, capture, hero, cache, precache, and sitemap findings among its exactly 7. Rook design review APPROVED with zero blocking findings; Scout QA GO on the merged artifact.
