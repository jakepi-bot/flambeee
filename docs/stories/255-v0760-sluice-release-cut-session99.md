# Story 255: Ship v0.76.0 SLUICE, the seventeenth game (Session 99, P0)

**Status:** Ready (Session 99, 2026-12-22). One cut only. No new build.
**Author:** Quinn, Business Analyst.
**Priority:** P0, release/ops.
**Assigned to:** The 02:55 release wave (parent). This wave is the only actor that may merge PRs #383 and #384, write the release commit, tag, create the GitHub release, deploy, run Vigil, stage Bluesky, run the release gate, or write the release chain.
**Base commit:** `origin/main` `0012752` (Gate 1 v0.75.1 release commit plus copy fix). PRs #383 and #384 are open on this base with green Session 98 gates.
**Current published release:** v0.75.1 (tagged, published 2026-12-21T09:00:38Z, deployed, noon post 2026-12-21T12:05:32Z).
**Release target:** v0.76.0 SLUICE alone, per jakebot ruling A (Session 99, 2026-12-22 01:16 CST).
**Design contract:** `flambeee-team/design-handoff.md`, Session 99 (Rook, binding, section 1 for this story, section 0 for ruling and errata).
**Session plan:** `flambeee-team/session-plan.md`, Session 99 (ruling A, state translation, Story 255 scope).

## Summary

Ship the already-built seventeenth game SLUICE as v0.76.0. The 02:55 wave merges PR #383 (website game and hub files) and PR #384 (proof harness and roster pins), verifies the merged tree, lands one release commit on main, tags v0.76.0, publishes the GitHub release, deploys, verifies the live site, passes Vigil, stages the Bluesky announcement for the noon cron, and runs `release-gate.py`. No new game code and no change to shipped SLUICE bytes. The only new commits are the two merges and the one release commit.

## Scope / functional requirements

FR-1 (merge and verify, strict order step 1). Merge PR #383 then PR #384 with merge commits (no squash, no rebase, no force). Verify on `origin/main` before anything else: both heads (`80049ba260d2a13b7eb02555e68214d41fdebbd2` for #383, `a9c2055af61a161358d9781915220f5598daeafb` for #384, read from `gh pr view` at merge time, never from PR bodies) are ancestors of `origin/main`; the sluice game file is present; counts read 17 games, 6 apps, 24 pages, sitemap 24, cache 57, precache 30 with `./games/sluice.html` immediately after `./games/stow.html` and the sluice sitemap loc after the stow loc; the hero reads seventeen; `dev/sluice-proof.py` is present. Mergeable is not merged.

