# 023 - Session 91 patch scope: GAVEL correctness, TRIVET disposition, proof pins (2026-12-14)

Date: 2026-12-14. Session: 91. Release: v0.73.1 (patch). Base: main d0756cb (v0.73.0 release commit). Status: accepted.
Stories: 227, 228, 229. Design contract: flambeee-team/design-handoff.md, Session 91 (Rook, binding, sections 227 through 229).
Supersedes: nothing. This is a scope record for the patch, not a new-game record. No prior row is rewritten.

## Context

Session 90 shipped GAVEL clean as v0.73.0 (Rook zero blocking, suite green, cache 51, precache 28). The Session 91 jakebot consult (one consult, 2026-12-14 01:13-01:14 CST, session `local-4a64442671b38ae0a98380b4187fed193990b1f6f308f9e575807c566be34606`, 14 s, 2 messages) asked scope A (game 16) versus B (a quality and correctness patch) versus C (something else it names), with the portfolio, demand, carried-defect and blocked-item facts attached. The ruling picked B with five named defects and a forbid list. This decision records the ruling, the expert-order call, the tab-hidden exclusion, the all-broke open item, and the settled CONFIG key count.

## The ruling (quoted in the parts that bind)

> B. v0.73.1 - quality and correctness day.

> Demand is zero and has been for two months: no issues, no DMs, no community, and our own plays are effectively unmeasured zero, so a sixteenth game would be a second consecutive portfolio decision dressed up as progress while four real defects sit open on a game shipped 24 hours ago. The GAVEL END "Best bank: 0." copy is a wrong statement to the player, the missing CONFIG_MIN/MAX leaves the tuning table unverifiable, the expert helper's clamp-before-margin order contradicts its own written contract, and two paths are "verified by construction" - that is exactly the liar-artifact pattern, where paper proof stands in for a live one. Close those, and close the TRIVET #history and tab-hidden gaps with either a real test or a documented exclusion with the reason written down.

Forbidden this session, quoted:

> - Game 16, and any new game, in any form. Including "just a prototype" or "just a theme exploration."
> - Seventh app, or any Apps work. The one-pager gate is satisfied and demand is still 0, so the gate stays shut.
> - A fresh market scan. The signal you already have is not actionable at zero demand, and re-running it is how A gets justified after the fact.
> - FPS controller support. OPEN-BLOCKED-ON-HARDWARE stays blocked; do not downgrade it to "partially verified."
> - Any refactor, rename, or cleanup not on the five-defect list. This is a patch release, not a rewrite.
> - Marking any gap closed without either a live test or an explicit written exclusion. "Handled" and "known limitation" are different words and the release notes must use the right one.

Deliverable requirement, quoted:

> the two live legs for all-broke and bid-0 must be actual play paths, not assertions over the code. If headless Chromium genuinely cannot drive them, say so in the notes and keep the item open rather than converting it to a pass.

Note: the four `DEFAULT_QUERIES` market searches were run at 01:11-01:13 CST, before the consult, because Wave 1 requires them. The ruling forbids using a fresh scan as a scope input, so the results are background only and are NOT ranked, inverted, or written to the seen-sources store. No `docs/ember-*` artifact is produced this session.

## The expert-order call

Ruling: the contract is amended to the shipped clamp-first order. No code change to expertPure. The Session 90 contract listing (margin test first) is superseded by design-handoff.md Session 91 section 227.3.

Shipped code (gavel.html:346-347), binding from v0.73.1:

```
desired = floor(EXP_F * ev - 0.50 * repair)
bid = clamp(desired, 0, bank)
pass = (bid < 1) || ((ev - bid - repair) < EXP_MARGIN)
```

Reason, written down: the margin test answers whether the bid is worth placing, and the only bid that can ever be placed is the clamped one. Clamp-first can never recommend an unplaceable bid; contract-first can pass on a lot the player could still profitably contest at the affordable bid. The two orders differ only when the bank cannot cover the desired bid, because a negative desired bid passes under both orders and a covered desired bid is identical under both.

Consequence for the pinned vectors: none. Evidence from the scratch run (seeds 1..2000, both orders, identical lot streams): zero divergent seeds. Gradient stats identical under both orders: expert mean 1183.9, median 1171, min 952, max 1957, stdev 118.8, profit rate 0.988, short-run rate 0 of 2000. Restated vectors, unchanged from Session 90: expert(7) closes at exactly 1127 with 2 lots won over 10 lots; expert(42) closes at exactly 1105 with 2 lots won over 10 lots; expert(1371) closes at exactly 1411 over 10 lots with rival Mim at minus 1. Method: pure functions transcribed byte-identical from the page into scratch files, both orders simulated over seeds 1..2000, cross-checked against the independent dev/gavel-proof.py mirror.

