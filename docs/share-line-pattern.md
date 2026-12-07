# Share-line pattern

The rule, stated once: **one plain result line, one Copy button, one fallback,
the harness is the gate.**

Every game that shares a result ships the same three-part component: a plain
text result line the player can read and select, one `Copy result` button, and
one clipboard fallback for when the clipboard is denied or missing. Nothing
else. No new mechanism, no modal, no share sheet, no account.

This file is the single statement of the rule. The harness
(`dev/share-line-proof.py`) reads the shipped tree, never this prose, so a
typo here can never red a green game. On any mismatch between this doc and a
harness fixture, the harness fixture wins and this doc is corrected to it.

## Games that ship it today

Wordfire, TRACE, Cinder, Afterglow, TINT. Five games.

## Per-game rows: exact template and budget

| Game | Exact template | Budget |
|---|---|---|
| Cinder | `CINDER Day {D}: QUEST COMPLETE, streak {S}. https://flambeee.com/games/cinder.html` | `CINDER_SHARE_CHAR_BUDGET` 120 characters (fixture D=20786 S=4 measures 82) |
| Afterglow, daily | `AFTERGLOW Day {D}: {C} levels cleared. https://flambeee.com/games/afterglow.html` | `AG_SHARE_CHAR_BUDGET` 120 characters (fixture D=20786 C=2 measures 80) |
| Afterglow, free play | `AFTERGLOW free play: {C} levels cleared. https://flambeee.com/games/afterglow.html` | `AG_SHARE_CHAR_BUDGET` 120 characters (fixture C=2 measures 80) |
| TRACE, win | `TRACE Day {D}: EXIT REACHED in {M} moves, {P}% brushed. https://flambeee.com/games/trace.html` | `SHARE_CHAR_BUDGET` 120 characters |
| TRACE, lose | `TRACE Day {D}: OUT OF MOVES after 80 moves, {P}% brushed. https://flambeee.com/games/trace.html` | `SHARE_CHAR_BUDGET` 120 characters |
| Wordfire | header `Wordfire {G}/6`, then six rows of five glyphs (g = U+1F7E9, y = U+1F7E8, b = U+2B1B); the colorblind variant names `●` (U+25CF), `◇` (U+25C7), `✕` (U+2715) | grid shape, `ROWS` 6 and `COLS` 5 (no character budget) |
| TINT | `TINT Day {D}: {total}/500. https://flambeee.com/games/tint.html` | no character budget; covered by `dev/tint-proof.py` (Story 205), not `dev/share-line-proof.py` |

Templates are byte-exact: ASCII, single spaces, no trailing space, no double
space. The Wordfire grid fixture, rendered at the pinned day (answer `other`;
first guess `ybbgb`, second guess the answer), matching
`wordfire_fixture()` in `dev/share-line-proof.py` byte for byte:

```
Wordfire 2/6
🟨⬛⬛🟩⬛
🟩🟩🟩🟩🟩
⬛⬛⬛⬛⬛
⬛⬛⬛⬛⬛
⬛⬛⬛⬛⬛
⬛⬛⬛⬛⬛
```

The header count and the row colors are the page's rendered output at that
state. On any disagreement between this block and a harness fixture, the
harness wins and this block is corrected to it.

Status strings are not counted against any budget.

## Pinned-day rule

The day in the line is the displayed or pinned day, never a fresh call.

- Cinder pins `D` and `S` once, inside the `renderQuest()` completed-and-
  rewarded branch, and reuses both verbatim on copy.
- Afterglow pins `state.dayIndex` at `startRun` and builds the line from that
  plus the displayed `#hud-cleared` text.
- TRACE pins `triple.D` at `enterDraw()`.
- Wordfire carries no day.

A fresh day-index call (`getDayIndex()`, `Date.now()`) on any copy path is a
defect in every game. So is a storage read on a copy path.

## Spoiler rule per game

Each game's forbidden-token list is code-level and asserted by the harness.

- **Cinder: completion only.** No objective, label, kind, target, progress,
  reward XP or gold, monster name, or combat detail.
- **Afterglow: levels and mode only.** No level names, seed string, grid,
  hazard, move budget, or timer detail.
- **TRACE: displayed D, M, P only.** No skeleton, triple, ink, or grid
  internals.
- **Wordfire: grid without answer.** The live answer word never appears in
  the text.

## Status copy, verbatim

Granted path: `Copied`, displayed for `COPY_STATUS_MS` 2000 ms, with the
timer restarted on a repeat tap and no counter or state side effect.

Denied path, verbatim:

```
Copy unavailable. Select the result text and copy it.
```

A denied clipboard yields a line the player can select. Never a dead button,
never a silent no-op, and `Copied` never appears on a denied path.

## Tuning confirmation

| Constant | Value | Lives in |
|---|---|---|
| `CACHE_VERSION` | 44 | `website/sw.js` (exactly one line) |
| `PRECACHE_URLS` | 25 entries, byte-identical | `website/sw.js` |
| `CINDER_SHARE_CHAR_BUDGET` | 120 | `website/games/cinder.html` |
| `AG_SHARE_CHAR_BUDGET` | 120 | `website/games/afterglow.html` |
| `SHARE_CHAR_BUDGET` (TRACE) | 120 | `website/games/trace.html` |
| Wordfire grid | `ROWS` 6, `COLS` 5 | `website/games/wordfire.html` |
| `COPY_STATUS_MS` | 2000 ms | each sharing game file |
| Granted status | `Copied` | each sharing game file |
| Denied status | `Copy unavailable. Select the result text and copy it.` | each sharing game file |

The rule text lives in exactly one file: `docs/share-line-pattern.md`.

## Four-step rule for the next game

1. Name the exact template and budget in the contract.
2. Build the line only from displayed values, with the day pinned at render.
3. Copy the TRACE Copy-result behavior with zero new mechanism.
4. Gate on the harness (fixtures, spoiler audit, denied path) before the
   release claim.
