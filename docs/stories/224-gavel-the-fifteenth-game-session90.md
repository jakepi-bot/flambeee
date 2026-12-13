# Story 224: GAVEL, the fifteenth game (Session 90, P0)

**Status:** Ready for development (Session 90, 2026-12-13).
**Author:** Quinn, Business Analyst.
**Priority:** P0, user-visible.
**Assigned to:** **Riven** (frontend, single file build).
**Files touched:** `website/games/gavel.html` (new, the only served byte this story adds).
**Depends on:** `flambeee-team/design-handoff.md` Session 90 (Rook, binding, sections 1 through 11); `flambeee-team/session-plan.md` Session 90 (scope decision, hard constraints, stories needed); decision `docs/design-decisions/022-gavel-session90.md`.

## Context

Session 90 builds game 15 because the Session 89 jakebot ruling condition closed: TRIVET shipped clean (v0.72.1, Rook zero blocking, suite green, cache 50, precache 27). The Session 90 ruling (scope A, 2026-12-13) names the mechanic and forbids a second hold-and-release: game 15 is a sealed-bid auction, ten lots against three deterministic rivals, with numeric bidding as the one input. No other game on the site asks the player to name a price, and none hides a payoff until after the player commits, so the falsification test passes with no duplicate. This story is the full game build to Rook's contract. Story 225 covers the hub card and cache bump. Story 226 covers the proof harness and roster pins. Stories 224 and 225 ship as one PR and one bump (v0.73.0, cache 51, precache 28).

## Functional requirements

FR-1 (file shape, exact). One self-contained `website/games/gavel.html`. Zero dependencies, zero network after load, no canvas required (DOM text and numbers are enough), no physics, no timing windows, no hidden timers, no reflex window. Zero horizontal overflow at 375x667 and 320x568. Playable in under three minutes and readable on one screen at 320 px wide.

FR-2 (states, exact, contract section 2). States TITLE, LOT, HAMMER, REVEAL, END. HAMMER is a synchronous transient inside BID handling: it exists so double-tap has a named answer, and no input is accepted while it runs. Transitions:

- TITLE + Start (tap, Space, or Enter) goes to LOT lot 1: fresh run, seed read, ten lots derived, bank 1000, rival banks 450 each, bid preset 0, lastWin cleared.
- LOT + stepper minus: bid minus STEP, floored at 0. LOT + stepper plus: bid plus STEP, capped at current bank. LOT + preset +25 / +100: bid plus that amount, capped at current bank. LOT + preset Max: bid set to the full current bank (all-in, legal).
- LOT + BID (tap, Space, or Enter): lock bid, compute rival bids, award lot, apply payoff, reveal value (HAMMER then REVEAL, synchronously).
- LOT + PASS (tap): sit out. Highest live rival wins or the lot goes unsold. Value still revealed. Bank unchanged.
- REVEAL + Next (tap, Space, or Enter): advance to the next LOT, or to END. If the bank is 0 or below after the hammer, go to END insolvent at once; remaining lots are never derived or shown.
- REVEAL lot 10 + Next: END complete. Score is the closing bank. Best key updated.
- END + Again (tap, Space, or Enter): fresh run exactly as Start from TITLE.

FR-3 (visible facts, exact). LOT shows: lot number n of 10, condition tag, repair bill in credits, current bid in credits, player bank, all three rival banks with broke marking, BID and PASS. REVEAL shows: winner name, winning bid, true value, repair, bank movement with sign, updated bank. END shows: closing bank, lots won count, lots played count, complete or insolvent flag, best bank, Again control. The true value is hidden in LOT and visible only in REVEAL and END history.