Balance rationale (unchanged, because there is no behavior change): seeds 1..2000, expert mean closing 1183.9 (threshold 1100), profit rate 0.988 (threshold 0.90), expert-versus-random separation 738.7 (threshold 500, random mean 445.2), expert short-run rate 0 of 2000 (exactly 0), random short-run rate 0.0185 (51 insolvent of 2000). Separation before the ruling 738.7, after the ruling 738.7.

## The tab-hidden exclusion (verbatim)

`tab-hidden is SKIP on headless Chromium 156: Page.setWebLifecycleState frozen and a background tab both leave document.hidden false, so the freeze leg cannot prove a hidden tab and refuses to assert. SKIP, not PASS.`

What was tried: during CARRY the harness sends `Page.setWebLifecycleState` with state frozen over CDP and separately opens a second page and backgrounds the game tab; in both cases `document.hidden` stays false, so the `visibilitychange` handler never fires and the clock-freeze path cannot be exercised. The leg records SKIP with the attempts named, never PASS. SKIP stays SKIP; any future session that proves a hidden tab flips it to PASS with the method written down. Nothing in trivet.html changes for this item.

## The all-broke unsold item, left open

All-broke unsold live proof is unreachable in the bounded searches run tonight and the item stays open in the release notes. Bounds: seeds 1..200000 under always-pass, plus seeds 1..20000 under the copycat-trap policy (win lot 1 with a big-but-solvent bid, then pass everything). Predicate: all three rival banks at or below 0 with lots remaining, then a live pass produces `unsold`. Result: zero hits in both searches; lowest rival banks ever seen are Cora 360, Bram 37, Mim 260. The Story 229 leg ships as SKIP with both bounds printed. Converting the path to a pass on a code assertion is forbidden by the ruling quoted above.

## The settled key count

CONFIG holds 32 keys in total; BEST_KEY is the string (`flambeee-gavel-best`) and is excluded from MIN/MAX, so the numeric set is 31 and that is the count the harness asserts. Every one of the 31 numeric keys is present in all three objects (CONFIG, CONFIG_MIN, CONFIG_MAX) with min <= default <= max; no extra keys in MIN/MAX that are not in CONFIG; every LO below its HI; EV rank POOR (90) below FAIR (190) below GOOD (320) below MINT (475); rival banks equal at run start.

## Deliberately excluded

No game 16, no new game in any form, no prototype, no theme exploration. No seventh app and no Apps work (demand is still 0, the gate stays shut). No FPS work and no controller claim (OPEN-BLOCKED-ON-HARDWARE stays blocked). No fresh market-scan pipeline run, no `docs/ember-*` artifacts, no seen-sources writes. No refactor, rename, or cleanup outside the five defects. No hero or What's New change: v0.73.1 is a patch, the hub copy stays as is. No `GAME_ORDER`, no `DAILY_ORDER`, no Play-today change, no modal change. No stale PR merges (#331, #291, #286, #280, #272, #212, #206). No `src/` work, no cron or config change, no deploy in the docs half.

## Rook's Plan B (cut order, binding)

The copy fix is one line and is never cut. If the bounds work cannot land cleanly, it rides separately and defect 2 stays open; the copy fix still ships alone and never waits on the harness. If the one-line TRIVET history clear disturbs the amendment-2 persistence legs, the clear moves to the END-to-run-start edge only and the persistence legs must still pass byte-identical. Any new live leg that cannot drive a path ships as SKIP with its bound printed, never as a pass on a code assertion. If the suite cannot go green honestly, the release does not cut (decision 018 standing rule).

## Release rider

Patch v0.73.1 carries the five-defect close on one code PR and one cache bump (`CACHE_VERSION` 51 to 52 on one line, `PRECACHE_URLS` unchanged at 28). Stories 227 and 228 ship as that one PR; 229 rides it as a harness with no served bytes. Decision 023 and Stories 227 through 229 ride the docs PR Quinn opens in this half, which merges first so the stories are on main for the 01:55 dev wave. No market artifacts exist for this session.

## Code impact

None by this record. The docs PR carries the story files 227 through 229 and this decision. Zero website bytes, zero harness bytes. Game, cache, and proof work proceeds under Stories 227 through 229 on the dev wave.

Citations: `flambeee-team/session-plan.md` (Session 91, scope decision, the five defects with file evidence, stories needed, test plan) and `flambeee-team/design-handoff.md` (Session 91, Rook, binding, sections 227 through 229 plus open items).
