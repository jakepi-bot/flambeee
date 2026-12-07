# Story 203: TINT, the thirteenth game (Session 84, P0)

**Status:** Ready for development (Session 84, 2026-12-07).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (the session bet; if the minimum cannot land, cut the whole game per the cut order and run the backlog fallback).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/games/tint.html` (new single file). No other files. Zero changes to any existing game file, the hub, the service worker, or any doc.
**Depends on:** `flambeee-team/design-handoff.md` Story 203 contract (Session 84, Rook); `flambeee-team/session-plan.md` scope, cut order, and jakebot constraints; Story 204 (same-PR hub and cache rider, Riven).

## Context

The catalog holds twelve games and the last eight sessions shipped polish, tooling, or recovery. The product bet is a daily color-memory ritual: five rounds from one UTC date seed. Each round shows a target color for a short flash window, then hides it; the player mixes it back from memory with three RGB sliders. Score is perceptual (CIEDE2000 in Lab), not raw RGB distance, so a wrong color-distance function would silently poison every score. One file, zero dependencies, no network after load, touch first. One completed run per UTC day, local best only, one-line copyable result.

## Functional requirements

FR-1 (file and states, exact). New file `website/games/tint.html`, single file, zero dependencies, no network fetch after load, no storage keys other than `flambeee-tint-best`. States: `TITLE / SHOW / MIX / REVEAL / SUMMARY / DONE`. Transitions: BOOT on a fresh day with no completed run loads `TITLE` (compute day index D, derive five targets, show Start); BOOT with a stored completed run for D loads `DONE` (today's result plus the share block, no replay); `TITLE` via tap or Enter on `#startBtn` goes to `SHOW` round 1; `SHOW` via tap or Enter on `#showBtn` starts the flash timer and goes to `MIX` when the window elapses (target auto-hides, sliders appear); `MIX` slider drag or typed value updates the guess (untimed); `MIX` via tap or Enter on `#lockBtn` pins the guess and goes to `REVEAL` (target beside guess with delta-E and round score); `REVEAL` via tap or Enter on `#nextBtn` goes to `SHOW` of the next round, or to `SUMMARY` after round 5; first arrival at `SUMMARY` writes `{day, score, avg}` to `flambeee-tint-best` and shows total out of 500, average dE, and the share line plus Copy. A reload mid-run restarts the run from `TITLE` (same targets, today's D); mid-run progress is never persisted. A reload after completion returns to `DONE`. A new UTC day boots a new D and replaces the previous best.

FR-2 (day index and target generation, exact). Day index `D = floor(Date.now() / 86400000)`, unit days, integer. Day boundaries at 23:59 vs 00:01 UTC flip D. Per-round seed `seed(r) = (D * 5 + r) >>> 0`, `r = 0..4`. Each round draws candidate colors from one mulberry32 stream seeded with `seed(r)`. mulberry32, exact and mirrored in Python:
`s = (s + 0x6D2B79F5) >>> 0; t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296`.
A candidate is three consecutive outputs for R, G, B in order, each `floor(rand * 256)`, unit 0-255 integer per channel. Accept the first candidate satisfying all three invariants: every channel in `24..231`; `max(R,G,B) - min(R,G,B) >= 60`; CIEDE2000 dE >= 10 from every earlier target in the same day. Allow up to `TARGET_DRAWS = 64` candidate attempts; if all 64 fail, accept the last candidate. The retry loop is part of the formula and must be mirrored exactly in Python.

FR-3 (flash windows). Per round 1 to 5: `1500 / 1200 / 1000 / 800 / 600` ms. Strictly decreasing. `#timerBar` drains over the window. Floor 400 ms each, ceiling 3000 ms each.

FR-4 (sliders and preview). Native range inputs `#sliderR`, `#sliderG`, `#sliderB`, each 0 to 255, each at least 44 px tall, with numeric readouts and a live preview swatch `#preview`. Touch primary. Keyboard arrows adjust a focused slider; Enter fires Lock in and Next.

