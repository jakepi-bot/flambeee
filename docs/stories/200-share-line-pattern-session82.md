# Story 200: Share-line pattern doc (Session 82, P1)

**Status:** Ready for development (Session 82, 2026-12-05).
**Author:** Quinn, Business Analyst.
**Priority:** P1 (docs rider in the 197 PR; cut after 198 if the wave runs short; 197 and 199 ship together with or without it).
**Assigned to:** **Riven**, docs rider owner (rides in the 197 PR).
**Files touched:** `docs/share-line-pattern.md` only. Zero website bytes: `git diff --stat` on `website/` is empty when this lands. No other file: no shipped game file, no existing pattern doc, no story file.
**Depends on:** `flambeee-team/design-handoff.md` Story 200 contract (Session 82, Rook); `flambeee-team/session-plan.md` scope and cut order; Story 197/198 templates and Story 199 harness fixtures as the number source (every number in the rider must equal a harness fixture or a printed measurement; on mismatch the harness fixture wins and the doc is corrected to it).

## Context

No share-line pattern doc exists; the rule lives implicitly in the Wordfire Story 010 code, the TRACE Story 177 code, and this session's contract. This rider creates `docs/share-line-pattern.md` as the single statement of the rule so the next game copies the component instead of forking it. It rides in the 197 PR and is cut after 198 if the wave runs short.

## Functional requirements

FR-1 (the exact rule). The doc states the rule exactly: **one plain result line, one Copy button, one fallback, the harness is the gate.** One row per shipped game with its exact template and budget: Cinder 120, Afterglow 120, TRACE 120 as shipped, Wordfire header-plus-grid shape with `ROWS` 6 and `COLS` 5. Exact templates carried byte-identical from the contract and harness fixtures:
- Cinder: `CINDER Day {D}: QUEST COMPLETE, streak {S}. https://flambeee.com/games/cinder.html`
- Afterglow daily: `AFTERGLOW Day {D}: {C} levels cleared. https://flambeee.com/games/afterglow.html`
- Afterglow free play: `AFTERGLOW free play: {C} levels cleared. https://flambeee.com/games/afterglow.html`
- TRACE WIN: `TRACE Day {D}: EXIT REACHED in {M} moves, {P}% brushed. https://flambeee.com/games/trace.html`
- TRACE LOSE: `TRACE Day {D}: OUT OF MOVES after 80 moves, {P}% brushed. https://flambeee.com/games/trace.html`
- Wordfire standard: header `Wordfire {G}/6` plus six rows of five glyphs (g = U+1F7E9, y = U+1F7E8, b = U+2B1B), with the colorblind `●`/`◇`/`✕` variant named.
FR-2 (pinned-day rule). The doc states the pinned-day rule: the day in the line is the displayed/pinned day, never a fresh call. Cinder pins D and S at the `renderQuest()` completed-branch render; Afterglow pins `state.dayIndex` at `startRun`; TRACE pins `triple.D` at `enterDraw()`; Wordfire carries no day. A fresh day-index call on the copy path is a defect in every game.
FR-3 (spoiler rule per game). The doc states the per-game spoiler rule: completion-only Cinder (no objective, label, kind, target, progress, reward, monster, or combat detail); levels-and-mode-only Afterglow (no level names, seed, grid, hazard, budget, or timer detail); displayed-D/M/P-only TRACE (no skeleton, triple, ink, or grid internals); grid-without-answer Wordfire (the live answer never appears in the text). Each game's forbidden-token list is named as code-level, asserted by the harness.
FR-4 (denied-path copy, verbatim). The doc carries the denied-path copy verbatim: `Copy unavailable. Select the result text and copy it.` with the rule that a denied clipboard yields a line the player can select, never a dead button and never a silent no-op, and `Copied` never appears on a denied path. Granted-path copy verbatim: `Copied` for `COPY_STATUS_MS` 2000 ms with timer restart on repeat taps and no state side effects.
FR-5 (four-step next-game rule). The doc states the four-step rule for the next game: (1) name the exact template and budget in the contract; (2) build the line only from displayed values with the day pinned at render; (3) copy the TRACE Copy-result behavior with zero new mechanism; (4) gate on the harness (fixtures, spoiler audit, denied path) before the release claim. The doc must name exactly the games the harness covers; claiming every game shares when Afterglow is cut fails review.
FR-6 (tuning confirmation and hygiene). The table confirms `CACHE_VERSION` 44, precache 25, the four per-game budgets (Cinder 120, Afterglow 120, TRACE 120, Wordfire 6x5 grid), `COPY_STATUS_MS` 2000, the exact granted/denied status strings, and the single file location of the rule text: `docs/share-line-pattern.md`. The harness reads the shipped tree, never this prose; a doc typo must never red a green game. New user-facing copy in the doc examples contains no em dash or emoji (Wordfire's shipped glyphs inside quoted fixtures are exempt as verbatim code, not prose).

## Acceptance criteria (BDD, plain language)

1. Given `docs/share-line-pattern.md` after this story, when it is read, then it states the one-line one-button one-fallback gate rule, one row per shipped game with the exact template and budget, the pinned-day rule, the per-game spoiler rule, the verbatim denied-path copy, and the four-step next-game rule.
2. Given the per-game rows, when compared against the harness fixtures, then every template and budget matches byte-exact and the named sharing games equal exactly the games the harness covers.
3. Given git diff on the rider branch, when `website/` is inspected, then zero bytes changed.

## Design acceptance criteria (from Rook's contract, Story 200 section 200.7, observable only)

- Scenario: Rule complete. Given docs/share-line-pattern.md after this story, when it is read, then it states the one-line one-button one-fallback gate rule, one row per shipped game with the exact template and budget, the pinned-day rule, the per-game spoiler rule, the verbatim denied-path copy, and the four-step next-game rule.
- Scenario: Matches harness. Given the per-game rows, when compared against the harness fixtures, then every template and budget matches byte-exact and the named sharing games equal exactly the games the harness covers.
- Scenario: Docs-only change. Given git diff on the rider branch, when website/ is inspected, then zero bytes changed.

## Out of scope

OUT OF SCOPE: zero website bytes (no change to any file under `website/`); no edit to any shipped game file, any existing pattern doc, or any story file; no new tuning constants; no parsing of this doc by the harness; no claiming every game shares when Afterglow is cut; no touching `dev/` proof files, the poster, any cron, jobs/, or jobs-refactor-team/; no issue closes (#265, #259, #238, #237 stay open and untouched); no stale-PR merges; no version tag, blog, Bluesky stage, website deploy, or release chain by this story. If the rider misses the landing commit, it lands as its own docs commit the same session with identical text.

## Proof required in the dev record

PROOF: diff of `docs/share-line-pattern.md` showing the five content blocks (rule, per-game rows, pinned-day rule, spoiler rule, denied-path copy, four-step next-game rule); every template and budget diffed against `dev/share-line-proof.py` fixtures with zero byte differences; the sharing-games set equals exactly the games the harness covers; `git diff --stat` on `website/` empty; new copy has no em dash or emoji outside verbatim quoted fixtures.
