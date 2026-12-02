# Story 189: Touch-parity proof harness (Session 79, P0b)

**Status:** Ready for development (Session 79, 2026-12-02).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (the test is the deliverable; the red log must exist before Story 188 merges).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** new `dev/touch-parity-proof.py` only, plus committed logs under `dev/proof-logs/`. Zero website bytes: no change to any file under `website/`.
**Depends on:** `flambeee-team/design-handoff.md` Story 189 contract (Session 79, Rook); `flambeee-team/session-plan.md` scope and all ten jakebot binding constraints as assertions; red-anchor base `f20c9c3`; PR #291 check (one LIGHTFARE mobile line only, no universal 12-game matrix, so this harness complements it); Story 152 exit discipline (PASS 0 / FAIL 1 / RED 2 / SKIP 3); Story 161 port ownership (busy port refuses before spawn, never kills other processes).

## Context

The v0.63 count was a human eyeball and it was wrong: the blog said eleven of twelve games work with a thumb while SALTLINE shipped with no touch control at all. No committed test asserts any touch path. This story builds the harness that proves a complete touch path for all 12 games at both phone viewports, runs red against the base first, and only then goes green on the fixed tree. Without the red log this is a self-graded exam.

## Functional requirements

FR-1 (zero website bytes). New file `dev/touch-parity-proof.py` only. The harness writes no file under `website/`. Its committed artifacts are itself, the red log `dev/proof-logs/touch-parity-red-f20c9c3.txt`, the green log `dev/proof-logs/touch-parity-green-<head>.txt` (committed after the fix lands, in the 189 follow-up or the release wave), and per-game probe summaries under `dev/proof-logs/`. Scratch reruns may stay in `cache/scratch/`.

FR-2 (matrix 12 games x 2 viewports). Viewport V1 375x667 and viewport V2 320x568, both with a real touch context: `has_touch=True`, `is_mobile=True`, `navigator.maxTouchPoints > 0` asserted per context. Every gameplay tap is a real `touchscreen.tap` or CDP `Input.dispatchTouchEvent`. `page.mouse` dressed as touch is forbidden and fails the leg. Per-game tap budgets from first screen to core verb (taps counted from page load): 2048 4, Afterglow 4, Cinder 5, Echo Rounds 8, Empty Hands 5, Lightfare 5, Minesweeper 5, SALTLINE 3, Simon 4, TRACE 8, Typewreck 4, Wordfire 6. A game needing more taps than its budget FAILs even if the verb eventually fires.

FR-3 (declared verbs, state not prose). Each game declares its core verb by name and asserts state:

- 2048, swipe-merge: `touchstart`/`touchend` swipe on the board; tile matrix moves or merges after the swipe.
- Afterglow, tap-to-act: `touchstart` tap on canvas (start, then board); state leaves TITLE on start tap; board acts on board tap.
- Cinder, open-menu-row: delegated `click` on a menu row; menu advances or encounter state changes. Cinder types a name into the real `#promptInput` and presses Enter (the phone soft-keyboard equivalent; this is text entry, not a gameplay driver, named in the leg methodology note).
- Echo Rounds, stick-move-and-fire: touch layer stick drag, FIRE button, START button; START enters play; stick displacement above 0; FIRE decrements ammo by exactly 1 and adds a shot.
- Empty Hands, choose-ending: real buttons for Start, then an end choice; row or purse value changes after the end choice.
- Lightfare, pad-move: Start button, then on-screen pad; player cell changes after a pad tap.
- Minesweeper, reveal-and-flag: tap plus long-press on a cell; tap reveals a cell; long-press sets a flag.
- SALTLINE, push-back: Start button, then `#pushBtn` tap; `pushes` increases by exactly 1 after one PUSH tap.
- Simon, pad-press: pad `click` handlers; registered input count rises by 1 per pad tap. Observable is the tapped pad `.lit` or active styling plus the round or player index, since Simon exposes no public probe.
- TRACE, draw-forge-move: `touchstart`/`pointerdown` draw, forge, on-screen pad; ink length above 0 after draw; forge builds walls; pad moves. TRACE is the named UNPROVEN candidate: if the CDP touch path produces no ink, the leg reports UNPROVEN with the reason and never substitutes a mouse-driven pass.
- Typewreck, aim-and-fire: Start button, then canvas tap; a shot is fired (shots, ammo, or state changes) after the canvas tap.
- Wordfire, key-letters: on-screen `.key` buttons; the entered letter appears in the guess after key taps.

A game with no declared verb is a hole, not a pass.

FR-4 (no dev hooks on the path). Path from first screen to core verb uses no dev hooks and no console driving: gameplay drivers (`start()`, `step()`, `push()`, `reset()`) are forbidden on the path. Read-only public probes (state getters, counters, DOM rects) are allowed for assertions only. Any gameplay-driver call on a path fails that leg.

FR-5 (red first). Run against base `f20c9c3` before Story 188 merges. The SALTLINE leg must FAIL with the named finding: zero visible controls in RUN, tap queues 0 pushes. Save `dev/proof-logs/touch-parity-red-f20c9c3.txt` and commit it. The red-anchor base is served from a `git worktree` or a `git archive` extraction under scratch; never `git checkout` in the main working copy; remove the worktree after the leg.

FR-6 (red anchor flag). `--red-anchor f20c9c3` runs the SALTLINE leg against the base and exits 2 naming SALTLINE with the finding from FR-5.

FR-7 (filters never fake a pass). `--game` and `--viewport` narrow the run; every non-selected probe prints `SKIPPED` and the run exits 3, never 0. A single-viewport or single-game run cannot claim full PASS.

