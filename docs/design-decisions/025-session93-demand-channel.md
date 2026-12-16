# 025 - Session 93 demand-channel verification day (2026-12-16)

Date: 2026-12-16. Session: 93. Release: none cut (v0.73.1 stays latest). Base: main 5d60916 (Session 92 cleanup merge of #272; HEAD == origin/main). Status: accepted.
Stories: 232, 233, 234. Design contract: flambeee-team/design-handoff.md, Session 93 (Rook, binding, sections 232 through 234).
Supersedes: nothing rewritten. Decisions 023 (expert clamp-first order, pinned vectors) and 024 (cleanup dispositions, SKIP settlements) stand; this decision cites them and changes nothing in them. New evidence only.

## Context

Two months, 21 live products, zero inbound. That zero is implausible on its face: a quiet market and a dead measurement look identical from outside, and which one it is decides everything else. If the channel is healthy and zero is real, a 16th game builds into a void and the next call belongs to Jake, not to a session. If a mechanism is broken, the break is the actual work. One jakebot consult this morning picked the scope; the dev wave verifies the channel and writes the finding; this decision records the ruling, the evidence, the finding summary, and the written closure of the three carried items so the carry-over list ends empty. Nothing new is built today.

## The scope ruling (quoted in the parts that bind)

Consult: 2026-12-16 01:15 CST, session `local-e46d287e3e0b05700c1e91a0a5dc35f1ae1c6af1f4add72d480f501d20ccc`, 34 s, 2 messages. Question: pick Session 93 scope from A (build game 16 from today's scan or an original mechanic), B (maintenance/tooling/docs day with no release), C (start FPS web Phase 1 despite no controller), D (open Flambeee Apps despite the shut gate), or E (something else). Punctuation below is normalized to plain ASCII; meaning is unchanged.

> Ruling: E. Session 93 verifies the demand channel. It does not build game 16.

The implausible-zero paragraph, quoted:

> Two months, 21 live products, zero inbound. That is an implausible zero and I do not trust the instrument. A quiet market and a dead measurement look identical from outside. Which one it is decides everything else: if the channel is healthy and zero is real, game 16 is a build into a void and the next call is Jake's, not a session's. If a mechanism is broken, you have found the actual work.

Why not the others, quoted:

> - A: 1M views on a launch clip is a launch audience, not a market. 274 HN points is 274 clicks. A 16th game ships into a channel that produced zero for 60 days. It does not beat doing nothing.
> - B: the floor is clean. 0 open issues, 0 open PRs. Sweeping it is manufactured work.
> - C: ruled out. The gate is blocked on hardware. No controller in hand, no Phase 1.
> - D: gate is shut. No.

Done looks like, quoted:

> 1. Cold-browser live test of all 15 games and 6 apps on flambeee.com. Pass/fail per item, console errors, dead links.
> 2. Demand measurement confirmed: analytics live and counting, indexing clear. If no analytics exists, say that plainly, that is the finding.
> 3. One-page result: name the component that should have produced inbound and what clears the zero. Either "channel healthy, zero is real" or "fault at X, fix is Y."
> 4. Close the two SKIP proofs and the tie-break note so the carry-over list ends empty.

Forbid list, quoted:

> - No game 16. No shared-map sandbox, no season, no deduction ladder from the scan. The scan is background, not demand.
> - No FPS work, no controller work, no Phase 1.
> - No opening Flambeee Apps.
> - No release, no version bump.
> - No new dashboard or analytics build. Confirm what exists, report the absence if it is absent.
> - No refactors, no doc or tooling cleanup. B is banned.
> - No edits to the 15 games or 6 apps unless the live test finds an actual break, and then only the break.

Standing rules carried into this session from decision 024, restated: do not brute-force the two SKIP proofs (all-broke stays SKIP with printed bounds; tab-hidden stays SKIP with the Chromium 156 exclusion; honest SKIPs are settled, not holes to fill). Zero-bid tie-break stays a note, not a code change.

## Wave 1 evidence (2026-12-16, 01:10-01:16 CST)

Repo and GitHub: `git pull origin main` already up to date; HEAD == origin/main == `5d60916`. Open issues: 0. Open PRs: 0. Latest release v0.73.1, published 2026-12-14, tag at `0f0dc78`. Newest tags: v0.73.1, v0.73.0, v0.72.1.

Products live: 15 games in `website/games/` (2048, afterglow, cinder, echo-rounds, empty-hands, gavel, lightfare, minesweeper, saltline, simon, tint, trace, trivet, typewreck, wordfire) and 6 apps in `website/apps/` (index, timer, tally, dice, coin, convert). `website/sw.js` `CACHE_VERSION` 52, `PRECACHE_URLS` 28 entries. Hub hero "Fifteen games, one arcade. All free, all in your browser." What is New names v0.73.1.

Demand signal: 0 on the two measured inbound channels (GitHub issues and Bluesky mentions/DMs) for two months. Own play volume is unmeasured beyond per-browser localStorage counters. This is the zero under test today. Community log newest entry 2026-12-15 14:05 CST: GitHub nothing new, Bluesky standing set only, 2 DM conversations read with 0 unread, no reply warranted. `state/pending-post.txt` absent; nothing queued; no staging this session (no release).

Site and demand-channel facts probed 01:13-01:14 CST: `https://flambeee.com/` HTTP 200, 0.25 s, 60,409 bytes, serves v0.73.1, sw.js cache 52; `/games/gavel.html`, `/games/tint.html`, `/apps/`, `/manifest.webmanifest` all 200; Googlebot UA GET / = 200, 60,409 bytes, no meta robots noindex. No analytics or tracking exists anywhere in `website/` (repo grep for analytics/plausible/umami/gtag/googletagmanager/goatcounter/matomo/fathom/posthog/simpleanalytics/cloudflare/vercel markers returns only unrelated words). All external URLs in website sources: 9 total, all GitHub/Bluesky/own share links, zero tracker domains. No server-side counter, no beacon, no dashboard. Site traffic is unmeasurable today and that absence is the primary finding to write down. Indexability is partial: `robots.txt` HTTP 404 and `sitemap.xml` HTTP 404 (both return the 60,409-byte index body with a 404 status); no `<link rel="canonical">`, no og:/twitter: meta, no meta robots, no structured data; web search `site:flambeee.com` returns indexed results (10 of top 10 shown: apex hub, apps timer/tally/dice/coin, games trace on www, wordfire, tint, minesweeper, gavel), so search indexing is live, not blocked, but discovery metadata is missing.

Market scan (recorded, explicitly not a scope input): four `DEFAULT_QUERIES` searches ran 01:11-01:12 CST, then `scripts/ember_hot_ideas.py` ranked exactly three hot-idea records with the seen-source exclusion store (session 93, date 2026-12-16) and `scripts/ember_invert.py` inverted them with explicit distinct axes "social mode,session length,audience". Top three hot ideas: Small Magic (browser 3D wizard physics sandbox, about 1M launch views, Cleave clip about 2.5M views), Spaceships (reverse-Asteroids Canvas 2D, 274 Hacker News points), Passion Code SFW (daily hidden-truth deduction, top of the December 15 drop). Three inverted concepts: sandbox Together (social mode), The 100-Hour Spaceships (session length), deduction for Hardcore (audience). None of the six gets a slot today. Artifacts: `docs/ember-candidates-session93.json`, `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json` (three new sources recorded); committed as-is on the docs PR.

## Finding summary

Full text: `flambeee-team/demand-channel-finding.md` (one page, written by the dev wave under Story 233; this decision records the verdict line). Inbound channels: GitHub issues/PRs/comments (measured, 0), Bluesky mentions/DMs (measured, 0), site traffic analytics (unmeasurable, none exists), search indexing (live, partial metadata: Googlebot 200, robots 404, sitemap 404, no canonical/OG/meta robots, point-in-time site: results observed). Verdict: the measured channels read a verified zero, and the one channel that could clear or confirm the zero (site traffic) has no instrument at all, so what clears the zero is instrumentation and distribution work decided by Jake, not built today. Explicitly not built: no dashboard, no analytics, no website change, per the ruling.

## Carried-item closure (the list ends empty)

1. GAVEL all-broke unsold live proof: CLOSED as honest SKIP with printed bounds (no hit in 1..200000 pass-only nor 1..20000 copycat-trap; lowest banks observed Cora 322, Bram -38, Mim -61). Terminal. No further search.
2. TRIVET tab-hidden live proof: CLOSED as honest SKIP with the written Chromium 156 exclusion (headless frozen lifecycle and background tab both leave document.hidden false, so the freeze path cannot be driven). Terminal.
3. GAVEL zero-bid tie-break note: CLOSED as a note, no code change (the tie letting a zero bid win is discoverable only by playing; recorded, not fixed).
4. Carry-over list: 3 of 3 closed, 0 open, 0 carried into Session 94. EMPTY.

## Deliberately excluded

No game 16 in any form (no shared-map sandbox, no season, no deduction ladder). No FPS work, no controller work, no Phase 1. No opening Flambeee Apps. No release, no version bump. No dashboard or analytics build. No refactors, no doc or tooling cleanup. No game or app edits except an actual break found by the live test, and then only the break. No re-running the two SKIP proofs. No zero-bid tie-break code change. No market-scan concept gets a slot.

## Forward references

Stories 232 (Kai, cold-browser live channel test, `dev/live-channel-proof.py`), 233 (Riven, audit plus finding at `flambeee-team/demand-channel-finding.md`), 234 (Quinn, this decision plus the four Wave 1 market artifacts, rides the Session 93 docs PR). Finding: `flambeee-team/demand-channel-finding.md`. Session plan: `flambeee-team/session-plan.md`, Session 93. Contract: `flambeee-team/design-handoff.md`, Session 93.

Citations: `flambeee-team/session-plan.md` (Session 93, scope decision, Wave 1 evidence, stories needed) and `flambeee-team/design-handoff.md` (Session 93, Rook, binding, sections 232 through 234).
