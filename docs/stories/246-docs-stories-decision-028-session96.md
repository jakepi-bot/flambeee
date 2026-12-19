# Story 246: Docs, decision 028, decision 003 amendment, and Wave 1 artifacts (Session 96, P1)

**Status:** Ready (Session 96, 2026-12-19). Rides the Session 96 docs PR; no dev work.
**Author:** Quinn, Business Analyst.
**Priority:** P1, docs (zero code bytes, zero website bytes, zero served bytes).
**Assigned to:** **Quinn** (docs-only; the parent merges the one docs PR).
**Base commit:** `107a06c` (Session 95 release; HEAD == origin/main).
**Design contract:** `flambeee-team/design-handoff.md`, Session 96 (Rook, binding; sections 1 to 3 story contracts, section 4 cross-cutting; Story 246 is out of contract here and owned by this story).
**Session plan:** `flambeee-team/session-plan.md`, Session 96 (2026-12-19), FPS web Phase 1, controller-complete Echo Rounds slice, v0.75.0 only if it lands.
**Latest release:** v0.74.0 stays latest until the release wave cuts v0.75.0. No release is cut by this story.

## Summary

This is the docs half of Session 96: story files 243, 244, 245, and 246 in `docs/stories/`, `docs/design-decisions/028-session96-fps-phase1.md` with the jakebot ruling C quoted in its binding parts, the state translation, the pause and controller-parity mechanic record, the key numbers, the exclusions and what closes the physical gamepad gate, plus the amendment to `docs/design-decisions/003-fps-input-gate-session56.md` recording the pad map gaining Start (button index 9) for pause and trigger hold-repeat, and the four Wave 1 market artifacts (new candidates file plus three modified) riding byte-identical. One docs branch, one docs PR against `main`, opened by Quinn and merged by the parent so the story files are on main for the 01:55 dev wave. Zero code bytes, zero website bytes (the sole `website/sw.js` line 21 cache bump belongs to Story 245/Kai, not to this PR).

## Scope / functional requirements

FR-1 (story files, binding contents, contract sections 1 to 3):
- `docs/stories/243-echo-rounds-pause-state-session96.md` (Riven): the Story 243 contract of section 1 of the handoff, as testable requirements (state machine and invariants, transition table, edge-latch rule, race rule, formulas, probe additions, constants, edge cases, Plan B, balance simulation).
- `docs/stories/244-echo-rounds-controller-parity-and-status-session96.md` (Riven): section 2 of the handoff (trigger hold-repeat arithmetic and stop conditions, the 12-row status precedence table with `PAD_STATUS_MS` 4000 freshness, the two exact copy strings, layout constraints, Plan B, balance gates T1 to T6).
- `docs/stories/245-echo-rounds-controller-proof-harness-and-pins-session96.md` (Kai): section 3 of the handoff (harness modes and exit discipline, binding check names, `pad-01b` check-09 band amendment, red anchor `107a06c` with findings R1 to R9, mutation control, frozen-span re-baseline, cache and roster pin sweep).
- `docs/stories/246-docs-stories-decision-028-session96.md` (Quinn): this section; one docs branch, one docs PR, parent merges.

Each story file carries a header (status, author, priority, assigned dev, owner split, collision note, files touched, depends on), a summary, scope/functional requirements (FR-1, FR-2, ...), Given/When/Then BDD scenarios, acceptance criteria, a separate Rook design acceptance criteria block transcribing the design-handoff BDD scenarios verbatim, a Plan B, dependencies, out of scope, and files touched. Every exact string, formula, constant, precedence, threshold, and file:line comes from `design-handoff.md` (or `session-plan.md` where the handoff cites it); no numbers are invented.

