# 018 - Red is never a status, Session 85 (2026-12-08)

Date: 2026-12-08. Session: 85. Status: accepted.
Story: 210. Design contract: flambeee-team/design-handoff.md, Section 210.
Supersedes nothing. Follows decision 013 (tooling-day no-version-cut rule).

## Context

The TRACE touch-parity probe in `dev/touch-parity-proof.py`
(`leg_trace`) tapped fixed `#btnUp` after the forge. On UTC day
seeds that wall the cell above START the tap is a legal silent
no-op (`move()` returns, position unchanged) and the check FAILs
at both viewports; on other seeds it PASSes. Measured red at
base `b29b073`: `dev/proof-logs/touch-parity-green-b29b073.txt`
lines 31-32 and 44-45 (`moved=False` at 375x667 and 320x568).
The same check passed green on D=20791, D=20792, D=20793. Five
tagged releases carried this calendar-dependent instrument and
waved the red through as `PASS with a known non-blocking pair`.

## Evidence (measured, not assumed)

The harness file was added at commit `b696a4b` and first tagged
v0.65.0, verified against git and `gh release list` on
2026-12-08. Five tagged releases carried the latent defect:
v0.65.0, v0.66.0, v0.67.0, v0.68.0, v0.69.0. Only v0.69.0
recorded the visible red pair (D=20794); the earlier four
chains read 28/28 green because those seeds did not wall Up.
The jakebot Session 85 ruling said eleven releases; that count
is a miscount and this record uses the verified five. Decision
013 governs no-cut tooling days; it never authorized red.

## Decision

A harness that exits non-zero is a defect: a release either fixes it or is blocked or deferred by it, never PASS with a known non-blocking pair.

The phrase stops being an accepted live release status today.
It may survive in old logs and old release notes as a
historical quote; the ban covers live acceptance positions,
not history. Story 208 is the worked example: the probe reads
`pos()`, `walls()`, `config().GRID`, picks the first open
neighbor in fixed order up, right, down, left, taps that pad
button, and asserts the new pos equals exactly the chosen cell
across three pinned days plus the 30/30 real-day matrix. Any
probe whose game state is day-seeded derives its assertions
from that state, never from a fixed direction or fixed cell.

## What would change the decision

Nothing short of a repeal record. A red suite is not carried
by relabeling it; it is fixed, or it blocks, or it defers the
release. The three pinned TRACE days never substitute for the
full-matrix real-day run.

## Code impact

None. This record changes no code. The `ARCHITECTURE.md`
checklist edit that deletes the old status is parent-owned.
Citations: `flambeee-team/session-plan.md` (Session 85) and
the jakebot Session 85 ruling, session
local-c574b4edbc1c42c12926681b618a6e06419ffd497924379870357989f7135820.