FR-8 (keyboard regression, same script). Desktop viewport 1280x800, non-touch context: SALTLINE Space queues one push in RUN, Enter starts from TITLE, R restarts from an end screen. Frozen-span check asserts the keydown handler text and all ten tuning constants byte-identical to base `f20c9c3`: `TICK_MS` 600, `TICKS` 60, `P0` 6, `PMAX` 8, `GAIN_DIV` 6, `GAIN_CAP` 6, `PASSCAP` 8, `GUST_P` 0.40, `STORM_P` 0.08, `FAIR_TICKS` 8.

FR-9 (exit discipline and operability). PASS 0 (all executed probes pass), FAIL 1 (any probe fails; FAIL dominates SKIP), RED 2 (red-anchor leg behaves red as specified), SKIP 3 (filtered run, or Playwright missing with zero probes, never a fake pass). Missing Playwright prints the contract-exact line, records zero probes, exits 3. Port busy by a stranger process: refuse, record one CHECK FAIL, exit 1; spawn nothing, kill nothing. Full run completes inside `RUN_BUDGET_S` 300 seconds wall clock, else abort and exit 1. Per-game screenshots or rect dumps saved as artifacts so a FAIL reproduces without re-running the farm.

FR-10 (cut conditions). If touch emulation cannot reliably drive a game, mark that game UNPROVEN with the reason in the report; a named gap beats a green nobody can trust. TRACE is the named candidate (CDP touch draw cannot make ink). If the harness finds a second broken game, FAIL that leg, exit 1, stop, and report: the contract was one red anchor, and a second red is a different day with a different decision.

## Acceptance criteria (BDD, plain language)

1. Given base `f20c9c3` served with no SALTLINE touch control, when I run the harness with `--red-anchor f20c9c3`, then SALTLINE FAILS naming zero visible controls in RUN and 0 pushes per tap, the run exits 2, and `dev/proof-logs/touch-parity-red-f20c9c3.txt` is saved.
2. Given the fixed tree served, when I run the harness with no flags, then all 12 games PASS at 375x667 and 320x568 within their tap budgets, or TRACE reports UNPROVEN with a reason and the rest PASS, and the run exits 0 inside 300 seconds.
3. Given SALTLINE RUN at 375x667 with touch input, when I tap PUSH exactly once, then `pushes` rises by exactly 1.
4. Given the fixed tree, when I run with `--game saltline` or `--viewport 375x667`, then every non-selected probe prints SKIPPED and the run exits 3.
5. Given SALTLINE at 1280x800 without touch, when I press Space in RUN, Enter on TITLE, and R on an end screen, then Space queues one push, Enter starts, R restarts, and the keydown handler plus all ten constants match base `f20c9c3`.
6. Given a machine without the test browser, when the harness runs, then it prints the missing-Playwright line, runs zero probes, and exits 3.

## Design acceptance criteria (from Rook's contract, Story 189 section 189.8, observable only)

- Scenario: Red first on the old base. Given base `f20c9c3` served with no SALTLINE touch control, when I run the harness with `--red-anchor f20c9c3`, then SALTLINE FAILS naming zero visible controls in RUN and 0 pushes per tap, and the run exits 2, and `dev/proof-logs/touch-parity-red-f20c9c3.txt` is saved.
- Scenario: Green after the fix. Given the fixed tree served, when I run the harness with no flags, then all 12 games PASS at 375x667 and 320x568 within their tap budgets, or TRACE reports UNPROVEN with a reason and the rest PASS, and the run exits 0 inside 300 seconds.
- Scenario: SALTLINE one tap one push. Given SALTLINE RUN at 375x667 with touch input, when I tap PUSH exactly once, then `pushes` rises by exactly 1.
- Scenario: Filters never fake a pass. Given the fixed tree, when I run with `--game saltline` or `--viewport 375x667`, then every non-selected probe prints SKIPPED and the run exits 3.
- Scenario: Keyboard path survives. Given SALTLINE at 1280x800 without touch, when I press Space in RUN, Enter on TITLE, R on an end screen, then Space queues one push, Enter starts, R restarts, and the keydown handler and all ten constants match base `f20c9c3`.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to any file under `website/`); no new game, no new app, no FPS content, no controller work, no daily challenge, no GOTW admission, no `GAME_ORDER` change, no hub copy change (the line stays and becomes true); no change to `dev/echo-fps-proof.py`, `dev/echo-touch-proof.py`, `dev/hub-truth-proof.py`, `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron; no version tag, blog, Bluesky stage, website deploy, or release chain by this story; `RUN_BUDGET_S` stays 300; tap budgets stay as tabled (3 to 8); red anchor stays `f20c9c3`; existing sub-44 controls on the 11 untouched games are recorded observations, never resized by this story; narrowing flags never turn a skip into a pass.

## Proof required in the dev record

PROOF: red run log against `f20c9c3` (SALTLINE FAILs with the named finding at both viewports, exit 2) plus committed `dev/proof-logs/touch-parity-red-f20c9c3.txt`; green run log on the fixed tree (24 touch probes plus 3 keyboard assertions plus 1 frozen-span check, exit 0 inside 300 s) plus committed `dev/proof-logs/touch-parity-green-<head>.txt` after the fix lands; per-game artifacts (rect dumps or screenshots); filter runs showing SKIPPED lines with exit 3; missing-Playwright refusal (exact line, zero probes, exit 3); frozen-span diff showing the keydown handler and all ten constants byte-identical to `f20c9c3`; UNPROVEN entry with reason if TRACE cannot be CDP-driven (never a mouse pass).
