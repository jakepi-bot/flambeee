# Story 187: Hub truth proof harness (Session 78, P1)

**Status:** Ready for development (Session 78, 2026-12-01).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (the deliverable per jakebot binding constraint 7; it is what stops 6-vs-12 from walking back in).
**Assigned to:** **Kai**, sole code owner.
**Files touched:** new `dev/hub-truth-proof.py` only. Zero website bytes: no change to `website/`, `scripts/`, `docs/ember-*.json`, or any file other than the harness itself.
**Depends on:** `flambeee-team/design-handoff.md` Story 187 contract (Session 78, Rook); `flambeee-team/session-plan.md` scope and all seven jakebot binding constraints as assertions; red-anchor base `3f18607`; Stories 184, 185, and 186 as assertions, never as edits from this story; Story 152 exit discipline (PASS 0 / FAIL 1 / RED 2 / SKIP 3); Story 161 port ownership (busy port refuses before spawn, never kills other processes).

## Context

Every defect in this session (stale 6, glyph cards, missing Apps nav, broken offline images) already shipped once past review. Without a committed proof, 6-vs-12 walks back in with the next card edit. This story builds the harness that proves the hub tells the truth on every run and fails red on the base build. The harness is the deliverable, not the screenshots. It changes no website byte; it only reads the served hub and the repo tree.

## Functional requirements

FR-1 (zero website bytes). This story changes no file under `website/` and no file outside the harness. The harness repeats expected numbers for assertion (`GAMES_EXPECTED` 12, `APPS_EXPECTED` 6); the normative values live in the hub and the contract. On drift the harness fails and the hub wins; the fix lands in the hub, never in a harness-side fork of the numbers.

FR-2 (leg A, catalog counts). Parse the served hub DOM: count `.game-card` in `#games` (expect 12) and in `#apps` (expect 6); read the About stats; assert the Games stat equals the `#games` count and the Apps stat equals the `#apps` count. Also assert every card name, description, Play href, and order match the base registry, so the count cannot pass on renamed cards.

FR-3 (leg B, twelve real screenshots). Assert 12 `<img class="game-shot">` in `#games`, each with non-empty alt (`alt_empty = 0` across all 12), `naturalWidth > 0` at both viewports, and 0 `.game-icon` in `#games`, modulo named open flags that must match the handoff's open list exactly. Any glyph for an unlisted slug is a FAIL, not an open.

FR-4 (leg C, Apps navigation). Assert one `#apps` anchor exists; the nav carries one `href="#apps"` link (visible with non-zero rect at V2 1280x800, present with the hidden-nav rule intact at V1 375x667); the footer carries one `href="#apps"` link (visible and resolving at both viewports); clicking nav Apps at V2 and footer Apps at V1 brings the Apps section into view (section top within one viewport); document width equals viewport width at both viewports (overflow 0 px).

FR-5 (leg D, offline fallback, the red leg). With the network genuinely blocked at the request layer (never HTTP-cache warm reads alone), load the hub from the service-worker cache and assert all 16 hub image slots fired the fallback (12 card images plus the About banner, the modal screenshot and the 2 brand marks: `data-fallback="true"`, placeholder `currentSrc`, no broken-image icon, card height within 2 px of online). Open the Echo modal offline and assert the modal placeholder plus marker. Zero page errors. On base `3f18607` this leg must fail (broken images, no markers); after the fix it must pass. The leg first proves the block (a direct image fetch fails) and clears the browser cache before load, so a green run cannot come from warm cache; it activates the fresh worker (reload until `CACHE_VERSION` 40 serves) before asserting.

FR-6 (leg E, account-surface scan). Static scan of `website/**/*.html` and `website/**/*.js` only, excluding `website/games/wordfire-words.js` (a 5-letter dictionary where words such as "login" are game data, not auth code). Flag only structural auth markers: `<form` with an `action` attribute, `<input type="password"`, form posts to a login/signup/auth path, `fetch`/XMLHttpRequest calls to `/auth`, `/login`, `/signup`, `/account`, an `Authorization` header, `document.cookie` writes for a session/token, and `localStorage`/`sessionStorage` keys named token/session/auth (excluding `flambeee-*-plays`, `flambeee-*-best`, `flambeee-*-stats`, `flambeee-*-save`). Exempt (not markers): the marketing words "no sign-up" / "No sign-up" / "Accounts required"; the wordfire dictionary; game-internal identifiers such as `handleQuestLogInput`. Assert zero (`auth_markers = 0`). Any new structural hit outside the exemption list is a FAIL that pulls the `0` claim; send the pattern back to Quinn rather than widening the exemption list silently.

FR-7 (red anchor). `--red-anchor` against base `3f18607` (`RED_ANCHOR_BASE`, exact) runs legs A through D expecting RED: exit 2 naming exactly four findings (`red_findings = 4`): the stale "6 Games shipped", the six glyph cards, the missing Apps nav (and footer) link, and the absent fallback. A red run that names fewer or different findings is itself a FAIL (the anchor proves the harness sees what today is broken).

