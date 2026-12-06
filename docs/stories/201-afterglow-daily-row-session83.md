# Story 201: Afterglow joins the Play today block (Session 83, P0)

**Status:** Ready for development (Session 83, 2026-12-06).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (share-day closure; ships with 202 or not at all).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/index.html` (one `DAILY_ORDER` entry) plus exactly one line in `website/sw.js` (`CACHE_VERSION` 44 to 45). No other files.
**Depends on:** `flambeee-team/design-handoff.md` Story 201 contract (Session 83, Rook); `flambeee-team/session-plan.md` scope and cut order; jakebot ruling A (share day closure) with its binding constraints (tag order, red anchor, row identity, append after trace, one sw.js line, browser legs at 1280x800 and 375x667).

## Context

Session 82 merged the Cinder and Afterglow Copy-result lines (Stories 197-198, PRs #338/#339/#340) but never released; v0.68.0 ships that work plus the one recorded follow-up the share line exposed. Afterglow has a real daily mode (default-selected Daily with `#btn-daily` `aria-pressed="true"`, `dailySeedForDay(dayIndex)` on the shared UTC day index, `DAILY_STORAGE_KEY = 'flambeee-afterglow-daily-stats'`) and a share block, but the hub Play today block names only Cinder, Wordfire, TRACE. A player browsing the hub cannot see any of that. This story appends one data row to `DAILY_ORDER` to close that discoverability gap with zero mechanism: the existing renderer and the existing Play link pattern carry it.

## Functional requirements

FR-1 (insertion point, exact). Pre-change `website/index.html` line 1393: `var DAILY_ORDER = [` holds exactly three entries in fixed order cinder, wordfire, trace. Append one entry after the trace entry, inside the `DAILY_ORDER` array literal, before the closing `];`. Exact literal, verbatim:
`{ key: 'afterglow', name: 'Afterglow daily run', desc: 'One seeded field per UTC day. Clear levels, then copy your result.', playLink: 'games/afterglow.html' }`
Fixed order after landing: cinder, wordfire, trace, afterglow. No reorder of the existing three. No `GAME_ORDER` touch, no modal-map change, no Games/Apps nav change, no Afterglow game-file change.

FR-2 (existing rows frozen). The existing three rows are byte-identical after landing:
- cinder: name `Cinder daily quest`, desc `A new quest every UTC day. Fight, earn, and bank the bonus.`, playLink `games/cinder.html`
- wordfire: name `Wordfire daily word`, desc `One word a day. Guess it and keep your streak alive.`, playLink `games/wordfire.html`
- trace: name `TRACE daily frame`, desc computed `Day {D} via Math.floor(Date.now() / 86400000) + ': one frame per UTC day. Draw the walls, then walk out.'`, playLink `games/trace.html`
`renderPlayToday()` (below the array) is untouched: it builds rows only from `DAILY_ORDER`, hides only when zero rows resolve, never throws, rewrites `innerHTML` once at load. Any reorder or edit of the existing three rows fails review.

FR-3 (row copy budgets). `len(name) <= 24` characters; `len(desc) <= 72` characters with `{D}` counting 5 (TRACE only; Afterglow desc is a static literal). Afterglow literal measures: name `Afterglow daily run` = 19 characters; desc `One seeded field per UTC day. Clear levels, then copy your result.` = 66 characters. Both inside budget. Copy budgets carried, game file untouched: Afterglow share line against `AG_SHARE_CHAR_BUDGET` 120 characters; status window `COPY_STATUS_MS` = 2000 ms.

FR-4 (cache bump, one line). `website/sw.js` line 21: `var CACHE_VERSION = 44;` becomes `var CACHE_VERSION = 45;`. `CACHE_VERSION_new = CACHE_VERSION_old + 1 = 45`. `git diff main -- website/sw.js` must show exactly one changed line. `PRECACHE_URLS` holds 25 entries byte-identical including `./games/afterglow.html`; `len(PRECACHE_URLS) = 25` entries, unchanged. The bump lands in the same commit as the row (cached v44 shell shows three rows until v45 activates). Any second `website/sw.js` line fails review.

FR-5 (states). `FOUR-ROWS`: hub load with all four links resolvable; block renders four rows in fixed order cinder, wordfire, trace, afterglow, each with name, desc, and a Play link; `#playToday` visible. `DEGRADED`: an entry missing `playLink`, `name`, or `desc` is skipped by the existing `continue` guard; the block renders the remainder (unchanged renderer behavior; the contract requires all four to resolve on the shipped tree). `HIDDEN`: zero rows resolve; `#playToday` hidden (unchanged; not reachable on the shipped tree). Inputs: page load; UTC midnight (TRACE desc re-evaluates; Afterglow desc is static, no day call on the hub row); player taps a Play link and navigates (Afterglow daily mode is default-selected on the game page). Transitions: none between hub states on player action; navigation leaves the hub; midnight rollover never reorders rows.

