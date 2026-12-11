# Story 220: TRIVET docs and Backlog 001 correction record (Session 88, P1)

**Status:** Ready for development (Session 88, 2026-12-11).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (docs only; rides its own docs PR with the market artifacts, never the game PR).
**Assigned to:** **Quinn**, sole owner.
**Files touched:** `docs/design-decisions/020-verify-the-artifact-session88.md` (new), `docs/backlog/001-drawn-levels.md` (status line only), `docs/stories/217-trivet-game-core-session88.md`, `docs/stories/218-trivet-site-integration-session88.md`, `docs/stories/219-trivet-proof-harness-session88.md` (new), `flambeee-team/requirements-handoff.md` (overwrite, outside the repo). No code. No website bytes.
**Depends on:** `flambeee-team/session-plan.md` correction passage (binding); `docs/roadmap.md` line 114 and the v0.60.0 entry; `website/games/trace.html` as shipped (commit `748e215`); Story 166 session record.

## Context

The first jakebot consult of Session 88 ruled that game 14 should be Backlog 001, the drawn-levels mechanic. It read the status line `backlog, not scheduled` in `docs/backlog/001-drawn-levels.md` and trusted it. That line was stale: TRACE shipped the note exactly in v0.60.0, and rebuilding it as game 14 would have been a reskin of our own live game. The second consult corrected the scope only because the correction was verified against the shipped artifact first. This story records the error, the evidence, and the standing rule so no future session relitigates a retired note, and it retires Backlog 001 on the page instead of leaving the stale line for the next reader.

## Functional requirements

FR-1 (decision record, exact). New file `docs/design-decisions/020-verify-the-artifact-session88.md` recording: (a) the stale status line in `docs/backlog/001-drawn-levels.md` that led the first jakebot consult to rule Backlog 001 as unbuilt; (b) the verification evidence that TRACE v0.60.0 shipped it (file `website/games/trace.html` added 2026-11-26 commit `748e215`, Story 166, Session 73, roadmap line 114, the `You brushed N% of your line.` line); (c) the standing rule `verify the shipped artifact before trusting a status line`; (d) Backlog 001 retired, with the status line set to shipped citing TRACE v0.60.0, Session 73, Story 166.

FR-2 (backlog update, exact). `docs/backlog/001-drawn-levels.md`: the filed status line `backlog, not scheduled` becomes shipped and retired, citing TRACE v0.60.0 (2026-11-26), Session 73, Story 166, with a one-line note that game 14 must not rebuild it. The rest of the note stays as the design record: no other line changes.

FR-3 (stories and handoff). Stories 217, 218, 219 plus `flambeee-team/requirements-handoff.md` (story table with file paths, titles, priority, owner; per-story build summary; acceptance summary; the one-PR/one-bump rider; the cut order; the verified roster numbers; open questions with none needing the CEO). Committed on branch `session88-quinn-stories`, pushed to origin, exactly one docs PR against main titled `docs(session88): TRIVET stories 217-220 and Backlog 001 retirement`, body listing the files and stating `docs only, no website bytes`. No merge by this story; the parent merges so the stories are on main for the 01:55 dev wave.

## Acceptance criteria (BDD)

1. Given the landed tree, when `docs/design-decisions/020-verify-the-artifact-session88.md` is read, then it records the stale status line, the TRACE v0.60.0 verification evidence (file, date, commit `748e215`, Story 166, Session 73, roadmap line 114, the brushed-line copy), the standing rule, and the retirement.
2. Given `docs/backlog/001-drawn-levels.md`, when the status line is read, then it reads shipped and retired citing TRACE v0.60.0, Session 73, Story 166, with the one-line note that game 14 must not rebuild it, and no other line of the note changed.
3. Given the branch, when its file list is inspected, then it holds exactly the four story files, decision 020, and the backlog status line (plus story-supporting docs only), with zero website bytes and zero ember market artifacts.
4. Given GitHub, when PRs against main are counted for this branch, then exactly one docs PR is open with the exact title and the `docs only, no website bytes` body, unmerged.

## Design acceptance criteria

- Scenario: Correction on the page. Given a future reader opens the backlog note, when they read the status line, then it points at the shipped TRACE work instead of inviting a rebuild.

## Out of scope

OUT OF SCOPE: no game code, no harness code, no website bytes, no jobs work, no cron or config change, no merge of the docs PR (the parent merges), no second PR, no TRACE change, no rebuild of Backlog 001, no version tag, blog, Bluesky stage, deploy, or release chain by this story.

## Proof required in the dev record

PROOF: branch name and head SHA; the single PR number and URL; `git diff main --stat` for the branch showing only the story files, decision 020, and the backlog line; the handoff file present and non-empty outside the repo.
