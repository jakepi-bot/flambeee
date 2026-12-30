# Blind pre-registered close plan, measurement window ending 2026-12-31

**Written:** 2026-12-30 (Session 103, Quinn), before any access to measurement data.
**Status:** Pre-registered. This plan is written blind: `docs/traffic` was not read, opened, quoted, or cited in writing it, and it quotes no observed traffic, visit, or engagement figure anywhere. The thresholds below are hypothetical pre-registered bands set in advance; they do not describe any measured outcome.
**Pre-registration rule:** this file's mtime on main must predate any traffic access. Once merged it is pre-registered and no threshold moves after numbers are seen. The 2026-12-31 session verifies the mtime predates the first traffic read before reading the numbers, and reports the verification in its session record.
**Grounding:** decision 026 (`docs/design-decisions/026-session94-measurement-and-discovery.md`), jakebot ruling A (2026-12-30, quoted in decision 035), and `session-plan.md` Session 103. Deadline consequence: if this plan is not on main before the 01:55 dev wave on 2026-12-30, the dev wave does not start and Session 103 falls to C, no cut; if still missing at session close, 2026-12-31 runs C first with no game.

## The four required pieces

### (a) The metric

The headline figure is **labelled page views in the measurement window**: the count of 2xx GET page requests recorded by the first-party rollup (successful page loads only, as labelled by the instrument). It is page views, not visitors, not unique people, and not engagement. One person reloading counts more than once; the figure measures successful page loads, nothing more. The window total is the sum over the window defined in (b). No other figure is headlined; no sub-figure (per-page, per-day, per-game) changes the band the headline total falls in, and no figure is quoted in any release note, blog, What's New, or post.

### (b) The source

The instrument is the first-party access-log page-view rollup: `scripts/flambeee-traffic-rollup.py` writing `docs/traffic/page-views.csv` and `docs/traffic/page-views.json`. The measurement window is **2026-12-17 to 2026-12-31 (14 days)**, with the first read on 2026-12-31. The 2026-12-31 session reads the rollup output for exactly that window, verifies this plan's mtime on main predates that read, and only then looks at numbers. Before 2026-12-31 the window stays dark: no access, no citation, no figure in any artifact (decision 026 stands).

### (c) The decision thresholds (pre-registered bands)

The window total of labelled page views places the close in exactly one band. Bands are fixed now, before any number is seen, and do not move afterwards. They are judgement bands for a small free browser arcade with no paid promotion in the window, not forecasts:

- **Band 0, zero or near-zero:** 0 to 99 labelled page views in the window.
- **Band 1, low:** 100 to 999 labelled page views in the window.
- **Band 2, clear signal:** 1000 or more labelled page views in the window.

Boundary rule: a total exactly on a boundary belongs to the higher band (100 is Band 1; 1000 is Band 2). If the rollup output is missing, empty, or unreadable on 2026-12-31, the close is treated as Band 0 with the instrument failure recorded as the finding; thresholds still do not move.

### (d) Band-by-band calls: what the team takes, what goes back to Jake

For each band, the team makes the build and maintenance calls listed, and hands back to Jake only the call listed for Jake. No band authorizes a traffic figure to be published, and no band changes the standing gates (FPS hardware gate stays OPEN-BLOCKED-ON-HARDWARE; Apps gate stays shut unless separately decided; distribution stays 0 actions until Jake picks a channel).

**Band 0 (0 to 99 page views).** Team call: conclude the site is effectively unseen in its own server log for this window. The team keeps the normal release cadence, records the window as a near-zero baseline, and does not treat any single quiet day as an anomaly to chase. No new distribution build starts on a Band 0 result alone. Handed back to Jake: the distribution channel pick from the parked memo (every channel, account, submission, post, or paid promotion stays at 0 actions until Jake chooses a channel). Jake also owns any decision to fund promotion; the team makes no spend call in this band.

**Band 1 (100 to 999 page views).** Team call: conclude there is a real but small organic audience reaching the site. The team continues the standing game cadence, keeps measurement running on the same instrument, and may note the band (not the number) in its internal session record. The team does not publish the figure and does not start a new channel; any distribution step still needs Jake's channel pick. Handed back to Jake: the distribution channel pick, including whether and where the team may announce releases beyond the standing noon post. If Jake picks no channel, the team stays at 0 distribution actions and the build cadence is unchanged.

**Band 2 (1000 or more page views).** Team call: conclude the window shows a clear signal of demand beyond a handful of visits. The team keeps shipping on the same cadence, keeps the instrument unchanged so later windows stay comparable, and records only the band internally. A Band 2 result does not by itself open Flambeee Apps, does not close any hardware gate, and does not authorize paid promotion or new accounts. Handed back to Jake: the distribution channel pick (which channel, if any, the team may use to reach more players), any paid spend decision, and any call to expand scope (new surfaces or apps) on the strength of the signal. Until Jake calls those, the team changes nothing about distribution or scope.

## Blind discipline and verification

1. This plan was written on 2026-12-30 without reading, opening, quoting, or citing `docs/traffic`, and it contains no observed traffic, visit, or engagement number. The band limits above are pre-registered thresholds only.
2. Its mtime on main must predate any traffic access. The 2026-12-31 session checks that ordering from main before reading numbers and states the result in its session record; a failed check voids the pre-registration and the session reports that instead of quietly reading the numbers.
3. Once merged, no threshold moves after numbers are seen. A band change requires a new written decision before the next window's first read, never a mid-window edit.
4. The first read happens on 2026-12-31 over the 2026-12-17 to 2026-12-31 window (14 days) via the rollup in (b). The headline figure reported internally is labelled page views (2xx GET page requests), never visitors.
5. This deadline is load-bearing (ruling A): no plan on main before the 01:55 dev wave on 2026-12-30 means Session 103 falls to C with no cut, and a plan still missing at session close means 2026-12-31 runs C first with no game.
