# Story 215: EMPTY HANDS instrument close-out (Session 87, P1 tooling plus one guard)

**Status:** Ready for development, Session 87, 2026-12-10.
**Author:** Quinn, Business Analyst.
**Priority:** P1 tooling plus one guard (cut order: 215a, then 215c, then 215b; 214 always first).
**Assigned to:** **Kai** (dev/empty-hands-proof.py, all three items), **Riven** (one guard in website/games/empty-hands.html `accepts` only).
**Files touched:** `dev/empty-hands-proof.py` (items a, b, c), `website/games/empty-hands.html` (item a guard in `accepts` only), `dev/fixtures/wait-rename-evasion.html` (new fixture, item b), `website/sw.js` (`CACHE_VERSION` 47 to 48, one line, shared with 214).
**Depends on:** `flambeee-team/design-handoff.md` Story 215 contract (Session 87, Rook, binding); `flambeee-team/session-plan.md` jakebot binding constraints 1 through 8; decision 018 (red is never a status).

## Context

Issue #265 carries three instrument gaps that keep the EMPTY HANDS harness weaker than it looks: `accepts` returns a deal for levels that do not exist, gate 6 is a substring scan a rename evades, and the browser leg validates one board per viewport so the page and the mirror can drift silently. This story closes all three with a named contract for invalid levels, a structural no-waiting check with a fixture that proves the old scan evades, and an 8 board page versus mirror cross check at both viewports. Per decision 018, a green with no red behind it does not count, so every item ships with a red anchor.

## Exact copy (frozen, do not paraphrase)

Item A RangeError message shape: `level out of range: ` plus the received value (for example `level out of range: 0`). No deal object returns on invalid input. No silent null. BUST titles stay `OUT OF COINS` at purse 0 and `PURSE SHORT` otherwise. No third title. Gate 6 secondary line prints as `ADVISORY` with hit lines; deletion of the old word list is forbidden without a new decision record.

## Functional requirements

FR-1 (item a guard, exact). `accepts(R, level)` throws RangeError with message `level out of range: ` plus the received value when level is not an integer or level is below 1. Valid levels are integers 1 to 6 with full deal. Integers above 6 clamp to level 6 shape: `rowLenFor` and `slackFor` clamp to index 5, 12 coins, slack 0. Return shape on valid input is exactly `{row: number array copy, optimal: integer coins, purse: integer coins}`. The function never returns a deal for invalid input and never returns null silently. The guard lives inside `accepts` before any deal math. Game state unchanged on throw.

FR-2 (item a harness, exact). The harness asserts: for each of levels [0, minus 1, 1.5, NaN, level string 2, undefined] the page call throws RangeError, 6 of 6 throw; for levels 1 to 6 it returns with row length equal to N_PER_LEVEL[level minus 1], that is 8, 9, 10, 11, 12, 12 in order, 6 of 6 lengths match. Edge probes [0.5, null, Infinity] plus minus 5 and string and 7 and 99 clamp checks are logged: 0.5, null, Infinity, minus 5 throw; 7 maps to 12 coins and 99 maps to 12 coins. Red anchor: the pre-change tree returns a deal for level 0 instead of throwing, so the new leg FAILs naming `accepts(0)`.

FR-3 (item b primary scan, exact). Gate 6 becomes two lines. Primary: structural scan over the property and attribute surface the page actually binds. The harness collects at runtime and by parse: all button innerText plus id plus class plus aria-label plus data-action, all addEventListener first arguments plus handler source names, all onclick and onkey attributes, and window.__empty keys. It normalizes to lower case tokens and asserts zero tokens equal any waiting stem (pass, hold, skip, undo, wait, defer, stall, pause) when bound to a click or keydown handler or a button control. Context window note: the old 60 char window stays only on the secondary line.

FR-4 (item b secondary scan, exact). The old `WAITING_WORDS` substring scan (pass, hold, skip, undo) with its 60 char window stays, logged as ADVISORY only, never PASS or FAIL by itself. Hit lines print as ADVISORY. Deletion is forbidden without a new decision record. Quiet deletion fails the gate.

FR-5 (item b fixture, exact). Fixture path: `dev/fixtures/wait-rename-evasion.html`. Minimal page with a button `data-action` defer bound by addEventListener click that performs a waiting action. Old scan reads it clean (0 hits, evasion proven). New structural leg reads it dirty (1 hit on the bound defer control). The pre-change EMPTY HANDS tree plus this fixture must FAIL the new leg for the right reason (structural hit, not substring hit). If Kai places the fixture elsewhere, this story file must quote the final path before the dev wave builds.

FR-6 (item c cross check, exact). The browser leg cross checks 8 seeded boards, page against mirror. Exact R values: 4000, 4001, 5000, 6000, 7000, 8000, 9000, 9001 across levels 1, 1, 2, 3, 4, 5, 6, 6. Seed rule: R = 3000 plus L times 1000 plus s with pinned pairs (L1 s0, L1 s1, L2 s0, L3 s0, L4 s0, L5 s0, L6 s0, L6 s1). Comparison surface per board: deal row array exact, optimal integer exact, purse0 integer exact, level integer exact, 0 coins deviation allowed, string compare on deal row join exact. Page source of truth: window.__empty.accepts(R, L) evaluated in page plus window.__empty.row() after reset on the dealt level. Mirror source of truth: the harness mulberry32 plus optimal_spend plus slack formula. Both viewports run the same 8, so 16 comparisons and 64 field checks. PASS only on 8 of 8 boards matching on all four fields at both viewports.

