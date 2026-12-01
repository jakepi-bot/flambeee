# Story 184: All twelve game cards carry real screenshots (Session 78, P0)

**Status:** Ready for development (Session 78, 2026-12-01).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (the front door; cut first per the session plan).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/index.html` (six glyph cards swapped for shot cards, alt text, no other content change); `website/sw.js` (`CACHE_VERSION` 39 to 40, exactly one line); new `dev/capture-hub-shots.py` (deterministic capture script); four new assets `website/assets/game-saltline.png`, `website/assets/game-empty-hands.png`, `website/assets/game-lightfare.png`, `website/assets/game-trace.png`; per-game artifact log (path named in the dev record).
**Depends on:** `flambeee-team/design-handoff.md` Story 184 contract (Session 78, Rook); `flambeee-team/session-plan.md` cut order and jakebot binding constraints 2 (live capture, never faked) and 7 (the harness is the deliverable); red-anchor base `3f18607`; Story 187 as assertion only, never as an edit from this story; decision 002 (GAME_ORDER stays out of rotation debate, byte-identical).

## Context

A first-time visitor judges the product on the game grid. Six cards show real screenshots (`wordfire`, `minesweeper`, `simon`, `2048`, `cinder`, `afterglow`) and six show bare glyphs (`echo-rounds`, `typewreck`, `saltline`, `empty-hands`, `lightfare`, `trace`), so the arcade reads half-finished at the exact place trust is formed. Two of the six missing shots already exist as 1280x800 modal assets (`game-echo-rounds.png`, `game-typewreck.png`); the other four do not exist and must be captured live from the running game files. If a real game will not capture cleanly, its glyph card stays and the gap is flagged open by slug. Unknown beats invented.

## Functional requirements

FR-1 (twelve shot cards). After this story, `#games` renders exactly 12 `<img class="game-shot">` elements (one per game card) and exactly 0 `.game-icon` elements inside `#games`, barring the named open-flag exception in FR-7. Every card keeps its exact base name, description, Play link, and order. `GAME_ORDER` (6 entries) is byte-identical to base `3f18607`.

FR-2 (reuse, no re-capture). `game-echo-rounds.png` and `game-typewreck.png` are reused as-is at their existing 1280x800 size. They are not re-captured, resized, or cropped.

FR-3 (live capture of the four missing shots). `saltline`, `empty-hands`, `lightfare`, and `trace` are captured live from the real game files (`website/games/saltline.html`, `website/games/empty-hands.html`, `website/games/lightfare.html`, `website/games/trace.html`) at fixed viewport 1280x800, full-viewport PNG, no board-region crop. The stale `dev/capture-game-shots.py` path (old paths, 4 games, 460 px crop) is retired and is not used. Fixed scripted states per the contract: saltline RUN on a real dealt seed fixed in the script, at least tick 20 reached with the sea visibly off center; empty-hands RUN on the boot-dealt level-1 board after exactly one legal end gift; lightfare RUN on hand-authored level 1 after one full-board look reveal completes with the halo visible; trace RUN on a fixed UTC day pinned in the script (day index recorded in the artifact log) after forge with the stitched corridor visible and the player at START. New committed script `dev/capture-hub-shots.py` with `CAPTURE_VIEWPORT_W` 1280 px, `CAPTURE_VIEWPORT_H` 800 px, `CAPTURE_SETTLE_MS` 1500 ms (range 500 to 5000), `CAPTURE_RUNS_PER_GAME` 2 runs (range 2 to 3). Expected PNG band 10,000 to 200,000 bytes each (existing six span 11,154 to 96,334 bytes; echo is 59,704 bytes at 1280x800); a file outside the band is inspected, not auto-rejected. A blank or 0-byte capture is rejected, retried once, then flagged OPEN.

FR-4 (alt text). All 12 card images carry non-empty alt text (`alt_length >= 1` character each). New alts follow the existing pattern (subject plus visible detail, plain words, no emoji, no em dash).

FR-5 (cache line). `CACHE_VERSION` 39 to 40 in `website/sw.js`, exactly one line changed. `PRECACHE_URLS` stays at 25 entries, unchanged (images stay network-only by design; Story 186 owns the offline path). No image asset is added to the precache list.

