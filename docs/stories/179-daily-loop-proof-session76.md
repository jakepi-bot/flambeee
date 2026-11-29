# Story 179: daily-loop proof harness (Session 76, P1)

**Status:** Ready for development (Session 76, 2026-11-29).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (the guard; gates the PR, ships no website bytes).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** new `dev/daily-loop-proof.py` (or a clearly named extension of an existing harness, Kai's call). Zero website bytes: no change to `website/`, `scripts/`, `docs/ember-*.json`, or any file other than the harness itself.
**Depends on:** `flambeee-team/design-handoff.md` Section 3 (Session 76) and session-plan.md cut order; jakebot ruling B (session 76 daily-loop upgrade); red-anchor base `0a0a121`; stories 177 (Section 1 share strings) and 178 (Section 2 hub rows) as assertions, never as edits from this story.

## Context

Two user-visible changes and one cache bump land in one PR, and neither may silently regress: the TRACE share line must stay byte-exact against the screen, and the hub must keep naming all three daily modes with a day number that matches the TRACE page. This story adds a zero-website-bytes harness that proves the exact share strings, the WIN/LOSE copy paths, the clipboard-denied fallback, the hub's three rows with day-number parity and overflow checks, and a red-anchor leg against the pre-feature base so the harness demonstrably goes red without the feature.

## Functional requirements

FR-1 (zero website bytes). This story changes no file under `website/` and no file outside the harness. The harness repeats the expected share strings for assertion; the normative text lives in `website/games/trace.html`. On drift the harness fails and the page wins; the fix lands in the page, never in a harness-side fork of the copy.
FR-2 (static legs). The harness asserts: the hub holds exactly three daily entries naming Cinder, Wordfire, and TRACE with on-disk-resolvable links; `trace.html` holds the exact Section 1.2 share strings (byte match on both templates and the URL `https://flambeee.com/games/trace.html`).
FR-3 (browser WIN). At 1280x800 and 375x667, win a TRACE day with real input and assert the copied text equals the page's displayed day, outcome, moves, and percent. Day values are read from the page at assertion time (displayed D, M, P), so the harness cannot flake on a UTC boundary; it compares against what the page shows, not its own clock.
FR-4 (clipboard-denied leg, mandatory). Assert the fallback state shows (`Copy unavailable. Select the result text and copy it.`) and a fake success (`Copied`) never appears. If the browser cannot deny clipboard headlessly, record SKIP 3 for that leg with a loud reason line, never a pass. A skip must never read as a pass in the summary line.
FR-5 (browser LOSE). Exactly 80 moves (`LOSE_MOVES_ASSERT` = 80) produces the exact lose share text: `TRACE Day {D}: OUT OF MOVES after 80 moves, {P}% brushed. https://flambeee.com/games/trace.html`.
FR-6 (hub legs). At both viewports (1280x800, 375x667): all three entries visible with exact names/descs, each link returns 200 over local serve, the TRACE day number equals the page's own label on the same UTC day, and zero horizontal overflow (`scrollWidth - innerWidth` = 0).
FR-7 (red anchor). `--red-anchor` against base `0a0a121` exits 2 naming the missing share block (proves the harness goes red without the feature). `RED_BASE` = `0a0a121` lives in the harness.
FR-8 (exit discipline). PASS 0 = all pass; FAIL 1 = any fail (FAIL dominates SKIP: exit 1 if at least one FAIL even with skips); RED 2 = red-anchor red (only in `--red-anchor` mode); SKIP 3 = Playwright absent or narrowed path. No Playwright at all exits 3 with a loud line before any check runs. Narrowing flags (`--viewport=`, `--port`) follow the `dev/empty-hands-proof.py` discipline: each skipped leg prints `SKIPPED: <what> (reason: <flag>)`. Port busy refuses before spawn, exactly like the lightfare port-ownership rule; never kill a stranger process.
FR-9 (Plan B). If real clipboard reads are impossible in the test browser, assert via the page's own copied-text probe (what was passed to `writeText`) plus the visible `Copied` state, and state the substitution loudly in the output. If browser legs cannot run at all, static legs plus `--red-anchor` still gate the PR; the missing browser evidence ships as named follow-ups, not silent passes.

## Acceptance criteria (BDD, contract-verbatim where numbers/copy are concerned)

1. Given the Session 76 tree with Playwright present, when the harness runs unflagged, then every check passes and the exit code is 0.
2. Given base `0a0a121` without the share block, when the harness runs with `--red-anchor`, then it exits 2 naming the missing share block.
3. Given a browser that cannot deny clipboard, when the harness runs, then the denied leg exits SKIP 3 with a reason line and no other leg claims its result.
4. Given no Playwright installed, when the harness runs, then it exits 3 with a loud line before any check.
5. Given the shipped tree, when the static legs run, then the hub holds exactly three daily entries naming Cinder, Wordfire, and TRACE with links that resolve on disk, and `trace.html` holds the exact WIN template `TRACE Day {D}: EXIT REACHED in {M} moves, {P}% brushed. https://flambeee.com/games/trace.html` and LOSE template `TRACE Day {D}: OUT OF MOVES after 80 moves, {P}% brushed. https://flambeee.com/games/trace.html`.
6. Given a TRACE day lost at exactly 80 moves, when the LOSE leg runs, then the copied text equals the exact lose share string with the displayed D and P.
7. Given both viewports, when the hub legs run, then the TRACE day number equals the page's own label with zero horizontal overflow at 1280x800 and 375x667.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to `website/`, `scripts/`, `docs/ember-*.json`, or any file other than the harness); no version tag, blog, Bluesky stage, deploy, or cron change; no change to `dev/site-smoke.py`, `dev/trace-proof.py`, or `scripts/public-leg-probe.py`; narrowing flags never turn a skip into a pass.

## Proof required in the dev record

PROOF: full unflagged run log with the exit code (0 PASS); `--red-anchor` run log against base `0a0a121` exiting 2 naming the missing share block; clipboard-denied leg log showing the exact fallback string with `Copied` never appearing, or a loud `SKIPPED` line with the reason and exit 3 for that leg; WIN and LOSE browser legs at both viewports with copied-bytes-equals-expected-bytes; hub legs at both viewports with the 200s, day parity, and overflow zeros. Repeat-run note: 3/3 repeat runs green during sign-off; PASS requires 100 percent of non-skipped checks, and exactly one pre-authorized SKIP reason (clipboard-deny) is allowed.

## Notes

Normative source is contract Section 3 (3.1 harness legs, 3.2 formulas/units, 3.3 tuning table with `RED_BASE` `0a0a121`, `VIEWPORTS` 1280x800 + 375x667, exits 0/1/2/3, `LOSE_MOVES_ASSERT` 80, 3.4 edge cases, 3.5 Plan B, 3.6 BDD, 3.7 proof determinism) with reading choices 1-2 at the top (exact templates; `Copied` 2000 ms vs fallback string).
Check counts: static 4 (3 hub entries + share strings) + browser WIN 2 viewports + denied 1 + LOSE 1 + hub 2 viewports x 4 asserts + red-anchor 1. Run counts for sign-off: WIN copy 2/2, LOSE copy 2/2, denied-path fallback 2/2, midnight-pin static 1/1, hub midnight-boundary D/D+1 2/2, link targets on disk 3/3.
This story gates the same PR as 177 and 178 but contributes zero website bytes and no cache-bump line of its own.