FR-2 (decision 028, binding contents). `docs/design-decisions/028-session96-fps-phase1.md` contains, in this order:
1. Header: date 2026-12-19, Session 96, release target v0.75.0 (only if the slice lands), base `107a06c`, stories 243 to 246, contract and plan citations.
2. The jakebot ruling C quoted in the parts that bind (Phase 1, scope freeze, original mechanic, code-only gamepad path with no hardware claim, real-browser keyboard/mouse proof, earned version cut, no unrelated churn, and the fallback if Phase 1 exceeds one session).
3. The state translation: why the Phase 1 build is the controller-complete Echo Rounds slice (decision 028), not a new FPS: the viability probe conditional pass (Story 071, Session 33), Echo Rounds already the shipped FPS, the physical gate OPEN-BLOCKED-ON-HARDWARE, and the five non-hardware gaps.
4. The pause and controller-parity mechanic record: the `activeMs` formula with the `pausedMs + pausedDelta` term, the pause-at-zero expiry-wins rule, trigger hold-repeat arithmetic (edge plus `FIRE_REPEAT_MS` 150 through the unchanged `fire()`, gaps [150, 166.7] ms, drain [5850, 7000] ms, ceiling 6.67 shots/s), the 12-row status precedence with `PAD_STATUS_MS` 4000, and the two copy strings (397 and 187 chars).
5. Key numbers: pause clock, probe getters `paused`/`pausedMs` with `version` `'128'`, cache 54 to 55 on `website/sw.js:21`, precache 29, roster 16/6/23/23, base `107a06c`, red anchor `107a06c` with nine findings, exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3.
6. Deliberately excluded: no game 17, no seventh app, no distribution action, no traffic interpretation before 2026-12-31, no hardware claim, no native work, no other-game change, no hub card or count change.
7. What closes the physical gamepad gate: a human with a physical pad runs the decision 003 protocol (five steps, all PASS in one session on one recorded device); the gate stays OPEN-BLOCKED-ON-HARDWARE until then.
8. Release rider and collision ownership: Riven 243+244 one PR on `website/games/echo-rounds.html` only; Kai 245 on `dev/*.py` plus `website/sw.js` line 21 only (owns line 21); Quinn 246 docs-only. One docs PR against `main`, parent merges before the 01:55 dev wave.

FR-3 (decision 003 amendment, binding contents). `docs/design-decisions/003-fps-input-gate-session56.md` gains a dated Session 96 amendment section that:
- records that the pad map gains Start (button index 9) for pause and trigger hold-repeat at `FIRE_REPEAT_MS` 150 ms through the unchanged `fire()` gate;
- records that the protocol gains a pause step and its pass thresholds (pause toggles on `KeyP` or pad Start index 9 during RUN only; clock frozen exactly; held input cleared; pointer lock released; status `Paused. P or Start to resume.`; resume continues remaining time; expiry wins the tie);
- states that the gate status remains **OPEN-BLOCKED-ON-HARDWARE** and makes no hardware claim;
- updates the rerun condition (a completed protocol run on a physical pad closes the gate; only the pause step is new since Session 56; prior steps stand unchanged);
- leaves the original Session 56 protocol text, thresholds, and record block untouched.

FR-4 (Wave 1 artifacts, byte-identical). These four files ride the docs PR exactly as produced in Wave 1; Quinn verifies hashes, never rewrites content:
- `docs/ember-candidates-session96.json` (new)
- `docs/ember-hot-ideas.json` (modified)
- `docs/ember-inverted.json` (modified)
- `docs/ember-seen-sources.json` (modified)

Their sha256 at write time: candidates `e102b7cc85b5d29bb029341b45881bf45015b05b7ae80c2e821b1fcd89434c6e`; hot-ideas `4db27a69960df000d1af91509a2a368ab79af74c124817913bc4d41d17df29d7`; inverted `de438eee4b70917483fec9058c41fcb4e0c3f9ce5221c2e2ffd9cedde7a25cfc`; seen-sources `cdc66b68f18d2bc49f93f1637a9bf1370de8ab3f0a956c33915208c44fd061a8`. The market scan is recorded background, explicitly not a scope input: three hot ideas (Lightkeeper, Coalheart, the 2026 trend read) and three inverted concepts grant 0 slots.

FR-5 (tuning and pin table, contract cross-cutting section 4).

| Name | Value | Location |
|---|---|---|
| Story files | 243, 244, 245, 246 | `docs/stories/` |
| Decision record | 028 | `docs/design-decisions/028-session96-fps-phase1.md` |
| Decision 003 amendment | Session 96 section appended (original text untouched) | `docs/design-decisions/003-fps-input-gate-session56.md` |
| Wave 1 artifacts | 4 files, byte-identical | `docs/ember-*.json` |
| Docs PRs | exactly 1 | Quinn opens, parent merges |
| Served bytes changed | 0 | acceptance check |
| Base commit | `107a06c` | Session 95 release, HEAD == origin/main |

