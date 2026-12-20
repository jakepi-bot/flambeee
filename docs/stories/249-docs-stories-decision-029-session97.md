# Story 249: Docs, stories 247-249, decision 029, and Wave 1 artifacts (Session 97, P1)

**Status:** Ready (Session 97, 2026-12-20). Rides the Session 97 docs PR; no dev work.
**Author:** Quinn, Business Analyst.
**Priority:** P1, docs (zero code bytes, zero website bytes, zero served bytes).
**Assigned to:** **Quinn** (docs-only; the parent merges the one docs PR).
**Base commit:** `bb47f1f` (Session 96 release fix; HEAD == origin/main).
**Design contract:** `flambeee-team/design-handoff.md`, Session 97 (Rook, binding; sections 1 to 2 story contracts, section 3 cross-cutting including 3.5 decision 029 draft inputs; Story 249 is out of contract here except for section 3.5 and owned by this story).
**Session plan:** `flambeee-team/session-plan.md`, Session 97 (2026-12-20), Echo Rounds auto-pause on tab hidden and window blur, v0.75.1 patch only if it lands.
**Latest release:** v0.75.0 stays latest until the release wave cuts v0.75.1. No release is cut by this story.

## Summary

This is the docs half of Session 97: story files 247, 248, and 249 in `docs/stories/`, `docs/design-decisions/029-session97-echo-autopause.md` with the jakebot ruling B quoted in its binding parts, the state translation, the auto-pause mechanic record and key numbers, the named touch-only limitation, the hardware gate unchanged, and the exclusions, plus the four Wave 1 market artifacts (new candidates file plus three modified) riding byte-identical. One docs branch (`session97-quinn-stories`), one docs PR against `main`, opened by Quinn and merged by the parent so the story files are on main for the 01:55 dev wave. Zero code bytes, zero website bytes (the sole `website/sw.js` line 21 cache bump belongs to Story 248/Kai, not to this PR).

## Scope / functional requirements

FR-1 (story files, binding contents, contract sections 1 to 2):

- `docs/stories/247-echo-rounds-autopause-session97.md` (Riven): the Story 247 contract of section 1 of the handoff, as testable requirements (states/inputs/transitions, `canAutoPause`/`canPause`/`resumePathPresent` predicates, pauseGame-only composition, exact formulas with units, frozen tuning table, edge cases E1-E12 and Plan B, BDD scenarios, balance simulation plan).
- `docs/stories/248-echo-rounds-autopause-proof-harness-session97.md` (Kai): section 2 of the handoff (binding leg names `autopause-01-hidden-tab`, `autopause-01-hidden-synthetic`, `autopause-02-window-blur`, `autopause-03-predicate`, `autopause-04-expiry-wins`, `autopause-05-held-input`, `autopause-touch-01-no-strand`; procedures and pass assertions; formulas/tolerances; cache pins 55 to 56, precache 29, `ECHO_BODY_ANCHOR` re-pin, red anchor `bb47f1f` exit 2, exit discipline; edge cases F1-F6 and Plan B).
- `docs/stories/249-docs-stories-decision-029-session97.md` (Quinn): this section; one docs branch, one docs PR, parent merges.

Each story file carries a header (status, author, priority, assigned dev, owner split, collision note, files touched, depends on), a summary, scope/functional requirements (FR-1, FR-2, ...), Given/When/Then BDD scenarios, acceptance criteria, a separate Rook design acceptance criteria block transcribing the design-handoff BDD scenarios verbatim, a Plan B, dependencies, out of scope, and files touched, plus proof required in the dev record. Every exact string, formula, constant, threshold, leg name, and file:line comes from `design-handoff.md` (or `session-plan.md` where the handoff cites it); no numbers are invented.

FR-2 (decision 029, binding contents, contract section 3.5). `docs/design-decisions/029-session97-echo-autopause.md` contains, following the structure of decision 028:

1. Header facts: date 2026-12-20, Session 97, base `bb47f1f`, stories 247-249, release target v0.75.1 patch earned only if the slice lands.
2. Ruling B quoted in the parts that bind (plain punctuation), including the touch seam paragraph.
3. State translation: shipped FPS at 1,505 lines; defect at lines 838-841 (`clearHeld()` only, `paused` stays false, 180 s clock drains); TRIVET precedent (Stories 217/222 FR-9); Echo Rounds is the second game with the same gap.
4. Mechanic record and key numbers: `canAutoPause(now) = canPause(now) && resumePathPresent` with `resumePathPresent = (!touchCapable) || padConnected || (inputMode !== 'touch')`; single `performance.now()` read per edge; `pauseGame`-only composition on the taken edge (trigger/A latch preservation); idempotent no-op while paused; `clearHeld()` unchanged on every untaken edge; freeze identity `now - pausedDelta(now) = pausedAt`; expiry-wins at delivery instant, no grace; status row 1 `Paused. P or Start to resume.` (29 chars); no auto-resume; resume continues exact remaining time; probe version `'128'` and member set unchanged; `.keys` 397 / `#touchHint` 187 byte-identical; no new constant, state variable, clock term, or touch control.
5. Touch-only limitation named verbatim (contract section 3.5): on touch-driven sessions with no keyboard and no connected pad, Echo Rounds does not auto-pause on tab hidden or window blur and the run clock keeps running while away, exactly as in v0.75.0. Touch-capable sessions driven by keyboard/mouse, and any session with a connected pad at the edge instant, do auto-pause. Residual recorded: a pad that was the only resume path and disconnects while paused leaves the touch session paused (same residual as shipped manual pad pause); no un-pause mechanism added.
6. Proof record: leg names `autopause-01` to `autopause-05`, `autopause-touch-01`; real-hidden precondition (`document.hidden` true + stalled frames) or honest SKIP bound with synthetic sub-leg; red anchor `bb47f1f` exit 2 naming autopause-01/02/03/05; repeat counts and zero-flake threshold (contract section 2.6); cache 55 to 56, precache 29, grep gate clean with classified exceptions (contract section 3.3).
7. Hardware gate unchanged: OPEN-BLOCKED-ON-HARDWARE (decision 003 as amended Session 96). Allowed wording only: `Controller support is new and unverified on physical hardware.` `NOT HARDWARE` on every harness run. Synthetic pad proof closes nothing.
8. Exclusions (contract section 0 list, carried) and still-open items: Jake picks a distribution channel (memo parked); re-read the zero on 2026-12-31; a human with a physical pad runs the decision 003 six-step protocol; touch-only auto-pause remains a named limitation until a resume control exists by decision, not by drift.

FR-3 (Wave 1 artifacts, byte-identical). These four files ride the docs PR exactly as produced in Wave 1; Quinn verifies hashes, never rewrites content:

- `docs/ember-candidates-session97.json` (new)
- `docs/ember-hot-ideas.json` (modified)
- `docs/ember-inverted.json` (modified)
- `docs/ember-seen-sources.json` (modified)

Their sha256 at write time (verified 2026-12-20 against the working tree): candidates `0ab136ee918dc50f7242e64cc02cdcadd93154c2feec91dc875b1ec26b29ff45`; hot-ideas `4caaddcab9c99367f619a8c5896a03ead8256dabc5be18c1c515c0a5b282fa15`; inverted `5489e219fb2e3e9e597eb211f06c0cfd3bda39a649884d54210726e4f39987d9`; seen-sources `0ed912cea7dd779841b36dd4c0ea9f317d7fc3abd6fd9ce75d56b4bbc7dd8732`. The market scan is recorded background, explicitly not a scope input: three hot ideas (AI Browser Game Jam 6 on irt.io, Slopwater on browsergaming.com, Hellway 66 on wkd1973.itch.io) and three inverted concepts (Lonely multiplayer, The 100-Hour Slopwater, Hellway in Reverse) grant 0 slots.

FR-4 (tuning and pin table, contract cross-cutting section 3).

