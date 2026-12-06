# Story 202: Daily-loop proof harness, four rows (Session 83, P0b)

**Status:** Ready for development (Session 83, 2026-12-06). **Red leg first per cut order.** The red anchor must exist and be red against `7628ba1` before 201 merges.
**Author:** Quinn, Business Analyst.
**Priority:** P0b (proof gate for 201; never ships without 201 and 201 never ships without it; if the wave runs short both are cut together as one unit).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** `dev/daily-loop-proof.py` only; zero website bytes (`git diff --stat` on `website/` must be empty when this story lands). No other files.
**Depends on:** `flambeee-team/design-handoff.md` Story 202 contract (Session 83, Rook); `flambeee-team/session-plan.md` scope and cut order; Story 201 row literal (the exact afterglow key/name/desc/playLink this harness gates); jakebot ruling A binding constraints (demonstrated red anchor, row identity not count, both viewports, cut order).

## Context

`dev/daily-loop-proof.py` is green 12/12 on main but hardcodes exactly three hub rows: `HUB_ROWS` lists cinder/wordfire/trace, `check_static_hub` asserts `len(objs) == 3` with `want 3 rows` detail, first-two verbatim descs plus TRACE fragments, `trace`-only day-expr branch, copy budgets over three rows, and a `3 rows` success string; `leg_hub` asserts `#playToday` visible `with 3 resolvable rows` and a `3 rows visible` success string; `RED_BASE = "0a0a121"` reads `RED_BASE:website/games/trace.html` for missing share strings. Every one of those assumptions must move to four rows in the fixed order cinder/wordfire/trace/afterglow, and the red anchor must move from `0a0a121` to `7628ba1` so the counterfactual is the missing Afterglow row, not the old share block. The 85/85 share-line harness remains the permanent share proof; the old `0a0a121` anchor is retired by this contract.

## Functional requirements

FR-1 (HUB_ROWS, exact). Extend `HUB_ROWS` to four tuples in fixed order cinder/wordfire/trace/afterglow with the exact 201.1 literal: key `afterglow`, name `Afterglow daily run`, desc `One seeded field per UTC day. Clear levels, then copy your result.`, playLink `games/afterglow.html`. No other key/name/desc/playLink constant moves.

FR-2 (replace every hardcoded 3-row assumption). Replace every one, not just the count: `len(objs) == 3` becomes `len(HUB_ROWS)` (four); want-keys/names/links derive from `HUB_ROWS`; the static desc check covers every row except TRACE (TRACE keeps its fixed fragments; cinder/wordfire/afterglow assert verbatim descs); the hub-leg row loop and link loop cover four rows; success/failure strings say four (`4 rows`, `four rows`, `want 4 rows`). Any remaining `== 3`, `3 rows`, or `want 3 rows` literal fails review.

FR-3 (four-row identity, not count-only). Static hub leg asserts ordered `keys == [cinder, wordfire, trace, afterglow]`, `names` and `playLinks` likewise from `HUB_ROWS`; afterglow key plus name `Afterglow daily run` plus `games/afterglow.html` resolving on disk required. Copy budgets asserted for all four rows: `len(name) <= 24` characters; `len(desc.replace("{D}","00000")) <= 72` characters. A swapped fourth row with `len == 4` still FAILs on identity (key/name/link). Count alone never passes.

FR-4 (red anchor move, exact). Move `RED_BASE` from `0a0a121` to `7628ba1`. The anchor reads `7628ba1:website/index.html` (scratch `git show`, never a checkout) for the three-key `DAILY_ORDER` and exits 2 naming the missing afterglow row. Proof: `git show 7628ba1:website/index.html` contains exactly the three pre-story `DAILY_ORDER` keys (cinder/wordfire/trace) and no afterglow entry. Any remaining `0a0a121` literal fails review. The old share-block anchor is retired; the 85/85 share-line harness owns share-block proof.

FR-5 (hub browser leg, both viewports). `VIEWPORTS` stay (1280, 800) desktop and (375, 667) mobile; no 320x568 hub leg. Per viewport the hub leg requires: four entries visible, four Play links each `GET(base + "/" + playLink) == 200` (four requests), `over = scrollWidth - innerWidth == 0` px, hub TRACE Day equals the TRACE page Day label. Untouched legs stay untouched: static-share, static-pin, WIN/LOSE/DENIED browser legs unchanged; `LOSE_MOVES_ASSERT` 80 moves unchanged.