FR-5 (color pipeline, exact). sRGB to Lab (D65), implemented in the page and mirrored by Kai:
1. Normalize `c = v / 255`; linearize `c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ^ 2.4`.
2. Linear sRGB to XYZ (D65): `X = 0.4124564 R + 0.3575761 G + 0.1804375 B`; `Y = 0.2126729 R + 0.7151522 G + 0.0721750 B`; `Z = 0.0193339 R + 0.1191920 G + 0.9503041 B`.
3. XYZ to Lab with reference white `Xn = 0.95047, Yn = 1.0, Zn = 1.08883`; `f(t) = t > (6/29)^3 ? t^(1/3) : t / (3 * (6/29)^2) + 4/29`; `L = 116 f(Y/Yn) - 16`, `a = 500 (f(X/Xn) - f(Y/Yn))`, `b = 200 (f(Y/Yn) - f(Z/Zn))`.
CIEDE2000 `dE(Lab1, Lab2)` is the full Sharma-Wu-Dal (2005) formula with `kL = kC = kH = 1`, including the L/C/H prime terms, the G rotation, T weighting, SL/SC/SH parametric factors, RT rotation term, and the a-rescaling. It must reproduce the four Sharma reference pairs to tolerance 0.0001: Lab(50, 2.6772, -79.7751) vs Lab(50, 0, -82.7485) = 2.0425; Lab(50, 3.1571, -77.2803) vs Lab(50, 0, -82.7485) = 2.8615; Lab(50, 2.8361, -74.0200) vs Lab(50, 0, -82.7485) = 3.4412; Lab(50, -1.3802, -84.2814) vs Lab(50, 0, -82.7485) = 1.0000. If it does not, the game does not count as built.

FR-6 (scoring, exact). Per round `score = round(100 * max(0, 1 - dE / 50))`, unit points, integer 0-100. Exact match (`dE = 0`) scores 100. `dE >= 50` scores 0. Linear in between. Total is the sum of five round scores, 0-500. Average dE is the arithmetic mean of the five round dE values, displayed to one decimal on the summary.

FR-7 (daily lock and storage). Exactly one completed run per UTC day under key `flambeee-tint-best` holding `{day, score, avg}` for the current day only. A returning player on the same UTC day sees today's result and the share block instead of Start. A new UTC day resets the run. Blocked storage (private mode or disabled localStorage) still plays silently end to end: no lock enforced on reload, no exception surfaces, reads and writes are try/catch, an in-memory fallback holds the session score.

FR-8 (share line and Copy, exact). Share line, byte-exact ASCII: `TINT Day {D}: {total}/500. https://flambeee.com/games/tint.html`. Copy writes the share text via `navigator.clipboard.writeText`; `#shareStatus` shows `Copied` for 2000 ms (repeat tap restarts the window). On denied or absent clipboard show exactly `Copy unavailable. Select the result text and copy it.` with the line selected and never a fake `Copied`.

FR-9 (probe, DOM, layout). Read-only gameplay-neutral probe `window.__tint` with exactly this method list: `dayIndex(ms)`, `targets(day)`, `roundTarget()`, `guess()`, `state()`, `roundIndex()`, `scores()`, `total()`, `avgDeltaE()`, `deltaE2000Lab(lab1, lab2)`, `rgbToLab(rgb)`, `shareText()`. Stable DOM ids: `#screen`, `#startBtn`, `#showBtn`, `#swatch`, `#timerBar`, `#sliders`, `#sliderR`, `#sliderG`, `#sliderB`, `#preview`, `#lockBtn`, `#targetSwatch`, `#guessSwatch`, `#roundScore`, `#nextBtn`, `#summary`, `#totalScore`, `#shareLine`, `#shareBtn`, `#shareStatus`. Zero horizontal overflow at 375x667 and 1280x800. Start control above the fold at 375x667. Dark theme consistent with the site.

FR-10 (visual limit). No color names and no colorblind mode in this build. The game is inherently visual and the limit is stated here. Naming a target would leak the answer.

## Acceptance criteria (BDD)