FR-2 (release commit, strict order step 2). One release commit on main, pushed, containing exactly:
- `BLOG.md`: Session 98 post prepended, newest on top. It records that Session 98 Gate 1 shipped v0.75.1 and that the SLUICE cut landed in Session 99. It does not claim Session 98 shipped v0.76.0. Plain punctuation, no em dashes, no AI tells, no traffic numbers, no hardware claim.
- `docs/roadmap.md`: v0.76.0 entry at the top of Current State.
- `website/index.html`: What's New moved from v0.75.1 to v0.76.0. Heading matches v0.76.0 and names SLUICE, states 17 games, and is consistent with cache 57.
- Sanctioned pin re-pins only: `dev/live-channel-proof.py` `HUB_VERSION` to v0.76.0 (and its What's New cache prose if the merged harness still names 56 in live expectations) and `dev/discovery-proof.py` S7 served-heading expectation to v0.76.0. No other file changes in the release commit. Dev PRs never touch What's New or those pins; this commit is their only writer.

FR-3 (tag and GitHub release). Annotated tag `v0.76.0` on the release commit, pushed. `gh release create v0.76.0` with notes naming the SLUICE mechanic (four jugs, neighbour pours, two exact marks), 17 games, touch and keyboard only wording, and no traffic numbers and no hardware claim. Verify the tag resolves to the release commit and the release is published, not draft.

FR-4 (deploy and live verify). Run `scripts/deploy-website.sh` (exit 0), then `--check` (exit 0). Live verify against served bytes: served heading v0.76.0, hero seventeen, cache 57, precache 30, sitemap 24, `dev/site-smoke.py` live PASS with 24/24 pages. Served bytes are the evidence. A green gate on paper is not a deployed build.

FR-5 (Vigil). Vigil reviews the release artifacts (release notes, blog post, What's New copy, staged Bluesky draft, commits) and returns PASS before public staging completes. On a block, fix the named copy or artifact with a follow-up commit and re-run Vigil. Never skip compliance and never force-tag past it.

FR-6 (Bluesky staging). Stage via `scripts/flambeee-stage-post.py`. Staging and `--check` both exit 0. Text is at most 280 graphemes, includes `https://flambeee.com`, names SLUICE, with zero em dashes, zero traffic numbers, and zero hardware claims. The noon cron posts it. The release wave never posts directly.

FR-7 (release gate run). Run `flambeee-team/release-gate.py` at the end of the gate. Record its exit and output verbatim for Story 256. Exit 0 (`RESULT clean`) is required for a clean cut. Exit 1 or 2 is recorded as the named open item with the alert or error lines. Never edit the gate to pass and never add it to the repo.

FR-8 (counts and formulas). After the cut: PAGES = 1 + 17 + 6 = 24 pages. SITEMAP_LOCS = 24. CACHE_VERSION = 57 (one bump from 56, one line, rides PR #383, verify and do not re-bump). PRECACHE_ENTRIES = 30. HERO_COUNT = 17. Version tuple (0, 76, 0). Version heading regex `<h3>v(\d+)\.(\d+)\.(\d+)` parses to (0, 76, 0) in repo and served. `ahead_count = git rev-list --count origin/main..main`; alert iff greater than 0. Served-behind alerts iff served tuple is behind repo heading or behind newest origin tag. Release-gate exits: 0 clean, 1 alerts, 2 error, error dominating. Timeout 10 s per fetch and per git command (range 1 to 60 s), fetch attempts 2.

FR-9 (copy constraints). Every authored string in this story uses plain punctuation, no em dashes, no AI tells, zero measurement numbers, no hardware or controller claim, and touch and keyboard only wording for SLUICE.

## BDD scenarios (functional, Quinn)

**Scenario 1: Merged state is verified before the release commit.**
Given PRs #383 and #384 merged on `origin/main`, When the tree is read, Then both heads are ancestors of `origin/main`, 17 game files and 6 app files exist, `sw.js` line 21 reads cache 57, precache holds 30 entries with sluice after stow, the sitemap holds 24 locs with the sluice loc after stow, the hero reads seventeen, and `dev/sluice-proof.py` is present.

**Scenario 2: Release commit touches only sanctioned surfaces.**
Given the release commit diff, When it is read, Then it touches only `BLOG.md` (Session 98 post prepended, newest on top), `docs/roadmap.md` (v0.76.0 entry), `website/index.html` (What's New heading v0.76.0), and the sanctioned pin lines of FR-2, with zero shipped game bytes changed.

**Scenario 3: Tag and release are published and correct.**
Given the tag and release on GitHub, When they are read, Then tag `v0.76.0` resolves to the release commit, the release is published (not draft), the notes name SLUICE and 17 games, and the notes contain no traffic numbers and no hardware claim.

**Scenario 4: Live site serves v0.76.0.**
Given the deployed site, When the live pages are fetched, Then the served heading reads v0.76.0, the hero reads seventeen, cache reads 57, precache reads 30, the sitemap reads 24, and `dev/site-smoke.py` live passes 24/24 pages.

**Scenario 5: Vigil passes before staging completes.**
Given the release artifacts, When Vigil reviews them, Then a PASS verdict is recorded. If Vigil blocks, When the named copy is fixed and Vigil re-runs, Then staging proceeds only after PASS.

**Scenario 6: Bluesky is staged, not posted.**
Given the staged post, When `--check` runs, Then it exits 0, the text is at most 280 graphemes, includes `https://flambeee.com`, names SLUICE, and contains no em dash, no traffic number, and no hardware claim, and nothing was posted directly.

**Scenario 7: Release gate exit is recorded honestly.**
Given the end-of-gate run, When `release-gate.py` runs, Then its finding lines and final `RESULT` line are printed, its exit code is recorded verbatim in the chain, and exit 0 is required for a clean cut or else the alert lines stand as the named open item.

**Scenario 8: Partial cut is reported partial.**
Given a blocked or truncated wave, When the state is reported, Then the exact state reached is named with evidence, the unreached steps are named open items in the last artifact that landed, and no pass is faked.

## Acceptance criteria (functional, Quinn)

- **AC255-F1.** Both PR heads are ancestors of `origin/main` after the merges, with counts 17 games, 6 apps, 24 pages, sitemap 24, cache 57, precache 30, hero seventeen.
- **AC255-F2.** Release commit diff matches FR-2 exactly (four surfaces, sanctioned pins only, zero shipped game bytes changed).
- **AC255-F3.** Tag `v0.76.0` on the release commit, pushed. GitHub release `v0.76.0` published, not draft, notes name SLUICE and 17 games, no traffic numbers, no hardware claim.
- **AC255-F4.** Deploy exit 0, deploy `--check` exit 0, `dev/site-smoke.py` live 24/24 PASS exit 0, served heading v0.76.0, hero seventeen, cache 57, precache 30, sitemap 24.
- **AC255-F5.** Vigil PASS recorded before Bluesky staging completes.
- **AC255-F6.** Bluesky staging exit 0 and `--check` exit 0, at most 280 graphemes, includes `https://flambeee.com`, names SLUICE, no em dash, no traffic number, no hardware claim. Direct posts: 0.
- **AC255-F7.** `release-gate.py` run once at end of gate, exit and output recorded verbatim. Exit 0 required for clean. Any other exit is the named open item.
- **AC255-F8.** `dev/sluice-proof.py` on merged main: 17/17 PASS, exit 0. Roster harnesses (`hub-truth`, `site-smoke --local`, `discovery` static): all exit 0 with counts 17/6/24, cache 57, precache 30, sitemap 24. Any FAIL stops the cut as a BLOCKED state with evidence preserved.
- **AC255-F9.** No v0.77.0 planned, attempted, or promised. No game 18, no new feature, no change to shipped SLUICE bytes. `release-gate.py` stays untracked outside the repo.

## Design acceptance criteria (Rook, observable BDD, contract section 1.5, kept separate)

These are Rook's design acceptance criteria for Story 255 from contract section 1.5. They stay separate from the functional criteria above. On conflict, the contract wins until amended in writing.

- **AC255-1.** Given `origin/main` after the merges, When the tree is read, Then both PR heads are ancestors of `origin/main`, 17 game files and 6 app files exist, `sw.js` line 21 reads cache 57, precache holds 30 entries with sluice after stow, the sitemap holds 24 locs with the sluice loc after stow, and the hero reads seventeen.
- **AC255-2.** Given the release commit, When its diff is read, Then it touches only `BLOG.md` (Session 98 post prepended, newest on top), `docs/roadmap.md` (v0.76.0 entry), `website/index.html` (What's New heading v0.76.0), and the sanctioned pin lines of section 1.3, with zero shipped game bytes changed.
- **AC255-3.** Given the tag and release, When they are read on GitHub, Then tag `v0.76.0` resolves to the release commit and the release is published (not draft) with notes naming SLUICE and 17 games and containing no traffic numbers and no hardware claim.
- **AC255-4.** Given the deployed site, When the live pages are fetched, Then the served heading reads v0.76.0, the hero reads seventeen, `site-smoke.py` live passes 24/24 pages, and served cache and precache read 57 and 30.
- **AC255-5.** Given the staged Bluesky post, When `--check` runs, Then it exits 0, the text is at most 280 graphemes, includes `https://flambeee.com`, names SLUICE, and contains no em dash, no traffic number, and no hardware claim; nothing was posted directly.
- **AC255-6.** Given the end-of-gate run, When `release-gate.py` runs, Then it prints its finding lines and final `RESULT ...` line, its exit code is recorded verbatim, and the exit is 0 for a clean cut or else the alert lines stand as the named open item.
- **AC255-7.** Given every authored string in this story (blog, roadmap, What's New, release notes, Bluesky), When read, Then plain punctuation holds throughout: zero em dashes, zero measurement numbers, SLUICE described as touch and keyboard only.

## Tuning constants (binding table, contract section 1.3)

| Name | Default (this cut) | Single file location |
|---|---|---|
| `CACHE_VERSION` | 57 (was 56) | `website/sw.js` line 21 (rides PR #383) |
| `PRECACHE_URLS` entries | 30 (was 29), sluice after stow | `website/sw.js` `PRECACHE_URLS` (rides PR #383) |
| Sitemap locs | 24 (was 23), sluice after stow | `website/sitemap.xml` (rides PR #383) |
| Hero string | `Seventeen games, one arcade. All free, all in your browser.` | `website/index.html` games head (rides PR #383) |
| What's New heading version | `v0.76.0` (was v0.75.1) | `website/index.html` What's New block; release commit only |
| Release tag | `v0.76.0` | git tag on the release commit |
| `HUB_VERSION` (live-channel) | `v0.76.0` (was `v0.75.1`) | `dev/live-channel-proof.py` line 63; release commit |
| Discovery S7 heading expectation | `v0.76.0` (was `v0.75.1`) | `dev/discovery-proof.py` S7 check; release commit |
| Discovery roster pins | `EXPECTED_CACHE` 57, `EXPECTED_PRECACHE` 30, `URL_COUNT` 24 | `dev/discovery-proof.py` lines 47-49 (rides PR #384) |
| Live-channel roster pins | 17 games / 23 leaf pages / cache 57 / precache 30 | `dev/live-channel-proof.py` constants (rides PR #384) |
| Bluesky grapheme budget | at most 280 graphemes, includes `https://flambeee.com` | `scripts/flambeee-stage-post.py` validation (run, do not edit) |
| Release-gate timeout | 10 s (range 1 to 60 s) | `flambeee-team/release-gate.py` (`TIMEOUT_S`) |
| Release-gate fetch attempts | 2 (one try plus one retry) | `flambeee-team/release-gate.py` (`FETCH_ATTEMPTS`) |
| Release-gate served URL | `https://flambeee.com/` | `flambeee-team/release-gate.py` (`SERVED_URL`) |
| Release-gate exits | clean 0 / alerts 1 / error 2 | `flambeee-team/release-gate.py` `evaluate()` |
| Measurement window end | 2026-12-31 | carried gate, no file edit this session |

Test-only pin rule: if a harness reds on the merged tree because a sanctioned pin was missed, the fix is a test-only pin edit in the release commit, never a served-byte edit. Cache 57 exactly, once. Never bump a second time to hide a stale pin.

## Edge cases, failure modes, Plan B

- **F255-1. Merge conflict.** Stop in `BLOCKED_MERGE`. Resolve only by inspecting the conflict against PR ownership. Never force-merge past an unexamined conflict and never edit shipped SLUICE bytes to make a merge trivial. If resolution needs product changes, the cut stops and both PRs stay open as the named open item.
- **F255-2. Stale pin.** Fix the pin in the release commit (test-only, zero served bytes) or correct the release commit per the tuning table, then re-run the failing check. Never weaken a check to green.
- **F255-3. Vigil blocks.** Fix the named copy or artifact (usual causes: em dash, hardware claim, traffic number, PII, inaccurate claim) with a follow-up commit, re-run Vigil, only then stage Bluesky.
- **F255-4. Deploy fails or serves stale bytes.** `BLOCKED_DEPLOY`: re-run deploy once, then `--check`, then read served bytes directly. If the served heading is not v0.76.0, the state is not deployed regardless of script output.
- **F255-5. Tag collision.** If `v0.76.0` already exists remotely, stop. Inspect whose commit it points at. Never force-tag over it and never create a second v0.76.0.
- **F255-6. Release-gate alerts after deploy.** Record verbatim in the chain (Story 256) as the named open item. Fix only by fixing the underlying state, never by editing the gate.
- **F255-7. Copy violations.** Fix before staging, in the same wave. Zero em dashes, zero measurement numbers, no hardware claim. SLUICE wording is touch and keyboard only.
- **F255-8. Tool-call budget runs short.** Truncate from the bottom in this order and no other: merges and merged-state verification, release commit, tag and GitHub release, deploy and live verification, Vigil and Bluesky staging, release-gate run. Whatever is not reached is written down as the named open item. A partial cut is reported partial, never faked.

**Plan B (unhappy path, in order):** (1) Merge conflict or moved head: stop at `BLOCKED_MERGE`, leave PRs open, escalate with the conflicting files named. Session 99 then ships nothing rather than shipping wrong. (2) Vigil or copy block: fix copy, re-run Vigil, continue. The cut does not proceed to public staging past a block. (3) Deploy failure after two documented attempts: tag and release stand, live state reported honestly as not deployed, redeploy is the named next-session first action. Never roll back the tag. (4) Budget truncation: land the highest completed prefix, record the exact state reached, carry the remainder forward by name into Story 256. Never cut: merged-state verification, live served-bytes check, Vigil, the no-direct-post rule, or the honest-record rule.

**No balance simulation in this story.** No gameplay number changes. Shipped SLUICE bytes are byte-identical to the Session 98 gated artifact. Balance evidence stands from Session 98 (sluice-proof 17/17, red anchor exit 2 with exactly 7 findings). Story 257 re-verifies identity; this story verifies release mechanics on the merged tree.

## Dependencies and collision notes

Depends on Story 257 READY (or an honest NOT_READY that the parent accepts in writing before merging). Depends on PRs #383 and #384 heads unchanged. Story 256 follows this story in the same wave. Only the 02:55 wave may execute these transitions. No dev PR touches What's New or the sanctioned pins.

## Out of scope

No v0.77.0, no game 18, no feature slice, no new game code, no change to shipped SLUICE bytes, no change to the other 16 games or 6 apps, no seventh app, no distribution action, no traffic numbers before 2026-12-31, no hardware claim, no FPS work, no `src/` work, no cron or config change, no adding `release-gate.py` to the repo, no history rewrite, no force push, no force tag, no second cut.

## Files touched by this story (02:55 wave)

Merges: PR #383 files (5 website files) and PR #384 files (12 `dev/*.py` files). Release commit: `BLOG.md`, `docs/roadmap.md`, `website/index.html` (What's New only), `dev/live-channel-proof.py` and `dev/discovery-proof.py` (sanctioned pin lines only).

## Proof required in the wave record

Merged-state read (1 pass, every section 0.3 post-merge value exact, both heads ancestors). `dev/sluice-proof.py` on merged main (1 run, 17/17 PASS, exit 0). Roster harnesses on merged main (1 run each, all exit 0). Deploy (1 run plus 1 `--check`, both exit 0). `dev/site-smoke.py` live (1 run, 24/24 PASS, exit 0). Vigil (1 review, PASS recorded). Bluesky staging (1 stage plus 1 `--check`, both exit 0). `release-gate.py` (1 run, exit recorded verbatim, exit 0 required for clean). No proof is retried silently to green.
