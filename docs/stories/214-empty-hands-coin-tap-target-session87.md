# Story 214: EMPTY HANDS coin tap target (Session 87, P0 user-visible)

**Status:** Ready for development, Session 87, 2026-12-10.
**Author:** Quinn, Business Analyst.
**Priority:** P0 user-visible (cut order first: 214 before 215a, 215c, 215b; never ship the bump without 214).
**Assigned to:** **Riven** (website/games/empty-hands.html), **Kai** (dev/empty-hands-proof.py legs).
**Files touched:** `website/games/empty-hands.html` (CSS geometry plus input guard if missing), `dev/empty-hands-proof.py` (new coin rect, arbitration, double-fire, overflow legs), `website/sw.js` (`CACHE_VERSION` 47 to 48, exactly one line, shared with 215), `dev/ergonomics-proof.py` (roster move EMPTY HANDS coins LAYOUT-BOUND to TRUE-44 if needed).
**Depends on:** `flambeee-team/design-handoff.md` Story 214 contract (Session 87, Rook, binding); `flambeee-team/session-plan.md` jakebot binding constraints 1 through 8 (scope lock, one bump, one gesture one gift, harness flag discipline, 44 px floor, file list, bump rules, proof floor).

## Context

EMPTY HANDS coins measure 26 px wide by 52 px tall today, short axis 26 px, 18 px under the 44 px touch floor. That shortfall is the only user-facing item tied to issue #265 and it has ridden every release note since v0.63.0 as a LAYOUT-BOUND exception. This story makes every coin reach the floor by geometry only: fixed coin width 44 px, wrap the row, prove that taps land on the right coin and that one gesture spends exactly one gift. No rule change, no tuning change, no art change.

## Exact copy (frozen, do not paraphrase)

BUST titles shipped in Session 68, Story 151, and stay byte-exact:

- purse 0: `OUT OF COINS`
- purse above 0 with no affordable end: `PURSE SHORT`

No third title. No new user-facing string is introduced by this story. WIN keeps `ROW CLEAR`. If a pager or any new label is ever needed, that is Plan B, a new story, and Quinn quotes the string from the plan or the issue only.

## Functional requirements

FR-1 (hit floor, exact). Every `.coin` button measures min(rect.width, rect.height) >= 44 px at 375x667 and at 320x568, measured with `getBoundingClientRect` in a real touch context (`has_touch true`, `maxTouchPoints` above 0 asserted and printed). 24 of 24 rects pass: 12 coins per board times 2 viewports.

