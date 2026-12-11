# Story 219: dev/trivet-proof.py plus standing roster updates (Session 88, P0c)

**Status:** Ready for development (Session 88, 2026-12-11).
**Author:** Quinn, Business Analyst.
**Priority:** P0c (the proof floor; Stories 217 and 218 never merge without its green run on the same tree).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** `dev/trivet-proof.py` (new) plus exact roster constants in `dev/hub-truth-proof.py`, `dev/site-smoke.py`, `dev/touch-parity-proof.py`, `dev/ergonomics-proof.py`. Zero website bytes (`git diff --stat` on `website/` must be empty when the roster half of this story lands alone; the new harness file is `dev/` only). No other files.
**Depends on:** Story 217 contract (every constant, literal, and transition this harness asserts); Story 218 values (card, cache 49, precache 27); `flambeee-team/design-handoff.md` Session 88 sections 7 and 8; `flambeee-team/session-plan.md` test plan and exit discipline. Same PR as 217 and 218 (one PR, one bump).

## Context

TRIVET scoring is a closed-form function of release timing against a seeded sway clock, which fails in two silent ways: a wrong mirror still returns plausible points, and an input bug can double-count or drop set-downs while the page looks fine. The floor is live proof, not a code read: a real Chromium at three viewports drives the core verb with real CDP touch press-hold-release, one press is asserted to equal one set-down, a double-fire is asserted to yield one result, five presses end a run, the forced slip fires at 8 s, the miss path scores 0, storage writes are asserted absent with storage blocked, Space parity holds, the deterministic ?seed=7 and ?seed=42 vectors match the in-page probe exactly, overflow reads 0 px, and HOLD clears 44 px. Every standing harness that hardcodes a game count moves in the same PR or the new card fails the old proof. That failure is the point of the roster: a 14th card against a 13-game proof is a hard FAIL, not a warning. No assertion may be relaxed to satisfy a roster. Two harnesses stay frozen on purpose: the share-line proof stays four games and 85 checks (TRIVET carries no share line), and the daily-loop proof stays five rows (TRIVET joins no Play today block).

## Functional requirements

FR-1 (shape and discipline, exact). New file `dev/trivet-proof.py` only for the harness half. Leg order: static, deterministic mirror (?seed=7, ?seed=42), browser core verb (1280x800 keyboard plus 375x667 touch), input-count legs (one press one set-down, double-fire, five-press run), forced slip, miss path, blocked-storage zero writes, Space parity, overflow (375x667 and 320x568), HOLD measure, red anchor. Each leg reports CHECK PASS or FAIL. Any FAIL fails the run. Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3. Port-scoped server with child-PID-only cleanup: preflight-bind the preferred port, refuse a busy port before spawn (exit 1, kill nothing but the spawned child). `RUN_BUDGET_S` 300 s wall; exceeding it FAIL-aborts with unfinished legs named. Missing Playwright prints the contract-exact missing line, runs zero probes, and exits 3, never green.

FR-2 (static leg, exact). Assert on the shipped tree: `website/games/trivet.html` exists; every CONFIG constant reads its required value (ROUNDS 5; FREQ 0.5; A0 90; GROW 12; AMAX 150; WOB 6; DROP_X 130; FIELD_HALF 160; MAX_HOLD 8.0; SETTLE_MS 600; SCORE_MAX 100; HOLD_MIN_PX 44); the scoring formula `pts = round(100 * max(0, 1 - |x| / DROP_X))` is present byte-stable; no localStorage, sessionStorage, IndexedDB, or cookie token appears anywhere in the file; no fetch, XHR, beacon, socket, or external URL appears anywhere in the file; cache reads 49 and precache reads 27 with `'./games/trivet.html'` after tint; the hub card sits after TINT with the exact name and desc; the hero reads fourteen.

FR-3 (mirror leg, exact). Python reimplementation of x(t), A(t), n(t), and pts, integers compared, 0 px deviation allowed on position, exact pts equality. Deterministic vectors from contract section 8, expert policy (first center crossing at or after 0.8 s), asserted against the in-page probe:
- ?seed=7: crossings at 0.977, 0.876, 1.046, 1.602, 0.957 s; x = -3.63, -2.35, -3.56, +2.59, -3.49 px; pts 97, 98, 97, 98, 97; total 487.
- ?seed=42: crossings at 1.798, 1.103, 1.295, 1.661, 1.650 s; x = -4.35, -2.73, +3.21, +0.31, +0.72 px; pts 97, 98, 100, 99; total 492.
Pass: crossing times, per-round x, per-round pts, and totals match exactly. A mirror-only pass never clears the browser legs.

