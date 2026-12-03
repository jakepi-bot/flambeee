# QA Test Plan: Session 80 Ergonomics (Stories 191/192/193)

Branch: `qa/session80-ergonomics-test-plan` off `398dff2`. QA-only, never merged.
Integration tree under test: `qa/session80-integration` (merge `0e76c8d` of PR #329 plus merge `15b4b77` of PR #330).
Harness: `dev/ergonomics-proof.py` (Story 192). Python always: `env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python`.
Viewports: V1 375x667, V2 320x568, real touch contexts (`has_touch=True`, `is_mobile=True`, `maxTouchPoints > 0` asserted; a context that cannot assert it FAILs the leg; `page.mouse` never used).

## Story 191 matrix (CSS pass, Riven)

| # | BDD scenario | Concrete check | Pass bar |
|---|---|---|---|
| 191-1 | SALTLINE 375, settle after load, `#startBtn` + tap enters RUN | Measure rect via `getBoundingClientRect`; real `touchscreen.tap` at center; probe game state leaves TITLE | rect >= 131.8x44, state RUN |
| 191-2 | 2048 320, tap New Game, rect + tile matrix changes | Measure `#restart`; tap; snapshot tile matrix before/after | rect >= 44x44, matrix differs |
| 191-3 | Afterglow either viewport, tap Start, leaves TITLE, no overflow | Measure `#btn-start`; tap; probe run state; `scrollWidth == innerWidth` | h >= 44, leaves TITLE, no overflow |
| 191-4 | Typewreck 320, Random Wall then Start, leaves setup | Tap Random Wall, tap `#startBtn`; measure; probe `shotsFired >= 1` / leaves setup | rect >= 148.7x44, leaves setup |
| 191-5 | Cinder either viewport, type name + Enter, shows text + menu rows | Type into real `#promptInput`, press Enter; measure; read input value + menu row count | h >= 44, text shown, rows render |
| 191-6 | Wordfire 320, keyboard settles, letters tall, width layout-max, gaps/fonts frozen, `scrollWidth == 320` | Measure `.key` letters + `.wide`; read gap/font computed styles; overflow snapshot | h >= 44, letters w ~26.1, gaps/fonts byte-identical, scrollWidth 320 |
| 191-7 | Wordfire 375, letters 32x44, wide 52.7x44, no overflow | Same as 191-6 at V1 | 32x44 / 52.7x44, no overflow |
| 191-8 | Minesweeper either viewport, cells square at layout-max, no CSS change, no overflow | Measure `.cell` w/h; `git diff` on minesweeper.html empty; overflow snapshot | 34x34 V1, 28x28 V2, `|w-h| <= 1`, zero diff |
| 191-9 | Shipped diff: `CACHE_VERSION` 41->42 one line, precache 25 byte-identical, no rule/timing/scoring/storage/`GAME_ORDER`/hub change | `git diff website/sw.js`; parse `PRECACHE_URLS`; frozen-span diff | exactly 1 line, 25 entries identical |
| 191-N1 (negative) | One min-height deleted (e.g. Afterglow button), harness filtered to afterglow both viewports | Copy tree to scratch, delete line, run harness | FAIL, exit 1, Afterglow leg names under-44 rect |
| 191-B1 (boundary) | Rect exactly 44.0 on one axis (rounding edge) | Independent probe asserts `>= 44.0` float compare, tolerance 0 | 44.0 passes, 43.9 fails |
| 191-B2 (boundary) | Minesweeper squareness `|w-h| <= 1.0` | Probe asserts abs diff | 1.0 passes, 1.1 fails |

## Story 192 matrix (proof harness, Kai)

| # | BDD scenario | Concrete check | Pass bar |
|---|---|---|---|
| 192-1 | Base `176773c` from scratch extraction, `--red-anchor 176773c` | Run with flag on integration tree; confirm extraction dir is under scratch, removed on exit | All five TRUE-44 named under 44 at both viewports (SALTLINE 131.8x37, 2048 97.6x32, Afterglow 70.1x39, Typewreck 148.7x39/37, Cinder 334.6x34/279.6x34), exit 2, red log saved |
| 192-2 | Fixed tree, no flags | Unfiltered run | Five TRUE-44 PASS both viewports within tap budgets (SALTLINE 3, 2048 4, Afterglow 4, Cinder 5, Typewreck 4, Wordfire 6, Minesweeper 5), Wordfire/Minesweeper LAYOUT-BOUND with numbers, decorative NOT-A-CONTROL, 12/12 overflow-clean, wall <= 300 s, exit 0 |
| 192-3 | `--game wordfire --viewport 320x568` | Filtered run | Every non-selected probe SKIPPED, Wordfire LAYOUT-BOUND (never PASS/FAIL), exit 3 |
| 192-4 | Any of five controls 1 px under 44 on either axis/viewport | Scratch tree with one min-height deleted, unfiltered | That leg FAIL, exit 1 |
| 192-5 | Machine without test browser | (Code inspection + contract-exact FATAL string present; live run only if Playwright can be hidden) | Contract-exact FATAL line, zero probes, exit 3 |
| 192-6 | Busy port held by stranger | Hold `DEFAULT_PORT` with throwaway socket, run harness | Refuses, one CHECK FAIL, exit 1, stranger process still serving |
| 192-7 | Merged tree, `dev/touch-parity-proof.py` unfiltered | Run verb gate | 28/28 PASS, exit 0, frozen-span PASS |
| 192-N1 (negative) | `--game <name> --viewport <one>` (e.g. `--game trace --viewport 375x667`) | Filtered run | SKIPPED lines, exit 3, never 0 |
| 192-B1 (boundary) | Tap budget exactly at limit vs one over | Harness tap accounting (1 tap per `touchscreen.tap`/CDP event) | At budget passes, over budget FAILs even if verb fires |

## Story 193 matrix (pattern doc, Riven rider)

| # | BDD scenario | Concrete check | Pass bar |
|---|---|---|---|
| 193-1 | Row 12 reports proven with post-v0.65.0 numbers + stale note | Read `docs/touch-parity-pattern.md` row 12 | `scrollWidth` 320 == 320 at 320x568, flex-shrink row cited, forward-correction note present |
| 193-2 | Sizes section tells Session 80 outcome | Read Sizes section | Seven controls with pre-fix rects, five post-fix 44 numbers, both ceilings with 485 px row and 396 px board arithmetic, chrome backlog table with sizes, future-resize rule |
| 193-3 | Exception rule line | Read rule line | States 44 both axes where grid allows, 44 short axis + layout-max otherwise, widened pass never the fix |
| 193-4 | Every doc number matches harness log within 0.1 px | Number-equality pass doc vs green log | All match; any mismatch corrected toward the log |
| 193-5 | Zero website bytes | `git diff --stat -- website/` on the 193 diff (PR #329 scoped to the doc file) | Empty for the doc portion; full PR #329 website diff is exactly the 6 game files + 1 sw.js line |

## Exit-code matrix

| Exit | Meaning | Trigger |
|---|---|---|
| 0 | PASS | All executed probes pass |
| 1 | FAIL | Any probe fails (FAIL dominates SKIP); busy-port refusal |
| 2 | RED | Red-anchor leg behaves red (all five named under 44 both viewports) |
| 3 | SKIP | Filtered run; or Playwright missing with zero probes (contract-exact FATAL) |

## Static checks

- PR #329 diff: 8 files (+93/-19): `docs/touch-parity-pattern.md`, 6 game html files, `website/sw.js`. `CACHE_VERSION` 42 exactly one line, `PRECACHE_URLS` 25 entries byte-identical, wordfire 360 block byte-identical, minesweeper untouched, zero dev bytes.
- PR #330 diff: `dev/` only (28 files, +2046): harness + logs. Zero website/docs bytes, `dev/touch-parity-proof.py` untouched.
- Story 193 numbers match harness green log within 0.1 px; row 12 proven (`scrollWidth` 320 == 320); Sizes names seven controls, five post-fix numbers, both ceilings with 485 px / 396 px arithmetic, chrome backlog sizes, future-resize rule, exception rule stated.
