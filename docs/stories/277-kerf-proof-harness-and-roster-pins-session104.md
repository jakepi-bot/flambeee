# Story 277: KERF proof harness and roster pins (Session 104, P0c)

**Status:** Ready for development (Session 104, 2027-01-01).
**Author:** Quinn, Business Analyst (transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 3).
**Priority:** P0c, tooling.
**Assigned to:** Kai (backend and tooling, harness and pins). One Kai PR; Riven peer-reviews. Kai never edits `website/`; Riven never edits a harness to make the game pass.
**Files touched:** `dev/kerf-proof.py` (new) and the roster pin sweep across existing `dev/*-proof.py` files (counts only). No `website/`, `docs/`, or `flambeee-team/` file.
**Depends on:** Stories 275 and 276 built (game file, hub card, capture, cache 62, precache 35, sitemap 29, hero twenty-two); `flambeee-team/design-handoff.md` Session 104 sections 1 and 3 (binding); base `d28a164`. The red anchor commit (base tree without the game) is part of the evidence.

## Summary

A player should never have to take KERF on trust. This story adds a proof harness that checks the game the way a player meets it: the file obeys the contract, a second independent implementation deals the identical plank and prices the identical cuts, the deals are hard in the right way (an expert always wins, shaving ends never does, a sensible subdivision habit usually wins but leaves points on the table), and a real browser plays full wins and losses at desktop and phone sizes with real taps and keys. On a tree without the game the harness must fail loudly and name what is missing, so a green run can never hide an empty page. The same PR sweeps every harness pin to the new 22-game roster so no stale count survives.

## Scope

- New `dev/kerf-proof.py` with four legs: static contract leg, independent Python mirror leg, balance leg, real-browser legs. Exit discipline on every run: PASS 0 / FAIL 1 / RED 2 / SKIP 3. PASS requires every leg green; a SKIP is never reported as PASS (the Playwright cache note below applies; a missing browser is SKIP 3 and blocks the gate, it does not pass it).
- Static leg: `kerf.html` exists, single `CONFIG` with exactly the Story 275 numeric keys plus `BEST_KEY`, `CONFIG_MIN`/`MAX` covering every numeric key with min <= default <= max, canonical mulberry32 block present verbatim, zero network tokens (fetch, XHR, beacon, WebSocket, external URLs beyond the sanctioned head metadata), `window.__kerf` members per Story 275, no timer API driving gameplay (a `setTimeout` confined to the 120 ms guard is the only permitted timer use and must be named in the leg), standing 7 head elements.
- Mirror leg: independent Python mirror of the deal and solver (canonical mulberry32 bit-exact from the Story 275 check values; deal draw order, both rejection floors, interval DP with smallest-k tie-break, preorder order). Seeds 1 to 200 must match the page probe `expert(seed)` field for field on `attempts`, `cuts`, `plank`, `gaps`, `marks`, `optimal`, `budget`, `order`, `costs`, `score` (200/200); pinned vectors 7, 42, 1371 must match field for field, each reproduced both by re-dealing from the seed and by replaying `order` under the cut rule to the same `costs` and total.
- Balance leg: six policies over balance seeds 1 to 2000 (one run each per policy, 12,000 policy runs), definitions and thresholds below verbatim. Policies: expert = DP order; middle-piece = the deal-rejection step-8 policy repeatedly; longest-piece = among mark-bearing pieces take the longest (ties: smallest piece start), then the mark closest to its midpoint (ties: smallest mark); left-to-right = smallest remaining mark; right-to-left = largest remaining mark; seeded random = uniform remaining mark via `mulberry32((seed + 1000003) | 0)`, one draw per cut. Scores by the Story 275 formulas at `SLACK` 6. Any miss is FAIL 1, never a silent re-pin.
- Real-browser legs at 1280x800, 375x667, and 320x568 with real taps and keys (`touchscreen.tap` / CDP touch at phone viewports, `maxTouchPoints` asserted; page.mouse never used as a touch stand-in at phone viewports): full win path on seed 7 by taps (expert order, END win copy and score 500 exact); full win path by keyboard alone (number keys plus focus parity); full lose path on seed 7 by left-to-right cuts (END lose copy, used 236 of 217, done 4 of 7); win at spent exactly budget and win at excess 3 (score 440) legs; undo (ok, empty, inside guard window, no-cross-END); double-fire collapse inside 120 ms; number-key index-among-remaining rule; Again re-deals the identical boot seed; reload returns to TITLE; fresh, stored, corrupt, and blocked storage END copy; 0 post-load network requests and 0 console/page errors; every mark control and chrome control >= 44 px short axis at both phone viewports; 0 px horizontal overflow in TITLE/RUN/END at 375x667 and 320x568.
- Red anchor: a commit on base `d28a164` (pre-KERF tree) exits 2 naming the missing findings (game file, hub card, capture, hero, cache 61, precache 34 with kerf absent, sitemap 28). The anchor sha and finding count are recorded in the harness header and roadmap entry; the anchor must name findings, never pass silently.
- Roster pin sweep (same PR, dev files only): every live pin across the dev harnesses moves to 22 games, 6 apps, 29 pages, 28 hub cards, sitemap 29, cache 62, precache 35, including `dev/hub-truth-proof.py`, `dev/site-smoke.py`, `dev/discovery-proof.py`, `dev/live-channel-proof.py`, `dev/touch-parity-proof.py` (KERF leg added: mark tap cuts, 44 px, overflow), `dev/ergonomics-proof.py` (KERF page measured, mark controls TRUE-44, not layout-bound), `dev/daily-loop-proof.py` and `dev/share-line-proof.py` only if they carry roster counts (no KERF row or share line is added; counts that mention games/pages follow the sweep), each prior game proof's live roster pins (`haul-proof.py`, `oneway-proof.py`, and earlier harnesses that pin current counts), and `dev/kerf-proof.py` itself. Historical pins inside red-anchor constants keep their base values and are exempt by being named historical in code.
- Grep gate (same PR, recorded in `qa-results.md`): zero live cache-61 pins and zero live 21-game pins remain under `dev/` (live = asserted against the current tree; red-anchor/historical constants exempt and listed). Re-run `dev/discovery-proof.py` after the cache/precache bump: static S4 must pass with cache 62, precache 35, and `./games/kerf.html` immediately after `./games/haul.html`; record the S4 line verbatim. `dev/discovery-proof.py` S4 is updated in this PR, not left for the release wave.
- Browser-cache note (carried): if the default Playwright cache is absent, export `PLAYWRIGHT_BROWSERS_PATH` or use the scratch install; a skipped browser leg is SKIP 3, never a pass.

