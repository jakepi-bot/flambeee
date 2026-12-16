# Story 233: Demand-measurement and indexability audit plus one-page finding (Session 93, P0b ops/audit)

**Status:** Ready for the dev wave (Session 93, 2026-12-16).
**Author:** Quinn (Business Analyst), from Rook's binding demand-channel contract.
**Priority:** P0b, ops/audit (zero website bytes).
**Assigned to:** Riven (read-only audit and the finding file). **Kai** peer-verifies.
**Base commit:** `5d60916` (Session 92 cleanup merge of #272; HEAD == origin/main).
**Design contract:** `flambeee-team/design-handoff.md`, Session 93, Story 233 sections 233.1 through 233.6 (Rook, binding; the contract wins on reasons, commands, counts, and thresholds).
**Session plan:** `flambeee-team/session-plan.md`, Session 93 (2026-12-16), demand-channel verification day.
**Latest release:** v0.73.1 stays latest. No release is cut by this story.

## Summary

A non-technical reader can think of this story as checking the instruments before trusting the reading. The team has seen zero inbound interest for two months across 21 live products, which is strange enough that the measurement itself has to be verified: does any analytics exist and count visits, can search engines find and list the site, and what did each channel that should produce inbound actually record. Riven answers three audit questions read-only, writes the answers down with the exact command output behind each claim, and produces a one-page finding that names what would clear the zero. No dashboard is built, no analytics is added, no website file changes.

## Scope

1. Read-only audit. No file under `website/`, `dev/`, `scripts/`, or config is edited by this story. Inputs are exact read commands and URLs; outputs are recorded observations plus the one-page finding file.
2. Three audit questions, each with exact procedure and expected Wave 1 verified value:
   - Q1 Analytics: does any measurement exist and is it counting. Commands: repo grep over website/ for analytics/plausible/umami/gtag/googletagmanager/goatcounter/matomo/fathom/posthog/simpleanalytics markers; live fetch of `/` plus spot game/app pages with the same marker scan; list all external URLs in website sources. Expected finding: zero analytics or tracking scripts in repo and live; 9 external URLs total, all GitHub/Bluesky/own share links, zero tracker domains; no server-side counter, no beacon, no dashboard. Consequence: site traffic is unmeasurable today and the absence itself is the primary finding.
   - Q2 Indexing: is discovery clear. Commands: GET `https://flambeee.com/robots.txt`, GET `https://flambeee.com/sitemap.xml`, GET `https://flambeee.com/` with a Googlebot user agent, read `website/index.html` plus one game and one app page for canonical, og:, twitter:, meta robots, and structured data. Expected finding: robots.txt HTTP 404, sitemap.xml HTTP 404 (both return the 60,409-byte index body with a 404 status); no canonical link, no og:/twitter: meta, no meta robots, no structured data; Googlebot UA GET / = 200 with no noindex; point-in-time search evidence `site:flambeee.com` returns indexed apex hub, games, and apps (plus www for trace), so search indexing is live but discovery metadata is missing.
   - Q3 Inbound channels: what should have produced inbound and what did. Inputs: community log newest entry (2026-12-15 14:05 CST: GitHub nothing new, 0 issues, 0 open PRs, Bluesky standing set only, 2 DM conversations read with 0 unread), `gh` issue/PR listings (0 and 0), Wave 1 demand signal (0 on the two measured inbound channels, GitHub issues and Bluesky mentions/DMs, for two months; own play volume unmeasured beyond per-browser localStorage counters). Expected finding: the measured channels read 0 and 0 (verified, not assumed); the unmeasured channel (site traffic) cannot clear or confirm the zero.
3. Per-page state model: each claim starts UNVERIFIED and becomes VERIFIED only when the exact command output is pasted or cited in the finding with status code, byte count, or grep result; anything not reproduced stays UNVERIFIED and is labeled as such. A 404 on robots/sitemap is a recorded finding, never a fix today.
4. Deliverable: `flambeee-team/demand-channel-finding.md` (new file, one page). Required contents, in order: (1) the question (two months, 21 live products, zero inbound: broken mechanism or quiet market); (2) the inbound-channel table: GitHub issues/PRs/comments (measured, 0), Bluesky mentions/DMs (measured, 0), site traffic analytics (unmeasurable, none exists), search indexing (live, partial metadata); (3) the indexing state (Googlebot 200, robots 404, sitemap 404, no canonical/OG/meta robots, point-in-time site: results observed); (4) the verdict naming what would clear the zero (instrumentation and distribution work, a Jake decision, not built today); (5) what was explicitly not built (no dashboard, no analytics, no website change) and why (the ruling forbids it).

## BDD scenarios

**Scenario 1: Analytics absence recorded with evidence.**
Given the repo and live copies, when the analytics marker scan and external-URL list are read, then zero analytics or tracking scripts and exactly 9 external URLs (all GitHub/Bluesky/own share links, zero tracker domains) are recorded with the commands cited.

**Scenario 2: Indexing state recorded with evidence.**
Given the live host, when robots.txt, sitemap.xml, the Googlebot-UA hub fetch, and the metadata scan are read, then 404 and 404 with 60,409-byte bodies, Googlebot 200 with no noindex, and zero canonical/OG/twitter/meta-robots tags are recorded.

**Scenario 3: Inbound channels classified.**
Given the community log and GitHub listings, when the inbound channels are read, then GitHub 0 and Bluesky 0 are recorded as verified measured zeros and site traffic is recorded as unmeasurable with the absence named.

**Scenario 4: One-page finding answers both questions.**
Given the finding file, when `flambeee-team/demand-channel-finding.md` is read, then it is one page, answers both questions (which component should have produced inbound, what clears the zero), names instrumentation and distribution as a Jake decision not built today, and claims no analytics exists nowhere.

**Scenario 5: Zero website bytes.**
Given the whole session, when the website, dev, scripts, and config trees are diffed, then zero website bytes changed under this story and no dashboard, analytics build, or metadata edit exists.

## Acceptance criteria

- **AC-1.** 3 audit questions answered with cited outputs (analytics absent, indexing partial-but-live, inbound measured-zero plus unmeasured). Threshold: 3/3.
- **AC-2.** 4 channels classified: 2 measured at 0 (GitHub 0 items, Bluesky 0 items, both counts in items, verified via community log and GitHub listings), 1 unmeasured (site traffic; analytics scripts 0, beacons 0, dashboards 0), 1 live-partial (search indexing).
- **AC-3.** Indexing pins exact: robots.txt 404 (bytes 60,409), sitemap.xml 404 (bytes 60,409), Googlebot hub fetch 200, canonical tags 0, OG/twitter tags 0, meta robots tags 0, external URLs 9 with tracker domains 0, GitHub open issues 0, GitHub open PRs 0.
- **AC-4.** Indexing probes: 5 URLs/reads (hub with Googlebot UA 200, robots.txt 404, sitemap.xml 404, canonical/OG/meta scan 0 hits, point-in-time site: results 10 of top 10 shown naming apex hub, timer/tally/dice/coin apps, trace on www, wordfire, tint, minesweeper, gavel).
- **AC-5.** Finding length 1 page (guide: under 60 lines; anything longer gets cut, not waived). File: `flambeee-team/demand-channel-finding.md`, new, on no PR from this story (it is written by the dev wave; this story only specifies it).
- **AC-6.** Zero website bytes: diff of `website/`, `dev/`, `scripts/`, config under this story is empty. No dashboard, no analytics build, no website change, no metadata edit.

## Plan B (binding, from the contract)

- If the live host is unreachable during the audit: record the exact failing leg (DNS/TLS/HTTP with text) and mark affected claims UNVERIFIED; the finding says the probe failed plainly. Do not extrapolate from repo state to live state.
- If a tracker or analytics snippet is found (contradicting Wave 1): stop and record it exactly (file, line, snippet, live URL); the Q1 finding flips to MEASURED with the counting question reopened. No removal or edit follows today; removal is a Jake call.
- If robots.txt or sitemap.xml starts returning 200 (host or deploy changed under the audit): record the new status, body bytes, and content; the finding reports what is served, not what Wave 1 saw. No website edit follows from this story either way.
- Search-index evidence is point-in-time. The `site:flambeee.com` results observed at 01:14 CST are recorded as observed, never extrapolated to a full index count or a ranking claim.
- Scope creep into fixes is forbidden. Missing robots/sitemap/canonical/OG metadata and missing analytics are findings for Jake's next call, not fixes today. The ruling forbids a new dashboard/analytics build and forbids website edits outside an actual break. Any edit beyond the finding file is a red.
- If Story 232 results are unavailable when the finding is written: the finding cites only its own inspected facts and notes the live-test status as pending with owner Kai; it never borrows unrun results.

## Dependencies

None within the session. Story 233 and Story 232 are independent and run in parallel in the dev wave. Story 233's finding may cite Story 232's live-test results if available; if not, it states its own inspected facts independently.

## Files touched

- New: `flambeee-team/demand-channel-finding.md` (one page; the pins live in the repo tree and live host named in the contract, the observed values are stated in the finding).
- No edits to `website/`, `dev/`, `scripts/`, or config by this story. This story opens no PR and merges nothing.

## Out of scope (explicit)

No game 16. No shared-map sandbox, no season, no deduction ladder from the scan (the scan is background, not demand). No FPS work, no controller work, no Phase 1. No opening Flambeee Apps. No release, no version bump. No new dashboard or analytics build: confirm what exists, report the absence if it is absent. No refactors, no doc or tooling cleanup. No website changes, no metadata additions, no tracker removals. Fixes are findings for Jake's next call, not work today.

## Required proof

The finding on disk at one page with every claim carrying its command or listing: 3 audit questions answered, 4 channels classified (2 measured at 0, 1 unmeasured, 1 live-partial), 9 external URLs listed with 0 trackers. Kai peer-verifies. Anything less is not green.
