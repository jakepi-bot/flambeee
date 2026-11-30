# Story 182: Echo Rounds play counter (Session 77, P2, cut first)

**Status:** Ready for development (Session 77, 2026-11-30).
**Author:** Quinn, Business Analyst.
**Priority:** P2 (instrumentation; cut first and entire if the wave runs short).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/games/echo-rounds.html` (counter trio + one HUD line + one hook call) plus the Story 181 stats row that already reads this key, plus one appended section 12 in `docs/play-counter-pattern.md`. Same single cache bump as 180/181 (`website/sw.js` `CACHE_VERSION` 38 to 39). No other files.
**Depends on:** `flambeee-team/design-handoff.md` Section 3 (Session 77), `docs/play-counter-pattern.md` (snippet and rules), Story 181 (hub stats row), and session-plan.md cut order; jakebot ruling A (Session 77 Echo Rounds parity day).

## Context

Every shipped counter game persists a per-browser play count the hub detail view can surface, and Echo Rounds persists nothing. Without this story the new Story 181 detail view can only ever show its empty state. This story adds the standard counter trio (helpers, one HUD line, one hook call) exactly per the pattern doc. It is instrumentation, not parity: if the wave runs short, cut this story first and entire, and the detail view keeps the existing empty state honestly.

## Functional requirements

FR-1 (counting unit). One play equals one entry into `startRun()` in `website/games/echo-rounds.html`, the single function that resets score and enters play. Exactly one `bumpPlays()` call site, inside `startRun()`. Restart counts: R, Space/Enter, canvas click/tap, pad A, and PLAY AGAIN all route through `startRun()` and each counts. Page load, reload, tab restore, and boot render never count.

FR-2 (never count mid-run). TRANSITION advance (`advanceTransition()`), `fire()`, WIN, LOSE, and return flows never count; the run was counted at its start. `?ammo=` / `?time=` instrumented starts count as plays (real run starts through the same hook); harness authors must reset or account for the counter on instrumented legs.

FR-3 (helpers and cap). Helpers `playsMem`, `sanitizePlays`, `loadPlays`, `renderPlays`, `bumpPlays` match pattern-doc section 2 exactly, changing only the key slug and element id. Key `flambeee-echo-plays`, cap `COUNT_CAP` 9007199254740991: `plays_new = min(plays_old + 1, 9007199254740991)`, never wraps. Sanitizer accepts plain numbers and plain numeric strings that are non-negative integers within cap; anything else (bad JSON, float, non-numeric string, null, negative, over-cap) resets to 0. Load and write wrapped in try/catch; blocked storage stays silent with in-memory P incrementing and rendering for the session.

FR-4 (display). One persistent HUD item inside `.hud`, outside any overlay the canvas draws: visible line reads exactly `Plays on this browser: N`, always rendered including 0 on a first visit. Boot loads via `loadPlays()` then renders once; `renderPlays()` runs only on boot and after `bumpPlays()`. No plays line on canvas overlays or the summary panel, no cross-device wording.

FR-5 (pattern doc). Append Echo instance as section 12 of `docs/play-counter-pattern.md` after section 11 (key, hook `startRun()`, display `#plays`, cache bump 38 to 39, checklist rows).

FR-6 (cut rule). If cut: revert the game-file counter lines and the pattern-doc section, keep the Story 181 entry with `formatStats` returning null at 0. The detail view then shows `Play your first round to see your stats here` until a later wave re-adds the counter. Never ship a hardcoded plays number or a hub-side write.

## Acceptance criteria (BDD, contract-verbatim where numbers/copy are concerned)

1. Given plays at N on this browser, when the player starts a run from TITLE, then the HUD reads `Plays on this browser: N+1`.
2. Given a finished run counted at its start, when the player presses PLAY AGAIN and then fires 3 shots and advances one room, then the counter rises by exactly 1 for the restart and 0 for the shots and the advance.
3. Given a fresh browser with no stored key, when the page boots, then the HUD reads `Plays on this browser: 0`.
4. Given storage blocked, when the player starts a run, then the HUD still renders `Plays on this browser: 1` with no error shown.
5. Given a corrupt stored value (bad JSON, float, negative, or over-cap), when the page boots, then the counter treats it as 0 and increments normally from there.

## Out of scope

OUT OF SCOPE: no second key, no per-day key, no save-schema change; no best score or wins row; no change to scoring, ammo, timer, or any tuning constant; no hub-side writes (`website/index.html` never calls setItem for this key); no network, no accounts, no cross-device wording; no new game, no new app, no FPS content, no controller work, no GOTW change, no version tag, no blog, no Bluesky, no deploy; no change to `dev/echo-fps-proof.py`, `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron.

## Proof required in the dev record

PROOF: browser boot at 0 renders `Plays on this browser: 0`; start-bump N to N+1 over 3 repeats; restart counts once while shots and room advance count 0; corrupt-value reset for bad JSON, float, negative, and over-cap shapes; blocked-storage silent increment with no error; hub modal flips from the empty state to the Plays row at N = 1; `CACHE_VERSION` 39 on both sides.

## Notes

Normative source is contract Section 3 (3.1 states/transitions, 3.2 formulas/units, 3.3 tuning table with key `flambeee-echo-plays` and cap 9007199254740991, 3.4 edge cases, 3.5 Plan B, 3.6 BDD, 3.7 determinism rationale) plus the pattern doc.
Cut order: this story cuts first and entire; nothing is faked in its absence. Same single cache bump as 180/181 when it ships.