FR-4 (browser and touch legs, exact). Real Chromium, real input, no synthetic events. CDP touch press-hold-release drives the HOLD control at 375x667 and 320x568; Space keydown/keyup drives it at 1280x800 with e.repeat ignored. Asserted: the core verb reaches SETTLE with real input at both phone viewports; one press produces exactly one set-down; two quick releases (double-fire) still yield one result; a full run reaches END in exactly five presses and five set-downs; forced slip fires once at 8.0 s with the exact slip line; the miss path scores 0 with the exact miss line; zero storage writes asserted with storage blocked (no localStorage, no sessionStorage, no IndexedDB, no cookie); keyboard Space release scores within the same band as touch; overflow 0 px at 375x667 and 320x568 in every state; HOLD short axis at least 44 px at both viewports. Touch veracity: real touchscreen.tap or CDP Input.dispatchTouchEvent in has_touch plus is_mobile contexts with maxTouchPoints asserted; page.mouse as touch is forbidden.

FR-5 (red anchor, exact). `--red-anchor` against the pre-change tree exits 2 and names every static mismatch on the base: the missing game file `website/games/trivet.html`, the missing hub card, the cache bump (48 served with 49 expected), and the missing precache entry `'./games/trivet.html'`. A silent exit 2 FAILs: the run passes only if all four named findings appear.

FR-6 (hub-truth roster, exact, verified against `dev/hub-truth-proof.py` on main). `GAMES_EXPECTED` 13 to 14. `BASE_GAMES`: 13 tuples ending TINT becomes 14 with the exact TRIVET tuple appended after TINT (name `TRIVET`, desc `Hold the hot tray while it sways, then let go over the center. Five trays, no saves.`, href `games/trivet.html`). `OFFLINE_SLOTS_EXPECTED` 17 to 18 (13 cards plus banner plus modal plus 2 brand marks becomes 14 cards plus the same 4). `OFFLINE_LOAD_SLOTS` 16 to 17. `ONLINE_IMAGES_WITH_SRC` 16 to 17. `CACHE_VERSION_EXPECTED` 48 to 49. `PRECACHE_EXPECTED` 26 to 27. Red anchor base `3f18607` unchanged, still exits 2 with the same four named findings. Any remaining 13, 17, 16, 48, or 26 game-count literal fails review.

FR-7 (site-smoke roster, exact, verified against `dev/site-smoke.py` on main). `PAGE_COUNT` 20 to 21 in the constant and in every count literal and summary string (STATIC, BROWSER, MOBILE denominators). `PRECACHE_EXPECTED` 26 to 27. `GAME_PAGES` gains `games/trivet.html` (13 game pages to 14). `GAME_ANCHORS` gains `games/trivet.html: ("#screen", "buttons")`. `MOBILE_SAMPLE` unchanged. Any remaining 20 or 26 page-count literal fails review.

FR-8 (touch-parity roster, exact, verified against `dev/touch-parity-proof.py` on main). `GAME_FILE` gains `trivet: website/games/trivet.html` (13 games to 14). `GAME_ORDER` gains trivet between trace and typewreck. `TAP_BUDGET` gains a trivet entry (single-digit budget stated in code). New TRIVET probe at 375x667 and 320x568: real CDP touch press-hold-release on the HOLD control reaches SETTLE with exactly one set-down per press, zero overflow. Full matrix 13 to 14 games and 26 to 28 touch probes; total checks 30 to 32 (28 probes plus 3 keyboard assertions plus 1 frozen-span check); every summary string updated. Green is 32/32 PASS. Never satisfy the roster by editing an assertion.

FR-9 (ergonomics roster, exact, verified against `dev/ergonomics-proof.py` on main). `GAME_FILE` and `GAME_ORDER` gain trivet between trace and typewreck (13 to 14). The ergo overflow scan moves 13 to 14 pages at both viewports. The TRIVET HOLD control is measured at both touch viewports and classified TRUE-44 with the measured rect numbers (short axis at least 44.0 px, hard FAIL below). The chrome control set is unchanged (TRIVET carries no declared chrome tap beyond its HOLD control, which the ergo leg measures). Never satisfy the roster by editing an assertion or by classifying a sub-44 control as layout-bound.