FR-6 (exit discipline, ports, budget). Keep the existing exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3 (`EXIT_PASS/FAIL/RED/SKIP` = 0/1/2/3); FAIL dominates SKIP; missing Playwright exits 3 with zero probes; filters (`--viewport=`/`--port=`) print SKIPPED, narrowing never promotes to PASS. Port ownership and cleanup unchanged: preferred-port preflight-bind, refuse a busy port before spawn (exit 1, never kill a stranger), kill only the spawned child PID. `RUN_BUDGET_S` 300 s wall kept; exceed FAIL-aborts with unfinished legs named.

FR-7 (cut order). 202's red leg first: the `--red-anchor` run against `7628ba1` must exist and exit 2 naming the missing afterglow row before 201 merges. Then 201. If the wave runs short, cut 201 and 202 together as one unit; never merge the row without its proof. The release then ships v0.68.0 with the Session 82 share lines only and the Afterglow hub gap goes back on the record by name as the first item for the next session.

## Acceptance criteria (BDD, contract-verbatim where numbers/copy are concerned)

1. Given base `7628ba1` in a scratch `git show`, when the harness runs `--red-anchor`, then it exits 2 naming the missing afterglow row against three `DAILY_ORDER` keys (cinder/wordfire/trace), and the exit code is pasted in the dev record.
2. Given the merged tree with the row landed, when the static hub leg runs, then it asserts four rows in order cinder, wordfire, trace, afterglow with the exact key, name, Play link resolving on disk, and desc for each, and fails on a swapped fourth row even when the count is four.
3. Given either viewport 1280x800 or 375x667, when the hub browser leg runs, then four entries are visible, four Play links return 200, horizontal overflow is zero, and the hub TRACE Day equals the TRACE page Day label.
4. Given the landed tree, when `git diff --stat` on `website/` is measured for this story, then it is empty (zero website bytes).
5. Given filters set (`--viewport=`/`--port=`) or Playwright absent, when the harness runs, then every non-run probe prints SKIPPED with exit 3, or zero probes run with exit 3, and no website byte changed.
6. Given a tree without the row (stale three-row tree), when the updated harness runs, then it FAILs naming the missing afterglow row (the mirror of the red leg).

## Design acceptance criteria (from Rook's contract, Story 202 section 202.7, observable only)

- Scenario: Red anchor. Given base 7628ba1 in a scratch git show, when the harness runs --red-anchor, then exit is 2 naming the missing afterglow row against three DAILY_ORDER keys, with the exit code pasted in the dev record.
- Scenario: Static identity. Given the merged tree with the row landed, when the static hub leg runs, then it asserts four rows in order cinder, wordfire, trace, afterglow with the exact key, name, Play link resolving on disk, and desc for each, and fails on a swapped fourth row even when the count is four.
- Scenario: Browser hub legs. Given either viewport 1280x800 or 375x667, when the hub browser leg runs, then four entries are visible, four Play links return 200, horizontal overflow is zero, and the hub TRACE Day equals the TRACE page Day label.
- Scenario: Filters and SKIP. Given filters set or Playwright absent, when the harness runs, then every non-run probe prints SKIPPED with exit 3, or zero probes run with exit 3, and no website byte changed.

## Out of scope

OUT OF SCOPE: zero website bytes (any `website/` diff in this story fails review); no change to static-share, static-pin, or WIN/LOSE/DENIED leg behavior; no `LOSE_MOVES_ASSERT` (80), `RUN_BUDGET_S` (300), or exit-code change; never weaken identity to a count; never move the anchor back to `0a0a121`; never raise the wall budget silently; no `Copied`-on-denied change; no version tag, blog, Bluesky stage, deploy, or release chain by this story.

## Proof required in the dev record

PROOF: `--red-anchor` run against `7628ba1` exiting 2 naming the missing afterglow row, with `git show 7628ba1:website/index.html` proving only three `DAILY_ORDER` keys and the exit code pasted in the dev record; green run (PASS exit 0, zero FAIL inside the 300 s budget) with static four-row identity (keys/names/links/descs/budgets/on-disk links, swapped-row FAIL demonstrated or reasoned), both viewport hub legs (four visible, four links 200, overflow 0, TRACE day parity), and unchanged share/pin/WIN/LOSE/DENIED legs keeping their existing counts; `git diff --stat` on `website/` empty; red leg demonstrated before 201 merges.
