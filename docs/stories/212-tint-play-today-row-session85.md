ACTIVE

# Story 212: TINT as the fifth Play today row (Session 86, P0b ACTIVE)

**Status:** ACTIVE for Session 86, 2026-12-09 (Wed). BUILD THIS SESSION.
**Author:** Quinn, Business Analyst.
**Priority:** P0b (cut order first: 212 before 211; both mandatory, never ship the bump with one story).
**Assigned to:** **Riven** (website/index.html, website/sw.js), **Kai** (dev/daily-loop-proof.py, dev/hub-truth-proof.py, dev/site-smoke.py if needed).
**Files touched:** `website/index.html` (`DAILY_ORDER` append-only fifth entry plus `renderPlayToday`), `website/sw.js` (`CACHE_VERSION` 46 to 47, exactly one line, shared with 211), `dev/daily-loop-proof.py` (`HUB_ROWS` 4 to 5 with full identity checks and a red anchor), `dev/hub-truth-proof.py` (`CACHE_VERSION_EXPECTED` 46 to 47). `dev/site-smoke.py` checks cache dynamically; `PRECACHE_EXPECTED` stays 26.
**Depends on:** `flambeee-team/design-handoff.md` Story 212 contract (Session 86, Rook, binding); `flambeee-team/session-plan.md` jakebot binding constraints 1, 2, 6, 7 (one bump, grep gate, fixed row copy, harness file list); Story 211 (shares the single 46 to 47 bump in one PR).

## Context

The hub Play today (`DAILY_ORDER`) block holds four rows (cinder, wordfire, trace, afterglow). TINT is absent by the Session 84 decision. This story appends TINT as the fifth row after afterglow, finishing the daily-loop integration that Session 84 explicitly left out. One PR carries Stories 211 and 212 with one shared cache bump, release v0.70.0.

## Functional requirements

FR-1 (row, exact). Append-only. TINT appends after afterglow; the fixed order is cinder, wordfire, trace, afterglow, tint. No reorder, no insert in the middle, no removal, no CSS change, no markup change to the row template. Row identity is byte-exact: `key` `tint`, `name` `TINT daily mix`, `desc` `Five colors a day. Mix each one back from memory and score it.`, `playLink` `games/tint.html`. Row copy lives only in `DAILY_ORDER`.

FR-2 (render, exact). On hub load the Play today block renders five rows in the fixed order: cinder first, tint last. On reload the block renders the same five rows in the same order. `DAILY_ORDER.length = 5`, rendered `shown = 5`; the existing zero-rows-hide guard (`shown = 0` hides the block) is unchanged. On offline warm cache (post-bump service worker, cache 47) the TINT game page loads and plays with no network.

FR-3 (harness, exact). `dev/daily-loop-proof.py` `HUB_ROWS` 4 to 5 with exact identity checks (key, name, desc, playLink byte for byte) on all five rows. The red anchor (base without the TINT row) exits non-zero naming the missing fifth row. Every hardcoded 4-row assumption is replaced.

FR-4 (cache, exact). One `sw.js` line, `CACHE_VERSION` 46 to 47, shared with 211, exactly once across the wave. `PRECACHE_URLS.length` stays 26 (the TINT page entry is already present since Story 204). `dev/hub-truth-proof.py` `CACHE_VERSION_EXPECTED` 46 to 47 (line 88); `PRECACHE_EXPECTED` stays 26 (line 89). `dev/site-smoke.py` `PRECACHE_EXPECTED` stays 26 (line 33); it checks cache dynamically. `dev/tint-proof.py` `EXPECTED_CACHE` 46 to 47 (Story 211). The grep gate `grep -rn "= 46" dev/` (including `EXPECTED_CACHE = 46` and `CACHE_VERSION_EXPECTED = 46` variants) returns nothing after the bump. A second bump for the same wave is a FAIL of release hygiene.

## Acceptance criteria (BDD)

1. Given the hub loads, when the Play today block renders, then five rows appear in the fixed order cinder, wordfire, trace, afterglow, tint, with tint last.
2. Given the TINT row, when read, then key is `tint`, name is `TINT daily mix`, desc is `Five colors a day. Mix each one back from memory and score it.`, and the Play link targets `games/tint.html`.
3. Given a hub reload, when the block re-renders, then the same five rows appear in the same order.
4. Given the hub offline with a warm cache, when the player opens the TINT page from the row, then it loads and plays with no network.
5. Given the harness red anchor (base without the TINT row), when it runs, then it exits non-zero naming the missing fifth row.
6. Given the merged wave, when `sw.js` is diffed, then `CACHE_VERSION` moves 46 to 47 exactly once and precache stays 26.
7. Given the merged wave, when `dev/daily-loop-proof.py` runs, then it exits 0 with five rows and full identity; when `dev/hub-truth-proof.py` runs, then it exits 0 with cache 47, 13 games, 17 slots; when `dev/site-smoke.py` runs, then it exits 0 with 20 pages and served cache 47.

## Design acceptance criteria (from Rook's contract, Story 212)

```gherkin
Given the hub loads, when the Play today block renders, then five rows appear in the fixed order cinder, wordfire, trace, afterglow, tint, with tint last.
Given the TINT row, when read, then key is `tint`, name is `TINT daily mix`, desc is `Five colors a day. Mix each one back from memory and score it.`, and the Play link targets `games/tint.html`.
Given a hub reload, when the block re-renders, then the same five rows appear in the same order.
Given the hub offline with a warm cache, when the player opens the TINT page from the row, then it loads and plays with no network.
Given the harness red anchor (base without the TINT row), when it runs, then it exits non-zero naming the missing fifth row.
Given the merged wave, when `sw.js` is diffed, then `CACHE_VERSION` moves 46 to 47 exactly once and precache stays 26.
```

## Out of scope

No `GAME_ORDER` change (TINT stays out of the six-slot Game of the Week rotation; that is a separate design call). No reorder, no insert, no removal, no row art reflow. No new game, market-scan build, FPS, controller, or Apps work. No issue closures (#265, #238, #237 stay open). No version tag, blog, roadmap or What's New entry, Bluesky stage, deploy, or release chain by this story (the release wave owns v0.70.0).

## Proof required in the dev record

PROOF: `dev/daily-loop-proof.py` exit 0 with five rows in fixed order and exact identity checks on all five, plus red anchor exiting non-zero naming the missing fifth row; `dev/hub-truth-proof.py` exit 0 (cache 47, precache 26, 13 games, 17 offline slots, red anchor exit 2 unchanged); `dev/site-smoke.py --local` exit 0 (20 pages, served cache 47, precache 26); five-row render at desktop and 375x667 with zero horizontal overflow at 375x667; grep gate returning nothing; `sw.js` 46 to 47 exactly once shared with 211; logs pasted.
