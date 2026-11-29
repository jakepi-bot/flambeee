# Story 177: TRACE shareable result line (Session 76, P0)

**Status:** Ready for development (Session 76, 2026-11-29).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (the loop; must ship).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/games/trace.html` only, plus the one-line `CACHE_VERSION` 37 to 38 bump in `website/sw.js` (shared with 178, single PR; precache entries byte-identical, trace.html is entry `./games/trace.html`). No other files.
**Depends on:** `flambeee-team/design-handoff.md` Section 1 (Session 76) and session-plan.md cut order; jakebot ruling B (session 76 daily-loop upgrade); prior decisions referenced and not reopened (derivation v2 decision 010, traversal input 008, quantization 007, GOTW rotation 002, play counter pattern, 80-move limit).

## Context

TRACE ships as one frame per UTC day but no game page on the site produces a copyable result, so the open, solve, share, close loop breaks at share. The end screen shows `EXIT REACHED` / `OUT OF MOVES` and `You brushed N% of your line.` and nothing that can leave the page. This story adds one compact result block inside `#endBlock` on both end states: the exact one-line result text plus a Copy button and a status line. Text derives only from values already on screen and always ends with the site URL.

## Functional requirements

FR-1 (end states frozen). WIN (`EXIT REACHED`) and LOSE (`OUT OF MOVES`) copy, HUD, play counter, ink budget, move limit, drawing, and all tuning constants stay byte-identical. This story adds one result block inside `#endBlock` with two elements: a readable result line (plain text node) and a Copy button plus a status line (`aria-live="polite"`, empty by default).
FR-2 (exact share templates). One line each, plain ASCII, no em dash, no emoji:
- WIN: `TRACE Day {D}: EXIT REACHED in {M} moves, {P}% brushed. https://flambeee.com/games/trace.html`
- LOSE: `TRACE Day {D}: OUT OF MOVES after 80 moves, {P}% brushed. https://flambeee.com/games/trace.html`
FR-3 (template variables). `D` [UTC days, integer] = `triple.D`, the run's pinned frame, never a fresh `dayIndexNow()` call on the copy path. `M` [move steps, 0..80] = `moves` at `endRun()`; on LOSE always 80 = `MOVE_LIMIT`. `P` [brushed percent, 0..100] = `pct` = round(100 * b / n) as displayed. `SHARE_URL` = `https://flambeee.com/games/trace.html` (37 chars). The URL literal lives only in the template builder; the hub never duplicates the share text.
FR-4 (character budget). `SHARE_CHAR_BUDGET` = 120 chars. Worst case today is the LOSE line at 5-digit D and 3-digit P: fixed 89 + 5 + 3 = 97; WIN worst case is 94. Anything over budget fails design review, never ships.
FR-5 (copy transitions). Press Copy with clipboard API available and granted: `navigator.clipboard.writeText(shareText)`; on resolve the status reads exactly `Copied` for `COPY_STATUS_MS` = 2000 ms, then clears. Button label never changes; game state, HUD, play counter, ink, moves, and best are untouched. Repeated taps are idempotent: each tap rebuilds the text from displayed values and restarts the timer; counts never increment; `walkAgain`/`newLine` behavior unchanged. Leaving the end screen (Walk again / New line / reload) clears the status line.
FR-6 (fallback, no fake success). Press Copy with the API missing or denied: no write is attempted twice, no success state ever shows; status reads exactly `Copy unavailable. Select the result text and copy it.` and the result text is exposed as a selectable field (selection range set, or a visible readonly field, Riven's call). The fallback persists until the next Copy press or state exit. Showing `Copied` on a rejected promise is the one blocking defect for this story.
FR-7 (pin rule). `triple.D` is pinned once per run at `enterDraw()` via `refreshDay()` (and at first load for the TITLE label). A copy taken just after UTC midnight agrees with the displayed `Day {D}` label by construction. A fresh `dayIndexNow()` inside the copy handler is a design defect.
FR-8 (edge cases). Blocked storage: share derives from in-memory displayed values only, no storage read on the copy path. Zero-brush or perfect-brush: P renders whatever `pct` shows (0 or 100), no special-casing. Old browser without clipboard API: same fallback path, no throw, page otherwise fully playable. Replay after WIN/LOSE (Walk again keeps frame, New line re-forges): the share block rebuilds from the new run's displayed values; stale text from the previous run must never persist.
FR-9 (cache bump). `website/sw.js` `CACHE_VERSION` 37 to 38, exactly one line, precache entries byte-identical. Same PR and same single bump as 178.

## Acceptance criteria (BDD, contract-verbatim where numbers/copy are concerned)

1. Given a TRACE day won with M moves and P percent shown, when the player presses Copy and the clipboard grants, then the status reads `Copied` for about 2 seconds and the pasted text equals `TRACE Day {D}: EXIT REACHED in {M} moves, {P}% brushed. https://flambeee.com/games/trace.html` with the displayed D, M, P.
2. Given a TRACE day lost at exactly 80 moves with P percent shown, when the player presses Copy and the clipboard grants, then the pasted text equals `TRACE Day {D}: OUT OF MOVES after 80 moves, {P}% brushed. https://flambeee.com/games/trace.html`.
3. Given the clipboard API denied or absent on the end screen, when the player presses Copy, then the status reads `Copy unavailable. Select the result text and copy it.`, `Copied` never appears, and the result text is selectable.
4. Given a run started before UTC midnight and copied after it, then the copied day number equals the displayed Day label (triple.D pin, never a fresh dayIndexNow on the copy path).
5. Given repeated Copy taps, when pressed again, then the timer restarts with no counter or state side effects.
6. Given blocked storage, when the player presses Copy, then the share text still builds from displayed values with no storage read.

## Out of scope

OUT OF SCOPE: no network, no accounts, no new storage key, no change to WIN/LOSE copy, HUD, play counter, ink, moves, drawing, or any tuning constant; no CSS outside the result block; the URL is bare clipboard text, never a clickable link on the page; no change to `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron.

## Proof required in the dev record

PROOF: browser WIN copy at 1280x800 and 375x667 with the pasted text byte-equal to the page's displayed D, M, P; browser LOSE copy at exactly 80 moves with the pasted text byte-equal to the lose template; denied-path run showing the exact fallback string with `Copied` never appearing (or the harness-recorded limit if headless cannot deny); midnight-pin static check (no fresh `dayIndexNow()` on the copy path); `CACHE_VERSION` 38 on both sides.

## Notes

Normative source is contract Section 1 (1.1 states/transitions with the triple.D pin, 1.2 formulas/units, 1.3 tuning table, 1.4 edge cases, 1.5 Plan B, 1.6 BDD, 1.7 determinism rationale) with reading choices 1-2 at the top (WIN `in {M} moves` vs LOSE `after 80 moves`; success `Copied` 2000 ms aria-live polite, failure `Copy unavailable. Select the result text and copy it.`).
Plan B: if `writeText` is unprovable in the harness browser, the product still ships the fallback as the normative denied-path UI and the harness records the limit loudly (SKIP 3 for that leg only, never a pass).
Stories 178 (hub surface) and 179 (proof harness) are in the same PR and cache bump; cut order puts 178 first and entire, then the 179 clipboard-denied leg, and this story must ship.
