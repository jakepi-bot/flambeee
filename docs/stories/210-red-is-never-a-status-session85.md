# Story 210: Red is never a status, decision record 018 (Session 85, P0b)

**Status:** Ready for development (Session 85, 2026-12-08).
**Author:** Quinn, Business Analyst.
**Priority:** P0b (docs rider on the proof-floor day; cut after 209 if the wave runs short, per the plan cut order 209 first, then 210, never 208).
**Assigned to:** **Quinn** (docs; not for the dev wave, no code).
**Files touched:** `docs/design-decisions/018-red-is-never-a-status-session85.md` (new, one page). No code, no website bytes. The `ARCHITECTURE.md` checklist edit that deletes the old status is parent-owned and recorded under the Wave 2 result; this story does not touch it.
**Depends on:** `flambeee-team/design-handoff.md` Story 210 contract (Session 85, Rook) for the required record contents and the exact rule text; `flambeee-team/session-plan.md` for the verified five-release window and the jakebot ruling citation; Story 208 as the worked example.

## Context

Five tagged releases carried a day-seed-dependent defect in `dev/touch-parity-proof.py` (`leg_trace` tapped fixed `#btnUp` after the forge; on seeds that wall the cell above START the tap is a legal silent no-op and the check FAILs, on other seeds it PASSes). The releases waved the red through as `PASS with a known non-blocking pair` whenever it appeared. That phrase stops being an accepted release status today. The record uses the verified window, not the jakebot miscount: the harness file was added at commit `b696a4b` and first tagged v0.65.0, so five tagged releases carried the latent defect (v0.65.0, v0.66.0, v0.67.0, v0.68.0, v0.69.0) and only v0.69.0 recorded the visible red pair. The decision number is 018.

## Functional requirements

FR-1 (record, exact). Author `docs/design-decisions/018-red-is-never-a-status-session85.md`, one page, in the style of record 017. Required sections: title and date (`018: Red is never a status (Session 85)`, dated 2026-12-08); the failure mode in one paragraph (fixed `#btnUp` tap, legal silent no-op on wall seeds, FAIL at both viewports, PASS elsewhere; cite the measured evidence `dev/proof-logs/touch-parity-green-b29b073.txt` lines 31-32 and 44-45 with `moved=False`, plus the green PASS logs on D=20791/20792/20793); the verified release window (five tagged releases v0.65.0 through v0.69.0, harness added `b696a4b`, first tag v0.65.0, only v0.69.0 recorded the visible red, earlier four recorded 28/28 green because those seeds did not wall Up; the jakebot ruling said eleven, that count is a miscount and the record uses the verified five; name decision 013 as the contrast: 013 governs no-cut tooling days, it never authorized carrying red); the replacement rule with the verbatim sentence from FR-2; the worked example (Story 208: state-driven chooser, fixed order up/right/down/left, exact-equality assertion, three-day evidence rule); the standing requirement (any probe whose game state is day-seeded derives its assertions from that state, never from a fixed direction or fixed cell); citations (this session plan and the jakebot Session 85 ruling, session `local-c574b4edbc1c42c12926681b618a6e06419ffd497924379870357989f7135820`).

FR-2 (verbatim sentence, exact). The record states the replacement sentence word for word:

`A harness that exits non-zero is a defect: a release either fixes it or is blocked or deferred by it, never PASS with a known non-blocking pair.`

FR-3 (rule scope, exact). The record says the phrase is banned as a live acceptance status, not as a historical quote: it may survive in old logs and old release notes as a quote, and the record must say so, or Quinn will be asked to rewrite history.

FR-4 (limits, exact). The record is one page, this defect, this rule. It does not authorize skipping the full matrix (three pinned TRACE days never substitute for the 30/30 real-day run) and it does not widen into FPS, controller, Apps, or #265 scope.

## Acceptance criteria (BDD)

1. Given the record is read, when searched, then the exact replacement sentence from FR-2 appears verbatim.
2. Given the record is read, when checked, then it names the fixed-Up-tap failure mode, the verified five-release range v0.65.0 through v0.69.0, the b29b073 log evidence, and the 208 worked example.
3. Given the checklist after this session, when searched, then the string `known non-blocking pair` appears in zero live acceptance positions (historical quotes in old logs and old release notes excluded).
4. Given the record, when checked for scope, then it cites the session plan and the jakebot session id, states the historical-quote scope limit, and requires the full matrix alongside the pinned-day evidence.

## Design acceptance criteria (from Rook's contract, Story 210)

- Scenario: Verbatim rule. Given the record is read, when searched, then the exact replacement sentence appears verbatim.
- Scenario: Complete contents. Given the record is read, when checked, then it names the fixed-Up-tap failure mode, the verified five-release range v0.65.0 through v0.69.0, the b29b073 log evidence, and the 208 worked example.
- Scenario: Dead phrase. Given the checklist after this session, when searched, then the string `known non-blocking pair` appears in zero live acceptance positions.

## Out of scope

OUT OF SCOPE: no code change; no website bytes; no `ARCHITECTURE.md` edit by this story (parent-owned); no rewrite of old logs or old release notes (the phrase survives there as history); no FPS, controller, Apps, #265, #238, or #237 scope; no version tag, blog, roadmap entry, Bluesky stage, deploy, or release chain by this story. Rides Quinn's docs PR.

## Proof required in the dev record

PROOF: the record exists at the exact path, is one page, carries the verbatim sentence (copy-pasted in the PR description), cites the plan and the ruling session id, and passes all four BDD criteria above.
