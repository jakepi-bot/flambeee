DEFERRED

# Story 212: TINT as the fifth Play today row, SPEC ONLY (Session 85, P2 DEFERRED)

**Status:** DEFERRED, not built this session. NOT FOR THE DEV WAVE. Spec only, bundled with 211 at the next content wave under a single cache bump.
**Author:** Quinn, Business Analyst.
**Priority:** P2 DEFERRED (parked by the jakebot ruling: two shell changes, one bump; adding the row today would force 46 to 47 alone, so it waits for 211).
**Assigned to:** **Quinn** (docs; not for the dev wave, no code today).
**Files touched:** none today. Future build session touches the hub Play today block, `dev/daily-loop-proof.py` (four rows to five with identity checks and a demonstrated red anchor), and one `website/sw.js` line (`CACHE_VERSION` 46 to 47, shared with 211, no second bump).
**Depends on:** `flambeee-team/design-handoff.md` Story 212 contract (Session 85, Rook); `flambeee-team/session-plan.md` scope (append-only TINT row after afterglow, one shared bump); Story 211 (shares the single 46 to 47 bump).

## Context

The hub Play today (`DAILY_ORDER`) block holds four rows (cinder, wordfire, trace, afterglow). TINT is absent by the Session 84 decision. The future fix appends TINT as the fifth row after afterglow: fixed order cinder, wordfire, trace, afterglow, tint. Nothing is built today: no hub change, no harness change, no cache bump, `sw.js` stays 46. This file is the binding spec the build session implements.

## Functional requirements (binding on the future build, not built today)

FR-1 (row, exact). Append-only. TINT appends after afterglow; the fixed order becomes cinder, wordfire, trace, afterglow, tint. No reorder, no insert, no removal. The new row carries identity fields (exact strings fixed by the build-session contract): `key` (`tint`), `name`, `desc`, `playLink` (`games/tint.html`).

FR-2 (render, exact). On hub load the Play today block renders five rows in the fixed order: cinder first, tint last. On reload and on offline warm cache the block renders the same five rows; the game page loads and plays with no network after the shared cache bump.

FR-3 (harness, exact). `dev/daily-loop-proof.py` grows from four rows to five with identity checks on all five rows and a demonstrated red anchor (for example the base without the TINT row exits non-zero naming the missing fifth row).

FR-4 (cache, exact). One `sw.js` line, `CACHE_VERSION` 46 to 47, shared with 211. Two shell changes, one bump. A second bump for the same wave is a FAIL of release hygiene. Precache entries grow by exactly the tint page entry (count fixed in the build session against the actual `PRECACHE_URLS` length then).

## Acceptance criteria (BDD, product-observable; DEFERRED, not run today)

1. Given the hub loads, when the Play today block renders, then five rows appear in the fixed order cinder, wordfire, trace, afterglow, tint, with tint last.
2. Given the TINT row, when read, then it carries the specified name, desc, and a Play link to `games/tint.html`.
3. Given the hub offline with a warm cache, when the player opens the TINT page from the row, then it loads and plays with no network.
4. Given the harness red anchor without the TINT row, when it runs, then it exits non-zero naming the missing fifth row.

## Design acceptance criteria (from Rook's contract, Story 212; DEFERRED, not run today)

- Scenario: Five rows. Given the hub loads, when the Play today block renders, then five rows appear in the fixed order cinder, wordfire, trace, afterglow, tint, with tint last.
- Scenario: Identity. Given the TINT row, when read, then it carries the specified name, desc, and a Play link to `games/tint.html`.
- Scenario: Offline. Given the hub offline with a warm cache, when the player opens the TINT page from the row, then it loads and plays with no network.
- Scenario: Red anchor. Given the harness red anchor without the TINT row, when it runs, then it exits non-zero naming the missing fifth row.

## Out of scope (DO NOT BUILD)

DO NOT BUILD: no edit to the hub, `dev/daily-loop-proof.py`, `website/sw.js`, or any file by any wave today. No reorder, no insert, no removal, no row art reflow that breaks 375x667. No version tag, blog, roadmap or What's New entry, Bluesky stage, deploy, or release chain by this story. Implementing this spec today is out of scope; the mitigation is the DEFERRED first line of this file, NOT FOR THE DEV WAVE in the requirements handoff, and a cut order naming only 208/209/210. The future build session proves: five-row render at desktop and 375x667, identity checks green, red anchor demonstrated, `sw.js` 46 to 47 exactly once shared with 211, zero extra bumps.

## Proof required in the dev record (future build session, not today)

PROOF (deferred): five-row render at desktop and 375x667 pasted; identity checks green; red anchor demonstrated exiting non-zero naming the missing fifth row; `sw.js` 46 to 47 exactly once shared with 211.