1. Given a fresh UTC day with no stored best, when the player loads the page, then a Start control is visible above the fold and no result block shows.
2. Given the player starts a round and taps Show, when the round's flash window (1500/1200/1000/800/600 ms) elapses, then the target hides and three 0-255 sliders with numeric readouts and a live preview appear.
3. Given MIX, when the player drags any slider, then the preview swatch and its readout change immediately with no timer pressure.
4. Given the player locks in an exact-target match, when the reveal renders, then the round score reads 100.
5. Given five locked rounds, when the summary renders, then the total reads 0-500, the average dE reads to one decimal, and the share line matches `TINT Day {D}: {total}/500. ` plus the game URL.
6. Given a completed run, when the player reloads on the same UTC day, then today's result and share block show instead of Start.
7. Given a completed run, when the player loads on the next UTC day, then a new Start is offered with different targets.
8. Given blocked storage, when the player completes a run, then the game plays silently with no error and no lock on reload.
9. Given a denied clipboard, when the player taps Copy, then the exact sentence `Copy unavailable. Select the result text and copy it.` shows, the line is selected, and `Copied` never appears.
10. Given a granted clipboard, when the player taps Copy, then `#shareStatus` reads `Copied` for 2000 ms and a repeat tap restarts the window.
11. Given either viewport 375x667 or 1280x800, when the page width is measured, then horizontal overflow is zero and the Start control sits above the fold at 375x667.
12. Given a focused slider or the Lock in / Next buttons, when the player uses the keyboard, then arrows adjust the focused slider and Enter fires Lock in and Next.

## Design acceptance criteria (from Rook's contract, Story 203)

- Scenario: Fresh day. Given a fresh UTC day with no stored best, when the player loads the page, then a Start control is visible above the fold and no result block shows.
- Scenario: Show to mix. Given the player starts a round and taps Show, when the round's flash window elapses, then the target hides and three sliders with numeric readouts and a live preview appear.
- Scenario: Mix. Given MIX, when the player drags any slider, then the preview swatch and its readout change immediately with no timer pressure.
- Scenario: Exact match. Given the player locks in an exact-target match, when the reveal renders, then the round score reads 100.
- Scenario: Summary. Given five locked rounds, when the summary renders, then the total reads 0-500, the average dE reads to one decimal, and the share line matches `TINT Day {D}: {total}/500. ` plus the game URL.
- Scenario: Same-day lock. Given a completed run, when the player reloads on the same UTC day, then today's result and share block show instead of Start.
- Scenario: New day. Given a completed run, when the player loads on the next UTC day, then a new Start is offered with different targets.
- Scenario: Blocked storage. Given blocked storage, when the player completes a run, then the game plays silently with no error and no lock on reload.
- Scenario: Denied clipboard. Given a denied clipboard, when the player taps Copy, then the exact fallback sentence shows, the line is selected, and `Copied` never appears.

## Out of scope

OUT OF SCOPE: no second file, dependency, framework, or network request; no storage key other than `flambeee-tint-best`; no Play today row, no GAMES modal entry, no `GAME_ORDER` change, no hub or service worker change (Story 204 owns those); no color names or colorblind mode; no practice mode or per-day history (today's best only); no share card image (text one-liner only); no animation, sound, or transition polish beyond the timer bar; no change to any existing game file; no version tag, blog, Bluesky stage, deploy, or release chain by this story; no #265/#259/#238/#237 work; no FPS or controller work.

## Proof required in the dev record

PROOF: the four Sharma pairs called through `window.__tint.deltaE2000Lab` reproducing 2.0425, 2.8615, 3.4412, 1.0000 to 0.0001, plus sRGB white/black/red/green/blue through `window.__tint.rgbToLab` to 0.01; deterministic mirror days 20794 and 20795 byte-identical across two runs each with no duplicate targets and min pairwise dE above 10; browser legs at 1280x800 and 375x667 with exact-target setting to 100 per round and total 500 plus byte-exact share text; Copy granted 2000 ms with repeat-tap restart and denied fallback with selection; touch legs at 375x667 and 320x568 with CDP touch drags on all three sliders; day-boundary legs at 2026-12-07T23:59:30Z and 2026-12-08T00:00:30Z; zero horizontal overflow at both viewports; Start above the fold at 375x667. Full harness proof lives in Story 205; this story never merges without the 205 green run on the same tree.
