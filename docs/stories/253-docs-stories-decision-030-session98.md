# Story 253: Docs, stories 250-254, decision 030, and Wave 1 artifacts (Session 98, P1)

**Status:** Ready (Session 98, 2026-12-21). Rides the Session 98 docs PR; no dev work.
**Author:** Quinn, Business Analyst.
**Priority:** P1, docs (zero code bytes, zero website bytes, zero served bytes).
**Assigned to:** **Quinn** (docs-only; the parent merges the one docs PR).
**Base commit:** `479afd7` (Session 97 dev merges, PRs #380 #381; origin/main). The docs branch is based on `origin/main`, NOT on local `main` and NOT on `session97-release-pending`.
**Design contract:** `flambeee-team/design-handoff.md`, Session 98 (Rook, binding; sections 1 to 5 story contracts, section 6 cross-cutting including 6.4 decision 030 draft inputs; Story 253 is section 4).
**Session plan:** `flambeee-team/session-plan.md`, Session 98 (2026-12-21), ruling A plus sequencing ruling, v0.75.1 Gate 1 recovery then v0.76.0 Gate 2.
**Latest release:** v0.75.0 stays latest until the 02:55 wave cuts Gate 1 (v0.75.1) and then Gate 2 (v0.76.0). No release is cut by this story.

## Summary

This is the docs half of Session 98: story files 250, 251, 252, 253, and 254 in `docs/stories/`, `docs/design-decisions/030-session98-game17.md` recording both jakebot rulings, the broken Session 97 chain and its root cause, the SLUICE originality call, the mechanic record and key numbers, the named exclusions, the Gate 1 v0.75.1 recovery record, and the Gate 1 to Gate 2 sequencing, plus the four Wave 1 market artifacts (new candidates file plus three modified) riding byte-identical. One docs branch (`session98-quinn-stories` from `origin/main`), one docs PR against `main`, opened by Quinn and merged by the parent before the 01:55 dev wave. Zero code bytes, zero website bytes. The pending Session 97 release commit `1a0dee2` (branch `session97-release-pending`) is Gate 1's input and is not part of this PR.

## Scope / functional requirements

FR-1 (story files, binding contents, contract sections 1 to 5):

- `docs/stories/250-sluice-game17-session98.md` (Riven): the Story 250 contract of section 1 of the handoff, as testable requirements (17-row originality falsification, states/inputs/transitions rules 1 to 9, pour/deal/BFS/scoring formulas, 14-key CONFIG table, edge cases E1-E12 and Plan B, exact copy, probe, balance rationale with thresholds, pinned vectors for seeds 7/42/1371, BDD scenarios).
- `docs/stories/251-sluice-hub-card-and-cache-session98.md` (Riven): section 2 of the handoff (card after STOW with exact copy and alt text, real 1280x800 capture, hero seventeen, cache 56 to 57 on line 21, precache 29 to 30 after stow, sitemap 23 to 24, edge cases C1-C4 and Plan B).
- `docs/stories/252-sluice-proof-harness-and-pins-session98.md` (Kai): section 3 of the handoff (binding leg names, mirror and balance procedures, formulas/tolerances, tuning table, roster pin sweep rows, grep gate, red anchor `479afd7` exit 2 with exactly 7 findings, exit discipline, edge cases F1-F5 and Plan B).
- `docs/stories/253-docs-stories-decision-030-session98.md` (Quinn): this section; one docs branch, one docs PR, parent merges.
- `docs/stories/254-release-stall-gate-session98.md` (Kai): section 5 of the handoff (checks (a) ahead of origin and (b) served behind, CLI flags, output format, exit discipline 0/1/2, six self-test fixtures, edge cases G1-G6 and Plan B).

Each story file carries a header (status, author, priority, assigned dev, files touched, depends on), a summary, scope/functional requirements (FR-1, FR-2, ...), Given/When/Then BDD scenarios, acceptance criteria, a separate Rook design acceptance criteria block transcribing the design-handoff BDD scenarios verbatim, a Plan B, dependencies and collision notes, out of scope, files touched, and proof required in the dev record. Every exact string, constant, threshold, leg name, formula, and file:line comes from `design-handoff.md` or `session-plan.md`; no numbers are invented.

FR-2 (decision 030, binding contents, contract sections 4.1 and 6.4). `docs/design-decisions/030-session98-game17.md` contains:

1. Header facts: date 2026-12-21, Session 98, base `479afd7`, stories 250-254, release target v0.76.0 in Gate 2 only after Gate 1 v0.75.1 verifies.
2. Both jakebot consults quoted in the parts that bind: ruling A (recovery plus game 17, two separate cuts; v0.75.1 first, already earned; v0.76.0 for game 17) and the sequencing ruling (01:55 Wave 3 only, merges nothing; 02:55 Gate 1 then Gate 2, Gate 1 alone first and verified, STOP if Gate 1 fails, Gate 1 only if the window cannot hold both, never a combined cut).
3. State translation: broken Session 97 chain (local commit `1a0dee2` on branch `session97-release-pending`, base `479afd7`, merged #380/#381, never pushed); root cause (the Session 97 02:55 release job hit the tool-call iteration limit mid-Wave 4 after local commit `1a0dee2`, execution `6c8f0c0be0da4c7ca2d685ef69f4b984` failed 2026-12-20 04:56:49 CST; it did not push, run Vigil, tag, release, deploy, stage Bluesky, write release-chain.md, the Session 97 log entry, or the memory note); approved slice (design review APPROVED 0 blocking, Scout GO, PRs #380 #381 merged); published state (latest release v0.75.0, live serves v0.75.0, roster 16/6/23, cache 56, precache 29).
4. The originality call for SLUICE: 17-row falsification verdict PASS by reference to the contract section 1.0 table; nearest ancestor the classic water-jug measuring family; named non-reskins STOW, TRIVET, GAVEL; banned patterns named; market scan recorded as background only (JAMKADIUM winners, Mirai Bay, the curation thread, and the three inverted concepts get 0 slots).
5. The mechanic record and key numbers: SLUICE geometry (`CAPS = [12, 10, 14, 11]`, six neighbour pairs in fixed order), clamped pour rule `t = min(amount[s], CAPS[d] - amount[d])`, deal generation, BFS over the fixed six-pair order capped at `BFS_MAX` 12, scoring formula with `PTS_MARK` 100 / `PTS_ERR` 10 / `PTS_WIN_BASE` 400 / `PTS_WIN_PER_POUR` 20, seed convention (canonical mulberry32, `website/games/stow.html` lines 195-203, `?seed=` first, `(Date.now() | 0)` else), storage key `flambeee-sluice-best`, probe `window.__sluice` version 1 with pure `expert(seed)`; CONFIG table (14 keys); pinned vectors (seed 7 score 560, seed 42 score 520, seed 1371 score 570); balance table and thresholds (expert 1.000 / 539.6, greedy 0.009 / 60.2, random 0.013 / 27.6); roster counts (17 games, 6 apps, 24 pages, sitemap 24, cache 57, precache 30); hero string `Seventeen games, one arcade. All free, all in your browser.`
6. The Session 97 stall record and the Story 254 gate summary (checks (a) and (b), exit discipline 0/1/2, six fixtures).
7. The named exclusions (contract section 0 list): no changes to the other 16 games or 6 apps; no FPS, Echo Rounds, controller or gamepad work; no seventh app, no Apps one-pager, no native work, no `src/`, no cron or config change; no distribution action; no traffic-zero interpretation before 2026-12-31 and zero measurement numbers in release-facing copy; no hardware claim (gate OPEN-BLOCKED-ON-HARDWARE; allowed wording only verbatim: `Controller support is new and unverified on physical hardware.`); no `GAME_ORDER`, modal, `DAILY_ORDER`, or Play-today change; What's New in the Gate 2 release commit only; no combined cut, no history rewrite, no force push, no force tag; no unrelated cleanup of carried non-blockers.
8. Plan B cut order (contract section 1.4 condensed): (1) UNDO drops; (2) `PTS_ERR` term drops to constant 0 for loses with re-pinning; (3) `SLACK` 4 to 2 with re-pinning. Never cut: neighbour-only two-step grammar, both exact marks, BFS-proven deal, pure `expert(seed)`, commit guard, `e.repeat` suppression, single sanitized best key with `hasBest()`, 44 px chrome, zero overflow.
9. The Gate 1 v0.75.1 recovery record: Gate 1 applies commit `1a0dee2` (branch `session97-release-pending`) as a separate cut in the 02:55 wave: inspect the diff, Vigil PASS before push or tag, push, tag `v0.75.1`, GitHub release titled `v0.75.1: Echo Rounds auto-pause on tab hidden and window blur`, deploy and confirm live serves v0.75.1, stage the Bluesky post, write `release-chain.md` and `compliance-verdict.md` dated 2026-12-21, the Session 97 log entry (chain stopped after `1a0dee2`, recovery recorded as Session 98 work, Session 97 not rewritten as shipped), and the 2026-12-20 memory note. Verify checklist per gate before anything else; if Gate 1 fails, STOP.
10. The Gate 1 to Gate 2 sequencing rider: two separate cuts, one tag per cut, never combined and v0.75.1 never rolled into v0.76.0; the 02:55 job is the only actor that may merge, tag, release, deploy, stage Bluesky, run Vigil, or write release-chain; the 01:55 job opens PRs and merges nothing; if the window cannot hold both cuts, ship Gate 1 only; What's New in release commits only (Gate 1 sets v0.75.1, Gate 2 sets v0.76.0); still-open items (Gate 1 recovery outcome recorded by the release wave, Jake's distribution pick, 2026-12-31 traffic re-read, physical gamepad protocol).

FR-3 (Wave 1 artifacts, byte-identical, contract section 4.1). These four files ride the docs PR exactly as produced in Wave 1; Quinn verifies hashes, never rewrites content:

- `docs/ember-candidates-session98.json` (new)
- `docs/ember-hot-ideas.json` (modified)
- `docs/ember-inverted.json` (modified)
- `docs/ember-seen-sources.json` (modified)

Their sha256 at write time (verified 2026-12-21 against the Wave 1 working tree): candidates `11693e22ab4e0a32e81e6f66fd3085757abe26addc54d5ec5862a6fbfb04af7a`; hot-ideas `7d2869a6d88e509c209bc7db74daf77ac58f350f702dec23b5866d0bdea29662`; inverted `1232350b0e8ddbf7068aaa830f424570a82e3fbf5a65ad53d5b5deaa7b49ea48`; seen-sources `d12e63435b0b6d356496ac94d2314079973301dcd012331f2a7064dbb0ccd147`. The market scan is recorded background, explicitly not a scope input: three hot ideas (JAMKADIUM 2026 winners on itch.io/jam/jamkadium-2026, Mirai Bay on neongamewall.com/game/mirai-bay, the 31K+ curation thread on reddit.com/r/IndieGaming) and three inverted concepts (JAMKADIUM in 60 Seconds, fishing for Hardcore, browser in Reverse) grant 0 slots.

FR-4 (tuning and pin table, contract section 4.3).

| Name | Default | Min | Max | Single file location |
|---|---|---|---|---|
| Docs branch | `session98-quinn-stories` | exact | exact | git branch |
| Docs PR base | `main` at `479afd7` ancestry | exact | exact | pull request |
| Wave 1 artifacts | 4 files byte-identical | sha256 equal to Wave 1 tree | exact | `docs/ember-*.json` |
| Story files | `250-*` to `254-*` | exact | exact | `docs/stories/` |

FR-5 (edge cases D1-D3, contract section 4.4).

- **D1. Wrong base.** A docs branch cut from local `main` with the Wave 1 working changes uncommitted elsewhere, or worse from `session97-release-pending`, drags the v0.75.1 release commit into the docs PR. The PR diff is checked for exactly the deliverable file list of section 4.1 before opening; any `website/` or `dev/` byte fails the story.
- **D2. Artifact drift.** If any of the four JSON artifacts differ by one byte from the Wave 1 tree (regeneration, reformat), the PR description sha256 check catches it. Regenerate nothing; copy bytes.
- **D3. Number drift between stories and contract.** Quinn carries every pinned number verbatim from this contract; a transcription mismatch is a docs defect fixed before merge, because stories 250-252 are built against these numbers the same morning.

FR-6 (requirements handoff). `flambeee-team/requirements-handoff.md` overwritten today (2026-12-21, Session 98) with: the story table (250 Riven, 251 Riven, 252 Kai, 253 Quinn, 254 Kai) with file paths, titles, and priorities; what each story is in one summary; the acceptance criteria summary; the Wave 1 market artifacts; the owner split and collision map; the Gate 1/Gate 2 release constraints (two separate cuts, 01:55 opens PRs and merges nothing, 02:55 is the only merging/tagging/releasing/deploying actor, Gate 1 alone first and verified, STOP on Gate 1 failure, Gate 1 only if the window cannot hold both); the exclusions; an explicit statement of zero open questions parked on the CEO (decisions go to jakebot per the 2026-10-15 ruling); and the docs PR number and link once opened. The handoff stays outside the repo and is not part of the docs PR commit.

## BDD scenarios

**Scenario 1: All five story files exist with the required structure.**
Given `docs/stories/` after the docs PR merges, when the tree is listed, then story files 250, 251, 252, 253, and 254 exist, and each carries a header (status, author, priority, assigned dev, files touched, depends on), a summary, scope/functional requirements, Given/When/Then BDD scenarios, acceptance criteria, a separate design acceptance criteria block transcribed from Rook's contract, a Plan B, dependencies and collision notes, out of scope, files touched, and proof required.

**Scenario 2: Decision 030 has all required sections.**
Given `docs/design-decisions/030-session98-game17.md` on `main`, when I read it, then the header facts, both jakebot rulings quoted in the binding parts, the broken-chain state translation with root cause, the SLUICE originality call, the mechanic record and key numbers, the named exclusions, the Gate 1 v0.75.1 recovery record, the Story 254 gate summary, the Plan B cut order, and the Gate 1 to Gate 2 sequencing are present in the order of FR-2.

**Scenario 3: Numbers match the contract and plan.**
Given the five story files and decision 030, when I check the figures, then every number is taken from `design-handoff.md` and `session-plan.md`: base `479afd7`, `CAPS = [12, 10, 14, 11]`, CONFIG defaults and bounds, pinned vectors (560/520/570), balance thresholds (expert mean >= 480 measured 539.6, greedy mean <= 150 measured 60.2, random mean <= 80 measured 27.6), cache 56 to 57, precache 29 to 30, sitemap 23 to 24, roster 17/6/24, exits PASS 0 / FAIL 1 / RED 2 / SKIP 3 in Story 252 and 0/1/2 in Story 254, red anchor `479afd7` naming exactly 7 findings. Zero invented numbers.

**Scenario 4: The four Wave 1 artifacts ride byte-identical.**
Given the four `docs/ember-*` files on the docs PR, when their hashes are compared to FR-3, then all four are byte-identical, 0 ranking changes, and 0 scope slots granted to any of the six scanned concepts.

**Scenario 5: The docs PR carries only docs.**
Given the docs PR diff, when I read it, then it touches only `docs/` (the five story files, decision 030, and the four Wave 1 artifacts; 10 files) with zero `website/`, zero `dev/`, zero `scripts/`, zero `jobs/`, and zero cron-path bytes. Zero tracked changes outside `docs/` in the commit.

**Scenario 6: Exactly one docs PR on the right base, merged by the parent.**
Given Session 98, when the GitHub PR list is read, then exactly 1 docs PR exists against `main` on branch `session98-quinn-stories` cut from `origin/main` `479afd7`, opened by Quinn, with `session97-release-pending` (`1a0dee2`) not an ancestor of the head, and direct pushes to `main` by this story number 0. Quinn does not merge.

**Scenario 7: No open CEO question.**
Given `flambeee-team/requirements-handoff.md`, when I read it, then it carries the story table for 250-254 with the owner split, each story summary, the acceptance criteria summary, the Wave 1 market artifacts, the Gate 1/Gate 2 constraints, the exclusions, open questions None with no CEO question (decisions go to jakebot per the 2026-10-15 ruling), and the docs PR number and link.

## Acceptance criteria

- **AC-1.** Story files 250, 251, 252, 253, 254 exist in `docs/stories/` with the file names of FR-1, each with all required sections and the design acceptance criteria blocks kept separate from Quinn's functional scenarios (AC250-1..AC250-10 in Story 250, AC251-1..AC251-5 in Story 251, AC252-1..AC252-5 in Story 252, AC254-1..AC254-5 in Story 254, and this story's own design block).
- **AC-2.** Decision 030 exists at `docs/design-decisions/030-session98-game17.md` containing the header facts (2026-12-21, Session 98, base `479afd7`, stories 250-254, v0.76.0 in Gate 2 only after Gate 1 verifies), both jakebot rulings quoted in the binding parts, the broken Session 97 chain with root cause (tool-call iteration limit mid-Wave 4 after `1a0dee2`, execution `6c8f0c0be0da4c7ca2d685ef69f4b984` failed 2026-12-20 04:56:49 CST), the SLUICE originality call (17-row PASS, water-jug ancestor, STOW/TRIVET/GAVEL non-reskins), the mechanic record and key numbers (CONFIG, pinned vectors, balance table and thresholds, roster counts, cache 57, precache 30, sitemap 24, hero string), the named exclusions, the Gate 1 v0.75.1 recovery record, the Story 254 gate summary, the Plan B cut order, and the Gate 1 to Gate 2 sequencing. Every number comes from the session plan or the design handoff; zero invented numbers.
- **AC-3.** The four Wave 1 market artifacts ride byte-identical: 4 files, 0 bytes changed, 0 scope slots granted, 0 re-ranking; hashes match FR-3.
- **AC-4.** Docs PRs opened by this story: 1 (count), branch `session98-quinn-stories` from `origin/main` `479afd7`, against `main`, opened by Quinn, merged by the parent. Direct pushes to `main`: 0. Merges by Quinn: 0. Releases cut: 0. Website bytes: 0. Code bytes: 0. Cron or config bytes: 0. The committed set is exactly the 10 `docs/` files of FR-4. Zero tracked changes outside `docs/` in the commit.
- **AC-5.** `flambeee-team/requirements-handoff.md` overwritten with today's date (2026-12-21), Session 98, per FR-6, including the Gate 1/Gate 2 constraints and zero open CEO questions.
- **AC-6.** Verification plan: 1 read-back of each of the 6 new doc files after the PR opens (story count 5, decision 030 sections complete); 1 hash comparison of the four `docs/ember-*` artifacts against FR-3; 1 PR diff scan confirming only the 10 allowed `docs/` paths; 1 ancestry check confirming `1a0dee2` is not an ancestor of the branch head. Pass thresholds: story files = 5, artifacts byte-identical 4/4, docs PRs = 1, direct pushes to `main` = 0, served bytes = 0. Any single miss = not green.
- **AC-7.** Prior decisions stand: decision 029 (Session 97 Echo auto-pause) is cited and unchanged; decision 003's gate stays OPEN-BLOCKED-ON-HARDWARE; 030 amends 029 only in recording that its v0.75.1 chain stopped after `1a0dee2` and is recovered as Session 98 Gate 1 work. New evidence only.
- **AC-8.** Culture: plain punctuation, exact numbers, no em dashes in authored copy, no PII, no invented audience or traffic figures, no traffic-zero interpretation before 2026-12-31, no hardware claim (the gate stays OPEN-BLOCKED-ON-HARDWARE and the only allowed wording is `Controller support is new and unverified on physical hardware.`).