FR-2 (sprite frozen, exact). Unchanged pixels: the number glyph text, font-size 0.85rem, font-weight 700, font-family inherit, text colors (#9aa7d8 base, #ffd97a on .end, #8a6a6a on .poor), backgrounds (#0a0d15 base, #1d2a1f on .end, #1a1e2b on .poor), border 1 px solid (#2a3350 base, #ffd97a on .end, #5a3a3a on .poor), border-radius 13 px, gap 2 px, row max-width 343 px. Geometry that may change: `.coin` width 26 px to 44 px, `.coin` min-height to 44 px, `#row` flex-wrap nowrap to wrap, `#row` min-height 52 px to auto growth, `#row` height and page scroll extent. Any drift in the frozen list fails as an art change.

FR-3 (approved geometry, exact). `#row` flex-wrap nowrap to wrap is the approved change. Fixed values: coinW 44 px, gap 2 px, rowMax 343 px. Capacity per visual line is floor((343 + 2) / (44 + 2)) = floor(345 / 46) = 7 coins at full width. At 320x568 the content box is 288 px, so floor((288 + 2) / 46) = floor(290 / 46) = 6 coins. Layout per level at 343 px: 8 is 7 plus 1, 9 is 7 plus 2, 10 is 7 plus 3, 11 is 7 plus 4, 12 is 7 plus 5. At 288 px: 8 is 6 plus 2, 9 is 6 plus 3, 10 is 6 plus 4, 11 is 6 plus 5, 12 is 6 plus 6.

FR-4 (binding arithmetic, exact). 12 coins at 44 px plus 11 gaps of 2 px is 12*44 + 11*2 = 528 + 22 = 550 px against a 343 px row, so one row cannot hold the floor. 7 per row is 7*44 + 6*2 = 308 + 12 = 320 px, fits 343 px with 23 px spare. At a 320 px viewport with a 288 px content box, 6 per row is 6*44 + 5*2 = 264 + 10 = 274 px, fits 288 px with 14 px spare. Conclusion: wrapping is required.

FR-5 (tap arbitration, exact). A tap at the center of coin i hits exactly coin i. End tap: exactly that coin leaves, row length drops by 1, exactly one gift cost leaves the purse. Middle tap on a board with at least 3 coins: ignored plus 1, purse unchanged, row length unchanged, msg cleared. Neighbor steal count is 0. Harness taps the center of every coin in turn on a fresh 12 coin deal per viewport: 12 of 12 correct, 24 taps total across both viewports.

FR-6 (one gesture one gift, exact). One `pointerdown` plus one `click` on the same coin in one gesture removes exactly one coin. Gift count per gesture is 1. The second event is a no op. Gift timing: GIFT_ANIM_MS 120 ms, SHRINK_ANIM_MS 120 ms, total per gift under 300 ms, input lockout at most 120 ms. Rapid double tap inside 120 ms lands the second event in the animating lockout, 1 gift total.

FR-7 (ends, exact). Only end coins carry `.end` and only in RUN. Middle coins never carry `.end`. The `.end` class marks exactly 2 nodes when n is 2 or more, exactly 1 node when n is 1, 0 nodes outside RUN. In a wrapped block the left end is row index 0 and the right end is row index n minus 1 in DOM order and reading order. The `.end` class, not the visual line, defines ends. An 8 coin board at 375x667 wraps 7 plus 1 and the lone coin on visual row 2 is still the right end when it is row index n minus 1.

FR-8 (keyboard, exact). Left and A always give row index 0, Right and D always give row index n minus 1, in every wrap layout. Single coin left (n is 1): Left and Right both map to index 0. Tab order follows coin index 0 to n minus 1. aria-label stays `Coin` plus value (for example Coin 5). No new label string.

FR-9 (overflow, exact). scrollWidth minus innerWidth is 0 px at both viewports in all of TITLE, RUN, WIN, BUST. 8 of 8 state viewport pairs read 0 px. Tap on the 2 px gap between coins: no coin hit, 0 gifts, must not steal a neighbor.

FR-10 (cache, exact). One `sw.js` line, `CACHE_VERSION` 47 to 48, shared with 215, exactly once across the wave. `PRECACHE_URLS` stays 26 entries. The grep gate `grep -rn "CACHE_VERSION" dev/ | grep -n 47` returns nothing after the bump. A second bump for the same wave fails release hygiene.

FR-11 (Plan B fallback only). If wrapping fails arbitration or overflow in proof, the fallback is paged ends, not smaller coins: keep 44 px coins, keep gap 2 px, keep row max 343 px, show at most 7 coins per visual page at 343 px (6 at 288 px) with a non gifting pager that preserves DOM order, keep Left and Right mapped to true row ends. Pager arithmetic: pages = ceil(n / 7) at 343 px, ceil(n / 6) at 288 px; for n is 12 that is 2 pages at both viewports. Plan B costs one extra design review and a new story because paging changes the first five minutes. Wrapping is primary because it needs no new control and no new string. If Plan B is taken, 214 does not ship until Quinn writes the pager states and the arbitration leg passes on paged rows. Plan B never redefines PASS and never lowers the 44 px floor.

## Acceptance criteria (BDD)

```gherkin
Given a 12 coin board at 375x667 with touch emulation on, when every .coin rect is measured, then each short axis is at least 44 px.
Given a 12 coin board at 320x568 with touch emulation on, when every .coin rect is measured, then each short axis is at least 44 px.
Given a RUN board at either viewport, when a tap lands at the center of the left end coin, then exactly that coin leaves, row length drops by 1, and exactly one gift cost leaves the purse.
Given a RUN board at either viewport, when a tap lands at the center of the right end coin, then exactly that coin leaves, row length drops by 1, and exactly one gift cost leaves the purse.
Given a RUN board with at least 3 coins, when the center of every coin is tapped in turn on a fresh 12 coin deal, then each end tap gifts the tapped end and each middle tap changes neither purse nor row length.
Given one gesture firing one pointerdown plus one click on the same end coin, when the board settles, then row length drops by exactly 1 and purse drops by exactly one cost.
Given TITLE, RUN, WIN, and BUST at 375x667 and 320x568, when scrollWidth is read, then overflow is 0 px in all 8 states.
Given a wrapped two row block in RUN, when the DOM is read, then exactly the first node and the last node in reading order carry .end and no middle node does.
Given Left or A pressed in a wrapped block, when the gift resolves, then row index 0 leaves; given Right or D pressed, then row index n minus 1 leaves.
Given the merged wave, when sw.js is diffed, then CACHE_VERSION moves 47 to 48 on one line and PRECACHE_URLS stays 26.
```

## Files in scope

`website/games/empty-hands.html` (CSS geometry only plus input guard if missing), `dev/empty-hands-proof.py` (new rect, arbitration, end tap, double-fire, overflow legs), `website/sw.js` (one line 47 to 48), `dev/ergonomics-proof.py` (roster move LAYOUT-BOUND to TRUE-44 with measured numbers only).

## Out of scope

No rule, tuning, level count, or art change. `N_PER_LEVEL` [8, 9, 10, 11, 12, 12], `SLACK_PER_LEVEL` [3, 2, 1, 0, 0, 0], `VMIN` 1, `VMAX` 9, the DP and the scoring formula stay byte-identical. No new game, no hub hero, no `GAME_ORDER`, no `DAILY_ORDER`, no modal. No issue other than #265. No stale PR merges. No version tag, blog, roadmap, What's New, post, deploy, or release chain by this story (the release wave owns v0.71.0).

## Proof required in the dev record

PROOF: `dev/empty-hands-proof.py` exit 0 with short axis at least 44 px on 24 of 24 rects, arbitration 12 of 12 per board with 0 neighbor steals, end taps 2 of 2 per viewport with exactly 1 coin and 1 cost each, double fire 1 of 1 gestures yielding exactly 1 gift per viewport, overflow 0 px in 8 of 8 pairs, `.end` count 2 of 2 on every RUN board with n at least 2, console errors 0, post load network requests 0; `dev/site-smoke.py --local` exit 0, 20 pages, cache 48; `dev/hub-truth-proof.py` exit 0 with cache 48; `dev/ergonomics-proof.py` TRUE-44 with numbers; red anchor on the pre-change tree exits 2 naming coin width 26 and the missing arbitration and guard legs; logs pasted.
