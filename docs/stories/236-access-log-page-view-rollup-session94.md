# Story 236: First-party access-log page-view rollup (Session 94, P0b tooling/ops)

**Status:** Ready for the dev wave (Session 94, 2026-12-17).
**Author:** Quinn (Business Analyst), from Rook's binding measurement-and-discovery contract.
**Priority:** P0b, tooling/ops (zero served bytes; no change any visitor can see).
**Assigned to:** Kai (script + config). **Riven** peer-verifies the same states read-only.
**Base commit:** `c755e24` (Session 93 docs merge of #368; HEAD == origin/main).
**Release target:** v0.73.2, cut in the 02:55 release wave; this story cuts no release.
**Design contract:** `flambeee-team/design-handoff.md`, Session 94, Story 236 sections 236.1 through 236.6 (Rook, binding; the contract wins on reasons, commands, counts, and thresholds).
**Session plan:** `flambeee-team/session-plan.md`, Session 94 (2026-12-17), measurement and discovery release.
**Latest release:** v0.73.1 stays latest until the release wave.

## Summary

A non-technical reader can think of this story as reading the log file the web server has been keeping all along. The nginx container on ai-services already writes one line per request to stdout (`access_log /dev/stdout;`), docker stores it as `json-file` with a 3 x 10 MB cap, and `docker logs flambeee-web` prints it as plain text as `jake`. The log goes back to 23 Nov 2026 and holds real traffic nobody has read: 96,218+ lines at the parent's probe (96,246 at Rook's), including 343 outside requests for `/robots.txt` and 28 for `/sitemap.xml`, all 404. This story adds one host-side script that parses that existing log into daily per-path 2xx GET counts and writes two files under `docs/traffic/`. It reads nothing from the browser, sets no cookie, adds no JS, opens no account, and creates no container, port, or endpoint. The number it produces is a **page-view count, never visitors**, and the healthcheck noise (2,880 lines a day from the container's own `wget` on 127.0.0.1) is excluded by address, not by luck.

## Scope

1. New file `scripts/flambeee-traffic-rollup.py`. Every tuning constant lives in the single `CONSTANTS` block at the top of that file, nowhere else. Nothing may be duplicated into the harness; Story 237's recount leg re-derives counts independently.

2. Exact CLI (all five must work as written):

```
python3 scripts/flambeee-traffic-rollup.py
python3 scripts/flambeee-traffic-rollup.py --source file --log /home/jake/flambeee-traffic/snapshots/flambeee-web-access-2026-12-17.log
python3 scripts/flambeee-traffic-rollup.py --out-csv /tmp/pv.csv --out-json /tmp/pv.json
python3 scripts/flambeee-traffic-rollup.py --stdout
python3 scripts/flambeee-traffic-rollup.py --self-check
```

   Defaults: `--source docker`, `--out-csv docs/traffic/page-views.csv`, `--out-json docs/traffic/page-views.json`. `--source docker` runs `docker logs flambeee-web` on ai-services as `jake` (verified working today). The raw json-file at `/var/lib/docker/containers/<id>/<id>-json.log` is root-owned and unreadable as `jake`, so **the read path is `docker logs`, not the file**. Exit codes: **0** outputs written; **1** FAIL (source unreadable, zero lines parsed, fewer than `MIN_BACKFILL_DATES` distinct dates, or unparseable lines > 0 — drift is never silent); **2** RED (`--self-check` fixture produced the wrong counts); **3** SKIP (docker socket unavailable and no `--log` given, i.e. run off ai-services without a snapshot — report it, never fabricate counts).

3. Processing steps, exact order:

   1. Read the source fully into memory (96,246 lines at probe, well under the 30 MB cap; a 10-minute read is fine).
   2. Per line, extract `remote_addr`, the bracketed timestamp (day/month/year:hh:mm:ss offset), the quoted request (`METHOD TARGET HTTP/1.1`), the status code, and the user-agent (last quoted field). The observed line format: `127.0.0.1 - - [17/Dec/2026:07:27:35 +0000] "GET /index.html HTTP/1.1" 200 60409 "-" "Wget"`.
   3. Drop any line where `remote_addr == 127.0.0.1` (the container-local healthcheck). Count the drops and report them; they never appear in any output.
   4. Compute `utc_date` from the bracketed timestamp by applying its own numeric offset (all current lines are `+0000`). Never the host clock, never local time.
   5. Strip the query string from `TARGET`; map `/index.html` to `/`; keep every other path byte-exact (no case folding, no trailing-slash merge, no decoding). Classify `is_page_path` = path == `/` or path ends with `.html`.
   6. Classify `is_bot` = the lowercased user-agent contains any `BOT_TOKENS` entry.
   7. Aggregate per (`utc_date`, path) and per `utc_date` for the all-path total; also aggregate bot/non-bot splits.
   8. Emit `docs/traffic/page-views.csv` and `docs/traffic/page-views.json`, sorted as specified below.
   9. Print a summary line: source, line total, healthcheck drops, unparseable lines, date range, row count, output paths. Exit 0.

4. Definitions (units in brackets):

   - `page_views(date, path)` = count of lines with `remote_addr != 127.0.0.1`, `method == GET`, `200 <= status <= 299`, `is_page_path`, and `utc_date == date` [page views per UTC day per path, integer >= 0].
   - `all_get_2xx(date)` = the same without the page-path test [requests per UTC day].
   - `page_views_bot` = the `page_views` subset whose lowercased UA contains a `BOT_TOKENS` entry; `page_views_non_bot = page_views - page_views_bot` [page views/day].
   - `healthcheck_excluded` = count of lines with `remote_addr == 127.0.0.1` [lines]; expected rate `86400 s / 30 s = 2,880 lines/day` (observed 65,677 Wget pageview lines in the current log at 01:20 CST). Reported in the run summary, **0 in every output row**.
   - `unparseable` = lines that do not match the combined format [lines]; must be 0 or the run exits 1.
   - `distinct_dates >= 24` (`MIN_BACKFILL_DATES`) for a 2026-12-17 run [dates].
   - Non-page paths (`/favicon.ico`, `/manifest.webmanifest`, `/assets/*`, `/games/*.js`, `/robots.txt`, `/sitemap.xml`, unknown 404 paths) are excluded from `page_views` and included only in the all-path total.

5. Backfill range: **2026-11-23** (container created `2026-11-23T12:01:02Z`, first log line that day) through the run date, UTC, inclusive. At a 2026-12-17 run that is 24 complete dates (2026-11-23..2026-12-16) plus today's partial date.

6. Outputs (new directory `docs/traffic/`; regenerated by the script, never hand-edited, committed with the dev PR as the backfill evidence). Nothing else is written; **no log line, IP address, or user-agent string is ever written to disk by the script.**

   CSV format (exact): UTF-8, LF line endings, trailing newline, header `date,path,page_views,page_views_non_bot`, rows sorted by (`date`, `path`) in plain ASCII byte order (which puts the `*` all-path row first, then `/`, then apps, then games), one row per pair with `page_views >= 1`, `path` = `*` for the all-path total, otherwise the canonical page path, dates as `YYYY-MM-DD`.

   JSON format (exact): one object with keys in this order: `generated_utc`, `source`, `label`, `healthcheck_rule`, `bot_tokens_version`, `backfill_from`, `backfill_to`, `distinct_dates`, `healthcheck_lines_excluded`, `unparseable_lines`, `bot_tokens`, `days`. `label` reads `page views (2xx GET page requests), not visitors`. `healthcheck_rule` reads `remote_addr 127.0.0.1 excluded`. `backfill_from` is `2026-11-23`. `generated_utc` is the only run-dependent key; every other key and all counts are a pure function of the log, which is what makes the determinism gate in 236.6 meaningful.

7. Bot handling rule (stated, as the ruling requires): the healthcheck is excluded by client address (`127.0.0.1`), never by luck; every other qualifying line counts toward `page_views`; lines whose user-agent matches a documented token are additionally counted as bot and subtracted to give `page_views_non_bot`. The headline figure is always labelled **"page views (2xx GET page requests), never visitors"**. Exact `BOT_TOKENS` (lowercase matching, substring match, one list, one file, `BOT_TOKENS_VERSION = 1`):

```
360spider, fresh-domain-watch, facebookexternalhit,
googlebot, bingbot, slurp, duckduckbot, baiduspider, yandexbot, applebot,
petalbot, ahrefsbot, semrushbot, dotbot, mj12bot, seokicks, screaming frog,
bytespider, gptbot, ccbot, claudebot, anthropic-ai, perplexitybot, amazonbot,
ia_archiver, archive.org_bot, twitterbot, linkedinbot, slackbot, discordbot,
telegrambot, whatsapp, pinterest, redditbot, embedly, feedfetcher,
w3c_validator, curl, wget, python-requests, go-http-client, libwww-perl,
scrapy, headlesschrome, chrome-lighthouse, pingdom, uptimerobot, statuscake,
site24x7, flambeee-site-smoke/, flambeee-story, lightsword-nightly/
```

   Deliberate exclusions: no bare `bot` token (it would swallow `CUBOT` Android user-agents), no `monitor` (too generic), no `chrome` (real browsers). Our own probes are listed so harness traffic is never counted as a human.

8. Persistence decision (binding): **no volume mount and no compose/container change this session.** Read via `docker logs flambeee-web` (no sudo needed, no restart needed). The docker `json-file` log (`max-size: 10m`, `max-file: 3`, 30 MB cap) survives container restart (`RestartCount=0`, continuous uptime since 2026-11-23 prove it) and is **lost on container recreate**, because it lives under `/var/lib/docker/containers/<id>/` and is per-container. Therefore **snapshot before any container/compose change is mandatory**:

```
ssh jake@ai-services 'docker logs flambeee-web' > /home/jake/flambeee-traffic/snapshots/flambeee-web-access-<UTC-date>.log
```

   Snapshots stay on ai-services only under `/home/jake/flambeee-traffic/snapshots/` and are **never committed** (log lines carry client addresses; culture forbids PII in the repo). If a future session wants a mount, it must snapshot first, backfill from the snapshot, and document the exact cutover. The deploy path today is rsync-only with no restart (HOSTING.md), so no recreate is required by this release.

9. Reference values from the parent's Wave 1 read-only probe, for order-of-magnitude sanity only, **not equality gates**: page-path 2xx GETs excluding healthcheck were 265 on 2026-11-23, 1,423 on 2026-11-28, 510 on 2026-12-16. If the script differs on those days, the difference must be explained by the `/index.html -> /` mapping or by bot-column scope, and the explanation goes in the run summary. The equality gate is the independent recount in 236.6.

## BDD scenarios

**Scenario 1: The backfill covers the whole log with no silent gaps.**
Given the access log on ai-services read through `docker logs flambeee-web`, when I run the rollup with defaults, then it exits 0, writes `docs/traffic/page-views.csv` and `docs/traffic/page-views.json`, the output lists dates from 2026-11-23 through the run date with at least 24 complete dates, `unparseable_lines` = 0, and the summary prints source, line total, healthcheck drops, unparseable lines, date range, row count, and output paths.

**Scenario 2: The healthcheck never appears in the data.**
Given a run over the real log, when I read the output rows, then every `127.0.0.1`-derived count is 0, no row carries a healthcheck count, and the run summary reports the excluded line count separately (expected about 2,880 per day, observed 65,677 Wget pageview lines in the current log).

**Scenario 3: One cold visit moves exactly one path by exactly one.**
Given the deployed site and a fresh browser context, when I load `https://flambeee.com/games/gavel.html` exactly once, then after the rollup runs the count for today's `/games/gavel.html` is exactly 1 higher than before the visit, and `docker logs flambeee-web` contains the matching line (`GET /games/gavel.html ... 200`, non-`127.0.0.1`).

**Scenario 4: No beacon, no cookie, no third party.**
Given that cold visit, when I inspect the page in devtools, then `document.cookie` is empty and every request the page makes is to `flambeee.com` itself — no beacon, no third-party host, no tracking request.

**Scenario 5: The output is honest and readable by a person.**
Given `docs/traffic/page-views.csv` after a run, when I read it, then it has the exact header `date,path,page_views,page_views_non_bot`, one row per (`date`, `path`) with integer counts >= 1, ASCII sort order, no IP addresses or user-agent strings anywhere, and the run summary labels the figures page views, not visitors.

**Scenario 6: Bot columns add up.**
Given the output, when I compare the bot columns, then `page_views_non_bot + page_views_bot == page_views` for every row, and the documented token list is printed in `page-views.json`.

**Scenario 7: A snapshot run reproduces the docker run exactly.**
Given a snapshot taken before any container change, when I run with `--source file --log <snapshot>`, then the counts are identical to the docker-source run over the same range.

**Scenario 8: Drift is loud, not averaged away.**
Given a source whose lines do not match the combined format, when the rollup reads it, then any unparseable line makes the run exit 1 with the count and the first offending line printed, and no counts are written as if the run succeeded.

**Scenario 9: An off-box run admits it cannot read the log.**
Given no docker socket and no `--log` argument, when the script runs, then it exits 3 SKIP naming the missing piece and prints the exact snapshot command; no count is ever claimed from a source that was not read.

## Acceptance criteria

- **AC-1.** `scripts/flambeee-traffic-rollup.py` exists with a single `CONSTANTS` block holding every constant: `SOURCE_DEFAULT` docker, `DOCKER_LOG_CMD` `docker logs flambeee-web`, `HEALTHCHECK_ADDR` 127.0.0.1, `METHOD` GET, `STATUS_MIN`/`STATUS_MAX` 200/299, `PAGE_SUFFIX` .html, `HUB_PATH` /, `INDEX_ALIAS` /index.html -> /, `BACKFILL_START` 2026-11-23, `MIN_BACKFILL_DATES` 24 (min 24, max 366), `BOT_TOKENS` the 52-token list above, `BOT_TOKENS_VERSION` 1 (bump when the list changes), `OUT_CSV` docs/traffic/page-views.csv, `OUT_JSON` docs/traffic/page-views.json, `LABEL` page views (2xx GET page requests), not visitors. `SNAPSHOT_DIR` /home/jake/flambeee-traffic/snapshots is an ops procedure in the contract, not a script constant, and never in git.
- **AC-2.** Exit codes are exactly: 0 outputs written; 1 FAIL (source unreadable, zero lines parsed, `distinct_dates < MIN_BACKFILL_DATES`, or `unparseable_lines > 0`); 2 RED (`--self-check` fixture wrong); 3 SKIP (docker socket unavailable and no `--log`). SKIP prints the exact snapshot command and makes no count claim.
- **AC-3.** `docs/traffic/page-views.csv`: UTF-8, LF, trailing newline, exact header, rows sorted by (`date`, `path`) in ASCII byte order, one row per pair with `page_views >= 1`, `path` = `*` for the all-path total, dates `YYYY-MM-DD`. `docs/traffic/page-views.json`: keys in the exact order listed in Scope item 6, `label` and `healthcheck_rule` strings verbatim, `backfill_from` 2026-11-23, `bot_tokens` array printed in full, `bot_tokens_version` 1.
- **AC-4.** Backfill: `distinct_dates >= 24` for a 2026-12-17 run, covering 2026-11-23 through the run date UTC inclusive; `unparseable_lines == 0`; healthcheck rows 0 and healthcheck counts 0 in every output row; bot split arithmetic exact on every row.
- **AC-5.** Determinism: **3 runs** on the same source produce byte-identical CSV 3/3 and JSON identical modulo `generated_utc`. Counts for a fixed range must be identical across runs; a moving total for the same range is a FAIL, not a rounding note.
- **AC-6.** `--self-check` exits 0 on a fixture covering healthcheck exclusion, query strip, `/index.html` fold into `/`, bot split, and IP-free output (the fixture asserts no output line contains a dot-quad address). Exit 2 RED if the fixture produces wrong counts.
- **AC-7.** Independent recount: Scout runs **1 run** with a separate implementation that does not import the script (own parser, own date handling) over the fixed cells of 236.6: days 2026-11-23, 2026-11-28, 2026-11-30, 2026-12-07, 2026-12-16; paths `/`, `/games/gavel.html`, `/apps/timer.html`, `*`; plus two negative cells (`/index.html` must not appear as its own row; any `127.0.0.1`-derived count must be 0). 22 cells total, exact equality, 0 tolerance.
- **AC-8.** Cold-visit test: **1 run**, exactly one visit to `/games/gavel.html` from a fresh context, `delta = page_views(today, "/games/gavel.html")_after - before == 1` exactly, matching nginx line present, `document.cookie` empty, zero non-site requests.
- **AC-9.** Privacy: outputs contain only dates, paths, and integers — no IP, no user-agent string, no referrer. Snapshots stay on ai-services and are never committed. Any output line containing a dot-quad address is a FAIL (self-check asserts this).
- **AC-10.** Persistence facts recorded in the run output and the release chain: `json-file` `max-size 10m` / `max-file 3` (30 MB cap), survives container restart, lost on container recreate, container created 2026-11-23T12:01:02Z, read path `docker logs` as `jake`, raw json-file root-owned, snapshot mandatory before any container change.
- **AC-11.** Zero forbidden footprint: no client beacon, no JS, no cookie, no third-party analytics/tag/account, no new endpoint, no new container, no new port, no backend, no dashboard, no consent banner, no volume mount, no compose or container change. Any such addition in this story's diff is a red.

## Design acceptance criteria (Rook, observable, product/live site, not code)

These are Rook's design acceptance criteria from contract section 236.5, kept separate from the functional criteria above. Rook reviews against these; Scout turns them into test cases.

- Given the deployed site and a fresh browser context, when I load `https://flambeee.com/games/gavel.html` exactly once, then after the rollup runs, the count for today's `/games/gavel.html` is exactly 1 higher than it was before the visit, and `docker logs flambeee-web` contains the matching line (`GET /games/gavel.html ... 200`, non-`127.0.0.1`).
- Given that cold visit, when I inspect the page in devtools, then `document.cookie` is empty and every request the page makes is to `flambeee.com` itself — no beacon, no third-party host, no tracking request.
- Given `docs/traffic/page-views.csv` after a run, when I read it, then it has the exact header, one row per (`date`, `path`) with integer counts >= 1, ASCII sort order, no IP addresses or user-agent strings anywhere, and the run summary labels the figures page views, not visitors.
- Given the backfill, when I list the dates in the output, then 2026-11-23 through the run date are present with at least 24 complete dates, and the 127.0.0.1 healthcheck contributes 0 rows and 0 counts (its lines are reported separately in the summary).
- Given the output, when I compare the bot columns, then `page_views_non_bot + page_views_bot == page_views` for every row, and the documented token list is printed in `page-views.json`.
- Given a snapshot taken before any container change, when I run with `--source file`, then the counts are identical to the docker-source run over the same range.

## Edge cases, failure modes, Plan B (binding, from the contract)

- **Docker socket unavailable / run off ai-services.** Exit 3 SKIP naming the missing piece. Plan B: run with `--source file --log <snapshot>`; if no snapshot exists, take one first. Never claim counts produced from a source that was not read.
- **Container recreated (log wiped).** The backfill for the lost period is unrecoverable — that is the failure, stated, not hidden. Plan B: the mandatory snapshot taken before the recreate; rollup from the snapshot with `--source file`, and the output's `backfill_to` shows where the live log resumes. No recreate is required by this release (rsync deploy, no restart).
- **Rotation mid-read (3 x 10 MB cap).** `docker logs` reads current and rotated files; if a read fails partway, the run exits 1 with the failure, a snapshot is taken, and the run is repeated from the snapshot.
- **Log format drift** (someone changes `log_format` in `nginx.conf`). Any line that does not parse increments `unparseable`; > 0 means exit 1 with the count and the first offending line printed. Drift is loud, never averaged away.
- **Timezone error.** Use the offset in each line, never the host clock and never local time. A line whose timestamp cannot be parsed counts as unparseable (exit 1).
- **`/` vs `/index.html` splitting the hub.** Both map to `/`, so hub traffic is one row. Documented, asserted by the self-check.
- **Query strings and encoded paths.** Strip `?...` and `#...` before classification; otherwise keep the path byte-exact (no case folding, no trailing-slash merge, no decoding). `/games/gavel.html?x=1` counts toward `/games/gavel.html`.
- **Bot misclassification.** Both columns are always emitted, so a token that over-matches can only shrink `page_views_non_bot`, never invent humans; `page_views` is bot-agnostic and remains the primary figure. Plan B: if a real browser user-agent is found inside `BOT_TOKENS`, remove that token, bump `BOT_TOKENS_VERSION`, regenerate, and record the change in the run summary — the recount in 237 re-derives with its own logic, so a token bug shows as a mismatch, not as truth.
- **PII leakage.** Outputs contain only dates, paths, and integers. If any output line contains a dot-quad address, that is a FAIL (self-check asserts this).
- **Counting our own test traffic.** The cold-visit test and `site-smoke`/`live-channel` probes appear in the log; their user-agents are in `BOT_TOKENS`, so they count in `page_views` (they are real requests) and in `page_views_bot`, not in `page_views_non_bot`. Stated so nobody reads probe traffic as audience.
- **Temptation to add a beacon, a cookie, a dashboard, or a vendor.** Forbidden by the ruling; any such addition in this story's diff is a red.

## Dependencies

- **Independent of Story 235**; they run in parallel in the dev wave. 235 owns `website/`, 236 owns `scripts/flambeee-traffic-rollup.py` and `docs/traffic/`; no shared file.
- **Verified by Story 237**: S8 (rollup presence), L6 (recount leg against a snapshot, never importing the script), L7 (cold-visit +1 leg). Story 236's outputs must exist before 237's S8 and L6 can go green.
- **Requires ai-services access as `jake`** for the default docker source; the snapshot path works anywhere.
- **Snapshot before any container/compose change is mandatory** — ops procedure, triggered only if some other story needs a recreate (none does today).
- Story 238 (memo and decision 026) is docs-only and independent; `docs/traffic/` is 236's alone and the four `docs/ember-*` artifacts ride byte-identical.
- Constants have one home each: everything in the script's `CONSTANTS` block and nowhere else. Nothing is copied into `dev/discovery-proof.py`.

## Files touched

- New: `scripts/flambeee-traffic-rollup.py`, `docs/traffic/page-views.csv`, `docs/traffic/page-views.json`.
- Snapshots (off-repo, on ai-services only): `/home/jake/flambeee-traffic/snapshots/flambeee-web-access-<UTC-date>.log`. Never committed.
- No edits to `website/`, `dev/` source, `jobs/`, or any cron path by this story. No container or compose change. This story opens no PR and merges nothing.

## Out of scope (explicit)

Forbidden by the jakebot ruling A forbid list, quoted: no client beacon, no JS, no cookie, no third-party account, no new endpoint, no new container, no new port; no third-party analytics, tags, or accounts; no client beacon, cookies, fingerprinting, or cross-site tracking; no consent banner; no new containers, services, ports, or public endpoints, no backend; no new external accounts, directory submissions, forum posts, or paid promotion; no new channels; no edits outside robots.txt, sitemap.xml, canonical/OG/Twitter/JSON-LD meta in the hub and 21 leaves, the counter rollup and its config, and the service worker cache version; no redesign, no copy rewrites, no new pages, no changes to the 15 games or 6 apps.

Also excluded: **no volume mount and no compose/container change this session** (the ruling's "volume-mounted if the log dir does not persist" branch is closed by evidence: it does persist across restart, so no mount); no dashboard, no charting UI, no alerting, no scheduler/cron job, no commit of any snapshot or raw log, no sudo read of the root-owned json-file into the repo (the read path is `docker logs` as `jake`). No game 16, no FPS/controller work, no Flambeee Apps work. No release, tag, deploy, or social post by this story. The figure is never labelled visitors, sessions, or users.

## Required proof

`python3 scripts/flambeee-traffic-rollup.py` exit 0 against the real ai-services log: `distinct_dates >= 24` (2026-11-23 onward), `unparseable_lines == 0`, healthcheck rows 0, bot split exact on every row, CSV byte-identical across 3 runs, `--self-check` exit 0. Scout's independent recount agrees exactly on all 22 fixed cells. Cold-visit test: delta exactly 1 with the matching nginx line and an empty `document.cookie`. Riven peer-verifies the same states read-only. A genuine miss is a FAIL with the exact day and path, never waived.
