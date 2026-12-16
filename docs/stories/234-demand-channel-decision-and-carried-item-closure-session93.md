# Story 234: Demand-channel decision record and carried-item closure (Session 93, P1 docs)

**Status:** Ready (Session 93, 2026-12-16). Rides the Session 93 docs PR; no dev work.
**Author:** Quinn (Business Analyst).
**Priority:** P1, docs (zero code/website bytes).
**Assigned to:** Quinn (no dev owner needed; this story is the decision file plus the Wave 1 market artifacts on the docs PR).
**Base commit:** `5d60916` (Session 92 cleanup merge of #272; HEAD == origin/main).
**Design contract:** `flambeee-team/design-handoff.md`, Session 93, Story 234 sections 234.1 through 234.6 (Rook, binding; the contract wins on reasons, counts, and thresholds).
**Session plan:** `flambeee-team/session-plan.md`, Session 93 (2026-12-16).
**Decision record:** `docs/design-decisions/025-session93-demand-channel.md` (written under this story).
**Latest release:** v0.73.1 stays latest. No release is cut by this story.

## Summary

The demand-channel day needs a written record that lasts: the jakebot ruling quoted in its binding parts, the Wave 1 evidence, the finding summary, and the written disposition that ends the carried list. Three items carry into this session (two honest SKIP proofs and one code note); this story closes all three in writing so the carry-over list ends empty and nothing is relitigated in Session 94. The four Wave 1 market artifacts ride along unchanged as background only. Zero code, zero website, zero harness bytes.

## Scope

1. New file `docs/design-decisions/025-session93-demand-channel.md` with the contents in section 234.1 of the design contract: header, the jakebot ruling quoted, Wave 1 evidence, the finding summary with pointer, the three carried-item closures, forward references.
2. The four Wave 1 market artifacts committed as-is: `docs/ember-candidates-session93.json`, `docs/ember-hot-ideas.json` (three ranked hot-idea records: Small Magic, Spaceships, Passion Code SFW, session 93, date 2026-12-16), `docs/ember-inverted.json` (three inverted concepts on explicit distinct axes "social mode,session length,audience": sandbox Together, The 100-Hour Spaceships, deduction for Hardcore), `docs/ember-seen-sources.json` (three new sources recorded). No ranking change, no slot granted to any of the six; they are background only, explicitly not scope inputs.
3. The three carried-item closures, each a written disposition that ends the carry-over list (no brute-forcing, per the standing rule from decision 024):
   a. GAVEL all-broke unsold live proof: CLOSED as honest SKIP with printed bounds (no hit in 1..200000 pass-only nor 1..20000 copycat-trap; lowest banks observed Cora 322, Bram -38, Mim -61). Terminal. No further search.
   b. TRIVET tab-hidden live proof: CLOSED as honest SKIP with the written Chromium 156 exclusion (headless frozen lifecycle and background tab both leave document.hidden false, so the freeze path cannot be driven). Terminal.
   c. GAVEL zero-bid tie-break note: CLOSED as a note, no code change (the tie letting a zero bid win is discoverable only by playing; recorded, not fixed).
   d. The carry-over list ends EMPTY: 3 of 3 closed, 0 open, 0 carried into Session 94. (The FPS/controller hardware block stays a standing gate outside the carried list; it is not worked today.)
4. Nothing else is edited by this story. No other file is touched.

## BDD scenarios

**Scenario 1: Decision 025 is complete on main.**
Given the docs PR merged, when `docs/design-decisions/025-session93-demand-channel.md` is read on main, then it holds the ruling quoted, the Wave 1 evidence, the finding summary with pointer, and the three closures with bounds, exclusion, and note-each stated.

**Scenario 2: Carried list reads empty.**
Given the decision on main, when the carried-item list is read, then 3 of 3 show CLOSED with terminal wording, 0 show open, and the list states EMPTY with nothing carried into Session 94.

**Scenario 3: Docs-only diff.**
Given main after the docs PR, when the docs diff is listed, then the only added paths are the story files (232, 233, 234), decision 025, and the four docs/ember-* artifacts; zero website/, zero dev/, zero scripts/, zero cron or config paths outside Story 232's new harness file.

**Scenario 4: No release cut.**
Given the whole session, when releases and tags are read, then no v0.73.2 exists, no tag newer than v0.73.1 exists, and v0.73.1 remains latest.

## Acceptance criteria

- **AC-1.** Decision 025 exists on main with header (date 2026-12-16, session 93, no release cut with v0.73.1 latest, base `5d60916`, status accepted), the jakebot ruling quoted in the binding parts, Wave 1 evidence, the finding summary with pointer to `flambeee-team/demand-channel-finding.md`, and the three carried-item closures.
- **AC-2.** Carried items closed: 3 items (2 SKIP proofs plus 1 note), 3 of 3 closed, 0 open, 0 carried forward. Bounds exact: all-broke sweep 1..200000 pass-only and 1..20000 copycat-trap with lowest banks Cora 322, Bram -38, Mim -61; tab-hidden exclusion pins Chromium 156.
- **AC-3.** Wave 1 market artifacts: 4 files (candidates, hot-ideas, inverted, seen-sources) committed as-is, 0 scope slots granted. Stories on the docs PR: 3 files (232, 233, 234) plus decision 025. Releases cut: 0. Version bumps: 0. Website bytes: 0. Harness bytes outside Story 232: 0.
- **AC-4.** Prior decisions stand: decisions 023 (expert clamp-first order, pinned vectors) and 024 (cleanup dispositions, SKIP settlements) are cited and unchanged; this decision changes nothing in them. New evidence only.
- **AC-5.** The docs PR diff adds no `website/`, `dev/`, `scripts/`, cron, or config paths (Story 232's new harness file is dev-wave work, not this PR).

## Plan B (binding, from the contract)

- If the docs PR merge guard blocks the merge: record the exact refusal; write the blocked chain marker per the session plan. Never force or push to main by hand. The decision text stands as the written disposition and success stays unclaimed until the file is on main.
- Temptation to re-run the two SKIP proof searches with bigger bounds: forbidden. Honest SKIPs are settled per decision 024 and the ruling. This story closes them in writing; it does not re-execute them.
- Temptation to fix the zero-bid tie-break in passing: forbidden. The note stays a note with no game code touched. Any code edit is a red.
- Temptation to grant a market-scan concept a slot: forbidden. The scan is background only and none of the six gets a slot. The artifacts ride the PR unchanged.

## Dependencies

None that block writing. Story 234 is docs-only and rides the docs PR this half. Forward references point at stories 232, 233 and the finding path.

## Files touched

- New: `docs/design-decisions/025-session93-demand-channel.md`.
- Wave 1 artifacts as-is: `docs/ember-candidates-session93.json`, `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`.
- Story files 232, 233, 234 on the same docs PR. No other file is touched by this story.

## Out of scope (explicit)

No game 16 in any form (no shared-map sandbox, no season, no deduction ladder). No FPS/controller work. No opening Flambeee Apps. No release or version bump. No dashboard or analytics build. No refactors or cleanup. No game/app edits outside an actual break. No re-running the SKIP proofs. No zero-bid tie-break code change. No market-scan slot for any of the six concepts.

## Required proof

Docs PR diff listing showing only the allowed paths; decision 025 readable on main with the three closures; the carry-over list stated EMPTY; v0.73.1 still latest with no newer tag.
