# Story 221: TRIVET run entry and result persistence (Session 89, P0)

**Status:** Ready for development (Session 89, 2026-12-12).
**Author:** Quinn, Business Analyst.
**Priority:** P0 (user-visible; the retention-loop defect. If the guard cannot be proven live by the dev cutoff, Plan B applies: revert to Session 88 bytes, no tag, honest no-build summary).
**Assigned to:** **Riven**, sole code owner.
**Files touched:** `website/games/trivet.html`, `website/sw.js`. No other files. Zero changes to the hub, any other game file, any harness, or any market artifact.
**Depends on:** `flambeee-team/design-handoff.md` Session 89 contract (Rook, binding, sections 1 through 12, including the section 12 parent amendment that supersedes edge case 8); `flambeee-team/session-plan.md` scope decision and cut order; Story 222 (proof floor, Kai, green run required before merge); Story 223 (amendment record, Quinn, rides the docs PR).

## Context

v0.72.0 shipped TRIVET 24 hours ago with a defect in its only retention loop. The Session 88 contract said, in the transition table, "END | press HOLD or Space or Enter, or tap Again | CARRY round 1, fresh run seed", and in the notes, "A zero-length hold (down and up within one frame) is a legal set-down". A tap on Again therefore played round 1 at t near 0 and scored it (Session 88 review finding 1, repro total 31 on round 1). The jakebot ruling for Session 89 (2026-12-12 01:15-01:16 CST) is binding and quoted in the parts that matter:

> Ruling: B. Quality day, patch release v0.72.1. No fifteenth game today.

> Reasoning: four releases in five days with zero demand means game 15 adds cache weight, not value, while the game you shipped 24 hours ago has a defect in its only retention loop. The Again-tap eating round 1 is not non-blocking whatever the review labeled it: a timing game whose replay button breaks the first round fails at the exact moment a player decides to stay.

This story implements the two contract amendments with exact numbers. Nothing else in the game moves.

## Functional requirements

FR-1 (files, exact). Exactly two files change. `website/games/trivet.html` gains the run-entry guard (Amendment 1) and result-line persistence (Amendment 2) plus the single new CONFIG row `ARM_MS`. `website/sw.js` changes on exactly one line: `CACHE_VERSION` 49 to 50. `PRECACHE_URLS` stays byte-identical at 27 entries with `'./games/trivet.html'` last, after tint. `git diff --stat` for this story shows only these two files.

FR-2 (run-entry guard, Amendment 1, exact). A run-entry gesture is any of: HOLD press (pointerdown), field press (pointerdown), Start tap at TITLE (pointerdown or click), Again tap at END (pointerdown or click), Space keydown with `e.repeat` false, Enter keydown at TITLE or END. From TITLE or END the gesture opens a fresh run (seed drawn, five phi0 drawn, total 0, zero set-downs) and lands at READY round 1 with the guard pending. The gesture does NOT latch CARRY and does NOT settle round 1 by itself.

- Cancel path: if the matching release (pointerup with the latch id, Space keyup, Enter keyup, click completion) arrives with elapsed hold time t less than G (`G = ARM_MS / 1000` s, 0.150 s at default), the release is consumed by the guard and records nothing. Resulting state: READY round 1, total 0, completed length 0, tray at rest, no sway, no set-down line. The round is intact and the player times round 1 deliberately with a later fresh press.
- Play path: if the gesture is still held when t reaches G, round 1 goes live as CARRY round 1 with pressT backdated to the original press (sway clock started at t = 0, phi0 as drawn at run start). Its later release settles normally with real elapsed hold time t, scoring `scoreFor(x(t))` exactly as any in-run hold.
- The guard consumes exactly one release (the matching release id) on the cancel path. It never produces a set-down, never advances roundIdx, never touches total.
- Pointer: the press carries the pointer id (or `'click'` fallback). Only the matching release id resolves the guard. A wrong-id release is ignored with zero set-downs and the guard stays pending (or stays latched if G already passed).
- Touch: touch pointerdown opens the same guard; a tap (down plus up under about 120 ms) cancels; a held touch past ARM_MS plays. No second control, no gesture shape beyond held time.
- Space: Space keydown (`e.repeat` false) opens the guard; Space keyup before ARM_MS cancels to READY round 1; Space still held at ARM_MS plays round 1 live and its keyup settles with real t. Space keydown with `e.repeat` true never opens or reopens anything.
- Enter: Enter keydown at TITLE or END opens the guard; Enter keyup before ARM_MS cancels to READY round 1; Enter still held at ARM_MS plays. Enter taps outside TITLE and END do nothing (unchanged).
- Zero-length holds begun inside a run stay legal and unchanged: a fresh press that begins inside READY (down and up within one frame) latches CARRY and settles at near-start phase with exactly one set-down, exactly as Session 88 specified. The guard never applies to a press that begins inside READY, except for the double-tap window below.
- Guard release arriving after the round already settled by MAX_HOLD: reachable only via the play path (held past G, latched, held to 8.0 s). Forced slip fires once at x(MAX_HOLD) with the slip line plus the scored line; the late release finds no latch and is ignored. Exactly one set-down.
- Keyup after the guard already cancelled: a second or duplicate keyup with no latch is ignored (existing rule). State stays READY round 1, total 0, zero set-downs. No double arm, no phantom set-down.
- A tap on Again that lands inside the 600 ms settle lock is input like any other during the lock: ignored, never queues a run, never queues a set-down. The lock runs its course, the advance fires once, the next READY arms normally.

