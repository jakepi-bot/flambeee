# 021 - TRIVET run entry and result persistence (Session 89, 2026-12-12)

Date: 2026-12-12. Session: 89. Status: accepted.
Stories: 221, 222, 223. Design contract: flambeee-team/design-handoff.md, Session 89 (Rook, binding, sections 1 through 12).
Supersedes: the Session 88 transition rows "END | press HOLD or Space or Enter, or tap Again | CARRY round 1, fresh run seed" and "TITLE | press HOLD (pointerdown) or Space keydown (no repeat) or tap Start | CARRY round 1", and the Session 88 note "Zero-length hold (down and up within one frame) is a legal set-down", as quoted in contract section 2a. Forward-corrected by Amendment 1 (run-entry guard), Amendment 2 (result-line persistence), and the section 12 parent amendment that supersedes edge case 8. Nothing is silently rewritten.
Follows the Session 89 jakebot ruling 2026-12-12 01:15-01:16 CST (quality day, patch v0.72.1, no fifteenth game) and the standing correction recorded in flambeee-team/session-plan.md.

## Context

Session 88 shipped TRIVET (game 14, v0.72.0, 2026-12-11) with a defect in its only retention loop. The Session 88 contract said a tap on Again at END plays round 1 at t near 0 and scores it, and the Session 88 review labeled that finding non-blocking. Session 89 opened as a quality day because of that defect: one consult, 01:15-01:16 CST, question A (new game 15) versus B (quality day clearing the TRIVET non-blocking findings and carried ergonomics debt, patch release) versus C (something else). The ruling picked B and named the defect directly:

> Ruling: B. Quality day, patch release v0.72.1. No fifteenth game today.

> Reasoning: four releases in five days with zero demand means game 15 adds cache weight, not value, while the game you shipped 24 hours ago has a defect in its only retention loop. The Again-tap eating round 1 is not non-blocking whatever the review labeled it: a timing game whose replay button breaks the first round fails at the exact moment a player decides to stay.

Scope order from the session plan, binding: (1) the Again-tap fix proven live, (2) settle-lock visibility for slip and per-round lines, (3) the four harness-only seams proven against the real handlers, (4) the mirror-42 log-format nit, (5) the 44 px target measures on the settle-lock UI, (6) the two extra TITLE lines only if items 1 through 5 are green. Release wave: v0.72.1, full proof suite green, close #237 and #238 on the way through as dead (`src/` retired in Session 57).

## The defect

The Session 88 rows treated every press at TITLE or END as a pickup press: latch CARRY round 1 immediately, start the sway clock at t = 0, settle on release. A tap (down and up within one frame, near-zero hold) therefore settled round 1 at near-start phase and scored it; the Session 88 review repro put total 31 on round 1, then READY round 2 after 600 ms. The player asked for a replay and received a scored round they never chose to play. The review called it non-blocking. The ruling overrules the label: the replay control is the retention loop, and a retention loop that punishes the first tap after the decision to stay is a ship-blocking defect wherever it was filed.

## Amendment 1: the run-entry guard

A gesture that opens a run (from TITLE or END: HOLD press, field press, Start tap, Again tap, Space keydown with `e.repeat` false, Enter keydown) never settles round 1. Naming: ARM_MS, in milliseconds, integer, single CONFIG location `website/games/trivet.html`, CONFIG block at top of script. Default 150. Min 80. Max 250. Let t be elapsed hold time in seconds from the run-entry press and G = ARM_MS / 1000 s (0.150 s at default). Release with t less than G is consumed by the guard and records nothing: READY round 1, total 0, zero set-downs, tray at rest. A gesture still held at t reaching G plays round 1 live from the press with pressT backdated, and its release settles normally with real elapsed hold time.

Timing argument for 150: a tap is under about 120 ms; a deliberate hold is over about 400 ms; the Session 89 acceptance bar includes a 200 ms hold that must play. Default 150 sits cleanly between the tap band and the deliberate band with margin on both sides (about 30 ms above a fast tap, about 50 ms below the must-play 200 ms probe). Min 80 stays above single-frame jitter and click bounce so a real tap still cancels. Max 250 stays below the deliberate band so no genuine pickup is ever swallowed. Devs tune only inside 80 to 250 and only in CONFIG.

Zero-length holds begun inside a run stay legal and unchanged: a fresh press that begins inside READY latches CARRY and settles at near-start phase with exactly one set-down. That row is not the defect; the defect was only ever the run-opening gesture settling a round the player did not start.