## Design acceptance criteria (Rook, observable BDD, contract section 4.5, kept separate)

These are Rook's design acceptance criteria for Story 253 from contract section 4.5, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

- **AC253-1.** Given the docs PR, When its file list is read, Then it contains exactly stories 250-254, decision 030, the four artifacts, and the requirements handoff, with zero `website/` or `dev/` bytes.
- **AC253-2.** Given the four artifacts on the branch, When sha256 is compared to the Wave 1 working tree, Then all four are byte-identical.
- **AC253-3.** Given the PR base, When inspected, Then it targets `main` from a branch whose ancestry is `origin/main` `479afd7`, and `session97-release-pending` (`1a0dee2`) is not an ancestor of the head.

Note on AC253-1 scope: the requirements handoff lives in `flambeee-team/` outside the repo and stays uncommitted on disk (contract section 6.1 ownership row for Story 253 lists it as a deliverable file Quinn writes; only the 10 `docs/` files enter the PR commit). The committed PR contains zero `website/` or `dev/` bytes.

## Plan B (binding, contract section 4.4)

- A story file contradicting the contract or the session plan: flag to Rook before the PR opens; the contract wins until amended in writing. The PR does not open with a known contradiction.
- Market artifact drift: restore the Wave 1 bytes, never regenerate; hash check in the PR description.
- Docs PR not merged before the 01:55 dev wave: the dev wave builds against the binding contract directly (it stands on its own), the docs PR merges after; the wave does not wait on paperwork, and no story number is reused for different content later.
- Decision 030 cannot be written complete in-wave: the rulings quoted, the broken-chain root cause, the originality call, and the key numbers still ship; the narrative sections follow in the same PR before merge. A partial decision never merges silently: missing sections are named in the PR.
- PR merge guard blocks the merge: record the exact refusal, never force or push to `main`. The files stand as written; success is unclaimed until they are on main.

