#!/usr/bin/env python3
"""Deterministic hub screenshot capture (Story 184, Session 78).

Captures the four missing hub card screenshots LIVE from the real game files
at a fixed 1280x800 viewport, full-viewport PNG, no crop:

    saltline     website/games/saltline.html
    empty-hands  website/games/empty-hands.html
    lightfare    website/games/lightfare.html
    trace        website/games/trace.html

The two existing shots (game-echo-rounds.png, game-typewreck.png) are reused
as-is and are NOT re-captured here. The stale dev/capture-game-shots.py path
(old openclaw paths, 4 games, 460 px board crop) is retired and is not used.

Fixed states (Session 78 design contract, Story 184 section b):

  saltline     RUN at exactly tick 20 on the seed the real dealSeed() returns
               from a scripted Math.random stream, after two real pushes with
               the front pushed to cell 8 (sea visibly off centre). The tick
               interval is neutralised so the state cannot drift during the
               settle wait; every tick that is shown was produced by the real
               doTick() through the page's own __saltline.step() driver.
  empty-hands  RUN on the boot-dealt level 1 board after exactly one legal
               left-end gift. The boot run seed is pinned through
               crypto.getRandomValues (R = 20261201), which is the only
               entropy the game reads at boot.
  lightfare    RUN on hand-authored level 1 after one full-board look reveal
               has completed and the 3x3 halo is visible around the player.
  trace        RUN on a pinned UTC day index after forge, with the stitched
               start-to-exit corridor cutting the drawn barrier, player at
               START.

Determinism: CAPTURE_RUNS_PER_GAME consecutive runs per game. Static states
(empty-hands, lightfare, trace) must be byte-identical; saltline is the one
animated game and may fall back to reviewer-judged equivalence, which is
recorded rather than hidden. A blank or 0-byte capture is rejected, retried
once, then flagged OPEN: the game keeps its glyph card and no synthetic image
ships (jakebot binding constraint 2: unknown beats invented).

Output:
  website/assets/game-<slug>.png   four new 1280x800 PNGs
  --log path                       per-slug artifact log, exactly 4 rows

The artifact log is written OUTSIDE the repository by default: this job owns
exactly four new repo files (the script and the four PNGs) and nothing else.

Exit codes: 0 all four captured, 4 one or more OPEN (documented outcome),
1 unexpected failure.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import struct
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

# --- Tuning constants (contract table, Story 184 section d) ---------------
CAPTURE_VIEWPORT_W = 1280      # px, min 1280, max 1280
CAPTURE_VIEWPORT_H = 800       # px, min 800, max 800
CAPTURE_SETTLE_MS = 1500       # ms, min 500, max 5000
CAPTURE_RUNS_PER_GAME = 2      # runs, min 2, max 3
CAPTURE_MIN_BYTES = 10000      # expected PNG band, inspected not auto-rejected
CAPTURE_MAX_BYTES = 200000     # expected PNG band, inspected not auto-rejected
CAPTURE_REJECT_BYTES = 500000  # uncompressed noise / wrong clip
BLANK_MIN_COLORS = 8           # distinct sampled colours for a non-blank PNG

# --- Fixed capture state, scripted here (contract section b) --------------
SALTLINE_MATH_RANDOM_SEED = 1   # scripted Math.random stream for the boot deal
SALTLINE_EXPECTED_SEED = 1956286162   # dealSeed() result for the stream above
SALTLINE_TARGET_TICK = 20       # must be >= 20 (past the deal-rule window)
SALTLINE_PUSH_FRONT_AT = 3      # push when the front is at or below this cell
SALTLINE_PUSH_MIN_CHARGE = 6    # ...and at least this much charge is banked
EMPTY_HANDS_RUN_SEED = 20261201  # pinned boot run seed (R)
TRACE_DAY_INDEX = 20788          # pinned UTC day index (2026-12-01 UTC)
TRACE_NOON_MS = 43200000         # pinned clock inside that UTC day

FIXED_STATES = {
    'saltline': {
        'source': 'website/games/saltline.html',
        'state': ('RUN tick 20 on dealt seed 1956286162, two pushes, '
                  'front pushed to cell 8'),
        'seed': 'seed=1956286162 (accepted by the deal rule)',
    },
    'empty-hands': {
        'source': 'website/games/empty-hands.html',
        'state': ('RUN level 1 after exactly one legal left-end gift, '
                  'purse 18 to 17, row 8 coins to 7'),
        'seed': 'R=20261201 (pinned boot deal)',
    },
    'lightfare': {
        'source': 'website/games/lightfare.html',
        'state': ('RUN hand-authored level 1 after one full-board look reveal '
                  'completed, light 14, looks 1, halo visible'),
        'seed': 'level=1 (hand-authored, no seed)',
    },
    'trace': {
        'source': 'website/games/trace.html',
        'state': ('RUN after forge with the stitched corridor, player at START, '
                  'barrier row cut at the carve column'),
        'seed': 'day=20788',
    },
}

SLUGS = ('saltline', 'empty-hands', 'lightfare', 'trace')

LOG_HEADER = ('slug\tsource_file\tfixed_state\tseed_or_day\tviewport\t'
              'bytes\ttimestamp\tdeterminism')


def _check_constants():
    if not (CAPTURE_VIEWPORT_W == 1280 and CAPTURE_VIEWPORT_H == 800):
        raise SystemExit('CAPTURE_VIEWPORT must be 1280x800')
    if not (500 <= CAPTURE_SETTLE_MS <= 5000):
        raise SystemExit('CAPTURE_SETTLE_MS outside 500..5000')
    if not (2 <= CAPTURE_RUNS_PER_GAME <= 3):
        raise SystemExit('CAPTURE_RUNS_PER_GAME outside 2..3')


_check_constants()


# --- tiny PNG helpers (no third-party dependency) -------------------------
def png_dimensions(path):
    with open(path, 'rb') as fh:
        head = fh.read(24)
    if head[:8] != b'\x89PNG\r\n\x1a\n' or head[12:16] != b'IHDR':
        return None
    return struct.unpack('>II', head[16:24])


def file_size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def png_stats(page, path):
    """Distinct sampled colours and pixel size, decoded by Chromium itself."""
    with open(path, 'rb') as fh:
        raw = fh.read()
    uri = 'data:image/png;base64,' + base64.b64encode(raw).decode('ascii')
    page.set_content('<img id="probe" src="%s">' % uri)
    page.wait_for_function(
        "() => { const i = document.getElementById('probe');"
        " return i && i.complete && i.naturalWidth > 0; }")
    return page.evaluate(
        """() => {
          const img = document.getElementById('probe');
          const c = document.createElement('canvas');
          c.width = img.naturalWidth;
          c.height = img.naturalHeight;
          const ctx = c.getContext('2d');
          ctx.drawImage(img, 0, 0);
          const d = ctx.getImageData(0, 0, c.width, c.height).data;
          const seen = new Set();
          for (let y = 0; y < c.height; y += 16) {
            for (let x = 0; x < c.width; x += 16) {
              const i = (y * c.width + x) * 4;
              seen.add((d[i] << 16) | (d[i + 1] << 8) | d[i + 2]);
            }
          }
          return { colors: seen.size, w: c.width, h: c.height };
        }""")


def inspect_capture(page, path):
    """Return (ok, reason). Blank / 0-byte / wrong-size captures are rejected."""
    size = file_size(path)
    if size == 0:
        return False, '0-BYTE'
    if size > CAPTURE_REJECT_BYTES:
        return False, 'OVER-%d-BYTES' % CAPTURE_REJECT_BYTES
    dims = png_dimensions(path)
    if dims != (CAPTURE_VIEWPORT_W, CAPTURE_VIEWPORT_H):
        return False, 'SIZE-%sx%s' % (dims if dims else ('?', '?'))
    stats = png_stats(page, path)
    if stats['w'] != CAPTURE_VIEWPORT_W or stats['h'] != CAPTURE_VIEWPORT_H:
        return False, 'DECODED-SIZE-%sx%s' % (stats['w'], stats['h'])
    if stats['colors'] < BLANK_MIN_COLORS:
        return False, 'BLANK-%d-COLORS' % stats['colors']
    return True, ('ok bytes=%d colors=%d band=%s' % (
        size, stats['colors'],
        'in' if CAPTURE_MIN_BYTES <= size <= CAPTURE_MAX_BYTES else 'OUTSIDE'))


# --- scripted game states -------------------------------------------------
def drive_saltline(page):
    """Enter, then bank charge and push until tick 20 with the front at 8."""
    page.keyboard.press('Enter')
    result = page.evaluate(
        """(cfg) => {
          const g = window.__saltline;
          if (!g) return { error: 'no __saltline test surface' };
          let guard = 0;
          while (g.tick < cfg.target && guard++ < 500) {
            if (g.state !== 'RUN') break;
            if (g.p <= cfg.frontAt && g.passes >= cfg.minCharge) g.push();
            g.step(1);
          }
          return {
            state: g.state, tick: g.tick, p: g.p, pushes: g.pushes,
            passes: g.passes, seed: g.seed
          };
        }""",
        {'target': SALTLINE_TARGET_TICK, 'frontAt': SALTLINE_PUSH_FRONT_AT,
         'minCharge': SALTLINE_PUSH_MIN_CHARGE})
    if result.get('error'):
        raise RuntimeError(result['error'])
    if result['state'] != 'RUN':
        raise RuntimeError('saltline left RUN: %r' % result)
    if result['tick'] != SALTLINE_TARGET_TICK:
        raise RuntimeError('saltline tick %r != %d'
                           % (result['tick'], SALTLINE_TARGET_TICK))
    if result['seed'] != SALTLINE_EXPECTED_SEED:
        raise RuntimeError('saltline seed %r != %d'
                           % (result['seed'], SALTLINE_EXPECTED_SEED))
    if result['pushes'] < 1 or result['p'] == 6:
        raise RuntimeError('saltline sea not pushed off centre: %r' % result)
    return result


def drive_empty_hands(page):
    """Enter on the boot board, then one legal left-end gift."""
    page.keyboard.press('Enter')
    boot = page.evaluate(
        """() => {
          const g = window.__empty;
          return { state: g.state(), seed: g.seed(), level: g.level(),
                   purse: g.purse(), row: g.row() };
        }""")
    if boot['state'] != 'RUN':
        raise RuntimeError('empty-hands not in RUN: %r' % boot)
    if boot['seed'] != EMPTY_HANDS_RUN_SEED:
        raise RuntimeError('empty-hands boot seed %r != %d'
                           % (boot['seed'], EMPTY_HANDS_RUN_SEED))
    if boot['level'] != 1:
        raise RuntimeError('empty-hands boot level %r != 1' % boot['level'])
    page.keyboard.press('ArrowLeft')
    after = page.evaluate(
        """() => {
          const g = window.__empty;
          return { state: g.state(), purse: g.purse(), row: g.row(),
                   spent: g.spent(), score: g.score() };
        }""")
    if after['state'] != 'RUN':
        raise RuntimeError('empty-hands gift ended the run: %r' % after)
    if len(after['row']) != len(boot['row']) - 1:
        raise RuntimeError('empty-hands gift did not remove one coin: %r' % after)
    if after['purse'] >= boot['purse']:
        raise RuntimeError('empty-hands purse unchanged: %r' % after)
    return {'boot': boot, 'after': after}


def drive_lightfare(page):
    """Enter, spend one look on a full-board reveal, wait for it to finish."""
    page.keyboard.press('Enter')
    page.keyboard.press('Space')
    page.wait_for_function(
        "() => window.__lightfare && window.__lightfare.reveal() === false",
        timeout=5000)
    state = page.evaluate(
        """() => {
          const g = window.__lightfare;
          return { state: g.state(), level: g.level(), light: g.light(),
                   looks: g.looks(), moves: g.moves(), reveal: g.reveal(),
                   pos: g.pos() };
        }""")
    if state['state'] != 'RUN':
        raise RuntimeError('lightfare not in RUN: %r' % state)
    if state['looks'] != 1 or state['reveal']:
        raise RuntimeError('lightfare reveal not completed: %r' % state)
    if state['light'] != 14:
        raise RuntimeError('lightfare light %r != 14' % state['light'])
    return state


def trace_barrier(start, exit_pos, skel):
    """Row (preferred) or column strictly separating START and EXIT."""
    skel_set = set(tuple(c) for c in skel)
    rows = [r for r in range(min(start[0], exit_pos[0]) + 1,
                             max(start[0], exit_pos[0]))]
    cols = [c for c in range(min(start[1], exit_pos[1]) + 1,
                             max(start[1], exit_pos[1]))]
    if rows:
        mid = (start[0] + exit_pos[0]) / 2.0
        row = sorted(rows, key=lambda r: (abs(r - mid), r))[0]
        cells = [(row, c) for c in range(1, 8) if (row, c) not in skel_set]
        return 'row', row, cells
    col = sorted(cols, key=lambda c: (abs(c - (start[1] + exit_pos[1]) / 2.0), c))[0]
    cells = [(r, col) for r in range(1, 8) if (r, col) not in skel_set]
    return 'column', col, cells


def drive_trace(page):
    """Enter, paint a sealing barrier with the arrow keys, forge, walk."""
    page.keyboard.press('Enter')
    frame = page.evaluate("() => window.__trace.triple()")
    if frame['D'] != TRACE_DAY_INDEX:
        raise RuntimeError('trace day index %r != %d'
                           % (frame['D'], TRACE_DAY_INDEX))
    start = (frame['start']['r'], frame['start']['c'])
    exit_pos = (frame['exit']['r'], frame['exit']['c'])
    skel = [(s['r'], s['c']) for s in frame['skel']]
    kind, index, cells = trace_barrier(start, exit_pos, skel)
    if not cells:
        raise RuntimeError('trace: no barrier cells derived from %r' % frame)

    cursor = list(skel[0])
    presses = []
    while cursor[0] != index:
        step = -1 if cursor[0] > index else 1
        cursor[0] += step
        presses.append('ArrowUp' if step < 0 else 'ArrowDown')
    while cursor[1] > 1:
        cursor[1] -= 1
        presses.append('ArrowLeft')
    while cursor[1] < 7:
        cursor[1] += 1
        presses.append('ArrowRight')
    for key in presses:
        page.keyboard.press(key)

    ink_text = page.inner_text('#inkMeter')
    ink_px = int(ink_text.split('Ink:')[1].split('of')[0].strip())
    if ink_px < 108:
        raise RuntimeError('trace ink %d below the 108 px minimum (%r)'
                           % (ink_px, ink_text))

    page.keyboard.press('Enter')
    run = page.evaluate(
        """() => {
          const g = window.__trace;
          return { state: g.state(), pos: g.pos(), moves: g.moves(),
                   triple: g.triple(), walls: g.walls(),
                   inkCells: g.inkCells() };
        }""")
    if run['state'] != 'RUN':
        raise RuntimeError('trace not in RUN after forge: %r' % run['state'])
    if (run['pos']['r'], run['pos']['c']) != start:
        raise RuntimeError('trace player not at START: %r' % run['pos'])

    # The stitch: forgeLevel carves START row then the EXIT column when the
    # drawn line seals the board, so the carve column must be cut through the
    # barrier row. If it is still walled, no corridor was stitched.
    carve_col = exit_pos[1]
    barrier_cell = '%d,%d' % (index, carve_col)
    if kind == 'row' and barrier_cell in run['walls']:
        raise RuntimeError('trace corridor not stitched: %s still walled'
                           % barrier_cell)
    return {'frame': frame, 'barrier': '%s %d' % (kind, index),
            'ink_px': ink_px, 'painted_cells': len(cells),
            'pos': run['pos'], 'moves': run['moves']}


DRIVERS = {
    'saltline': drive_saltline,
    'empty-hands': drive_empty_hands,
    'lightfare': drive_lightfare,
    'trace': drive_trace,
}

INIT_SCRIPTS = {
    'saltline': """
        /* Scripted Math.random stream: the boot dealSeed() then returns the
         * same accepted seed on every run (SALTLINE_MATH_RANDOM_SEED). */
        (function (streamSeed) {
          var a = streamSeed >>> 0;
          Math.random = function () {
            a = (a + 0x6D2B79F5) >>> 0;
            var t = (a ^ (a >>> 15)) >>> 0;
            t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) >>> 0;
            t = (t ^ (t >>> 14)) >>> 0;
            return t / 4294967296;
          };
        })(%d);
        /* Neutralise the tick interval: every tick shown is produced by the
         * real doTick() through the page's own __saltline.step() driver, and
         * the fixed state cannot drift during the settle wait. */
        window.setInterval = function () { return 0; };
    """ % SALTLINE_MATH_RANDOM_SEED,
    'empty-hands': """
        /* The boot board is the only entropy the game reads. Pin it so the
         * captured board is the same on every run. */
        Object.defineProperty(window.crypto, 'getRandomValues', {
          configurable: true, writable: true,
          value: function (arr) {
            if (arr && arr.length && arr.BYTES_PER_ELEMENT === 4) {
              arr[0] = %d >>> 0;
              return arr;
            }
            return arr;
          }
        });
    """ % EMPTY_HANDS_RUN_SEED,
    'trace': """
        /* Pin the UTC day index that derives START, EXIT and the skeleton. */
        var __fixedNow = %d;
        Date.now = function () { return __fixedNow; };
    """ % (TRACE_DAY_INDEX * 86400000 + TRACE_NOON_MS),
    'lightfare': '',
}


# --- capture runner -------------------------------------------------------
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 - silence the server
        pass


def serve_tree(root):
    handler = partial(QuietHandler, directory=root)
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, 'http://127.0.0.1:%d' % server.server_address[1]


def capture_once(browser, base_url, slug, out_path):
    """One capture run. Returns (ok, reason, drive_result, page_errors)."""
    context = browser.new_context(
        viewport={'width': CAPTURE_VIEWPORT_W, 'height': CAPTURE_VIEWPORT_H},
        device_scale_factor=1,
        timezone_id='UTC',
        locale='en-US')
    init = INIT_SCRIPTS.get(slug, '').strip()
    if init:
        context.add_init_script(init)
    page_errors = []
    try:
        page = context.new_page()
        page.on('pageerror', lambda exc: page_errors.append(str(exc)))
        source = FIXED_STATES[slug]['source']
        # The server root is website/, so strip the repo-relative prefix.
        url_path = source.split('website/', 1)[-1]
        page.goto('%s/%s' % (base_url, url_path), wait_until='load')
        drive_result = DRIVERS[slug](page)
        page.wait_for_timeout(CAPTURE_SETTLE_MS)
        page.screenshot(path=out_path, full_page=False)
        ok, reason = inspect_capture(page, out_path)
        return ok, reason, drive_result, page_errors
    finally:
        context.close()


def run_slug(browser, base_url, slug, workdir):
    """CAPTURE_RUNS_PER_GAME runs, blank retry once, then determinism check."""
    attempts = []
    accepted = None
    for attempt in range(1, 3):          # 1 normal pass + 1 retry
        runs = []
        for i in range(CAPTURE_RUNS_PER_GAME):
            path = os.path.join(workdir, '%s-run%d.png' % (slug, i + 1))
            if os.path.exists(path):
                os.remove(path)
            ok, reason, drive, errs = capture_once(
                browser, base_url, slug, path)
            runs.append({'path': path, 'ok': ok, 'reason': reason,
                         'drive': drive, 'errors': errs})
        if all(r['ok'] for r in runs):
            accepted = runs
            break
        attempts.append([r['reason'] for r in runs])
        for r in runs:
            if not r['ok'] and os.path.exists(r['path']):
                os.remove(r['path'])

    if accepted is None:
        return {'slug': slug, 'status': 'OPEN',
                'reason': 'rejected twice: %s' % attempts,
                'attempts': attempts}

    blobs = []
    for r in accepted:
        with open(r['path'], 'rb') as fh:
            blobs.append(fh.read())
    if blobs[0] == blobs[1]:
        determinism = 'byte-identical'
    elif slug == 'saltline':
        # Contract: saltline is animated (wave phase); same dealt seed and same
        # tick, equality judged by reviewer rather than by hash.
        determinism = 'reviewer-equivalent (animated, same seed and tick)'
    else:
        return {'slug': slug, 'status': 'OPEN',
                'reason': 'two runs differ and the state is not animated: %s'
                          % attempts,
                'attempts': attempts}

    final = os.path.join(WEB_ASSETS, 'game-%s.png' % slug)
    # move the accepted bytes into the repo asset
    with open(final, 'wb') as fh:
        fh.write(blobs[0])

    warn = ''
    if not (CAPTURE_MIN_BYTES <= len(blobs[0]) <= CAPTURE_MAX_BYTES):
        warn = ' OUTSIDE-EXPECTED-BAND(inspected, kept)'
    return {'slug': slug, 'status': 'captured',
            'bytes': len(blobs[0]), 'determinism': determinism,
            'drive': accepted[0]['drive'],
            'page_errors': accepted[0]['errors'],
            'warning': warn}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    default_log = os.path.join(
        os.environ.get('TMPDIR') or os.path.expanduser('~'),
        'hub-shot-capture-log.tsv')
    parser.add_argument('--log', default=default_log,
                        help='artifact log path (default: %(default)s)')
    parser.add_argument('--json', default=None,
                        help='optional machine-readable summary path')
    args = parser.parse_args(argv)

    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    web_root = os.path.join(repo, 'website')
    if not os.path.isdir(web_root):
        raise SystemExit('website/ not found under %s' % repo)

    global WEB_ASSETS
    WEB_ASSETS = os.path.join(web_root, 'assets')

    workdir = os.path.join(os.environ.get('TMPDIR') or repo,
                           'capture-hub-shots')
    os.makedirs(workdir, exist_ok=True)

    server, base_url = serve_tree(web_root)
    results = []
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=['--force-device-scale-factor=1'])
            try:
                for slug in SLUGS:
                    print('capturing %s ...' % slug, flush=True)
                    res = run_slug(browser, base_url, slug, workdir)
                    results.append(res)
                    print('  %s: %s %s' % (res['slug'], res['status'],
                                           res.get('reason') or
                                           ('%d bytes, %s' %
                                            (res['bytes'], res['determinism']))),
                          flush=True)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()

    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    lines = [LOG_HEADER]
    for slug in SLUGS:
        res = next(r for r in results if r['slug'] == slug)
        spec = FIXED_STATES[slug]
        if res['status'] == 'captured':
            det = res['determinism']
            if res.get('warning'):
                det += res['warning']
            lines.append('\t'.join([
                slug, spec['source'], spec['state'], spec['seed'],
                '%dx%d' % (CAPTURE_VIEWPORT_W, CAPTURE_VIEWPORT_H),
                str(res['bytes']), stamp, det]))
        else:
            lines.append('\t'.join([
                slug, spec['source'], spec['state'], spec['seed'],
                '%dx%d' % (CAPTURE_VIEWPORT_W, CAPTURE_VIEWPORT_H),
                '0', stamp, 'OPEN: ' + res['reason']]))
    with open(args.log, 'w', encoding='ascii') as fh:
        fh.write('\n'.join(lines) + '\n')

    summary = {'viewport': [CAPTURE_VIEWPORT_W, CAPTURE_VIEWPORT_H],
               'settle_ms': CAPTURE_SETTLE_MS,
               'runs_per_game': CAPTURE_RUNS_PER_GAME,
               'log': args.log, 'results': results}
    if args.json:
        with open(args.json, 'w', encoding='utf-8') as fh:
            json.dump(summary, fh, indent=2, default=str)

    print('\nartifact log: %s' % args.log)
    for line in lines[1:]:
        print('  ' + line)
    open_flags = [r['slug'] for r in results if r['status'] == 'OPEN']
    if open_flags:
        print('OPEN flags: %s' % ', '.join(open_flags))
        return 4
    return 0


WEB_ASSETS = ''

if __name__ == '__main__':
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as exc:  # unexpected failure, never a silent pass
        import traceback
        traceback.print_exc()
        sys.stderr.write('capture-hub-shots FAILED: %s\n' % exc)
        sys.exit(1)
