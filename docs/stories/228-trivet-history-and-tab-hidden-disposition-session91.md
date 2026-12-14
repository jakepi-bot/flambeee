# Story 228: TRIVET history and tab-hidden disposition (Session 91, P0b)

**Status:** ACTIVE (Session 91, 2026-12-14).
**Author:** Quinn, Business Analyst.
**Priority:** P0b, correctness (ships in the single patch PR with Story 227 and the same cache bump; Story 229 rides the same PR with no served bytes).
**Assigned to:** **Riven** (`website/games/trivet.html`) with **Kai** (`dev/trivet-proof.py` harness leg).
**Files touched:** `website/games/trivet.html` (history clear only, one line), `dev/trivet-proof.py` (isolation leg plus tab-hidden disposition leg; Story 229 owns the pin moves).
**Depends on:** `flambeee-team/design-handoff.md` Session 91 (Rook, binding, sections 228.1 and 228.2); `docs/design-decisions/023-session91-patch-scope.md` (tab-hidden exclusion verbatim); Story 227 (shared cache bump to 52).

## Summary

TRIVET carries two Session 90 follow-ups: prior-run `#history` nodes linger in the DOM into the next run, and the tab-hidden freeze leg is an honest SKIP because headless Chromium cannot hide a tab. This story disposes of both: a one-line clear at run start with a live isolation leg, and a written exclusion for tab-hidden with the browser version and both reproduction attempts named. No scoring, timing, or copy change.

## Defect served, with file:line evidence

TRIVET defect 5 (two halves). `website/games/trivet.html:449-452` rebuilds `historyEl.innerHTML` only on END, so a finished run's list survives into the next run's READY/LOT states. `dev/trivet-proof.py:1664-1667` records `tab-hidden` SKIP because headless Chromium 156 cannot set `document.hidden`.

## Functional requirements

FR-1 (history isolation, exact). Clear the END list at run start, in `startRun()`, one line (`historyEl.innerHTML = ''` or equivalent). The END render keeps rebuilding the list from `completed` exactly as today (five lines plus verdict). The amendment-2 persistence (Session 89 Story 221: the per-round line persists through SETTLE, READY and CARRY until the next set-down replaces it; the slip line persists for the rest of the run) lives in `#result-line` and `#slipline`, which are separate elements and are not touched by this change. The END list clear touches only `#history`.

FR-2 (state assertions, exact; the harness leg in Story 229 checks these). TITLE on fresh page load: `#history` holds 0 rows. READY after any run start (Start, Again, Space, Enter): `#history` holds 0 rows, even when the previous run reached END with five rows. SETTLE, READY and CARRY mid-run: `#result-line` still shows the last set-down line (amendment-2 persistence, byte-identical legs, must keep passing). END: `#history` holds exactly 5 rows, each row exactly the current run's per-round line in round order, plus the verdict line with the current total. Second run to END: `#history` holds exactly 5 rows, all from the second run; zero rows from the first run survive in the DOM (assert by comparing row text against both runs' `completed` lines).

FR-3 (tab-hidden disposition, exact). Written exclusion. No code change in trivet.html for this item. Exact exclusion text (also recorded in decision 023 and the release notes):

`tab-hidden is SKIP on headless Chromium 156: Page.setWebLifecycleState frozen and a background tab both leave document.hidden false, so the freeze leg cannot prove a hidden tab and refuses to assert. SKIP, not PASS.`

Rule going forward: SKIP stays SKIP. Any future session that proves a hidden tab (headed browser, different driver) flips it to PASS with the method written down.

## Acceptance criteria (BDD)

1. Given a finished run showing five history rows, when the player starts a new run, then the history list holds zero rows before the first set-down.
2. Given two consecutive full runs, when the second run ends, then END shows exactly five rows and every row belongs to the second run.
3. Given any mid-run state after a set-down, when the player looks at the result line, then the last set-down line is still shown (amendment-2 persistence unchanged).
4. Given the harness run, when the tab-hidden leg executes, then it reports SKIP with the browser version and both attempts named, and the run exits 0 with at most one honest SKIP.
5. Given the shipped game file, when diffed against v0.73.0, then no line changed for tab-hidden (exclusion, not a fix).

## Edge cases

1. Again-tap from END opens the new run under the entry guard; the clear happens at run start regardless of which gesture opened it, so the guard path cannot skip it.
2. Reload returns to TITLE with an empty list.
3. The clear runs before any set-down, so it cannot erase a current run's rows.
4. Plan B: if the one-line clear disturbs the amendment-2 persistence legs in any way, the clear moves to the END-to-run-start edge only (in `press()` where TITLE/END opens a fresh run, next to `startRun()`), and the persistence legs must still pass byte-identical. The persistence behavior is never renegotiated to fit the clear.

## Out of scope

OUT OF SCOPE: no scoring, timing, or copy change in trivet.html; no player-facing behavior change except the one named clear; no GAME_ORDER, modal, DAILY_ORDER, or Play-today change; no hero or What's New change; no second defect beyond the two halves named here (GAVEL copy, bounds, and expert order belong to Story 227; all harness pins belong to Story 229); no deploy, tag, blog, post, or release chain by this story.

## Files

- `website/games/trivet.html`: one-line `#history` clear in `startRun()` (FR-1); zero lines changed for tab-hidden (FR-3).
- `dev/trivet-proof.py`: history isolation leg (Kai; full run to END with 5 rows plus verdict, second run asserts 0 rows at READY then exactly 5 second-run rows at END, every persistence leg byte-identical) and the tab-hidden leg (prove `document.hidden` true first, else SKIP with the browser version and both attempts named).

## Proof required in the dev record

PROOF: `dev/trivet-proof.py` exits 0 with the isolation leg passing (new run holds 0 rows at READY after a 5-row END; second END holds exactly the second run's 5 rows), every amendment-2 persistence leg byte-identical and passing, and `tab-hidden` reporting SKIP with the exclusion text; the shipped `trivet.html` diff against v0.73.0 shows the clear line only.
