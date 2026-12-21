# Story 254: Session 97 release-stall gate (Session 98, P2)

**Status:** Ready for development (Session 98, 2026-12-21).
**Author:** Quinn, Business Analyst (requirements transcribing Rook's binding contract, `flambeee-team/design-handoff.md` section 5).
**Priority:** P2, tooling/ops.
**Assigned to:** **Kai** (tooling/ops).
**Files touched:** New `flambeee-team/release-gate.py` ONLY (stdlib only, single file, read-only). Kai never touches `website/`, `dev/`, cron config, or any state file in this story.
**Depends on:** `flambeee-team/design-handoff.md` Session 98 section 5 (Rook, binding); `flambeee-team/session-plan.md` Session 98 (root cause record, Gate 1 then Gate 2 sequencing); base `479afd7`. The 02:55 release job runs this gate at the end of Gate 1 and at the end of Gate 2 and records its output verbatim in `release-chain.md`.

## Summary

New `flambeee-team/release-gate.py`, stdlib only, single file, read-only. It exists because Session 97's 02:55 release job created local commit `1a0dee2` and stopped before push, Vigil, tag, release, and deploy (tool-call iteration limit mid-Wave 4; execution `6c8f0c0be0da4c7ca2d685ef69f4b984`, failed 2026-12-20 04:56:49 CST). The gate fails loudly in exactly that stall class: local work stranded ahead of origin, or the served site behind the repo heading or behind the newest release tag. It never posts, never DMs, never writes files, never edits git state. Exit discipline is pinned: 0 clean, 1 any ALERT, 2 usage or environment error. ERROR always dominates.

## Scope / functional requirements

FR-1 (checks, states, inputs, transitions, exact, contract section 5.1).

Inputs (CLI, all optional except `--self-test` exclusivity):

| Flag | Default | Meaning |
|---|---|---|
| `--repo PATH` | sibling `flambeee/` of the script's directory (`<script-dir>/../flambeee`) | repo working tree to inspect |
| `--served-url URL` | `https://flambeee.com/` | served index to fetch |
| `--timeout S` | 10 s (min 1, max 60) | per-fetch and per-git timeout |
| `--self-test` | off | run built-in fixtures only; no git, no network |

Check (a), ahead of origin: run `git -C <repo> rev-list --count origin/main..main`. Count > 0 emits `ALERT ahead: local main is {N} commit(s) ahead of origin/main`. Count 0 emits no alert line for (a). Missing `main` ref, missing `origin/main` ref, non-repo path, or git timeout is an ERROR (exit 2), never a silent pass.

Check (b), served behind: fetch the served URL once (GET, timeout per flag, one retry on transient failure), extract the first What's New version heading with the regex `<h3>v(\d+)\.(\d+)\.(\d+)` from the served bytes and from `<repo>/website/index.html`. Newest origin release tag: `git ls-remote --tags origin "v*.*.*"` filtered to `refs/tags/vX.Y.Z` (excluding `^{}` dereference lines), maximum by numeric tuple; if no tag parses, that sub-check is skipped with an `OK` line naming it skipped. Alerts: served version tuple less than repo heading tuple emits `ALERT served-behind-repo: served v{S} behind repo v{R}`; served less than newest tag tuple emits `ALERT served-behind-tag: served v{S} behind tag v{T}`. Versions render back as `vMAJOR.MINOR.PATCH`. Fetch failure after retry, missing heading on either side, or an unparseable version is an ERROR (exit 2) with line `ERROR served: <reason>` or `ERROR repo: <reason>`.

Output format (binding, one finding per line, nothing else on stdout):

```
ALERT ahead: local main is {N} commit(s) ahead of origin/main
ALERT served-behind-repo: served v{S} behind repo v{R}
ALERT served-behind-tag: served v{S} behind tag v{T}
OK ahead: local main synced with origin/main
OK served: served v{S} current
RESULT clean
```

Rules: alert lines print only for failed checks; `OK` lines print for passed checks (ahead-synced and served-current, served-current meaning served >= repo heading and served >= newest tag). Final line is exactly one of `RESULT clean` (exit 0), `RESULT alerts={N}` (exit 1), or `RESULT error` (exit 2). ERROR detail lines precede the final line. Stderr carries nothing on the clean/alert paths.

Exit discipline (pinned): 0 clean, 1 any ALERT, 2 usage or environment error (unknown flag, `--timeout` out of range, git unavailable, repo missing, ref missing, fetch failure, unparseable heading). ERROR always dominates: a run that hits an error exits 2 even if an alert was already found, and prints both the alert lines found and the error lines.

Side-effect contract (binding): the script never posts, never DMs, never writes files, never edits git state, never fetches with credentials. It runs `git rev-list` and `git ls-remote` read-only and one HTTPS GET (with one retry). The 02:55 release job runs it at the end of Gate 1 and at the end of Gate 2, and records the output verbatim in `release-chain.md`.

FR-2 (self-test fixtures, binding, contract section 5.2). `--self-test` injects fixture values for (aheadCount, served, repo, tag, fetchOk) and asserts exit code plus exact output lines per fixture:

| Fixture | ahead | served | repo | tag | fetch | Expected |
|---|---|---|---|---|---|---|
| `synced-current` | 0 | v0.76.0 | v0.76.0 | v0.76.0 | ok | exit 0, `OK ahead...`, `OK served...`, `RESULT clean` |
| `ahead-stranded` | 1 | v0.75.0 | v0.75.0 | v0.75.0 | ok | exit 1, `ALERT ahead: local main is 1 commit(s) ahead of origin/main`, `RESULT alerts=1` |
| `served-behind-repo` | 0 | v0.75.0 | v0.75.1 | v0.75.0 | ok | exit 1, `ALERT served-behind-repo: served v0.75.0 behind repo v0.75.1`, `RESULT alerts=1` |
| `served-behind-tag` | 0 | v0.75.0 | v0.75.0 | v0.75.1 | ok | exit 1, `ALERT served-behind-tag: served v0.75.0 behind tag v0.75.1`, `RESULT alerts=1` |
| `served-behind-both` | 2 | v0.74.0 | v0.75.1 | v0.75.1 | ok | exit 1, three ALERT lines, `RESULT alerts=3` |
| `fetch-failed` | 0 | - | v0.75.1 | v0.75.0 | fail | exit 2, `ERROR served: ...`, `RESULT error` |

Self-test prints one `PASS <fixture>` or `FAIL <fixture>` line per fixture and exits 0 only if all six pass, else 1. `--self-test` combined with any other flag is usage error exit 2. The Session 97 stall state (ahead 1, served v0.75.0, repo heading v0.75.0 on origin/main at the time, tag v0.75.0) maps to fixture `ahead-stranded`: the exact failure this gate exists to catch.

FR-3 (tuning constants, binding table, contract section 5.3).

| Name | Default | Min | Max | Single file location |
|---|---|---|---|---|
| `TIMEOUT_S` | 10 s | 1 | 60 | `flambeee-team/release-gate.py` constants (`--timeout`) |
| `SERVED_URL` | `https://flambeee.com/` | exact default | exact default | `flambeee-team/release-gate.py` constants (`--served-url`) |
| Fetch retries | 1 retry (2 attempts total) | exact | exact | `flambeee-team/release-gate.py` constants |
| Exit codes | clean 0 / alerts 1 / usage-error 2 | exact | exact | `flambeee-team/release-gate.py` |
| Findings format | `ALERT ...` / `OK ...` / `ERROR ...` / final `RESULT ...` | exact | exact | `flambeee-team/release-gate.py` |

FR-4 (edge cases G1-G6 and failure modes, exact, contract section 5.4).

- **G1. No tags on origin yet for a fresh remote.** Tag sub-check skips with a named OK line; repo-heading sub-check still binds. Never ERROR for an empty tag list.
- **G2. Served site unreachable (deploy down).** Fetch fails after retry: ERROR exit 2. A down site is never reported clean.
- **G3. Detached HEAD or no local `main`.** `rev-list` cannot run: ERROR exit 2 naming the missing ref. The 02:55 job works on `main` by contract, so this shapes up as an operator error, loudly.
- **G4. Version heading format drift.** If the What's New heading stops matching `<h3>vX.Y.Z`, both sides ERROR exit 2. Fixing the regex is a deliberate follow-up, not a silent widening in this story.
- **G5. Clock skew and caching proxies.** The served fetch uses a cache-busting query only if the first fetch fails (one retry); a stale cached page that parses still reports its true version, which is the correct alert all the same.
- **G6. `ls-remote` slowness.** Bounded by `--timeout`; on git timeout, ERROR exit 2 (cannot verify is not clean).

FR-5 (balance rationale for this story, contract section 5.6). No gameplay numbers. Determinism gates: the six fixtures pin every exit path; live runs are repeated twice by the 02:55 job (end of Gate 1, end of Gate 2) and both outputs are recorded in `release-chain.md`. A gate that disagrees with itself across the two runs is investigated as a gate defect, not retried silently.

## BDD scenarios

**Scenario 1: Ahead-of-origin stall is caught by name.**
Given a tree with local `main` one commit ahead of origin/main, when the gate runs, then it prints `ALERT ahead: local main is 1 commit(s) ahead of origin/main`, ends `RESULT alerts=1`, and exits 1. This is the Session 97 stall state (`ahead-stranded`).

**Scenario 2: Served site behind the repo heading alerts.**
Given served v0.75.0 while the repo heading reads v0.75.1, when the gate runs, then it prints `ALERT served-behind-repo: served v0.75.0 behind repo v0.75.1` and exits 1.

**Scenario 3: Served site behind the newest tag alerts.**
Given served v0.75.0 while the newest origin tag is v0.75.1, when the gate runs, then it prints `ALERT served-behind-tag: served v0.75.0 behind tag v0.75.1` and exits 1. Given served behind both repo and tag with local main 2 ahead, then all three ALERT lines print, the final line is `RESULT alerts=3`, and the exit is 1.

**Scenario 4: Clean state exits 0 with both OK lines.**
Given served current with origin and no tags ahead, when the gate runs, then both OK lines print (`OK ahead: local main synced with origin/main`, `OK served: served v{S} current`), `RESULT clean` ends, and the exit is 0. Stderr carries nothing.

**Scenario 5: Unreachable served site is an error, never clean.**
Given the served URL unreachable, when the gate runs, then it prints an `ERROR served:` line, ends `RESULT error`, exits 2, and never reports clean. The same holds for a missing `main` or `origin/main` ref, a non-repo path, a git timeout, an unknown flag, an out-of-range `--timeout`, or an unparseable heading on either side (`ERROR repo:` for the repo side); ERROR dominates any alert already found.

**Scenario 6: Self-test pins every exit path offline.**
Given `--self-test`, when it runs with no network and no git, then all six fixtures PASS (`synced-current`, `ahead-stranded`, `served-behind-repo`, `served-behind-tag`, `served-behind-both`, `fetch-failed`) and it exits 0. Combining `--self-test` with any other flag is usage error exit 2.

**Scenario 7: The gate is read-only in live use.**
Given any live run, when the tree and served site are inspected afterward, then no post was made, no DM sent, no file written, no git state edited, and no credentialed fetch occurred; only read-only `git rev-list` and `git ls-remote` and one HTTPS GET (with one retry) ran. The 02:55 job records the output verbatim in `release-chain.md` at the end of Gate 1 and Gate 2.

## Acceptance criteria

- **AC-1.** `flambeee-team/release-gate.py` exists as one stdlib-only read-only file implementing FR-1 exactly: check (a) via `git rev-list --count origin/main..main`, check (b) via one GET (one retry), the `<h3>v(\d+)\.(\d+)\.(\d+)` heading regex on served bytes and `<repo>/website/index.html`, and the newest-tag sub-check via `git ls-remote --tags origin "v*.*.*"` filtered to `refs/tags/vX.Y.Z` excluding `^{}` lines, maximum by numeric tuple, skipped with a named OK line when no tag parses (G1).
- **AC-2.** Output format byte-exact per FR-1: alert lines only for failed checks, OK lines for passed checks, ERROR detail lines before the final line, final line exactly one of `RESULT clean` / `RESULT alerts={N}` / `RESULT error`, nothing else on stdout, nothing on stderr on clean/alert paths.
- **AC-3.** Exit discipline pinned: 0 clean, 1 any ALERT, 2 usage or environment error; ERROR dominates (a run with both an alert and an error exits 2 and prints both).
- **AC-4.** All six fixtures of FR-2 pass under `--self-test` with no network and no git, exit 0; `--self-test` combined with any other flag exits 2. The Session 97 stall state maps to `ahead-stranded`.
- **AC-5.** CLI defaults exact per FR-3: `--repo` defaults to the sibling `flambeee/` of the script's directory, `--served-url` defaults to `https://flambeee.com/`, `--timeout` defaults to 10 s within [1, 60], fetch retries exactly 1 (2 attempts total).
- **AC-6.** Side-effect contract holds: never posts, never DMs, never writes files, never edits git state, never fetches with credentials; the 02:55 job runs it at the end of Gate 1 and Gate 2 and records output verbatim in `release-chain.md`.
- **AC-7.** Only `flambeee-team/release-gate.py` is created; zero `website/`, zero `dev/`, zero cron-config, zero state-file bytes touched.

## Design acceptance criteria (Rook, observable BDD, contract section 5.5, kept separate)

These are Rook's design acceptance criteria from contract section 5.5, transcribed verbatim. They are distinct from the functional criteria above. On conflict, the contract wins until amended in writing.

- **AC254-1.** Given a tree with local `main` one commit ahead of origin/main, When the gate runs, Then it prints `ALERT ahead: local main is 1 commit(s) ahead of origin/main`, ends `RESULT alerts=1`, and exits 1.
- **AC254-2.** Given served v0.75.0 while the repo heading reads v0.75.1, When the gate runs, Then it prints the served-behind-repo alert naming both versions and exits 1.
- **AC254-3.** Given served current with origin and no tags ahead, When the gate runs, Then both OK lines print, `RESULT clean` ends, exit 0.
- **AC254-4.** Given the served URL unreachable, When the gate runs, Then it prints an `ERROR served:` line, ends `RESULT error`, exits 2, and never reports clean.
- **AC254-5.** Given `--self-test`, When it runs with no network and no git, Then all six fixtures PASS and it exits 0.

## Plan B (binding, contract section 5.4, in cut order)

If `ls-remote` proves unreliable on this box in-wave, the tag source cuts to local `git tag --list "v*.*.*"` (fetched refs) with the substitution named in output; checks (a) and the repo-heading half of (b) never cut. Never cut: read-only operation, exit discipline, the six fixtures, or the no-post/no-write contract.

## Dependencies and collision notes

- Story 254 (Kai) touches ONLY `flambeee-team/release-gate.py` (new). Kai never touches `website/`, `dev/`, cron config, or any state file in this story. The script lives in `flambeee-team/`, outside the repo; it is not part of any PR commit.
- The gate is Gate 1/Gate 2 infrastructure: the 02:55 job runs it at the end of each gate and records output verbatim in `release-chain.md`. It cuts no release and posts nothing on its own.
- Contract is binding: if this story file and `flambeee-team/design-handoff.md` disagree, the contract wins until amended in writing.

## Out of scope (explicit)

OUT OF SCOPE: any `website/` byte; any `dev/` byte; any cron or config change; any state-file write (the script never writes files); any post or DM from the script; any git-state edit (rev-list and ls-remote are read-only); any credentialed fetch; any widening of the heading regex in this story (G4 is a deliberate follow-up); the local-tag Plan B substitution unless `ls-remote` proves unreliable in-wave; distribution action; traffic interpretation before 2026-12-31; hardware claims; combined release cut; history rewrite, force push, or force tag.

## Files touched

- New: `flambeee-team/release-gate.py` ONLY (outside the repo; uncommitted).
- No other file is touched by this story.

## Proof required in the dev record

PROOF: `--self-test` exit 0 with all six fixtures PASS (no network, no git); live `--repo`/`--served-url` runs recorded verbatim in the dev record matching FR-1 output lines and exit codes (ahead = ALERT exit 1, synced = OK, served behind repo = ALERT, served behind tag = ALERT, served current = `RESULT clean` exit 0, unreachable = `ERROR served:` `RESULT error` exit 2); busy/invalid invocations (unknown flag, out-of-range `--timeout`, `--self-test` combined with another flag) exit 2; zero posts, zero DMs, zero file writes, zero git-state edits verified by tree inspection after live runs. The 02:55 outputs at the end of Gate 1 and Gate 2 are recorded in `release-chain.md` by the release wave; a gate disagreeing with itself across the two runs is a gate defect, investigated, never retried silently.
