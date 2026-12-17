# 026 - Session 94 measurement and discovery release (2026-12-17)

## 1. Header

Date: 2026-12-17. Session: 94. Release target: v0.73.2 (tag cut in the 02:55 release wave, not by the planning half). Base: main `c755e24` (Session 93 docs merge of #368; HEAD == origin/main). Status: accepted.
Stories: 235, 236, 237, 238. Design contract: `flambeee-team/design-handoff.md`, Session 94 (Rook, binding, sections 235 through 238). Session plan: `flambeee-team/session-plan.md`, Session 94.
Supersedes: nothing rewritten. Decision 025 (Session 93 demand-channel) and the Session 93 carried-item closures stand; this decision cites them and changes nothing in them. New evidence only.

## 2. The scope ruling (jakebot ruling A, quoted in the parts that bind)

Consult: 2026-12-17 01:14 CST, 1m 17s, 9 messages, session `local-442dce07dd53378790640a59283380e9a82cce71dc4e851c6b1fb105e39f4713`. Question: pick the Session 94 scope from A (build the demand fix: page-view counter plus robots.txt, sitemap.xml, canonical, og:/twitter: meta, structured data on the hub and 21 leaf pages, bump the service worker cache, cut a release), B (game 16), C (discovery metadata only), D (maintenance/docs day), or E (something else), with the Session 93 finding, standing CEO directives 6 and 7, and the FPS/Apps gate facts attached. Punctuation below is plain ASCII, meaning unchanged. There is no `docs/cadence-policy.md` and no `scripts/cadence_mode.py` in this tree, so the ruling is the scope authority on its own.

> Ruling: A. Ship measurement and discovery in one release, v0.73.2.

The "zero is unread" paragraph, quoted:

> Why: the zero is unread until the instrument exists. Two months of 0 issues, 0 PRs, 0 Bluesky mentions is not a demand signal when the site has no analytics and robots.txt and sitemap.xml both return 404. You cannot tell "nobody wants it" from "nobody found it." Game 16 (B) adds supply to a funnel with no read on arrival, and directive 6 means it needs a real original mechanic, not a spare afternoon. C fixes crawlers but leaves the next session with the same zero and no way to read it. D ships nothing. A is the one option that changes what the next read means.

Instrumentation shape, quoted:

> read the nginx access log. No client-side beacon, no JS, no cookie, no third-party account, no new endpoint, no new container, no new port. A host-side script parses the existing access log (volume-mounted if the container's log dir does not persist across restarts) into daily per-path 2xx GET counts. First-party, cookieless, no fingerprinting, no PII beyond what nginx already writes, no consent banner. Label it a page-view count, not visitors. One check first, before building: does the container persist access logs across rebuild? If not, the mount is part of the session. If that turns into a rabbit hole, ship metadata plus release and name the log rollup as the one open item. Jake has not ruled on an analytics shape; this is inferred from the self-hosting and no-vendor positions, and from the fact that the data already exists in the log.

Forbid list, quoted:

> - No game 16 (directive 6 gate: original mechanic required, none stated as ready).
> - No FPS work or controller-dependent features (directive 7 gate, no controller in hand).
> - No Flambeee Apps work (second-division gate shut pending the one-pager).
> - No third-party analytics, tags, or accounts. No client beacon, cookies, fingerprinting, or cross-site tracking. No consent banner.
> - No new containers, services, ports, or public endpoints. No backend.
> - No new external accounts, directory submissions, forum posts, or paid promotion. No new channels.
> - No edits outside robots.txt, sitemap.xml, canonical/OG/Twitter/JSON-LD meta in the hub and 21 leaves, the counter rollup and its config, and the service worker cache version.
> - No redesign, no copy rewrites, no new pages, no changes to the 15 games or 6 apps.
> - No release if any of the 21 pages regresses.
> - No touching other profiles or teams.

Done list, quoted:

> 1. v0.73.2 tagged and deployed to the nginx container on ai-services.
> 2. Cold-browser live test on all 21 pages: zero console, page, or failed-request errors; each page has canonical, og:title/description/url/type, twitter:card; JSON-LD parses.
> 3. curl on https://flambeee.com/robots.txt and /sitemap.xml returns 200; sitemap lists all 22 URLs and none of them 404.
> 4. Counter live test: one cold visit to a leaf page increments that path by exactly 1; the matching nginx log line exists; no new cookie in devtools. Counts are documented as 2xx GETs with the bot handling stated.
> 5. Service worker cache version bumped; a returning-profile load picks up the new meta, no stale pages.
> 6. Release notes record the counter shape, log path, the measurement window before re-reading the zero (pick one date, I'd say 14 days minimum), and the distribution memo.
> 7. Distribution memo, half a page max: three named candidate channels, what account or authority each needs, effort, expected reach. No action taken on any of them.

Distribution authority, quoted:

> within the team's authority this session is the standing @flambeee Bluesky release post only, if that is the standing cadence. Directory submissions, forum posts, new accounts, and paid promotion are not: they create external identities and are irreversible and externally visible, so they go to Jake with the memo. Do not count another Bluesky post as distribution either; two months of standing posts produced 0 mentions. The memo is the deliverable; the channel pick is Jake's. Still open after this session: pick from the memo, and re-read the zero on the stated date.

Measurement window, quoted from the ruling: release day 2026-12-17, 14 days minimum, re-read the zero on 2026-12-31.

## 3. Scope

Four stories, one release: **235** discovery metadata across the hub and 21 leaf pages (Riven, Kai peer-verifies), **236** first-party access-log page-view rollup (Kai, Riven peer-verifies), **237** discovery proof harness and cache pins (Kai, Riven peer-verifies), **238** distribution memo and decision record (Quinn, docs-only, rides the docs PR).

Discovery metadata: new `website/robots.txt` (66 bytes, 4 lines, allows crawling, points at `https://flambeee.com/sitemap.xml`), new `website/sitemap.xml` (24 lines, exactly 22 `<url><loc>` entries in this order: hub, 15 games, 6 app pages including `/apps/index.html`; every loc a real HTTP 200, no trailing slashes, `/apps/index.html` canonicalizes to itself and never to `/apps/`). Every one of the 22 HTML pages gets, inside `<head>` before `</head>`, exactly 7 elements in this order: canonical link to its own `https://flambeee.com/...` URL, `og:title`, `og:description`, `og:url`, `og:type` = `website`, `twitter:card` = `summary`, and one valid JSON-LD block (`WebSite` on the hub, `VideoGame` on the 15 games, `WebApplication` on the 6 apps, keys `@context`, `@type`, `name`, `url`, `description`). `og:image` omitted on all 22 pages; existing assets only, no new images. `website/sw.js` `CACHE_VERSION` 52 to 53 on exactly one line; `PRECACHE_URLS` stays 28 entries and does not gain robots.txt or sitemap.xml. Head-only changes: zero visual, layout, copy, or gameplay change; existing overflow and touch harnesses stay green.

The exact 22 URLs:

```
https://flambeee.com/
https://flambeee.com/games/wordfire.html
https://flambeee.com/games/minesweeper.html
https://flambeee.com/games/simon.html
https://flambeee.com/games/2048.html
https://flambeee.com/games/cinder.html
https://flambeee.com/games/afterglow.html
https://flambeee.com/games/echo-rounds.html
https://flambeee.com/games/typewreck.html
https://flambeee.com/games/saltline.html
https://flambeee.com/games/empty-hands.html
https://flambeee.com/games/lightfare.html
https://flambeee.com/games/trace.html
https://flambeee.com/games/tint.html
https://flambeee.com/games/trivet.html
https://flambeee.com/games/gavel.html
https://flambeee.com/apps/index.html
https://flambeee.com/apps/timer.html
https://flambeee.com/apps/tally.html
https://flambeee.com/apps/dice.html
https://flambeee.com/apps/coin.html
https://flambeee.com/apps/convert.html
```

Rollup: a host-side script reads the existing `flambeee-web` access log on ai-services and emits daily per-path 2xx GET counts to `docs/traffic/page-views.csv` and `docs/traffic/page-views.json`, excluding the 127.0.0.1 healthcheck, stating bot handling, labelled a page-view count and never visitors. Harness: new `dev/discovery-proof.py` with static, live, recount, and red-anchor legs, mechanical cache pins 52 to 53 across the roster harnesses, red anchor at `c755e24`. Docs: the distribution memo and this decision. Cache: **53**, one line, precache 28 unchanged.

## 4. Wave 1 evidence (2026-12-17, 01:10-01:20 CST)

Repo and GitHub: `git pull origin main` already up to date; HEAD == origin/main == `c755e24` (`Merge pull request #368 from jakepi-bot/session93-quinn-stories`). Open issues: 0. Open PRs: 0. Latest release: v0.73.1, published 2026-12-14T09:12:46Z, tag at `0f0dc78`. Newest tags: v0.73.1, v0.73.0, v0.72.1. Products live: 15 games and 6 app pages. `website/sw.js` `CACHE_VERSION` 52, `PRECACHE_URLS` 28 entries. Untracked leftovers from Sessions 90-93 left in place (`dev/live-channel-proof.py`, `dev/proof-logs/*`, `__pycache__/`).

Access-log facts (probed read-only by Rook, 01:30-01:45 CST, and by the parent at 01:16-01:20 CST): `nginx.conf` sets `access_log /dev/stdout;`. Line format is combined format, one line per request, offset `+0000`: `127.0.0.1 - - [17/Dec/2026:07:27:35 +0000] "GET /index.html HTTP/1.1" 200 60409 "-" "Wget"`. Docker compose logging driver `json-file` with `max-size: 10m`, `max-file: 3` (30 MB cap, rotated). Access logs persist across container restart (same container) and go back to the container's creation; they are lost on container recreate because the json-file lives under `/var/lib/docker/containers/<id>/`. Container `afb37398cdc3...`, created 2026-11-23T12:01:02Z, never recreated since. Total log lines at probe: 96,246. Read path: `docker logs flambeee-web` runs as `jake` on ai-services and prints decoded nginx lines; the raw json-file is root-owned, `ls` returns Permission denied for `jake`, so the read path is `docker logs`, not the file.

Outside requests already logged: `/robots.txt` requested 343 times, all 404; `/sitemap.xml` requested 28 times, all 404. Top 404 paths also include `/wp-admin/install.php?step=1` 189, `/favicon.ico` 161, `/.git/config` 92, `/.env` 90. The metadata gap is not hypothetical; the world is asking.

Current metadata state in `website/`: 0 canonical, 0 `og:`, 0 `twitter:` tags across `website/index.html`, the 15 game pages, and the 6 app pages (grep). No `website/robots.txt`, no `website/sitemap.xml` in the tree. Titles exist on all 22 pages; the hub and 6 apps carry a meta description, the 15 game pages mostly do not.

Healthcheck noise: `wget` on `http://127.0.0.1/index.html` every 30 s = 2,880 lines/day, 65,677 Wget pageview lines in the current log at 01:20 CST, all `127.0.0.1`, all excluded from the rollup and reported separately.

Market scan (recorded, explicitly not a scope input): four `DEFAULT_QUERIES` searches plus `scripts/ember_hot_ideas.py` and `scripts/ember_invert.py` produced three hot ideas (Tiny Knight Arena, Devran, Draw Me a River) and three inverted concepts (survivors in Reverse, Lonely spinning, The 100-Hour creature) on axes `mechanic,social mode,session length`. None of the six gets a slot. Artifacts: `docs/ember-candidates-session94.json`, `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`, riding the docs PR byte-identical.

## 5. Counter shape and log path

Shape: daily per-path 2xx GET counts read from the existing nginx access log. First-party, cookieless, no fingerprinting, no PII beyond what nginx already writes, no consent banner, no client beacon, no JS, no cookie, no third-party account, no new endpoint, no new container, no new port, no backend. The headline figure is labelled **page views (2xx GET page requests), not visitors**.

Log path: `access_log /dev/stdout;` in `/opt/flambeee-web/nginx.conf`, carried by the docker `json-file` driver (3 x 10 MB), read with `docker logs flambeee-web` on ai-services as `jake`. The script is `scripts/flambeee-traffic-rollup.py` with defaults `--source docker`, `--out-csv docs/traffic/page-views.csv`, `--out-json docs/traffic/page-views.json`. Healthcheck lines (`remote_addr` 127.0.0.1, Wget, 2,880/day) are dropped by address and reported, never counted. Bot handling is stated: every other qualifying line counts toward `page_views`, documented `BOT_TOKENS` lines are additionally counted as bot and subtracted to give `page_views_non_bot`, and both columns are always emitted. Exit codes 0 outputs written, 1 FAIL (unparseable lines > 0, too few dates, unreadable source), 2 RED (self-check fixture wrong), 3 SKIP (no docker socket and no snapshot; report it, never fabricate counts).

## 6. Backfill range and persistence/snapshot decision

Backfill range: **2026-11-23** (container created 2026-11-23T12:01:02Z, first log line that day) through the run date, UTC, inclusive. At a 2026-12-17 run that is 24 complete dates (2026-11-23..2026-12-16) plus today's partial date; `MIN_BACKFILL_DATES` 24, `distinct_dates >= 24` or the run exits 1.

Persistence/snapshot decision (binding): no volume mount and no compose or container change this session. Read via `docker logs flambeee-web` (no sudo, no restart; the deploy path is rsync-only with no restart, so no recreate is required by this release). The `json-file` log survives container restart and is **lost on container recreate**, therefore **snapshot before any container or compose change is mandatory**: `ssh jake@ai-services 'docker logs flambeee-web' > /home/jake/flambeee-traffic/snapshots/flambeee-web-access-<UTC-date>.log`, kept on ai-services only and never committed, because log lines carry client addresses and culture forbids PII in the repo. A future session that wants a mount must snapshot first, backfill from the snapshot, and document the exact cutover. Reference values from the Wave 1 probe are sanity only, not equality gates: 265 page-path 2xx GETs on 2026-11-23, 1,423 on 2026-11-28, 510 on 2026-12-16, healthcheck excluded; the equality gate is Scout's independent recount.

## 7. Measurement window

Release day **2026-12-17**, **14 days minimum**, **re-read the zero on 2026-12-31**. Window: 2026-12-17 to 2026-12-31 = 14 days. Nothing about the zero is interpreted before that date; the counter exists to give the 2026-12-31 read a meaning it could not have before. Still open after this session: Jake picks a distribution channel from the memo, and the zero is re-read on 2026-12-31.

## 8. Deliberately excluded, and forward references

Deliberately excluded: no game 16 in any form; no FPS or controller-dependent work; no Flambeee Apps work; no third-party analytics, tags, or accounts; no client beacon, no cookie, no fingerprinting, no cross-site tracking, no consent banner; no new container, service, port, or public endpoint, no backend; no dashboard; no directory submission, no forum post, no new external account, no paid promotion, no new channel; no distribution action of any kind (0 accounts created, 0 submissions, 0 forum posts, 0 paid promotion); no redesign, no copy rewrite, no new page, no change to the 15 games or 6 apps; no edits outside robots.txt, sitemap.xml, the canonical/OG/Twitter/JSON-LD meta in the hub and 21 leaves, the counter rollup and its config, and the service worker cache version; no release if any of the 21 pages regresses; no touching other profiles or teams. The standing `@flambeee` Bluesky release post is the only in-team distribution action this session and is not counted as distribution.

Forward references: Story 235 (Riven, `docs/stories/235-discovery-metadata-hub-and-leaf-pages-session94.md`), Story 236 (Kai, `docs/stories/236-access-log-page-view-rollup-session94.md`), Story 237 (Kai, `docs/stories/237-discovery-proof-harness-and-cache-pins-session94.md`), Story 238 (Quinn, `docs/stories/238-distribution-memo-and-decision-record-session94.md`). Distribution memo: `flambeee-team/distribution-memo.md` (three named channels, no action taken, channel pick is Jake's). Requirements handoff: `flambeee-team/requirements-handoff.md`. Session plan: `flambeee-team/session-plan.md`, Session 94. Contract: `flambeee-team/design-handoff.md`, Session 94, sections 235 through 238.

Citations: `flambeee-team/session-plan.md` (Session 94, jakebot ruling A, Wave 1 evidence, scope decision, stories needed) and `flambeee-team/design-handoff.md` (Session 94, Rook, binding, sections 235 through 238).
