# Story 181: Echo Rounds hub detail view (Session 77, P0b)

**Status:** Ready for development (Session 77, 2026-11-30).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (admission paperwork; entry must ship, screenshot asset may fall back to Plan B).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/index.html` only (one `GAMES.echo` entry plus one `else if` branch in the card-to-modal map at lines 1434-1440), plus the deterministic screenshot asset `website/assets/game-echo-rounds.png` at 1280x800, or Plan B below. Same PR and same single cache bump as 180 (`website/sw.js` `CACHE_VERSION` 38 to 39, one line). `GAME_ORDER` byte-identical. No other files.
**Depends on:** `flambeee-team/design-handoff.md` Section 2 (Session 77) and session-plan.md cut order; jakebot ruling A (Session 77 Echo Rounds parity day); prior decisions referenced and not reopened (GOTW rotation 002, FPS input gate 003, play counter pattern).

## Context

The hub cannot describe Echo Rounds: the card (lines 716-720, glyph, Play link `games/echo-rounds.html`) has no `GAMES` entry and no modal wiring, while 7 other games have detail entries fed through a hardcoded if/else chain on the play href. A phone player who just gained touch controls still has no way to learn the rules or see a local stat before committing. This story adds the `GAMES.echo` entry and the one map branch, inside the existing modal/stats surface only. Clearing 2 of 3 GOTW gates is not admission: nothing here promotes the game, rotates it, or reorders anything.

## Functional requirements

FR-1 (one entry, one branch). Add `GAMES.echo` mirroring the afterglow/typewreck entry shape, and exactly one new map branch: `else if (href === 'games/echo-rounds.html') gameKey = 'echo';`. Clicking the Echo card or its Play link opens the existing modal through the existing `openModal` path. No other branch is edited.

FR-2 (exact entry copy, normative, plain ASCII). Name `Echo Rounds`. Desc (verbatim card copy, 97 chars): `Fire light in a dark room. Only lit targets count, and firing reveals you. Now in first person.` Screenshot `assets/game-echo-rounds.png`, alt `Echo Rounds first-person dark room with lit echo cells, crosshair, and HUD`. Play link `games/echo-rounds.html`. Rules (6 lines, each at most 90 chars): `Three dark rooms, 15 echo cells: rooms hold 4, 5, and 6.` / `A shot clears only a target that is lit when you fire.` / `Every shot lights nearby cells and reveals you for 600 ms.` / `40 ammo and a 180 s clock cover the whole run.` / `Desktop: WASD moves, arrows or mouse look, F fires.` / `Phone: left stick moves, drag right side to look, FIRE shoots.` Stats: `getStats: { plays: readPlaysCount('flambeee-echo-plays') }`; `formatStats` returns null when plays is 0, else one row `Plays: N`. No best score, no wins row: the game persists nothing else.

FR-3 (honest stats). `getStats` reads only `flambeee-echo-plays` through the shared `readPlaysCount` helper and never writes. Corrupt values show as absent (0 / empty state) and are never repaired. If Story 182 is cut, the modal keeps the existing empty state `Play your first round to see your stats here` and nothing is faked.

FR-4 (screenshot or no image slot). Ship `assets/game-echo-rounds.png` at 1280x800 (matches the 960x600 canvas ratio, crops cleanly into the 4/3 modal slot with object-fit cover). Plan B: if the asset cannot ship in this wave, guard the two screenshot lines in `openModal` so a falsy `game.screenshot` hides the image element (`display = 'none'`, skip src/alt) instead of showing a broken icon. The modal never shows a broken-image icon under any branch. Proven at both viewports.

FR-5 (no promotion, no rotation change). `GAME_ORDER` stays byte-identical (6 entries, same order); `renderGameOfTheWeek` untouched; no entry, branch, or modal string names Game of the Week, rotation, or featuring for Echo Rounds. The hub makes no controller claim at all (decision 003 wording stands on the release side: controller support is new and unverified on physical hardware).

FR-6 (layout). Rules render as the existing list; stats through the existing `getStats`/`formatStats` pair. Long rules flow inside the existing modal scroll container; no new CSS. Overflow is 0 at 375x667 and 1280x800 with the modal open and closed.

FR-7 (cache bump). Same PR and same single cache bump as 180: `website/sw.js` `CACHE_VERSION` 38 to 39, exactly one line.

## Acceptance criteria (BDD, contract-verbatim where numbers/copy are concerned)

1. Given the hub with the Echo Rounds card visible, when the player clicks the card or its Play link, then the existing modal opens showing `Echo Rounds`, the verbatim card description, 6 rules, and a Play link to `games/echo-rounds.html`.
2. Given the Echo modal open at 375x667 and at 1280x800, when inspected, then either the 1280x800 screenshot renders with no stretch or no image element is visible, and a broken-image icon never appears.
3. Given a plays counter N on this browser, when the Echo modal opens, then N = 0 shows `Play your first round to see your stats here` and N > 0 shows exactly one stats row `Plays: N`.
4. Given the shipped index.html against base d2632b8, when compared, then `GAME_ORDER` is byte-identical with 6 entries in the same order, and no hub string names Game of the Week for Echo Rounds.
5. Given the shipped tree, when checked, then the modal stays inside the existing modal/stats surface with no new rotation width, no reordering, and no promotion language.

## Out of scope

OUT OF SCOPE: no `GAME_ORDER` change, no rotation width change, no reordering, no GOTW admission, no promotion language; no new game, no new app, no FPS content, no controller work, no version tag, no blog, no Bluesky, no deploy; no new CSS; no change to `dev/echo-fps-proof.py`, `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron.

## Proof required in the dev record

PROOF: browser modal opens from the Echo card at 375x667 and 1280x800 with exact title, verbatim desc, 6 rules, and Play link; screenshot renders unstretched or Plan B hides the image element with no broken icon at both viewports; stats show the empty state at N = 0 and exactly one Plays row at N > 0; `GAME_ORDER` byte-identical to base d2632b8; `CACHE_VERSION` 39 on both sides; zero horizontal overflow with the modal open and closed.

## Notes

Normative source is contract Section 2 (2.1 states/transitions with exact entry copy, 2.2 formulas/units, 2.3 tuning table, 2.4 edge cases, 2.5 Plan B, 2.6 BDD, 2.7 determinism rationale).
Cut order: the entry must ship; only the screenshot asset may fall back to Plan B (guard stays as permanent defensive behavior). Same PR and same single cache bump as 180.
Open question carried from Rook: who renders `assets/game-echo-rounds.png` at 1280x800 (Palette capture or Riven scripted capture); either is acceptable and Plan B covers its absence.