FR-3 (double-tap rule, parent amendment section 12, exact). The run-entry guard window covers the whole entry gesture, not just its first release. While the run is in READY round 1 and less than `ARM_MS` has elapsed since the run-opening press, any new press is ignored: no latch, no set-down, no state change. The same `ARM_MS` value is used; there is no second constant. A press that begins at or after `ARM_MS` from the run-opening press is a normal in-run press and behaves exactly as the READY-row rule says (zero-length holds remain legal there). Worked numbers at defaults: tap Again at t = 0 with release at t = 0.08 s cancels to READY total 0; a second tap at t = 0.12 s is inside the 0.150 s window and is ignored; a press at t = 0.20 s latches round 1 and, if held 0.9 s, settles with real timing. A deliberate 200 ms hold of Again still plays (acceptance criterion 4). This rule supersedes the Session 88 review behavior where a rapid second tap settled round 1 at near-start phase; that behavior is the defect jakebot ruled on and must not ship.

FR-4 (result-line persistence, Amendment 2, exact). Existing elements only: `#result-line` (per-round line) and `#slipline` (slip line). No new element.

- After a set-down, `#result-line` shows the round line (per-round scored line or MISS_LINE) through SETTLE or DROPSETTLE, through the next READY, and into the next CARRY, until the next set-down replaces it.
- Replacement rule: the next set-down overwrites `#result-line` with its own line. Exactly one per-round line is ever visible; history never accumulates outside END.
- The 600 ms settle lock expiring, the advance to READY, and the latch of the next CARRY do NOT clear `#result-line`. Clearing on advance (the Session 88 behavior) is superseded.
- `#result-line` is cleared only by a new run (a TITLE or END run-entry gesture opens READY with the prior-run line preserved until the first set-down of the new run replaces it, or blank if the player has not set one down yet; boot TITLE is blank) and by the END render (END shows the five lines in `#history` plus the verdict, `#result-line` blank, unchanged).
- Slip line: once fired by a forced slip (t reached MAX_HOLD), `#slipline` persists for the rest of the run through every later READY, CARRY, SETTLE, and the END screen path, until a new run clears it. It survives the 600 ms lock (the Session 88 clear-on-advance for the slip line is superseded). It is cleared only by startRun (new run) and by boot. A run with no slip never shows it.
- END history is unchanged: all five per-round lines in order in `#history` plus the verdict line. Persistence changes nothing at END.

FR-5 (tuning table, exact; single file location `website/games/trivet.html`, CONFIG block at top of script; devs change numbers only there).

| Name | Default | Min | Max | Unit and notes | Wave rule |
|---|---|---|---|---|---|
| ARM_MS | 150 | 80 | 250 | ms, run-entry guard threshold (NEW, Amendment 1) | NEW row, only tunable row in this wave |
| ROUNDS | 5 | 3 | 8 | count of trays per run | byte-identical |
| FREQ | 0.5 | 0.3 | 0.8 | Hz, sway frequency; period 2.0 s at default so crossings come every 1.0 s | byte-identical |
| A0 | 90 | 60 | 120 | px, sway amplitude at press | byte-identical |
| GROW | 12 | 6 | 24 | px/s, amplitude growth while held (the cost of waiting) | byte-identical |
| AMAX | 150 | 120 | 180 | px, amplitude cap; stays below FIELD_HALF | byte-identical |
| WOB | 6 | 0 | 12 | px, deterministic wobble amplitude bound | byte-identical |
| DROP_X | 130 | 100 | 160 | px, miss threshold from center | byte-identical |
| FIELD_HALF | 160 | 160 | 160 | px, frozen clamp on tray travel | byte-identical |
| MAX_HOLD | 8.0 | 5.0 | 12.0 | s, grip slip auto-release | byte-identical |
| SETTLE_MS | 600 | 300 | 1200 | ms, input lock after set-down | byte-identical |
| SCORE_MAX | 100 | 100 | 100 | pts per round, frozen by the formula | byte-identical |
| HOLD_MIN_PX | 44 | 44 | 44 | px, short-axis floor of the HOLD control | byte-identical |