FR-6 (edge cases and failure modes):
- A story file contradicting the contract or the session plan (exact string, formula, constant, precedence, threshold, file:line) is a docs defect: Quinn flags it to Rook before the PR opens; the contract wins until amended in writing.
- Market artifact drift (any byte differs from the Wave 1 output): restore the Wave 1 bytes; never regenerate. Hash check in the PR description.
- Docs PR not merged before the 01:55 dev wave: the wave waits (the Session 91 discipline: stories on main first). The dev wave does not start from an unmerged docs branch.
- The docs branch must never stage anything outside the 10 named `docs/` files: the working tree also carries untracked `dev/proof-logs/*` and `__pycache__` directories that must never be committed. `git diff --cached --name-only` must list exactly the 10 files before the commit.
- Cashing the collision ownership: Story 245/Kai owns `website/sw.js` line 21 (cache 55); Stories 243+244/Riven own `website/games/echo-rounds.html` only. The session-plan dependency line that listed `sw.js` under Riven is superseded by the design-handoff section 3 assignment, recorded in Stories 243, 244, 245 and in `requirements-handoff.md`.

## BDD scenarios

**Scenario 1: All four story files exist with the required structure.**
Given `docs/stories/` after the docs PR merges, when the tree is listed, then story files 243, 244, 245, and 246 exist, and each carries a header (status, author, priority, assigned dev, owner split, collision note, files touched, depends on), a summary, scope/functional requirements, Given/When/Then BDD scenarios, acceptance criteria, a separate design acceptance criteria block copied from Rook's contract, a Plan B, dependencies and collision notes, out of scope, and files touched.

**Scenario 2: Decision 028 has all 8 sections in order.**
Given `docs/design-decisions/028-session96-fps-phase1.md` on `main`, when I read it, then sections 1 through 8 are present in the order of FR-2 with the jakebot ruling C quoted in its binding parts, the state translation, the pause and controller-parity mechanic record, the key numbers, the exclusions, what closes the physical gate, and the release rider with collision ownership.

**Scenario 3: Numbers match the contract and plan.**
Given the four story files and decisions 028 and 003, when I check the figures, then every number is taken from `design-handoff.md` and `session-plan.md`: base `107a06c`, release v0.75.0 conditional, `RUN_MS` 180000, `RUN_AMMO_BUDGET` 40, `FIRE_REPEAT_MS`/`FIRE_COOLDOWN_MS` 150, `PAD_STATUS_MS` 4000, gaps [150, 166.7] ms, drain [5850, 7000] ms, ceiling 6.67 shots/s, copy 397 and 187 chars, cache 54 to 55, precache 29, roster 16/6/23/23, red findings 9, exits PASS 0 / FAIL 1 / RED 2 / SKIP 3. Zero invented numbers.

**Scenario 4: The four Wave 1 artifacts ride byte-identical.**
Given the four `docs/ember-*` files on the docs PR, when their hashes are compared to FR-4, then all four are byte-identical, 0 ranking changes, and 0 scope slots granted to any of the six scanned concepts.

**Scenario 5: The docs PR carries only docs.**
Given the docs PR diff, when I read it, then it touches only `docs/` (the four story files, decision 028, the decision 003 amendment, and the four Wave 1 artifacts; 10 files) with zero `website/`, zero `dev/`, zero `scripts/`, zero `jobs/`, and zero cron-path bytes.

**Scenario 6: Exactly one docs PR, merged by the parent.**
Given Session 96, when the GitHub PR list is read, then exactly 1 docs PR exists against `main` on branch `session96-quinn-stories`, opened by Quinn, and direct pushes to `main` by this story number 0.

**Scenario 7: No open CEO question.**
Given `flambeee-team/requirements-handoff.md`, when I read it, then it carries the story table for 243-246 with the owner split, the collision ownership pin, the acceptance criteria summary, verification commands and thresholds, riders, open questions None with no jakebot consult needed, and the docs PR number and link.

## Acceptance criteria

