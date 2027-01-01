# Story 278: Session 104 docs PR (Session 104, P1)

**Status:** Ready for development (Session 104, 2027-01-01). This story is Quinn's own deliverable and is discharged by this PR.
**Author:** Quinn, Business Analyst.
**Priority:** P1, docs (deadline-bound: merged to main before the 01:55 dev wave).
**Assigned to:** Quinn (docs PR only; the parent verifies and merges).
**Files touched:** `docs/stories/275-*` through `278-*`, `docs/design-decisions/036-session104-game22.md`, the four Wave 1 artifacts byte-identical, and `flambeee-team/requirements-handoff.md` (team tree, outside this repo PR diff). Zero code bytes, zero website bytes, zero dev harness bytes.
**Depends on:** `flambeee-team/design-handoff.md` Session 104 sections 0 to 6 (binding input, read before writing); `flambeee-team/session-plan.md` Session 104 (rulings A and 2, product bet, state translation, Wave 1 evidence); base `d28a164`. One docs branch from `origin/main` `d28a164`, exactly one docs PR against `main`.

## Summary

The 01:55 dev wave should start from written requirements, not from chat. This story puts four plain-language stories and the Session 104 decision record on main in one docs PR, plus the developer handoff in the team tree. The parent merges before the 01:55 dev wave or, per ruling A, the session falls to C with no cut.

## Scope

- `docs/stories/275-kerf-the-twenty-second-game-session104.md`, `276-kerf-hub-card-and-capture-cache-session104.md`, `277-kerf-proof-harness-and-roster-pins-session104.md`, `278-session104-docs-session104.md`, each with Given/When/Then functional criteria and Rook's design criteria in a separate block (Story 275 contract section 1.9; Stories 276, 277, 278 per-story design criteria), never merged into Quinn's blocks.
- `docs/design-decisions/036-session104-game22.md`: ruling A quoted in the parts that bind with ruling 2 guardrails, the product bet, state translation, the close-plan first-read record in the public-safe form (first read performed 2027-01-01 under the pre-registered plan, recorded in session artifacts only, no figure published in public docs, no threshold moved), the P0 noon-post defect described by paths and fix order with no traffic figure, the originality call (21-row falsification table summary, named non-reskins, the named gap), the mechanic record with pinned vectors, roster counts, gate order, release-wave handoff.
- Four Wave 1 artifacts byte-identical (sha256 in contract section 0.3): `docs/ember-candidates-session104.json` (new; `182f25ddd119abf9ffd874933627781239fb720aa0e17b0febd5026f5e9fb884`), `docs/ember-hot-ideas.json` (`5280a2789b130c1f5b4ed301c142a36ba7cfff5f3aeed0dc20316de7364883d3`), `docs/ember-inverted.json` (`ee18395834fdbe2c2ff16dfa325a1f844747d303c2c306b69ebe2172ab708f9b`), `docs/ember-seen-sources.json` (`e43e5993b9e54e7b4f56fcb041bf9a2c86f75169c80eab130d3fc6398a6952b8`). Re-copy, never regenerate.
- `flambeee-team/requirements-handoff.md` at `/home/jake/projects/flambeee/flambeee-team/requirements-handoff.md`: stories, owners, criteria summary, visual notes from the contract, open questions (explicitly none blocking; nothing parked on the CEO), plus a short note that the 02:55 release wave owns the P0 noon-post pre-flight (not a dev story).

## Out of scope

- No code, game, website, harness, script, cron, or config file in the docs PR. The pre-existing modified files from the 2026-12-31 migration sweep and untracked proof logs stay out of the commit unstaged; only the listed docs paths are staged, explicitly.
- No traffic figure, no read result, and no raw rollup number in any public docs file or PR text. The first-read result lives in `flambeee-team/` session artifacts only.
- No merging by Quinn: the parent verifies and merges so the files are on main before 01:55.

## Acceptance criteria summary (functional)

1. One docs branch from `d28a164`, exactly one open PR against `main`, diff touching only the listed `docs/` files; base stated in each story header.
2. Wave 1 artifacts hash to the section 0.3 values above; verified with `sha256sum` before commit and committed byte-identical, never edited.
3. Each story carries scope, out-of-scope, story-to-owner (275 and 276 Riven, 277 Kai, 278 Quinn), prioritization, exact contract numbers where relevant, Quinn's functional Given/When/Then, and Rook's design Given/When/Then in a separate labeled block.
4. Decision 036 quotes ruling A in the parts that bind and ruling 2's guardrails, states the bet, translation, originality call with the named gap, mechanic record and pinned vectors, roster counts, the P0 noon-post defect by paths and fix order, and the close-plan record in the public-safe form with no read result and no figure.
5. Public-copy discipline: no traffic figure, no read result, and no raw rollup number in stories, decision 036, or PR text; no em dashes; no AI tells; no hardware claim. If any drafted public line needs a traffic number to make sense, the line is wrong and is cut.
6. Truncation order if the wave is cut short: decision 036, story 275, then 276, 277, 278, then the handoff. Never cut: byte-identical artifacts, the one-PR rule, the separate-criteria-block rule, or the no-figure public rule.

### Functional BDD scenarios

```text
Given the docs PR diff, when I inspect it, then it touches only the
listed docs/ files, its base is d28a164, and the four Wave 1
artifacts hash to the section 0.3 values above.

Given stories 275 to 278 on main, when I read each one, then Rook's
design criteria sit in a separate block from the functional
criteria, each story names its owner and priority, and decision 036
quotes ruling A and carries the 21-row originality table summary.

Given decision 036, when I read its close-plan record, then it
states only that the pre-registered first read was performed
2027-01-01, is recorded in session artifacts only, published no
figure in public docs, and moved no threshold, with no read
result and no traffic figure anywhere in the file.

Given the requirements handoff, when I read it, then it lists every
story with owner and priority, summarizes the acceptance criteria,
carries the contract's visual notes, notes the 02:55 release-wave
P0 noon-post pre-flight, and states open questions explicitly
(none blocking, nothing parked on the CEO).
```

## Rook's design acceptance criteria (separate block, contract section 4)

Kept separate from Quinn's functional criteria above (contract section 4 rule).

```text
Given the docs PR diff, when I inspect it, then it contains only
docs/ paths plus the internal requirements handoff, stories 275 to
278 with separate design criteria blocks, decision 036 with the
public-safe close-plan record and no read result or figure
anywhere in docs/ bytes, and the four Wave 1 artifacts
byte-identical to their sha256 values.
```
