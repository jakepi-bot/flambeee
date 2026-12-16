# Story 232: Cold-browser live channel test of all 15 games and 6 apps (Session 93, P0 tooling/ops)

**Status:** Ready for the dev wave (Session 93, 2026-12-16).
**Author:** Quinn (Business Analyst), from Rook's binding demand-channel contract.
**Priority:** P0, tooling/ops (zero website bytes).
**Assigned to:** Kai (builds and runs the harness). **Riven** peer-verifies the same states read-only.
**Base commit:** `5d60916` (Session 92 cleanup merge of #272; HEAD == origin/main).
**Design contract:** `flambeee-team/design-handoff.md`, Session 93, Story 232 sections 232.1 through 232.6 (Rook, binding; the contract wins on reasons, commands, counts, and thresholds).
**Session plan:** `flambeee-team/session-plan.md`, Session 93 (2026-12-16), demand-channel verification day.
**Latest release:** v0.73.1 stays latest. No release is cut by this story.

## Summary

A non-technical reader can think of this story as a health check on the live site. A fresh browser with no memory of previous visits opens each of the 21 product pages on https://flambeee.com (15 games, 6 apps), checks that each page loads, looks right, and logs no errors, then checks that every link on the hub and apps index works. Kai builds a new deterministic Playwright harness (`dev/live-channel-proof.py`) that does this the same way every run. The green run is always against the live host. No file under `website/` is touched.

## Scope

1. New file `dev/live-channel-proof.py`. Default base URL is `https://flambeee.com`, never localhost, unless a `--base` override is passed for triage only. The green run is always against the live host.
2. Per-page state machine: COLD (fresh browser context, cache bypassed, zero stored state) to LOADED (HTTP 200 with content-type text/html and document.title equal to the expected title in the row) to ANCHORED (heading marker and primary control/probe from the row present, visible, nonzero size) to QUIET (zero console errors, zero page errors, zero failed requests observed during load) to PASS. Any miss at any step ends FAIL with the exact URL plus the first failing reason.
3. Audit-level states: PASS (21/21 PASS, hub checks PASS, link sweep 0 failures, exit 0), FAIL (any page FAIL, any hub check FAIL, any dead link, exit 1), RED (harness self-check fixture fails, exit 2, reserved), SKIP (Playwright or Chromium unavailable in the dev environment, exit 3, honest SKIP with the missing piece named; fall back to HTTP-only probes with the limitation written down, never claimed as a browser test).
4. Exact commands: `python3 dev/live-channel-proof.py` (green run, base defaults to `https://flambeee.com`); `python3 dev/live-channel-proof.py --base https://flambeee.com` (explicit equivalent); `python3 dev/live-channel-proof.py --pages gavel.html,trivet.html` (subset triage only; a subset run is never the green run).
5. Evidence outputs: per-item PASS/FAIL table (21 rows, one per leaf page) written to `dev-results.md`, plus a raw evidence log under `dev/proof-logs/` (one file per run, named with the run date).

## Checklist rows (binding, from the contract)

Games (15). Expected title is the verbatim `<title>` content shipped in each file. Heading marker is the shipped `<h1>` where one exists; three game pages ship no `<h1>` (2048, minesweeper, wordfire) and use the title plus the board anchor instead. Primary control/probe is the element the harness asserts present, visible, and nonzero size.

| # | Page URL | Expected title | Heading/anchor marker | Primary control or probe to assert |
|---|---|---|---|---|
| 1 | `/games/2048.html` | `Flambeee 2048` | No h1 ships; anchor is `#grid` | `#grid` present, visible, nonzero size |
| 2 | `/games/afterglow.html` | `Afterglow - memory in the dark \| Flambeee` | h1 Afterglow | canvas `#board` plus start button present |
| 3 | `/games/cinder.html` | `Cinder - A BBS-style Text RPG \| Flambeee` | h1 CINDER | input `#promptInput` present |
| 4 | `/games/echo-rounds.html` | `Echo Rounds \| Flambeee` | h1 ECHO ROUNDS | canvas present plus START button in normal flow |
| 5 | `/games/empty-hands.html` | `Empty Hands \| Flambeee` | h1 EMPTY HANDS | `#screen` present with at least one button inside |
| 6 | `/games/gavel.html` | `GAVEL \| Flambeee` | h1 GAVEL | `#screen` plus BID and PASS buttons plus bid stepper present |
| 7 | `/games/lightfare.html` | `LIGHTFARE \| Flambeee` | h1 LIGHTFARE | `#board` maze present, visible, nonzero size |
| 8 | `/games/minesweeper.html` | `Flambeee Minesweeper` (emoji prefix ships) | No h1 ships; anchor is `#board` | `#board` present plus difficulty buttons, Flag Mode, Reset present |
| 9 | `/games/saltline.html` | `Saltline \| Flambeee` | h1 SALTLINE | `#screen` present (PUSH control appears in RUN) |
| 10 | `/games/simon.html` | `Flambeee Simon` (emoji prefix ships) | h1 Flambeee Simon (emoji prefix ships) | `.game-board` with exactly 4 `.pad` children |
| 11 | `/games/tint.html` | `TINT \| Flambeee` | h1 TINT | `#screen` present with buttons (RGB sliders path) |
| 12 | `/games/trace.html` | `TRACE \| Flambeee` | h1 TRACE | `#screen` present plus canvas present |
| 13 | `/games/trivet.html` | `TRIVET \| Flambeee` | h1 TRIVET | `#screen` TITLE plus HOLD button present |
| 14 | `/games/typewreck.html` | `Typewreck \| Flambeee` | h1 TYPEWRECK | canvas present |
| 15 | `/games/wordfire.html` | `Wordfire` (emoji prefix and dash suffix ship) | No h1 ships; anchor is `#board` | `#board` present plus `.key` keyboard present |

Apps (6). Each app page asserts its `<title>`, its `<h1>`, and its primary input/control pair.

| # | Page URL | Expected title | Heading marker | Primary control to assert |
|---|---|---|---|---|
| 16 | `/apps/index.html` | `Day Pad \| Flambeee Apps` | h1 Day Pad | `#noteInput` plus `#noteSave` present |
| 17 | `/apps/timer.html` | `Timer \| Flambeee Apps` | h1 Timer | `#minutesInput` present |
| 18 | `/apps/tally.html` | `Tally \| Flambeee Apps` | h1 Tally | `#nameInput` plus `#plusBtn` present |
| 19 | `/apps/dice.html` | `Dice \| Flambeee Apps` | h1 Dice | `#sidesInput` plus `#rollBtn` present |
| 20 | `/apps/coin.html` | `Coin Flip \| Flambeee Apps` | h1 Coin Flip | `#callInput` plus `#flipBtn` present |
| 21 | `/apps/convert.html` | `Convert \| Flambeee Apps` | h1 Convert | `#amountInput` plus `#convertBtn` present |

Hub checks (all against `https://flambeee.com/`, exact):

- H1/hero: page contains "zero friction" in the h1 and the paragraph "Fifteen games, one arcade. All free, all in your browser."
- Game cards: exactly 15 `.game-card` entries in the games grid with Play hrefs covering all 15 game slugs above, in shipped order (wordfire, minesweeper, simon, 2048, cinder, afterglow, echo-rounds, typewreck, saltline, empty-hands, lightfare, trace, tint, trivet, gavel).
- App cards: exactly 6 `.game-card` entries in the apps grid (Day Pad, Timer, Tally, Dice, Coin Flip, Convert) with Open hrefs to apps/index, timer, tally, dice, coin, convert.
- What is New names v0.73.1 with cache version 52 stated.
- Service worker: served `/sw.js` reads `CACHE_VERSION = 52` and `PRECACHE_URLS` holds exactly 28 entries.
- Served index sha matches the repo `website/index.html` sha (proves the deployed copy is the repo copy).

Dead-link sweep: every distinct internal href (`games/*.html`, `apps/*.html`) found in `website/index.html` and `website/apps/index.html` resolves HTTP 200 on the live host. Pass is 0 failures out of N found; N is counted at runtime and printed, not hardcoded.

## BDD scenarios

**Scenario 1: All 21 leaf pages cold-load clean.**
Given a fresh browser context with cache bypassed, when each of the 21 leaf URLs is cold-loaded on flambeee.com, then each page returns HTTP 200, shows its expected title, shows its heading/anchor marker, and exposes its primary control, with 21/21 rows PASS.

**Scenario 2: Zero noise on every page.**
Given each loaded page, when its console, page-error, and request-failure taps are read, then every page shows 0 console errors, 0 page errors, and 0 failed requests.

**Scenario 3: Hub copy and structure intact.**
Given the live hub page, when its copy and structure are read, then the hero names fifteen games, 15 game cards and 6 app cards resolve, What is New names v0.73.1, and the served sw.js reads cache 52 with 28 precache entries.

**Scenario 4: No dead links.**
Given every internal href in the hub and apps index, when each is fetched on the live host, then all resolve HTTP 200 with 0 dead links.

**Scenario 5: Evidence recorded and peer-verified.**
Given the dev output, when dev-results.md and the proof-logs evidence file are read, then the 21-row table plus hub and link results are present with exact URLs and first-error text on any FAIL; and Riven has peer-verified the same states read-only.

## Acceptance criteria

- **AC-1.** 21/21 leaf pages PASS with HTTP status exactly 200, title match 1/1, marker 1/1, control 1/1, console errors 0, page errors 0, failed requests 0 per page. Threshold: 21/21, 0 FAIL allowed.
- **AC-2.** Hub checks PASS: hero copy exact, 15 game cards (count) plus 6 app cards (count) exact, What is New names v0.73.1, `CACHE_VERSION` 52 (integer, exact), precache 28 entries (count, exact), served index sha equals repo sha.
- **AC-3.** Dead-link sweep: 0 failures out of N found (N counted at runtime and printed, not hardcoded).
- **AC-4.** Overall green is exit 0 with all of the above. Exit codes: 0 PASS, 1 FAIL, 2 RED, 3 SKIP. Threshold for green: exit 0 with 21/21 PASS, hub checks PASS, link sweep 0 failures.
- **AC-5.** Retry allowance: at most 1 retry per page on navigation timeout only; console errors, page errors, anchor misses, and failed requests get 0 retries. Per-page navigation timeout 15,000 ms; HTTP fetch timeout 15 s; full-run wall budget 300 s for 21 cold loads.
- **AC-6.** Tuning constants live in exactly one place: `dev/live-channel-proof.py` (new file): BASE_URL `https://flambeee.com`, NAV_TIMEOUT_MS 15000 (min 5000, max 60000), HTTP_TIMEOUT_S 15 (min 5, max 60), RUN_BUDGET_S 300 (min 120, max 600), desktop viewport 1280x800 (fixed), EXPECTED_PAGES 21, EXPECTED_GAMES 15, EXPECTED_APPS 6, EXPECTED_GAME_CARDS 15, EXPECTED_APP_CARDS 6, EXPECTED_CACHE 52, EXPECTED_PRECACHE 28, fresh context per page true, cache bypass true, MAX_NAV_RETRIES 1 (timeout path only).
- **AC-7.** Evidence: dev-results.md holds the 21-row per-item table; `dev/proof-logs/` holds one raw evidence file per run named with the run date. No edits to `website/` by this story.

## Plan B (binding, from the contract)

- If a live page fails to boot, logs a console or page error, or shows a failed request: record an exact FAIL with URL plus first error text. Never retry to green. Only an actual break may be edited, and then only the break.
- If the live host is unreachable (DNS failure, TLS failure, non-200 on the hub): the harness exits 1 with the leg named (DNS/TLS/HTTP). The finding says the host is down plainly with the evidence. No infrastructure edits.
- If Playwright or Chromium is missing: harness exits 3 with SKIP naming the missing piece (import failed, launch failed). Report it; do not claim a browser test ran. Plan B is HTTP-only probes (status 200 per page plus hub/link checks) with the limitation written down in dev-results.md; the browser legs stay unclaimed.
- If a flaky single navigation timeout occurs: exactly one retry on timeout-labeled failures only; the retry is printed. A second timeout is FAIL. Console errors, anchor misses, and failed requests never retry.
- If robots.txt or sitemap.xml 404s, or canonical/OG tags or analytics are missing: these are Story 233 findings, not Story 232 failures. The harness does not FAIL on them and no website edit follows from them today.
- If a deploy lands mid-run and the served sw.js version moves off 52 mid-run: mark the run VOID, record both versions, and re-run once on the settled host.

## Dependencies

None within the session. Story 232 and Story 233 are independent and run in parallel in the dev wave. Story 233's finding may cite Story 232's live-test results if available; if not, it states its own inspected facts independently.

## Files touched

- New: `dev/live-channel-proof.py` (the harness; all tuning constants live here and nowhere else).
- New evidence: `dev-results.md` (per-item table), `dev/proof-logs/` (one raw log per run).
- No edits to `website/`, `scripts/`, or config by this story. This story opens no PR and merges nothing.

## Out of scope (explicit)

No game 16. No FPS work, no controller work, no Phase 1. No opening Flambeee Apps. No release, no version bump. No new dashboard or analytics build. No refactors, no doc or tooling cleanup. No edits to the 15 games or 6 apps unless the live test finds an actual break, and then only the break. robots.txt/sitemap.xml 404, missing canonical/OG tags, and missing analytics are findings for Story 233, never failures or fixes here.

## Required proof

`python3 dev/live-channel-proof.py` exit 0 on merged main: 21/21 live pages PASS, zero console errors, zero page errors, zero failed requests, all internal hub/apps links 200, hub checks PASS, per-item output recorded. A genuine live failure is a FAIL with exact URL and error, never waived. Riven peer-verifies the same states read-only.
