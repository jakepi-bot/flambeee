# Story 178: honest daily block on the hub (Session 76, P0b)

**Status:** Ready for development (Session 76, 2026-11-29).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (the surface; cut first and entire per the cut order).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/index.html` only (Play today module + DAILY_ORDER). Same PR and same single cache bump as 177 (`website/sw.js` `CACHE_VERSION` 37 to 38, one line, precache byte-identical). No other files. GOTW and `GAME_ORDER` byte-identical.
**Depends on:** `flambeee-team/design-handoff.md` Section 2 (Session 76) and session-plan.md cut order; jakebot ruling B (session 76 daily-loop upgrade).

## Context

The hub's Play today surface is factually incomplete: `DAILY_ORDER` holds exactly two entries (Cinder daily quest and Wordfire daily word), rotates one per day, and hides on an empty slot, while TRACE ships as one frame per UTC day and is not named there. This story turns the single rotating card into a daily list that names all three daily modes with their real cadence, TRACE included, carrying today's day number computed the same way the TRACE page computes it.

## Functional requirements

FR-1 (three rows, fixed order). The Play today module becomes a daily list of exactly three rows, in this fixed order: Cinder, Wordfire, TRACE. Each row: name, one-line description, Play link. The block renders all three every UTC day (no rotation).
FR-2 (exact row copy, normative). Row 1: name `Cinder daily quest`, desc `A new quest every UTC day. Fight, earn, and bank the bonus.`, link `games/cinder.html`. Row 2: name `Wordfire daily word`, desc `One word a day. Guess it and keep your streak alive.`, link `games/wordfire.html`. Row 3: name `TRACE daily frame`, desc `Day {D}: one frame per UTC day. Draw the walls, then walk out.`, link `games/trace.html`. Row copy lives only in DAILY_ORDER; no second copy of names or descs elsewhere on the page.
FR-3 (day formula). `{D}` = `Math.floor(Date.now() / 86400000)` (86400000 ms/day), the identical expression the TRACE page pins as `todayD`. Row 3's number therefore equals the TRACE page's Day label for any visitor on the same UTC day. A one-day mismatch across a midnight navigation is expected and matches the TRACE run-pin rule (177/Section 1.1).
FR-4 (copy budgets). Row name at most 24 chars; row desc at most 72 chars (the TRACE desc's `{D}` counts 5). Plain ASCII so chars = graphemes. If the block overflows at 375x667, shorten desc copy first (TRACE desc first except the day number is never cut); touching the game grid or GOTW layout is out of scope.
FR-5 (empty-list hide rule). The block stays hidden only if the list is empty (missing element, malformed entry, or no resolvable Play link), same graceful-degrade rule as today; one bad link drops that row and the other two still render; the page never throws. No new storage, no network, no modal, no `GAME_ORDER` change, GOTW untouched.
FR-6 (layout constraints). Rows stack vertically. At 375x667: no horizontal overflow (`scrollWidth - innerWidth` = 0) and no element that the old single-card block kept above the fold is pushed below it. At 1280x800 the surrounding structure is unchanged. Overflow or fold-push is a blocking defect, fixed by shortening copy, not by restyling the page.
FR-7 (cache bump). Same PR and same single cache bump as 177: `website/sw.js` `CACHE_VERSION` 37 to 38, exactly one line, precache entries byte-identical.

## Acceptance criteria (BDD, contract-verbatim where numbers/copy are concerned)

1. Given the hub loaded on any UTC day, when the Play today block renders, then it shows `Cinder daily quest`, `Wordfire daily word`, and `TRACE daily frame`, and each row has a Play link to its game page (`games/cinder.html`, `games/wordfire.html`, `games/trace.html`).
2. Given the hub and the TRACE page loaded the same UTC day, when the TRACE row desc and the TRACE page Day label are compared, then the hub TRACE day number equals the page Day label.
3. Given a 375x667 viewport, when the hub renders, then the daily block shows no horizontal overflow and no element the old block kept above the fold is pushed below it.
4. Given a 1280x800 viewport, when the hub renders, then the surrounding structure is unchanged.
5. Given zero resolvable daily rows, when the hub renders, then the block hides and the rest of the page renders normally.
6. Given each row's name and desc, when measured, then every name is at most 24 chars and every desc at most 72 chars.

## Out of scope

OUT OF SCOPE: no new storage, no network, no modal, no `GAME_ORDER` change, GOTW untouched and byte-identical; no website visual redesign and no CSS outside the Play today block; no change to the three game pages; no change to `dev/site-smoke.py`, `dev/trace-proof.py`, `scripts/public-leg-probe.py`, the poster, or any cron.

## Proof required in the dev record

PROOF: hub renders all three rows with exact names/descs/links at 1280x800 and 375x667; TRACE day number equals the TRACE page Day label on the same UTC day; zero horizontal overflow at both viewports with no fold-push at 375x667; empty-list case hides cleanly; `CACHE_VERSION` 38 on both sides.

## Notes

Normative source is contract Section 2 (2.1 states/transitions with exact row copy, 2.2 formulas/units, 2.3 tuning table, 2.4 edge cases, 2.5 Plan B, 2.6 BDD, 2.7 determinism rationale) with reading choice 3 at the top (hub TRACE row carries `Day {D}` inside its description).
Plan B: if three rows cannot fit 375x667 without overflow or fold-push, shorten descriptions (TRACE desc first, day number never cut) down to bare verbs; if still over, cut row descriptions to link-only rows rather than touching grid or GOTW layout.
Cut order: this story first and entire; it never carries 177 or 179 bytes. Same PR and same single cache bump as 177.
