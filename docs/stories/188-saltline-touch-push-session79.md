# Story 188: SALTLINE touch PUSH control (Session 79, P0)

**Status:** Ready for development (Session 79, 2026-12-02).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (the button is what makes the hub claim true today).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/games/saltline.html` (one real button, one binding, TITLE hint copy); `website/sw.js` (`CACHE_VERSION` 40 to 41, exactly one line). `PRECACHE_URLS` stays 25 entries byte-identical. No other file.
**Depends on:** `flambeee-team/design-handoff.md` Story 188 contract (Session 79, Rook); `flambeee-team/session-plan.md` scope and all ten jakebot binding constraints as assertions; red-anchor base `f20c9c3`; Story 189 red leg as the gate (the red log must exist before this merges); Story 190 docs rider lands in the same PR.

## Context

The hub says every game is touch-optimized. SALTLINE has no touch control: tap Start works, then in RUN there is no button and no pointer or touch listener, so the run plays itself for 60 ticks to a 0-push loss. Measured at 375x667 on base `f20c9c3`: after tap Start, `visible_buttons` is `[]`, a tap on the play area queues 0 pushes, front advances 6 to 4 over 3 ticks. This story adds the one missing writer to the existing flag and versions the shell so returning visitors receive it.

## Functional requirements

FR-1 (one real button, RUN only). Add exactly one `<button id="pushBtn" type="button">PUSH</button>` to `website/games/saltline.html`. Visible and enabled only when `state` is RUN. Hidden (not rendered or `hidden`, not focusable, not tappable, zero layout contribution, zero tab-order contribution) on TITLE, WIN, and LOSE. One event binding.

FR-2 (hit area 44x44). `#pushBtn` measures at least 44 wide and 44 tall in CSS px at both viewports, by `getBoundingClientRect().width >= 44` and `.height >= 44`. Measured at `scrollY = 0` after tapping Start. Only the new `#pushBtn` is sized by this story. Existing controls are recorded observations, never resized today: SALTLINE Start 131.8x37, Wordfire keys 32x42, Minesweeper cells 34x34, 2048 button 97.6x32, Afterglow Start 70.1x39, Typewreck Start 148.7x39, Cinder input 334.6x34.

FR-3 (one flag, two writers). The button sets `pushQueued = true` through the same flag the Space path writes. No call to `window.__saltline.push`. No new input abstraction. No second flag. No change to `doTick`, `TICK_MS` 600, `TICKS` 60, `P0` 6, `PMAX` 8, `GAIN_DIV` 6, `GAIN_CAP` 6, `PASSCAP` 8, `GUST_P` 0.40, `STORM_P` 0.08, `FAIR_TICKS` 8, or the keydown handler game logic. If the diff touches the tick loop or `doTick`, the contract is broken.

FR-4 (focus seam, exactly one push). With the button focused, one Space press must queue exactly one push, never two. Either guard is acceptable (blur after activation, or a listener guard that skips the Space write when the event target is the button); both together are also acceptable. Zero guards is a contract breach. Focused Enter yields exactly one push, starts no second run, throws nothing.

FR-5 (one tap is pushes +1 exactly). One tap on `#pushBtn` in RUN increments `pushes` by exactly 1 on the next consumed tick. Two taps inside one 600 ms tick window yield exactly 1 push for that tick (the existing at-most-one-push-per-tick rule absorbs the second). A tap never yields 0 or 2.

FR-6 (layout at both viewports). Viewport V1 375x667, viewport V2 320x568, both with touch emulation. The button rect does not intersect the `#sea` play-area rect or the `.hud` front/status rect at either viewport (intersection area 0 px^2). It lives in normal flow below the sea strip, inside or directly under `#panel`. Zero horizontal overflow at both viewports: `document.documentElement.scrollWidth` equals 375 and 320 respectively. Full RUN screen reachable with at most a short vertical scroll at 320x568; the button is above the fold or within one short scroll at `scrollY = 0` plus at most 200 px.

FR-7 (TITLE hint copy). The TITLE hint and the `.keys` line name the touch path in plain ASCII, no em dash, no emoji. The copy contains the word PUSH and states that tap and Space both push.

FR-8 (cache version, exactly one line). `website/sw.js` `CACHE_VERSION` 40 to 41 on exactly one line. `PRECACHE_URLS` stays 25 entries, byte-identical list. No other `sw.js` change.