FR-6 (determinism double-run). Two consecutive runs of the same game produce byte-identical files where the game is deterministic (empty-hands, lightfare, trace static states), or visually equivalent same-state files where the game is animated (saltline: same dealt seed, wave phase may differ, equality judged by reviewer not by hash). Any mismatch is re-run once; a second mismatch flags the game OPEN, never a cropped or composite fake. Per-game artifact log rows: exactly 4 rows (one per captured slug), each naming slug, source file, fixed state, seed or day index, viewport 1280x800, output bytes, and capture timestamp.

FR-7 (open-flag Plan B). Per game that will not capture cleanly: keep its `.game-icon` glyph card, flag the slug OPEN in the handoff and in the story file, ship the remaining captures. The Story 187 harness asserts 12 shots OR (shots plus named open flags with glyphs only for those slugs); an unnamed glyph is a FAIL. If all four captures fail, this story ships nothing and the six glyph cards stay; the session reports the hub half-finished rather than shipping fakes.

FR-8 (layout and overflow). Card image slot geometry is unchanged: `.game-shot` fills card width up to `max-width: 220 px`, `aspect-ratio: 4 / 3`, `object-fit: cover`. At V1 375x667 and V2 1280x800 every card image has rect width > 0 and height > 0 with `naturalWidth > 0`, and document width equals viewport width exactly (375/375, 1280/1280; 0 px overflow). No modal entry is added, no Play link changes, no GOTW implication, no reordering.

## Acceptance criteria (BDD, plain language)

1. Given the hub open in a browser at desktop size, when I count the game cards, then I see 12 cards and every card shows a real game screenshot, not an icon.
2. Given any game card, when I read its name, description, and Play link, then they match the previous version word for word and the cards appear in the same order.
3. Given a visitor using a screen reader, when each card image is read, then every one of the 12 images has a text description.
4. Given the four newly captured screenshots, when I ask where each came from, then the capture log names the real game file, the exact game moment, the screen size 1280x800, and the file size for each of the four.
5. Given the hub open on a phone-sized screen and on a desktop screen, when I check the page width, then nothing scrolls sideways on either.
6. Given a game that refuses to photograph cleanly, when the work is submitted, then its old icon card stays in place, the gap is named openly by game name, and no invented or placeholder picture ships in its place.

## Design acceptance criteria (from Rook's contract, Story 184 section h, observable only)

- Given the hub served from the repo tree at V2, when all 12 game cards are counted, then 12 `<img class="game-shot">` elements render inside `#games` and 0 `.game-icon` elements render inside `#games`.
- Given the hub at V1, when each card image is inspected, then every image has `naturalWidth > 0`, rect height > 0, and non-empty alt text.
- Given any game card, when its name, description and Play href are read, then they match the base strings exactly and the card order matches the base order.
- Given the four new PNG files on disk, when their provenance is checked, then each has one artifact-log row naming the real game file, the fixed state, the seed or day index, viewport 1280x800, and byte size.
- Given the served hub at both viewports, when document width is measured, then it equals viewport width with 0 px horizontal overflow.
- Given the `GAMES` modal map and `GAME_ORDER`, when the modal and Game of the Week are exercised, then no new modal entry exists, `GAME_ORDER` is byte-identical, and the GOTW card still resolves to one of the six rotation games.

## Out of scope

OUT OF SCOPE: no new game, no new app, no FPS content, no daily challenge, no controller work, no GOTW admission, no `GAME_ORDER` change, no reordering, no description or Play-link edits, no new modal entry, no precache-list change (stays 25 entries), no offline fallback (Story 186 owns it), no image synthesis or mockups, no em dash or emoji in new user-facing copy; no change to `dev/echo-fps-proof.py`, `dev/echo-touch-proof.py`, `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron; no version tag, blog, Bluesky stage, website deploy, or release chain by this story.

## Proof required in the dev record

PROOF: side-by-side card inventory before (6 shots + 6 named glyph slugs) and after (12 shots, or shots plus named open flags); per-game artifact log with exactly 4 rows (slug, source file, fixed state, seed or day index, 1280x800, bytes, timestamp); double-run determinism result per game (byte-identical or reviewer-judged equivalent, plus any retry/OPEN outcome); 12/12 `naturalWidth > 0` and 12/12 non-empty alt checks at both viewports; 12/12 name/desc/href/order matches against base; document width 375/375 and 1280/1280; `GAME_ORDER` byte-identical diff; `sw.js` one-line `CACHE_VERSION` 40 diff with precache count 25 before and after; `CACHE_VERSION` served-vs-repo match note for the release wave.