| Name | Value | Location |
|---|---|---|
| Story files | 247, 248, 249 | `docs/stories/` |
| Decision record | 029 | `docs/design-decisions/029-session97-echo-autopause.md` |
| Wave 1 artifacts | 4 files, byte-identical, hashes in FR-3 | `docs/ember-*.json` |
| Docs PRs | exactly 1 on branch `session97-quinn-stories` | Quinn opens, parent merges |
| Served bytes changed | 0 | acceptance check |
| Base commit | `bb47f1f` | Session 96 release fix, HEAD == origin/main |
| Roster | 16 games, 6 apps, 23 pages, precache 29 | unchanged |

FR-5 (edge cases and failure modes):

- A story file contradicting the contract or the session plan (exact string, formula, constant, threshold, leg name, file:line) is a docs defect: Quinn flags it to Rook before the PR opens; the contract wins until amended in writing.
- Market artifact drift (any byte differs from the Wave 1 output): restore the Wave 1 bytes; never regenerate. Hash check in the PR description.
- Docs PR not merged before the 01:55 dev wave: the wave waits (stories on main first). The dev wave does not start from an unmerged docs branch.
- The docs branch must never stage anything outside the 8 named `docs/` files: the working tree also carries untracked `dev/proof-logs/*`, `dev/__pycache__/`, and `scripts/__pycache__/` that must never be committed. `git diff --cached --name-only` must list exactly the 8 files before the commit.
- Collision ownership: Story 248/Kai owns `website/sw.js` line 21 (cache 56), `dev/*.py`, and the discovery `ECHO_BODY_ANCHOR`; Story 247/Riven owns `website/games/echo-rounds.html` only. Recorded in Stories 247, 248, 249 and in `requirements-handoff.md`.

## BDD scenarios

**Scenario 1: All three story files exist with the required structure.**
Given `docs/stories/` after the docs PR merges, when the tree is listed, then story files 247, 248, and 249 exist, and each carries a header (status, author, priority, assigned dev, owner split, collision note, files touched, depends on), a summary, scope/functional requirements, Given/When/Then BDD scenarios, acceptance criteria, a separate design acceptance criteria block copied from Rook's contract, a Plan B, dependencies and collision notes, out of scope, and files touched.

**Scenario 2: Decision 029 has all required sections in order.**
Given `docs/design-decisions/029-session97-echo-autopause.md` on `main`, when I read it, then the header facts, ruling B quote, state translation, mechanic record and key numbers, the named touch-only limitation, the proof record, the unchanged hardware gate with allowed wording only, the exclusions, and the still-open items are present in the order of FR-2.

**Scenario 3: Numbers match the contract and plan.**
Given the three story files and decision 029, when I check the figures, then every number is taken from `design-handoff.md` and `session-plan.md`: base `bb47f1f`, release v0.75.1 conditional, `RUN_MS` 180000, copy 397 and 187 chars, `PAUSE_LINE` 29 chars, probe version `'128'`, cache 55 to 56, precache 29, roster 16/6/23, exits PASS 0 / FAIL 1 / RED 2 / SKIP 3, red anchor `bb47f1f` naming autopause-01/02/03/05 only. Zero invented numbers.

**Scenario 4: The four Wave 1 artifacts ride byte-identical.**
Given the four `docs/ember-*` files on the docs PR, when their hashes are compared to FR-3, then all four are byte-identical, 0 ranking changes, and 0 scope slots granted to any of the six scanned concepts.

**Scenario 5: The docs PR carries only docs.**
Given the docs PR diff, when I read it, then it touches only `docs/` (the three story files, decision 029, and the four Wave 1 artifacts; 8 files) with zero `website/`, zero `dev/`, zero `scripts/`, zero `jobs/`, and zero cron-path bytes.

**Scenario 6: Exactly one docs PR, merged by the parent.**
Given Session 97, when the GitHub PR list is read, then exactly 1 docs PR exists against `main` on branch `session97-quinn-stories`, opened by Quinn, and direct pushes to `main` by this story number 0.

**Scenario 7: No open CEO question.**
Given `flambeee-team/requirements-handoff.md`, when I read it, then it carries the story table for 247-249 with the owner split, the named touch-only limitation, the acceptance criteria summary, open questions None with no CEO question (judgement calls per the 2026-10-15 jakebot rule), base `bb47f1f`, cache 55 to 56, precache 29, roster 16/6/23, the 01:55 dev wave and 02:55 release wave plan, and the docs PR number and link.

