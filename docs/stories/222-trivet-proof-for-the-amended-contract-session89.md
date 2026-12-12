# Story 222: TRIVET proof for the amended contract (Session 89, P0b)

**Status:** Ready for development (Session 89, 2026-12-12).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (the proof floor; Story 221 never merges without its green run on the same tree).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** `dev/trivet-proof.py` (new legs plus the cache pin), `dev/hub-truth-proof.py` (mechanical cache pin only), `dev/tint-proof.py` (mechanical cache pin only), `dev/empty-hands-proof.py` (mechanical cache pin only). Zero website bytes (`git diff --stat` on `website/` for this story's harness edits is empty; the served bytes belong to Story 221). No other files.
**Depends on:** Story 221 (every constant, literal, and transition this harness asserts); `flambeee-team/design-handoff.md` Session 89 sections 2 through 12; `flambeee-team/session-plan.md` test and proof plan plus exit discipline. Same code PR and same bump as Story 221 (one PR, one bump).

## Context

The two amendments change when round 1 starts and how long lines stay readable. Both fail in silent ways: a guard that swallows a deliberate 200 ms hold still shows plausible totals, a double tap that settles round 1 at near-start phase looks like an ordinary bad round, and a result line cleared on advance is invisible to any assertion that only reads state at settle time. The floor is live proof against the real handlers in a real Chromium, not a mirror-only claim. Four proof seams from Session 88 stay open (second finger, pointercancel, tab freeze, Space repeat) and this story closes them against the real handlers with real input where a browser can produce it, plus the new entry-gesture legs, the double-tap leg, and the persistence timings. Every existing leg that asserts the old END-press-to-CARRY behavior is rewritten to the new contract, never relaxed. Two harnesses stay frozen: the share-line proof stays four games and 85 checks (TRIVET carries no share line), and the daily-loop proof stays five rows (TRIVET joins no Play today block).

## Functional requirements

FR-1 (shape and discipline, exact). Leg order in `dev/trivet-proof.py`: static (with the new ARM_MS row), deterministic mirror (?seed=7, ?seed=42, five-value format fixed), skill gradient re-measured, run-entry tap from END, run-entry tap from TITLE, held-past-ARM_MS play, 200 ms must-play hold, double tap on Again, result-line persistence timings, slip persistence, pointercancel mid-hold, second finger both release orders, tab hidden during CARRY, Space auto-repeat, then the pre-existing legs rewritten to the new contract (one press one set-down, double-fire, five-press END, Again restart as arm-not-CARRY, forced slip, miss path, blocked-storage zero writes, Space parity, overflow, Start/Again/HOLD measure, red anchor). Each leg reports CHECK PASS or FAIL. Any FAIL fails the run. Exit discipline unchanged: PASS 0 / FAIL 1 / RED 2 / SKIP 3. `RUN_BUDGET_S` 300 s wall; exceeding it FAIL-aborts with unfinished legs named. Port-scoped server with child-PID-only cleanup: preflight-bind the preferred port, refuse a busy port before spawn (exit 1, kill nothing but the spawned child). Missing Playwright prints the contract-exact missing line, runs zero probes, and exits 3, never green.

FR-2 (static leg, exact). Assert on the shipped tree: `website/games/trivet.html` exists; the CONFIG block holds the NEW row ARM_MS 150 with min 80 and max 250 enforced by assertion (default reads 150; a value outside 80 to 250 FAILs); every other CONFIG constant reads its Session 88 value byte-identical (ROUNDS 5; FREQ 0.5; A0 90; GROW 12; AMAX 150; WOB 6; DROP_X 130; FIELD_HALF 160; MAX_HOLD 8.0; SETTLE_MS 600; SCORE_MAX 100; HOLD_MIN_PX 44); the scoring formula `pts = round(100 * max(0, 1 - |x| / DROP_X))` is present byte-stable; no localStorage, sessionStorage, IndexedDB, or cookie token appears anywhere in the file; no fetch, XHR, beacon, socket, or external URL appears anywhere in the file; cache reads 50 and precache reads 27 with `'./games/trivet.html'` after tint; the hub card sits after TINT with the exact name and desc; the hero reads fourteen.

FR-3 (mirror leg, exact, format fix included). Python reimplementation of x(t), A(t), n(t), and pts, integers compared, 0 px deviation on position, exact pts equality. Deterministic vectors from contract section 10, expert policy (first center crossing at or after 0.8 s), asserted against the in-page probe:

- ?seed=7: crossings at 0.977, 0.876, 1.046, 1.602, 0.957 s; x = -3.63, -2.35, -3.56, +2.59, -3.49 px; pts 97, 98, 97, 98, 97; total 487.
- ?seed=42: crossings at 1.798, 1.103, 1.295, 1.661, 1.650 s; x = -4.35, -2.73, +3.21, +0.31, +0.72 px; pts 97, 98, 98, 100, 99; total 492.

The mirror-42 summary format string is fixed to print all five rounds (in-page expert(42) returns 97, 98, 98, 100, 99 totalling 492; the old summary line printed four). Pass: crossing times, per-round x, per-round pts, and totals match exactly. A mirror-only pass never clears the browser legs. The skill gradient is re-measured after the guard lands because any latch-timing shift shows up first in the expert mean: expert policy mean at least 420/500, novice policy mean at most 320/500, separation at least 80 points out of 500 over seeds 1 to 200, slip-only mean below expert mean on every seed. If any threshold misses, the patch does not ship.

FR-4 (run-entry legs, exact, real input). Real Chromium, real input, no synthetic events for these legs. CDP `Input.dispatchTouchEvent` touch sequences in has_touch plus is_mobile contexts with `navigator.maxTouchPoints` greater than 0 asserted per context; `page.mouse` as touch is forbidden. Keyboard via `page.keyboard` Space and Enter with `e.repeat` observed.

- Run-entry tap from END: full run to END at 1280x800 or 375x667, then a real CDP tap on Again (down and up under ARM_MS). Assert state READY, round 1, total 0, zero set-downs, `#round-line` reading `Tray 1 of 5. Total 0.`. Then a real 0.9 s hold settles round 1 with points and exactly one set-down.
- Run-entry tap from TITLE: fresh load at TITLE, real CDP tap on Start (down and up under ARM_MS). Assert READY round 1, total 0, zero set-downs. Then a real hold scores.
- Held-past-ARM_MS play: from END, press HOLD and hold past ARM_MS; assert CARRY round 1 went live from the press; release settles normally with real elapsed hold time and exactly one set-down.
- 200 ms must-play hold: from END, hold Again (or HOLD) for 200 ms then release; assert round 1 settled with real 200 ms timing and exactly one set-down. The guard must not swallow it.
- Enter tap at END: Enter keydown plus keyup under ARM_MS arms READY round 1 with total 0 and zero set-downs; a later real hold scores. Identical to an Again tap.

FR-5 (double-tap leg, exact, real input). From END at 375x667: real CDP tap on Again at t = 0 (release about 0.08 s), real second CDP tap at about t = 0.12 s (inside the 0.150 s window). Assert after both taps: READY round 1, total 0, zero set-downs, no latch, no state change. Then a third real press beginning at or after ARM_MS from the run-opening press (about t = 0.20 s or later): assert it latches round 1 normally and, held 0.9 s, settles with real timing and exactly one set-down. This leg encodes the section 12 parent amendment and supersedes the old second-tap-settles behavior.

FR-6 (persistence legs, exact, real input). After a real set-down at 375x667:

- At READY plus 200 ms (inside the 600 ms lock): assert `#result-line` shows the round line.
- At READY plus 2000 ms (past the lock, round armed, tray at rest): assert the same line is still readable.
- During the next CARRY (latched by a fresh press): assert the prior round line is still shown until the next set-down.
- On the next set-down: assert `#result-line` shows the new round line and only the new round line.
- Slip persistence: force a slip (hold to 8.0 s), wait past the 600 ms lock, assert `#slipline` shows `Grip slipped at 8.0 s. The tray went down where it was.`; play the rest of the run and assert the slip line stays visible through every later READY, CARRY, and SETTLE to END.
- END history unchanged: after a full run, assert `#history` holds exactly five per-round lines in order plus the verdict naming the total out of 500.

FR-7 (pointercancel leg, exact, synthetic DOM event with an explicit note). A browser cannot produce a real pointercancel on demand, so a synthetic DOM `pointercancel` dispatched against the latched pointer id is the only way to exercise the real handler; the leg states this in its detail line. Mid-hold during CARRY at 375x667 (real CDP press to latch, synthetic pointercancel on the latched id): assert exactly one set-down is recorded for that press, the round counts, the scored or miss line shows, and the run continues to the next READY. Also pointercancel inside ARM_MS of a run-entry press from END (tap-and-cancel): assert it is consumed as a cancel with READY round 1, total 0, zero set-downs, no void round, no advance to round 2.

FR-8 (second-finger leg, exact, real input). During CARRY latched by a real first finger (CDP touch id 1) at 375x667: a real second pointerdown (id 2) plus release while latched. Assert round count and total unchanged by the second finger. Both release orders are proven: release the latched finger first (second finger release after settle records nothing), and release the second finger first (latched release settles exactly one set-down). Either order leaves exactly one set-down for the press. During the entry-guard window: second pointerdown while pending is ignored by pointer id; first-finger release before ARM_MS still cancels to READY round 1; first finger held past ARM_MS still plays; count and total unchanged in both release orders.

FR-9 (tab-hidden leg, exact, block-took-hold rule). During CARRY at 1280x800: hide the tab via CDP (`Page.setWebLifecycleState` or equivalent). Before trusting the leg, assert `document.hidden === true` and capture a frozen `performance.now` delta across two reads; a background tab that is not actually hidden reads as FAIL, never as PASS (the Session 88 blocked-storage rule applied to visibility). Assert the sway clock froze (two `curT`-equivalent position reads equal), no auto-fail fired, no auto-release fired, and no set-down was recorded while hidden. On visible, assert play resumes from the frozen t and the later release settles with timing consistent with the frozen clock. Tab hidden inside ARM_MS: the guard clock freezes at the hidden t; if the frozen t is under the guard, the guard is still pending on return and the release still decides; return leaves READY round 1 intact with total 0 on cancel.

FR-10 (Space auto-repeat leg, exact). Hold Space down through a full run at 1280x800 without lifting (OS-level auto-repeat on). Assert `e.repeat` never starts a second latch: exactly 5 set-downs per run, no extra latch on any repeat keydown, and a repeat keydown arriving during SETTLE changes nothing. Separately assert a stray Space keyup with no latch records nothing.

FR-11 (rewritten legs, exact, never relaxed). The existing legs that assert the old Session 88 END-press-to-CARRY behavior are rewritten to the new contract, and the rewrite is stricter, never looser:

- The old `counts-again` assertion (Space after END reaches CARRY round 1 with total 0 and zero set-downs) becomes: Space tap after END arms READY round 1 with total 0 and zero set-downs; only a press held past ARM_MS latches CARRY, and the follow-up assertion proves both directions (tap arms, hold plays).
- The old zero-length-hold note (Session 88 story line: a tap during READY settles at near-start phase) stays valid only for presses begun inside READY; a zero-length tap begun as a run-entry gesture records nothing. The leg asserts both sides.
- No tolerance is widened, no count is lowered, no timing window is stretched to make a leg pass. A leg that cannot pass as written FAILs the run.

FR-12 (ergonomics measure, exact). At 375x667 and 320x568: measure Start, Again, and HOLD rects with `getBoundingClientRect` in a real touch context and record all six numbers (width, height, short axis per control per viewport) in the leg detail. Every short axis must be at least 44 px. Reference floors (unchanged, no move): HOLD CSS min-height 56, Start and Again CSS min-height 44. A sub-44 short axis FAILs the run; no control is reclassified to pass.

FR-13 (red anchor, exact, behavior unchanged). `--red-anchor` against the pre-change tree still exits 2 and names every static mismatch on the base: the missing game file, the missing hub card, the cache bump (49 served with 50 expected after this wave's pin move), and the missing precache entry. A silent exit 2 FAILs: the run passes only if all four named findings appear. Hub-truth red anchor base `3f18607` is untouched and still exits 2 for its own reasons.

FR-14 (mechanical pins, exact,verified against the harness sources on main). Only the expected-constant pins move; no assertion is edited to satisfy a roster.

| Harness | Constant | Was | Becomes |
|---|---|---|---|
| `dev/trivet-proof.py` | cache expectation (static leg, PASS line, red-anchor message) | 49 | 50 |
| `dev/hub-truth-proof.py` | `CACHE_VERSION_EXPECTED` | 49 | 50 |
| `dev/tint-proof.py` | `EXPECTED_CACHE` | 49 | 50 |
| `dev/empty-hands-proof.py` | `SW_CACHE_EXPECTED` | 49 | 50 |

`PRECACHE_EXPECTED` stays 27 everywhere. Honest post-wave arithmetic this story is held to: hub-truth 14 games / 18 slots / cache 50 / precache 27; site-smoke 21 pages, cache 50/50, precache 27/27; touch-parity 14 games / 28 probes / 32 checks unchanged; ergonomics 14 pages unchanged totals; share-line 85/85 unchanged; daily-loop five rows unchanged. `dev/site-smoke.py`, `dev/touch-parity-proof.py`, `dev/ergonomics-proof.py`, `dev/share-line-proof.py`, and `dev/daily-loop-proof.py` take zero edits in this wave.

FR-15 (green runs). Green runs are required on the integration tree for this story to pass: trivet-proof exit 0 with every leg above PASS; hub-truth 14 games green with its red anchor still exiting 2; site-smoke 21 pages green; tint and empty-hands green at the bumped pin (mechanical constant only, zero served bytes from those games); touch parity 14 games and 32 checks green; ergonomics 14 pages green with 0 failed; share-line 85/85 and daily-loop unchanged. If a harness cannot go green on the integration tree, this story fails and the release does not cut. No Plan B skips a roster update.

## Acceptance criteria (BDD)

1. Given the integration tree, when `dev/trivet-proof.py` finishes, then every leg reports PASS and the exit is 0 inside 300 s.
2. Given ?seed=7 and ?seed=42, when the mirror leg runs, then crossings, per-round x, per-round pts, and totals read exactly 487 and 492 with all five round pts printed for seed 42 (97, 98, 98, 100, 99).
3. Given END, when a real Again tap lands, then the leg asserts READY round 1 with total 0 and zero set-downs, and a later real 0.9 s hold scores; the same holds for a Start tap from TITLE.
4. Given END, when Again is tapped twice inside ARM_MS, then zero set-downs and total 0 hold after both taps, and exactly one set-down follows a third press at or after ARM_MS.
5. Given a real set-down, when `#result-line` is read at READY plus 200 ms, READY plus 2000 ms, and during the next CARRY, then the round line is present each time and is replaced only by the next set-down.
6. Given a forced slip, when the 600 ms lock has passed, then the slip line is present and persists for the rest of the run.
7. Given CARRY mid-hold, when a synthetic pointercancel hits the latched id (noted as synthetic in the leg detail), then exactly one set-down is recorded and the round counts; pointercancel inside ARM_MS cancels to READY with zero set-downs.
8. Given CARRY with one finger latched, when a second finger presses and releases, then count and total are unchanged in both release orders.
9. Given CARRY, when the tab hides, then the leg first proves `document.hidden === true` with a frozen clock, then asserts no auto-fail, no auto-release, and resume from the frozen t.
10. Given Space held through a run, when auto-repeat fires, then `e.repeat` never starts a latch and exactly 5 set-downs result.
11. Given the old legs asserting END-press-to-CARRY, when this story lands, then they assert the new contract (tap arms, hold plays) with no relaxed tolerance.
12. Given Start, Again, and HOLD at 375x667 and 320x568, when each rect is measured, then all six short axes read at least 44 px with the numbers recorded.
13. Given the pre-change tree, when `--red-anchor` runs, then it exits 2 naming the missing game file, the missing hub card, the cache bump, and the missing precache entry.
14. Given the merged tree, when each standing harness runs, then hub-truth reports 14 games, 18 slots, cache 50, precache 27 green with red anchor exit 2; site-smoke reports 21 pages with 50/50 and 27/27; touch parity reports 14 games and 32 checks; ergonomics reports 14 pages with 0 failed; share-line stays 85/85 and daily-loop stays five rows.
15. Given a tree with the new bytes but old 49 pins, when any updated harness runs, then it FAILs (hard FAIL, not a warning).

## Design acceptance criteria (from Rook's contract, sections 9 and 10)

- Scenario: Again-tap proof. Given END, Again, first hold with a real duration and first release scoring, when the leg runs live, then all three are observed in the browser.
- Scenario: Settle-lock visibility. Given slip and per-round lines, when the 600 ms lock passes, then both persist per section 4.
- Scenario: Real-handler seams. Given second finger, pointercancel, tab freeze, and Space repeat, when each leg runs, then each is proven against the real handler (synthetic only where the browser cannot produce the input, noted in the leg).
- Scenario: mirror-42 format. Given the summary print, when it runs, then all five rounds appear totaling 492.
- Scenario: Short-axis measure. Given HOLD (CSS floor 56), Start (CSS floor 44), and Again (CSS floor 44), when each is measured at 375x667 and 320x568, then all numbers are recorded and all are at least 44, with no floor move.

## Out of scope

OUT OF SCOPE: zero website bytes in the pin half of this story (any `website/` diff in a pin-only edit fails review); no tuning-constant change beyond the ARM_MS row owned by Story 221 (all scoring constants byte-identical); no change to the TRIVET page, card, cache, or precache values themselves (Story 221 owns those); no change to share-line or daily-loop counts; no relaxed tolerance on any leg (mirror exact pts equality stays; overflow stays 0 px; 44 px stays a hard floor); no mirror-only pass claim; no skipped roster with a warning in place of a FAIL; no version tag, blog, Bluesky stage, deploy, or release chain by this story.

## Proof required in the dev record

PROOF: green run (PASS exit 0 inside 300 s) with per-leg output pasted (static constants with the ARM_MS row, mirror vectors 487 and 492 with per-round x and pts and the five-value seed-42 summary, entry tap from END and TITLE with zero set-downs then a scoring hold, held-past-ARM_MS settle, 200 ms must-play hold, double tap with zero set-downs then a latching third press, persistence at +200 ms, +2000 ms, and next CARRY with replacement, slip persistence to END, pointercancel one set-down with the synthetic note, second finger unchanged in both release orders, tab-hidden frozen clock with `document.hidden` proven, Space repeat exactly 5 set-downs, rewritten counts legs, blocked-storage zero writes, Space parity, overflow 0 px, Start/Again/HOLD numbers at least 44 px); `--red-anchor` output exiting 2 with all four named findings; green runs pasted for hub-truth (14 games, 18 slots, cache 50, precache 27, plus `3f18607` red anchor exit 2), site-smoke (21 pages, 50/50, 27/27), tint and empty-hands at the bumped pin, touch parity (14 games, 32 checks), ergonomics (14 pages, 0 failed); unchanged 85/85 and daily-loop runs pasted; `git diff` showing the four harness files with only new legs and the 49 to 50 pins.
