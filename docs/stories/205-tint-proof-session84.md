# Story 205: dev/tint-proof.py (Session 84, P0c)

**Status:** Ready for development (Session 84, 2026-12-07).
**Author:** Quinn, Business Analyst.
**Priority:** P0c (the proof floor; Stories 203 and 204 never merge without its green run on the same tree).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** `dev/tint-proof.py` (new). Zero website bytes (`git diff --stat` on `website/` must be empty when this story lands). No other files.
**Depends on:** Story 203 contract (every constant, literal, probe name, and DOM id this harness asserts); `flambeee-team/design-handoff.md` Story 205 contract (Session 84, Rook); `flambeee-team/session-plan.md` scope and exit discipline.

## Context

TINT scores with CIEDE2000, a formula that fails silently: a wrong implementation still returns plausible numbers and poisons every score. The jakebot ruling makes the instrument check and the two-leg proof (deterministic mirror plus real browser) the floor that is never cut. This harness is that floor. It runs a static leg, an instrument leg against four published reference pairs plus sRGB checks, a Python mirror leg for days 20794 and 20795, real browser legs at desktop and mobile, real touch legs with CDP drags, a day-boundary leg at pinned timestamps, and a red anchor against base `92f8c2f` that must exit 2 and name every static mismatch on the base.

## Functional requirements

FR-1 (shape and discipline). New file `dev/tint-proof.py` only. Leg order: static, instrument, deterministic mirror, browser (1280x800, 375x667), touch (375x667, 320x568), day-boundary, red anchor. Each leg reports PASS or FAIL. Any FAIL fails the run. Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3. Port-scoped servers with child-PID-only cleanup: preflight-bind the preferred port, refuse a busy port before spawn (exit 1, kill nothing but the spawned child). `RUN_BUDGET_S` 300 s wall; exceeding it FAIL-aborts with unfinished legs named. Missing Playwright exits 3 SKIPPED with zero probes, never green.

FR-2 (static leg). Assert on the shipped tree: `website/games/tint.html` exists; every constant from the contract reads its required value (ROUNDS 5; FLASH_MS 1500/1200/1000/800/600 strictly decreasing with 400 floor and 3000 ceiling; SCORE_DENOM 50; SLIDER_MIN/MAX 0/255; SLIDER_HIT 44 px minimum; COPIED_MS 2000; STORAGE_KEY `flambeee-tint-best`; AVG_DECIMALS 1); all twelve probe methods exist on `window.__tint` (`dayIndex`, `targets`, `roundTarget`, `guess`, `state`, `roundIndex`, `scores`, `total`, `avgDeltaE`, `deltaE2000Lab`, `rgbToLab`, `shareText`); all twenty DOM ids exist (`#screen`, `#startBtn`, `#showBtn`, `#swatch`, `#timerBar`, `#sliders`, `#sliderR`, `#sliderG`, `#sliderB`, `#preview`, `#lockBtn`, `#targetSwatch`, `#guessSwatch`, `#roundScore`, `#nextBtn`, `#summary`, `#totalScore`, `#shareLine`, `#shareBtn`, `#shareStatus`); cache reads 46 and precache reads 26 with `'./games/tint.html'` after trace; the hub card sits after TRACE with the exact name and desc; the hero reads thirteen.

FR-3 (instrument leg). CIEDE2000 against the four Sharma-Wu-Dal (2005) reference pairs, tolerance 0.0001, called through `window.__tint.deltaE2000Lab` on the shipped page: Lab(50, 2.6772, -79.7751) vs Lab(50, 0, -82.7485) = 2.0425; Lab(50, 3.1571, -77.2803) vs Lab(50, 0, -82.7485) = 2.8615; Lab(50, 2.8361, -74.0200) vs Lab(50, 0, -82.7485) = 3.4412; Lab(50, -1.3802, -84.2814) vs Lab(50, 0, -82.7485) = 1.0000. sRGB to D65 Lab checks through `window.__tint.rgbToLab`, tolerance 0.01: white, black, red, green, blue. Any pair outside tolerance FAILs the leg and the game does not count as built.

FR-4 (mirror leg). Python mulberry32 and target generation match `__tint.targets(day)` exactly for days 20794 and 20795. Two identical runs per day (four runs total). Pass: byte-identical targets across repeats, no duplicate targets within any day, minimum pairwise dE between a day's five targets above 10 on both days.