## Acceptance criteria

- **AC-1.** Story files 247, 248, 249 exist in `docs/stories/` with the file names of FR-1, each with all required sections and the design acceptance criteria blocks kept separate from Quinn's functional scenarios (AC247-1..AC247-10 in Story 247, AC248-1..AC248-5 in Story 248).
- **AC-2.** Decision 029 exists at `docs/design-decisions/029-session97-echo-autopause.md` following the structure of decision 028, containing the header facts (2026-12-20, Session 97, base `bb47f1f`, stories 247-249, v0.75.1 conditional), ruling B quoted in the binding parts, the state translation, the mechanic record and key numbers, the verbatim named touch-only limitation, the proof record (legs, precondition or honest SKIP, red anchor exit 2 naming autopause-01/02/03/05, repeat counts, cache 55 to 56, precache 29, grep gate), the unchanged hardware gate with allowed wording only, the exclusions, and the still-open items. Every number comes from the session plan or the design handoff; no new numbers are invented.
- **AC-3.** The four Wave 1 market artifacts ride byte-identical: 4 files, 0 bytes changed, 0 scope slots granted, 0 re-ranking; hashes match FR-3.
- **AC-4.** Docs PRs opened by this story: 1 (count), branch `session97-quinn-stories`, against `main`, opened by Quinn, merged by the parent. Direct pushes to `main`: 0. Releases cut: 0. Website bytes: 0. Code bytes: 0. Cron or config bytes: 0. The staged set is exactly the 8 `docs/` files of FR-4.
- **AC-5.** `flambeee-team/requirements-handoff.md` overwritten with today's date (2026-12-20), Session 97: the story table for 247-249 (file, title, priority, dev owner), what each story is, the acceptance criteria summary, the separate design acceptance criteria blocks referenced, visual descriptions (none; no visual surface changes, copy byte-identical), the ownership/collision split, the named touch-only limitation, open questions None (no CEO question; judgement calls per the 2026-10-15 jakebot rule), base commit `bb47f1f`, cache 55 to 56, precache 29, roster 16/6/23, the 01:55 dev wave and 02:55 release wave plan (v0.75.1 only if landed), and the docs PR number and link.
- **AC-6.** Verification plan: 1 read-back of each of the 4 new doc files after the PR opens (story count 3, decision 029 sections complete); 1 hash comparison of the four `docs/ember-*` artifacts against FR-3; 1 PR diff scan confirming only the 8 allowed `docs/` paths; 1 scan confirming zero website, dev, scripts, jobs, and cron bytes. Pass thresholds: story files = 3, artifacts byte-identical 4/4, docs PRs = 1, direct pushes to `main` = 0, served bytes = 0. Any single miss = not green.
- **AC-7.** Prior decisions stand: decision 028 (Session 96 pause and controller parity) is cited and unchanged; decision 003's gate stays OPEN-BLOCKED-ON-HARDWARE; 029 amends nothing. New evidence only.
- **AC-8.** Culture: plain punctuation, exact numbers, no em dashes, no PII, no invented audience or traffic figures, no traffic-zero interpretation before 2026-12-31, no hardware claim (the gate stays OPEN-BLOCKED-ON-HARDWARE and the only allowed wording is `Controller support is new and unverified on physical hardware.`).

## Design acceptance criteria (Rook, observable BDD, contract section 3.5, kept separate)

These are Rook's design acceptance criteria for Story 249 from contract section 3.5 (the decision 029 draft inputs), copied as observable scenarios. They are distinct from the functional criteria above.