FR-4 (formulas with units, exact, contract section 3). All money is integer credits. All bids are whole credits from 0 to the bidder's current bank. Lot derivation, fixed order, six draws per lot for lots 1 to 10: tag draw k equals floor(r1 times 4), mapping 0 POOR, 1 FAIR, 2 GOOD, 3 MINT; true value equals BAND_LO(tag) plus floor(r2 times (BAND_HI(tag) minus BAND_LO(tag)) plus 1); repair bill equals REP_LO(tag) plus floor(r3 times (REP_HI(tag) minus REP_LO(tag)) plus 1); jitter integers jc equals floor(r4 times 21) minus 10, jb equals floor(r5 times 91) minus 45, jm equals floor(r6 times 21) minus 10. Tag implied mean EV(tag) equals floor((BAND_LO(tag) plus BAND_HI(tag)) divided by 2). Rival bids from visible facts only: Cora bidC equals clamp(floor(0.55 times EV minus 0.50 times R) plus jc, 0, bankC); Bram bidB equals clamp(floor(0.65 times EV minus 0.30 times R) plus jb, 0, bankB); Mim with no prior player win bidM equals clamp(floor(0.58 times EV minus 0.40 times R) plus jm, 0, bankM), and after any player win bidM equals clamp(min(lastWin plus 10, floor(0.85 times EV minus 0.20 times R)), 0, bankM). clamp(x, lo, hi) is max(lo, min(hi, x)). A rival whose bank is 0 or below is broke: bid forced to 0 and excluded from winning. Award: a player bid (including bid 0) wins ties, always. A pass awards to the highest live rival, with rival-only ties broken in fixed seat order Bram, then Cora, then Mim. A pass with all rivals broke leaves the lot unsold with no bank changes. Winner payoff: bank equals bank minus winningBid minus repair plus trueValue. Score is the closing bank. Run ends after lot 10, or early at the first hammer that leaves the player bank at 0 or below (END insolvent).

FR-5 (CONFIG block, exact, contract section 4). One CONFIG block at the top of the script (trivet.html convention). Devs tune numbers only here. Exact rows with default, min, max:

- LOTS 10 (8 to 12); BANK_START 1000 (500 to 2000); RIVAL_BANK 450 (300 to 700).
- POOR_LO 40, POOR_HI 140; FAIR_LO 120, FAIR_HI 260; GOOD_LO 220, GOOD_HI 420; MINT_LO 350, MINT_HI 600. Repair bands: POOR_REP_LO 60, POOR_REP_HI 120; FAIR_REP_LO 30, FAIR_REP_HI 70; GOOD_REP_LO 10, GOOD_REP_HI 40; MINT_REP_LO 0, MINT_REP_HI 20.
- F_CORA 0.55 (0.30 to 0.80); F_BRAM 0.65 (0.40 to 0.90); F_MIM 0.58 (0.30 to 0.80); MIM_BUMP 10 (0 to 30); MIM_CAP_F 0.85 (0.60 to 1.00).
- JIT_C 10 (0 to 20); JIT_B 45 (0 to 60); EXP_F 0.72 (0.50 to 0.90); EXP_MARGIN 12 (0 to 40).
- STEP 5 (1 to 25); PRESET_A 25 (5 to 100); PRESET_B 100 (25 to 500).
- BEST_KEY `flambeee-gavel-best` (fixed string, not tuned).
- Ordering invariants the harness asserts: every LO below its HI; EV ranks POOR below FAIR below GOOD below MINT; rival banks equal at run start.

FR-6 (seeded randomness, exact, contract section 5). PRNG is canonical mulberry32, identical to TINT, Afterglow, and TRIVET. Seed source is the ?seed=N query parameter parsed as a base-10 integer when present (harness path), else Date.now() truncated to 32 bits (live path). One generator per run, created at Start/Again. Exactly six draws per lot in fixed order (tag, value, repair, jc, jb, jm) for lots 1 to 10 in order. No other draws. Jitter comes from the seeded stream, never from wall time. The copycat anchor uses run history only.

FR-7 (`window.__gavel` probe, exact, contract section 6). Read-only except the pure expert helper, mirroring the `window.__trivet` binding shape: version (contract version number); config() (all CONFIG values in FR-5); state() (one of TITLE, LOT, REVEAL, END; HAMMER is synchronous and never observed); lot() (visible facts of the current lot: lot number, tag, repair, current bid, plus the true value only after the hammer); bank() (player bank); banks() (all three rival banks); lotsWon(); history() (per-lot records: winner, bids, value, repair, bank after); best() (stored best bank, sanitized); expert(seed) (pure function of the seed only: no DOM reads, no storage reads, no wall time; returns seed, exact closing bank, lots won, lots played, per-lot record array, broke flags). The expert policy is bid floor(0.72 times EV minus 0.50 times R), pass when the bid is below 1 or when EV minus bid minus repair is below 12.

FR-8 (storage, exact). Zero storage except the single BEST_KEY best-bank key `flambeee-gavel-best`, following `docs/play-counter-pattern.md` sanitising (try/catch read with sanitize, try/catch write, render on boot and after update, silent on denial). Blocked storage never blocks input: the game plays on with an in-memory best for the session, records no error. This key matches the hub-truth exempt family (`flambeee-*-best`), so the auth-marker scan stays at 0.

