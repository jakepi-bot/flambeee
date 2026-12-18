# Story 242: Docs, decision 027, and Wave 1 artifacts (Session 95, P1)

**Status:** Ready (Session 95, 2026-12-18). Rides the Session 95 docs PR; no dev work.
**Author:** Quinn, Business Analyst.
**Priority:** P1, docs (zero code bytes, zero website bytes, zero served bytes).
**Assigned to:** **Quinn** (docs-only; the parent merges the one docs PR).
**Base commit:** `5f4509f` (Session 94 release; HEAD == origin/main).
**Design contract:** `flambeee-team/design-handoff.md`, Session 95, Story 242 sections 4.1 through 4.6 (Rook, binding; the contract wins on contents, sections, and counts).
**Session plan:** `flambeee-team/session-plan.md`, Session 95 (2026-12-18), game 16 release v0.74.0.
**Latest release:** v0.73.2 stays latest until the release wave cuts v0.74.0. No release is cut by this story.
**Contract file-name note:** Rook's contract section 4.1 names this file `242-docs-stories-decision-027-session95.md` and Story 239's file `239-stow-the-sixteenth-game-session95.md`; the Session 95 task list names them `242-docs-decision-027-session95.md` and `239-stow-game16-session95.md`. The task-list names are used; content is unchanged; the variance is recorded here and in `flambeee-team/requirements-handoff.md`.

## Summary

This is the docs half of Session 95: story files 239, 240, 241, and 242 in `docs/stories/`, `docs/design-decisions/027-session95-game16.md` with the jakebot ruling quoted in its binding parts, the originality call, the mechanic record, the hard numbers, the Wave 1 evidence, and the exclusions, plus the four Wave 1 market artifacts riding byte-identical. One docs branch, one docs PR against `main`, opened by Quinn and merged by the parent so the story files are on main for the 01:55 dev wave. Zero code bytes, zero website bytes.

## Scope / functional requirements

FR-1 (story files, binding contents, contract section 4.1):
- `docs/stories/239-stow-game16-session95.md` (Riven): the Story 239 contract of section 1 of the handoff, as testable requirements (states/inputs/transitions, formulas, CONFIG table, probe shape, pinned vectors, storage rule, 44 px, overflow, Plan B cut order).
- `docs/stories/240-stow-hub-card-and-cache-session95.md` (Riven): section 2 of the handoff (exact card copy, capture spec, hero, CACHE_VERSION 54 on one line, precache 29 after gavel, what must not change).
- `docs/stories/241-stow-proof-harness-and-roster-pins-session95.md` (Kai): section 3 of the handoff (legs A to D, red anchor 5f4509f, exit discipline, the pin sweep table, the grep gate).
- `docs/stories/242-docs-decision-027-session95.md` (Quinn): this section; one docs branch, one docs PR, parent merges.

FR-2 (decision 027, binding contents, contract section 4.2). `docs/design-decisions/027-session95-game16.md` contains, in this order:
1. Header: date 2026-12-18, Session 95, release target v0.74.0, base `5f4509f`, stories 239 to 242, contract citation.
2. The jakebot ruling A quoted in the parts that bind (game 16, guardrails, exclusions: no seventh app, no distribution action, no FPS/controller claim, no traffic-zero reading before 2026-12-31).
3. The originality call: the section 0 falsification summary and the answer sentence, plus the named nearest ancestors and differentiators.
4. The mechanic record: hold geometry, the nine shapes, rotation rule, scoring formula, seed convention, storage key, probe shape.
5. The contract's key numbers: CONFIG defaults that matter (COLS 6, ROWS 5, PIECES 14, PTS_CELL 10, PTS_CLEAR 150, bag weights), the three pinned expert vectors, and the section 1.8 balance evidence with thresholds.
6. Deliberately excluded: no hold-and-release, no numeric bidding, no share line, no Play-today row, no modal, no GAME_ORDER or DAILY_ORDER change, no seventh app, no carried-item fixes from Session 94.
7. Plan B cut order (contract section 1.10, condensed).
8. Release rider: one dev PR (239+240) plus harness PR (241, same or parallel), one cache bump (53 to 54, precache 28 to 29), sitemap 23 locs, What's New moves in the release commit only.

FR-3 (Wave 1 artifacts, byte-identical, contract section 4.3). These four files ride the docs PR exactly as produced in Wave 1; Quinn verifies hashes, never rewrites content:
- `docs/ember-candidates-session95.json`
- `docs/ember-hot-ideas.json`
- `docs/ember-inverted.json`
- `docs/ember-seen-sources.json`

FR-4 (tuning/pin table, contract section 4.4):

