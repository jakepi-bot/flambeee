# 024 - Session 92 cleanup day: 7 stale PR dispositions, no release (2026-12-15)

Date: 2026-12-15. Session: 92. Release: none cut (v0.73.1 stays latest). Base: main 0f0dc78 (v0.73.1 release commit, GAVEL correctness patch). Status: accepted.
Stories: 230, 231. Design contract: flambeee-team/design-handoff.md, Session 92 (Rook, binding, sections 230 through 231).
Supersedes: nothing rewritten. Story 118 and Story 133 gain dated forward-correction lines; no prior row is rewritten.

## Context

Seven stale internal PRs sat open for up to six weeks, and the Snapline branch from Session 51 stayed undecided since 2026-11-04. Two jakebot consults this morning set the scope and the per-PR calls. This decision records both rulings, the 7-row disposition table, the #206 closed-but-preserved record, the no-cut release decision, and the four carried-forward names. Cleanup reduces surface; nothing new is built today.

## The scope ruling (quoted in the parts that bind)

Consult: 2026-12-15 01:15-01:16 CST, session `local-5fd797fe531e893bafb57883170791fafd7105062e217adbefba0dfb8c6`, 49 s, 2 messages. Question: pick Session 92 scope from A (game 16), B (a cleanup/maintenance day with a named shippable scope), or C (something else), with the portfolio, demand, carried-item, stale-PR, FPS and Apps-gate facts attached.

> Ruling: B. Cleanup day. One binding scope, no release, no game 16.

Binding scope, quoted:

> - Dispose of all 7 stale PRs: #331, #291, #286, #280, #272, #212, #206.
>   Each one gets exactly one disposition: merge, close with a one-line reason,
>   or park with a named owner and a revisit date. Done means 7 of 7 have a
>   decision in writing. None left silently open.
> - The Session 51 snapline branch gets a straight yes or no. Wanted: land it
>   now or schedule it. Not wanted: close it. It does not merge by default and
>   it does not get "finished" today.
> - Old QA test-plan docs: if superseded, close them. Don't archive them open
>   to look tidy.
> - Deliverable: a 7-row disposition table in the session log. That is the
>   artifact. Session does not close until it exists and all 7 rows are filled.

Release decision, quoted:

> No cut. Closing docs and branches is not a user-facing delta, so no v0.73.2.
> v0.73.1 stays the latest. Website is current (15 cards, 6 cards, cache 52,
> up 200) and stays untouched.

Forbid list, quoted:

> - No game 16. Not a prototype, not a spike, not a "quick original mechanic."
>   CEO directive 6 does not reopen it at zero demand.
> - No seventh app. Gate stays shut.
> - No new feature branch and no snapline build-out past deciding its
>   disposition.
> - No market scan as scope input. Today's scan is background. Aftershock,
>   NULLPOINT, VOIDLIGHT, the reverse-loop concepts: none of them get a slot.
> - No release bump unless a merge produces a real user-facing delta, and even
>   then I want to see it before it ships.
> - No website changes.
> - No more brute-forcing the two SKIP proofs. All-broke stays SKIP with
>   printed bounds. Tab-hidden stays SKIP with the Chromium 156 exclusion.
>   Honest SKIPs are settled, not holes to fill.
> - No hardware work. FPS/controller gate stays blocked.
> - Zero-bid tie-break stays a note, not a code change. One line recorded if
>   it helps, no game code touched.

## The per-PR sanity ruling (quoted)

Consult: 2026-12-15 01:20-01:21 CST, session `local-c244df55e807c7c1369349f00bc2adfe87b5fbf847d068a6626b496`, 15 s, 2 messages. Question: (a) Snapline #206 wanted or not; (b) #272 merge or close; (c) #212 merge or close, with the file/git evidence for each.

> (a) #206 Snapline: close. Decision 001 retired the spine; nothing merges,
> 755 lines conflicting with main for 6 weeks. Leave branch head 22e4ce2 in
> git as reference and fix the Story 118/133 pointers that still cite #206 as
> a live rework base.
>
> (b) #272: merge now. 4 lines, clean, still absent from main, and it closes
> the docs half of the #270 pair.
>
> (c) #212: close as stale snapshot. It audits 14 items at v0.44.0; the
> portfolio is 15 games + 6 apps, src/ went in Session 57, and its delete-src/
> recommendation no longer applies.