FR-9 (Plan B). If the button cannot fit at 320x568 without overlap or overflow, in order: (1) compact the layout first (reduce `#panel` padding, HUD gap, and `.tagline` margin in the short-viewport flow only; never shrink the hit area below 44x44); (2) if still tight, move the button full-width below the sea strip (width 100 percent of `#screen`, height 48; still one button, still one binding); (3) a tap-anywhere-on-the-play-area second path is allowed only with the visible PUSH button still present as the affordance and still exactly one push per tap. A tap-anywhere path without the visible button is a different contract and is rejected.

## Acceptance criteria (BDD, plain language)

1. Given the SALTLINE page at 375x667 with touch input, when I tap Start and then tap the PUSH button once, then the run shows exactly 1 more push than before the tap, and the front, charge, and tick displays update on the next tick.
2. Given the SALTLINE page at 320x568 with touch input, when I tap Start, then the PUSH button is visible, at least 44 by 44 CSS px, does not overlap the sea strip or the Front status, and the page has no horizontal scrollbar.
3. Given the RUN screen with the PUSH button focused, when I press Space once, then exactly 1 push is queued, not 2.
4. Given a RUN in progress, when I tap PUSH twice within one tick interval, then the push count rises by exactly 1 for that tick.
5. Given the SALTLINE page, then no PUSH button is visible on TITLE; when I tap Start then the PUSH button appears; when the run ends then the PUSH button is gone and Again is offered.
6. Given TITLE, WIN, or LOSE, when the game is in any of those states, then the button is hidden, not focusable, and no tap can write the flag.
7. Given the shipped diff, when the frozen constants are compared against base `f20c9c3`, then `TICK_MS` 600, `TICKS` 60, `P0` 6, `PMAX` 8, `GAIN_DIV` 6, `GAIN_CAP` 6, `PASSCAP` 8, `GUST_P` 0.40, `STORM_P` 0.08, `FAIR_TICKS` 8, and the keydown handler game logic are byte-identical, and `CACHE_VERSION` moved 40 to 41 on exactly one line with `PRECACHE_URLS` at 25 entries.

## Design acceptance criteria (from Rook's contract, Story 188 section 188.8, observable only)

- Scenario: Phone player pushes back the sea. Given the SALTLINE page at 375x667 with touch input, when I tap Start and then tap the PUSH button once, then the run shows exactly 1 more push than before the tap, and the front, charge, and tick displays update on the next tick.
- Scenario: Short phone layout holds. Given the SALTLINE page at 320x568 with touch input, when I tap Start, then the PUSH button is visible, at least 44 by 44 CSS px, and it does not overlap the sea strip or the Front status, and the page has no horizontal scrollbar.
- Scenario: Focus seam holds at one push. Given the RUN screen with the PUSH button focused, when I press Space once, then exactly 1 push is queued, not 2.
- Scenario: Extra taps never double-push a tick. Given a RUN in progress, when I tap PUSH twice within one tick interval, then the push count rises by exactly 1 for that tick.
- Scenario: Button exists only in RUN. Given the SALTLINE page, then no PUSH button is visible on TITLE; when I tap Start then the PUSH button appears; when the run ends then the PUSH button is gone and Again is offered.

## Out of scope

OUT OF SCOPE: no change to `doTick`, `TICK_MS` 600, `TICKS` 60, `P0` 6, `PMAX` 8, `GAIN_DIV` 6, `GAIN_CAP` 6, `PASSCAP` 8, `GUST_P` 0.40, `STORM_P` 0.08, `FAIR_TICKS` 8, or the keydown handler game logic; no call to `window.__saltline.push`; no new input abstraction; no second flag; no change to `startRun`, `endRun`, or the `visibilitychange` pause path; no resizing of existing controls (SALTLINE Start 131.8x37, Wordfire keys 32x42, Minesweeper cells 34x34, 2048 button 97.6x32, Afterglow Start 70.1x39, Typewreck Start 148.7x39, Cinder input 334.6x34 are recorded observations); no hub copy change (the hub line stays as written and becomes true); no em dash or emoji in new user-facing copy; no change to any `dev/*` proof file, the poster, or any cron; no version tag, blog, Bluesky stage, website deploy, or release chain by this story.

## Proof required in the dev record

PROOF: real-browser tape at 375x667 and 320x568 (tap Start enters RUN, one PUSH tap yields pushes +1 exactly, focused Space yields +1 not +2, double tap in one tick yields +1, button hidden on TITLE/WIN/LOSE, rect at least 44x44 both viewports, zero rect intersection with sea and HUD both viewports, `scrollWidth` equals viewport width both viewports); frozen-constant diff against `f20c9c3` showing only `CACHE_VERSION` 40 to 41 on one line and `PRECACHE_URLS` at 25 byte-identical; TITLE hint copy quoted showing PUSH plus tap and Space in plain ASCII. Story 189 green leg on the fixed tree is the independent confirmation.