FR-10 (frozen, exact). `dev/share-line-proof.py` stays four games and 85 checks (TRIVET carries no share line; Story 218 owns that absence). `dev/daily-loop-proof.py` stays five rows (TRIVET joins no Play today block). Any count change to either fails review.

FR-11 (green runs). Green runs are required on the integration tree for this story to pass: trivet-proof exit 0; hub-truth 14 games green with its red anchor still exiting 2; site-smoke 21 pages green; touch parity 14 games and 32 checks green; ergonomics 14 pages green with 0 failed; share-line 85/85 unchanged; daily-loop unchanged. If a harness cannot go green on the integration tree, this story fails and the release does not cut. No Plan B skips a roster update.

## Acceptance criteria (BDD)

1. Given the integration tree, when `dev/trivet-proof.py` finishes, then every leg reports PASS and the exit is 0 inside 300 s.
2. Given ?seed=7 and ?seed=42, when the mirror leg runs, then crossings, per-round x, per-round pts, and totals read exactly 487 and 492 against the in-page probe.
3. Given real CDP touch press-hold-release at 375x667 and 320x568, when the input-count legs run, then one press yields exactly one set-down, a double-fire yields one result, and five presses reach END with five set-downs.
4. Given CARRY held with no release, when 8.0 s elapses in the browser, then a forced set-down fires once with the exact slip line.
5. Given storage blocked, when a full run completes, then zero storage writes are observed and the game plays silently end to end.
6. Given Space keydown/keyup at 1280x800, when the parity leg runs, then Space starts, releases score within the touch band, and e.repeat never starts a second latch.
7. Given the pre-change tree, when `--red-anchor` runs, then it exits 2 naming the missing game file, the missing hub card, the cache bump, and the missing precache entry.
8. Given the merged tree, when each standing harness runs, then hub-truth reports 14 games green with red anchor exit 2, site-smoke reports 21 pages, touch parity reports 14 games and 32 checks, and ergonomics reports 14 pages with 0 failed, while share-line stays 85/85 and daily-loop stays unchanged.
9. Given a tree with the 14th card but the old 13-game constants, when any updated harness runs, then it FAILs (hard FAIL, not a warning).
10. Given the landed roster half, when `git diff --stat` on `website/` is measured for the roster edits, then it is empty.

## Design acceptance criteria (from Rook's contract, sections 7 and 8)

- Scenario: Green run. Given the proof runs on the integration tree, when it finishes, then every leg reports PASS and the exit is 0 within 300 s.
- Scenario: Red anchor. Given `--red-anchor` on the pre-change tree, when it runs, then it exits 2 naming the missing game file, the missing card, the cache bump, and the missing precache entry.
- Scenario: Deterministic vectors. Given ?seed=7 and ?seed=42, when the mirror leg runs, then totals read exactly 487 and 492 with the stated per-round pts and x values compared against the in-page probe.
- Scenario: Skill gradient. Given a novice policy and an expert policy each played over seeded runs, when mean totals are compared, then the expert mean exceeds the novice mean by at least 80 points out of 500, with expert mean at least 420/500 and novice mean at most 320/500.

## Out of scope

OUT OF SCOPE: zero website bytes in the roster half (any `website/` diff in the roster edits fails review); no tuning-constant change; no change to the TRIVET page, card, cache, or precache values themselves (Stories 217 and 218 own those); no change to share-line or daily-loop counts; no relaxed tolerance on the mirror leg (exact pts equality); no mirror-only pass claim; no skipped roster with a warning in place of a FAIL; no version tag, blog, Bluesky stage, deploy, or release chain by this story.

## Proof required in the dev record

PROOF: green run (PASS exit 0 inside 300 s) with per-leg output pasted (static constants, mirror vectors 487 and 492 with per-round x and pts, core verb at both phone viewports, one-press one-set-down counts, double-fire single result, five-press END, forced slip at 8.0 s, miss 0 pts with exact lines, blocked-storage zero writes, Space parity, overflow 0 px, HOLD at least 44 px); `--red-anchor` output exiting 2 with all four named findings; green runs pasted for hub-truth (14 games plus `3f18607` red anchor exit 2), site-smoke (21 pages), touch parity (14 games, 32 checks), ergonomics (14 pages, 0 failed); unchanged 85/85 and daily-loop runs pasted; `git diff` showing every constant in FR-6 through FR-9 reading its Required value.