- Given main after the docs PR merges, when the tree is listed, then story files 247, 248, 249 and decision 029 exist, and decision 029 contains the ruling quote, the state translation, the mechanic record and key numbers, the named touch-only limitation, and the proof record.
- Given the four Wave 1 artifacts on main, when their hashes are compared to the Wave 1 outputs, then all four are byte-identical.
- Given the docs PR diff, when inspected, then it touches only `docs/` (plus this handoff's companions `session-plan.md` and `requirements-handoff.md` in flambeee-team, which stay uncommitted on disk), with zero `website/` and zero `dev/` bytes.

## Plan B (binding)

- A story file contradicting the contract or the session plan: flag to Rook before the PR opens; the contract wins until amended in writing. The PR does not open with a known contradiction.
- Market artifact drift: restore the Wave 1 bytes, never regenerate; hash check in the PR description.
- Docs PR not merged before the 01:55 dev wave: the wave waits. Stories on main first; the dev wave never starts from an unmerged docs branch.
- Decision 029 cannot be written complete in-wave: the ruling quote, the state translation, the key numbers, and the names touch-only limitation still ship; the narrative sections follow in the same PR before merge. A partial decision never merges silently: missing sections are named in the PR.
- PR merge guard blocks the merge: record the exact refusal, never force or push to `main`. The files stand as written; success is unclaimed until they are on main.

## Dependencies and collision notes

- Story 249 is docs-only and rides the ONE Session 97 docs PR together with stories 247, 248, decision 029, and the four Wave 1 market artifacts; the parent merges it. No code PR is opened by this story.
- COLLISION OWNERSHIP (binding, recorded in every story file): Story 247 is Riven's, touching ONLY `website/games/echo-rounds.html` (listener wiring lines 838-841 + one helper). Story 248 is Kai's, touching ONLY `dev/*.py` harness files and pin constants, `website/sw.js` line 21 (`CACHE_VERSION` 55 to 56, single line, precache 29 unchanged), and `dev/discovery-proof.py` `ECHO_BODY_ANCHOR` re-pin; Kai never edits `website/games/echo-rounds.html`. Kai owns `dev/*.py` + `website/sw.js` line 21 + discovery anchor. Story 249 is Quinn's docs PR.
- `website/sw.js` line 21 belongs to Story 248/Kai (single owner), not Riven.
- `flambeee-team/requirements-handoff.md` and `flambeee-team/session-plan.md` live outside the repo and stay uncommitted on disk; only their content matters to the 01:55 dev wave.
- The four `docs/ember-*` artifacts are Wave 1 output: byte-identical on the PR, no slot, no re-ranking.
- Story files must land on main before the 01:55 dev wave starts (dependency of 247, 248 on this story's merge).

## Files touched

- New: `docs/stories/247-echo-rounds-autopause-session97.md`, `docs/stories/248-echo-rounds-autopause-proof-harness-session97.md`, `docs/stories/249-docs-stories-decision-029-session97.md`, `docs/design-decisions/029-session97-echo-autopause.md`.
- Wave 1 artifacts as-is: `docs/ember-candidates-session97.json` (new), `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`.
- Outside the repo (uncommitted): `flambeee-team/requirements-handoff.md` (overwritten today).
- No other file is touched by this story. The 8 committed files are every path under `docs/`.

## Out of scope (explicit)

OUT OF SCOPE: no website bytes (including no `website/sw.js` edit; that line belongs to Story 248/Kai), no code bytes, no `dev/` bytes (the untracked proof logs and `__pycache__` dirs never commit), no `scripts/` bytes, no `jobs/` or cron change, no release or version cut, no tag, no blog, no Bluesky post, no deploy, no distribution action of any kind, no traffic-zero interpretation before 2026-12-31, no hardware claim, no seventh app and no Apps work, no game 17, no regeneration of any Wave 1 artifact, no edit to `design-handoff.md` or `session-plan.md`.

## Required proof

Docs PR diff listing showing exactly the 8 allowed `docs/` paths; story files 247-249 readable on `main` with all required sections; decision 029 readable on `main` with the ruling quote, the state translation, the mechanic record, the key numbers, the named touch-only limitation, the proof record, and the hardware gate wording; the four `docs/ember-*` artifacts byte-identical 4/4 against FR-3; `flambeee-team/requirements-handoff.md` carrying the story table, owner split and collision pin, acceptance criteria summary, no open CEO question, base `bb47f1f`, cache 55 to 56, precache 29, roster 16/6/23, and the docs PR number and link; zero website, dev, scripts, jobs, and cron bytes; no v0.75.1 tag cut by this story.
