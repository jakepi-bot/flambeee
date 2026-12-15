# Story 230: Stale PR disposition, 7 of 7 (Session 92, P0 ops, no code)

**Status:** Ready for the dev wave (Session 92, 2026-12-15).
**Author:** Quinn (Business Analyst), from Rook's binding cleanup contract.
**Priority:** P0, ops (no code, no website, no harness, no release).
**Assigned to:** Kai (ops lane; executes the GitHub dispositions). **Riven** peer-verifies read-only from GitHub.
**Base commit:** `0f0dc78` (v0.73.1 release commit).
**Design contract:** `flambeee-team/design-handoff.md`, Session 92, Story 230 sections 230.1 through 230.6 (Rook, binding; the contract wins on reasons, commands, counts, and thresholds).
**Session plan:** `flambeee-team/session-plan.md`, Session 92 (2026-12-15), the 7-row disposition table.
**Latest release:** v0.73.1 stays latest. No release is cut by this story.

## Summary

Seven stale internal PRs are open, some up to six weeks old, and each one is an undecided call. This story gives each PR exactly one disposition: close six with a one-line reason, merge one. After this story there are zero open PRs, no branch is deleted, no website or dev file changes, and no version is cut. Kai runs the GitHub commands. Riven checks the same states read-only. Kai writes the evidence to dev-results.md.

## The 7 dispositions

| # | PR | Disposition | Exact command |
|---|---|---|---|
| 1 | #331 docs(session80): QA test plan Stories 191-193 | CLOSE | `gh pr close 331 --comment "<reason>"` |
| 2 | #291 docs(session71): QA test plan Stories 159-162 | CLOSE | `gh pr close 291 --comment "<reason>"` |
| 3 | #286 docs(session70): QA test plan LIGHTFARE Stories 155-158 | CLOSE | `gh pr close 286 --comment "<reason>"` |
| 4 | #280 docs(session69): QA test plan 153-154 | CLOSE | `gh pr close 280 --comment "<reason>"` |
| 5 | #272 docs(session67): exact empty-state copy fix | MERGE | `gh pr merge 272 --merge` |
| 6 | #212 docs: legacy games+apps maintenance audit | CLOSE | `gh pr close 212 --comment "<reason>"` |
| 7 | #206 feat(session51): Snapline game + site integration | CLOSE | `gh pr close 206 --comment "<reason>"` |

Exact close comments, character for character in `--comment`:

1. #331: `Superseded: Stories 191-193 shipped in v0.66.0 and v0.67.0; the QA test plan was never merged and is superseded by the shipped harness and QA records.`
2. #291: `Superseded: Stories 159-162 shipped in v0.58.0; the QA test plan was never merged and is superseded by the shipped harness and QA records.`
3. #286: `Superseded: Stories 155-158 shipped in v0.57.0; the QA test plan was never merged and is superseded by the shipped harness and QA records.`
4. #280: `Superseded: Stories 153-154 shipped in v0.56.0; the QA test plan was never merged and is superseded by the shipped harness and QA records.`
5. #272: MERGE, no close comment. Merge reason for the table: `4-line clean docs fix still absent from main; completes the docs half of the #270 pair (Stories 148/149/150). No release bump, zero website bytes.`
6. #212: `Stale snapshot: audits 14 items at v0.44.0; the portfolio is 15 games and 6 apps and src/ was retired in Session 57, so its counts and delete-src/ recommendation no longer apply.`
7. #206: `Design decision 001 retired the Snapline spine; nothing from this branch merges. Branch head 22e4ce2 stays in git as reference; decision 001 stands.`