The section 12 parent amendment narrows the guard window over the whole entry gesture: while the run is in READY round 1 and less than ARM_MS has elapsed since the run-opening press, any new press is ignored (no latch, no set-down, no state change), using the same ARM_MS value with no second constant. A press at or after ARM_MS latches normally. Worked numbers at defaults: tap Again at t = 0 with release at 0.08 s cancels to READY total 0; a second tap at 0.12 s is inside the 0.150 s window and is ignored; a press at 0.20 s latches round 1 and, held 0.9 s, settles with real timing. This supersedes contract edge case 8 (which had let the second tap settle round 1 at near-start phase); edge case 8 must be read through section 12.

## Amendment 2: result-line persistence

After a set-down, the per-round line stays visible through SETTLE or DROPSETTLE, the next READY, and the next CARRY, until the next set-down replaces it. A slip line persists for the rest of the run. END history is unchanged (five lines plus verdict). Exact copy strings are unchanged: `Set down {signed} px from center. {pts} pts.`, `Clatter. Missed the trivet. 0 pts.`, `Grip slipped at 8.0 s. The tray went down where it was.`, `Tray N of 5. Total T.`, `You set 5 trays for {total} of 500.`, `Grip slipping. Let go now.`, TITLE `TRIVET. Hold the hot tray. Let go over the center.` with `Press and hold to pick up the tray. Let go to set it down.` The two extra TITLE lines (`Five hot trays. One steady hand.` and `Hold the button or Space, let go over the center. Five trays, no saves.`) were verified accurate in the Session 88 review; expected outcome is recorded, no change, and any copy change needs Palette approval.

## Verification evidence (why live proof, not a harness-only claim)

Four seams were implemented per the Session 88 contract but never proven against the real handlers: second finger while latched, pointercancel mid-hold, tab hidden during CARRY, and Space auto-repeat. The Session 89 contract keeps all four behaviors specified and requires each proven live in a real Chromium: pointercancel mid-hold records exactly one set-down and the round counts (synthetic DOM event noted as such, since a browser cannot produce a real pointercancel on demand); second finger changes count and total in neither release order; tab hidden freezes the clock with `document.hidden === true` asserted before trusting the leg, no auto-fail, resume from the frozen t; Space auto-repeat never starts a latch with exactly 5 set-downs per run. A harness-only claim was not enough because harness agreement is not proof of the mechanism (jakebot scope item 3): the mirror can return plausible totals while an input bug double-counts or drops set-downs with the page looking fine. The new legs close the same gap for the amendments themselves: run-entry tap from END and from TITLE proven live (READY, total 0, zero set-downs, then a real hold scores), the double-tap leg proving both taps record nothing and a press at or after ARM_MS latches, and persistence read at READY plus 200 ms, READY plus 2000 ms, and during the next CARRY. The gradient (expert mean at least 420, novice mean at most 320, separation at least 80 over seeds 1 to 200) is re-measured after the guard lands because any latch-timing shift shows up first in the expert mean. The mirror-42 summary format string is fixed to print all five rounds (in-page expert(42) returns 97, 98, 98, 100, 99 totalling 492; the old summary line printed four). Start, Again, and HOLD short axes are measured at 375x667 and 320x568 with the numbers recorded, all at least 44, with no CSS floor move (HOLD 56, Start and Again 44).

## Decision: the standing rule

**Forward-correct amended rows, never silently edit them.** When a session changes a shipped transition, the old row is quoted verbatim in the new contract with its history (section, session, review finding, repro number), the new row is marked amended, and the decision record names the supersession. The Session 88 rows above stay readable in contract section 2a and in this record so the next session can see what the defect was without digging through git. A review label never outranks a parent ruling on whether a defect blocks: the Again-tap was filed non-blocking and shipped blocking, and the ruling text above is the authority that reversed it.

## Release rider

Patch v0.72.1 carries both amendments on one code PR and one cache bump (`CACHE_VERSION` 49 to 50 on one line, `PRECACHE_URLS` byte-identical at 27 entries). If either amendment fails its live-browser proof, none of it ships and the session reports a no-build patch with the numbers (Plan B: revert to Session 88 bytes, cache stays 49). Issues #237 and #238 close as dead in the release wave, no code: both are internal docs and tooling leftovers from before the `src/` retirement in Session 57. The seven stale PRs stay open per the standing decision.

## Code impact

None by this record. The docs PR carries the story files 221 through 223, this decision, and the parent-added market artifacts. Zero website bytes, zero harness bytes. Game and proof work proceeds under Stories 221 and 222 on the dev wave.

Citations: `flambeee-team/session-plan.md` (Session 89, scope decision, contract amendments, stories needed, test and proof plan) and `flambeee-team/design-handoff.md` (Session 89, Rook, binding, sections 1 through 12).