FR-8 (exit discipline and operability). Exit codes: 0 PASS (all legs pass), 1 FAIL (any leg fails; FAIL dominates SKIP), 2 RED (red-anchor mismatch, only in `--red-anchor` mode), 3 SKIP (Playwright absent or every leg skipped). Playwright absent prints a loud `PLAYWRIGHT-MISSING` line, executes zero probes, and exits 3; a missing driver is never green. `--viewport` narrowing prints `SKIPPED: <leg> (reason: --viewport)` per skipped leg; a single-viewport run cannot claim full PASS; exit 3 only when everything is skipped, else FAIL dominates. Serve port busy refuses loudly before spawn with the exact busy-port line, exit 1, spawns nothing, kills nothing. Harness budget: full run completes in at most 300 s wall clock on the build box (`RUN_BUDGET_S` 300, range 60 to 600). Exact viewports only: V1 375x667 and V2 1280x800, no resizing mid-leg.

FR-9 (mutation sensitivity). Removing one card in scratch must flip leg A to FAIL (the stat no longer matches the DOM); renaming one Play href in scratch must flip leg A to FAIL naming the mismatched card. If a mutation stays green, the harness is lying and the story is not done. Both mutation controls are part of sign-off.

FR-10 (Plan B). If request-layer blocking proves unworkable, serve the hub with image routes stubbed to 404 at the local server (same observable: every image `error` fires, shell intact); the base run must still go red and the fixed run green. If the modal-offline leg cannot run headless, run it headed once with the same assertions and record the headed transcript as the artifact; do not drop the leg.

## Acceptance criteria (BDD, plain language)

1. Given the fixed site with the test browser installed, when the proof program runs unflagged, then every check passes (counts, pictures, navigation, offline pictures, account scan) and it exits 0.
2. Given the pre-session site version `3f18607`, when the proof program runs in red-anchor mode, then it exits 2 and names exactly four old defects: the stale 6, the six icon cards, the missing Apps links, and the missing picture fallback.
3. Given a scratch copy with one card removed, when the count check runs, then it fails (the program trusts the cards on screen, not a typed number).
4. Given a scratch copy with one Play link renamed, when the count check runs, then it fails and names the mismatched card.
5. Given a machine without the test browser, when the proof program runs, then it says loudly that the browser is missing, runs zero checks, and exits 3.
6. Given the fixed site with the network genuinely blocked, when the offline check runs on phone and desktop sizes, then all 16 hub pictures (12 cards, the About banner, the modal picture and the 2 brand marks) show the fallback mark, with zero broken icons and zero page errors.

## Design acceptance criteria (from Rook's contract, Story 187 section h, observable only)

- Given the harness run against the fixed tree at both viewports, when all legs complete, then the exit code is 0 with legs A through E all PASS.
- Given the harness run with `--red-anchor` against base `3f18607`, when it completes, then the exit code is 2 naming the stale "6 Games shipped", the six glyph cards, the missing Apps nav and footer links, and the absent fallback.
- Given a scratch tree with one card removed, when leg A runs, then it FAILS (the harness trusts the DOM, not a string).
- Given a scratch tree with one Play href renamed, when leg A runs, then it FAILS naming the mismatched card.
- Given the box without Playwright, when the harness runs, then it prints the loud missing-driver line, executes zero probes, and exits 3.
- Given the fixed tree with network genuinely blocked, when leg D runs at both viewports, then all 16 hub image slots fire the fallback (12 card markers plus banner, modal and 2 brand-mark markers), with zero page errors and zero broken-image icons.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to `website/`, `scripts/`, `docs/ember-*.json`, or any file other than the harness); no new game, no new app, no FPS content, no daily challenge, no controller work, no GOTW admission, no `GAME_ORDER` change, no reordering, no card, nav, fallback, or copy edits from this story; no change to `dev/echo-fps-proof.py`, `dev/echo-touch-proof.py`, `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron; no version tag, blog, Bluesky stage, website deploy, or release chain by this story; narrowing flags never turn a skip into a pass.

## Proof required in the dev record

PROOF: full unflagged run log with exit code 0 (legs A through E all PASS at both viewports); `--red-anchor` run log against base `3f18607` exiting 2 naming exactly the four findings; both mutation-control logs (card removed flips leg A to FAIL, href renamed flips leg A to FAIL naming the card); no-Playwright refusal log (loud line, zero probes, exit 3); offline leg evidence (block proven by a failed direct fetch, cache cleared, fresh worker active at `CACHE_VERSION` 40, marker counts per viewport, height deltas at most 2 px, 0 page errors, 0 broken icons); auth-scan invocation with the exemption list and its zero-marker result; wall-clock time at or under 300 s. Full suite shape: 6 browser runs for legs A/B/C at both viewports, 4 for leg D plus modal at both viewports, 1 static scan, 1 red anchor, 2 mutation controls.