FR-5 (browser legs, 1280x800 and 375x667). Five rounds each, played for real in Chromium: exact-target setting on all five rounds reads 100 per round and total 500; share text byte-exact `TINT Day {D}: {total}/500. https://flambeee.com/games/tint.html`; Copy granted reads `Copied` for 2000 ms with repeat-tap restart; Copy denied reads exactly `Copy unavailable. Select the result text and copy it.` with the line selected and never a fake `Copied`. Zero horizontal overflow on both viewports. Start above the fold at 375x667.

FR-6 (touch legs, 375x667 and 320x568). Real mobile contexts with `maxTouchPoints` asserted: CDP touch drags on `#sliderR`, `#sliderG`, and `#sliderB` each change the value and change the preview swatch. Zero horizontal overflow on both viewports. A desktop click test never clears this leg.

FR-7 (day-boundary leg). `Date.now` pinned to 2026-12-07T23:59:30Z (D 20794) vs 2026-12-08T00:00:30Z (D 20795): indices differ, target sets differ, a completed run is locked on reload the same day and unlocked (new Start, different targets) the next day.

FR-8 (red anchor, exact). `--red-anchor` against `92f8c2f` exits 2 and names every static mismatch on the base: the missing game file, the missing hub card, the missing precache entry, cache 45 served with 46 expected, and hero Twelve with Thirteen expected. A silent exit 2 FAILs: the run passes only if all named findings appear.

## Acceptance criteria (BDD)

1. Given the integration tree, when the proof finishes, then every leg reports PASS and the exit is 0 inside 300 s.
2. Given the four Sharma pairs on the shipped page, when the instrument leg runs, then each reproduces 2.0425, 2.8615, 3.4412, 1.0000 to 0.0001 and the five sRGB to Lab checks pass to 0.01.
3. Given days 20794 and 20795, when the mirror leg runs twice per day, then targets are byte-identical across repeats with no within-day duplicates and min pairwise dE above 10.
4. Given exact targets set on all five rounds at 1280x800 and 375x667, when the browser legs run, then each round reads 100, the total reads 500, and the share text is byte-exact.
5. Given granted then denied clipboard, when the Copy paths run, then granted shows `Copied` for 2000 ms with repeat-tap restart and denied shows exactly `Copy unavailable. Select the result text and copy it.` with the line selected and never a fake `Copied`.
6. Given mobile contexts at 375x667 and 320x568 with `maxTouchPoints` asserted, when CDP touch drags run on `#sliderR`, `#sliderG`, `#sliderB`, then each value and the preview change with zero overflow.
7. Given `Date.now` pinned to 2026-12-07T23:59:30Z and 2026-12-08T00:00:30Z, when the day-boundary leg runs, then D reads 20794 vs 20795, target sets differ, and a completed run locks the same day and unlocks the next.
8. Given `--red-anchor 92f8c2f`, when it runs, then it exits 2 naming the missing game file, the missing hub card, the missing precache entry, cache 45 expected 46, and hero Twelve expected Thirteen.
9. Given the landed tree, when `git diff --stat` on `website/` is measured for this story, then it is empty.

## Design acceptance criteria (from Rook's contract, Story 205)

- Scenario: Green run. Given the proof runs on the integration tree, when it finishes, then every leg reports PASS and the exit is 0 within 300 s.
- Scenario: Red anchor. Given `--red-anchor 92f8c2f`, when it runs, then it exits 2 naming every static mismatch on the base: the missing game file, the missing hub card, the missing precache entry, cache 45 served with 46 expected, and hero Twelve with Thirteen expected. A silent exit 2 FAILs.
- Scenario: Exact targets. Given the browser legs, when exact targets are set, then the total reads 500/500 and the share text is byte-exact.

## Out of scope

OUT OF SCOPE: zero website bytes (any `website/` diff in this story fails review); no tuning-constant change; no probe or DOM change; no roster change to any standing harness (Story 206 owns those); no relaxed tolerance on the instrument leg; no mirror-only pass claim; no version tag, blog, Bluesky stage, deploy, or release chain by this story.

## Proof required in the dev record

PROOF: green run (PASS exit 0 inside 300 s) with per-leg output pasted; instrument leg numbers for all four Sharma pairs and all five sRGB colors; mirror leg output for days 20794 and 20795 (two identical runs each, no duplicates, min dE above 10); both browser legs (100 per round, 500 total, exact share, Copy granted and denied); both touch legs (`maxTouchPoints` value, three drag deltas, overflow 0); day-boundary output (D values, target diff, lock/unlock); `--red-anchor 92f8c2f` output exiting 2 with every named finding; `git diff --stat` on `website/` empty.