Timing argument for ARM_MS 150 (contract section 3, binding here): a tap is under about 120 ms; a deliberate hold is over about 400 ms; the acceptance bar includes a 200 ms hold that must play. Default 150 sits cleanly between the tap band and the deliberate band with margin on both sides (about 30 ms above a fast tap, about 50 ms below the must-play 200 ms probe). Min 80 stays above single-frame jitter and click bounce so a real tap still cancels. Max 250 stays below the deliberate band so no genuine pickup is ever swallowed. Devs tune only inside 80 to 250 and only in CONFIG.

Geometry sanity at defaults (unchanged): AMAX 150 < FIELD_HALF 160, so the clamp binds only via wobble overshoot (150 + 6 = 156, still inside). DROP_X 130 < AMAX 150, so late holds can genuinely miss.

FR-6 (copy, exact and unchanged). Every string below is byte-exact ASCII as shipped in Session 88 (verified against `website/games/trivet.html` on main). No em dashes, no heavy emoji. No copy string moves in this story.

- Per-round scored line: `Set down {signed} px from center. {pts} pts.` via fmtSigned (example: `Set down +9 px from center. 93 pts.`).
- Miss line: `Clatter. Missed the trivet. 0 pts.`
- Slip line: `Grip slipped at 8.0 s. The tray went down where it was.`
- Round line: `Tray N of 5. Total T.` (example: `Tray 1 of 5. Total 0.`)
- Verdict: `You set 5 trays for {total} of 500.` (example: `You set 5 trays for 487 of 500.`)
- Slip warning: `Grip slipping. Let go now.`
- TITLE copy: `TRIVET. Hold the hot tray. Let go over the center.` plus instruct `Press and hold to pick up the tray. Let go to set it down.`
- TITLE extra lines (Session 89 scope item 6, recorded no change): tagline `Five hot trays. One steady hand.` and hint `Hold the button or Space, let go over the center. Five trays, no saves.` Both were verified accurate in the Session 88 review. Expected outcome is recorded, no change, and any copy change needs Palette approval. This story changes neither line.

FR-7 (persistence, network, probe surface, exact). Zero localStorage, zero sessionStorage, zero IndexedDB, zero cookie access: no read, no write, no key, same as Session 88. Zero network requests after load: no fetch, no XHR, no beacon, no socket, no external URL. The `window.__trivet` probe shape may only grow: the existing keys (`version`, `config`, `state`, `round`, `total`, `pos`, `phi`, `seed`, `rounds`, `xAt`, `expert`) all stay with their current behavior (read-only except the pure expert helper); new keys may be added but nothing existing is removed or retyped.

FR-8 (layout and targets, exact). Zero horizontal overflow (scrollWidth equals viewport width, 0 px) at 375x667 and 320x568 in every state (TITLE, READY, CARRY, SETTLE, DROPSETTLE, END). HOLD, Start, and Again each measure a short axis of at least 44 px at 375x667 and 320x568. CSS floors do not move today: HOLD floor 56 (`button.action` min-height 56, Session 88 measured HOLD box 351x56 at 375x667 and 296x568 at 320x568, short axis 56), Start and Again floor 44 (`button.action.secondary` min-height 44). No floor moves, no visual polish; visual direction belongs to Palette.

## Acceptance criteria (BDD)

