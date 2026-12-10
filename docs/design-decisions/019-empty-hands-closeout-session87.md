# 019 - EMPTY HANDS close-out, Session 87 (2026-12-10)

Date: 2026-12-10. Session: 87. Status: accepted.
Stories: 214, 215, 216. Design contract: flambeee-team/design-handoff.md, Stories 214 and 215.
Supersedes nothing. Follows decision 013 (served-byte change is a release artifact, so this wave cuts v0.71.0) and decision 018 (red is never a status).

## Context

Issue #265 has been open 19 days, filed 2026-11-21, the longest-carried open issue. Six of its ten items shipped on v0.55.0 and the partial close was recorded in a comment, but the issue was never closed. What remains is two instrument items, one decision, and the EMPTY HANDS coin tap target measured 26x52 in Session 81 and carried in every release note since v0.63.0 as a LAYOUT-BOUND exception. Session 87 closes all of it in one wave: one PR, one bump 47 to 48, release v0.71.0.

## Item ledger (10 items, exact)

Shipped on v0.55.0 (Session 68, Story 151 and proof work): items 1, 3, 4, 5, 7, 8.

- 1: BUST title copy, `OUT OF COINS` at purse 0 and `PURSE SHORT` otherwise.
- 3: dead `turn` variable removed.
- 4: Ctrl+A modifier guard.
- 5: deal-reset comment.
- 7: harness skip flags loud, one SKIPPED line per flag, exit 3 distinct.
- 8: loud key/click fallback, never debug-gated.

Shipping today in v0.71.0 (Stories 214 and 215): items 6, 9, 10, plus the coin geometry.

- 6: `accepts(seed, level)` RangeError guard for level below 1 or non-integer, clamp above 6, harness asserts 6 of 6 throws and 6 of 6 lengths.
- 9: structural no-waiting check with the `dev/fixtures/wait-rename-evasion.html` fixture; the old `WAITING_WORDS` scan demoted to ADVISORY, never deleted.
- 10: 8 board page versus mirror cross check on R 4000, 4001, 5000, 6000, 7000, 8000, 9000, 9001, all four fields, both viewports.
- Coin geometry: every `.coin` short axis at least 44 px at 375x667 and 320x568, wrap geometry, arbitration, one gesture one gift, zero overflow.

Decided, not fixed: item 2. See below.

## Decision: item 2 disposition

No telemetry exists, so no tuning action is possible or allowed. Clearer onboarding copy is the only permitted response, never silent slack.

Rationale: without play data past level 4 there is no measured findability gap to tune against, and silent slack (quietly loosening levels) would trade an unmeasured complaint for an unmeasured dilution. The honest move is words on the page, not numbers in the config. `N_PER_LEVEL`, `SLACK_PER_LEVEL`, `VMIN`, `VMAX`, the DP, and scoring stay byte-identical.

## Decision: coin geometry

Wrap is primary. Paged ends is fallback only.

Binding arithmetic: 12 coins at 44 px plus 11 gaps of 2 px is 12*44 + 11*2 = 528 + 22 = 550 px against a 343 px row, so one row cannot hold the floor. 7 per row is 7*44 + 6*2 = 308 + 12 = 320 px, fits 343 px with 23 px spare. At a 320 px viewport with a 288 px content box, 6 per row is 6*44 + 5*2 = 264 + 10 = 274 px, fits 288 px with 14 px spare. Capacity is floor((343 + 2) / (44 + 2)) = 7 at full width and floor((288 + 2) / 46) = 6 at 288 px. A 12 coin board lays out 7 plus 5 at 343 px and 6 plus 6 at 288 px. The `.end` class, not the visual line, defines ends. If wrapping fails arbitration or overflow in proof, the fallback keeps 44 px coins and pages at most 7 per page (6 at 288 px) with a non gifting pager; that path costs a new story because paging changes the first five minutes.

Frozen pixels: glyph text, font-size 0.85rem, font-weight 700, colors, 1 px borders, border-radius 13 px, gap 2 px, row max-width 343 px. Allowed moves: coin width 26 px to 44 px, flex-wrap nowrap to wrap, row height growth.

## Issue close-note text

Quinn drafts, the release wave posts after the merge and the green proof run:

> Closing #265 after the v0.71.0 merge and the green proof run. Shipped on v0.55.0: items 1 (BUST titles), 3 (dead turn variable), 4 (Ctrl+A modifier guard), 5 (deal-reset comment), 7 (loud skip flags), 8 (loud key/click fallback). Shipping today in v0.71.0: item 6 (accepts RangeError guard), item 9 (structural no-waiting check with rename-evasion fixture), item 10 (8 board page versus mirror cross check), plus the EMPTY HANDS coin tap target at 44 px with wrap geometry. Item 2 (L4 plus human findability) is decided, not fixed: no telemetry exists, so no tuning action; clearer onboarding copy is the only permitted response, never silent slack.

The issue closes only after the merge and the green proof run, in the release wave, not in the docs PR.

## Code impact

None by this record. The wave touches `website/games/empty-hands.html`, `website/sw.js` (one line 47 to 48), `dev/empty-hands-proof.py`, `dev/ergonomics-proof.py` roster move if needed, `dev/fixtures/wait-rename-evasion.html`, story files, and release artifacts. Per decision 018 any red blocks the cut.

Citations: `flambeee-team/session-plan.md` (Session 87) and `flambeee-team/design-handoff.md` (Session 87, Rook, binding).