FR-9 (input and chrome, exact). Numeric stepper input only, nothing requiring a hardware keyboard. Every chrome control is at least 44 px on its short axis at both phone viewports. Space and Enter both fire the primary action of the current state (Start in TITLE, BID in LOT, Next in REVEAL, Again in END). Held-key auto-repeat is ignored. Double-tap on BID records exactly one result per lot by state gating (the second tap lands in REVEAL, where BID does not exist). Reload mid-run returns to TITLE with a fresh seed; only the best key persists.

## Acceptance criteria (BDD)

1. Given a new player on TITLE who has read nothing, when they tap Start, name any bid with plus or a preset, and tap BID on each of lots 1 through 3, then all three hammers resolve with a revealed value and the player reaches lot 4 knowing only stepper, BID, and PASS.
2. Given a bid above every live rival bid, when the hammer falls, then the player is named winner and the bank moves by exactly value minus bid minus repair.
3. Given a bid below any live rival bid, when the hammer falls, then a rival is named winner and the player bank does not move.
4. Given a winning bid larger than value minus repair, when the hammer falls, then the bank drops by exactly bid plus repair minus value.
5. Given PASS on any lot, when the hammer falls, then the bank does not move, the value is still revealed, and the lot counts as played.
6. Given a player bid exactly equal to the highest rival bid, when the hammer falls, then the player wins the lot.
7. Given Max setting bid equal to the full bank, when BID is tapped, then the bid is accepted and the hammer resolves it.
8. Given a bank of 40, when the player taps +100, then the bid reads 40 and BID risks at most 40.
9. Given a bank that the hammer takes to 0 or below, when the reveal is dismissed, then the run ends at END with the insolvent flag and unplayed lots stay unplayed.
10. Given LOT with a set bid, when BID is tapped twice in fast succession, then exactly one result is recorded for the lot.
11. Given LOT, when Space is pressed instead of tapping BID, then the hammer resolves identically; same for Enter.
12. Given seed 1371 played by the expert policy, when the run completes, then one rival bank reads 0 or below, that rival is marked out, and the run still reaches END.
13. Given a finished run, when the page reloads, then TITLE shows a fresh run and the best bank from before is still displayed.
14. Given the game at 375x667 and at 320x568, when every state (TITLE, LOT, REVEAL, END) is rendered, then horizontal overflow is 0 px and every chrome control measures at least 44 px on its short axis.
15. Given the page loaded, when the network is cut, then the full run still plays (zero post-load network) and no fetch, XHR, beacon, socket, or cookie token exists in the file.
16. Given `window.__gavel` in the console, when `expert(7)`, `expert(42)`, and `expert(1371)` are called, then they close at exactly 1127, 1105, and 1411, with 2, 2, and Mim-broke lots won as contracted, before any visual polish is claimed.

## Out of scope

OUT OF SCOPE: no hold-and-release, no reflex window, no timing score, no press duration anywhere in the rules; no canvas requirement; no seventh app and no Apps work; no FPS work; no second quality item; no hub card, hero line, screenshot asset, or cache bump (Story 225); no proof harness (Story 226); no GAME_ORDER, modal, DAILY_ORDER, or Play-today change; no second storage key; no play counter; no share line; no Palette-owned visual decision beyond readable DOM state.

## Files

- `website/games/gavel.html` (new): the complete game, one CONFIG block at the top of the script, mulberry32, `window.__gavel` probe, single BEST_KEY storage key sanitized per `docs/play-counter-pattern.md`.
- Decision `docs/design-decisions/022-gavel-session90.md` (this story's contract record, written on the docs PR).
- No other file is touched by this story. Rook reviews the built artifact for mechanic fidelity, never code style.

## Proof required in the dev record

PROOF: `dev/gavel-proof.py` (Story 226) exits 0 on merged main: static legs pin the exact CONFIG block, the zero banned tokens, and the single storage key; instrument legs reproduce the pinned expert vectors (1127, 1105, 1411 with Mim broke) from a mirror; browser legs at 1280x800, 375x667, and 320x568 play a full ten-lot run to the exact closing bank, PASS, insolvency, losing-lot, stepper-bound, Space/Enter parity, and 0 px overflow legs all green; the red anchor against base 03b78d2 exits 2 naming the missing game. Rook's design review of the built artifact is clear (a Rook blocking finding means no merge, per the ruling's hard stops); Scout verifies every BDD scenario above against the live page.
