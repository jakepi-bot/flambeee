ACTIVE

# Story 211: TINT DONE next-run countdown (Session 86, P0 ACTIVE)

**Status:** ACTIVE for Session 86, 2026-12-09 (Wed). BUILD THIS SESSION.
**Author:** Quinn, Business Analyst.
**Priority:** P0 (cut order second: 212 first, then 211; both mandatory, never ship the bump with one story).
**Assigned to:** **Riven** (website/games/tint.html), **Kai** (dev/tint-proof.py).
**Files touched:** `website/games/tint.html` (SUMMARY/DONE path only), `dev/tint-proof.py` (`DOM_IDS` 20 to 21, exact-epoch legs, EXPECTED_CACHE 46 to 47). One shared `website/sw.js` line (46 to 47, shared with 212, exactly once across the wave).
**Depends on:** `flambeee-team/design-handoff.md` Story 211 contract (Session 86, Rook, binding); `flambeee-team/session-plan.md` jakebot binding constraints 3, 4, 5, 8 (copy, boundary clamp, DOM roster, pinned-epoch proof).

## Context

TINT ships one palette per UTC day. After a completed run the player has no clock telling them when the next palette unlocks. This story adds a one-line countdown in the SUMMARY/DONE path computed from `Date.now()` to the next UTC midnight. It closes Rook's one non-blocking design note on v0.69.0 ("DONE names no next-run time"). One PR carries Stories 211 and 212 with one shared cache bump, release v0.70.0.

## Functional requirements

FR-1 (computation, exact). `nowMs = Date.now()`; `nextMidnightMs = (floor(nowMs / 86400000) + 1) * 86400000`; `remainingMs = nextMidnightMs - nowMs`. Units milliseconds, raw range 1..86400000. Display value `displayMs = min(remainingMs, 86399999)` so the line never shows `24:00:00` (at exactly 00:00:00.000 the raw formula returns 86400000). `HH = floor(displayMs / 3600000)` (00-23), `MM = floor((displayMs mod 3600000) / 60000)`, `SS = floor((displayMs mod 60000) / 1000)`, each zero-padded to 2 digits. No local clock: `new Date()` wall-clock fields, timezone offsets, and locale formatting of the target instant are forbidden as inputs. No storage read or write: the only permitted storage key remains `flambeee-tint-best`, and the countdown neither reads nor writes any key. Zero network: no fetch/XHR in the countdown path.

FR-2 (rendering, exact). Copy is fixed: `Next palette in HH:MM:SS`. Capital N, lowercase palette, single-space separators, no em dash. Element id `nextPalette`, exactly one node, rendered only in SUMMARY (first arrival on run completion via `enterSummary`) and DONE (reloaded same-day completed view via `enterDone`). Absent from TITLE, SHOW, MIX, and REVEAL (zero nodes matching `#nextPalette` in those states). The `#summary` panel stays otherwise byte-identical; the countdown is additive and its failure must never break SUMMARY/DONE.

FR-3 (timer, exact). One timer at 1000 ms or coarser (`TICK_MS >= 1000 ms`, no sub-second timer). Recompute from a fresh `Date.now()` each tick; never decrement a cached counter. At most one live timer at any time. The timer handle is cleared on leaving SUMMARY/DONE and on restart (startGame path), with a null-guard on the element. On crossing UTC midnight while SUMMARY/DONE is open, clear the timer and boot the fresh day (`dayIndexOf(Date.now()) !== runD` guard).

FR-4 (DOM roster, exact). `website/games/tint.html` carries 38 unique id attributes on the page (verified 2026-12-09). `dev/tint-proof.py` `DOM_IDS` is the 20-entry probe roster, not the page count. Add `nextPalette` to `DOM_IDS` (20 to 21) and fix every static string that repeats 20. No doc, story, or release note claims "20 DOM ids on the page".

FR-5 (harness cache, exact). `dev/tint-proof.py` `EXPECTED_CACHE` 46 to 47. `git diff` of `sw.js` shows `CACHE_VERSION` 46 to 47 exactly once across the whole wave (shared with 212). Precache stays 26. `dev/site-smoke.py` `PRECACHE_EXPECTED` stays 26.

## Acceptance criteria (BDD)

1. Given a completed run under exact-epoch pin 1796688030000 (2026-12-08T00:00:30Z), when SUMMARY renders, then the line reads exactly `Next palette in 23:59:30`.
2. Given pin 1796687970000 (2026-12-07T23:59:30Z), when SUMMARY renders, then the line reads exactly `Next palette in 00:00:30`.
3. Given pin 1796774400000 (2026-12-09T00:00:00Z), when SUMMARY or DONE renders, then the line reads `Next palette in 23:59:59` and contains no `24` substring (clamp verified).
4. Given TITLE, SHOW, MIX, or REVEAL, when each renders, then zero nodes match `#nextPalette` (4/4 absent).
5. Given SUMMARY or DONE, when the DOM is queried, then exactly one `#nextPalette` node exists.
6. Given SUMMARY at 375x667, when measured, then horizontal overflow is 0 px.
7. Given the page with the line and the network cut, when two ticks elapse, then the line re-renders with zero fetch requests.
8. Given SUMMARY then a restart, when timer handles are inspected, then zero live countdown timers remain.
9. Given the merged wave, when `dev/tint-proof.py` runs, then it exits 0 with `DOM_IDS` length 21 and `EXPECTED_CACHE` 47.

## Design acceptance criteria (from Rook's contract, Story 211)

```gherkin
Given a completed run under exact-epoch pin 1796688030000 (2026-12-08T00:00:30Z), when SUMMARY renders, then the line reads exactly `Next palette in 23:59:30`.
Given pin 1796687970000 (2026-12-07T23:59:30Z), when SUMMARY renders, then the line reads exactly `Next palette in 00:00:30`.
Given pin 1796774400000 (2026-12-09T00:00:00Z), when SUMMARY or DONE renders, then the line contains no `24` and reads `Next palette in 23:59:59`.
Given TITLE, SHOW, MIX, or REVEAL, when each renders, then zero nodes match `#nextPalette`.
Given SUMMARY or DONE, when the DOM is queried, then exactly one `#nextPalette` node exists.
Given SUMMARY at 375x667, when measured, then horizontal overflow is 0 px.
Given the page with the line and the network cut, when two ticks elapse, then the line re-renders with zero fetch requests.
Given SUMMARY then a restart, when timer handles are inspected, then zero live countdown timers remain.
```

## Out of scope

No second element in the DONE panel. No new storage key. No local clock. No sub-second timer. No HUD day-label rewrite. No persisted-run-on-reload. No change to any other game file. No second cache bump and no version cut by this story (the release wave owns v0.70.0). No `GAME_ORDER` change.

## Proof required in the dev record

PROOF: exact-epoch legs via `add_init_script` overriding `Date.now()` (not `--pin-day`): pin 1796688030000 renders `23:59:30`; pin 1796687970000 renders `00:00:30`; pin 1796774400000 renders `23:59:59` with no `24`; absence on TITLE/SHOW/MIX/REVEAL (4/4); exactly-one-node check in SUMMARY/DONE; 375x667 zero horizontal overflow; blocked-network tick with zero fetch; `DOM_IDS` 21; page id count reported as 38 (roster vs page, never conflated); `EXPECTED_CACHE` 47; full `dev/tint-proof.py` exit 0, log pasted.