## Out of scope

- No `website/` edits, no game retuning, no threshold changes in code. If the mirror drifts or balance misses, fix the game or the mirror to the contract; never patch a pinned vector.
- No harness flag invention beyond what Kai needs (the contract binds exit codes and leg contents, not flag spelling).
- No docs, decision, or team-file edits in the Kai PR.

## Balance pass thresholds (binding, contract section 1.10)

Measured from the exact Story 275 model, seeds 1 to 2000, one run per policy per seed: expert win rate 1.0000 (2000/2000), mean 500.0 pts; middle-piece 0.9970 (1994/2000), mean 446.6 pts; longest-piece 0.9970 (1994/2000), mean 446.6 pts; left-to-right 0.0000 (0/2000), mean 119.4 pts; right-to-left 0.0000 (0/2000), mean 118.6 pts; seeded random 0.1040 (208/2000), mean 200.8 pts. Deal facts over seeds 1 to 2000: cuts 6 on 714 seeds, 7 on 526, 8 on 760; optimal 155 to 256 units (mean 207.17); budget 161 to 262; attempts mean 11.93, max 94; every gap >= 4 units.

Binding thresholds over seeds 1 to 2000 (any miss is FAIL 1, never a silent re-pin):

- Expert win rate equals 1.0000 and expert mean equals 500.0; every accepted deal has cuts in [6, 8], plank in [56, 80], every gap >= 4, optimal in [155, 256], budget in [161, 262], attempts <= 1000, asserted 2000/2000.
- Middle-piece and longest-piece each: win rate in [0.90, 1.0000] and mean score in [400, 470] pts (measured 0.9970 / 446.6 each).
- Left-to-right and right-to-left each: win rate <= 0.0100 (measured 0.0000) and mean score <= 170 pts (measured 119.4 / 118.6). Ends-first must never win a shipped deal.
- Seeded random: win rate <= 0.2500 (measured 0.1040) and mean score <= 260 pts (measured 200.8).
- Ordering: expert mean > middle-piece mean and expert mean > longest-piece mean > random mean > left-to-right mean and > right-to-left mean (500.0 > 446.6 > 200.8 > 119.4 > 118.6). No order between left and right is gated (measured gap 0.8 pts).
- Pinned vectors reproduce field for field; seeds 1 to 200 mirror equality (`attempts`, `cuts`, `plank`, `gaps`, `marks`, `optimal`, `budget`, `order`, `costs`, `score`) holds 200/200.

