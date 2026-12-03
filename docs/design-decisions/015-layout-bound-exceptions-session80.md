# 015 - Layout-bound exception class, Session 80 (2026-12-03)

Date: 2026-12-03. Session: 80 (ergonomics day). Status: accepted.
Stories: 191 (Riven), 192 (Kai), 193 (Riven docs rider). Contract:
`flambeee-team/design-handoff.md`, Session 80.

## Context

Five of the seven sub-44 controls reach a true 44x44 with a height-only
CSS change. Two cannot: Wordfire's ten-key rows (`10 x 44 + 9 x 5 gap =
485 px` does not fit 375, let alone 320) and Minesweeper's square board
cells (`9 x 44 = 396 > 375`; medium's 16 columns already clamp to the 18
px `MIN_CELL` and scroll). 44-wide keys or cells require a redesigned
keyboard or board, which is a design change, not an ergonomics pass.

## Decision

Two compliance classes. TRUE-44: both axes >= 44 CSS px (the five resized
controls). LAYOUT-BOUND: 44 on the short axis plus layout-max on the long
axis (Wordfire keys, Minesweeper cells), with measured ceilings recorded
in the pattern doc and asserted by `dev/ergonomics-proof.py`. LAYOUT-BOUND
is never PASS and never FAIL; it prints only with numbers inside the
arithmetic ceilings, and a missing number is a FAIL.

## Rationale

This is not a softened gate. A softened gate would pass the page despite
the numbers; this contract fails the page when a short axis is under 44,
fails it when a long axis drops below its floor (which is what would
happen if gaps or fonts were squeezed), and refuses to print the
bound label without the measured numbers. The ceilings are geometric
facts, not negotiated thresholds: the arithmetic above leaves no value
of key width that is both 44 and fits the row. The prohibition on
shrinking gaps or font (jakebot ruling, binding) closes the only path by
which 44-wide could be faked.

## Revisit condition

If a keyboard or board redesign ships (fewer keys per row, flexible board
geometry), the affected class graduates to TRUE-44 and the ceiling is
deleted. That is a new story with its own contract, not an edit to this
entry. Until then, no session relitigates whether 44-wide fits: the
arithmetic is in §191.4 and it does not change without a redesign.
