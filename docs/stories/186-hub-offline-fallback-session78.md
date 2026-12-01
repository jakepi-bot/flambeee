# Story 186: Offline images fail gracefully, closing #317 (Session 78, P0c)

**Status:** Ready for development (Session 78, 2026-12-01).
**Author:** Quinn, Business Analyst.
**Priority:** P0c (the one offline promise a PWA makes; closes issue #317 inside this scope per the session plan).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/index.html` only (one shared image-fallback path: a single inline data-URI SVG constant plus one error handler wired to every hub image). No image URL changes. No `sw.js` change by this story (`CACHE_VERSION` stays 40, `PRECACHE_URLS` stays 25 entries). No new file.
**Depends on:** `flambeee-team/design-handoff.md` Story 186 contract (Session 78, Rook); `flambeee-team/session-plan.md` scope (issue option b: images stay network-only) and jakebot binding constraint 3 (the fallback is a tested path, not an attribute); red-anchor base `3f18607`; Story 184 (the four new card images inherit the same shared path); Story 187 leg D as assertion only, never as an edit from this story; issue #317 (the Echo Rounds modal screenshot is covered by the same path, which is the #317 fix).

## Context

The one offline promise a PWA makes is the first thing that breaks. Every card image, the About banner, and the modal screenshot are network-only with no error path, so offline the hub shell loads from cache and every image becomes a broken-image icon. Issue #317 is the Echo-modal instance of this general gap. The fix is one shared fallback, not fourteen separate patches: when any hub image fails, it swaps to a small placeholder that lives inside the page itself (no network, no cache needed), marks itself so tests can see the swap happened, and keeps its size so the layout does not jump.

## Functional requirements

FR-1 (sixteen slots, one path). One shared image-fallback path covers all 16 hub `<img>` slots: 12 card images (`img.game-shot`), 1 About banner image (in `.about-visual`), 1 modal screenshot (`#modalScreenshot`), and the 2 brand marks (nav logo `assets/flambeee-32.png` and hero flame `assets/flambeee-128.png`). A future 13th game or 7th app image must inherit the same wiring; the Story 187 harness fails any hub image that lacks it.

FR-2 (deterministic local placeholder). On error each image swaps to one shared inline data-URI SVG constant (`FALLBACK_SVG_BYTES` at most 2,000 bytes, one definition, not fourteen copies of a large blob). Deterministic: the same bytes on every load, every card, every browser. Zero network requests on the error path (`extra_requests_on_error = 0`).

FR-3 (machine-readable marker). The handler sets the exact marker `data-fallback="true"` (`FALLBACK_ATTR` `data-fallback`, `FALLBACK_VALUE` `true`) on the element so the harness can verify the path fired. The existing `alt` text is preserved. Online loads show no marker.

FR-4 (timing and idempotence). The swap happens synchronously in the error handler (`ERROR_TO_SWAP_MS` at most 100 ms from the `error` event to the placeholder `src` being set; no timer, no retry, no second request). The handler runs exactly once per element per failure (`HANDLER_RUNS_PER_ERROR` 1; idempotent guard against double `error` events; a second event is a no-op). No loop is possible (data URIs cannot 404).

FR-5 (no layout jump, no broken icon). Slot geometry is unchanged: card image max-width 220 px with 4/3 slot, modal screenshot full grid cell with 4/3 slot, banner max-width 100%. Card height before error and after fallback differs by at most 2 px (`LAYOUT_SHIFT_PX` at most 2). Never a broken-image icon in any state. Uncaught-error free: a console warning on failure is acceptable, an uncaught error is a FAIL.

FR-6 (modal covered, the #317 fix). Opening any modal with the network blocked follows the same path: `openModal` sets `src` as today, the request fails, the shared handler swaps to the placeholder and sets the marker, and the modal stays fully usable (title, description, rules, stats, Play link all render; close works via button, overlay click, and Escape). The Echo Rounds modal offline is the #317 close. Games with no `GAMES` modal entry keep the Story 181 Plan B guard (`display: none` on the image); that is unchanged and is not a fallback failure.

FR-7 (no cache change). `CACHE_VERSION` stays 40 and `PRECACHE_URLS` stays 25 entries, unchanged list, unchanged by this story. The fallback is inline in `index.html`, so it versions with the shell; the 39-to-40 bump (Story 184) with skipWaiting plus claim moves every client to the new shell on next reload. No separate cache-invalidation path.

FR-8 (accepted limits). Offline with no JS shows native broken icons (all hub enhancements need JS; the authored alt text still reads truthfully). Stale cached shell serves old behavior until the new shell activates (unchanged behavior). Offline first visit with nothing cached keeps the existing 503 plain-text response (unchanged, out of scope). Blocked storage behaves identically (the path touches no storage). Slow network holds slot geometry via aspect-ratio with no added timeout; the handler acts only on actual failure.

## Acceptance criteria (BDD, plain language)

1. Given the hub open normally online on desktop, when I look at every picture on the page, then all 16 load normally with no fallback marks and no broken icons.
2. Given the hub loaded with the network genuinely blocked, when the page comes up from its saved copy, then every card picture shows the built-in placeholder, no broken-image icon appears anywhere, and no card changes height by more than a hair.
3. Given the hub offline on a phone-sized screen, when I look at the About banner, then it shows the placeholder and the stat row still shows the true counts.
4. Given the hub offline, when I open the Echo Rounds details, then I see its title, description, rules, stats row, Play link, and the placeholder picture instead of a broken icon (this is the #317 fix).
5. Given a picture forced to fail in a scratch copy (renamed file), when the page loads online, then only that slot shows the placeholder while everything else loads normally.
6. Given a failing picture whose error signal fires twice, when the handler runs, then it swaps once, never loops, and makes no extra network request.

## Design acceptance criteria (from Rook's contract, Story 186 section h, observable only)

- Given the hub online at V2, when every image is inspected, then all 16 slots show loaded images with no `data-fallback` marker and no broken-image icon.
- Given the hub with network genuinely blocked at V2, when the page loads from the service-worker cache, then all 16 image slots show the placeholder with `data-fallback="true"` (12 cards, banner, modal and 2 brand marks), zero broken-image icons appear, and each card height is within 2 px of its online height.
- Given the hub offline at V1, when the About banner is inspected, then it shows the placeholder with the marker and the stat row still reads the true counts.
- Given the hub offline at either viewport, when the Echo Rounds modal is opened, then the modal shows title, description, six rules, stats row, Play link and the placeholder screenshot with the marker (this is the #317 close).
- Given a hub image forced to 404 in a scratch copy (renamed file), when the page loads online, then that slot shows the placeholder with the marker while all other slots load normally.
- Given a failing image, when its `error` event fires twice, then the handler runs once, no loop occurs, and no additional network request is issued.

## Out of scope

OUT OF SCOPE: no image URL changes, no precache-list change (stays 25 entries), no `CACHE_VERSION` change by this story, no new user control, no timeout added for slow networks, no no-JS error handling, no offline-first-visit behavior change, no new game, no new app, no FPS content, no daily challenge, no controller work, no GOTW admission, no `GAME_ORDER` change, no reordering, no em dash or emoji in new user-facing copy; if the shared handler cannot cover the modal screenshot in-session, the same one-line guard is attached inside `openModal` where `src` is assigned (Plan B), never a second placeholder constant; if neither works, #317 stays open and this story ships nothing rather than an untested attribute; #265, #259, #238, #237 stay open and untouched; no change to any `dev/*` proof file, `scripts/public-leg-probe.py`, the poster, or any cron; no version tag, blog, Bluesky stage, website deploy, or release chain by this story.

## Proof required in the dev record

PROOF: online regression at both viewports (16/16 loaded, 0 markers, 0 broken icons); blocked-network leg at both viewports with the block proven first (a direct image fetch must fail before the page loads), then 12/12 card markers plus banner plus modal markers observed, 0 broken-image icons, per-card height delta at most 2 px, 0 page errors, document width still equal to viewport width; modal-offline leg at both viewports (Echo modal fully usable with placeholder plus marker, all three close paths); forced-404 scratch leg (1 marker, rest normal); double-`error` leg (1 swap, 0 extra requests, no loop); single-definition check (one shared constant at most 2,000 bytes); `sw.js` untouched diff (`CACHE_VERSION` 40, precache 25). A DOM attribute existing without the blocked-network proof is not a pass.
