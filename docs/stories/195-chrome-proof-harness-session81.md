# Story 195: Chrome proof harness (Session 81, P0b)

**Status:** Ready for development (Session 81, 2026-12-04).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (the test is the deliverable; the red leg must exist and run red before Story 194 merges; 194 and 195 ship together or not at all).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** `dev/ergonomics-proof.py` only (chrome-set leg extension), plus committed logs under `dev/proof-logs/`. Zero website bytes: `git diff --stat` on `website/` is empty when this lands.
**Depends on:** `flambeee-team/design-handoff.md` Story 195 contract (Session 81, Rook); `flambeee-team/session-plan.md` scope and all five jakebot binding constraints as assertions; red-anchor base `57dceae`; Story 194 as the measured target; untouched `dev/touch-parity-proof.py` at 28/28.

## Context

Session 80 fixed five controls and built the harness. Session 81 raises the remaining fourteen chrome controls to a 44 px short axis, and the "no declared control under 44" claim must be measured by the harness, not counted by a human. This story extends `dev/ergonomics-proof.py` with a chrome-set leg that enumerates the fourteen controls in code by selector and page, measures them in a real Chromium touch context at both phone viewports, prints TRUE-44 with numbers, prints the three layout-bound classes with measured ceilings (Wordfire `.key`, Minesweeper `.cell`, EMPTY HANDS `.coin.end` tied to open #265), taps each raised control with a state assertion, and gates fold and overflow. It runs red against the base first, and only then goes green on the fixed tree. Without the red log this is a self-graded exam.

## Functional requirements

FR-1 (zero website bytes). Extend `dev/ergonomics-proof.py` only. Committed artifacts are the extended file, the red log against `57dceae`, the green log on the fixed tree, and per-page probe summaries under `dev/proof-logs/`. It must NOT edit `dev/touch-parity-proof.py`; that harness stays the separate gate and must still pass 28/28 on the merged tree.

FR-2 (declared set, enumerated in code, both viewports). Viewport V1 375x667 and viewport V2 320x568, both with a real touch context: `has_touch=True`, `is_mobile=True`, `navigator.maxTouchPoints > 0` asserted per touch context. No mouse-driven substitute, ever. The fourteen controls declared by selector and page, measured with `getBoundingClientRect`, short axis `min(w, h) >= 44.0` px, hard FAIL below:

- Wordfire `#stdBtn` (pre 88.9x40), `#hardBtn` (pre 59.5x40), `#dailyBtn` (pre 68.4x30), `#practiceBtn` (pre 86x30), `label.colorblind-toggle` (pre 209.6x15; the label is the measured surface, the 13x13 input stays the visual marker).
- Minesweeper `button[data-diff="easy"]` (pre 95x29), `button[data-diff="medium"]` (pre 128.2x29), `button[data-diff="hard"]` (pre 109.3x29), `#flagMode` (pre 142.9x29), `#resetBtn` (pre 46x33, width 46 already).
- Simon `button[data-diff="easy"]` (pre 60.2x29), `button[data-diff="classic"]` (pre 73.8x29), `button[data-diff="hard"]` (pre 59.5x29).
- 2048 `#size` select (pre 121x36).

FR-3 (classification output). Per declared control the harness prints `TRUE-44` with the measured numbers per viewport. Per exception class it prints `LAYOUT-BOUND` only inside the FR-4 ceilings, else FAIL. A missing number is a FAIL, never a bound. The fourteen controls are hard FAILs below 44; softening the gate into a pass is a design violation.

FR-4 (exception ceilings, exactly three classes, else FAIL). Print `LAYOUT-BOUND` only inside these measured ceilings:

- Wordfire `.key`: `h >= 44.0` with `w >= 32.0` at 375 / `w >= 26.0` at 320 (arithmetic `10 x 44 + 9 x 5 = 485 > 375`).
- Minesweeper `.cell`: square (`|w - h| <= 1.0` px) with side `>= 34.0` at 375 / `>= 28.0` at 320 (arithmetic `9 x 44 = 396 > 375` and `floor((284 - 12 - 16) / 9) = 28` at 320).
- EMPTY HANDS `.coin.end`: `h >= 44.0` with `w >= 26.0`, output names #265 (arithmetic `9 x 44 + 8 x 4 = 428 > 375`; no board redesign in scope; #265 stays open).

FR-5 (tap proof with state assertion, both viewports). One real `touchscreen.tap` or CDP `dispatchTouchEvent` per raised control (colorblind taps the label; 2048 changes the real select), each with a state probe, never prose: Wordfire Standard/Hard change `aria-pressed` or mode; Daily/Practice change mode or `aria-pressed`; the colorblind label toggles the wrapped checkbox `checked`. Minesweeper difficulty changes the board cell count; Flag Mode toggles its text; Reset restarts the clock. Simon difficulty moves the active class. 2048 size changes the board geometry. Per-control tap budgets declared in code (single digits); over budget FAILs even if the action fires. One real touch call costs exactly 1 tap.

FR-6 (fold and overflow legs). Fold: Minesweeper 320 board bottom `<= 568`; 2048 320 control row `== 44` with board top unmoved; Simon 320 scroll `<= 76` px; Wordfire scroll allowed with `+47` px stated. Overflow: `documentElement.scrollWidth == viewport width` on all five measured pages at both viewports; any excess FAILs with named offenders.

FR-7 (red first). `--red-anchor 57dceae` runs against the base served from a scratch extraction (never a checkout in the main tree; the extraction is removed on exit) and exits 2 naming all fourteen pre-fix controls with measured numbers at both viewports: Wordfire 88.9x40, 59.5x40, 68.4x30, 86x30, 209.6x15; Minesweeper 95x29, 128.2x29, 109.3x29, 142.9x29, 46x33; Simon 60.2x29, 73.8x29, 59.5x29; 2048 121x36. Red anchor absent from the clone: FATAL, exit 1 (never exit 2 without the named findings at both viewports).

FR-8 (filters never fake a pass). `--game` and `--viewport` narrow the run; every non-selected probe prints SKIPPED and the run exits 3, never 0. A single-viewport or single-game run cannot claim full PASS. Playwright missing or browser undownloaded: print the contract-exact FATAL line, zero probes run, exit 3, never a fake PASS.

FR-9 (exit discipline and operability). PASS 0 (all executed probes pass), FAIL 1 (any probe fails; FAIL dominates SKIP), RED 2 (red-anchor leg behaves red as specified), SKIP 3 (filtered run, or Playwright missing with zero probes). Port held by a stranger: refuse with one CHECK FAIL, exit 1; spawn nothing, kill nothing; release the server on exit. Full run completes inside `RUN_BUDGET_S` 300 s wall clock, else FAIL-abort with the unfinished legs named; the budget is never raised silently (amend the contract first). Harness constants: `RUN_BUDGET_S` 300, viewports (375, 667) / (320, 568), `RED_ANCHOR 57dceae`, `EXIT_PASS/FAIL/RED/SKIP` 0/1/2/3, self-re-exec under the team venv python (guarded, never loops); preflight-bind the preferred port, and on `OSError` refuse with one CHECK FAIL and exit 1 (never kill a stranger-held port). Per-page artifacts (rect dumps or screenshots) under `dev/proof-logs/` so a FAIL reproduces.

## Acceptance criteria (BDD, plain language)

1. Given base `57dceae` served from a scratch extraction, when I run the harness with `--red-anchor 57dceae`, then all fourteen declared controls FAIL naming under-44 rects at both viewports (Wordfire 88.9x40, 59.5x40, 68.4x30, 86x30, 209.6x15; Minesweeper 95x29, 128.2x29, 109.3x29, 142.9x29, 46x33; Simon 60.2x29, 73.8x29, 59.5x29; 2048 121x36), and the run exits 2.
2. Given the fixed tree served with Playwright installed, when I run the harness with no flags, then 14/14 declared controls print TRUE-44 with rects at both viewports, 3/3 exception classes print LAYOUT-BOUND with ceilings and #265, zero overflow holds on all five measured pages, the fold geometry holds (Minesweeper 320 board bottom <= 568, 2048 row == 44, Simon 320 scroll <= 76), and the run exits 0 inside 300 seconds.
3. Given any single raised control, when it is tapped by real touch input, then its game state changes as listed in FR-5 (mode or `aria-pressed`, checkbox `checked`, cell count, Flag Mode text, clock restart, Simon active class, 2048 board geometry).
4. Given the harness run with `--game` or `--viewport` filters, when the run executes, then every non-selected probe prints SKIPPED and the run exits 3.
5. Given a machine without the test browser, when the harness runs, then it prints the contract-exact FATAL line, runs zero probes, and exits 3.
6. Given a member of the fourteen declared controls rendering even 1 px under 44 on the short axis at either viewport, when the harness runs unfiltered, then that leg prints FAIL and the run exits 1.
7. Given the merged tree, when `dev/touch-parity-proof.py` runs unfiltered, then it still passes 28/28.

## Design acceptance criteria (from Rook's contract, Story 195 section 195.9, observable only)

- Scenario: Red first on the old base. Given `--red-anchor 57dceae` in a worktree, when the harness runs against the base extraction, then exit is 2 naming all fourteen pre-fix controls with measured numbers at both viewports.
- Scenario: Green after the fix. Given the fixed tree with Playwright installed, when `dev/ergonomics-proof.py` runs unfiltered, then exit is 0 with 14/14 TRUE-44 printed with rects, 3/3 LAYOUT-BOUND printed with ceilings and #265, zero overflow on all five measured pages, and the fold geometry holding.
- Scenario: Every tap fires. Given any single raised control, when tapped by real touch input, then its game state changes as listed in 195.3.
- Scenario: Filters never fake a pass. Given `--game` or `--viewport` filters, when the harness runs filtered, then every non-selected probe prints SKIPPED and exit is 3.
- Scenario: Missing browser refuses loudly. Given Playwright absent, when the harness runs, then zero probes run and exit is 3.
- Scenario: Verb gate survives. Given `dev/touch-parity-proof.py` on the merged tree, when it runs unfiltered, then it still passes 28/28.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to any file under `website/`); no edit to `dev/touch-parity-proof.py`, `dev/echo-fps-proof.py`, `dev/echo-touch-proof.py`, `dev/hub-truth-proof.py`, `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron; no new game, no new app, no FPS content, no controller work, no daily challenge, no GOTW admission, no `GAME_ORDER` change; no end-screen buttons in the declared set (their absence is never a FAIL); no wiring into the release chain (the release wave runs the green leg); `RUN_BUDGET_S` stays 300; red anchor stays `57dceae`; narrowing flags never turn a skip into a pass; the harness reads the shipped tree, never parses the pattern doc (a doc typo must never red a green game).

## Proof required in the dev record

PROOF: red run log against `57dceae` (all fourteen TRUE-44 FAILs with named under-44 rects at both viewports, exit 2); green run log on the fixed tree (14/14 TRUE-44 with rects at both viewports, 3/3 LAYOUT-BOUND with ceilings and #265, 5/5 pages zero overflow, one real tap or activation per raised control with its state assertion at both viewports, fold legs green, exit 0 inside 300 s); filter runs showing SKIPPED lines with exit 3; missing-Playwright refusal (contract-exact line, zero probes, exit 3); busy-port refusal with the stranger process still serving; 28/28 `dev/touch-parity-proof.py` green on the merged tree.