FR-7 (item c seeded math, exact). dealSeedFor: seed = ((R plus level times 7919) mod 4294967296 plus 4294967296) mod 4294967296 [uint32]. LEVEL_SEED_STEP 7919, SEED_MOD 4294967296. rowLenFor index i = level minus 1 for level 1 to 6, else 5 for level above 6. slackFor same index rule from SLACK_PER_LEVEL [3, 2, 1, 0, 0, 0]. valAt: x = v minus (t minus 1) times 1, floored at 1. SHRINK_STEP 1, SHRINK_FLOOR 1. optimalFor: range DP over dealt row. purse0 = optimal plus slack. Sim gates frozen: L6 greedy win rate in [0.15, 0.60], solver minus greedy gap at least 25.0 points, L6 random win rate at most 0.10, solvable 200 of 200 per level, monotone 200 of 200 per level, never give 0 of 200 per level. SEED_BASE 3000, RUNS_PER_LEVEL 200, 1200 boards total.

FR-8 (harness flags, exact). Harness states: PASS 0, FAIL 1, RED 2, SKIP 3. Narrowed runs (--sim-only, --viewport, --port) print one loud SKIPPED line per flag. Exit 3 when green, exit 1 when any CHECK FAILs. FAIL dominates SKIP. SKIP never masks FAIL.

FR-9 (cache, exact). Same one bump 47 to 48 as 214, same PR. `CACHE_VERSION` 48, `PRECACHE_URLS` 26 entries. The grep gate `grep -rn "CACHE_VERSION" dev/ | grep -n 47` returns nothing after the bump.

FR-10 (red anchor, exact, decision 018). Red is never a status. The pre-change tree FAILs the new checks for the right reason: accepts(0) returns a deal, the defer fixture evades the old scan, the cross check has no mirror compare. The red anchor run exits 2 (or 1 where the harness maps FAIL) naming the pre-fix coin width 26 and the missing arbitration and guard legs. Any red blocks the cut.

FR-11 (Plan B, exact). If the structural scan proves flaky on clean copy like passport, fallback is allowlist plus structure, not back to substring: keep the structural surface, add `dev/wait-allowlist.txt` with one token per line starting empty at 0 lines, require every primary hit to be absent from the allowlist, one line reason per addition in the PR. Past 10 lines, stop and bring the decision back to Rook. If the accepts throw breaks an unknown caller, fallback is a named sentinel object {error: LEVEL_RANGE} with the harness asserting error equals LEVEL_RANGE on the same 6 plus 3 invalid inputs. Throwing is primary. If the 8 board cross check cannot run in the browser leg for time reasons, fallback is 8 boards in sim only plus 2 boards live per viewport (R 4000 L1 and R 9000 L6). Never ship with fewer than 8 boards compared somewhere.

## Acceptance criteria (BDD)

```gherkin
Given accepts called with level 0, when the call runs, then it throws RangeError naming 0 and returns no deal.
Given accepts called with level minus 1, 1.5, NaN, string 2, and undefined, when each runs, then each throws RangeError (6 of 6 invalid inputs throw including 0).
Given accepts called with levels 1 to 6, when each runs, then each returns a row with length 8, 9, 10, 11, 12, 12 in order.
Given the defer fixture page, when the old substring scan runs, then it reports 0 hits, and when the new structural scan runs, then it reports at least 1 hit on the bound defer control.
Given the pre change tree, when the new accepts leg and the new structural leg run, then both FAIL for the right reason (deal returned for 0, structural miss or substring evasion documented).
Given the 8 pinned boards 4000, 4001, 5000, 6000, 7000, 8000, 9000, 9001 at 375x667 and 320x568, when page accepts is compared to the mirror, then all 4 fields match on 8 of 8 boards at both viewports.
Given a narrowed run with --sim-only, when all executed checks pass, then the harness prints one SKIPPED line per flag and exits 3; when any check fails, then it exits 1.
Given the merged wave, when sw.js is diffed, then CACHE_VERSION moves 47 to 48 on one line and precache stays 26.
```

## Files in scope

`dev/empty-hands-proof.py` (all three items), `website/games/empty-hands.html` (one guard in `accepts` only), `dev/fixtures/wait-rename-evasion.html` (new fixture), `website/sw.js` (one line 47 to 48 shared with 214).

## Out of scope

No rule, tuning, level count, or art change. `N_PER_LEVEL`, `SLACK_PER_LEVEL`, `VMIN`, `VMAX`, LEVEL_SEED_STEP 7919, SEED_MOD 4294967296, the DP and scoring stay byte-identical. No clamping change above 6 without Rook. No new game, no hub change, no issue other than #265. No version tag, blog, roadmap, What's New, post, deploy, or release chain by this story (the release wave owns v0.71.0).

## Proof required in the dev record

PROOF: `dev/empty-hands-proof.py` exit 0 with accepts 6 of 6 lengths plus 6 of 6 throws minimum (9 of 9 with edges), fixture old scan 0 hits and new scan at least 1 hit, cross check 8 of 8 boards match at both viewports (64 field comparisons), sim gates 1200 boards green (solvable 200 of 200 per level, L6 greedy in [0.15, 0.60], gap at least 25.0, L6 random at most 0.10, monotone 200 of 200, never give 0 of 200); red anchor on the pre-change tree exits 2 or 1 for the right reason; `dev/touch-parity-proof.py` 30 of 30 exit 0; `dev/share-line-proof.py` 85 of 85 exit 0; `dev/site-smoke.py --local` exit 0, 20 pages, cache 48; `dev/hub-truth-proof.py` exit 0 with cache 48; logs pasted.
