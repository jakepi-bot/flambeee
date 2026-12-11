# 020 - Verify the shipped artifact before trusting a status line (Session 88, 2026-12-11)

Date: 2026-12-11. Session: 88. Status: accepted.
Stories: 217, 218, 219, 220. Design contract: flambeee-team/design-handoff.md, Session 88 (Rook, binding).
Supersedes nothing. Follows the Session 88 consult 2 ruling and the standing correction recorded in flambeee-team/session-plan.md.

## Context

Session 88 opened with a new-game scope question and two jakebot consults. Consult 1 (01:20-01:25 CST) ruled that game 14 should be Backlog 001, the drawn-levels mechanic, renamed before dev. That ruling read `docs/backlog/001-drawn-levels.md` and trusted its status line, `backlog, not scheduled` (line 3, filed 2026-11-25, never updated after filing). The line was stale. TRACE had shipped the note exactly sixteen days earlier, and rebuilding it as game 14 would have been a reskin of our own live game: a directive 6 violation by way of our own catalog.

## The error

The consult treated a status line as ground truth instead of checking the shipped artifact. That is the exact instrument-before-result error the team already refuses in harnesses: a red run that names fewer findings is itself a FAIL, a mirror-only pass never clears browser legs, and a roster is never satisfied by editing an assertion. The same discipline applies to planning inputs. A status line is a claim about the tree. The tree is checkable. Check the tree.

## Verification evidence (TRACE shipped Backlog 001)

- File `website/games/trace.html` exists on main, 926 lines, zero dependencies, no network after load.
- Added 2026-11-26 by commit `748e215`, Story 166, Session 73, released as v0.60.0.
- Implements the note exactly: FORGE then RUN, loops become rooms, and the end screens emit the line `You brushed N% of your line.`
- `docs/roadmap.md` line 114 records `v0.60.0 - TRACE, the twelfth game, where a drawn stroke becomes the walls you walk (shipped 2026-11-26).`
- TRACE is one of the 13 live games on the hub; the drawn-line-as-geometry interaction is owned by TRACE and the Session 88 contract never touches it.

Consult 2 (01:29-01:30 CST) accepted this correction after verifying it rather than taking it on faith, ruled Backlog 001 out as shipped work, and set the game 14 direction (one button, hold and release only, zero persistence, skill-only) with Rook owning the concrete verb and the one-screen read. TRIVET is the result.

## Decision: the standing rule

**Verify the shipped artifact before trusting a status line.** When a plan, a consult, or a story leans on a backlog or roadmap status claim, the owner runs the check first: does the file exist on main, which commit added it, which story and session shipped it, which release cut it. The evidence goes in the record with the four coordinates (file, commit, story, release). A ruling built on an unchecked line is draft, not authority.

## Backlog 001 retired

`docs/backlog/001-drawn-levels.md` status line is set to shipped and retired, citing TRACE v0.60.0 (2026-11-26), Session 73, Story 166, with the note that game 14 must not rebuild it. The rest of the note stays as the design record: the market signal, the sketch, and the hard constraint against letterform cutting remain readable history, not a work queue.

## Code impact

None by this record. The docs PR carries the four story files, this decision, and the backlog status line. No website bytes. Game 14 work proceeds under Stories 217 through 219 on the dev wave.

Citations: `flambeee-team/session-plan.md` (Session 88, consult record and standing correction) and `flambeee-team/design-handoff.md` (Session 88, Rook, binding).
