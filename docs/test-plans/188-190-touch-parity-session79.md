# Test plan: Session 79 touch parity (Stories 188-190)

Owner: Scout (QA). Date: 2026-12-02. Base: main `d969880`.
Scope: SALTLINE PUSH button (188), touch-parity harness (189), pattern doc (190).

## 1. Harness runs (integration of both PR branches, real Chromium)

Python: `env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python`.
Serve/playwright via `dev/touch-parity-proof.py` only; no hand-rolled driver
claims count.

| Run | Command | Expect (per jakebot 02:20 ruling) |
|---|---|---|
| Full | `python dev/touch-parity-proof.py` | exit 1, 27/28 PASS, `touch-wordfire-320x568` FAIL on the 189.5 overflow gate |
| Red anchor | `python dev/touch-parity-proof.py --red-anchor f20c9c3` | exit 2, SALTLINE FAIL both viewports: zero visible controls, 0 pushes/tap |
| Game filter | `python dev/touch-parity-proof.py --game saltline` | exit 3, 22 SKIPPED |
| Viewport filter | `python dev/touch-parity-proof.py --viewport 375x667` | exit 3, 12 SKIPPED |

QA result 2026-12-02: full run exit 1, 27/28, Wordfire 320 FAIL
(`scrollWidth=344 != 320`, overflow 24px, keyboard w=368.7 x=-24.3,
edge key x=-22.5). Red exit 2 with the named SALTLINE finding at both
viewports. Both filters exit 3 with SKIPPED lines. All match.

## 2. Story 188 BDD (independent Playwright probe, touch context)

- Tap Start at 375x667 and 320x568: state TITLE -> RUN, `#pushBtn`
  appears (317x44 / 262x44, `hidden == false`, `offsetParent != null`).
- One PUSH tap: `pushes` +1 exactly (both viewports).
- Focused Space: +1, never +2. Double tap in one 600ms tick: +1.
- Hidden on TITLE (before Start), hidden + unfocusable on LOSE with
  Again offered (probed: LOSE tick 8, `pushHidden=true`, Again 111.5x37).
- TITLE/`.keys` copy: "Tap PUSH or press Space to push", plain ASCII,
  zero em dash in file, no emoji.
- No overlap: button y 264-308 vs sea 199-233 vs HUD 95-161 (both VPs).
- `scrollWidth` == viewport width both viewports (375 / 320).
- `sw.js`: `CACHE_VERSION` 40 -> 41 on exactly one line; `PRECACHE_URLS`
  25 entries byte-identical (diff is a single hunk).
- Frozen span: harness `frozen-span-saltline` PASS (keydown handler
  byte-identical, 10 constants pinned).
- Separation: PR #323 touches zero `dev/` bytes; PR #324 touches zero
  `website/` bytes.

QA result 2026-12-02: all pass. Story 188 meets its contract.

## 3. Story 189 checks

- Red log `dev/proof-logs/touch-parity-red-f20c9c3.txt` committed before
  188 merged: yes, in PR #324.
- Second-red log `dev/proof-logs/touch-parity-second-red-a96b1fa.txt`
  committed with the 189.5 correction: yes.
- 189.5 overflow gate is a real FAIL (not a note): confirmed, Wordfire
  320x568 FAILs, exit 1. The old 28/28 green claim is void.

## 4. Story 190 checks

- `docs/touch-parity-pattern.md`: rule + `dev/touch-parity-proof.py`
  reference, 12/12 rows with verbs/controls/proof checks matching the
  harness table, forward correction (v0.63 wrong, SALTLINE the gap),
  game-13 four-step rule, zero `website/` bytes in the doc.
- Finding: row 12 marks Wordfire "proven" but the corrected harness
  FAILs Wordfire 320x568 on the overflow gate. The row is stale under
  the ruling; fix the row or the game before release. Row 10 TRACE is
  phrased "UNPROVEN if ..." while the harness reports TRACE PASS at
  both viewports; tighten to "proven".

## 5. Verdict

NO-GO for a green v0.65.0 under the universal hub claim: one FAIL
(Wordfire 320x568 overflow, second red) is open. Ship only when
Wordfire is fixed at 320 or the hub claim is narrowed by the CEO.
QA verifies, never fixes. No merge, tag, release, or deploy by QA.