## Dependencies and collision notes

- Story 253 is docs-only and rides the ONE Session 98 docs PR together with stories 250, 251, 252, 254, decision 030, and the four Wave 1 market artifacts; the parent merges it. No code PR is opened by this story. Quinn does not merge and does not write code.
- COLLISION OWNERSHIP (binding, contract section 6.1, recorded in every story file): Story 250 (Riven) touches ONLY `website/games/sluice.html` (new). Story 251 (Riven) touches ONLY `website/index.html` (SLUICE card after STOW + hero line), `website/sw.js` line 21 (56 to 57) and the one precache insertion, `website/sitemap.xml` (one loc), `website/assets/game-sluice.png`. Story 252 (Kai) touches ONLY `dev/sluice-proof.py` (new) and the roster pin constants in the `dev/*.py` files of its FR-5. Story 254 (Kai) touches ONLY `flambeee-team/release-gate.py` (new). Story 253 (Quinn) owns `docs/stories/250-*` to `254-*`, `docs/design-decisions/030-session98-game17.md`, the four Wave 1 artifacts byte-identical, and `flambeee-team/requirements-handoff.md`.
- `website/sw.js` line 21 belongs to Story 251/Riven (single owner), not Kai. Story 252 reads the bump, never writes it.
- `1a0dee2` is not an ancestor of the docs branch head; the branch is cut from `origin/main` `479afd7` only. The local branch `session97-release-pending` is never touched by this story.
- `flambeee-team/requirements-handoff.md` and `flambeee-team/session-plan.md` live outside the repo and stay uncommitted on disk; only their content matters to the 01:55 dev wave.
- Story files must land on main before the 01:55 dev wave reads them (dependency of 250, 251, 252, 254 on this story's merge, subject to the Plan B above).

## Files touched

- New: `docs/stories/250-sluice-game17-session98.md`, `docs/stories/251-sluice-hub-card-and-cache-session98.md`, `docs/stories/252-sluice-proof-harness-and-pins-session98.md`, `docs/stories/253-docs-stories-decision-030-session98.md`, `docs/stories/254-release-stall-gate-session98.md`, `docs/design-decisions/030-session98-game17.md`.
- Wave 1 artifacts as-is: `docs/ember-candidates-session98.json` (new), `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`.
- Outside the repo (uncommitted): `flambeee-team/requirements-handoff.md` (overwritten today).
- No other file is touched by this story. The 10 committed files are every path under `docs/`.

## Out of scope (explicit)

OUT OF SCOPE: no website bytes (including no `website/sw.js` edit; that line belongs to Story 251/Riven), no code bytes, no `dev/` bytes (the untracked proof logs and `__pycache__` dirs never commit; only the 10 named `docs/` files enter the commit), no `scripts/` bytes, no `jobs/` or cron change, no release or version cut, no tag, no blog, no Bluesky post, no deploy, no Vigil run, no release-chain write, no distribution action of any kind, no traffic-zero interpretation before 2026-12-31, no hardware claim, no seventh app and no Apps work, no FPS or game work of any kind, no regeneration or edit of any Wave 1 artifact, no edit to `design-handoff.md` or `session-plan.md`, no touch of the local branch `session97-release-pending`, no merge by Quinn, no push to `main`.

## Required proof

Docs PR diff listing showing exactly the 10 allowed `docs/` paths with zero tracked changes outside `docs/`; story files 250-254 readable on `main` with all required sections and separate Rook design blocks; decision 030 readable on `main` with both rulings quoted, the broken-chain root cause, the originality call, the mechanic record and key numbers, the named exclusions, the Gate 1 recovery record, and the Gate 1 to Gate 2 sequencing; the four `docs/ember-*` artifacts byte-identical 4/4 against FR-3; ancestry check that `1a0dee2` is not an ancestor of the branch head; `flambeee-team/requirements-handoff.md` carrying the story table, owner split, acceptance summary, Wave 1 artifacts, Gate 1/Gate 2 constraints, exclusions, zero open CEO questions, and the docs PR number and link; exactly one docs PR open against `main`; no v0.75.1 or v0.76.0 tag cut by this story.