- **AC-1.** Story files 243, 244, 245, 246 exist in `docs/stories/` with the file names of FR-1, each with all required sections and the design acceptance criteria block kept separate from Quinn's functional scenarios.
- **AC-2.** Decision 028 exists at `docs/design-decisions/028-session96-fps-phase1.md` with exactly the 8 sections of FR-2 in order, containing the ruling C quoted in the binding parts, the state translation (controller-complete Echo Rounds slice), the pause and controller-parity mechanic record, the key numbers (pause clock, trigger repeat, status precedence, probe getters, cache 55, base `107a06c`), the exclusions, what closes the physical gate, and the release rider with collision ownership. Every number comes from the session plan or the design handoff; no new numbers are invented.
- **AC-3.** Decision 003 amendment: `docs/design-decisions/003-fps-input-gate-session56.md` gains the Session 96 section of FR-3 (pad map gains Start index 9 for pause and trigger hold-repeat; protocol gains a pause step and its pass thresholds; gate status remains OPEN-BLOCKED-ON-HARDWARE; rerun condition updated; no hardware claim), with the original Session 56 text, thresholds, and record block untouched.
- **AC-4.** The four Wave 1 market artifacts ride byte-identical: 4 files, 0 bytes changed, 0 scope slots granted, 0 re-ranking; hashes match FR-4.
- **AC-5.** Docs PRs opened by this story: 1 (count), branch `session96-quinn-stories`, against `main`, opened by Quinn, merged by the parent. Direct pushes to `main`: 0. Releases cut: 0. Website bytes: 0. Code bytes: 0. Cron or config bytes: 0. The staged set is exactly the 10 `docs/` files of FR-5.
- **AC-6.** `flambeee-team/requirements-handoff.md` overwritten with today's date (2026-12-19), Session 96: the story table for 243-246 (file, priority, dev owner), the owner split and collision map with the pin (243+244 Riven one PR on `website/games/echo-rounds.html` only; 245 Kai on `dev/*.py` plus `website/sw.js` line 21 only, `CACHE_VERSION` 54 to 55, precache 29 unchanged; 246 Quinn docs-only), what each story is, the acceptance criteria summary, exact copy and paths per story, verification commands and thresholds, riders, open questions None (no jakebot consult needed), and the docs PR number and link so the 01:55 dev wave and the parent can find it.
- **AC-7.** Verification plan: 1 read-back of each of the 6 new or amended doc files after the PR opens (story count 4, decision 028 sections 8/8, decision 003 amendment present with the original text intact); 1 hash comparison of the four `docs/ember-*` artifacts against FR-4; 1 PR diff scan confirming only the 10 allowed `docs/` paths; 1 scan confirming zero website, dev, scripts, jobs, and cron bytes. Pass thresholds: story files = 4, decision 028 sections = 8/8, artifacts byte-identical 4/4, docs PRs = 1, direct pushes to `main` = 0, served bytes = 0. Any single miss = not green.
- **AC-8.** Prior decisions stand: decision 003's original Session 56 ratification (protocol, thresholds, record block) is unchanged and stands; decision 018 (red is never a status) is cited and unchanged; 028 amends nothing else. New evidence only.
- **AC-9.** Culture: plain punctuation, exact numbers, no em dashes, no PII, no invented audience or traffic figures, no traffic-zero interpretation before 2026-12-31, no FPS or controller hardware claim (the gate stays OPEN-BLOCKED-ON-HARDWARE and the only allowed wording is `Controller support is new and unverified on physical hardware.`).

## Design acceptance criteria (Rook, observable BDD, contract section 4, kept separate)

These are Rook's design acceptance criteria for Story 246 from contract section 4 (cross-cutting: the inputs Quinn may cite in decision 028), copied as observable scenarios. They are distinct from the functional criteria above.