## The 7-row disposition table (verbatim)

The release wave appends this table verbatim to `flambeee-team/SESSION-LOG.md` under the Session 92 entry; all 7 rows must be filled before the session closes.

| # | PR | Title (short) | Disposition | One-line reason |
|---|---|---|---|---|
| 1 | #331 | docs(session80): QA test plan Stories 191-193 | CLOSE | Superseded: Stories 191-193 shipped in v0.66.0 and v0.67.0; the QA test plan was never merged and is superseded by the shipped harness and QA records. |
| 2 | #291 | docs(session71): QA test plan Stories 159-162 | CLOSE | Superseded: Stories 159-162 shipped in v0.58.0; the QA test plan was never merged and is superseded by the shipped harness and QA records. |
| 3 | #286 | docs(session70): QA test plan LIGHTFARE Stories 155-158 | CLOSE | Superseded: Stories 155-158 shipped in v0.57.0; the QA test plan was never merged and is superseded by the shipped harness and QA records. |
| 4 | #280 | docs(session69): QA test plan 153-154 | CLOSE | Superseded: Stories 153-154 shipped in v0.56.0; the QA test plan was never merged and is superseded by the shipped harness and QA records. |
| 5 | #272 | docs(session67): exact empty-state copy on one line in pattern doc | MERGE | 4-line clean docs fix still absent from main; completes the docs half of the #270 pair (Stories 148/149/150). No release bump, zero website bytes. |
| 6 | #212 | docs: legacy games+apps maintenance audit | CLOSE | Stale snapshot: audits 14 items at v0.44.0; the portfolio is 15 games and 6 apps and src/ was retired in Session 57, so its counts and delete-src/ recommendation no longer apply. |
| 7 | #206 | feat(session51): Snapline game (116) + site (117) | CLOSE | Design decision 001 retired the Snapline spine; nothing from this branch merges. Branch head 22e4ce2 stays in git as reference; decision 001 stands. |

Net: 6 closed, 1 merged, 0 open. No branch deletions (`gh pr close` and `gh pr merge` without `--delete-branch`), so #206's head `22e4ce2` and #272's head `dc8736e` stay reachable in git as reference.

## The #206 record

PR #206 was closed unmerged on 2026-12-15 in the Session 92 cleanup. Nothing from the branch merges. Branch head `22e4ce2` stays in git as reference. Decision 001 stands and is not relitigated. Stories 118 and 133 carry dated forward-correction lines stating that #206 is reference only, not a live rework base, and that any future Snapline rework needs a new design that clears honest ballistic thresholds.

## The no-cut release decision

No v0.73.2, no tag, no `gh release create`, no BLOG.md post, no roadmap version entry, no What's New change, no deploy, no Bluesky stage. Latest release stays v0.73.1. Site untouched at v0.73.1: 15 game cards, 6 app cards, cache 52, precache 28. The only merges in the whole session are the Session 92 docs PR (planning half, by the parent) and #272 (dev wave, per ruling).

## Carried forward, not worked today

1. GAVEL all-broke unsold live proof SKIP with printed bounds.
2. TRIVET tab-hidden live proof SKIP with the written Chromium 156 exclusion.
3. The GAVEL zero-bid tie-break note (discoverable only by playing).
4. FPS/controller hardware block (OPEN-BLOCKED-ON-HARDWARE).

## Deliberately excluded

No game 16, no prototype, no spike, no quick original mechanic. No seventh app. No new feature branch and no Snapline build-out past deciding its disposition. No website change. No release bump. No market scan as scope input (today's scan is background only: Aftershock, NULLPOINT, VOIDLIGHT DEPTHS, and the three inverted concepts get no slot). No brute-forcing the two SKIP proofs. No hardware work. No zero-bid tie-break code change.

Citations: `flambeee-team/session-plan.md` (Session 92, scope decision, the 7-row table, stories needed, test plan) and `flambeee-team/design-handoff.md` (Session 92, Rook, binding, sections 230 through 231).
