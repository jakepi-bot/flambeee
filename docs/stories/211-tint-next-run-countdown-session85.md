DEFERRED

# Story 211: TINT DONE next-run countdown, SPEC ONLY (Session 85, P2 DEFERRED)

**Status:** DEFERRED, not built this session. NOT FOR THE DEV WAVE. Spec only, for the next content wave.
**Author:** Quinn, Business Analyst.
**Priority:** P2 DEFERRED (parked by the jakebot ruling: it forces a cache bump, which is a release artifact, so it waits and shares one bump with Story 212).
**Assigned to:** **Quinn** (docs; not for the dev wave, no code today).
**Files touched:** none today. Future build session touches `website/games/tint.html` only, plus one shared `website/sw.js` line (46 to 47, shared with 212, no second bump).
**Depends on:** `flambeee-team/design-handoff.md` Story 211 contract (Session 85, Rook); `flambeee-team/session-plan.md` scope (jakebot constraint 4: spec with `Date.now()` UTC midnight, no local clock, no new storage key, one element in SUMMARY/DONE).

## Context

TINT ships one palette per UTC day. After a completed run the player has no clock telling them when the next palette unlocks. The future fix is a one-line countdown in the SUMMARY/DONE path computed from `Date.now()` to the next UTC midnight. Nothing is built today: no shell asset changes, no cache bump, `sw.js` stays 46. This file is the binding spec the build session implements.

## Functional requirements (binding on the future build, not built today)

FR-1 (computation, exact). `nowMs = Date.now()`; `nextMidnightMs = (floor(nowMs / 86400000) + 1) * 86400000`; `remainingMs = nextMidnightMs - nowMs`. Unit milliseconds, range `1..86400000`. No local clock: `new Date()` wall-clock fields, timezone offsets, and locale formatting of the target instant are all forbidden as inputs. No storage read or write: the only permitted storage key remains `flambeee-tint-best`, and the countdown neither reads nor writes any key. Zero network.

FR-2 (rendering, exact). Exactly one element added in the SUMMARY/DONE path. States covered: `SUMMARY` (first arrival on run completion) and `DONE` (reloaded same-day completed view). The line never renders on TITLE, SHOW, MIX, or REVEAL. The DONE panel today holds `#summaryTitle, #totalScore, #avgLine, #shareLine, #shareBtn, #shareStatus` plus the `#summary` container; adding one element takes the stable DOM id count from 20 to 21, and the future story asserts that count. The element updates on a 1 s or coarser tick (tick `>= 1000` ms, no sub-second timers). On crossing midnight it must not corrupt the panel (worst case it reads `00h 00m` for one tick, then the fresh-day load takes over).

FR-3 (copy, recommended). Option A `Next palette in HH:MM:SS` (zero-padded, ticking each second) is recommended: unambiguous, trivially testable, no pluralization. Option B `Next palette in Xh Ym` is not recommended (coarse near the boundary, harder to pin under a minute). Option C `New color tomorrow` (static, no time) meets none of the timing acceptance below. Exact wording is left to the build-session contract; this table is the menu, not the decision.

## Acceptance criteria (BDD, product-observable; DEFERRED, not run today)

1. Given a completed run viewed under a clock pinned to 2026-12-08T00:00:30Z, when the SUMMARY renders, then the line shows the full 23h 59m window (option A: `23:59:30`).
2. Given a clock pinned to 2026-12-07T23:59:30Z, when the SUMMARY renders, then the line shows under a minute (option A: `00:00:30`).
3. Given TITLE, SHOW, MIX, or REVEAL, when each renders, then the countdown line is absent.
4. Given the SUMMARY at 375x667, when measured, then there is zero horizontal overflow.
5. Given the page with the line, when the network is cut, then the line still renders and ticks with no fetch.

## Design acceptance criteria (from Rook's contract, Story 211; DEFERRED, not run today)

- Scenario: Full window. Given a completed run under a clock pinned to 2026-12-08T00:00:30Z, when the SUMMARY renders, then the line shows the full 23h 59m window.
- Scenario: Boundary. Given a clock pinned to 2026-12-07T23:59:30Z, when the SUMMARY renders, then the line shows under a minute.
- Scenario: Absent elsewhere. Given TITLE, SHOW, MIX, or REVEAL, when each renders, then the countdown line is absent.
- Scenario: Layout. Given the SUMMARY at 375x667, when measured, then there is zero horizontal overflow.
- Scenario: Offline. Given the page with the line, when the network is cut, then the line still renders and ticks with no fetch.

## Out of scope (DO NOT BUILD)

DO NOT BUILD: no edit to `website/games/tint.html`, `website/sw.js`, or any file by any wave today. No second element, no new storage key, no local-clock input, no sub-second tick. No version tag, blog, roadmap or What's New entry, Bluesky stage, deploy, or release chain by this story. Implementing this spec today is out of scope; the mitigation is the DEFERRED first line of this file, NOT FOR THE DEV WAVE in the requirements handoff, and a cut order naming only 208/209/210. The future build session proves: two pinned-clock renders, the four-state absence check, the 375x667 overflow check, and DOM id count 21, with `sw.js` 46 to 47 shared with 212 in one bump.

## Proof required in the dev record (future build session, not today)

PROOF (deferred): two pinned-clock renders pasted (2026-12-08T00:00:30Z full window, 2026-12-07T23:59:30Z under a minute); TITLE/SHOW/MIX/REVEAL absence checks; 375x667 zero-overflow measurement; DOM id count 21; single shared cache bump 46 to 47.
