# Story 208: TRACE touch-parity probe, day-seed independence (Session 85, P0)

**Status:** Ready for development (Session 85, 2026-12-08).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (the session; never cut. Cut order names 209 then 210 first, never this story).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** `dev/touch-parity-proof.py` only, function `leg_trace` (defect line 929: `button_center(page, "#btnUp")`). Zero website bytes (`git diff --stat` on `website/` must be empty when this story lands). No other files.
**Depends on:** `flambeee-team/design-handoff.md` Story 208 contract (Session 85, Rook); `flambeee-team/session-plan.md` scope, cut order, and jakebot constraints; RED before-state `dev/proof-logs/touch-parity-green-b29b073.txt` lines 31-32 and 44-45.

## Context

The TRACE leg of the touch-parity probe taps `#btnUp` unconditionally after the forge. On UTC day seeds that wall the cell above START, the tap is a legal silent no-op: the game `move()` returns with position unchanged and the check FAILs at both viewports. On D=20794 the log reads `pad tap pos {'r': 2, 'c': 1}->{'r': 2, 'c': 1} (moved=False)` at 375x667 and 320x568 (lines 31-32, 44-45 of the b29b073 log). The same check passed on D=20791, D=20792, D=20793. The instrument is the defect, not the game: the probe asserts a fixed direction while the level is day-seeded. The game already exposes everything the probe needs as read-only state at `website/games/trace.html:999` (`window.__trace`): `pos()` returns `{r, c}`, `walls()` returns the sorted array of `"r,c"` string keys built by `cellKey(r,c) = r + ',' + c` (line 192), `config().GRID` returns 9. Pad buttons are `#btnUp`, `#btnRight`, `#btnDown`, `#btnLeft`. The forge guarantees at least one open neighbor of START or the level is unwinnable, a property `dev/trace-proof.py` already proves for sampled seeds.

## Functional requirements

FR-1 (state read, exact). After the forge in `leg_trace`, read `pos()`, `walls()`, and `config().GRID` through `window.__trace`. Build the wall key set from the `walls()` array. No new surface on `trace.html`, no gameplay edit, no gameplay driver. `page.mouse` stays forbidden as touch; the existing CDP touch forge path and `check_touch_context` are unchanged.

FR-2 (chooser, exact). Candidate cells from START in fixed order: up `(-1,0)`, right `(0,+1)`, down `(+1,0)`, left `(0,-1)`. For each candidate `nr = pos.r + dr`, `nc = pos.c + dc`: skip when out of bounds (`nr < 0`, `nc < 0`, `nr >= GRID`, `nc >= GRID`); skip when the `"r,c"` key is in the wall set. Pick the first survivor. There is no fallback to a fixed direction and no preferred-Up shortcut: fixed order or nothing.

FR-3 (tap, exact). Tap the pad button for the chosen direction by DOM id: up `#btnUp`, right `#btnRight`, down `#btnDown`, left `#btnLeft`. Exactly one tap. It counts as 1 of the 8-tap trace budget. `TAP_BUDGET_TRACE` stays 8; full-leg `counter.n` must stay `<= 8`. Timing sleeps (0.4 s after Start, 0.05 s CDP steps, 0.5 s after forge and after tap) are unchanged.

FR-4 (assertion, exact). Read `pos()` again after the tap. PASS iff the new pos equals exactly the chosen cell (`p1.r == chosen.r and p1.c == chosen.c`). This is stronger than `p0 != p1`. A wall tap is a silent no-op in the game, so any mismatch or non-move is FAIL with expected vs actual in the detail string. The `moved` flag may still be reported in the detail string but it is not the gate.

FR-5 (no candidate, exact). If no candidate is open, FAIL loudly with the position and the full wall list in the detail string. Never tap blind. This branch should be unreachable in practice (an unwinnable level belongs to `dev/trace-proof.py`), but the contract requires it.

FR-6 (pin-day leg, exact). Add a `--pin-day` flag (or equivalent clock-freeze init script) that runs the TRACE probe at a supplied UTC day index by freezing the page clock before load (for example `add_init_script` overriding `Date.now` to `D * 86400000` plus a noon offset) and deriving the expected day index from the same D. The flag must not change the default run: unpinned invocation runs the real day exactly as before. Pin applies to the TRACE probe leg only. Evidence days: D=20794 (measured wall above START from the fixed drawn stroke, day skeleton `(7,2),(7,3),(7,4)`), D=20795 (real day 2026-12-08 UTC), D=20813 (forced wall above START: START `(6,2)`, skeleton contains `(5,2)`, verified against the shipped mirror `dev/trace-proof.py derive_v2`).