| Name | Value | Location |
|---|---|---|
| Story files | 239, 240, 241, 242 | `docs/stories/` |
| Decision record | 027 | `docs/design-decisions/027-session95-game16.md` |
| Wave 1 artifacts | 4 files, byte-identical | `docs/ember-*.json` |
| Docs PRs | exactly 1 | Quinn opens, parent merges |
| Served bytes changed | 0 | acceptance check |

FR-5 (edge cases and failure modes, contract section 4.5):
- A story file contradicting the contract is a docs defect: Quinn flags it to Rook before the PR opens; the contract wins until amended in writing.
- Market artifact drift (any byte differs from the Wave 1 output): restore the Wave 1 bytes; never regenerate. Hash check in the PR description.
- Docs PR not merged before the 01:55 dev wave: the wave waits (the Session 91 discipline: stories on main first). The dev wave does not start from an unmerged docs branch.

## BDD scenarios

**Scenario 1: All four story files exist with the required structure.**
Given `docs/stories/` after the docs PR merges, when the tree is listed, then story files 239, 240, 241, and 242 exist, and each carries a header (status, author, priority, assigned dev, files touched, depends on), a summary, scope/functional requirements, Given/When/Then BDD scenarios, acceptance criteria, a separate design acceptance criteria block copied from Rook's contract, a Plan B, dependencies and collision notes, out of scope, and files touched.

**Scenario 2: Decision 027 has all 8 sections in order.**
Given `docs/design-decisions/027-session95-game16.md` on `main`, when I read it, then sections 1 through 8 are present in the contract's order with the jakebot ruling quoted in its binding parts, the originality call and answer sentence, the mechanic record, the key numbers including the three pinned expert vectors, the exclusions, the Plan B cut order, and the release rider.

**Scenario 3: Numbers match the contract and plan.**
Given the four story files and decision 027, when I check the figures, then every number is taken from `design-handoff.md` and `session-plan.md`: 16 games, 6 apps, cache 53 to 54, precache 28 to 29, sitemap 22 to 23 locs, base `5f4509f`, release v0.74.0, 14 pieces, COLS 6, ROWS 5, PTS_CELL 10, PTS_CLEAR 150, expert vectors 820/10/3, 650/9/2, 1570/14/7. Zero invented numbers.

**Scenario 4: The four Wave 1 artifacts ride byte-identical.**
Given the four `docs/ember-*` files on the docs PR, when their hashes are compared to the Wave 1 outputs, then all four are byte-identical, 0 ranking changes, and 0 scope slots granted to any of the six scanned concepts.

**Scenario 5: The docs PR carries only docs.**
Given the docs PR diff, when I read it, then it touches only `docs/` (the four story files, decision 027, and the four Wave 1 artifacts) with zero `website/`, zero `dev/`, zero `scripts/`, zero `jobs/`, and zero cron-path bytes.

**Scenario 6: Exactly one docs PR, merged by the parent.**
Given Session 95, when the GitHub PR list is read, then exactly 1 docs PR exists against `main` on branch `session95-quinn-stories`, opened by Quinn, and direct pushes to `main` by this story number 0.

**Scenario 7: No open CEO question.**
Given `flambeee-team/requirements-handoff.md`, when I read it, then it carries the story table for 239-242 with the owner split, the acceptance criteria summary, no open CEO question, and the docs PR number and link.

## Acceptance criteria

- **AC-1.** Story files 239, 240, 241, 242 exist in `docs/stories/` with the file names listed in FR-1, each with all required sections and the design acceptance criteria block kept separate from Quinn's functional scenarios.
- **AC-2.** Decision 027 exists at `docs/design-decisions/027-session95-game16.md` with exactly the 8 sections of FR-2 in order, containing the ruling quoted in the binding parts, the originality call with the falsification answer sentence and the named ancestors, the mechanic record, the key numbers with the three pinned expert vectors, the balance evidence and thresholds, the exclusions, the Plan B cut order, and the release rider. Facts are copied from the session plan and the contract; no new numbers are invented.
- **AC-3.** The four Wave 1 market artifacts ride byte-identical: 4 files, 0 bytes changed, 0 scope slots granted, 0 re-ranking.
- **AC-4.** Docs PRs opened by this story: 1 (count), branch `session95-quinn-stories`, against `main`, opened by Quinn, merged by the parent. Direct pushes to `main`: 0. Releases cut: 0. Website bytes: 0. Code bytes: 0. Cron or config bytes: 0.
- **AC-5.** `flambeee-team/requirements-handoff.md` overwritten with today's date (2026-12-18), Session 95: the story table for 239-242 with the owner split Riven (239, 240), Kai (241), Quinn (242), an acceptance criteria summary, no open CEO question, and the docs PR number and link so the 01:55 dev wave and the parent can find it.
- **AC-6.** Verification plan: 1 read-back of each of the 5 new doc files after the PR opens (section counts, story count 4, decision sections 8/8); 1 hash comparison of the four `docs/ember-*` artifacts against their Wave 1 state; 1 PR diff scan confirming only allowed paths; 1 scan confirming zero website, dev, scripts, jobs, and cron bytes. Pass thresholds: story files = 4, decision sections = 8/8, artifacts byte-identical 4/4, docs PRs = 1, direct pushes to `main` = 0, served bytes = 0. Any single miss = not green.
- **AC-7.** Prior decisions stand: decisions 022, 023, and 026 are cited and unchanged; 027 changes nothing in them. New evidence only.
- **AC-8.** Culture: no em dashes, plain punctuation, exact numbers, no PII, no invented audience or traffic figures, no traffic-zero interpretation before 2026-12-31, no FPS or controller claim. Vigil reads the docs PR before it opens.