1. Given END with a finished run, when Again is tapped (down and up under ARM_MS), then the run arms at READY round 1 with total 0 and zero set-downs, and a later real 0.9 s hold settles round 1 with points.
2. Given END, when HOLD is pressed and held past ARM_MS, then round 1 is live from the press (CARRY) and its release settles normally with real elapsed hold time.
3. Given TITLE, when Start is tapped (down and up under ARM_MS), then the run arms at READY round 1 with total 0 and zero set-downs, identical to the Again tap.
4. Given END, when HOLD is held for 200 ms then released, then round 1 settles with real 200 ms timing (the guard must not swallow it).
5. Given END, when Again is tapped at t = 0 (release 0.08 s) and tapped again at t = 0.12 s, then both taps record nothing (READY round 1, total 0, zero set-downs); when a third press begins at t = 0.20 s and holds 0.9 s, then it settles round 1 with real timing.
6. Given TITLE at 1280x800, when Space is tapped then held, then the tap arms READY round 1 with total 0 and the held press plays round 1, matching touch parity.
7. Given any set-down, when 2 s have passed (past the 600 ms lock), then the per-round line is still readable, and it is still readable during the next round CARRY until the next set-down replaces it.
8. Given the next set-down, when it lands, then `#result-line` shows the new round line and only the new round line.
9. Given a forced slip, when the 600 ms lock has passed, then the slip line is still visible and stays visible for the rest of the run.
10. Given a full run, when END renders, then history still lists exactly five per-round lines plus the verdict naming the total out of 500.
11. Given any play path, when storage is inspected with storage blocked, then zero storage keys exist and reload boots TITLE with total 0.
12. Given TITLE, READY, CARRY, SETTLE, DROPSETTLE, and END at 375x667 and 320x568, when scrollWidth is read, then overflow is 0 px in every state at both viewports.
13. Given HOLD, Start, and Again at 375x667 and 320x568, when each rect is measured, then every short axis is at least 44 px and the numbers are recorded.
14. Given the shipped file, when it is scanned for storage and network, then there is zero localStorage, sessionStorage, IndexedDB, and cookie access and zero post-load network requests.
15. Given the shipped file, when the CONFIG block and scoring formula are scanned, then ARM_MS reads 150 inside 80 to 250 and every other constant and the formula are byte-identical to Session 88.

## Failure modes (each fails this story)

Any localStorage, sessionStorage, IndexedDB, or cookie access. One run-entry press producing a set-down before ARM_MS. A second finger or auto-repeat event changing the count or total. A guard release leaking a partial total. A tap on Again during the 600 ms lock queuing a run or a set-down. A release with the wrong pointer id settling. scrollWidth overflow above 0 px at 375x667 or 320x568 in any state. Any measured short axis (HOLD, Start, Again) under 44 px at either phone viewport. Auto-repeat Space starting a latch. Any post-load network request. Any scoring-constant byte move (FREQ, A0, GROW, AMAX, WOB, DROP_X, FIELD_HALF, MAX_HOLD, SETTLE_MS, SCORE_MAX). Any copy string byte move.

## Design acceptance criteria (from Rook's contract, section 9, plus section 12)

- Scenario: Again tap. Given END with a finished run, when Again is tapped (down and up under ARM_MS), then the run arms at READY round 1 with total 0 and zero set-downs, and a later real 0.9 s hold settles round 1 with points.
- Scenario: Hold plays. Given END, when HOLD is pressed and held past ARM_MS, then round 1 is live from the press (CARRY) and its release settles normally with real elapsed hold time.
- Scenario: Start tap. Given TITLE, when Start is tapped (down and up under ARM_MS), then the run arms at READY round 1 with total 0 and zero set-downs, identical to the Again tap.
- Scenario: 200 ms hold. Given END, when HOLD is held for 200 ms then released, then round 1 settles with real 200 ms timing.
- Scenario: Double tap. Given Again tapped twice inside ARM_MS of the run-opening press, when both releases land, then zero set-downs and total 0; a press at or after ARM_MS latches normally.
- Scenario: Persistence. Given any set-down, when 2 s have passed, then the per-round line is still readable, and it stays readable into the next CARRY until replaced.
- Scenario: Slip persistence. Given a forced slip, when the lock has passed, then the slip line stays visible for the rest of the run.
- Scenario: END history. Given a full run, when END renders, then history lists exactly five per-round lines plus the verdict.

## Out of scope

OUT OF SCOPE: no game 15, no new app; no scoring, timing, layout, or copy change beyond the two amendments (all copy strings byte-identical, TITLE extra lines recorded no change); no new DOM element (`#result-line` and `#slipline` are already in layout with min-heights); no second control, mode, storage, or network; no CSS floor move (HOLD 56, Start and Again 44); no probe key removal (shape may only grow); no hub, hero, card, `GAME_ORDER`, or `DAILY_ORDER` change; no version tag, blog, Bluesky stage, deploy, or release chain by this story; no `#237` or `#238` fix work (they close as dead in the release wave, no code).

## Proof required in the dev record

PROOF: full green Story 222 run on the integration tree (this story never merges without it): run-entry tap from END and from TITLE each leave READY with zero set-downs and total 0 and then a real hold scores; a gesture held past ARM_MS settles; double tap records nothing and a press at or after ARM_MS latches; per-round line present at READY plus 200 ms, READY plus 2000 ms, and during the next CARRY, replaced by the next set-down; slip line present after the lock and for the rest of the run; pointercancel one set-down; second finger no change in both release orders; tab-hidden clock frozen with `document.hidden` proven first; Space repeat exactly 5 set-downs per run; cache 50 with precache 27; zero storage keys; overflow 0 px at both viewports; HOLD, Start, and Again short axes recorded at least 44 px at both viewports.
