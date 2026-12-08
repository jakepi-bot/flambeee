# Story 209: check-08 detail label prints the live pad value (Session 85, P1)

**Status:** Ready for development (Session 85, 2026-12-08).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (label fix in the same proof family as 208; cut before 208 if the wave runs short, per the plan cut order 209 first, then 210, never 208).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** `dev/echo-fps-proof.py` only, check-08 detail format (base lines 1100-1103: the `gamepadConnected=%s` slot prints the always-`False` `pad_seen` local). Label text only. No other files.
**Depends on:** `flambeee-team/design-handoff.md` Story 209 contract (Session 85, Rook); `flambeee-team/session-plan.md` scope (jakebot constraint 3: label text only, two headless coverage gaps stay named as open); issue #259 (item 1 fixed by this story, item 2 stays open).

## Context

The check-08 detail line in `dev/echo-fps-proof.py` prints the `pad_seen` local (always `False`) under the `gamepadConnected` label, while the live enforcement guard above it reads the real probe value (`page.evaluate('window.__echo.gamepadConnected')`). The guard is correct; the label lies. On headless runs with no gamepad both values read `False`, so the visible text is unchanged on that path, but for the wrong reason. A reader of the log cannot tell whether the probe was consulted. This story prints the live probe value read at detail time in the same slot and changes nothing else. It closes #259 item 1. It does not touch #259 item 2 (the two headless coverage gaps), which stays named and open below.

## Functional requirements

FR-1 (the one-line change, exact). At the check-08 detail format (base lines 1100-1103), print the live `gamepadConnected` probe value read at detail time (`window.__echo.gamepadConnected`, the same probe the guard above enforces) instead of the always-`False` `pad_seen` local. The detail string keeps every existing field (`outcome`, `over`, rooms `3/3`, cleared `15/15`, shots, `ammoLeft`, `litHits`, `gamepadConnected`, page error count). Unit of the changed slot: boolean (`True`/`False` as reported by the probe).

FR-2 (invariant, exact). The enforcement guard above the detail (`if page.evaluate('window.__echo.gamepadConnected') is True: return False, ...`) and every threshold, assertion, shot count, room expectation (`EXPECT_ROOMS` 3, `EXPECT_TARGETS` 15), and `WIN_SCRIPT_AMMO` value are byte-identical base vs fixed. No behavior change, no new logic reading `pad_seen`. The `pad_seen` local is removed or left unused only as the minimal diff requires.

FR-3 (differential proof, exact). Base vs fixed run on the same tree and seed: identical pass/fail outcomes on every check; the only diff in output is the check-08 detail string. Any outcome flip is a FAIL of this story.

FR-4 (#259 bookkeeping, exact). Item 1 (this mislabel) is fixed and closed by this story. Item 2 (the two headless coverage gaps) stays named as open in this story file and is not claimed, closed, or silently narrowed.

## Acceptance criteria (BDD)

1. Given check-08 completes, when the detail line renders, then the `gamepadConnected` slot shows the live probe value read at detail time.
2. Given the base file and the fixed file run on the same seed, when both finish, then pass/fail outcomes are identical and only the check-08 detail string differs.
3. Given the guard line above the detail, when diffed base vs fixed, then it is byte-identical, and every threshold and expectation reads its base value.
4. Given issue #259, when this story closes, then item 1 is fixed and item 2 (two headless coverage gaps) is still named as open.
5. Given a headless run with no gamepad, when the detail renders, then it prints `False` (same visible text as before, now for the right reason) and the outcome is unchanged.
6. Given a gamepad-present run (synthetic or real), when check-08 finishes, then the detail prints the live `True` and the guard behavior is unchanged (the keyboard-only leg still fails before the detail matters).

## Design acceptance criteria (from Rook's contract, Story 209)

- Scenario: Live label. Given check-08 completes, when the detail line renders, then the `gamepadConnected` slot shows the live probe value read at detail time.
- Scenario: Differential run. Given base vs fixed on the same seed, when both finish, then pass/fail outcomes are identical and only the check-08 detail string differs.
- Scenario: Frozen guard. Given the guard line above the detail, when diffed base vs fixed, then it is byte-identical.
- Scenario: Issue split. Given issue #259, when the story closes, then item 1 is fixed and item 2 (two headless coverage gaps) is still named as open.

## Out of scope

OUT OF SCOPE: no guard, threshold, assertion, shot count, room expectation, or ammo constant change; no fix for #259 item 2 (the two headless coverage gaps stay open and named); no wider check-08 rewrite; no change to any game file, the hub, `sw.js`, or any other harness; no version tag, blog, roadmap or What's New entry, Bluesky stage, deploy, or release chain by this story. Same proof-floor branch as 208 is acceptable but the commits stay separate.

## Proof required in the dev record

PROOF: differential run (base vs fixed, same environment, at least one full check-08 pass each) with both outputs pasted showing identical outcomes and the detail string as the only diff; `git diff` of the guard line and thresholds showing byte-identical; statement that #259 item 2 remains open with the two gaps named.
