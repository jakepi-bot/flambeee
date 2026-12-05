# 016 — Cinder share line carries completion only, never the objective (Session 82)

Date: 2026-12-05. Author: Rook (Game Design). Status: decided, binding on Story 197.

## Context

The Session 82 plan gives Story 197 two instructions that pull in opposite
directions:

1. Scope section: the Cinder line "can be derived from values the panel
   already displays" (`renderQuest()` shows objective, progress/target,
   reward figures, COMPLETE status).
2. jakebot binding constraint 3: "Cinder's line carries quest completion
   only", and the honesty rule that the line is spoiler-safe by construction.

The daily quest is identical for every player on a given UTC day
(`determineQuestForDay(getDayIndex())`). Naming the objective, label, target,
or reward figures in a copyable line would broadcast today's quest to anyone
who has not played it yet. That is a spoiler leak, and the harness must fail
it, not eyeball it.

## Decision

Story 197's template carries exactly three payload fields: the pinned day
index D, the literal completion marker, and the pinned streak S. It never
carries the quest objective, label, kind, target, progress, reward XP, reward
gold, monster names, or combat internals, even though the panel displays most
of them.

Template (byte-exact, ASCII, 120-character budget):

```
CINDER Day {D}: QUEST COMPLETE, streak {S}. https://flambeee.com/games/cinder.html
```

## Consequences

- Quinn's Story 197 requirements must treat any objective/label/reward token
  in the copied text as a FAIL.
- Story 199's Cinder forbidden-token list is the five objective strings, the
  `QUEST_TYPES` labels, named monsters (Shadow Knight, Ancient Wyrm,
  Void Horror, Frost Giant and siblings), `BOSS_TIER`, and the reward-field
  names. Their absence is asserted in code on every harness run.
- The streak S is read from `computeQuestStreak(dayState)` pinned at the
  completed render, not from a fresh call on the copy path.
- Reversal rule: if a future session wants richer Cinder lines (objective or
  reward bragging), it must first show the spoiler audit passing with the
  richer template, and this record must be superseded, not silently ignored.
