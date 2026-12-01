# Story 185: Catalog counts and Apps navigation tell the truth (Session 78, P0b)

**Status:** Ready for development (Session 78, 2026-12-01).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (truth defect on the front door; cut second per the session plan, games-count fix first, then the Apps count).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/index.html` only (About stat row derives Games and Apps counts from the rendered catalog; `Apps` added to the primary nav and the footer pointing at `#apps`; static authored fallback numbers 12 and 6 for no-JS readers). No `sw.js` change by this story. No new file.
**Depends on:** `flambeee-team/design-handoff.md` Story 185 contract (Session 78, Rook); `flambeee-team/session-plan.md` cut order and jakebot binding constraints 1 (counts derive from the manifest, not a string), 4 (Apps in nav and footer at both viewports), and 5 ("0 accounts" is a claim that must be verified); red-anchor base `3f18607`; Story 187 legs A, C, and E as assertions only, never as edits from this story; roadmap Now (Flambeee Apps as second division, CEO-level priority).

## Context

The About stat row tells a first-time visitor the company shipped 6 games while the page renders 12 game cards and 6 app cards, and the Apps division (a CEO-level top priority per the roadmap) is absent from both the primary nav and the footer, reachable only by scrolling. Changing "6" to "12" by hand would fix the symptom and keep the bug: the next card edit would make the number wrong again. The number must come from the catalog itself, and Apps must sit in the navigation beside Games.

## Functional requirements

FR-1 (derived Games count). The About stat row renders a Games number equal to the count of rendered `.game-card` entries in `#games` (12). The number updates only from the rendered DOM (or from a single `CATALOG` registry that also renders both grids; either implementation satisfies the contract per the plan). No hard-coded count string remains in the JS path. A scratch mutation check (one card removed) must flip the stat to 11 with no code edit to the number.

FR-2 (derived Apps count). The About stat row renders an Apps number equal to the count of rendered `.game-card` entries in `#apps` (6), by the same derivation rule as FR-1. Cut order per the plan: keep the games-count fix, then add this Apps count.

FR-3 (verified zero-accounts claim). The `0` in "Accounts required" is rendered only with a static audit behind it (Story 187 leg E). The scan covers `website/**/*.html` and `website/**/*.js` only, excluding `website/games/wordfire-words.js` (a 5-letter dictionary where words such as "login" are game data, not auth code). Flagged markers are structural only: `<form` with an `action` attribute, `<input type="password"`, form posts to a login/signup/auth path, `fetch`/XMLHttpRequest calls to `/auth`, `/login`, `/signup`, `/account`, an `Authorization` header, `document.cookie` writes for a session/token, and `localStorage`/`sessionStorage` keys named token/session/auth (excluding `flambeee-*-plays`, `flambeee-*-best`, `flambeee-*-stats`, `flambeee-*-save`). Not markers: the marketing words "no sign-up" / "No sign-up" / "Accounts required" in hub copy; the wordfire dictionary; game-internal identifiers such as `handleQuestLogInput`. If any real marker is found, the `0` is pulled and the finding is filed as a new issue; no auth redesign happens in this session.

FR-4 (Apps in nav, desktop). The primary nav reads Games, Apps, Why Flambeee, About, GitHub, Bluesky with Apps directly after Games. The Apps link has `href="#apps"`, is visible at V2 1280x800 (rect width > 0 px, height > 0 px), and clicking it scrolls the `#apps` section into view (section top edge within the viewport).

FR-5 (Apps in footer, both viewports). The footer reads Games, Apps, What's New, About, GitHub, Bluesky with Apps directly after Games. The footer Apps link points at the real `#apps` anchor, is visible and tappable at both 375x667 and 1280x800. The mobile hidden-nav rule is preserved: at V1 375x667 the existing `@media (max-width: 720 px)` rule keeps `.nav-links` at `display: none` (rect 0x0) and no nav link is reachable; the footer Apps link is the V1 path, and loading `#apps` directly resolves to the section at V1.

FR-6 (empty-grid guard). If a grid ever renders zero cards (future regression), the stat shows 0 for that division rather than throwing or showing stale text. The page never breaks on an empty grid.

