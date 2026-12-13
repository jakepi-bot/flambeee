# 022 - GAVEL, the fifteenth game (Session 90, 2026-12-13)

Date: 2026-12-13. Session: 90. Status: accepted.
Stories: 224, 225, 226. Design contract: flambeee-team/design-handoff.md, Session 90 (Rook, binding, sections 1 through 11).
Supersedes: nothing. This is a new-game record, not an amendment. No prior row is rewritten.

## Context

Session 89 closed the gate Session 88 set: TRIVET shipped clean as v0.72.1 (Rook zero blocking, suite green, cache 50, precache 27). The Session 90 jakebot consult (one consult, 2026-12-13 01:14-01:15 CST, session `local-1e88314af0937193b7584b268892ab08ce9cd327dca775d0b81dd7518c322`, 63 s, 8 messages) asked scope A (game 15) versus B (a second quality day) versus C (something else). The ruling picked A and named the mechanic, the falsification test, and the hard stops before the 01:55 dev wave.

## The ruling (quoted in the parts that bind)

> A. The gate you set yesterday is satisfied, and you set it yourself: "Game 15 waits for either a clean TRIVET or a demand signal." TRIVET is clean on the record - v0.72.1, Rook zero blocking, suite green, cache 50, precache 27. Picking B tonight re-gates a condition that already closed.

> Say the quiet part: game 15 is a portfolio decision, not a traffic decision. With 91.4% of plays in the top tenth and zero inbound signal for two months, expected plays on a fifteenth game tonight are close to zero. Build it because the roadmap condition closed and the mechanic is the deliverable. Nobody writes a growth story around it.

Scope order, binding: (1) mechanic named and cleared before the 01:55 dev wave, one sentence plus one input idea plus a falsification test, with an explicit ban on hold-and-release since TRIVET owns it; (2) one self-contained `website/games/game15.html`, zero dependencies, no network after load, storage only if the mechanic needs a best-score key; (3) `window.__game15` probe, pure and deterministic from a seed, before visual polish; (4) hub card after TRIVET, real 1280x800 capture, exact copy, hero "Fifteen games, one arcade."; (5) `sw.js` CACHE_VERSION 50 to 51 on one line, PRECACHE_URLS 27 to 28; (6) mechanical roster pins plus a new `dev/game15-proof.py` with legs written before the mechanism and red-anchored against base 03b78d2; (7) the docs rider pre-wave (decision 022, stories 224-226).

> Release: v0.73.0. Minor bump, new game, cache 51, precache 28.

> Two hard stops. If the mechanic is not cleared by 01:55, the wave ships nothing and I rule again at the wave. Do not auto-fall back to a polished nothing, and do not ship a reskin to hit the version. A Rook blocking finding means no merge tonight, not a patch-later promise. No seventh app, no FPS work while it is OPEN-BLOCKED-ON-HARDWARE, no second quality item riding along.

## The originality call

GAVEL cleared the falsification test before the wave: it duplicates none of the fourteen shipped games and none of the scanned 2026 breakouts. No shipped game asks the player to name a price, and none hides a payoff until after the player commits. The input pattern (numeric stepper plus BID and PASS) is new to the site. The 2026 breakouts in the session scan are trivia, reflex, sandbox, shared exploration, and city sim; none is an auction. Nearest ancestors are the board game Modern Art and the mobile game Bid Wars; neither is a single-file no-account browser game, and the visible-repair plus hidden-value pricing against a copycat rival is not their loop. Falsification answer: GAVEL duplicates none of the fourteen shipped games and none of the scanned 2026 breakouts.

## The contract's key numbers

- LOTS 10, BANK_START 1000, RIVAL_BANK 450 (leaner houses that sharp bidding can knock out late, which keeps the broke rule live).
- Condition value bands: POOR 40 to 140, FAIR 120 to 260, GOOD 220 to 420, MINT 350 to 600. Repair bands: POOR 60 to 120, FAIR 30 to 70, GOOD 10 to 40, MINT 0 to 20.
- Rival fractions: Cora 0.55, Bram 0.65, Mim 0.58 with MIM_BUMP 10 and MIM_CAP_F 0.85. Jitter caps JIT_C 10, JIT_B 45. Expert policy EXP_F 0.72, EXP_MARGIN 12.
- Stepper STEP 5, presets 25 and 100, Max all-in legal. Bid 0 legal. All bids capped at the current bank, never rejected.
- Ties: player bids win ties, always. Rival-only ties break Bram, then Cora, then Mim. No randomness anywhere in ties.
- Run end: after lot 10, or early at the first hammer that leaves the bank at 0 or below (END insolvent, remaining lots unplayed). Score is the closing bank.
- Pinned expert vectors the harness must reproduce exactly: expert(7) closes at 1127 with 2 lots won over 10 lots; expert(42) closes at 1105 with 2 lots won over 10 lots; natural broke pin expert(1371) closes at 1411 with rival Mim at minus 1.
- Balance evidence: over seeds 1 to 2000, expert mean 1183.9 (threshold 1100), profit rate 0.988 (threshold 0.90), expert-versus-random separation 738.7 (threshold 500), expert short-run rate 0 of 2000 (threshold exactly 0), random short-run rate 0.0185 (threshold reachable).
- Single storage key BEST_KEY `flambeee-gavel-best`, sanitized per `docs/play-counter-pattern.md`, silent on denial.

## Deliberately excluded

No hold-and-release, no reflex window, no timing score: TRIVET owns that input and the ruling bans a second one. No seventh app and no Apps work (demand is still zero, the gate stays shut). No FPS work and no controller claim (the gate stays OPEN-BLOCKED-ON-HARDWARE). No second quality item riding along: the TRIVET `#history` note, the tab-hidden proof gap, and the `ARM_MS` band stay carried. No stale PR merges, no `src/` work, no cron or config change, no deploy in the docs half.

## Rook's Plan B (cut order, binding)

If the full contract cannot be built in one dev wave, Mim degrades to a third fixed-fraction rival (0.58 times EV minus 0.40 times R plus jm, no copycat anchor) and rival broke handling may reduce to bid-0 exclusion. Cut nothing from BID, PASS, reveal, insolvency, closing-bank score, or the pure expert probe. The copycat anchor is the named first cut because the game still prices under uncertainty without it.

## Release rider

Minor v0.73.0 carries game 15 on one code PR and one cache bump (CACHE_VERSION 50 to 51 on one line, PRECACHE_URLS 27 to 28 with `./games/gavel.html` after trivet). Stories 224 and 225 ship as that one PR; 226 rides it as a harness with no served bytes. Decision 022 and the four market artifacts ride the docs PR Quinn opens in this half. If the mechanic had failed clearance by 01:55, the wave would have shipped nothing; it cleared, so the wave proceeds.

## Code impact

None by this record. The docs PR carries the story files 224 through 226, this decision, and the parent-added market artifacts (`docs/ember-candidates-session90.json`, `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`, which this story does not write). Zero website bytes, zero harness bytes. Game, hub, cache, and proof work proceeds under Stories 224 through 226 on the dev wave.

Citations: `flambeee-team/session-plan.md` (Session 90, scope decision, bet, hard constraints, stories needed, test plan) and `flambeee-team/design-handoff.md` (Session 90, Rook, binding, sections 1 through 11).
