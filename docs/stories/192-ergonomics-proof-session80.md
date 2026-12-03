# Story 192: Ergonomics proof harness (Session 80, P0b)

**Status:** Ready for development (Session 80, 2026-12-03).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (the test is the deliverable; the red log must exist before Story 191 merges; 191 and 192 ship together or not at all).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** new `dev/ergonomics-proof.py` only, plus committed logs under `dev/proof-logs/`. Zero website bytes: `git diff --stat` on `website/` is empty when this lands.
**Depends on:** `flambeee-team/design-handoff.md` Story 192 contract (Session 80, Rook); `flambeee-team/session-plan.md` scope and all five jakebot binding constraints as assertions; red-anchor base `176773c`; `docs/design-decisions/015-layout-bound-exceptions-session80.md` (accepted exception class); Story 152 exit discipline (PASS 0 / FAIL 1 / RED 2 / SKIP 3); Story 161 port ownership (busy port refuses before spawn, never kills other processes); Story 189 tap budgets as the mirror shape.

## Context

Yesterday's lesson was that a hand count lied (v0.63 "eleven of twelve"). Sizes must come from a test, and every resize must survive a real tap. This story builds the harness that proves in a real browser at both phone viewports that the five resized controls are truly 44x44, the two layout-bound classes sit at 44 on the short axis inside their measured ceilings, decorative cells are classified rather than failed, all 12 pages are overflow-free, and one real tap or typed input per resized control changes game state. It runs red against the base first, and only then goes green on the fixed tree. Without the red log this is a self-graded exam.

## Functional requirements

FR-1 (zero website bytes). New file `dev/ergonomics-proof.py` only. Committed artifacts are itself, the red log `dev/proof-logs/ergonomics-red-176773c.txt`, the green log `dev/proof-logs/ergonomics-green-<head>.txt` (committed after the fix lands), and per-page probe summaries under `dev/proof-logs/`. Scratch reruns may stay in `cache/scratch/`. It must NOT edit `dev/touch-parity-proof.py`; that harness stays the separate verb-regression gate and must still pass 28/28 on the merged tree.

FR-2 (matrix, real browser, touch contexts). Viewport V1 375x667 and viewport V2 320x568, both with a real touch context: `has_touch=True`, `is_mobile=True`, `navigator.maxTouchPoints > 0` asserted per touch context. No mouse-driven substitute, ever: a viewport whose context cannot assert `maxTouchPoints > 0` FAILs that leg. Every gameplay tap is a real `touchscreen.tap` or CDP `dispatchTouchEvent`. Declared control set per page, measured with `getBoundingClientRect`:

- SALTLINE `#startBtn` (+ `#againBtn` on the end screen, same class): TRUE-44, at least 44x44.
- 2048 `#restart` (+ Play Again under its own `.overlay button` rule): TRUE-44, at least 44x44.
- Afterglow `#btn-start` (+ Daily, Free play, Restart run): TRUE-44, at least 44x44.
- Typewreck `#startBtn` (+ 5 secondary buttons): TRUE-44, at least 44x44.
- Cinder `#promptInput`: TRUE-44, at least 44x44.
- Wordfire `.key` letters, `.key.wide`: LAYOUT-BOUND, h at least 44; letters w at least 32.0 floor at 375 and at least 26.0 at 320; wide w at least 52.0 at 375 and at least 38.0 at 320.
- Minesweeper `.cell`: LAYOUT-BOUND, square (`|w - h| <= 1.0` px), side at least 34 at 375 and at least 28 at 320.
- Echo Rounds START 195x48, FIRE 144x48 (already compliant): recorded, at least 44x44.
- Lightfare pad 48x48, LOOK 110x44, Start 44 h: recorded, at least 44x44.
- Simon pads 100x100, Start/Play Again 44 h: recorded, at least 44x44.
- TRACE zero controls under 44: recorded.
- Empty Hands start path (coin end buttons 26x52 are #265 backlog): recorded, coins NOT-A-CONTROL pending #265.

FR-3 (classification output). Per control the harness prints exactly one of `PASS`, `FAIL`, `LAYOUT-BOUND <w>x<h>`, or `NOT-A-CONTROL`. LAYOUT-BOUND prints only when the numbers sit inside their arithmetic ceilings (Wordfire h at least 44 with the FR-2 width floors proving no gap/font squeeze; Minesweeper square with the FR-2 side floors); a missing number is a FAIL, never a bound. LAYOUT-BOUND is never PASS and never FAIL. Hard FAIL if any of the five resized controls is under 44x44 at either viewport.

FR-4 (NOT-A-CONTROL, classified, never failed). Decorative board surfaces are not tap targets and never count as pass or fail: SALTLINE map cells (`#sea .cell`, 29-35 px), Lightfare 16x16 tiles, 2048 board divs, TRACE field cells, EMPTY HANDS coin end buttons (explicitly tied to open #265). The harness classifies these; it never fails them.

FR-5 (tap-or-type proof with state assertion, both viewports). One real tap or typed input per resized control with a state probe, never prose: SALTLINE Start enters RUN; 2048 New Game changes the board (tile matrix moves or merges); Afterglow Start leaves TITLE; Typewreck Random-then-Start leaves setup (`shotsFired >= 1` after the canvas tap, mirroring the 189 leg); Cinder accepts text into the real input and shows the typed string, then Enter renders menu rows. Wordfire key taps fill tiles and Minesweeper tap reveals plus long-press flags ride the existing 189 leg shapes. Per-page tap budgets mirror Story 189 (2048 4, Afterglow 4, Cinder 5, Typewreck 4, SALTLINE 3, Wordfire 6, Minesweeper 5); over budget FAILs even if the verb fires.

FR-6 (zero-overflow gate). `documentElement.scrollWidth == viewport width` on all 12 game pages at both viewports; any excess FAILs the leg with named offenders.

FR-7 (red first). `--red-anchor 176773c` runs against the base served from a scratch extraction (a worktree or archive extraction under scratch; never a checkout in the main tree; the extraction is removed on exit) and exits 2 naming all five under-44 controls at both viewports: SALTLINE Start 131.8x37, 2048 restart 97.6x32, Afterglow Start 70.1x39, Typewreck Start 148.7x39/37, Cinder input 334.6x34/279.6x34. Red anchor absent from the clone: FATAL, exit 1 (never exit 2 without the named finding at both viewports).

FR-8 (filters never fake a pass). `--game` and `--viewport` narrow the run; every non-selected probe prints SKIPPED and the run exits 3, never 0. A single-viewport or single-game run cannot claim full PASS.

FR-9 (exit discipline and operability). PASS 0 (all executed probes pass), FAIL 1 (any probe fails; FAIL dominates SKIP), RED 2 (red-anchor leg behaves red as specified), SKIP 3 (filtered run, or Playwright missing with zero probes, never a fake pass). Missing Playwright or an undownloaded browser prints the contract-exact FATAL line from the Story 192 contract sections 192.5/192.6, runs zero probes, exits 3. Port held by a stranger: refuse with one CHECK FAIL, exit 1; spawn nothing, kill nothing; release the server on exit. Full run completes inside `RUN_BUDGET_S` 300 s wall clock, else FAIL-abort with the unfinished legs named; the budget is never raised silently (amend the contract first). Per-page artifacts (rect dumps or screenshots) under `dev/proof-logs/` so a FAIL reproduces. Harness constants: `RUN_BUDGET_S` 300 s, viewports (375, 667) / (320, 568), `RED_ANCHOR 176773c`, `EXIT_PASS/FAIL/RED/SKIP` 0/1/2/3, default loopback port distinct from 8793, self-re-exec under the team venv python (guarded, never loops).

## Acceptance criteria (BDD, plain language)

1. Given base `176773c` served from a scratch extraction, when I run the harness with `--red-anchor 176773c`, then all five resized controls FAIL naming under-44 rects at both viewports, the run exits 2, and `dev/proof-logs/ergonomics-red-176773c.txt` is saved.
2. Given the fixed tree served, when I run the harness with no flags, then the five resized controls PASS at 375x667 and 320x568 within their tap budgets, Wordfire and Minesweeper print LAYOUT-BOUND with numbers, decorative cells print NOT-A-CONTROL, all 12 pages are overflow-clean, and the run exits 0 inside 300 seconds.
3. Given the fixed tree, when I run with `--game wordfire --viewport 320x568`, then every non-selected probe prints SKIPPED, the Wordfire leg prints LAYOUT-BOUND (never PASS, never FAIL), and the run exits 3.
4. Given a member of the five resized controls rendering even 1 px under 44 on either axis at either viewport, when the harness runs unfiltered, then that leg prints FAIL and the run exits 1.
5. Given a machine without the test browser, when the harness runs, then it prints the contract-exact FATAL line, runs zero probes, and exits 3.
6. Given a busy port held by a stranger process, when the harness runs, then it refuses, kills nothing, records one CHECK FAIL, and exits 1.
7. Given the merged tree, when `dev/touch-parity-proof.py` runs unfiltered, then it still passes 28/28.

## Design acceptance criteria (from Rook's contract, Story 192 section 192.8, observable only)

- Scenario: Green after the fix. Given the merged tree with Playwright installed, when `dev/ergonomics-proof.py` runs unfiltered, then exit is 0 with all five resized controls PASS at both viewports, both layout-bound classes LAYOUT-BOUND with numbers, and zero overflow on all 12 pages.
- Scenario: Red first on the old base. Given `--red-anchor 176773c`, when the harness runs against the base extraction, then exit is 2 naming SALTLINE Start, 2048 restart, Afterglow Start, Typewreck Start, and Cinder input as under 44x44.
- Scenario: Filters never fake a pass. Given `--game wordfire --viewport 320x568`, when the harness runs filtered, then exit is 3 with every non-selected probe SKIPPED and the Wordfire leg LAYOUT-BOUND, never PASS and never FAIL.
- Scenario: Missing browser refuses loudly. Given Playwright absent, when the harness runs, then zero probes run and exit is 3.
- Scenario: Verb gate survives. Given `dev/touch-parity-proof.py` on the merged tree, when it runs unfiltered, then it still passes 28/28.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to any file under `website/`); no edit to `dev/touch-parity-proof.py`, `dev/echo-fps-proof.py`, `dev/echo-touch-proof.py`, `dev/hub-truth-proof.py`, `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron; no new game, no new app, no FPS content, no controller work, no daily challenge, no GOTW admission, no `GAME_ORDER` change; no wiring into the release chain (the release wave runs the green leg); no tapped-state change to any game page by this story; `RUN_BUDGET_S` stays 300; tap budgets stay as tabled; red anchor stays `176773c`; narrowing flags never turn a skip into a pass; the harness reads the shipped tree, never parses the pattern doc (a doc typo must never red a green game).

## Proof required in the dev record

PROOF: red run log against `176773c` (all five TRUE-44 FAILs with named under-44 rects at both viewports, exit 2) plus committed `dev/proof-logs/ergonomics-red-176773c.txt`; green run log on the fixed tree (five TRUE-44 PASS at both viewports, two LAYOUT-BOUND with numbers, decorative cells NOT-A-CONTROL, 12/12 overflow-clean, one tap-or-type state assertion per resized control at both viewports, exit 0 inside 300 s) plus committed `dev/proof-logs/ergonomics-green-<head>.txt` after the fix lands; per-page artifacts under `dev/proof-logs/`; filter runs showing SKIPPED lines with exit 3; missing-Playwright refusal (contract-exact line, zero probes, exit 3); busy-port refusal with the stranger process still serving; 28/28 `dev/touch-parity-proof.py` green on the merged tree.
