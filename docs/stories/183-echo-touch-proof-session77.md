# Story 183: Echo Rounds touch proof harness (Session 77, P1)

**Status:** Ready for development (Session 77, 2026-11-30).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (the guard; gates the PR, ships no website bytes).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** new `dev/echo-touch-proof.py` (or a clearly named sibling; Kai's call). Zero website bytes: no change to `website/`, `scripts/`, `docs/ember-*.json`, or any file other than the harness itself.
**Depends on:** `flambeee-team/design-handoff.md` Section 4 (Session 77) and session-plan.md cut order; jakebot ruling A (Session 77 Echo Rounds parity day); red-anchor base `d2632b8`; stories 180 (touch surface), 181 (hub entry), and 182 (counter accounting on instrumented legs) as assertions, never as edits from this story; `dev/echo-fps-proof.py` thresholds, which stay unweakened.

## Context

Two user-visible changes (touch controls, detail view) and one cache bump land in one PR, and the desktop path must be proven unregressed: a parity fix that degrades the desktop build is dead on arrival. This story adds a zero-website-bytes harness that proves the desktop regression legs still pass at fps-proof thresholds, the touch legs work with real emulated touch at both phone viewports, touch adds nothing through the mouse path, and a red-anchor leg against the pre-feature base goes red without the feature. Proof must be live in a real browser; no green summary without the artifact path.

## Functional requirements

FR-1 (zero website bytes). This story changes no file under `website/` and no file outside the harness. The harness repeats expected numbers for assertion; the normative values live in the game file and the contract. On drift the harness fails and the game wins; the fix lands in the game, never in a harness-side fork of the numbers.

FR-2 (desktop regression legs). Mirror `dev/echo-fps-proof.py` thresholds exactly (that file stays unweakened): keyboard movement legs, arrow look rate, synthetic mouse drag look (100 px at `MOUSE_SENS` 0.0025 inside a 1 percent band, pitch sweep clamped at +-1.2 within 0.02, yaw wrap over 2.5 turns), pointer-lock acquire/release/re-lock with no restart and no ammo change, lock-denied fallback exact line, lit-hit gate (dark in-cone shot stands, lit-window shot clears, unlitHits canary stays 0), keyboard-only win leg at `?ammo=24`, synthetic pad structural leg (prints NOT HARDWARE), p95 at most 20.0 ms over 300 counted frames after 30 warmup, floor coverage 0.25 to 0.90, zero page errors. Frozen-span check: the FR-1 handlers and constants of Story 180 match base d2632b8 byte for byte (fail names the first divergent span).

FR-3 (touch legs, both viewports). At 375x667 and 320x568 with has_touch and is_mobile emulation, all via real CDP `Input.dispatchTouchEvent`: tap-start moves started false to true with `inputMode` touch and locked false; full-deflection stick hold 1 s moves the player at least 40 world units with drift at most 2 over 500 ms after release; 120 px look drag changes yaw 0.40 to 0.60 rad with pitch clamped inside +-1.2; FIRE tap drops ammo by exactly 1 with shots plus 1 and a reveal active while a 1 s hold fires at most 8; scripted aim plus the 500 ms pulse boost clears at least one lit target; scrollY 0, `scrollWidth <= innerWidth`, `scrollHeight <= innerHeight`, zero page errors, every button at least 44 px on both axes, per viewport.

FR-4 (additive check). A look-zone touch drag with no fire intent changes shots by 0 and ammo by 0 and never sets `inputMode` to `mouse`; yaw change during a pure stick hold stays within 0.05 rad; a touch tap-start is followed by a 500 ms window with zero `mousedown`-caused side effects (shots 0, no lock request).

FR-5 (red anchor). `--red-anchor` against base `d2632b8` exits 2 naming the missing touch surface (no touchstart listener, no `touch` inputMode, no FIRE/START buttons). `RED_BASE` `d2632b8` lives in the harness. A red run that passes is itself a FAIL of the harness (`RED did not reproduce`).

FR-6 (exit discipline). PASS 0 = all pass; FAIL 1 = any fail (FAIL dominates SKIP); RED 2 = red-anchor red, only in `--red-anchor` mode; SKIP 3 = Playwright absent or narrowed path. No Playwright at all exits 3 with a loud line before any check runs. Narrowing flags follow the existing harness discipline: each skipped leg prints `SKIPPED: <what> (reason: <flag>)`. Port busy refuses before spawn, never kills a stranger process. Counter legs run on uninstrumented URLs; `?ammo=24` legs reset or account for the Story 182 counter.

FR-7 (artifact). The harness writes its report to a stable path (Kai's call, reported in stdout) and prints the artifact path on its own line. No green summary without the artifact.

FR-8 (Plan B). If real CDP touch injection is impossible in the test browser, assert via dispatched TouchEvent construction in page context as a documented substitute, stated loudly in the output, with the missing CDP evidence as a named follow-up, never a silent pass. Static legs (frozen-span byte check, red-anchor) plus the desktop regression still gate the PR.

## Acceptance criteria (BDD, contract-verbatim where numbers/copy are concerned)

1. Given the Session 77 tree with Playwright present, when the harness runs unflagged, then every desktop regression check passes at fps-proof thresholds, every touch leg passes at 375x667 and 320x568, and the exit code is 0 with the artifact path printed.
2. Given base d2632b8 without touch handlers, when the harness runs with `--red-anchor`, then it exits 2 naming the missing touch surface.
3. Given a touch look drag with no fire intent, when the additive check runs, then shots and ammo are unchanged and `inputMode` never reads `mouse`.
4. Given no Playwright installed, when the harness runs, then it exits 3 with a loud line before any check.
5. Given CDP touch unavailable in the test browser, when the harness runs, then the touch legs exit SKIP 3 each with the reason printed, the desktop regression still runs, and no skip reads as a pass.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to `website/`, `scripts/`, `docs/ember-*.json`, or any file other than the harness); no version tag, blog, Bluesky stage, deploy, or cron change; no change to `dev/echo-fps-proof.py` thresholds, `dev/site-smoke.py`, `dev/trace-proof.py`, or `scripts/public-leg-probe.py`; narrowing flags never turn a skip into a pass.

## Proof required in the dev record

PROOF: full unflagged run log with exit code 0; `--red-anchor` run log against base d2632b8 exiting 2 naming the missing touch surface; additive-check log (shots +0, ammo +0, `inputMode` never `mouse`); touch legs at both viewports (stick displacement, look delta, fire counts, lit clear, no-scroll/no-overflow, button sizes); desktop regression at fps-proof thresholds with the frozen-span byte check; artifact path printed on its own line. Repeat-run note: 3/3 repeat runs green during sign-off; PASS requires 100 percent of non-skipped checks with exactly one pre-authorized SKIP reason (CDP touch unavailable).

## Notes

Normative source is contract Section 4 (4.1 harness legs, 4.2 formulas/units, 4.3 tuning table with `RED_BASE` d2632b8, viewports 375x667 + 320x568, exits 0/1/2/3, 4.4 edge cases, 4.5 Plan B, 4.6 BDD, 4.7 proof determinism).
Check counts: desktop regression 12 (11 fps-proof checks + frozen-span check) + touch 6 legs x 2 viewports + additive 3 + red-anchor 1.
Cut order: this story must ship with 180; it gates the same PR but contributes zero website bytes and no cache-bump line of its own.
