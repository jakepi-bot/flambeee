# Story 238: Distribution memo and decision record (Session 94, P1 docs)

**Status:** Ready (Session 94, 2026-12-17). Rides the Session 94 docs PR; no dev work.
**Author:** Quinn (Business Analyst).
**Priority:** P1, docs (zero code, zero website, zero served bytes).
**Assigned to:** Quinn (docs-only; the parent merges the one docs PR).
**Base commit:** `c755e24` (Session 93 docs merge of #368; HEAD == origin/main).
**Design contract:** `flambeee-team/design-handoff.md`, Session 94, Story 238 sections 238.1 through 238.6 (Rook, binding; the contract wins on channels, counts, sections, and thresholds).
**Session plan:** `flambeee-team/session-plan.md`, Session 94 (2026-12-17), measurement and discovery release v0.73.2.
**Latest release:** v0.73.1 stays latest until the release wave cuts v0.73.2. No release is cut by this story.

## Summary

Two months of zero inbound ends this session with a written record that lasts: decision 026 quoting the jakebot ruling in its binding parts, the Wave 1 evidence including the access-log facts and the 343 `/robots.txt` 404s, the measurement window, and the exclusions; plus a half-page distribution memo naming three candidate channels with what each needs, what it costs in effort, and how its reach will be measured. Nothing is executed: no account, no submission, no forum post, no paid promotion. The memo is the deliverable, the channel pick is Jake's, and the re-read of the zero happens on 2026-12-31.

## Scope

1. New `flambeee-team/distribution-memo.md`, at most 40 lines (the half-page bound enforced as a hard number), naming exactly these three channels in this order, each with authority, effort, and expected reach:
   1. **itch.io browser-games listing.** Authority: a new itch.io account owned and controlled by Jake, an external identity that is irreversible once public, not the team's to create. Effort: about 1-2 hours (listing page, description, link to `https://flambeee.com`, existing screenshots reused). Expected reach: the itch.io browser-games browse and search audience, discovered by browse and search; no numeric reach claim without a cited source; effect measured by the page-view rollup from 2026-12-31.
   2. **Product Hunt launch.** Authority: a Product Hunt maker account plus email verification, and a public launch thread that cannot be quietly undone, Jake's call. Effort: about half a day (assets, tagline, launch-day thread participation). Expected reach: a same-day spike from the Product Hunt homepage and daily newsletter to a tech and tooling audience; no numeric claim without a cited source; measured the same way.
   3. **Reddit r/webgames (and its self-promo rules).** Authority: a Reddit account and compliance with the subreddit's self-promotion ratio; the post is public and permanent, Jake's call. Effort: about 1 hour (one post with a playable link and a plain description). Expected reach: a niche, on-topic thread with a multi-day lifespan; no numeric claim without a cited source; measured the same way.
2. The memo also states plainly: no action was taken on any channel; 0 accounts created, 0 submissions, 0 forum posts, 0 paid promotion; the channel pick is Jake's; the standing `@flambeee` Bluesky release post is the only in-team distribution action this session and is not counted as distribution (two months of standing posts produced 0 mentions).
3. New `docs/design-decisions/026-session94-measurement-and-discovery.md` with exactly these 8 sections in this order:
   1. Header: date 2026-12-17, session 94, release target v0.73.2, base `c755e24`, status accepted.
   2. The jakebot ruling A quoted in the binding parts: the "zero is unread until the instrument exists" paragraph, the instrumentation shape, the forbid list, the done list, the distribution authority paragraph, and the measurement window.
   3. Scope: the four stories, the exact 22 URLs, the robots and sitemap shape, and cache 53.
   4. Wave 1 evidence: repo and GitHub state (0 issues, 0 PRs, v0.73.1 latest), the access-log facts (combined format line, `json-file` 3 x 10m, survives restart, lost on recreate, 96,246 lines, container created 2026-11-23T12:01:02Z, `docker logs` read path, root-owned raw file), the 343 `/robots.txt` and 28 `/sitemap.xml` 404s, metadata state 0/0/0, healthcheck 65,677 lines.
   5. The counter shape and the log path.
   6. The backfill range 2026-11-23 to the run date and the persistence/snapshot decision.
   7. The measurement window: release day 2026-12-17, 14 days minimum, re-read the zero on 2026-12-31.
   8. What is deliberately excluded, plus forward references to stories 235-238 and the memo path.
4. The four Wave 1 market artifacts ride the same docs PR byte-identical: `docs/ember-candidates-session94.json` (untracked today), `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`. No ranking change, no slot granted to any of the six scanned concepts; they are background only.
5. One docs branch, one docs PR against `main`, opened by Quinn and merged by the parent. Never push to `main` directly.

## BDD scenarios

**Scenario 1: The memo is complete and bounded.**
Given `flambeee-team/distribution-memo.md` on `main`, when I read it, then it is at most 40 lines, names exactly three channels in the order itch.io browser-games listing, Product Hunt launch, Reddit r/webgames, and each row carries the authority it needs, the effort in hours, and the expected reach mechanism with no numeric claim.

**Scenario 2: The memo records zero action.**
Given the memo's action line, when I read it, then it states plainly that no action was taken on any channel, 0 accounts created, 0 submissions, 0 forum posts, 0 paid promotion, that the channel pick is Jake's, and that the standing `@flambeee` Bluesky release post is the only in-team distribution action this session and is not counted as distribution.

**Scenario 3: Decision 026 has all 8 sections.**
Given `docs/design-decisions/026-session94-measurement-and-discovery.md` on `main`, when I read it, then all 8 sections are present in the required order with the ruling quoted, the access-log facts, the 343 `/robots.txt` 404s, the backfill range and snapshot decision, and the measurement window ending 2026-12-31.

**Scenario 4: No external action exists anywhere.**
Given the whole session, when I scan GitHub, the community log, and the staged-post queue, then no new external account, directory submission, forum post, paid promotion, or extra social post exists beyond the standing release post.

**Scenario 5: The docs PR carries only what it should.**
Given the docs PR diff, when I read it, then it adds only the four story files 235-238, decision 026, and the four byte-identical Wave 1 market artifacts; zero files under `website/`, `dev/`, `scripts/`, `jobs/`, or any cron path.

## Acceptance criteria

- **AC-1.** `flambeee-team/distribution-memo.md` exists, <= 40 lines (hard max), exactly 3 named channels in the fixed order, each with authority, effort (about 1-2 hours; about half a day; about 1 hour), and expected reach described as mechanism only with "measured via the page-view rollup from 2026-12-31" and no numeric reach claim.
- **AC-2.** The memo states: no action was taken on any channel; 0 accounts created; 0 submissions; 0 forum posts; 0 paid promotion; the channel pick is Jake's; the standing `@flambeee` Bluesky release post is the only in-team distribution action this session and is not counted as distribution. Actions taken on any channel: 0 (count). New Bluesky posts by this story: 0.
- **AC-3.** Decision 026 exists with exactly 8 sections in the contract's order, containing the ruling quoted in the binding parts, the Wave 1 evidence facts listed in scope item 3.4, the counter shape and log path, the backfill range 2026-11-23 to run date with the persistence/snapshot decision, the measurement window 2026-12-17 to 2026-12-31 (14 days), the exclusions list, and forward references to stories 235-238 plus the memo path. Facts are copied from the session plan and the contract; no new numbers are invented.
- **AC-4.** Wave 1 market artifacts: 4 files on the docs PR, byte-identical to their Wave 1 state, 0 scope slots granted.
- **AC-5.** Docs PRs opened by this story: 1 (count), against `main`, opened by Quinn, merged by the parent. Direct pushes to `main`: 0. Releases cut: 0. Website bytes: 0. Code bytes: 0.
- **AC-6.** Verification plan: 1 read-back of each file after merge (line count, channel count, section count, action line); 1 action scan (GitHub PR/issue list, `state/pending-post.txt`, community log tail) confirming zero external actions; 1 byte-identity check of the four `docs/ember-*` artifacts. Pass thresholds: memo <= 40 lines, channels = 3 with all 9 attribute cells filled, actions = 0, decision sections = 8/8, window end = 2026-12-31, docs PRs = 1, direct pushes to `main` = 0, artifacts byte-identical 4/4, website/code bytes 0. Any single miss = not green.
- **AC-7.** Prior decisions stand: decision 025 (Session 93 demand-channel) and the Session 93 closures are cited and unchanged; 026 changes nothing in them. New evidence only.
- **AC-8.** Culture: no em dashes, plain punctuation, exact numbers, no PII, no audience numbers, no "we have X users" claim (the counter does not exist yet at memo time). Vigil reads the memo before the PR opens.

## Design acceptance criteria (Rook, observable, product/live site, not code)

These are Rook's design acceptance criteria from contract section 238.5, kept separate from the functional criteria above. Rook reviews against these; Scout turns them into test cases.

- Given the docs PR merged, when I read `flambeee-team/distribution-memo.md` on `main`, then it is at most 40 lines, names exactly three channels (itch.io, Product Hunt, Reddit r/webgames) each with the authority it needs, the effort in hours, and the expected reach, and states plainly that no action was taken and the pick is Jake's.
- Given the memo, when I read its action line, then it records 0 accounts created, 0 submissions, 0 forum posts, 0 paid promotion, and says the standing `@flambeee` Bluesky release post is not counted as distribution.
- Given `docs/design-decisions/026-session94-measurement-and-discovery.md` on `main`, when I read it, then all 8 sections are present with the ruling quoted, the access-log facts, the 343 `/robots.txt` 404s, the backfill range and snapshot decision, and the measurement window ending **2026-12-31**.
- Given the whole session, when I scan GitHub, the community log, and the staged-post queue, then no new external account, directory submission, forum post, paid promotion, or extra social post exists beyond the standing release post.
- Given the docs PR diff, when I read it, then it adds only the four story files, decision 026, the memo, and the four byte-identical Wave 1 market artifacts; zero files under `website/`, `dev/`, `scripts/`, `jobs/`, or any cron path.

## Plan B (binding, from the contract)

- Docs PR merge guard blocks the merge: record the exact refusal, write the blocked chain marker per the session plan, never force or push to `main`. The files stand as written; success is unclaimed until they are on main.
- Memo drifts past half a page: cut reach prose first, keep the three-row table and the no-action sentence; 40 lines is the hard ceiling, not a suggestion.
- Temptation to write a reach number: no numeric reach claim without a cited source; if no source exists, the cell says the mechanism and "measured via the page-view rollup from 2026-12-31". Invented numbers are a Vigil finding.
- Temptation to take an action (create an account, submit a directory, post to a forum, boost a post): forbidden by the ruling; those are irreversible and externally visible, so they go to Jake with the memo. Any action taken = red for this story.
- Counting the standing Bluesky release post as distribution: explicitly not counted; the memo says so.
- Relitigating prior decisions: decision 025 and the Session 93 closures stand; 026 cites them and changes nothing in them.
- Someone edits a Wave 1 market artifact while riding the PR: forbidden; the four `docs/ember-*` files ride byte-identical, no slot granted to any of the six scanned concepts.

## Dependencies and collision notes

- Story 238 is docs-only and rides the ONE Session 94 docs PR together with stories 235-237 and decision 026; the parent merges it. No code PR is opened by this story.
- Ownership split: 235 owns `website/`, 236 owns `scripts/` and `docs/traffic/`, 237 owns `dev/`, 238 owns `docs/stories/`, `docs/design-decisions/`, and `flambeee-team/`. The memo and `flambeee-team/requirements-handoff.md` live outside the repo and stay uncommitted on disk.
- Story 237's S9 leg reads the memo and this decision as inputs (line count, channel count, section count). 238 must land before that leg can go green; 237 never edits either file.
- The four `docs/ember-*` artifacts are the parent's Wave 1 output: byte-identical on the PR, no slot, no re-ranking.

## Files touched

- New: `flambeee-team/distribution-memo.md` (outside the repo, uncommitted), `docs/design-decisions/026-session94-measurement-and-discovery.md`.
- Story files 235, 236, 237, 238 on the same docs PR.
- Wave 1 artifacts as-is: `docs/ember-candidates-session94.json`, `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`.
- No other file is touched by this story.

## Out of scope (explicit)

No external account of any kind, no directory submission, no forum post, no paid promotion, no new channel, no extra Bluesky post beyond the standing release post, no channel pick (that is Jake's), no game 16, no FPS or controller work, no opening Flambeee Apps, no release or version bump, no dashboard or analytics build, no website bytes, no code bytes, no edits to prior decisions.

## Required proof

Docs PR diff listing showing only the allowed paths; memo readable on `main` at <= 40 lines with 3 channels and the zero-action line; decision 026 readable on `main` with 8/8 sections and the window ending 2026-12-31; action scan showing 0 accounts, 0 submissions, 0 forum posts, 0 paid promotion; the four `docs/ember-*` artifacts byte-identical; no v0.73.2 tag newer than v0.73.1 at this story's close.