FR-7 (exit discipline, exact). Preserve PASS 0 / FAIL 1 / RED 2 / SKIP 3 and `--red-anchor` behavior unchanged. Full-matrix wall time must land inside the 300 s harness budget.

FR-8 (zero website bytes, exact). No edit to any file under `website/`. `website/sw.js` stays `CACHE_VERSION` 46.

## Acceptance criteria (BDD)

1. Given a pinned UTC day whose START cell is walled above (D=20794), when the TRACE probe runs at either viewport (375x667, 320x568), then it taps an open direction (not Up), the detail names the destination cell, and the check PASSes with `moved=True` to exactly that cell.
2. Given the real day (D=20795), when the TRACE probe runs at both viewports, then the check PASSes with the chosen open cell named in each detail line.
3. Given a forced wall-above-START seed (D=20813: START `(6,2)`, skeleton contains `(5,2)`), when the TRACE probe runs at both viewports, then the check PASSes without tapping the wall.
4. Given a wall in the tapped direction (mutation control: harness pointed at a walled cell), when the tap lands, then the check FAILs because the resulting pos does not equal the chosen cell.
5. Given no open neighbor of START, when the chooser runs, then the check FAILs loudly with the position and the full wall list, and no pad tap is issued.
6. Given the full matrix on the real day, when it completes, then the summary reads 30/30 with exit 0 and no FAIL lines, inside the 300 s budget (13 games x 2 viewports plus desktop regression legs and the TINT pair).
7. Given `--red-anchor f20c9c3`, when it runs, then it exits 2 with unchanged behavior (SALTLINE missing).
8. Given the diff of the change, when inspected, then only `dev/` files differ and `website/` differs by zero bytes, with `CACHE_VERSION` still 46.

## Design acceptance criteria (from Rook's contract, Story 208)

- Scenario: Pinned failure day. Given D=20794 at either viewport, when the TRACE probe runs, then it taps an open direction (not Up), the detail names the destination cell, and the check PASSes.
- Scenario: Real day. Given D=20795 at both viewports, when the TRACE probe runs, then the check PASSes with the chosen open cell named in each detail line.
- Scenario: Forced wall above START. Given the forced seed at both viewports, when the TRACE probe runs, then the check PASSes without tapping the wall.
- Scenario: Wall tap control. Given a wall in the tapped direction, when the tap lands, then the check FAILs because the resulting pos does not equal the chosen cell.
- Scenario: No open neighbor. Given no open neighbor of START, when the chooser runs, then the check FAILs loudly with the position and the full wall list, and no pad tap is issued.
- Scenario: Full matrix. Given the real day, when the matrix completes, then the summary reads 30/30 with exit 0 and no FAIL lines, inside 300 s.
- Scenario: Red anchor. Given `--red-anchor f20c9c3`, when it runs, then it exits 2 with unchanged behavior.
- Scenario: Zero website bytes. Given the diff, when inspected, then only `dev/` files differ and `website/` differs by zero bytes.

## Out of scope

OUT OF SCOPE: no edit to `website/games/trace.html` or any game file, the hub, the modal map, the nav, or any asset; no tap budget change (8 stays 8); no new probe method on the page; no mouse substitution for the touch path; no change to `dev/trace-proof.py`, `dev/echo-fps-proof.py`, or any other harness; no `sw.js` change or cache bump (46 stays); no version tag, blog, roadmap or What's New entry, Bluesky stage, deploy, or release chain by this story; no #265/#259-item-2/#238/#237 work; no TINT countdown or Play today row (Stories 211/212 own those as deferred specs).

## Proof required in the dev record

PROOF: pinned TRACE runs on 3 distinct UTC days (D=20794, D=20795, D=20813) x 2 viewports (375x667, 320x568), 6/6 PASS, each detail naming the chosen destination cell with `moved=True` to exactly that cell, logs pasted; full matrix once on the real day reading 30/30 exit 0 with no FAIL lines and wall time inside 300 s, log pasted; `--red-anchor f20c9c3` exiting 2 with unchanged output, log pasted; `git diff --stat` showing only `dev/` files and zero `website/` bytes with `CACHE_VERSION` 46 confirmed.