- Given main after the docs PR merges, when the tree is listed, then story files 243, 244, 245, 246, decision 028, and the amended decision 003 exist, and decision 028 contains the ruling quote, the state translation, the pause and controller-parity mechanic record, and the key numbers.
- Given the four Wave 1 artifacts on main, when their hashes are compared to the Wave 1 outputs, then all four are byte-identical.
- Given the docs PR diff, when inspected, then it touches only `docs/` (plus this handoff's companions `session-plan.md` and `requirements-handoff.md` in flambeee-team, which stay uncommitted on disk), with zero `website/` and zero `dev/` bytes.

## Plan B (binding)

- A story file contradicting the contract or the session plan: flag to Rook before the PR opens; the contract wins until amended in writing. The PR does not open with a known contradiction.
- Market artifact drift: restore the Wave 1 bytes, never regenerate; hash check in the PR description.
- Docs PR not merged before the 01:55 dev wave: the wave waits. Stories on main first (Session 91 discipline); the dev wave never starts from an unmerged docs branch.
- Decision 028 cannot be written complete in-wave: the ruling quote, the state translation, and the key numbers (items 2, 3, 5 of FR-2) still ship; the narrative sections follow in the same PR before merge. A partial decision never merges silently: missing sections are named in the PR.
- PR merge guard blocks the merge: record the exact refusal, write the blocked chain marker per the session plan, never force or push to `main`. The files stand as written; success is unclaimed until they are on main.

## Dependencies and collision notes

- Story 246 is docs-only and rides the ONE Session 96 docs PR together with stories 243, 244, 245, decision 028, the decision 003 amendment, and the four Wave 1 market artifacts; the parent merges it. No code PR is opened by this story.
- COLLISION OWNERSHIP (binding, recorded in every story file): Stories 243+244 are Riven's ONE dev PR touching ONLY `website/games/echo-rounds.html` (Riven never edits `dev/`, `website/sw.js`, `docs/` or other website files). Story 245 is Kai's PR touching ONLY `dev/*.py` harness files and `website/sw.js` line 21 (`CACHE_VERSION` 54 to 55, single line, `PRECACHE_URLS` stays 29 unchanged); Kai never edits `website/games/echo-rounds.html`. This resolves the session-plan dependency-line ambiguity (it listed `sw.js` under Riven); the design-handoff section 3 and story table assign the `sw.js` bump to Story 245/Kai, so Kai owns `website/sw.js` line 21. Story 246 is Quinn's docs PR.
- `flambeee-team/requirements-handoff.md` and `flambeee-team/session-plan.md` live outside the repo and stay uncommitted on disk; only their content matters to the 01:55 dev wave.
- The four `docs/ember-*` artifacts are the parent's Wave 1 output: byte-identical on the PR, no slot, no re-ranking.
- Story files must land on main before the 01:55 dev wave starts (dependency of 243, 244, 245 on this story's merge).

## Files touched

- New: `docs/stories/243-echo-rounds-pause-state-session96.md`, `docs/stories/244-echo-rounds-controller-parity-and-status-session96.md`, `docs/stories/245-echo-rounds-controller-proof-harness-and-pins-session96.md`, `docs/stories/246-docs-stories-decision-028-session96.md`, `docs/design-decisions/028-session96-fps-phase1.md`.
- Modified: `docs/design-decisions/003-fps-input-gate-session56.md` (Session 96 amendment section appended; original text untouched).
- Wave 1 artifacts as-is: `docs/ember-candidates-session96.json` (new), `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`.
- Outside the repo (uncommitted): `flambeee-team/requirements-handoff.md` (overwritten today).
- No other file is touched by this story. The 10 committed files are every path under `docs/`.

## Out of scope (explicit)

OUT OF SCOPE: no website bytes (including no `website/sw.js` edit; that line belongs to Story 245/Kai), no code bytes, no `dev/` bytes (the untracked proof logs and `__pycache__` dirs never commit), no `scripts/` bytes, no `jobs/` or cron change, no release or version cut, no tag, no blog, no Bluesky post, no deploy, no distribution action of any kind, no traffic-zero interpretation before 2026-12-31, no FPS or controller hardware claim, no seventh app and no Apps work, no game 17, no edits to prior decisions beyond the Session 96 amendment section of decision 003, no regeneration of any Wave 1 artifact, no edit to `design-handoff.md`.

## Required proof

Docs PR diff listing showing exactly the 10 allowed `docs/` paths; story files 243-246 readable on `main` with all required sections; decision 028 readable on `main` with 8/8 sections, the ruling quote, the state translation, the mechanic record, and the key numbers; decision 003 carrying the Session 96 amendment with the original protocol text intact; the four `docs/ember-*` artifacts byte-identical 4/4 against FR-4; `flambeee-team/requirements-handoff.md` carrying the story table, owner split and collision pin, acceptance criteria summary, no open CEO question, and the docs PR number and link; zero website, dev, scripts, jobs, and cron bytes; no v0.75.0 tag newer than v0.74.0 at this story's close.