FR-7 (no-JS truth). The static HTML still contains the true numbers as authored fallback text (12 and 6), so a reader with JS disabled sees truth, not the stale 6. Blocked storage / private mode renders identically (the stat path never touches localStorage; no exception, no blank stat).

FR-8 (layout and overflow). At V1 375x667: `.nav-links` rect 0x0, footer shows all six links wrapping without overflow, stat row shows Games 12, Apps 6, Accounts 0 without overflow, document width 375 px. At V2 1280x800: nav shows six links with Apps second, footer six links with Apps second, stat row shows 12/6/0, document width 1280 px. Zero horizontal overflow at both viewports (375/375, 1280/1280). `NAV_BREAKPOINT` 720 px is locked and unchanged. New stat label copy, if any, uses plain words: 0 em dashes, 0 emoji.

## Acceptance criteria (BDD, plain language)

1. Given the hub open with a fresh browser profile on desktop, when I read the About stat row, then it shows 12 games, 6 apps, and 0 accounts required.
2. Given the site team later adds or removes a card in a scratch copy, when the page reloads, then the stat number follows the cards on screen without anyone retyping the number.
3. Given the desktop hub, when I look at the top navigation, then I see an Apps link right after Games, and clicking it takes me to the Apps section.
4. Given the hub on a phone-sized screen where the top nav is hidden by design, when I scroll to the footer, then I see an Apps link and tapping it (or opening the page at the Apps address) takes me to the Apps section.
5. Given a check of the whole site for login or signup machinery, when the scan runs over pages and scripts (skipping only the word game dictionary), then it finds zero account systems and the 0 claim stands.
6. Given the hub on a phone-sized screen and on desktop, when I check the page width, then nothing scrolls sideways on either.

## Design acceptance criteria (from Rook's contract, Story 185 section h, observable only)

- Given the hub loaded with a fresh profile at V2, when the About stat row is read, then it shows Games 12, Apps 6, and Accounts 0.
- Given one game card removed in a scratch copy (mutation check), when the hub reloads, then the Games stat reads 11 without any code edit to the number.
- Given the hub at V2, when the primary nav is read, then it contains an Apps link with `href="#apps"` directly after Games, visible with non-zero rect, and clicking it brings the Apps section into view.
- Given the hub at V1, when the nav is measured, then `.nav-links` is `display: none` with rect 0x0, and the footer Apps link is visible and tapping it (or loading `#apps` directly) reaches the Apps section.
- Given the hub at both viewports, when document width is measured, then it equals viewport width with 0 px horizontal overflow.
- Given the `website/` tree, when scanned for functional auth surfaces (`<form>`, password inputs, login/signup endpoints, session or token auth), then zero markers are found and the `0` claim stands.

## Out of scope

OUT OF SCOPE: no new game, no new app, no FPS content, no daily challenge, no controller work, no GOTW admission, no `GAME_ORDER` change, no reordering, no card content edits, no nav breakpoint change (720 px locked), no new media query, no `CACHE_VERSION` change by this story, no offline fallback (Story 186 owns it), no em dash or emoji in new user-facing copy, no auth redesign if a marker is found (render the two derived counts only and file the finding); #265, #259, #238, #237 stay open and untouched; no change to any `dev/*` proof file, `scripts/public-leg-probe.py`, the poster, or any cron; no version tag, blog, Bluesky stage, website deploy, or release chain by this story.

## Proof required in the dev record

PROOF: stat-vs-DOM comparison at both viewports (Games stat 12 equals the `#games` card count, Apps stat 6 equals the `#apps` card count, Accounts 0 with the scan clean); mutation control log (card removed in scratch, stat reads 11, no number edited); nav link presence, visibility, and click-navigation at V2 plus hidden-nav assertion (rect 0x0) at V1; footer link presence and tap-navigation at both viewports; `#apps` direct-load resolution at V1; document width 375/375 and 1280/1280; auth-scan invocation and its zero-marker result with the exemption list stated; no-JS read of the authored fallback numbers 12 and 6; blocked-storage run with identical stats and no errors.
