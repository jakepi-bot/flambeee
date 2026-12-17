# Story 235: Discovery metadata across the hub and 21 leaf pages (Session 94, P0 user-visible)

**Status:** Ready for the dev wave (Session 94, 2026-12-17).
**Author:** Quinn (Business Analyst), from Rook's binding measurement-and-discovery contract.
**Priority:** P0, user-visible (website files; this is the only story that ships served bytes).
**Assigned to:** Riven (writes the website files). **Kai** peer-verifies the same states read-only.
**Base commit:** `c755e24` (Session 93 docs merge of #368; HEAD == origin/main).
**Release target:** v0.73.2, cut in the 02:55 release wave, not by this story.
**Design contract:** `flambeee-team/design-handoff.md`, Session 94, Story 235 sections 235.1 through 235.6 (Rook, binding; the contract wins on reasons, commands, counts, and thresholds).
**Session plan:** `flambeee-team/session-plan.md`, Session 94 (2026-12-17), measurement and discovery release.
**Latest release:** v0.73.1 stays latest until the release wave. This story cuts no release, tags nothing, deploys nothing by itself.

## Summary

A non-technical reader can think of this story as putting the site's address label on every page. Today `https://flambeee.com` has no `robots.txt`, no `sitemap.xml`, and none of the standard share/search tags on any of its 22 pages, while outside crawlers have already asked for `/robots.txt` 343 times and `/sitemap.xml` 28 times, all 404. This story adds those two files and a fixed block of seven metadata elements to the `<head>` of each of the 22 HTML pages, and bumps the service worker cache from 52 to 53 on exactly one line of `website/sw.js` so returning browsers pick the new bytes up. Nothing visible changes: no copy, no layout, no image, no gameplay, no app behavior. The block goes in immediately before the first `</head>` and nothing else in any file moves.

## Scope

1. New file `website/robots.txt`, byte-exact (66 bytes, 4 lines, trailing newline):

```
User-agent: *
Allow: /

Sitemap: https://flambeee.com/sitemap.xml
```

2. New file `website/sitemap.xml`, byte-exact structure (24 lines, LF endings, UTF-8, no `lastmod`/`changefreq`/`priority`): one XML declaration, one `urlset` open, 22 `<url><loc>` lines, one `urlset` close. The 22 `<loc>` values, in this exact order (game order is the shipped hub grid order; app order is the shipped apps grid order):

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

`/apps/index.html` is an app page and canonicalizes to itself, **never** to `/apps/`. No trailing slashes anywhere.

3. For each of the 22 HTML files (`website/index.html`, the 15 files in `website/games/`, the 6 files in `website/apps/`), insert **immediately before the first `</head>` occurrence** a block of exactly 7 elements in this order, and nothing else in the file changes:

   1. `<link rel="canonical" href="...">` — the page's own URL from the list above, exactly.
   2. `og:title` — the page's `<title>` decoded text, verbatim (one source: the `<title>` already in the file).
   3. `og:description` — per the table below.
   4. `og:url` — the page's own URL, identical string to the canonical.
   5. `og:type` — **`website` on all 22 pages** (one value, zero branching).
   6. `twitter:card` — **`summary` on all 22 pages**.
   7. One JSON-LD `<script type="application/ld+json">` block.

   `og:image` is **omitted on all 22 pages** (deliberate call, see Out of scope).

4. Per-page description copy (exact, nothing authored today):

   | Page group | `og:description` and JSON-LD `description` source |
   |---|---|
   | Hub + 6 app pages (the 7 that already ship `<meta name="description">`) | that existing meta value, reused verbatim, untouched |
   | 15 game pages (ship no description) | the page's hub card `.game-desc` string in `website/index.html`, verbatim |

   Plan B if a card string is missing for some slug: take the `GAMES.<slug>.desc` modal string from the same file. Never author new copy; if neither exists, FAIL the page by name and report the gap instead of inventing a description.

5. JSON-LD shape: type is hub `WebSite`, 15 games `VideoGame`, 6 apps `WebApplication`. Required keys in this order, single line, no insignificant whitespace: `@context` (always `https://schema.org`), `@type`, `name`, `url`, `description`. `name` is the decoded `<title>` verbatim; `description` is the table value above. Nothing else is required and nothing else is invented: no `SearchAction`, no `offers`, no `publisher`.

6. Attribute escaping: `&` -> `&amp;`, `<` -> `&lt;`, `"` -> `&quot;` inside `content=`/`href=` values. Current titles and descriptions contain none of these; emoji and the wordfire em dash stay raw UTF-8 (all pages declare UTF-8). JSON-LD uses normal JSON string escaping with raw UTF-8 allowed.

7. Change `website/sw.js` line 21 from `var CACHE_VERSION = 52;` to `var CACHE_VERSION = 53;` — one line, one occurrence. `PRECACHE_URLS` untouched: 28 entries, byte-identical to base. `robots.txt` and `sitemap.xml` are deliberately **not** precached.

8. Evidence: run `python3 dev/discovery-proof.py` (static legs, Story 237) until exit 0. The deploy and the `--live` leg run in the release wave, not here.

## BDD scenarios

**Scenario 1: The crawler files exist and are exact.**
Given the deployed site after the release, when I fetch `https://flambeee.com/robots.txt`, then it returns HTTP 200 with exactly the 66-byte body `User-agent: *` / `Allow: /` / blank line / `Sitemap: https://flambeee.com/sitemap.xml`, and when I fetch `https://flambeee.com/sitemap.xml` it returns HTTP 200 with exactly 22 `<loc>` URLs.

**Scenario 2: Every sitemap URL is a real, reachable page.**
Given the 22 `<loc>` URLs in the sitemap, when each is fetched on the live host, then each returns HTTP 200 with none 404, and the set of locs equals the set of the 22 canonical hrefs equals the set of the 22 HTML files on disk.

**Scenario 3: Every page carries the full seven-element block.**
Given any of the 22 live pages, when I read its served `<head>`, then it contains exactly one canonical link to its own `https://flambeee.com/...` URL, `og:title`, `og:description`, `og:url`, `og:type="website"`, `twitter:card="summary"`, and exactly one JSON-LD block that parses as JSON with `@context`, `@type`, `name`, `url`, `description` (`WebSite` on the hub, `VideoGame` on games, `WebApplication` on apps).

**Scenario 4: Nothing visible changed.**
Given a cold browser load of each of the 21 leaf pages, when the page runs, then it shows zero console errors, zero page errors, zero failed requests, and the page renders and plays exactly as it did before, with no visual, layout, copy, or gameplay difference.

**Scenario 5: Returning browsers pick up the new bytes.**
Given a browser profile that loaded the site before the release, when I reload any page, then the served worker is `flambeee-shell-v53`, the new head tags are present, and no stale page or stale meta is served.

**Scenario 6: The diff is head-only.**
Given the `website/` diff for this story, when I read it, then the only changes are head blocks in the 22 HTML files, one line in `sw.js` (`52` to `53`), and the two new static files `robots.txt` and `sitemap.xml`; `PRECACHE_URLS` still holds 28 entries.

## Acceptance criteria

- **AC-1.** `website/robots.txt` exists, is exactly 66 bytes and 4 lines with a trailing newline, contains `Sitemap: https://flambeee.com/sitemap.xml` (32 characters), and contains no `Disallow:` line. Threshold: byte-exact, 0 deviations.
- **AC-2.** `website/sitemap.xml` exists with exactly 24 lines (1 declaration + 1 `urlset` open + 22 `url` lines + 1 `urlset` close), exactly 22 `<url><loc>` entries, 0 duplicates, 0 trailing-slash variants, set equality with the 22 canonical hrefs and the 22 files on disk, and every loc mapping to a real `website/**.html` file. Threshold: 22/22, 0 diffs allowed.
- **AC-3.** All 22 HTML files carry `TAGS_PER_PAGE = 7` elements, each present exactly once (0 duplicates), located inside `<head>` and immediately before the first `</head>`. `TAG_TOTAL = 154` elements across the tree. Threshold: 22/22 pages, 154/154 instances, 0 missing, 0 duplicated.
- **AC-4.** Tag values are exact: `og:type` = `website` on 22/22; `twitter:card` = `summary` on 22/22; `og:image` instances = 0; `meta name="description"` added = 0 (the 7 existing ones untouched); JSON-LD `@type` is `WebSite` on the hub, `VideoGame` on the 15 games, `WebApplication` on the 6 apps, with `@context`/`@type`/`name`/`url`/`description` all present and non-empty in that order on a single line.
- **AC-5.** `og:title` and JSON-LD `name` equal the page's decoded `<title>` verbatim; `og:description` and JSON-LD `description` equal the contract table values verbatim (7 existing meta descriptions reused, 15 game pages from their hub card `.game-desc`). No sentence is written by this story.
- **AC-6.** `website/sw.js` line 21 reads `var CACHE_VERSION = 53;` on exactly one line; changed lines in `website/sw.js` = 1; `PRECACHE_URLS` = 28 entries, byte-identical to base; entries added = 0; neither `robots.txt` nor `sitemap.xml` is in the precache list.
- **AC-7.** Files modified under `website/` = 24 (22 HTML heads + `sw.js` + 2 new static files). Bytes changed outside `<head>` and outside `sw.js` line 21 = 0. Gate: for every HTML file, the file with `<head>...</head>` removed must be byte-identical to its base version.
- **AC-8.** Attribute escaping parses back to the expected decoded values; a strict JSON parser accepts every JSON-LD block. An escaping or JSON bug shows as a mismatch FAIL, never as a silent wrong value.
- **AC-9.** Verification: static legs **3 runs** on the same tree with byte-identical output each time; live HTTP legs **2 runs** post-deploy (second run proves the first was not a cache fluke); cold-load browser leg is the adopted 21-page harness, **1 green run** with its own one-retry-on-timeout rule. Pass thresholds: static 22/22 pages with 7/7 elements (154/154), robots 66 bytes exact, sitemap 24 lines / 22 locs with set equality, cache 53 on one line, precache 28, head-only gate 0 violations, pin grep gate 0 matches; live 22/22 pages 200 with all 7 elements read back, 22/22 sitemap URLs 200, robots 200 exact body, cache 53 served; browser 21/21 cold loads with 0 console errors, 0 page errors, 0 failed requests. **Any single miss = not green, release blocked.**
- **AC-10.** Tuning constants live in exactly one place each: `URL_COUNT` 22, `GAME_PAGE_COUNT` 15, `APP_PAGE_COUNT` 6, `TAGS_PER_PAGE` 7, `EXPECTED_CACHE` 53, `EXPECTED_PRECACHE` 28, `ROBOTS_BYTES` 66, `SITEMAP_LINES` 24, `OG_TYPE` website, `TWITTER_CARD` summary, `JSONLD_HUB_TYPE` WebSite, `JSONLD_GAME_TYPE` VideoGame, `JSONLD_APP_TYPE` WebApplication, `OG_IMAGE` 0 instances, `HEAD_POSITION` immediately before the first `</head>` — all pinned in `dev/discovery-proof.py` (Story 237); the page-level values live only in the page artifacts; `CACHE_VERSION` 53 is defined once, in `website/sw.js` line 21, and `PRECACHE_COUNT` 28 lives in the `PRECACHE_URLS` array.

## Design acceptance criteria (Rook, observable, product/live site, not code)

These are Rook's design acceptance criteria from contract section 235.5, kept separate from the functional criteria above. Rook reviews against these; Scout turns them into test cases.

- Given the live site after deploy, when I fetch `https://flambeee.com/robots.txt`, then it returns HTTP 200 with exactly the 66-byte body `User-agent: *` / `Allow: /` / blank / `Sitemap: https://flambeee.com/sitemap.xml`.
- Given the live site, when I fetch `https://flambeee.com/sitemap.xml`, then it returns HTTP 200 and lists exactly 22 `<loc>` URLs, and fetching each of those 22 URLs returns HTTP 200 with none 404.
- Given any of the 22 live pages, when I read its served `<head>`, then it contains exactly one canonical link to its own `https://flambeee.com/...` URL, `og:title`, `og:description`, `og:url`, `og:type="website"`, `twitter:card="summary"`, and one JSON-LD block that parses as JSON with `@context`, `@type`, `name`, `url`, `description` (`WebSite` on the hub, `VideoGame` on games, `WebApplication` on apps).
- Given a cold browser load of each of the 21 leaf pages, when the page runs, then it shows zero console errors, zero page errors, zero failed requests, and the page renders and plays exactly as it did before (no visual, layout, copy, or gameplay difference).
- Given a browser profile that loaded the site before the release, when I reload any page, then the served worker is `flambeee-shell-v53`, the new head tags are present, and no stale page or stale meta is served.
- Given the `website/` diff for this story, when I read it, then the only changes are head blocks in the 22 HTML files, one line in `sw.js` (`52` to `53`), and the two new static files `robots.txt` and `sitemap.xml`; `PRECACHE_URLS` still holds 28 entries.

## Edge cases, failure modes, Plan B (binding, from the contract)

- **A game page has no `<meta name="description">`.** Expected (15 of them). Use the hub card `.game-desc` string; Plan B the `GAMES.<slug>.desc` modal string; never author new copy; if neither exists, FAIL the page by name and report the gap.
- **`</head>` placement is unusual** (no newline, inline, uppercase). Insert before the first case-sensitive `</head>` match, keeping the rest of the line intact. Zero `</head>` matches (none today) = FAIL that page by name; never append to `<body>`, never add a second `</head>`.
- **A page already carries an `og:`/canonical tag** (0 today; a future merge could add one). Exactly one of each of the 7 elements is required: duplicates FAIL with the count and line numbers; the fix is to remove the duplicate, keeping one, still head-only.
- **Entity or quote inside a title/description.** Escape per Scope item 6; the static leg parses attributes back out and compares decoded values, so an escaping bug shows as a mismatch.
- **Sitemap/canonical drift** (`/apps/` vs `/apps/index.html`, trailing slash, a 23rd URL, a loc with no file on disk). Gate is set equality across the 22 sitemap locs, the 22 canonical hrefs, and the 22 files on disk; the FAIL names the exact diff. Any loc that does not map to a real `website/**.html` file FAILs before deploy.
- **`og:image` temptation (no image ships).** Call: omit. Every existing candidate crops badly in the standard large-card slot (banner 1200x400 = 3.00:1; three game screenshots are 1.00:1 square) and the 6 app pages have no asset at all; image choice and card framing are Palette's visual territory, the done criteria do not require an image, and an absent `og:image` is valid everywhere. Consequence: `twitter:card` is `summary`, not `summary_large_image`. Plan B: a later, Palette-owned story adds per-page `og:image` from existing assets with ratios inside 1.00-1.91:1 and upgrades those pages to `summary_large_image` at the same time; that is a new contract, not a silent edit here.
- **Head-only edit changes visible bytes.** Gate S5 (Story 237) blocks release under "No release if any of the 21 pages regresses". Plan B: revert the offending file, re-apply only the head block.
- **JSON-LD does not parse** (trailing comma, unescaped quote; wrong key order is fine but a missing key is not). A parse failure FAILs that page with the parser message.
- **Live legs run before the deploy.** Expected failure, not a defect: served bytes differ from repo, so the leg FAILs with `served != repo`. The green run is post-deploy in the release wave; never weaken the leg to make a pre-deploy run pass.
- **Returning profile does not pick up the new meta.** `nginx.conf` already sends `no-cache` for HTML and `sw.js` (HOSTING.md), and `sw.js` uses `skipWaiting` + `clients.claim`, so the bump lands on the next reload. Verify with a returning-profile load showing `CACHE_VERSION = 53` and the new tags. Plan B: one hard reload; if still stale, record the served `sw.js` sha and stop — do not bump twice in one release.
- **Scope creep.** No copy rewrite, no new image, no new page, no game/app behavior change, no precache addition, no `meta robots`, no `hreflang`, no `lastmod`. Any of these in the diff is a FAIL.

## Dependencies

- **Independent of Story 236** (the rollup script); they run in parallel in the dev wave.
- **Verified by Story 237** (`dev/discovery-proof.py`): S1-S5 static legs, L1-L4 live legs, S6 pin grep gate. Story 235 may land before or after 237 in the same dev wave; green is only claimed on the candidate tree with all of them present.
- **Deploy and live verification belong to the 02:55 release wave** (`scripts/deploy-website.sh`, then `python3 dev/discovery-proof.py --live` and `--live --browser`). This story does not deploy.
- Story 238 (memo and decision 026) is docs-only and independent.

## Files touched

- New: `website/robots.txt`, `website/sitemap.xml`.
- Edited: the 22 HTML files (head block only), `website/sw.js` (line 21 only).
- Evidence: proof logs under `dev/proof-logs/` written by Story 237's harness.
- No edits to `scripts/`, `jobs/`, `dev/` source, or any cron path by this story. This story opens no PR and merges nothing.

## Out of scope (explicit)

Forbidden by the jakebot ruling A forbid list, quoted: no edits outside robots.txt, sitemap.xml, canonical/OG/Twitter/JSON-LD meta in the hub and 21 leaves, the counter rollup and its config, and the service worker cache version. No redesign, no copy rewrites, no new pages, no changes to the 15 games or 6 apps. No release if any of the 21 pages regresses.

Also excluded, by contract call: **no `og:image`** (0 instances; a later Palette-owned story may add one with a new contract); no `meta robots`, no `hreflang`, no `lastmod`/`changefreq`/`priority`; no precache additions (`robots.txt` and `sitemap.xml` stay out of `PRECACHE_URLS`, 28 entries); no `summary_large_image`.

Never in this story: no client beacon, no JS tracker, no cookie, no consent banner, no third-party analytics/tag/account, no new endpoint, no new container, no new port, no backend, no dashboard. No game 16, no FPS/controller work, no Flambeee Apps work. No directory submission, forum post, new account, or paid promotion. No release, tag, deploy, or social post by this story.

## Required proof

`python3 dev/discovery-proof.py` exit 0 on the candidate tree (static legs, 3 runs byte-identical): 22/22 pages with 7/7 elements (154/154), robots 66 bytes exact, sitemap 24 lines / 22 locs set-equal to disk, cache 53 on one line, precache 28, head-only gate 0 violations, pin grep gate 0 matches. Post-deploy in the release wave: `--live` exit 0 (22/22 metadata pages 200, robots/sitemap 200, cache 53 served) and `--live --browser` exit 0 (21/21 cold loads, 0 console errors, 0 page errors, 0 failed requests). Kai peer-verifies the same states read-only. A genuine miss is a FAIL with the exact URL and reason, never waived.
