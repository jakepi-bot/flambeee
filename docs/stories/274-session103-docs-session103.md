# Story 274: Session 103 docs PR, including the blind close plan (Session 103, P1)

**Status:** Ready for development (Session 103, 2026-12-30). This story is Quinn's own deliverable and is discharged by this PR.
**Author:** Quinn, Business Analyst.
**Priority:** P1, docs (deadline-bound: merged to main before the 01:55 dev wave).
**Assigned to:** Quinn (docs PR only; the parent verifies and merges).
**Files touched:** `docs/stories/271-*` through `274-*`, `docs/design-decisions/035-session103-game21.md`, `docs/close-plan-2026-12-31.md`, the four Wave 1 artifacts byte-identical, and `flambeee-team/requirements-handoff.md` (team tree, outside this repo PR diff). Zero code bytes, zero website bytes, zero dev harness bytes.
**Depends on:** `flambeee-team/design-handoff.md` Session 103 sections 0 to 6 (binding input, read before writing); `flambeee-team/session-plan.md` Session 103 (ruling A, product bet, state translation, Wave 1 evidence); base `2011eb7`. One docs branch from `origin/main` `2011eb7`, exactly one docs PR against `main`.

## Summary

The 01:55 dev wave should start from written requirements, not from chat. This story puts four plain-language stories, the Session 103 decision record, and the blind pre-registered close plan on main in one docs PR, plus the developer handoff in the team tree. The close plan is the non-negotiable artifact of the session: it must be merged before 01:55 or, per ruling A, the dev wave does not start and Session 103 falls to C with no cut.

## Scope

- `docs/stories/271-haul-the-twenty-first-game-session103.md`, `272-haul-hub-card-and-capture-session103.md`, `273-haul-proof-harness-and-roster-pins-session103.md`, `274-session103-docs-session103.md`, each with Given/When/Then functional criteria and Rook's design criteria in a separate block (contract sections 1.12, 2.6, 3.7, 4.5), never merged into Quinn's blocks.
- `docs/design-decisions/035-session103-game21.md`: ruling A quoted with guardrails, the product bet, state translation, the originality call (20-row falsification table summary, named non-reskins, the named gap), the mechanic record with pinned vectors, the close-plan deadline, roster counts.
- `docs/close-plan-2026-12-31.md`: blind, four required pieces (metric, source, pre-registered decision-threshold bands, which call each band hands back to Jake), no traffic figure anywhere.
- Four Wave 1 artifacts byte-identical (sha256 in contract section 0.3): `docs/ember-candidates-session103.json`, `docs/ember-hot-ideas.json`, `docs/ember-inverted.json`, `docs/ember-seen-sources.json`. Re-copy, never regenerate.
- `flambeee-team/requirements-handoff.md` at `/home/jake/.hermes/flambeee/flambeee-team/requirements-handoff.md`: stories, owners, criteria summary, close-plan summary, visual notes from the contract, open questions (explicitly none blocking; nothing parked on the CEO).

## Out of scope

- No code, game, website, harness, script, cron, or config file in the docs PR. The pre-existing modified prompt files (`community-check-prompt.md`, `work-session-prompt.md`) stay out of the commit unstaged.
- No reading, opening, quoting, or citing of anything under `docs/traffic` (blind window until 2026-12-31).
- No merging by Quinn: the parent verifies and merges so the files are on main before 01:55.

## Acceptance criteria summary (functional)

1. One docs branch from `2011eb7`, exactly one open PR against `main`, diff touching only the listed `docs/` files; base stated in each story header.
2. Wave 1 artifacts hash to the section 0.3 values (02d697f5ac595b7fb58f361acad812e2cdc947345fdcf750bfd2364ffac2f9d1, a543ce6a57143ab0dbbcb9d53dc9a50b634b9dc65f224694b9c335f29eaa9bff, 430b042a22492e81d51478d105d52b1c512c0a43787d8c958704c107b638466f, 0780c8ed5a0d48ad24111de396aca4cee814c9c214d9e029508fd6e2cb51e5bb).
3. Each story carries scope, out-of-scope, story-to-owner (271 and 272 Riven, 273 Kai, 274 Quinn), prioritization, exact contract numbers where relevant, Quinn's functional Given/When/Then, and Rook's design Given/When/Then in a separate labeled block.
4. Decision 035 quotes ruling A and its guardrails, states the bet, translation, originality call with the named gap, mechanic record and pinned vectors, the 01:55 close-plan deadline, and roster counts.
5. The close plan carries all four pieces, states it was written blind with no `docs/traffic` access, that its mtime on main predates any traffic access, that thresholds are pre-registered and do not move after numbers are seen, and that the 2026-12-31 session verifies this before reading numbers. Zero traffic or visit figures.
6. Truncation order if the wave is cut short: close plan, decision 035, story 271, then 272, 273, 274, then the handoff. Never cut: byte-identical artifacts, the one-PR rule, the close plan's four pieces and blindness, or the separate-criteria-block rule.

### Functional BDD scenarios

```text
Given the docs PR diff, when I inspect it, then it touches only the
listed docs/ files, its base is 2011eb7, and the four Wave 1
artifacts hash to the section 0.3 values above.

Given stories 271 to 274 on main, when I read each one, then Rook's
design criteria sit in a separate block from the functional
criteria, each story names its owner and priority, and decision 035
quotes ruling A and carries the 20-row originality table.

Given docs/close-plan-2026-12-31.md, when I read it, then it states
a metric, a source, pre-registered decision-threshold bands, and
which call each band hands back to Jake, with zero traffic or visit
figures and an explicit blind, pre-registered statement.

Given the requirements handoff, when I read it, then it lists every
story with owner and priority, summarizes the close plan, carries
the contract's visual notes, and states open questions explicitly
(none blocking, nothing parked on the CEO).
```

## Rook's design acceptance criteria (separate block, contract section 4.5)

Kept separate from Quinn's functional criteria above (contract section 4.1 rule).

```text
Given the docs PR diff, when I inspect it, then it touches only
docs/ files plus flambeee-team/requirements-handoff.md, its base is
2011eb7, and the four Wave 1 artifacts hash to the section 0.3 values.

Given stories 271-274 on main, when I read each, then Rook's design
criteria appear in a separate block from the functional criteria, and
decision 035 quotes ruling A and carries the 20-row originality table.

Given docs/close-plan-2026-12-31.md, when I read it, then it states a
metric, a source, pre-registered decision-threshold bands, and which
call each band hands back to Jake, with zero traffic figures.
```
