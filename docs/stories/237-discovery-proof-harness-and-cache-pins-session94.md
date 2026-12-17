# Story 237: Discovery proof harness and cache pins (Session 94, P0c tooling)

**Status:** Ready for the dev wave (Session 94, 2026-12-17).
**Author:** Quinn (Business Analyst), from Rook's binding measurement-and-discovery contract.
**Priority:** P0c, tooling (test-only files, zero served bytes).
**Assigned to:** Kai (new `dev/discovery-proof.py` + cache pins). **Riven** peer-verifies the same states read-only.
**Base commit:** `c755e24` (Session 93 docs merge of #368; HEAD == origin/main).
**Release target:** v0.73.2, cut in the 02:55 release wave; this story cuts no release.
**Design contract:** `flambeee-team/design-handoff.md`, Session 94, Story 237 sections 237.1 through 237.6 (Rook, binding; the contract wins on reasons, commands, counts, and thresholds).
**Session plan:** `flambeee-team/session-plan.md`, Session 94 (2026-12-17), measurement and discovery release.
**Latest release:** v0.73.1 stays latest until the release wave.

## Summary

A non-technical reader can think of this story as the exam that proves Stories 235 and 236 actually did what they say. One new file, `dev/discovery-proof.py`, checks the repository tree without touching it (9 static legs), then after the deploy checks the live site over HTTP (7 live legs), then checks its own honesty with a red-anchor run against base commit `c755e24` that must fail with at least 7 named findings. The same story sweeps the six existing proof harnesses that pin the old cache number and moves their pins from 52 to 53, adopts the untracked `dev/live-channel-proof.py` into git with mechanical pin updates only, and leaves `site-smoke.py` alone because it compares served version against repo version and needs no edit. Everything under `dev/` is test-only: zero served bytes.

## Scope

1. New file `dev/discovery-proof.py`. Leg states: `PENDING -> RUNNING -> PASS | FAIL | SKIP`; the red-anchor run is `RED`. Whole-run states: `GREEN` (exit 0), `FAILED` (exit 1), `RED` (exit 2), `SKIPPED` (exit 3). **Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3**, unchanged from the house standard; FAIL dominates SKIP; nothing retries to green.

2. Exact CLI:

```
python3 dev/discovery-proof.py                                  # static legs (dev wave)
python3 dev/discovery-proof.py --live                           # static + live HTTP legs (release wave, post-deploy)
python3 dev/discovery-proof.py --live --browser                 # adds the adopted 21-page cold-load leg and the cold-visit +1 leg
python3 dev/discovery-proof.py --recount --log <snapshot> --csv docs/traffic/page-views.csv
python3 dev/discovery-proof.py --red-anchor c755e24             # RED self-check, must exit 2
```

3. Inputs (exact): the repo tree at the candidate commit; the 22 canonical URLs and tag expectations from Story 235; `website/sw.js`; `scripts/flambeee-traffic-rollup.py` outputs (for the recount leg, never imported); a snapshot log path for the recount leg; `https://flambeee.com` for live legs; base commit `c755e24` for the red anchor.

4. Static legs (S1-S9), each printing one CHECK line with PASS/FAIL/SKIP and the evidence:

   - **S1 robots.txt:** file exists, body byte-exact (66 bytes, 4 lines), contains `Sitemap: https://flambeee.com/sitemap.xml`, no `Disallow:` line.
   - **S2 sitemap:** parses as XML; exactly 22 `<url><loc>` entries; set equality with the 22 canonical URLs; each loc maps to a real file under `website/`; no duplicate loc; no trailing-slash variant; line count 24.
   - **S3 head block, all 22 pages:** exactly one canonical (own URL), `og:title` == decoded `<title>`, `og:description` == the contract table value, `og:url` == canonical, `og:type` == `website`, `twitter:card` == `summary`, exactly one JSON-LD block that parses with `@context`/`@type`/`name`/`url`/`description` and the class-correct `@type`, all seven elements located inside `<head>` and before `</head>`, zero `og:image`. S3 alone asserts 22 pages x 7 elements = 154 element checks.
   - **S4 service worker:** `var CACHE_VERSION = 53;` on exactly one line; `PRECACHE_URLS` holds exactly 28 entries byte-identical to base; neither `robots.txt` nor `sitemap.xml` is in the precache list.
   - **S5 head-only gate:** for each HTML file, content outside `<head>...</head>` is byte-identical to base; `git diff` under `website/` touches only the 22 HTML files, `sw.js`, and the two new static files.
   - **S6 pin grep gate:** for every line of `dev/*.py` containing `cache` (case-insensitive), the bare number `52` must not appear. Zero matching lines. (Formulation is deliberately blunt: in a grep gate a prose mention of 52 on a cache line is indistinguishable from a pin. Historical proof-logs under `dev/proof-logs/*.txt` are out of scope; only harness source is gated.)
   - **S7 roster pins:** `hub-truth-proof.py`, `tint-proof.py`, `gavel-proof.py`, `trivet-proof.py`, `empty-hands-proof.py`, `live-channel-proof.py` all expect 53 (and 28 precache); `site-smoke.py` verified dynamic (no numeric pin — no edit needed, stated in the run output); `live-channel-proof.py` also expects `HUB_VERSION = "v0.73.2"`.
   - **S8 rollup presence:** `scripts/flambeee-traffic-rollup.py` exists with a single `CONSTANTS` block; `docs/traffic/page-views.csv` exists with the exact header and `distinct_dates >= 24`; `page-views.json` label reads "page views ... not visitors".
   - **S9 docs presence:** `flambeee-team/distribution-memo.md` exists and is <= 40 lines with exactly 3 named channels; `docs/design-decisions/026-session94-measurement-and-discovery.md` exists with all 8 required sections.

5. Live legs (L1-L7), run only with `--live` after the deploy:

   - **L1** GET `https://flambeee.com/robots.txt` -> 200, 66-byte body byte-exact.
   - **L2** GET `https://flambeee.com/sitemap.xml` -> 200, parses, 22 locs.
   - **L3** for each of the 22 URLs: GET -> 200, and the served head carries the same 7 elements with the same values as the repo (served head == repo head).
   - **L4** served `https://flambeee.com/sw.js` reads `CACHE_VERSION = 53` and 28 precache entries.
   - **L5** (with `--browser`) delegates to the adopted `dev/live-channel-proof.py`: 21 leaf pages cold-load, HTTP 200, expected title, anchor, primary control, 0 console errors, 0 page errors, 0 failed requests; hub checks pass; What's New names v0.73.2 with cache 53.
   - **L6** recount leg (`--recount`): the harness's own independent parser (no import from `scripts/`) recomputes the fixed cells of 236.6 from `--log` and asserts exact equality against `--csv`.
   - **L7** cold-visit leg: fresh context, one load of `https://flambeee.com/games/gavel.html`, rollup delta exactly 1, matching nginx line present, `document.cookie` empty, zero non-site requests.

6. Red anchor: `--red-anchor c755e24` checks out base into a temporary worktree, runs the static legs there, and must exit 2 with findings naming: `website/robots.txt` missing, `website/sitemap.xml` missing, canonical 0/22, `og:` 0/22, `twitter:card` 0/22, JSON-LD 0/22, and a cache expectation mismatch at base. Phrase findings without the literal token `52` next to the word `cache` — S6 applies to this file too; print the observed value at runtime, do not hardcode it in source.

7. Cache-pin sweep (mechanical, exact list). At base, exactly six files under `dev/*.py` carry a numeric 52 pin, and they must all read 53 after this story:

   | File | What changes |
   |---|---|
   | `dev/hub-truth-proof.py` | `CACHE_VERSION_EXPECTED = 52` (line 88) -> 53 |
   | `dev/tint-proof.py` | `EXPECTED_CACHE = 52` (line 121) -> 53 |
   | `dev/gavel-proof.py` | lines 595-596, 2434, report strings 10, 2514 -> 53 |
   | `dev/trivet-proof.py` | lines 312-313, 2433, report strings 6, 351, 2453 -> 53 |
   | `dev/empty-hands-proof.py` | `SW_CACHE_EXPECTED = 52` (line 1300); message line 1331; docstring line 2114 -> 53 |
   | `dev/live-channel-proof.py` | `EXPECTED_CACHE = 52` (line 47); self-check lines 146-147; strings 664/666, 697/699; `HUB_VERSION = "v0.73.1"` (line 63) -> `53` and `"v0.73.2"`; docstring binding-contract pointer updated to `flambeee-team/design-handoff.md` sections 237.1-237.6 |

   `site-smoke.py` has **no** numeric pin (it compares served version against repo version via `CACHE_VERSION_RE`, lines 154-157), so it needs no edit and only goes green on cache 53 after deploy. `scripts/verify-website-currency.sh` is likewise dynamic (now vs predecessor tag). `touch-parity`, `ergonomics`, `daily-loop`, `share-line` pin nothing cache-related.

8. Adoption call (contract's call, option A): **adopt `dev/live-channel-proof.py` as-is into git** with mechanical updates only — the pin changes in item 7 and nothing else. No probe logic, no row, no viewport change. Building a second 21-page cold-load leg would duplicate a harness that already ships the exact done-criterion 2 evidence.

9. Constants (single location: the `CONSTANTS` block at the top of `dev/discovery-proof.py`, except where noted): `RED_ANCHOR` c755e24, `EXPECTED_CACHE` 53, `EXPECTED_PRECACHE` 28, `URL_COUNT` 22, `TAGS_PER_PAGE` 7, `OG_TYPE` website, `TWITTER_CARD` summary, `JSONLD_TYPES` WebSite / VideoGame / WebApplication, `ROBOTS_BYTES` 66, `RECOUNT_DAYS` 2026-11-23, 2026-11-28, 2026-11-30, 2026-12-07, 2026-12-16, `RECOUNT_PATHS` `/`, `/games/gavel.html`, `/apps/timer.html`, `*`, `COLD_VISIT_PATH` /games/gavel.html, `GREP_GATE_PATTERN` line contains `cache` and bare `52` under `dev/*.py`, `RUN_BUDGET_S` 600. In `dev/live-channel-proof.py`: `EXPECTED_HUB_VERSION` v0.73.2, `LIVE_BASE` https://flambeee.com (override `--base` for triage only), `NAV_TIMEOUT_MS` 15000 (min 5000, max 60000), `RUN_BUDGET_S` 300 (min 120, max 900).

## BDD scenarios

**Scenario 1: The static exam passes on the candidate tree.**
Given the candidate tree with Stories 235 and 236 applied, when I run `python3 dev/discovery-proof.py`, then it prints one CHECK line per leg S1-S9 with evidence, exits 0 with 0 FAIL and 0 unexpected SKIP, and shows 22/22 pages tagged with 7/7 elements (154/154 instances), robots 66 bytes, sitemap 24 lines / 22 locs set-equal to disk, cache 53 on one line, precache 28, head-only gate 0 violations, pin grep gate 0 matches.

**Scenario 2: The red anchor really is red.**
Given base commit `c755e24` checked out into a temporary worktree, when I run `python3 dev/discovery-proof.py --red-anchor c755e24`, then it exits 2 with at least 7 named findings (missing robots.txt, missing sitemap.xml, canonical 0/22, og: 0/22, twitter:card 0/22, JSON-LD 0/22, cache expectation mismatch), each naming the pre-fix state, and no source line puts the bare token `52` next to the word `cache`.

**Scenario 3: The live site matches the repo after deploy.**
Given the deployed site, when I run `python3 dev/discovery-proof.py --live`, then L1 returns 200 with the exact 66-byte robots body, L2 returns 200 with 22 locs, L3 reads all 7 elements back on 22/22 pages with served head equal to repo head, L4 reads served `CACHE_VERSION = 53` with 28 precache entries, and the run exits 0. A pre-deploy run FAILs with `served != repo` and is expected behavior, not a defect.

**Scenario 4: Every leaf page still cold-loads clean.**
Given `--live --browser` after the deploy, when the adopted 21-page cold-load leg runs, then 21/21 pages PASS with HTTP 200, expected title, anchor, primary control, 0 console errors, 0 page errors, 0 failed requests, hub checks pass, and What's New names v0.73.2 with cache 53.

**Scenario 5: The recount agrees without trusting the script.**
Given a snapshot log and `docs/traffic/page-views.csv`, when I run `--recount --log <snapshot> --csv docs/traffic/page-views.csv`, then the harness's own independent parser (no import from `scripts/`) matches all 22 fixed cells exactly (5 days x 4 paths + 2 negative cells), the `/index.html` row is absent, and no healthcheck-derived count appears.

**Scenario 6: One cold visit proves the counter end to end.**
Given `--live --browser` after the deploy, when the cold-visit leg runs one load of `https://flambeee.com/games/gavel.html`, then the rollup delta for today on that path is exactly 1, the matching nginx line exists, `document.cookie` is empty, and no request leaves the page for any host but `flambeee.com`.

**Scenario 7: No stale cache pin survives.**
Given `dev/` after the cache bump, when the pin grep gate runs as S6, then zero lines match, each of the six harnesses reports an expectation of 53 (and 28 precache), `live-channel-proof.py` expects `HUB_VERSION = "v0.73.2"`, and `site-smoke.py` is verified dynamic with 0 edits.

## Acceptance criteria

- **AC-1.** `dev/discovery-proof.py` exists with legs S1-S9 (static), L1-L7 (live, `--live`), and the red anchor, printing one CHECK line per leg with PASS/FAIL/SKIP and evidence. Exit codes exactly PASS 0 / FAIL 1 / RED 2 / SKIP 3; FAIL dominates SKIP; nothing retries to green.
- **AC-2.** Static thresholds: 22/22 pages tagged (154/154 element checks), 22/22 sitemap locs mapped to disk, robots 66 bytes, sitemap 24 lines, cache 53 on one line, precache 28 entries, pin grep 0 matches, roster files updated 6 (count), `site-smoke.py` edits 0 (count, verified dynamic), `website/` diff limited to the 22 HTML files + `sw.js` + 2 new static files. **3 static runs** on the candidate tree with identical CHECK output each time; static run wall budget under 30 s.
- **AC-3.** Red anchor: `--red-anchor c755e24` exits exactly 2 with >= 7 named findings, each naming the pre-fix state. Anchors are pinned to their own base commits (tint `92f8c2f`, gavel `03b78d2`, empty-hands `f0fec35`, hub-truth `3f18607`, trivet base, discovery `c755e24`); moving the expectation to 53 keeps every anchor red at exit 2. **1 run.**
- **AC-4.** Live thresholds (post-deploy, **2 runs** for the HTTP legs): 22/22 metadata pages 200 with served head == repo head, robots 200 exact body, sitemap 200 with 22 locs, all 22 sitemap URLs 200, served cache 53 with 28 precache entries.
- **AC-5.** Browser leg (**1 green run**, with its own one-retry-on-timeout rule): 21/21 PASS with 0 console errors, 0 page errors, 0 failed requests per page; hub checks pass; What's New names v0.73.2 with cache 53. Per-page navigation timeout 15,000 ms; full `--live --browser` wall budget `RUN_BUDGET_S = 600` (min 120, max 900).
- **AC-6.** Recount leg: fixed cells = 5 days x 4 paths + 2 negative cells = **22 cells**, exact match required, tolerance 0, parser independent of `scripts/`. Cold-visit delta exactly 1.
- **AC-7.** Cache bump bookkeeping: 52 -> 53 (integer delta 1), changed lines in `website/sw.js` = 1, precache delta = 0 entries, roster files updated 6, `site-smoke.py` edits 0, pin grep gate 0 matches in every run, changed lines outside the listed mechanical edits = 0.
- **AC-8.** `dev/live-channel-proof.py` adopted into git with mechanical updates only: `EXPECTED_CACHE` 53, self-check and message updated, the two `cache version 52` check strings updated, `HUB_VERSION = "v0.73.2"`, docstring binding-contract pointer updated to `flambeee-team/design-handoff.md` sections 237.1-237.6. No probe logic, no row, no viewport change.
- **AC-9.** S8 and S9 green: rollup script present with one `CONSTANTS` block, `page-views.csv` present with the exact header and `distinct_dates >= 24`, `page-views.json` label reads "page views ... not visitors"; `flambeee-team/distribution-memo.md` present at <= 40 lines with exactly 3 named channels; `docs/design-decisions/026-session94-measurement-and-discovery.md` present with all 8 required sections.
- **AC-10.** Playwright or Chromium missing: browser legs exit 3 with SKIP naming the missing piece; an HTTP-only fallback is reported as fallback only and never claimed as a browser test (standing rule from Session 93).
- **AC-11.** Pass thresholds overall: static exit 0 with 0 FAIL and 0 unexpected SKIP across 3 runs; red anchor exit 2 with >= 7 named findings; live 22/22 metadata pages, robots/sitemap 200, cache 53 served; browser 21/21 PASS with 0/0/0 errors; recount 22/22 cells exact; cold-visit delta exactly 1; grep gate 0 matches. **Any single miss = not green.**

## Design acceptance criteria (Rook, observable, product/live site, not code)

These are Rook's design acceptance criteria from contract section 237.5, kept separate from the functional criteria above. Rook reviews against these; Scout turns them into test cases.

- Given the merged release on the live site, when I fetch `robots.txt` and `sitemap.xml`, then both return 200 with the exact contract bodies, and every one of the 22 sitemap URLs returns 200.
- Given any of the 22 live pages, when I read its head, then all 7 metadata elements are present with the contracted values and the JSON-LD parses.
- Given a browser profile that used the site before v0.73.2, when I reload the hub, then the worker installs `flambeee-shell-v53`, What's New names v0.73.2 with cache 53, and no stale page or stale meta appears.
- Given a cold load of each of the 21 leaf pages, when each runs, then 21/21 PASS with 0 console errors, 0 page errors, and 0 failed requests.
- Given the rollup CSV and a snapshot of the log, when the recount cells are compared, then all 22 fixed cells match exactly, the `/index.html` row is absent (folded into `/`), and no healthcheck-derived count appears.
- Given one cold visit to `/games/gavel.html`, when the rollup is re-run, then that path's count for today rises by exactly 1, the matching nginx line exists, `document.cookie` stays empty, and no request leaves the page for any host but `flambeee.com`.
- Given `dev/` after the cache bump, when the pin grep gate runs, then zero lines match and each of the six harnesses reports an expectation of 53.

## Edge cases, failure modes, Plan B (binding, from the contract)

- **Static legs run before the website edits land.** Expected: they FAIL with the exact missing items; that is the pre-fix state, not a harness bug. The dev wave reruns after the edits; green is only claimed on the candidate tree.
- **Live legs run before deploy.** They FAIL with `served != repo`. Green run belongs to the release wave after `deploy-website.sh` exits 0. Plan B: if the deploy fails, the legs stay red and the release stays blocked; never point live legs at localhost to get a green.
- **A cache-pin edit breaks an old red anchor.** Moving the expectation to 53 keeps every anchor red at exit 2. Plan B: if an anchor accidentally passes, its expectation was edited wrongly — restore the anchor's own finding list, never weaken the anchor.
- **The pin grep gate trips on its own red-anchor message.** Findings print `!= 53` and the observed value at runtime. If a source line trips the gate, reword the source; do not widen the gate.
- **`site-smoke.py` live check red before deploy.** By design: it compares served vs repo. No edit, no pin change. Plan B: run `site-smoke.py --local` in the dev wave (repo-side) and the full live mode in the release wave.
- **Playwright/Chromium missing.** Browser legs exit 3 with SKIP naming the missing piece; the HTTP-only fallback is reported as fallback only and never claimed as a browser test (standing rule from Session 93).
- **A live page regresses (console error, failed request, layout shift).** FAIL with URL plus first error; release blocked by the ruling's "no release if any of the 21 pages regresses". Plan B: fix the regression in its own commit, re-run the full leg; never drop the failing page from the roster.
- **Recount mismatch.** Exact equality required. Plan B: print both values with the day and path, decide which parser is wrong by hand-counting ~20 lines of the raw log with `grep`/`awk`, fix the wrong side, rerun. Never average, never widen the tolerance.
- **Snapshot missing for `--recount`.** Exit 3 SKIP with the exact snapshot command from 236.1 printed; no recount claim is made without a snapshot.
- **Scope creep into harness rewrites.** Test-only files, zero served bytes; no probe logic, row, viewport, or roster count changes beyond the mechanical pin updates listed in Scope item 7. Anything else in the `dev/` diff is a red.
- **Honest SKIPs stay SKIP** (decision 024 standing rule, carried): do not brute-force them and never manufacture a green.

## Dependencies

- **Sequenced after Stories 235 and 236 in the dev wave** (or the same PR as 235/236 per the collision map). 235 and 236 are independent of each other and run in parallel; 237 verifies both and never imports their code: S1-S5 check 235's artifacts, S8 checks 236's outputs, L6 re-parses the snapshot itself. Green is only claimed on the candidate tree with all of them present.
- **S9 depends on Story 238's two docs files** (`flambeee-team/distribution-memo.md` and decision 026). Both ride the docs PR this half, so S9 goes green only after the parent merges the docs PR; a pre-merge S9 FAIL on those two files is expected, not a defect.
- **Live legs (L1-L7) and `site-smoke.py` live mode run in the release wave** after `scripts/deploy-website.sh` exits 0.
- **Ownership split by directory:** 235 owns `website/`, 236 owns `scripts/flambeee-traffic-rollup.py` and `docs/traffic/`, 237 owns `dev/` and only `dev/`, 238 owns `docs/stories/`, `docs/design-decisions/`, and `flambeee-team/`. `website/sw.js` line 21 is edited by 235 only; 237 only reads it. Story 237 never edits the memo or the decision.
- **The `dev/` cache-pin sweep is the one intentional collision surface** with prior sessions' harnesses (`gavel-proof.py`, `trivet-proof.py`, `empty-hands-proof.py`, `tint-proof.py`, `hub-truth-proof.py`): mechanical number-only updates, listed line by line in Scope item 7, no logic change, closed by the grep gate. The untracked `dev/live-channel-proof.py` (Session 93 leftover, pins cache 52 and `HUB_VERSION = v0.73.1`) is adopted into git here; `dev/proof-logs/*` stays untracked.

## Files touched

- New: `dev/discovery-proof.py`.
- Edited (mechanical pins only): `dev/hub-truth-proof.py`, `dev/tint-proof.py`, `dev/gavel-proof.py`, `dev/trivet-proof.py`, `dev/empty-hands-proof.py`, `dev/live-channel-proof.py` (also adopted into git).
- Not edited: `dev/site-smoke.py`, `scripts/verify-website-currency.sh`, `touch-parity`, `ergonomics`, `daily-loop`, `share-line` (all pin nothing cache-related or are dynamic).
- Evidence: proof logs under `dev/proof-logs/` (one per run, named with the run date).
- No edits to `website/`, `scripts/`, `jobs/`, or any cron path by this story. This story opens no PR and merges nothing.

## Out of scope (explicit)

Forbidden by the jakebot ruling A forbid list, quoted: no edits outside robots.txt, sitemap.xml, canonical/OG/Twitter/JSON-LD meta in the hub and 21 leaves, the counter rollup and its config, and the service worker cache version; no redesign, no copy rewrites, no new pages, no changes to the 15 games or 6 apps; no release if any of the 21 pages regresses; no new containers, services, ports, or public endpoints, no backend; no third-party analytics, tags, or accounts; no client beacon, cookies, fingerprinting, or cross-site tracking, no consent banner.

Harness-specific exclusions: **test-only files, zero served bytes.** No probe logic change, no roster row added or removed, no viewport change, no roster count change beyond the six mechanical pin updates and the `live-channel-proof.py` adoption. No widening of the S6 grep gate to accommodate a source line (reword the source instead). No weakening of any red anchor, ever. No second 21-page cold-load leg (the adopted harness already ships that evidence). No re-run of the settled Session 93 SKIP proofs.

Never in this story: no client beacon, no JS, no cookie, no third-party analytics/tag/account, no new endpoint, no new container, no new port, no backend, no dashboard. No game 16, no FPS/controller work, no Flambeee Apps work. No directory submission, forum post, new account, or paid promotion. No release, tag, deploy, or social post by this story.

## Required proof

`python3 dev/discovery-proof.py` exit 0 on the candidate tree across 3 runs with identical CHECK output (S1-S9 green, 0 FAIL, 0 unexpected SKIP, pin grep 0 matches); `python3 dev/discovery-proof.py --red-anchor c755e24` exit 2 with >= 7 named findings; post-deploy `--live` exit 0 twice (22/22 metadata pages, robots/sitemap 200, cache 53 served) and `--live --browser` exit 0 once (21/21 cold loads, 0/0/0 errors, What's New names v0.73.2 with cache 53); `--recount` matches all 22 fixed cells exactly; cold-visit delta exactly 1. Riven peer-verifies the same states read-only. A genuine miss is a FAIL with the exact URL, day, and reason, never waived.