Pinned vectors (contract section 1.11): `expert(7)` attempts 23, cuts 7, plank 71, gaps `[7, 9, 9, 9, 15, 5, 8, 9]`, marks `[7, 16, 25, 34, 49, 54, 62]`, optimal 211, budget 217, order `[34, 16, 7, 25, 49, 62, 54]`, costs `[71, 34, 16, 18, 37, 22, 13]`, running spent `[71, 105, 121, 139, 176, 198, 211]`, score 500, outcome win. `expert(42)` attempts 13, cuts 6, plank 72, gaps `[12, 6, 5, 18, 12, 10, 9]`, marks `[12, 18, 23, 41, 53, 63]`, optimal 197, budget 203, order `[41, 23, 12, 18, 53, 63]`, costs `[72, 41, 23, 11, 31, 19]`, score 500, outcome win. `expert(1371)` attempts 4, cuts 8, plank 60, gaps `[5, 5, 7, 9, 9, 6, 6, 7, 6]`, marks `[5, 10, 17, 26, 35, 41, 47, 54]`, optimal 190, budget 196, order `[35, 17, 10, 5, 26, 47, 41, 54]`, costs `[60, 35, 17, 10, 18, 25, 12, 13]`, score 500, outcome win. Canonical mulberry32 check: `mulberry32(7)` first three draws are `0.011704753153026104`, `0.06195825757458806`, `0.97690763277933`.

## Acceptance criteria summary (functional)

1. Red anchor: on the base tree without the game, the harness exits 2 and names every missing finding; it never exits 0 on an incomplete tree.
2. Static leg: one game file, zero network tokens beyond sanctioned head metadata, exactly one CONFIG with the Story 275 numeric keys plus `BEST_KEY` (min at most default at most max asserted), canonical mulberry32 block present verbatim, probe `kerf-v1` with every member, guard-only timer use named, 7 head elements.
3. Mirror leg: seeds 1 to 200 match the page probe on `attempts`, `cuts`, `plank`, `gaps`, `marks`, `optimal`, `budget`, `order`, `costs`, `score` (200/200); pins 7, 42, 1371 match including worked replays under both the deal and the cut rule.
4. Balance leg: thresholds above verbatim over seeds 1 to 2000; any miss is FAIL 1.
5. Browser legs: full win by taps and by keys alone, full lose by left-to-right cuts, win at spent exactly budget, win at excess 3 (score 440), undo (ok, empty, inside guard, no-cross-END), double-fire collapse, number-key index rule, Again re-deal, reload to TITLE, storage states, overflow, targets, zero network after load, zero page errors, at 1280x800, 375x667, and 320x568.
6. Pin sweep: grep gate clean for live cache-61 and 21-game pins in `dev/` (historical/red-anchor constants exempt and listed); discovery S4 re-run green after the bump; roster reads 22 games, 6 apps, 29 pages, 28 hub cards, sitemap 29, cache 62, precache 35.
7. Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3 on every run; a deliberately wrong pin (one cache-61 string restored in a scratch copy) fails naming that pin.

### Functional BDD scenarios

```text
Given the anchor tree (no game file), when kerf-proof.py runs, then
it exits 2 and names the missing findings (game file, hub card,
capture, hero, cache 61, precache 34 with kerf absent, sitemap
28); it never exits 0.

Given the built tree, when kerf-proof.py runs, then it exits 0
with PASS on the static, mirror (seeds 1 to 200, pins 7, 42,
1371), balance (seeds 1 to 2000), and real-browser legs at
1280x800, 375x667, and 320x568.

Given PLAY at 320x568, when a mark is tapped, then its control
measures at least 44 by 44 px and the page shows zero horizontal
overflow in TITLE, RUN, and END.

Given the balance leg, when the six policies play seeds 1 to
2000, then expert wins 2000/2000 with mean 500.0 pts, middle-piece
and longest-piece win rates stay in [0.90, 1.0000] with means in
[400, 470] pts, left-to-right and right-to-left win rates stay at
most 0.0100 with means at most 170 pts, seeded random wins at
most 0.2500 with mean at most 260 pts, and the ordering holds.

Given the dev tree after the sweep, when I grep dev/ for live
pins, then no cache-61 or 21-game pin remains outside the named
historical/red-anchor constants, and discovery S4 passes on kerf
after haul at cache 62 and precache 35.

Given a browser leg that cannot run, when the harness runs, then
it exits 3 (SKIP) naming the leg; a SKIP is never counted as
PASS.
```

## Rook's design acceptance criteria (separate block, contract section 3)

Kept separate from Quinn's functional criteria above (contract section 4 rule).

```text
Given base d28a164, when dev/kerf-proof.py --red-anchor d28a164
runs, then exit is 2 and every missing finding is named.

Given the merged dev tree, when dev/kerf-proof.py runs, then exit
is 0 with static, mirror, balance, and browser legs green and the
balance numbers inside every section 1.10 threshold.

Given a deliberately wrong pin (one cache-61 string restored in a
scratch copy), when the harness static leg runs, then it fails
naming that pin.

Given dev/discovery-proof.py, then S4 passes at cache 62 /
precache 35 with kerf after haul.
```