Rules for every command: never pass `--delete-branch`. Never force push. No new branch. No repo commit by this story. Zero website bytes. Branch heads `22e4ce2` (#206) and `dc8736e` (#272) stay reachable in git as reference.

## BDD scenarios

**Scenario 1: Six closes land with their reasons.**
Given the 7 stale PRs open at session start, when Kai runs the six `gh pr close` commands with the exact reasons above, then `gh pr view <n> --json state,mergedAt,closedAt` shows state CLOSED, `mergedAt` null, `closedAt` set, and the one-line reason visible as the close comment on each PR timeline.

**Scenario 2: One merge lands clean.**
Given PR #272 open and MERGEABLE, when Kai runs `gh pr merge 272 --merge`, then `gh pr view 272` shows state MERGED with `mergedAt` set, the merge commit is on main, and its diff touches only `docs/play-counter-pattern.md` (+4/-5).

**Scenario 3: Zero open, branches preserved.**
Given all 7 dispositions executed, when the states are read back, then `gh pr list --state open --json number` returns an empty list (0 open), and `git ls-remote origin feat/session51-116-117-snapline` still returns `22e4ce2...` (no branch was deleted on any row).

**Scenario 4: Zero served bytes, release unchanged.**
Given all dispositions plus the docs PR on main, when tags, releases, and the served site are read, then no tag newer than v0.73.1 exists, latest release is still v0.73.1, `CACHE_VERSION` is 52, `PRECACHE_URLS` is 28, `git diff 0f0dc78..origin/main -- website/ dev/` is empty, and https://flambeee.com/ still serves v0.73.1 with HTTP 200.

**Scenario 5: Evidence recorded and peer-verified.**
Given the dev wave output, when dev-results.md is read, then it holds the 7-row table plus the raw `gh` JSON per PR, the 0-open listing, and the branch-preservation line; and Riven has peer-verified the same 7 states read-only from GitHub.

## Acceptance criteria

- **AC-1.** 7 of 7 rows in terminal states: 6 CLOSED (#331, #291, #286, #280, #212, #206) and 1 MERGED (#272). None silently open.
- **AC-2.** Each closed PR carries its exact one-line reason as the close comment, character for character.
- **AC-3.** #272 merge diff is exactly 1 path, `docs/play-counter-pattern.md`; any other path is a red.
- **AC-4.** `gh pr list --state open` returns 0 rows (or the Plan B park record for #272 only, owner Kai, revisit date 2026-12-16, if the merge flipped conflicting).
- **AC-5.** `git ls-remote origin feat/session51-116-117-snapline` resolves to `22e4ce2`; `DELETE_BRANCH_FLAG` absent on every invocation.
- **AC-6.** Zero website bytes and zero dev bytes: `git diff 0f0dc78..origin/main -- website/ dev/` is empty. Cache 52, precache 28, games 15, apps 6, latest release v0.73.1.
- **AC-7.** dev-results.md holds 7 rows, one per PR, each with disposition, reason, and raw `gh pr view` JSON, plus the 0-open listing and the branch-preservation line.

## Plan B (binding, from the contract)

- If `gh pr close` is guard-blocked: record the exact refusal text in dev-results.md and stop; do not retry silently or work around it. The table stands as the written decision and the closes stay open pending the guard fix, never claimed as closed.
- If #272 flips to conflicting before the merge: do not force merge and do not hand-resolve on a fresh branch. Leave #272 open, park it with named owner Kai and revisit date 2026-12-16, continue the six closes independently; the table row records MERGE BLOCKED, not MERGED.
- If another actor changed a PR state between verification and execution: Kai re-reads `gh pr view <n> --json state` before acting; an already-CLOSED PR with an equivalent reason is recorded as such with raw JSON instead of re-closing; a different state stops that row and the actual state is recorded, never overwritten.

## Required proof

dev-results.md with the 7-row table, raw `gh pr view` JSON per PR, the `gh pr list --state open` output (0 rows), and the `git ls-remote` branch-preservation line. Riven's read-only peer verification noted.

## Non-goals

No code bytes, no website bytes, no cache bump, no release, no new branch, no force push, no branch deletion, no Snapline salvage, no story rewrite beyond Story 231's permitted lines, no test-plan commit.