## Design acceptance criteria (Rook, observable BDD, contract section 4.6, kept separate)

These are Rook's design acceptance criteria from contract section 4.6, copied as observable scenarios. They are distinct from the functional criteria above.

- Given main after the docs PR merges, when the tree is listed, then story files 239, 240, 241, 242 and decision 027 exist, and decision 027 contains the ruling quote, the originality call, the mechanic record, and the key numbers with the pinned expert vectors.
- Given the four Wave 1 artifacts on main, when their hashes are compared to the Wave 1 outputs, then all four are byte-identical.
- Given the docs PR diff, when inspected, then it touches only `docs/` (plus this handoff's companions `session-plan.md` and `requirements-handoff.md` in flambeee-team), with zero `website/` and zero `dev/` bytes.

## Plan B (binding, contract section 4.5)

- A story file contradicting the contract: flag to Rook before the PR opens; the contract wins until amended in writing. The PR does not open with a known contradiction.
- Market artifact drift: restore the Wave 1 bytes, never regenerate; hash check in the PR description.
- Docs PR not merged before the 01:55 dev wave: the wave waits. Stories on main first (Session 91 discipline); the dev wave never starts from an unmerged docs branch.
- Decision 027 cannot be written complete in-wave: the ruling quote, originality call, and key numbers (items 2, 3, 5) still ship; the narrative sections follow in the same PR before merge. A partial decision never merges silently: missing sections are named in the PR.
- PR merge guard blocks the merge: record the exact refusal, write the blocked chain marker per the session plan, never force or push to `main`. The files stand as written; success is unclaimed until they are on main.

## Dependencies and collision notes

- Story 242 is docs-only and rides the ONE Session 95 docs PR together with stories 239, 240, 241 and decision 027; the parent merges it. No code PR is opened by this story.
- Ownership split: 239 owns `website/games/stow.html`, 240 owns `website/index.html`, `website/sitemap.xml`, `website/sw.js`, `website/assets/game-stow.png`, 241 owns `dev/`, 242 owns `docs/stories/`, `docs/design-decisions/`, and `flambeee-team/requirements-handoff.md`.
- `flambeee-team/requirements-handoff.md` and `flambeee-team/session-plan.md` live outside the repo and stay uncommitted on disk; only their content matters to the 01:55 dev wave.
- The four `docs/ember-*` artifacts are the parent's Wave 1 output: byte-identical on the PR, no slot, no re-ranking.
- Story files must land on main before the 01:55 dev wave starts (dependency of 239, 240, 241 on this story's merge).

## Files touched

- New: `docs/stories/239-stow-game16-session95.md`, `docs/stories/240-stow-hub-card-and-cache-session95.md`, `docs/stories/241-stow-proof-harness-and-roster-pins-session95.md`, `docs/stories/242-docs-decision-027-session95.md`, `docs/design-decisions/027-session95-game16.md`.
- Wave 1 artifacts as-is: `docs/ember-candidates-session95.json`, `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`.
- Outside the repo (uncommitted): `flambeee-team/requirements-handoff.md` (overwritten today).
- No other file is touched by this story.

## Out of scope (explicit)

OUT OF SCOPE: no website bytes, no code bytes, no `dev/` bytes, no `scripts/` bytes, no `jobs/` or cron change, no release or version cut, no tag, no blog, no Bluesky post, no deploy, no distribution action of any kind, no traffic-zero interpretation before 2026-12-31, no FPS or controller claim, no seventh app, no Session 94 carried-item fixes, no edits to prior decisions, no regeneration of any Wave 1 artifact.

## Required proof

Docs PR diff listing showing only the allowed `docs/` paths; story files 239-242 readable on `main` with all required sections; decision 027 readable on `main` with 8/8 sections, the ruling quote, the originality call, the mechanic record, and the pinned expert vectors; the four `docs/ember-*` artifacts byte-identical 4/4; `flambeee-team/requirements-handoff.md` carrying the story table, owner split, acceptance criteria summary, no open CEO question, and the docs PR number and link; zero website, dev, scripts, jobs, and cron bytes; no v0.74.0 tag newer than v0.73.2 at this story's close.
