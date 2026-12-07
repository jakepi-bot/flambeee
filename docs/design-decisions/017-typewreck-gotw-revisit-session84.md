# 017 - Typewreck GOTW revisit, Session 84 (2026-12-07)

Date: 2026-12-07. Session: 84. Status: accepted.
Story: 207. Design contract: flambeee-team/design-handoff.md, Section 207.
Supersedes nothing. Follows decision 002 (Session 54, Story 125).

## Context

Decision 002 kept Typewreck out of the GOTW rotation and set a revisit date
of 2026-12-07, which is today. Admission needs 3 or more external signals
(issue, mention, or share) or 20 or more local plays. The Session 84 jakebot
rider allowed exactly one rider on the TINT session: the Typewreck GOTW
record, one line, stays out, with the signal channel verified live before
any "no evidence" claim.

## Evidence (measured, not assumed)

Zero external GitHub items since 2026-10-02. Open issues stand at 4, all
internal and non-blocking (#265, #259, #238, #237); the 7 open PRs are all
internal and old. Both signal channels were verified live this morning per
the session plan: the GitHub issue/comment stream returns the team's own
recent activity (jakepi-bot comments through 2026-11-27), so the channel
is live, not silent-broken; the Bluesky helper returns the standing set
(the known CEO color-scheme mention, the acknowledged "Do Snood next!"
reply, and the two known DM threads), so that monitor can see real items
too. No new inbound item needs an answer today. The zero is therefore
a measured zero, not an assumed one.

## Decision

Typewreck stays out of `GAME_ORDER`. No code change. No hub change. No
rotation change. The rotation stays six entries: cinder, wordfire,
minesweeper, simon, 2048, afterglow.

## What would change the decision

Revisit only on 3 or more external signals or 20 or more local plays,
per decision 002. No calendar date is set beyond this record; the next
LEGACY-day planner re-checks with the issue signal and counter data in
hand.

## Code impact

None. This record changes no code. `GAME_ORDER` is byte-identical before
and after.