FR-6 (edge cases). Blocked storage: hub rows read no storage; Afterglow daily stats failure is game-side try/catch (untouched); blocked storage changes nothing about the row. Midnight boundary: Afterglow hub desc is static (no date call); TRACE row re-evaluates with the same `Math.floor(Date.now() / 86400000)` the TRACE page pins. Zero-row hide: renderer hides only when zero rows resolve; unreachable on the shipped tree (four links on disk). Duplicate render: `renderPlayToday()` runs once at load and rewrites `innerHTML`; no append path, so no doubling. Small viewport: 375x667 renders four stacked rows in normal flow (`.play-today` is a flex column, so a fourth row is height, not layout); zero horizontal overflow required. No 320x568 hub leg per jakebot (game-page concern, not this block). Failure modes: any CSS/markup/renderer/`GAME_ORDER`/game-file change fails; a Play link not resolving on disk fails.

FR-7 (non-blocking rules). No new dependency; no new network request; no CSS of any kind to make the row fit; no change to hub copy on the existing three rows; no em dash or emoji in new user-facing copy; every touched page remains overflow-free at 375x667 and 1280x800; one cache bump lands exactly once; `PRECACHE_URLS` stays 25.

## Acceptance criteria (BDD, contract-verbatim where numbers/copy are concerned)

1. Given the hub with `DAILY_ORDER` holding cinder, wordfire, trace, afterglow at 1280x800 or 375x667, when the Play today block renders, then four rows appear in fixed order with the exact names, descs, and Play links, and each Play link resolves on disk.
2. Given the landed tree, when the existing three rows are diffed against main, then cinder, wordfire, and trace read byte-identical (no reorder, no copy edit).
3. Given the landed tree, when `website/sw.js` is diffed against main, then exactly one line changed (`CACHE_VERSION` 44 to 45) and `PRECACHE_URLS` stays 25 entries byte-identical with `./games/afterglow.html` present.
4. Given the hub at 1280x800 or 375x667, when the page width is measured, then four entries are visible, four Play links each return 200, and horizontal overflow is zero.
5. Given the hub TRACE row and the TRACE game page on the same UTC day, when both days are read, then the hub TRACE Day number equals the page Day label.
6. Given the Afterglow hub row, when the player follows its Play link, then `games/afterglow.html` loads with Daily selected by default and the daily label pinned to the UTC day index, with controls behaving exactly as before.

## Design acceptance criteria (from Rook's contract, Story 201 section 201.7, observable only)

- Scenario: Four rows render. Given the hub at 1280x800 or 375x667, when the Play today block renders, then four rows appear in order Cinder daily quest, Wordfire daily word, TRACE daily frame, Afterglow daily run, each with its Play link, and the existing three rows read byte-identical to before.
- Scenario: Afterglow Play link. Given the Afterglow hub row, when the player follows its Play link, then games/afterglow.html loads with Daily selected by default, the daily label pinned to the UTC day index, and controls behaving exactly as before.
- Scenario: TRACE day parity. Given the hub TRACE row and the TRACE game page on the same UTC day, when both days are read, then the hub TRACE Day number equals the page Day label.
- Scenario: Overflow and links. Given either viewport, when the page width is measured, then horizontal overflow is zero with four rows visible and four Play links each returning 200.

## Out of scope

OUT OF SCOPE: no CSS, markup, renderer, `GAME_ORDER`, modal-map, or Afterglow game-file change of any kind; no change to Cinder, Wordfire, or TRACE game files, their share blocks, storage keys, or the share-line pattern doc; no change to the hub Games/Apps sections or the service worker precache list; no em dash or emoji in new copy; no 320x568 hub leg; no version tag, blog, Bluesky stage, website deploy, or release chain by this story (the 02:55 release wave owns all of it); no #265/#259/#238/#237 work.

## Proof required in the dev record

PROOF: browser legs at 1280x800 and 375x667 showing four visible rows in order Cinder daily quest, Wordfire daily word, TRACE daily frame, Afterglow daily run, each with its Play link, with four Play links each returning 200, zero horizontal overflow, and hub TRACE Day equal to the page Day label; `git diff` showing the one appended `DAILY_ORDER` entry after trace with the exact literal `{ key: 'afterglow', name: 'Afterglow daily run', desc: 'One seeded field per UTC day. Clear levels, then copy your result.', playLink: 'games/afterglow.html' }` and the existing three rows byte-identical; `git diff main -- website/sw.js` showing exactly one changed line (`CACHE_VERSION` 44 to 45) with precache 25 byte-identical; green `dev/daily-loop-proof.py` four-row run (Story 202) required before this story merges; this story never merges without 202.
