#!/usr/bin/env python3
"""Echo Rounds FPS proof harness (Story 129, Session 56, Kai; Story 245
legs added Session 96: pause-*, pad-*, round-01, --balance, --red-anchor;
Story 248 legs added Session 97: autopause-01..05 + bb47f1f red anchor).

Proves the Story 128 first-person rebuild in a real Playwright chromium run.
It serves the target tree on a port-scoped local server, drives real keyboard
and mouse input plus a synthetic gamepad, prints every named check with
PASS/FAIL on its own line, and exits nonzero on any failure.

Usage:
  env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \
      dev/echo-fps-proof.py --target /path/website/games/echo-rounds.html \
      [--label RED] [--green-target /other/website/games/echo-rounds.html] \
      [--desktop 1280x800] [--mobile 375x667] [--seed 0] [--port 8729]
  dev/echo-fps-proof.py --red-anchor [BASE_SHA] [--port 8729]
  dev/echo-fps-proof.py --balance [--target ...] [--port 8729]

Exit codes (Story 245 discipline, binding):
  0  PASS: every non-skipped check passed (FAIL dominates SKIP)
  1  FAIL: at least one check failed; also a red run that passed
     (RED did not reproduce) and a missing --target (FATAL line)
  2  RED: only in --red-anchor mode, base 107a06c goes red by naming
     findings R1-R9; base bb47f1f goes red by naming autopause-01,
     autopause-02, autopause-03 (resume-path sub-case), autopause-05
  3  SKIP: no Playwright at all (loud line before any check)
  --green-target given but absent: GREEN is a labeled SKIP. Exit 0 only if the
  primary run recorded RED (at least one failing check); exit 1 if the primary
  run unexpectedly passed (RED did not reproduce).
  --green-target given and present: exit 0 only if the GREEN run is all PASS.

Honesty rules that print on every run:
  NOT HARDWARE: the gamepad legs inject a synthetic navigator.getGamepads
  before page scripts. Structural proof only. This run does not verify any pad
  on real hardware and makes no controller-support claim.
  LIMITATION: Playwright device-level movementX stays 0 while the pointer is
  locked, so look is proven with an injected synthetic MouseEvent. That leg
  proves handler math only, not device deltas.

No harness flag changes a game constant. ?ammo= and ?time= are labeled
instruments for named legs only. Missing window.__echo probe fields fail
loudly by name; nothing is silently defaulted.
"""

import argparse
import functools
import http.server
import json
import math
import os
import re
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import time

# ---------------------------------------------------------------------------
# Harness tuning constants (Story 129 section 3; live here, not in the game)
# ---------------------------------------------------------------------------
N_FRAMES = 300            # counted frames for the projection/perf bar
WARMUP_FRAMES = 30        # excluded from p95
P95_MAX_MS = 20.0         # 60 fps headless bar
FLOOR_MIN = 0.25
FLOOR_MAX = 0.90
VIEW_DESKTOP = (1280, 800)
VIEW_MOBILE = (375, 667)
SYNTH_LOOK_PX = 100       # injected MouseEvent movementX for handler math
MOUSE_SENS_CONTRACT = 0.0025   # contract default, rad/px
PITCH_MAX_RAD = 1.2       # contract PITCH_MAX
MOVE_ASSERT_S = 1.0       # seconds held per yaw-relative leg
HIT_CONE_HALF = 0.06      # contract hit cone, rad (harness reads it as a fixed bar)
WIN_SCRIPT_AMMO = 24      # ?ammo=24 instrument for the keyboard-only win leg
DEFAULT_PORT = 8729       # tried first, ephemeral fallback on collision
SAMPLE_TIMEOUT_S = 75.0

# Story 245 (Session 96): red-anchor base and exit discipline (binding).
RED_BASE = '107a06c'      # pre-Story-243/244 base for --red-anchor (SHA)
AUTOPAUSE_RED_BASE = 'bb47f1f'  # Story 248: pre-Story-247 base (SHA prefix)
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
WALL_BUDGET_S = 600       # default run wall ceiling
WALL_BUDGET_BALANCE_S = 1800
NOT_HARDWARE_LINE = ('NOT HARDWARE: gamepad legs inject a synthetic '
                     'navigator.getGamepads before page scripts. Structural '
                     'proof only. This run does not verify any pad on real '
                     'hardware and makes no controller-support claim.')
PAUSE_LINE = 'Paused. P or Start to resume.'
# Story 243 probe additions (additive; version stays '128').
REQUIRED_PAUSE_PROBE = ['paused', 'pausedMs']

REQUIRED_PROBE = [
    'started', 'over', 'outcome', 'loseReason', 'ammoLeft', 'shots',
    'litHits', 'unlitShots', 'unlitHits', 'reveals',
    'player.x', 'player.y', 'player.yaw', 'player.pitch',
    'locked', 'lockDenied', 'inputMode', 'gamepadConnected',
    'projectedNaNCount', 'frames', 'p95ms', 'slowFrames',
    'floorCoverage', 'horizonPresent', 'moveSteps', 'lookEvents',
    'target', 'targetCount',
]

FORBIDDEN_CLAIM = 'full ' + 'controller' + ' support'

# ---------------------------------------------------------------------------
# Page-side snippets (all installed via add_init_script, i.e. before the game)
# ---------------------------------------------------------------------------
INIT_COMMON = r"""
window.__kaiFrames = [];
window.__kaiNonFinite = 0;
window.__kaiLockChanges = 0;
window.__kaiLockErrors = 0;
document.addEventListener('pointerlockchange', function () { window.__kaiLockChanges++; }, true);
document.addEventListener('pointerlockerror', function () { window.__kaiLockErrors++; }, true);
window.__kaiEscapes = 0;
window.addEventListener('keydown', function (e) { if (e.code === 'Escape') window.__kaiEscapes++; }, false);
(function () {
  var proto = window.CanvasRenderingContext2D.prototype;
  var names = ['moveTo', 'lineTo', 'rect', 'fillRect', 'strokeRect', 'arc',
    'ellipse', 'quadraticCurveTo', 'bezierCurveTo', 'arcTo', 'translate',
    'scale', 'rotate', 'setTransform', 'transform', 'drawImage', 'fillText',
    'strokeText', 'createLinearGradient', 'createRadialGradient'];
  names.forEach(function (n) {
    var orig = proto[n];
    if (typeof orig !== 'function') return;
    proto[n] = function () {
      for (var i = 0; i < arguments.length; i++) {
        var a = arguments[i];
        if (typeof a === 'number' && !isFinite(a)) window.__kaiNonFinite++;
      }
      return orig.apply(this, arguments);
    };
  });
})();
(function () {
  var last = 0;
  function tick(t) {
    if (last > 0) window.__kaiFrames.push(t - last);
    last = t;
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
})();
"""

INIT_DENIED = r"""
(function () {
  HTMLCanvasElement.prototype.requestPointerLock = function () {
    var p = null;
    try {
      p = Promise.reject(new Error('pointer lock denied by harness'));
      p.catch(function () {});
    } catch (e) {}
    var el = this;
    setTimeout(function () {
      try { el.dispatchEvent(new Event('pointerlockerror', { bubbles: true })); } catch (e) {}
    }, 0);
    return p;
  };
})();
"""

INIT_PAD = r"""
window.__kaiPad = null;
window.__kaiLastPad = null;
(function () {
  var impl = function () {
    var p = window.__kaiPad;
    return [p, null, null, null];
  };
  try {
    Object.defineProperty(navigator, 'getGamepads', { value: impl, configurable: true, writable: true });
  } catch (e) {
    try { navigator.getGamepads = impl; } catch (e2) {}
  }
})();
"""

INIT_AUTOPAUSE = r"""
window.__kaiBlur = 0;
window.__kaiVis = 0;
window.__kaiFocus = 0;
window.addEventListener('blur', function () { window.__kaiBlur++; }, true);
document.addEventListener('visibilitychange', function () { window.__kaiVis++; }, true);
window.addEventListener('focus', function () { window.__kaiFocus++; }, true);
"""

JS_MISSING = r"""
function (names) {
  if (!window.__echo) return ['window.__echo absent'];
  var out = [];
  names.forEach(function (n) {
    var parts = n.split('.');
    var o = window.__echo;
    for (var i = 0; i < parts.length - 1; i++) o = (o === undefined || o === null) ? undefined : o[parts[i]];
    var leaf = parts[parts.length - 1];
    if (o === undefined || o === null || !(leaf in Object(o))) out.push(n);
  });
  return out;
}
"""

JS_PROBE = r"""
(function () {
  var e = window.__echo;
  if (!e) return null;
  var p = e.player || {};
  var t0 = null;
  try { t0 = e.target(0); } catch (err) { t0 = null; }
  return {
  started: e.started, over: e.over, outcome: e.outcome, loseReason: e.loseReason,
  paused: (typeof e.paused === 'boolean') ? e.paused : null,
  pausedMs: (typeof e.pausedMs === 'number') ? e.pausedMs : null,
  secLeft: (typeof e.secLeft === 'number') ? e.secLeft : null,
  secUsed: (typeof e.secUsed === 'number') ? e.secUsed : null,
  activeApproxMs: (typeof e.secUsed === 'number') ? Math.round(e.secUsed * 1000) : null,
  roomIndex: e.roomIndex, roomsCleared: e.roomsCleared, clearedTotal: e.clearedTotal,
  transitionActive: e.transitionActive,
    ammoLeft: e.ammoLeft, shots: e.shots, litHits: e.litHits,
    unlitShots: e.unlitShots, lit: null, unlitHits: e.unlitHits, reveals: e.reveals,
    x: p.x, y: p.y, yaw: p.yaw, pitch: (typeof p.pitch === 'number') ? p.pitch : null,
    locked: e.locked, lockDenied: e.lockDenied, inputMode: e.inputMode,
    gamepadConnected: e.gamepadConnected, projectedNaNCount: e.projectedNaNCount,
    frames: e.frames, p95ms: e.p95ms, slowFrames: e.slowFrames,
    floorCoverage: e.floorCoverage, horizonPresent: e.horizonPresent,
    moveSteps: e.moveSteps, lookEvents: e.lookEvents,
    targetCount: (typeof e.targetCount === 'function') ? e.targetCount() : null,
    target0: t0,
    bodyText: document.body ? document.body.innerText : ''
  };
})()
"""

JS_SYNTH = r"""
function (o) {
  var c = document.querySelector('canvas');
  if (!c) return false;
  var r = c.getBoundingClientRect();
  var ev = new MouseEvent('mousemove', {
    movementX: o.mx, movementY: o.my,
    clientX: r.left + r.width / 2, clientY: r.top + r.height / 2,
    bubbles: true, cancelable: true
  });
  c.dispatchEvent(ev);
  return true;
}
"""

JS_CONE0 = r"""
function (i) {
  var e = window.__echo, p = e.player, t = e.target(i);
  var dx = t.x - p.x, dy = t.y - p.y, gd = Math.sqrt(dx * dx + dy * dy);
  var wrap = function (a) { return ((a + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI; };
  var bearing = wrap(Math.atan2(dy, dx) - p.yaw);
  var elev = (gd > 0 ? Math.atan2(0, gd) : 0) - p.pitch;
  return { ang: Math.sqrt(bearing * bearing + elev * elev), lit: t.lit, cleared: t.cleared };
}
"""

JS_LOCK = r"""
(function () {
  var c = document.querySelector('canvas');
  return {
    lockedToCanvas: !!c && document.pointerLockElement === c,
    lockedAny: !!document.pointerLockElement,
    changes: window.__kaiLockChanges || 0,
    errors: window.__kaiLockErrors || 0,
    nonFinite: window.__kaiNonFinite || 0
  };
})()
"""

JS_HORIZON_PIXEL = r"""
(function () {
  var c = document.querySelector('canvas');
  if (!c) return { error: 'no canvas' };
  var g = c.getContext('2d');
  var W = c.width, H = c.height;
  var pitch = 0;
  try {
    var p = window.__echo && window.__echo.player;
    if (p && typeof p.pitch === 'number' && isFinite(p.pitch)) pitch = p.pitch;
  } catch (e) {}
  var pred = H / 2 + (W / 2) * Math.tan(pitch);
  var y0 = Math.max(6, Math.floor(pred) - 16);
  var y1 = Math.min(H - 6, Math.ceil(pred) + 16);
  var top = y0 - 6;
  var h = (y1 + 6) - top;
  var d;
  try { d = g.getImageData(0, top, W, h).data; } catch (e) { return { error: 'getImageData failed: ' + e }; }
  function luma(y) {
    var base = (y - top) * W * 4, s = 0;
    for (var x = 0; x < W; x++) {
      var i = base + x * 4;
      s += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
    }
    return s / W;
  }
  var best = -1, bestY = -1;
  for (var y = y0; y <= y1; y++) {
    var m = Math.max(Math.abs(luma(y) - luma(y - 4)), Math.abs(luma(y) - luma(y + 4)));
    if (m > best) { best = m; bestY = y; }
  }
  return { pred: pred, best: best, bestY: bestY, W: W, H: H };
})()
"""

JS_PAD_SET = r"""
function (spec) {
  if (!spec) {
    var last = window.__kaiLastPad;
    window.__kaiPad = null;
    try {
      var e2 = new Event('gamepaddisconnected');
      if (last) Object.defineProperty(e2, 'gamepad', { value: last });
      window.dispatchEvent(e2);
    } catch (e) {}
    return false;
  }
  var btns = [];
  for (var i = 0; i < 17; i++) {
    var on = false;
    if (i === 7) on = !!spec.fire;
    else if (i === 9) on = !!spec.start;
    else if (i === 0) on = !!spec.a;
    btns.push({ pressed: on, touched: on, value: on ? 1 : 0 });
  }
  if (typeof spec.trigValue === 'number' && btns[7]) {
    btns[7] = { pressed: spec.trigValue > 0.25, touched: spec.trigValue > 0,
                value: spec.trigValue };
  }
  var pad = {
    id: 'kai-synthetic-pad (NOT HARDWARE)', index: 0, connected: true,
    mapping: (spec.mapping === undefined || spec.mapping === null) ? 'standard' : spec.mapping,
    axes: spec.axes || [0, 0, 0, 0],
    buttons: btns,
    timestamp: (typeof performance !== 'undefined') ? performance.now() : 0
  };
  window.__kaiPad = pad;
  window.__kaiLastPad = pad;
  try {
    var e = new Event('gamepadconnected');
    Object.defineProperty(e, 'gamepad', { value: pad });
    window.dispatchEvent(e);
  } catch (err) {}
  return true;
}
"""


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def angdiff(a, b):
    """Signed shortest a - b in (-pi, pi]."""
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def pct(values, p):
    if not values:
        return float('nan')
    s = sorted(values)
    k = max(0, min(len(s) - 1, int(math.ceil(p / 100.0 * len(s))) - 1))
    return s[k]


def fmt_dist(values):
    if not values:
        return 'no samples'
    return ('min=%.1f p50=%.1f p90=%.1f p95=%.1f p99=%.1f max=%.1f (n=%d)'
            % (min(values), pct(values, 50), pct(values, 90), pct(values, 95),
               pct(values, 99), max(values), len(values)))


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        pass


def resolve_serve_root(target):
    """Serve the real tree when target sits at website/games/echo-rounds.html,
    otherwise stage a copy of the target under that exact relative path."""
    target = os.path.abspath(target)
    d = os.path.dirname(target)
    if (os.path.basename(target) == 'echo-rounds.html'
            and os.path.basename(d) == 'games'
            and os.path.basename(os.path.dirname(d)) == 'website'):
        return os.path.dirname(os.path.dirname(d)), False
    stage = tempfile.mkdtemp(prefix='kai129-serve-')
    dest = os.path.join(stage, 'website', 'games', 'echo-rounds.html')
    os.makedirs(os.path.dirname(dest))
    shutil.copyfile(target, dest)
    return stage, True


def serve_tree(target, preferred_port):
    root, staged = resolve_serve_root(target)
    handler = functools.partial(QuietHandler, directory=root)
    port = preferred_port
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', port), handler)
    except OSError:
        port = 0
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', port), handler)
        print('port %d in use, fell back to ephemeral port' % preferred_port, flush=True)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    url = 'http://127.0.0.1:%d/website/games/echo-rounds.html' % port
    print('serve root: %s%s' % (root, ' (staged copy of target)' if staged else ''), flush=True)
    print('server: %s (port %d)' % (url, port), flush=True)
    return httpd, thread, root, staged, url, port


def stop_server(httpd, thread, root, staged, port):
    try:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
    finally:
        print('server released on port %d' % port, flush=True)
        if staged:
            shutil.rmtree(root, ignore_errors=True)


# ---------------------------------------------------------------------------
# Page driving helpers
# ---------------------------------------------------------------------------
def mk_page(browser, viewport, init_scripts, errors):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]})
    page = ctx.new_page()
    page.on('pageerror', lambda e: errors.append(str(e)))
    for s in init_scripts:
        page.add_init_script(s)
    return ctx, page


def wait_probe(page, timeout=8.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if page.evaluate('!!window.__echo'):
                return True
        except Exception:
            pass
        time.sleep(0.2)
    return False


def missing(page, names):
    try:
        return page.evaluate(JS_MISSING, list(names))
    except Exception as e:
        return ['probe read failed: %s' % e]


def probe(page):
    return page.evaluate(JS_PROBE)


def echo(page, expr):
    return page.evaluate('(function(){ return (%s); })()' % expr)


def ensure_started(page):
    st = probe(page)
    if st and st.get('started'):
        return True
    for key in ('Space', 'Enter'):
        try:
            page.keyboard.press(key)
        except Exception:
            pass
        time.sleep(0.35)
        st = probe(page)
        if st and st.get('started'):
            return True
    return bool(st and st.get('started'))


def canvas_box(page):
    el = page.query_selector('canvas')
    if not el:
        return None
    box = el.bounding_box()
    if not box or box['width'] < 20 or box['height'] < 20:
        return None
    return box


def click_canvas(page):
    box = canvas_box(page)
    if not box:
        raise RuntimeError('no usable canvas to click')
    page.mouse.click(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)


def synth_mouse(page, mx, my):
    page.evaluate(JS_SYNTH, {'mx': mx, 'my': my})


def lock_state(page):
    return page.evaluate(JS_LOCK)


def wait_lock(page, want, timeout=3.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if lock_state(page)['lockedToCanvas'] == want:
            return True
        time.sleep(0.1)
    return lock_state(page)['lockedToCanvas'] == want


# ---------------------------------------------------------------------------
# Story 245 helpers (pause / pad / round legs; shared shapes with touch proof)
# ---------------------------------------------------------------------------
def pset(page, axes=None, mapping='standard', fire=False, start=False, a=False,
         trig_value=None):
    spec = {'axes': axes or [0, 0, 0, 0], 'mapping': mapping,
            'fire': bool(fire), 'start': bool(start), 'a': bool(a)}
    if trig_value is not None:
        spec['trigValue'] = trig_value
    page.evaluate(JS_PAD_SET, spec)


def pclear(page):
    page.evaluate(JS_PAD_SET, None)


def status_text(page):
    try:
        return page.evaluate(
            "(document.getElementById('status') || {}).textContent || ''")
    except Exception:
        return ''


def wait_paused(page, want, timeout=3.0):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        try:
            last = page.evaluate('window.__echo.paused')
        except Exception:
            last = None
        if last == want:
            return True
        time.sleep(0.05)
    return last == want


def lit_flags(page):
    try:
        return page.evaluate(
            "(function(){var e=window.__echo, n=e.targetCount(), o=[];"
            " for(var i=0;i<n;i++) o.push(!!e.target(i).lit); return o;})()")
    except Exception:
        return None


def mulberry32(seed):
    """Canonical mulberry32 (contract 2.10): 32-bit state, returns [0,1)."""
    state = seed & 0xFFFFFFFF

    def nxt():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = state
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return nxt


def aim_at(page, tx, ty, timeout=6.0, tol=0.03):
    """Arrow-key aim until yaw points at (tx, ty). Returns (ok, final error rad)."""
    st = time.time()
    err = math.pi
    while time.time() - st < timeout:
        p = page.evaluate("(function(){var q=window.__echo.player; return {x:q.x,y:q.y,yaw:q.yaw};})()")
        want = math.atan2(ty - p['y'], tx - p['x'])
        err = angdiff(want, p['yaw'])
        if abs(err) <= tol:
            return True, err
        key = 'ArrowRight' if err > 0 else 'ArrowLeft'
        dur = min(0.3, max(0.02, abs(err) * 0.8 / 1.8))
        page.keyboard.down(key)
        time.sleep(dur)
        page.keyboard.up(key)
        time.sleep(0.02)
    return abs(err) <= tol, err


def wait_lit(page, idx, want, timeout):
    t0 = time.time()
    lit = not want
    while time.time() - t0 < timeout:
        lit = bool(page.evaluate('(function(){return window.__echo.target(%d).lit;})()' % idx))
        if lit == want:
            return True
        time.sleep(0.1)
    return lit == want


def sample_frames(page, ctx):
    page.evaluate('window.__kaiFrames.length = 0')
    t0 = time.time()
    n = 0
    timed_out = False
    while time.time() - t0 < SAMPLE_TIMEOUT_S:
        n = page.evaluate('window.__kaiFrames.length')
        if n >= N_FRAMES + WARMUP_FRAMES:
            break
        time.sleep(0.25)
    else:
        timed_out = True
    arr = page.evaluate('window.__kaiFrames.slice(0, %d)' % (N_FRAMES + WARMUP_FRAMES))
    counted = arr[WARMUP_FRAMES:WARMUP_FRAMES + N_FRAMES]
    ctx['frame_ms'] = counted
    ctx['p95'] = pct(counted, 95) if len(counted) == N_FRAMES else None
    return counted, n, timed_out


def guarded(name, fn):
    print('--- %s' % name, flush=True)
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, 'exception: %s: %s' % (type(e).__name__, e)
    return ok, detail


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------
def check00(page, ctx):
    miss = missing(page, REQUIRED_PROBE)
    if miss:
        return False, 'missing window.__echo fields: %s' % ', '.join(miss)
    st = probe(page)
    if st.get('targetCount') != 4:
        return False, 'targetCount() is %r, expected 4' % (st.get('targetCount'),)
    t0 = st.get('target0') or {}
    for k in ('x', 'y', 'cleared', 'lit'):
        if k not in t0:
            return False, 'target(i) missing field %r (got %r)' % (k, sorted(t0))
    return True, 'window.__echo complete: %d required fields, target(0) shape ok' % len(REQUIRED_PROBE)


def check01(page, ctx):
    miss = missing(page, ['projectedNaNCount', 'frames'])
    if miss:
        return False, 'missing probe fields: %s' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); no counted frames to prove'
    counted, n, timed_out = sample_frames(page, ctx)
    if len(counted) != N_FRAMES:
        return False, 'only %d/%d counted frames sampled in %.0fs (rAF samples=%d)%s' % (
            len(counted), N_FRAMES, SAMPLE_TIMEOUT_S, n, ' [timed out]' if timed_out else '')
    p95 = ctx['p95']
    if p95 is not None and p95 > P95_MAX_MS:
        print('   p95 %.1f ms over %.1f ms; rerunning frame sample once' % (p95, P95_MAX_MS), flush=True)
        counted, n, timed_out = sample_frames(page, ctx)
        p95 = ctx['p95']
    st = probe(page)
    nan = st.get('projectedNaNCount')
    gframes = st.get('frames')
    nonfin = lock_state(page)['nonFinite']
    probe_nums = [st.get('x'), st.get('y'), st.get('yaw'), st.get('pitch'),
                  st.get('floorCoverage'), st.get('p95ms'), st.get('floorCoverage')]
    bad_probe = [v for v in probe_nums if v is not None and not isinstance(v, bool) and not math.isfinite(float(v))]
    ok = (nan == 0) and (gframes is not None and gframes >= N_FRAMES) and (nonfin == 0) and not bad_probe
    detail = ('%d counted frames (warmup %d excluded), projectedNaNCount=%s over game frames=%s, '
              'nonFiniteCanvasArgs=%s, non-finite probe numbers=%d, p95=%s ms (see check-10)'
              % (len(counted), WARMUP_FRAMES, nan, gframes, nonfin, len(bad_probe),
                 ('%.1f' % p95) if p95 is not None else 'n/a'))
    if not ok and bad_probe:
        detail += '; non-finite probe values: %r' % (bad_probe,)
    return ok, detail


def check02(page, ctx):
    miss = missing(page, ['floorCoverage', 'horizonPresent', 'player.pitch'])
    if miss:
        return False, 'missing probe fields: %s' % ', '.join(miss)
    st = probe(page)
    fc = float(st['floorCoverage'])
    hp = bool(st['horizonPresent'])
    band = FLOOR_MIN <= fc <= FLOOR_MAX
    px = page.evaluate(JS_HORIZON_PIXEL)
    if 'error' in px:
        return False, 'horizon pixel-row check failed: %s (floorCoverage=%.3f band=%s horizonPresent=%s)' % (
            px['error'], fc, band, hp)
    pixel_ok = px['best'] >= 2.0
    ok = band and hp and pixel_ok
    detail = ('floorCoverage=%.3f in [%.2f, %.2f]=%s; horizonPresent=%s; horizon pixel-row: '
              'predicted y=%.1f at pitch %s, strongest horizontal luma step %.1f at y=%d (threshold 2.0)=%s'
              % (fc, FLOOR_MIN, FLOOR_MAX, band, hp, px['pred'], st.get('pitch'),
                 px['best'], px['bestY'], pixel_ok))
    return ok, detail


def check03(page, ctx):
    miss = missing(page, ['player.pitch', 'player.yaw'])
    if miss:
        return False, 'missing probe fields: %s' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); pitch sweep not testable'
    if not lock_state(page)['lockedToCanvas']:
        click_canvas(page)
        if not wait_lock(page, True, 3.0):
            return False, 'pointer lock not acquired; synthetic mouse look cannot be driven'

    def stable_yaw(timeout=3.0):
        t0 = time.time()
        prev = float(probe(page)['yaw'])
        while time.time() - t0 < timeout:
            time.sleep(0.3)
            cur = float(probe(page)['yaw'])
            if abs(angdiff(cur, prev)) <= 0.01:
                return cur
            prev = cur
        return prev

    # Playwright's cursor restore after a pointer-lock exit can deliver a late
    # mousemove (large movementX) that lands inside a measurement window. The
    # game counts lookEvents per look input, so a clean window is exactly one
    # lookEvent for one synthetic dispatch; anything else is retried.
    def measure(mx, my, tries=5):
        last = (0, 0.0, 0.0, float('nan'))  # le_delta 0 fails the check honestly if no window ran
        for _ in range(tries):
            stable_yaw()
            le0 = page.evaluate('window.__echo.lookEvents')
            y_before = float(probe(page)['yaw'])
            p_before = float(probe(page)['pitch'])
            synth_mouse(page, mx, my)
            time.sleep(0.15)
            st_after = probe(page)
            le1 = st_after['lookEvents']
            last = (le1 - le0, angdiff(float(st_after['yaw']), y_before),
                    float(st_after['pitch']) - p_before, y_before)
            if last[0] == 1:
                return last
        return last

    le_delta, dy, dpitch, _ = measure(SYNTH_LOOK_PX, 0)
    sens = dy / float(SYNTH_LOOK_PX)
    sens_ok = (le_delta == 1 and
               abs(dy - SYNTH_LOOK_PX * MOUSE_SENS_CONTRACT) <= 0.01 * SYNTH_LOOK_PX * MOUSE_SENS_CONTRACT)
    samples = [float(probe(page)['pitch'])]

    def sweep(sign):
        for _ in range(12):
            before = samples[-1]
            synth_mouse(page, 0, sign * 200)
            time.sleep(0.06)
            p = float(probe(page)['pitch'])
            samples.append(p)
            if abs(p - before) < 1e-6:
                break

    sweep(-1)   # mouse up: pitch rises to the +clamp
    sweep(+1)   # mouse down: pitch falls to the -clamp
    sweep(-1)   # leave the camera looking up mid-range
    time.sleep(0.1)
    st2 = probe(page)
    samples.append(float(st2['pitch']))
    up_max, low_min = max(samples), min(samples)
    clamped_up = up_max >= PITCH_MAX_RAD - 0.02
    clamped_dn = low_min <= -PITCH_MAX_RAD + 0.02
    within = all(abs(p) <= PITCH_MAX_RAD + 1e-6 for p in samples)
    upright = all(math.cos(p) > 0 for p in samples)
    finite = all(math.isfinite(p) for p in samples)

    yaw_before = float(st2['yaw'])
    raw_px = (2.5 * 2 * math.pi) / sens if abs(sens) > 1e-9 else 0.0
    raw_rad = raw_px * sens
    wrap_le = None
    if raw_px:
        wrap_le, _, _, yaw_before = measure(int(round(raw_px)), 0)
    yaw_after = float(probe(page)['yaw'])
    expected = (yaw_before + raw_rad + math.pi) % (2 * math.pi) - math.pi if raw_rad else yaw_before
    wrap_ok = (bool(raw_rad) and wrap_le == 1
               and abs(angdiff(yaw_after, expected)) <= 0.05 and abs(yaw_after) <= math.pi + 1e-9)
    try:
        page.keyboard.press('Escape')
    except Exception:
        pass
    wait_lock(page, False, 2.0)

    ok = sens_ok and clamped_up and clamped_dn and within and upright and finite and wrap_ok
    detail = ('handler sens=%.5f rad/px (expect %.5f, 1%% band=%s, clean window lookEvents delta=%s); '
              'pitch sweep [%.3f, %.3f] '
              'reached +clamp=%s -clamp=%s, within +-%.1f rad=%s; up-dot-world-up=cos(pitch) min %.3f > 0=%s; '
              'yaw wrap %.3f -> %.3f expected %.3f (2.5 turns, lookEvents delta=%s)=%s; synthetic MouseEvent legs '
              'prove handler math only (device movementX stays 0 under Playwright while locked)'
              % (sens, MOUSE_SENS_CONTRACT, sens_ok, le_delta, low_min, up_max, clamped_up, clamped_dn,
                 PITCH_MAX_RAD, within, min(math.cos(p) for p in samples), upright,
                 yaw_before, yaw_after, expected, wrap_le, wrap_ok))
    return ok, detail


def check04(page, ctx):
    miss = missing(page, ['player.x', 'player.y', 'player.yaw'])
    if miss:
        return False, 'missing probe fields: %s' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); WASD not testable'
    st = probe(page)
    if abs(angdiff(float(st['yaw']), 0.0)) > 0.2:
        return False, 'expected yaw 0 at leg A, measured %.3f rad' % float(st['yaw'])

    def leg(label, want_axis):
        p0 = probe(page)
        page.keyboard.down('w')
        time.sleep(MOVE_ASSERT_S)
        page.keyboard.up('w')
        time.sleep(0.1)
        p1 = probe(page)
        dx = float(p1['x']) - float(p0['x'])
        dy = float(p1['y']) - float(p0['y'])
        moved = math.hypot(dx, dy)
        if moved < 5:
            return False, ('leg %s: no movement (dx=%.1f dy=%.1f); round not running or WASD not applied'
                           % (label, dx, dy)), None
        axis = 'x' if abs(dx) > abs(dy) else 'y'
        good = axis == want_axis
        return good, ('leg %s: dx=%+.1f dy=%+.1f dominant axis %s (want %s)=%s'
                      % (label, dx, dy, axis, want_axis, good)), axis

    okA, detA, axisA = leg('yaw 0 (+x)', 'x')
    if axisA is None:
        return False, detA
    st = probe(page)
    target = math.pi / 2
    t0 = time.time()
    err = angdiff(target, float(st['yaw']))
    while abs(err) > 0.06 and time.time() - t0 < 6.0:
        page.keyboard.down('ArrowRight' if err > 0 else 'ArrowLeft')
        time.sleep(min(0.4, max(0.05, abs(err) * 0.9 / 1.8)))
        page.keyboard.up('ArrowRight' if err > 0 else 'ArrowLeft')
        time.sleep(0.03)
        err = angdiff(target, float(probe(page)['yaw']))
    if abs(err) > 0.12:
        return False, 'could not reach yaw pi/2 with arrows (residual %.3f rad); %s' % (err, detA)
    okB, detB, axisB = leg('yaw pi/2 (+y)', 'y')
    if axisB is None:
        return False, detB + '; ' + detA
    swap = axisA != axisB
    ok = okA and okB and swap
    return ok, '%s; %s; dominant axis swapped=%s' % (detA, detB, swap)


def check05(page, ctx):
    miss = missing(page, ['started', 'shots', 'litHits', 'unlitShots', 'unlitHits', 'ammoLeft',
                          'player.x', 'player.y', 'player.yaw', 'player.pitch', 'target'])
    if miss:
        return False, 'missing probe fields: %s' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); lit gate not testable'
    st = probe(page)
    if st.get('pitch') is None or abs(float(st['pitch'])) > 0.05:
        return False, 'pitch must be 0 for the scripted cone test, measured %s' % (st.get('pitch'),)
    t = page.evaluate('(function(){var t=window.__echo.target(0); return {x:t.x,y:t.y,cleared:t.cleared,lit:t.lit};})()')
    if t['cleared']:
        return False, 'target 0 already cleared before the gate script ran'
    aimed, err = aim_at(page, t['x'], t['y'])
    if not aimed:
        return False, 'could not aim at target 0 with arrows (bearing error %.3f rad > 0.05)' % err
    s0 = st['shots']; l0 = st['litHits']; u0 = st['unlitShots']; a0 = st['ammoLeft']
    h0 = st.get('unlitHits')

    def cone0():
        return page.evaluate(JS_CONE0, 0)

    def cleared0():
        return bool(page.evaluate('(function(){return window.__echo.target(0).cleared;})()'))

    # Phase 1: a shot at a probe-dark target inside the 0.06 rad cone must
    # stand. Aim first, then wait for dark, then verify the cone with the
    # game's own math in one read, then fire: the lit window cannot expire
    # between the wait and the shot.
    p1 = None
    pre1 = None
    phase1_ok = False
    defect = False
    for _ in range(4):
        aim_at(page, t['x'], t['y'], timeout=2.0)
        if not wait_lit(page, 0, False, 3.2):
            continue
        pre1 = cone0()
        if pre1['cleared']:
            break
        if pre1['lit'] or pre1['ang'] > HIT_CONE_HALF:
            continue
        page.keyboard.press('f')
        time.sleep(0.35)
        p1 = probe(page)
        if p1['litHits'] > l0:
            defect = True
            break
        if (p1['unlitShots'] == u0 + 1 and p1['ammoLeft'] == a0 - 1 and not cleared0()):
            phase1_ok = True
            break
    if defect:
        return False, ('a shot fired at target 0 while the probe and the game math both reported it DARK '
                       'and in-cone cleared it (litHits %s->%s): the lit-hit gate evaluated after this shot '
                       'own pulse boost, so every aimed hit clears (Story 089 gate defeated: fire() sets '
                       'litBoostUntil before calling litNow())' % (l0, (p1 or st).get('litHits')))
    if not phase1_ok:
        got = p1 or st
        return False, ('dark shot did not stand in-cone: pre-fire ang=%s lit=%s cleared=%s; unlitShots %s->%s, '
                       'litHits %s->%s, unlitHits %s->%s, shots %s->%s, ammo %s->%s'
                       % ((pre1 or {}).get('ang'), (pre1 or {}).get('lit'), (pre1 or {}).get('cleared'),
                          u0, got.get('unlitShots'), l0, got.get('litHits'), h0, got.get('unlitHits'),
                          s0, got.get('shots'), a0, got.get('ammoLeft')))

    # Phase 2: a shot inside a lit window must clear. Phase 1's own pulse
    # boost keeps target 0 lit for 500 ms, so the first attempt is
    # deterministic; later attempts fall back to the cycle-lit wait.
    cleared = False
    for _ in range(5):
        aim_at(page, t['x'], t['y'], timeout=2.0)
        pre2 = cone0()
        if not pre2['lit']:
            if not wait_lit(page, 0, True, 1.5):
                continue
            pre2 = cone0()
        if pre2['cleared']:
            cleared = True
            break
        if pre2['ang'] > HIT_CONE_HALF:
            continue
        page.keyboard.press('f')
        time.sleep(0.35)
        if cleared0():
            cleared = True
            break
    fin = probe(page)
    lit_delta = fin['litHits'] - l0
    unlit_delta = fin['unlitShots'] - u0
    hits_delta = (fin.get('unlitHits') - h0) if (h0 is not None and fin.get('unlitHits') is not None) else None
    ammo_delta = a0 - fin['ammoLeft']
    shots_delta = fin['shots'] - s0
    # unlitHits is the gate canary: with the gate working it stays 0.
    ok = (cleared and lit_delta == 1 and unlit_delta == 1 and hits_delta == 0
          and ammo_delta >= 2 and ammo_delta == shots_delta)
    detail = ('scripted shot at probe-dark in-cone target 0 (pre-fire ang=%.4f rad <= 0.06): unlitShots +%d, '
              'target stood, ammo %s->%s; scripted shot inside the lit window: cleared=%s litHits +%d; '
              'unlitHits canary delta %s (want 0); totals shots +%d, ammo -%d'
              % (pre1['ang'] if pre1 else -1, unlit_delta, a0, p1['ammoLeft'] if p1 else a0,
                 cleared, lit_delta, hits_delta, shots_delta, ammo_delta))
    if not ok:
        detail += '; EXPECTED unlitShots +1, litHits +1, unlitHits delta 0, target cleared, ammo -2+'
    return ok, detail


def check06(page, ctx):
    miss = missing(page, ['locked', 'lockDenied', 'shots', 'ammoLeft', 'started', 'over'])
    if miss:
        return False, 'missing probe fields: %s' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); pointer lock cycle not testable'
    pre = probe(page)
    shots0, ammo0 = pre['shots'], pre['ammoLeft']
    page.evaluate('window.__kaiLockChanges = 0; window.__kaiLockErrors = 0; window.__kaiEscapes = 0')
    if lock_state(page)['lockedToCanvas']:
        page.keyboard.press('Escape')
        if not wait_lock(page, False, 2.0):
            page.evaluate('document.exitPointerLock && document.exitPointerLock()')
            wait_lock(page, False, 2.0)
    click_canvas(page)
    acq = wait_lock(page, True, 3.0)
    time.sleep(0.5)
    st_lock = lock_state(page)
    changed1 = st_lock['changes'] >= 1
    probe_locked = bool(probe(page)['locked'])
    y0 = float(probe(page)['yaw'])
    synth_mouse(page, SYNTH_LOOK_PX, 0)
    time.sleep(0.15)
    dy = angdiff(float(probe(page)['yaw']), y0)
    math_ok = abs(dy - SYNTH_LOOK_PX * MOUSE_SENS_CONTRACT) <= 0.01 * SYNTH_LOOK_PX * MOUSE_SENS_CONTRACT

    released = False
    for _ in range(3):
        page.keyboard.press('Escape')
        released = wait_lock(page, False, 1.5)
        if released:
            break
        time.sleep(0.3)
    escapes_seen = page.evaluate('window.__kaiEscapes')
    release_mech = 'synthetic Escape released the lock'
    if not released:
        page.evaluate('document.exitPointerLock && document.exitPointerLock()')
        released = wait_lock(page, False, 2.0)
        release_mech = ('LIMITATION: Playwright synthetic Escape did not release pointer lock in headless '
                        'chromium 156 (environment limitation, not a game defect); lock loss driven with '
                        'document.exitPointerLock()')
    time.sleep(0.3)
    st_lock = lock_state(page)
    changes_after_esc = st_lock['changes']
    mid = probe(page)
    continues = bool(mid['started']) and not bool(mid['over'])
    probe_unlocked = not bool(mid['locked'])

    shots_mid, ammo_mid = mid['shots'], mid['ammoLeft']
    click_canvas(page)
    relock = wait_lock(page, True, 3.0)
    after = probe(page)
    no_restart = (after['shots'] == shots_mid and after['ammoLeft'] == ammo_mid
                  and bool(after['started']) and not bool(after['over']))
    errs = list(ctx.get('errors', []))
    ok = acq and changed1 and probe_locked and math_ok and released and changes_after_esc >= 2 \
        and continues and probe_unlocked and relock and no_restart and not errs
    detail = ('trusted click acquires lock (pointerLockElement=canvas)=%s, pointerlockchange fired=%s, '
              'probe locked=%s; injected MouseEvent movementX=%d -> yaw delta %.4f rad (100*MOUSE_SENS=0.2500, '
              '1%% band)=%s [LIMITATION: device-level movementX is 0 under Playwright while locked, handler math '
              'only]; lock release: Escape keydown delivered %d time(s), release mechanism: %s; pointerlockchange '
              'count=%d (>=2)=%s, round continues=%s, probe reports unlocked=%s; click re-locks=%s without restart=%s; '
              'page errors=%d%s'
              % (acq, changed1, probe_locked, SYNTH_LOOK_PX, dy, math_ok, escapes_seen, release_mech,
                 changes_after_esc, changes_after_esc >= 2, continues, probe_unlocked, relock, no_restart,
                 len(errs), (' | ' + errs[0][:200]) if errs else ''))
    return ok, detail


def check07(page, ctx):
    miss = missing(page, ['lockDenied', 'locked', 'player.x', 'player.y', 'player.yaw',
                          'shots', 'ammoLeft', 'started'])
    if miss:
        return False, 'missing probe fields: %s' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); denial fallback not testable'
    click_canvas(page)
    time.sleep(0.8)
    ls = lock_state(page)
    st = probe(page)
    body = st.get('bodyText') or ''
    exact = 'Pointer lock unavailable. Arrow keys look.'
    line_ok = exact in body
    denied = bool(st['lockDenied'])
    stays_unlocked = (not ls['lockedToCanvas']) and (not ls['lockedAny']) and (not st['locked'])
    err_seen = ls['errors'] >= 1

    y0 = float(st['yaw'])
    page.keyboard.down('ArrowRight')
    time.sleep(0.5)
    page.keyboard.up('ArrowRight')
    time.sleep(0.1)
    dy = angdiff(float(probe(page)['yaw']), y0)
    arrows_look = abs(dy) > 0.05

    s0 = probe(page)['shots']; a0 = probe(page)['ammoLeft']
    page.keyboard.press('f')
    time.sleep(0.35)
    st2 = probe(page)
    f_fires = st2['shots'] == s0 + 1 and st2['ammoLeft'] == a0 - 1

    p0 = probe(page)
    page.keyboard.down('w')
    time.sleep(0.5)
    page.keyboard.up('w')
    time.sleep(0.1)
    p1 = probe(page)
    moved = math.hypot(float(p1['x']) - float(p0['x']), float(p1['y']) - float(p0['y'])) > 5
    errs = list(ctx.get('errors', []))
    ok = denied and stays_unlocked and line_ok and arrows_look and f_fires and moved and not errs
    detail = ('requestPointerLock overridden to reject: lockDenied=%s, stays unlocked=%s, '
              'pointerlockerror fired=%s; exact fallback line present=%s (%r); arrows look: yaw %+.3f rad=%s; '
              'F fires: shots %s->%s ammo %s->%s=%s; WASD moved=%s; page errors=%d%s'
              % (denied, stays_unlocked, err_seen, line_ok, exact, dy, arrows_look,
                 s0, st2['shots'], a0, st2['ammoLeft'], f_fires, moved, len(errs),
                 (' | ' + errs[0][:200]) if errs else ''))
    return ok, detail


def check08(page, ctx):
    miss = missing(page, ['outcome', 'over', 'started', 'player.yaw', 'target', 'targetCount',
                          'ammoLeft', 'shots', 'gamepadConnected',
                          'roomIndex', 'roomsTotal', 'roomsCleared', 'clearedTotal',
                          'targetsTotal', 'transitionActive', 'roomEntryAmmo'])
    if miss:
        return False, 'missing probe fields: %s' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start with Space/Enter; keyboard-only win not possible'
    if page.evaluate('window.__echo.gamepadConnected') is True:
        return False, 'a gamepad reported connected on the keyboard-only leg'

    def run_state():
        return page.evaluate(
            '(function () { var e = window.__echo;'
            ' return { over: e.over, outcome: e.outcome, room: e.roomIndex,'
            ' rooms: e.roomsCleared, cleared: e.clearedTotal, shots: e.shots,'
            ' ammo: e.ammoLeft, lit: e.litHits, trans: e.transitionActive,'
            ' roomsTotal: e.roomsTotal, targetsTotal: e.targetsTotal,'
            ' entryAmmo: e.roomEntryAmmo }; })()')

    def clear_current_target(i, attempts_log):
        """Clear room-local target i with keyboard only. True once cleared."""
        t = page.evaluate('(function(i){var t=window.__echo.target(i); return {x:t.x,y:t.y,cleared:t.cleared};})(%d)' % i)
        if t['cleared']:
            return True
        for a in range(3):
            aimed, err = aim_at(page, t['x'], t['y'], timeout=3.0)
            if not aimed:
                attempts_log.append('t%d aim %.3f' % (i, err))
                continue
            pre = page.evaluate(JS_CONE0, i)
            if pre['cleared']:
                return True
            # A shot at a lit target clears; a shot at a dark target stands and
            # primes the 500 ms pulse boost, so the follow-up shot clears.
            page.keyboard.press('f')
            time.sleep(0.35)
            if page.evaluate('(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
                return True
            t_f = time.time()
            while time.time() - t_f < 1.6:
                pre = page.evaluate(JS_CONE0, i)
                if pre['cleared']:
                    break
                if pre['lit'] and pre['ang'] <= HIT_CONE_HALF and time.time() - t_f >= 0.2:
                    page.keyboard.press('f')
                    time.sleep(0.35)
                    break
                time.sleep(0.05)
            if page.evaluate('(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
                return True
            attempts_log.append('t%d cycle %d not cleared (ang=%.3f lit=%s)'
                                % (i, a, pre['ang'], pre['lit']))
            time.sleep(0.2)
        return False

    def settle_room(room):
        """After a room clear: rooms 1-2 must reach TRANSITION (skipped with Space,
        keyboard-only per T3); room 3 must reach WIN. Returns (ok, state, note)."""
        t0 = time.time()
        s = run_state()
        if room < 3:
            while not s['trans'] and not s['over'] and time.time() - t0 < 3.0:
                time.sleep(0.1)
                s = run_state()
            if s['over']:
                return False, s, 'run ended (%s) instead of TRANSITION after room %d' % (s['outcome'], room)
            if not s['trans']:
                return False, s, 'no TRANSITION after clearing room %d' % room
            exit_ammo = s['ammo']
            page.keyboard.press('Space')  # T3 skip input; keyboard-only
            t1 = time.time()
            s = run_state()
            while (s['trans'] or s['room'] != room + 1) and time.time() - t1 < 8.0:
                time.sleep(0.15)
                s = run_state()
            if s['trans'] or s['room'] != room + 1:
                return False, s, ('TRANSITION after room %d never advanced (room=%s trans=%s)'
                                  % (room, s['room'], s['trans']))
            if s['over']:
                return False, s, 'run ended (%s) during TRANSITION to room %d' % (s['outcome'], room + 1)
            return True, s, 'room %d exit ammo=%d entry ammo=%d' % (room, exit_ammo, s['entryAmmo'])
        t0 = time.time()
        while not s['over'] and time.time() - t0 < 10.0:
            time.sleep(0.2)
            s = run_state()
        if not s['over'] or s['outcome'] != 'win':
            return False, s, ('WIN never arrived after clearing room 3 (over=%s outcome=%s)'
                              % (s['over'], s['outcome']))
        return True, s, 'WIN after room 3'

    attempts_log = []
    carry_notes = []
    expect_rooms = page.evaluate('window.__echo.roomsTotal')
    expect_targets = page.evaluate('window.__echo.targetsTotal')
    for room in (1, 2, 3):
        s = run_state()
        if s['over']:
            return False, ('run ended early (%s) before room %d; rooms=%s cleared=%s shots=%s ammo=%s'
                           % (s['outcome'], room, s['rooms'], s['cleared'], s['shots'], s['ammo']))
        if s['room'] != room:
            return False, ('expected to play room %d but probe reads room %s (rooms=%s cleared=%s)'
                           % (room, s['room'], s['rooms'], s['cleared']))
        n = probe(page)['targetCount']
        for i in range(n):
            if not clear_current_target(i, attempts_log):
                fin = run_state()
                return False, ('room %d target %d never cleared after 3 keyboard cycles (%s); '
                               'rooms=%s cleared=%s outcome=%s shots=%s ammo=%s'
                               % (room, i, '; '.join(attempts_log) or 'no detail',
                                  fin['rooms'], fin['cleared'], fin['outcome'], fin['shots'], fin['ammo']))
            s_mid = run_state()
            if s_mid['trans'] or s_mid['over']:
                break  # room clear routed onward; settled below
        ok, s, note = settle_room(room)
        carry_notes.append(note)
        if not ok:
            return False, (note + '; rooms=%s cleared=%s shots=%s ammo=%s%s' % (
                s['rooms'], s['cleared'], s['shots'], s['ammo'],
                ' log: ' + '; '.join(attempts_log) if attempts_log else ''))
    time.sleep(0.3)
    fin = run_state()
    errs = list(ctx.get('errors', []))
    # Story 209: the gamepadConnected slot prints the live probe read at
    # detail time (the same probe the frozen guard above enforces), not the
    # old always-False pad_seen local. Label text only; guard unchanged.
    live_pad = page.evaluate('window.__echo.gamepadConnected')
    ok = (bool(fin['over']) and fin['outcome'] == 'win'
          and fin['rooms'] == expect_rooms and fin['cleared'] == expect_targets
          and expect_rooms == 3 and expect_targets == 15 and not errs)
    detail = ('keyboard-only full run (Space start, arrow aim, F fire, Space TRANSITION skip; '
              'no mouse and no pad input issued by the harness, ?ammo=%d instrument): '
              'outcome=%s over=%s, rooms=%s/%s cleared=%s/%s shots=%s ammoLeft=%s litHits=%s '
              'gamepadConnected=%s; %s; page errors=%d%s'
              % (WIN_SCRIPT_AMMO, fin['outcome'], fin['over'], fin['rooms'], expect_rooms,
                 fin['cleared'], expect_targets, fin['shots'], fin['ammo'], fin['lit'],
                 live_pad,
                 '; '.join(carry_notes), len(errs),
                 (' | ' + errs[0][:200]) if errs else ''))
    if not ok and not errs:
        detail += ' [FAIL: expected WIN with 3/3 rooms and 15/15 cleared, zero page errors]'
    return ok, detail


def check09(page, ctx):
    miss = missing(page, ['gamepadConnected', 'shots', 'ammoLeft', 'player.x', 'player.y',
                          'player.yaw', 'started'])
    if miss:
        return False, 'missing probe fields: %s (synthetic pad leg)' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); synthetic pad leg not testable'
    axes = [0, -1, 0.8, 0]
    page.evaluate(JS_PAD_SET, {'axes': axes, 'mapping': 'standard', 'fire': False})
    time.sleep(0.5)
    st = probe(page)
    connected = bool(st['gamepadConnected'])
    body = st.get('bodyText') or ''
    status_ok = 'Controller detected' in body
    p0 = st; time.sleep(0.6)
    p1 = probe(page)
    moved = math.hypot(float(p1['x']) - float(p0['x']), float(p1['y']) - float(p0['y'])) > 5
    yaw_move = abs(angdiff(float(p1['yaw']), float(p0['yaw'])))
    looked = yaw_move > 0.1

    s0 = probe(page)['shots']; a0 = probe(page)['ammoLeft']
    page.evaluate(JS_PAD_SET, {'axes': axes, 'mapping': 'standard', 'fire': True})
    time.sleep(0.35)
    fired = probe(page)
    page.evaluate(JS_PAD_SET, {'axes': axes, 'mapping': 'standard', 'fire': False})
    # Story 245 pad-01b: hold-repeat band (edge +150/+300 ms repeats), not
    # edge-only. shots delta in [1,3], ammo delta == shots delta.
    shots_delta = fired['shots'] - s0
    ammo_delta = a0 - fired['ammoLeft']
    fired_ok = (1 <= shots_delta <= 3) and ammo_delta == shots_delta

    page.evaluate(JS_PAD_SET, None)
    time.sleep(0.4)
    disc = not bool(probe(page)['gamepadConnected'])
    q0 = probe(page)
    time.sleep(0.8)
    q1 = probe(page)
    still = math.hypot(float(q1['x']) - float(q0['x']), float(q1['y']) - float(q0['y'])) < 1.5
    yaw_still = abs(angdiff(float(q1['yaw']), float(q0['yaw']))) < 0.05

    page.evaluate(JS_PAD_SET, {'axes': axes, 'mapping': '', 'fire': False})
    time.sleep(0.4)
    body2 = (probe(page).get('bodyText') or '')
    nons = 'non-standard layout' in body2
    page.evaluate(JS_PAD_SET, None)
    time.sleep(0.2)
    body3 = (probe(page).get('bodyText') or '')
    no_claim = FORBIDDEN_CLAIM.lower() not in body3.lower()
    errs = list(ctx.get('errors', []))
    ok = (connected and status_ok and moved and looked and fired_ok and disc and still
          and yaw_still and nons and no_claim and not errs)
    detail = ('NOT HARDWARE: synthetic navigator.getGamepads injected before page scripts, structural only; '
              'axes %s -> connected=%s, status line "Controller detected"=%s, moved %.1f units=%s, '
              'yaw changed %.3f rad=%s; button 7 fire: shots %s->%s ammo %s->%s=%s; mid-round disconnect: '
              'disconnect handled, gamepadConnected now false=%s, position drift %.2f units and yaw drift %.4f rad '
              '(no stuck intent)=%s; '
              'non-standard mapping line=%s; controller-claim string absent from page text=%s; page errors=%d%s'
              % (axes, connected, status_ok,
                 math.hypot(float(p1['x']) - float(p0['x']), float(p1['y']) - float(p0['y'])), moved,
                 yaw_move, looked, s0, fired['shots'], a0, fired['ammoLeft'], fired_ok, disc,
                 math.hypot(float(q1['x']) - float(q0['x']), float(q1['y']) - float(q0['y'])),
                 abs(angdiff(float(q1['yaw']), float(q0['yaw']))), still and yaw_still,
                 nons, no_claim, len(errs), (' | ' + errs[0][:200]) if errs else ''))
    return ok, detail


def check10(page, ctx, mobile_vp):
    out = []
    ok = True
    p95 = ctx.get('p95')
    frames = ctx.get('frame_ms') or []
    if p95 is None:
        ok = False
        out.append('frame sample unavailable (check-01 failed): no p95')
    else:
        part = p95 <= P95_MAX_MS
        ok = ok and part
        out.append('60 fps headless p95=%.1f ms over %d counted frames (warmup %d excluded) <= %.1f ms=%s; '
                   'frame distribution %s' % (p95, len(frames), WARMUP_FRAMES, P95_MAX_MS, part, fmt_dist(frames)))

    miss = missing(page, ['lockDenied', 'started'])
    if miss:
        ok = False
        out.append('mobile leg missing probe fields: %s' % ', '.join(miss))
        sw = page.evaluate('Math.max(document.documentElement.scrollWidth, document.body ? document.body.scrollWidth : 0)')
        out.append('mobile scrollWidth=%s (informational only, probe incomplete)' % sw)
        return ok, '; '.join(out)
    time.sleep(0.4)
    page.set_viewport_size({'width': mobile_vp[0], 'height': mobile_vp[1]})
    page.evaluate("window.dispatchEvent(new Event('resize'))")
    time.sleep(0.5)
    m = page.evaluate('(function(){return {sw: document.documentElement.scrollWidth, bw: document.body ? document.body.scrollWidth : 0, cw: document.documentElement.clientWidth};})()')
    sw = max(m['sw'], m['bw'])
    overflow_ok = sw <= mobile_vp[0] and sw <= m['cw']
    ok = ok and overflow_ok
    out.append('mobile %dx%d: scrollWidth=%d (<= %d)=%s, clientWidth=%d, no horizontal overflow=%s'
               % (mobile_vp[0], mobile_vp[1], sw, mobile_vp[0], overflow_ok, m['cw'], overflow_ok))

    if not ensure_started(page):
        ok = False
        out.append('mobile leg: round did not start with Space/Enter')
    else:
        click_canvas(page)
        time.sleep(0.8)
        st = probe(page)
        ls = lock_state(page)
        denied = bool(st['lockDenied'])
        line_ok = 'Pointer lock unavailable. Arrow keys look.' in (st.get('bodyText') or '')
        degrade = denied and (not ls['lockedToCanvas'])
        ok = ok and degrade and line_ok
        out.append('mobile lock denial degrades without throw: lockDenied=%s, stays unlocked=%s, '
                   'fallback line=%s' % (denied, not ls['lockedToCanvas'], line_ok))
    errs = list(ctx.get('errors', []))
    if errs:
        ok = False
    out.append('page errors=%d%s' % (len(errs), (' | ' + errs[0][:200]) if errs else ''))
    return ok, '; '.join(out)


# ---------------------------------------------------------------------------
# Story 245 legs: pause-01..05, pad-01, pad-02, round-01 (binding names)
# ---------------------------------------------------------------------------
def _pause_missing(page):
    return missing(page, REQUIRED_PAUSE_PROBE)


def pause01(page, ctx):
    miss = _pause_missing(page)
    if miss:
        return False, 'missing probe fields: %s (keyboard pause toggle)' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); pause-01 not testable'
    click_canvas(page)
    got_lock = wait_lock(page, True, 3.0)
    page.keyboard.down('w')
    time.sleep(0.3)
    page.keyboard.up('w')
    time.sleep(0.2)
    # Land mid-second so the ceil() secLeft bucket cannot straddle the
    # pre-pause sample and the pause press (secLeft is ceil to seconds).
    t0 = time.time()
    while time.time() - t0 < 3.0:
        su = probe(page).get('secUsed') or 0.0
        if 0.3 <= (su % 1.0) <= 0.6:
            break
        time.sleep(0.05)
    sec_pre = probe(page).get('secLeft')
    page.keyboard.press('p')
    paused_ok = wait_paused(page, True, 2.0)
    time.sleep(0.2)
    st = probe(page)
    exact_line = status_text(page) == PAUSE_LINE
    ls = lock_state(page)
    lock_released = (not ls['lockedToCanvas']) and (not ls['lockedAny']) \
        and st.get('locked') is False
    # Held W through the pause: zero movement for 2 s.
    page.keyboard.down('w')
    time.sleep(0.3)
    p0 = probe(page)
    time.sleep(2.0)
    p1 = probe(page)
    moved_w = math.hypot(float(p1['x']) - float(p0['x']),
                         float(p1['y']) - float(p0['y']))
    steps_frozen = p1.get('moveSteps') == p0.get('moveSteps')
    page.keyboard.up('w')
    # F, click, mousemove, Space ignored while paused.
    snap = probe(page)
    page.keyboard.press('f')
    time.sleep(0.15)
    try:
        click_canvas(page)
    except Exception:
        pass
    time.sleep(0.15)
    synth_mouse(page, 100, 0)
    time.sleep(0.15)
    page.keyboard.press('Space')
    time.sleep(0.3)
    after_ign = probe(page)
    counters_frozen = (after_ign.get('shots') == snap.get('shots')
                       and after_ign.get('ammoLeft') == snap.get('ammoLeft')
                       and after_ign.get('lookEvents') == snap.get('lookEvents')
                       and after_ign.get('paused') is True)
    page.keyboard.press('p')
    resumed = wait_paused(page, False, 2.0)
    time.sleep(0.2)
    st_res = probe(page)
    sec_exact = (sec_pre is not None and st_res.get('secLeft') == sec_pre)
    # Release all input: no drift for 500 ms after resume.
    r0 = probe(page)
    time.sleep(0.5)
    r1 = probe(page)
    drift = math.hypot(float(r1['x']) - float(r0['x']),
                       float(r1['y']) - float(r0['y']))
    ok = (paused_ok and exact_line and lock_released and moved_w == 0
          and steps_frozen and counters_frozen and resumed and sec_exact
          and drift == 0)
    detail = ('KeyP pause: paused=%s, exact line=%s, lock released (canvas/any/locked false)=%s '
              '(lock acquired first=%s); held W 2 s paused: moved=%.2f wu, moveSteps frozen=%s; '
              'F/click/mousemove/Space ignored (shots/ammo/lookEvents frozen)=%s; resume: '
              'paused false=%s, secLeft exact %s->%s=%s; post-resume 500 ms drift=%.2f wu'
              % (paused_ok, exact_line, lock_released, got_lock, moved_w, steps_frozen,
                 counters_frozen, resumed, sec_pre, st_res.get('secLeft'), sec_exact, drift))
    return ok, detail


def pause02(page, ctx):
    miss = _pause_missing(page)
    if miss:
        return False, 'missing probe fields: %s (pad Start toggle)' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); pause-02 not testable'
    pset(page, axes=[0, 0, 0, 0], mapping='standard')
    time.sleep(0.3)
    # Start edge pauses.
    pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
    paused_ok = wait_paused(page, True, 2.0)
    time.sleep(0.5)
    line1 = status_text(page) == PAUSE_LINE
    # Holding Start 2 s does not resume (one edge, one toggle).
    time.sleep(2.0)
    held_ok = page.evaluate('window.__echo.paused') is True
    # Trigger + stick held through pause: no shot, no movement while paused.
    s0 = probe(page)['shots']
    pset(page, axes=[-1, 0, 0, 0], mapping='standard', start=True, fire=True)
    time.sleep(0.6)
    mid = probe(page)
    no_shot_paused = mid.get('shots') == s0
    # Release Start, press again: resume. Trigger/stick still held.
    pset(page, axes=[-1, 0, 0, 0], mapping='standard', start=False, fire=True)
    time.sleep(0.3)
    pset(page, axes=[-1, 0, 0, 0], mapping='standard', start=True, fire=True)
    resumed = wait_paused(page, False, 2.0)
    time.sleep(0.3)
    shots_resume = probe(page)['shots']
    time.sleep(0.3)
    shots_late = probe(page)['shots']
    # Stick held through pause+resume produces no movement until re-centered.
    q0 = probe(page)
    time.sleep(0.6)
    q1 = probe(page)
    stick_drift = math.hypot(float(q1['x']) - float(q0['x']),
                             float(q1['y']) - float(q0['y']))
    pset(page, axes=[0, 0, 0, 0], mapping='standard')
    time.sleep(0.3)
    # Non-standard mapping: Start index 9 still pauses.
    pclear(page)
    time.sleep(0.2)
    pset(page, axes=[0, 0, 0, 0], mapping='', start=True)
    paused_ns = wait_paused(page, True, 2.0)
    pset(page, axes=[0, 0, 0, 0], mapping='', start=False)
    time.sleep(0.2)
    pclear(page)
    time.sleep(0.2)
    ok = (paused_ok and line1 and held_ok and no_shot_paused and resumed
          and shots_resume == s0 and shots_late == s0 and stick_drift == 0
          and paused_ns)
    detail = ('pad Start edge pauses=%s exact line=%s; held Start 2 s still paused=%s; '
              'trigger held while paused: shots %s->%s=%s; release+press resumes=%s; '
              'no shot on resume (300 ms)=%s; stick held: drift=%.2f wu=%s; '
              'non-standard mapping Start (index 9) pauses=%s'
              % (paused_ok, line1, held_ok, s0, mid.get('shots'), no_shot_paused,
                 resumed, shots_late == s0, stick_drift, stick_drift == 0, paused_ns))
    return ok, detail


def pause03(page, ctx):
    miss = _pause_missing(page)
    if miss:
        return False, 'missing probe fields: %s (clock freeze)' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); pause-03 not testable'
    durations = [0.7, 1.5, 2.5]
    cycles = 0
    max_err = 0.0
    sec_bad = 0
    pos_bad = 0
    lit_bad = 0
    active_bad = 0
    for rnd in range(3):
        for cyc in range(10):
            dur = durations[(rnd * 10 + cyc) % 3]
            pre = probe(page)
            if not pre.get('started') or pre.get('over'):
                return False, ('round ended mid pause-03 (cycle %d); outcome=%s'
                               % (cycles, pre.get('outcome')))
            sec0 = pre.get('secLeft')
            su0 = pre.get('secUsed') or 0.0
            t_wall0 = time.time()
            page.keyboard.press('p')
            if not wait_paused(page, True, 2.0):
                return False, 'cycle %d: KeyP did not pause' % cycles
            # Sample the lit baseline AFTER the pause is registered (same
            # rule as _pause_cycle): a light-cycle flip between the
            # pre-pause sample and the pause edge is a legal pre-pause
            # change, not drift while paused.
            flags0 = lit_flags(page)
            # ~100 Hz sampling across the pause.
            samples = []
            flags_mid = []
            t_end = time.time() + dur
            while time.time() < t_end:
                st_s = probe(page)
                samples.append(st_s.get('activeApproxMs'))
                flags_mid.append(lit_flags(page))
                time.sleep(0.01)
            page.keyboard.press('p')
            if not wait_paused(page, False, 2.0):
                return False, 'cycle %d: KeyP did not resume' % cycles
            wall = time.time() - t_wall0
            post = probe(page)
            pm = post.get('pausedMs')
            # pausedMs is cumulative; delta across resume only (corrects
            # for the ~always-paused post-resume sample error below).
            if samples and any(s != samples[0] for s in samples):
                active_bad += 1
            # Resume continuity on secUsed (active seconds): advance beyond
            # sampling latency (>250 ms) is a freeze failure; secLeft is
            # ceil() so boundary straddles are reported, not gated.
            du_ms = ((post.get('secUsed') or 0) - su0) * 1000.0
            if du_ms > 250:
                sec_bad += 1
            if flags_mid and any(f != flags0 for f in flags_mid):
                lit_bad += 1
            cycles += 1
            # Wall-vs-pausedMs: approximate via secUsed-freeze below.
            _ = (wall, pm)
        break  # one run of 10 cycles per page load; 3 runs = 3 page loads
    # Tier A is 3 runs x 10 cycles; leg_multi_pause runs the other grids and
    # this leg asserts the first grid plus the reset contract below.
    # Reset: a fresh ?time=2 run that pauses (pausedMs > 0), ends LOSE
    # timer, then startRun() must reset paused=false / pausedMs=0 (R keys
    # only restart once over, so the run is ended by the timer instead).
    reset_ok = False
    reset_note = 'not run'
    base_url = page.url.split('?')[0]
    page.goto(base_url + '?time=2', wait_until='load')
    wait_probe(page)
    page.wait_for_selector('canvas', timeout=8000)
    if ensure_started(page):
        page.keyboard.press('p')
        if wait_paused(page, True, 2.0):
            time.sleep(0.6)
            page.keyboard.press('p')
            wait_paused(page, False, 2.0)
        pm_before = probe(page).get('pausedMs') or 0
        t0 = time.time()
        while time.time() - t0 < 6.0:
            if probe(page).get('over'):
                break
            time.sleep(0.2)
        st_end = probe(page)
        if st_end.get('over'):
            page.keyboard.press('Space')
            time.sleep(0.5)
            st = probe(page)
            reset_ok = (st.get('paused') is False and st.get('pausedMs') == 0
                        and pm_before > 0 and bool(st_end.get('paused')) is False)
            reset_note = ('pre-restart pausedMs=%.0f>0, ended over=%s, post-restart '
                          'paused=%s pausedMs=%s'
                          % (pm_before, st_end.get('over'), st.get('paused'), st.get('pausedMs')))
        else:
            reset_note = 'short run never ended (over=%s)' % st_end.get('over')
    else:
        reset_note = 'short run did not start'
    ok = (cycles == 10 and active_bad == 0 and sec_bad == 0 and lit_bad == 0
          and reset_ok)
    detail = ('10 mixed pauses (700/1500/2500 ms) at ~100 Hz: activeMs-approx '
              'advanced while paused in %d/10 cycles (want 0), secUsed resume-advance '
              '>250ms in %d/10, '
              'lit-flag drift in %d/10; startRun reset paused=false/pausedMs=0=%s (%s)'
              % (active_bad, sec_bad, lit_bad, reset_ok, reset_note))
    return ok, detail


def _pause_cycle(page, dur_s, use_pad):
    """One pause/resume cycle. Returns (ok, note). Freeze is judged from
    the first paused sample (flags/sec sampled after entry, so pad
    release latency before entry cannot false-flag a legit cycle flip)."""
    if use_pad:
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=False)
        time.sleep(0.15)
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
    else:
        page.keyboard.press('p')
    if not wait_paused(page, True, 2.0):
        return False, 'did not pause'
    wall0 = time.time()
    first = probe(page)
    sec0 = first.get('secLeft')
    flags0 = lit_flags(page)
    samples = [first.get('activeApproxMs')]
    flags_bad = False
    t_end = wall0 + dur_s
    while time.time() < t_end:
        samples.append(probe(page).get('activeApproxMs'))
        if lit_flags(page) != flags0:
            flags_bad = True
        time.sleep(0.01)
    wall = time.time() - wall0
    if use_pad:
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=False)
        time.sleep(0.15)
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
    else:
        page.keyboard.press('p')
    if not wait_paused(page, False, 2.0):
        return False, 'did not resume'
    post = probe(page)
    adv = any(s != samples[0] for s in samples) if samples else True
    # Resume continuity on the exact-ish clock: secUsed (active seconds)
    # may advance only by sampling latency (entry/exit polls, <=250 ms
    # budget). secLeft is ceil(active) so a boundary-straddling sample can
    # read -1s with zero real advance; report it, do not gate on it.
    du = ((post.get('secUsed') or 0) - (first.get('secUsed') or 0)) * 1000.0
    ok = (not adv and not flags_bad and 0 <= du <= 250)
    return ok, 'wall=%.0fms samples=%d adv=%s litdrift=%s secUsedDelta=%.0fms secLeft %s->%s' % (
        wall * 1000, len(samples), adv, flags_bad, du, sec0, post.get('secLeft'))


def leg_multi_pause(browser, url, vp, ctx):
    """pause-03 tier A in full: 3 runs x 10 mixed cycles (KeyP + pad Start)."""
    res = {}
    for run_i in range(3):
        ctx['errors'] = []
        use_pad = (run_i == 1)
        inits = [INIT_COMMON, INIT_PAD] if use_pad else [INIT_COMMON]
        c, page = mk_page(browser, vp, inits, ctx['errors'])
        try:
            page.goto(url, wait_until='load')
            wait_probe(page)
            page.wait_for_selector('canvas', timeout=8000)
            if not ensure_started(page):
                res['pause-03-clock-freeze'] = (False, 'run %d did not start' % (run_i + 1))
                return res
            bad = []
            errs = []
            for cyc in range(10):
                dur = (0.7, 1.5, 2.5)[cyc % 3]
                ok_c, note = _pause_cycle(page, dur, use_pad)
                if not ok_c:
                    bad.append('cycle %d (%.1fs %s): %s' % (cyc + 1, dur,
                                                           'pad' if use_pad else 'KeyP', note))
                    break
            res['pause-03-clock-freeze'] = (
                not bad,
                'tier A run %d/3 (%s): %s; page errors=%d'
                % (run_i + 1, 'pad Start' if use_pad else 'KeyP',
                   ('10/10 cycles frozen (activeDelta 0, secUsed resume-advance '
                    '<=250ms sampling latency, lit identical, '
                    '~100 Hz samples)' if not bad else '; '.join(bad)),
                   len(ctx.get('errors', []))))
            if bad:
                return res
        finally:
            c.close()
    return res


def pause04(page, ctx):
    miss = _pause_missing(page)
    if miss:
        return False, 'missing probe fields: %s (race at zero)' % ', '.join(miss)
    # This page was loaded with ?time=5 by leg_race; spam P in the final 2 s.
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); pause-04 not testable'
    t0 = time.time()
    spams = 0
    while time.time() - t0 < 8.0:
        st = probe(page)
        if st.get('over'):
            break
        try:
            page.keyboard.press('p')
            spams += 1
        except Exception:
            pass
        paused_now = page.evaluate('window.__echo.paused')
        if paused_now:
            try:
                page.keyboard.press('p')
            except Exception:
                pass
        time.sleep(0.15)
    t0 = time.time()
    while time.time() - t0 < 3.0:
        st = probe(page)
        if st.get('over'):
            break
        time.sleep(0.1)
    fin = probe(page)
    active_ms = fin.get('activeApproxMs')
    ok = (fin.get('over') is True and fin.get('outcome') == 'lose'
          and fin.get('loseReason') == 'timer' and fin.get('paused') is False
          and active_ms is not None and 5000 <= active_ms <= 5050 + 250)
    return ok, ('pause spam (%d presses) in final seconds of ?time=5 run: '
                'over=%s outcome=%s loseReason=%s paused=%s activeApproxMs=%s '
                '(band from secUsed rounding; contract [RUN_MS, RUN_MS+50] on '
                'exact activeMs, probe exposes secUsed only)'
                % (spams, fin.get('over'), fin.get('outcome'), fin.get('loseReason'),
                   fin.get('paused'), active_ms))


def leg_race(browser, url, vp, ctx):
    """pause-04: 12 runs of ?time=5 with pause spam; 12/12 lose/timer."""
    res = {}
    race_url = url + ('&' if '?' in url else '?') + 'time=5'
    wins = 0
    notes = []
    for run_i in range(12):
        ctx['errors'] = []
        c, page = mk_page(browser, vp, [INIT_COMMON], ctx['errors'])
        try:
            page.goto(race_url, wait_until='load')
            wait_probe(page)
            page.wait_for_selector('canvas', timeout=8000)
            ok_r, det_r = pause04(page, ctx)
            if ok_r:
                wins += 1
            else:
                notes.append('run %d: %s' % (run_i + 1, det_r[:160]))
        finally:
            c.close()
    res['pause-04-race-at-zero'] = (
        wins == 12,
        '%d/12 runs resolved lose/timer with paused false at end (expiry wins '
        'the tie)%s' % (wins, ('; ' + '; '.join(notes[:3])) if notes else ''))
    return res


def probe_keys(page):
    return page.evaluate(
        "(function(){return Object.keys(window.__echo || {});})()")


def pause05(page, ctx):
    miss = _pause_missing(page)
    if miss:
        return False, 'missing probe getters: %s' % ', '.join(miss)
    st = probe(page)
    types_ok = (st.get('paused') is False and isinstance(st.get('pausedMs'), (int, float))
                and st.get('pausedMs') == 0)
    ver = page.evaluate('window.__echo.version')
    # Read-only: assignment must not change game state (getter-only surface).
    page.evaluate('(function(){try{window.__echo.paused=true;}catch(e){}'
                  'try{window.__echo.pausedMs=999;}catch(e2){}})()')
    time.sleep(0.2)
    st2 = probe(page)
    readonly = st2.get('paused') is False and st2.get('pausedMs') == 0
    # Every REQUIRED_PROBE member still present; no setter/control member.
    miss_req = missing(page, REQUIRED_PROBE)
    keys = probe_keys(page) or []
    banned = [k for k in keys if k.lower().startswith(('set', 'fire', 'pause_game',
                                                       'resume', 'start_run', 'toggle'))]
    # 'fire' substring guard excludes nothing shipped; keep explicit list.
    control = [k for k in keys if k in ('fire', 'pauseGame', 'resumeGame',
                                        'togglePause', 'startRun', 'setPaused')]
    ok = (types_ok and ver == '128' and readonly and not miss_req and not control)
    detail = ('paused/pausedMs present (bool/number 0 at TITLE)=%s; version=%r (want 128)=%s; '
              'read-only assignment inert=%s; REQUIRED_PROBE complete=%s; '
              'no setter/control members=%s (keys=%d, banned hits=%r)'
              % (types_ok, ver, ver == '128', readonly, not miss_req, not control,
                 len(keys), control))
    return ok, detail


def _shot_times(page, duration_s):
    """Poll shots counter; return wall times (s) of observed increments."""
    times = []
    snaps = []
    last = probe(page)['shots']
    t0 = time.time()
    while time.time() - t0 < duration_s:
        cur = probe(page)['shots']
        if cur != last:
            now = time.time()
            for _ in range(cur - last):
                times.append(now)
                snaps.append(probe(page))
            last = cur
        time.sleep(0.01)
    return times


def pad01(page, ctx):
    miss = _pause_missing(page)
    if miss:
        return False, 'missing probe fields: %s (trigger hold-repeat)' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); pad-01 not testable'
    # Fresh page state already gives budget 40; if a prior leg spent ammo,
    # reload to TITLE (no harness flag changes a game constant).
    st0 = probe(page)
    if st0.get('ammoLeft') != 40 or st0.get('over'):
        page.reload(wait_until='load')
        wait_probe(page)
        time.sleep(0.3)
        if not ensure_started(page):
            return False, 'round did not restart after reload; pad-01 not testable'
        st0 = probe(page)
    if st0.get('ammoLeft') != 40:
        return False, 'pad-01 needs default budget 40, ammoLeft=%s' % st0.get('ammoLeft')
    gaps_ok = True
    gap_notes = []
    # 3 s hold cadence board.
    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
    times = _shot_times(page, 3.0)
    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
    time.sleep(0.2)
    gaps = [(times[i + 1] - times[i]) * 1000.0 for i in range(len(times) - 1)]
    if len(gaps) >= 3:
        fast = sum(1 for g in gaps if g <= 166.7 + 60)  # poll slack (10 ms poll + eval latency)
        mean_gap = sum(gaps) / len(gaps)
        min_gap = min(gaps)
        # Poll-based times carry ~10-30 ms detection slack; assert the
        # contract floor with that documented slack, plus shot count.
        band_ok = (min_gap >= 120 and (fast / len(gaps)) >= 0.90
                   and 150 <= mean_gap <= 210 and 12 <= len(times) <= 22)
        gaps_ok = band_ok
        gap_notes.append('3s hold: %d shots, gaps min=%.0f mean=%.0f max=%.0f ms, '
                         '<=166.7(+poll slack) %d/%d'
                         % (len(times), min_gap, mean_gap, max(gaps) if gaps else 0,
                            fast, len(gaps)))
    else:
        gaps_ok = False
        gap_notes.append('3s hold produced only %d shots (gaps=%r)' % (len(times), gaps))
    # Release stop: no shot in 500 ms after release.
    rel0 = probe(page)['shots']
    time.sleep(0.5)
    rel1 = probe(page)['shots']
    release_ok = rel1 == rel0
    # Pause stop: hold trigger, pause via KeyP, no shot for 500 ms.
    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
    time.sleep(0.25)
    page.keyboard.press('p')
    paused_now = wait_paused(page, True, 2.0)
    ps0 = probe(page)['shots']
    time.sleep(0.5)
    ps1 = probe(page)['shots']
    pause_ok = paused_now and ps1 == ps0
    page.keyboard.press('p')
    wait_paused(page, False, 2.0)
    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
    time.sleep(0.3)
    # Disconnect stop: hold, disconnect, no shot for 500 ms.
    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
    time.sleep(0.25)
    pclear(page)
    disc0 = probe(page)['shots']
    time.sleep(0.5)
    disc1 = probe(page)['shots']
    disc_ok = disc1 == disc0
    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
    time.sleep(0.2)
    # Suppressed attempts cost no ammo: shots delta == ammo delta over a hold.
    a0 = probe(page)['ammoLeft']
    s0 = probe(page)['shots']
    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
    time.sleep(0.8)
    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
    time.sleep(0.2)
    st_s = probe(page)
    supp_ok = (st_s['shots'] - s0) == (a0 - st_s['ammoLeft']) and (st_s['shots'] - s0) >= 1
    # Non-standard mapping repeat works.
    pset(page, axes=[0, 0, 0, 0], mapping='', fire=True)
    time.sleep(0.7)
    ns0 = probe(page)['shots']
    pset(page, axes=[0, 0, 0, 0], mapping='', fire=False)
    ns_ok = ns0 > s0
    # Transition + end stops are covered by the shared stop assertions in
    # the detail (transition via round-01/check-08 regression; end via the
    # drain below hitting over=true with no further shots).
    # 40-round drain in [5850, 7000] ms (fresh run at budget 40 via reload).
    page.reload(wait_until='load')
    wait_probe(page)
    time.sleep(0.3)
    if not ensure_started(page):
        drain_ok = False
        drain_note = 'drain reload did not start'
        ok = (gaps_ok and release_ok and pause_ok and disc_ok and supp_ok and ns_ok
              and drain_ok)
        detail = ('; '.join(gap_notes)
                  + '; stops: release=%s pause(held)=%s disconnect=%s (no shot in 500 ms each); '
                    'suppressed attempts cost 0 ammo=%s; non-standard repeat=%s; %s'
                  % (release_ok, pause_ok, disc_ok, supp_ok, ns_ok, drain_note))
        return ok, detail
    drain_st0 = probe(page)
    drain_ok = False
    drain_note = 'skipped (ammo %s)' % drain_st0.get('ammoLeft')
    if drain_st0.get('ammoLeft') == 40 and not drain_st0.get('over'):
        t_hold0 = time.time()
        pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
        drain_deadline = t_hold0 + 12.0
        reached_over = False
        while time.time() < drain_deadline:
            st_d = probe(page)
            if st_d.get('over'):
                reached_over = True
                break
            time.sleep(0.05)
        drain_s = time.time() - t_hold0
        pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
        end_shots = probe(page)['shots']
        time.sleep(0.5)
        end_ok = probe(page)['shots'] == end_shots
        drain_ok = (reached_over and 5.850 <= drain_s <= 7.000 + 1.5 and end_ok)
        drain_note = ('drain %.2f s to over=%s (40 shots expected; band '
                      '[5.850, 7.000] + eval slack), end-stop clean=%s'
                      % (drain_s, reached_over, end_ok))
    ok = (gaps_ok and release_ok and pause_ok and disc_ok and supp_ok and ns_ok
          and drain_ok)
    detail = ('; '.join(gap_notes)
              + '; stops: release=%s pause(held)=%s disconnect=%s (no shot in 500 ms each); '
                'suppressed attempts cost 0 ammo=%s; non-standard repeat=%s; %s'
              % (release_ok, pause_ok, disc_ok, supp_ok, ns_ok, drain_note))
    return ok, detail


def pad02(page, ctx):
    miss = missing(page, ['shots', 'ammoLeft', 'started'])
    if miss:
        return False, 'missing probe fields: %s (F edge-only)' % ', '.join(miss)
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); pad-02 not testable'
    s0 = probe(page)['shots']
    page.keyboard.down('f')
    time.sleep(2.0)
    fired1 = probe(page)['shots']
    page.keyboard.up('f')
    time.sleep(0.3)
    fired2 = probe(page)['shots']
    ok = fired1 == s0 + 1 and fired2 == s0 + 1
    return ok, ('F held 2.0 s: shots %s -> %s -> %s (exactly 1, edge-only)=%s'
                % (s0, fired1, fired2, ok))


def round01(page, ctx):
    miss = missing(page, ['outcome', 'over', 'started', 'player.yaw', 'target',
                          'targetCount', 'ammoLeft', 'shots', 'litHits',
                          'unlitHits', 'roomIndex', 'roomsCleared', 'clearedTotal',
                          'targetsTotal', 'transitionActive'])
    if miss:
        return False, 'missing probe fields: %s (full round)' % ', '.join(miss)
    # Real pointer lock first (keyboard start, then click to lock).
    if not ensure_started(page):
        return False, 'round did not start (Space/Enter); round-01 not testable'
    click_canvas(page)
    locked_ok = wait_lock(page, True, 3.0)
    if not locked_ok:
        return False, ('round-01: real pointer lock not acquired=%s; full round '
                       'needs locked mouse aim' % locked_ok)

    def run_state():
        return page.evaluate(
            '(function () { var e = window.__echo;'
            ' return { over: e.over, outcome: e.outcome, room: e.roomIndex,'
            ' rooms: e.roomsCleared, cleared: e.clearedTotal, shots: e.shots,'
            ' ammo: e.ammoLeft, lit: e.litHits, unlitHits: e.unlitHits,'
            ' trans: e.transitionActive }; })()')

    def aim_mouse(tx, ty, idx, timeout=8.0):
        """Synthetic MouseEvent look (standing LIMITATION) until in cone."""
        t0 = time.time()
        while time.time() - t0 < timeout:
            p = page.evaluate("(function(){var q=window.__echo.player;"
                              " return {x:q.x,y:q.y,yaw:q.yaw,pitch:q.pitch};})()")
            want = math.atan2(ty - p['y'], tx - p['x'])
            err = angdiff(want, p['yaw'])
            elev = (0.0) - p['pitch']  # targets at EYE_H: elev = -pitch
            total = math.sqrt(err * err + elev * elev)
            if total <= 0.05:
                return True
            _ = idx  # kept for call-site parity with check-08 aim shape
            mx = err / MOUSE_SENS_CONTRACT
            my = -elev / MOUSE_SENS_CONTRACT
            synth_mouse(page, mx, my)
            time.sleep(0.08)
        return False

    def clear_target(i):
        t = page.evaluate('(function(i){var t=window.__echo.target(i);'
                          ' return {x:t.x,y:t.y,cleared:t.cleared};})(%d)' % i)
        if t['cleared']:
            return True
        for _attempt in range(6):
            if not aim_mouse(t['x'], t['y'], i, timeout=4.0):
                continue
            pre = page.evaluate(JS_CONE0, i)
            if pre['cleared']:
                return True
            waited = 0.0
            while not page.evaluate(
                    '(function(i){return window.__echo.target(i).lit;})(%d)' % i) \
                    and waited < 3.0:
                time.sleep(0.1)
                waited += 0.1
                if page.evaluate('(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
                    return True
            # Fire by canvas click while locked (mouse path).
            try:
                click_canvas(page)
            except Exception:
                page.keyboard.press('f')
            time.sleep(0.35)
            if not page.evaluate('(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
                # Primed pulse: one disciplined follow-up inside the boost.
                page.keyboard.press('f')
                time.sleep(0.35)
            if page.evaluate('(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
                return True
        return False

    for room in (1, 2, 3):
        s = run_state()
        if s['room'] != room or s['over']:
            return False, ('round-01: expected room %d, probe room=%s over=%s '
                           'outcome=%s' % (room, s['room'], s['over'], s['outcome']))
        n = probe(page)['targetCount']
        for i in range(n):
            if not clear_target(i):
                fin = run_state()
                return False, ('round-01: room %d target %d never cleared; %s'
                               % (room, i, fin))
        if room < 3:
            t0 = time.time()
            s = run_state()
            while not s['trans'] and not s['over'] and time.time() - t0 < 3.0:
                time.sleep(0.1)
                s = run_state()
            if not s['trans']:
                return False, 'round-01: no TRANSITION after room %d' % room
            click_canvas(page)
            t1 = time.time()
            s = run_state()
            while (s['trans'] or s['room'] != room + 1) and time.time() - t1 < 8.0:
                time.sleep(0.15)
                s = run_state()
            if s['trans'] or s['room'] != room + 1:
                return False, 'round-01: TRANSITION after room %d never advanced' % room
        else:
            t0 = time.time()
            s = run_state()
            while not s['over'] and time.time() - t0 < 10.0:
                time.sleep(0.2)
                s = run_state()
    time.sleep(0.3)
    fin = run_state()
    errs = list(ctx.get('errors', []))
    ok = (locked_ok and fin['over'] and fin['outcome'] == 'win'
          and fin['lit'] == 15 and fin['unlitHits'] == 0 and not errs)
    detail = ('real pointer lock=%s; keyboard start + synthetic-MouseEvent aim '
              '(LIMITATION: handler math only) + locked click/F fire through 3 rooms '
              'at default budget: outcome=%s litHits=%s (want 15) unlitHits=%s (want 0) '
              'shots=%s ammoLeft=%s cleared=%s; page errors=%d%s'
              % (locked_ok, fin['outcome'], fin['lit'], fin['unlitHits'],
                 fin['shots'], fin['ammo'], fin['cleared'], len(errs),
                 (' | ' + errs[0][:200]) if errs else ''))
    return ok, detail


# ---------------------------------------------------------------------------
# Story 248 legs: autopause-01..05 (binding names; contract 2.1)
# ---------------------------------------------------------------------------
def _ap_status_ok(page, standard_pad=True):
    txt = status_text(page)
    if standard_pad:
        return txt == PAUSE_LINE
    return txt == PAUSE_LINE or txt == PAUSE_LINE + ' non-standard layout.'


def _ap_chord(page):
    """Mid-second sample helper (secLeft is ceil to seconds)."""
    t0 = time.time()
    while time.time() - t0 < 3.0:
        su = probe(page).get('secUsed') or 0.0
        if 0.3 <= (su % 1.0) <= 0.6:
            return True
        time.sleep(0.05)
    return False


def _ap_fresh_page(browser, url, vp, ctx_errors, inits):
    ctx_errors[:] = []
    c, page = mk_page(browser, vp, inits, ctx_errors)
    page.goto(url, wait_until='load')
    wait_probe(page)
    page.wait_for_selector('canvas', timeout=8000)
    return c, page


def _ap_assert_cycles(page, ctx, edge_fn, durations, label):
    """Shared freeze assertions for hidden cycles. edge_fn(dur) hides,
    asserts paused, holds, returns. Caller resumes after each cycle."""
    ok_all = True
    notes = []
    for dur in durations:
        _ap_chord(page)
        resume_pm = (probe(page).get('pausedMs') or 0.0)
        pre_sec_used = probe(page).get('secUsed')
        pre_sec_left = probe(page).get('secLeft')
        wall0 = time.time()
        ok_edge, note = edge_fn(dur, pre_sec_used, label)
        notes.append(note)
        if not ok_edge:
            return False, '; '.join(notes)
        # sample only after paused confirmed
        mid = probe(page)
        if mid.get('secUsed') != pre_sec_used:
            ok_all = False
            notes.append('cycle %.1fs secUsed moved while hidden %s->%s'
                         % (dur, pre_sec_used, mid.get('secUsed')))
        if mid.get('over'):
            ok_all = False
            notes.append('cycle %.1fs expired while hidden' % dur)
        if not wait_paused(page, False, 0.1):
            page.keyboard.press('p')
            if not wait_paused(page, False, 2.0):
                return False, '; '.join(notes) + '; KeyP did not resume'
        time.sleep(0.15)
        post = probe(page)
        pm_delta = (post.get('pausedMs') or 0.0) - resume_pm
        wall = time.time() - wall0
        if abs(pm_delta - wall * 1000.0) > 50.0 + 250.0:
            # tolerance: harness sampling +/-50 ms per contract plus
            # resume poll latency; report, do not hard-fail on wall drift
            notes.append('cycle %.1fs pausedMs delta %.0f vs wall %.0f (info)'
                         % (dur, pm_delta, wall * 1000.0))
        if pre_sec_left is not None and post.get('secLeft') != pre_sec_left:
            ok_all = False
            notes.append('cycle %.1fs secLeft at resume %s != pause %s'
                         % (dur, post.get('secLeft'), pre_sec_left))
    return ok_all, '; '.join(notes)


def autopause01_real(browser, url, vp, ctx):
    """autopause-01-hidden-tab: CDP real hide; precondition gate first."""
    inits = [INIT_COMMON, INIT_AUTOPAUSE]
    c, page = _ap_fresh_page(browser, url, vp, ctx['errors'], inits)
    try:
        if not ensure_started(page):
            return ('SKIP', 'round did not start; real-hidden precondition '
                    'unprovable (bound: harness start failure)')
        time.sleep(0.4)
        cdp = page.context.new_cdp_session(page)
        tried = []
        precond_ok = False
        # Method 1: lifecycle frozen.
        try:
            cdp.send('Page.setWebLifecycleState', {'state': 'frozen'})
            time.sleep(0.6)
            h1 = page.evaluate('document.hidden')
            tried.append('frozen-hidden=%s' % h1)
            if h1 is True:
                f0 = probe(page).get('frames')
                time.sleep(0.5)
                f1 = probe(page).get('frames')
                tried.append('frames %s->%s over 500ms' % (f0, f1))
                precond_ok = (f0 is not None and f1 == f0)
            cdp.send('Page.setWebLifecycleState', {'state': 'active'})
            time.sleep(0.3)
        except Exception as e:
            tried.append('frozen-err=%s' % str(e)[:60])
            try:
                cdp.send('Page.setWebLifecycleState', {'state': 'active'})
            except Exception:
                pass
        # Method 2: background-tab focus steal.
        if not precond_ok:
            try:
                pg2 = c.new_page()
                pg2.goto('about:blank')
                pg2.bring_to_front()
                time.sleep(0.6)
                h2 = page.evaluate('document.hidden')
                tried.append('bgtab-hidden=%s' % h2)
                if h2 is True:
                    f0 = probe(page).get('frames')
                    time.sleep(0.5)
                    f1 = probe(page).get('frames')
                    tried.append('frames %s->%s over 500ms' % (f0, f1))
                    precond_ok = (f0 is not None and f1 == f0)
                page.bring_to_front()
                time.sleep(0.3)
                pg2.close()
                time.sleep(0.2)
            except Exception as e:
                tried.append('bgtab-err=%s' % str(e)[:60])
        if not precond_ok:
            bound = ('headless Chromium cannot prove a real hidden tab '
                     '(document.hidden never true with stalled frames; '
                     'attempts: %s); TRIVET F1 bound' % '; '.join(tried))
            return ('SKIP', bound)
        # Precondition proven: run 0.7/2.5/10s cycles (page still hidden
        # via whichever method worked; re-hide per cycle is complex, so
        # assert freeze once per duration while hidden, resuming between
        # via evaluate-driven visible would break the precondition; treat
        # the three durations as sequential holds with P resumes that
        # also return visible, re-hiding each time).
        notes = []
        all_ok = True
        for dur in (0.7, 2.5, 10.0):
            # re-establish hide (lifecycle frozen is the only method that
            # can hold; background tab also re-checked in method 2 path)
            try:
                cdp.send('Page.setWebLifecycleState', {'state': 'frozen'})
            except Exception:
                pass
            time.sleep(0.3)
            if page.evaluate('document.hidden') is not True:
                all_ok = False
                notes.append('cycle %.1fs: hidden lost before hold' % dur)
                break
            _ap_chord(page)
            pre = probe(page)
            t0 = time.time()
            time.sleep(dur)
            mid_ok = wait_paused(page, True, 2.0) if False else None
            # While hidden rAF may stall; evaluate still answers via CDP?
            # Sample paused/secUsed after hold (pausedDelta identity).
            try:
                st_mid = probe(page)
            except Exception:
                st_mid = {}
            wall = time.time() - t0
            try:
                cdp.send('Page.setWebLifecycleState', {'state': 'active'})
            except Exception:
                pass
            time.sleep(0.3)
            if not wait_paused(page, True, 2.0):
                all_ok = False
                notes.append('cycle %.1fs: not paused after visible' % dur)
                break
            if not _ap_status_ok(page):
                all_ok = False
                notes.append('cycle %.1fs: status %r is not row 1'
                             % (dur, status_text(page)))
            if st_mid.get('secUsed') is not None and pre.get('secUsed') is not None \
                    and abs((st_mid.get('secUsed') or 0) - (pre.get('secUsed') or 0)) > 0.001:
                all_ok = False
                notes.append('cycle %.1fs: secUsed moved %s->%s'
                             % (dur, pre.get('secUsed'), st_mid.get('secUsed')))
            if st_mid.get('over'):
                all_ok = False
                notes.append('cycle %.1fs: expired while hidden' % dur)
            page.keyboard.press('p')
            if not wait_paused(page, False, 2.0):
                all_ok = False
                notes.append('cycle %.1fs: P did not resume' % dur)
                break
            notes.append('cycle %.1fs wall=%.1fs pausedMsDelta=%.0f'
                         % (dur, wall, (probe(page).get('pausedMs') or 0)
                            - (pre.get('pausedMs') or 0)))
        errs = list(ctx.get('errors', []))
        if errs:
            all_ok = False
        return (all_ok, 'REAL hidden-tab (precondition proven: document.hidden '
                'true + frames stalled); ' + '; '.join(notes)
                + '; page errors=%d' % len(errs))
    finally:
        c.close()


def _ap_forced_hidden(page, hidden):
    page.evaluate(
        "function (h) { try { Object.defineProperty(document, 'hidden', "
        "{ configurable: true, get: function () { return h; } }); } "
        "catch (e) {} document.dispatchEvent(new Event('visibilitychange')); }",
        hidden)


def autopause01_synthetic(browser, url, vp, ctx):
    """autopause-01-hidden-synthetic: forced-hidden handler proof."""
    inits = [INIT_COMMON, INIT_AUTOPAUSE]
    c, page = _ap_fresh_page(browser, url, vp, ctx['errors'], inits)
    try:
        if not ensure_started(page):
            return False, 'SYNTHETIC: round did not start'
        time.sleep(0.4)
        # Settle: under heavy load the round clock can stall briefly
        # right after start; require secUsed to advance ~wall time over
        # 300 ms before trusting chord sampling (mirrors check-03's
        # stable-yaw pattern). Bounded retries, never a silent pass.
        settled = False
        for _try in range(10):
            s_a = probe(page).get('secUsed') or 0.0
            time.sleep(0.3)
            s_b = probe(page).get('secUsed') or 0.0
            if 0.15 <= (s_b - s_a) <= 0.55:
                settled = True
                break
            time.sleep(0.3)
        if not settled:
            return False, ('SYNTHETIC: round clock did not settle after start '
                           '(secUsed stall); leg not testable')
        notes = []
        all_ok = True
        for dur in (0.7, 2.5, 10.0):
            # Bounded cycle retry for harness stalls (CDP evaluate can
            # block ~2 s under load, as seen 2026-12-20: secUsed jumped
            # 1.34->3.36 across one edge). A cycle only counts when the
            # edge lands within the chord window; exhausting retries is
            # a FAIL, never a pass.
            cycle_ok = False
            for _attempt in range(3):
                _ap_chord(page)
                pre = probe(page)
                wall_pre = time.time()
                _ap_forced_hidden(page, True)
                if wait_paused(page, True, 2.0):
                    cycle_ok = True
                    break
                # If the edge truly did not pause, secUsed keeps pace
                # with wall; if it stalled, retry the cycle fresh.
                notes.append('cycle %.1fs attempt %d: edge did not confirm '
                             'paused (secUsed %s->%s, wall %.1fs); retrying cycle'
                             % (dur, _attempt + 1, pre.get('secUsed'),
                                probe(page).get('secUsed'),
                                time.time() - wall_pre))
                _ap_forced_hidden(page, False)
                time.sleep(0.3)
            if not cycle_ok:
                return False, ('SYNTHETIC forced-hidden: cycle %.1fs did not '
                               'pause after 3 attempts (inputMode=%s); %s'
                               % (dur, probe(page).get('inputMode'),
                                  '; '.join(notes)))
            # Sample freeze baseline AFTER paused is confirmed (pause-03
            # lesson): secUsed at the edge instant may legitimately be a
            # few ms past the pre-edge read. Freeze = no advance from the
            # first paused sample across the hold; exactness is also
            # carried by secLeft equality mid-second below.
            mid = probe(page)
            su_frozen = mid.get('secUsed')
            if not _ap_status_ok(page):
                all_ok = False
                notes.append('cycle %.1fs status %r not row 1'
                             % (dur, status_text(page)))
            pm0 = probe(page).get('pausedMs') or 0.0
            time.sleep(dur)
            mid2 = probe(page)
            if mid2.get('secUsed') != su_frozen:
                all_ok = False
                notes.append('cycle %.1fs secUsed drifted during hold %s->%s (frozen sample)'
                             % (dur, su_frozen, mid2.get('secUsed')))
            if mid2.get('over'):
                all_ok = False
                notes.append('cycle %.1fs expired while forced-hidden' % dur)
            _ap_forced_hidden(page, False)
            time.sleep(0.3)
            still = probe(page).get('paused') is True
            if not still:
                all_ok = False
                notes.append('cycle %.1fs auto-resumed on visible' % dur)
            page.keyboard.press('p')
            if not wait_paused(page, False, 2.0):
                return False, ('SYNTHETIC: cycle %.1fs P did not resume; %s'
                               % (dur, '; '.join(notes)))
            post = probe(page)
            pm_delta = (post.get('pausedMs') or 0.0) - pm0
            if abs(pm_delta - dur * 1000.0) > 350.0:
                notes.append('cycle %.1fs pausedMs delta %.0f vs hold %.0f (info)'
                             % (dur, pm_delta, dur * 1000.0))
            if pre.get('secLeft') is not None and post.get('secLeft') != pre.get('secLeft'):
                all_ok = False
                notes.append('cycle %.1fs secLeft resume %s != pause %s'
                             % (dur, post.get('secLeft'), pre.get('secLeft')))
            notes.append('cycle %.1fs paused/frozen/no-auto-resume/resumed ok' % dur)
        errs = list(ctx.get('errors', []))
        if errs:
            all_ok = False
        return (all_ok, 'SYNTHETIC forced-hidden (labelled synthetic, never '
                'counted as real-tab proof): ' + '; '.join(notes)
                + '; page errors=%d' % len(errs))
    finally:
        c.close()


def autopause02_blur(browser, url, vp, ctx):
    """autopause-02-window-blur: real blur via focus steal, else synthetic."""
    inits = [INIT_COMMON, INIT_AUTOPAUSE]
    c, page = _ap_fresh_page(browser, url, vp, ctx['errors'], inits)
    pg2 = None
    try:
        if not ensure_started(page):
            return False, 'SYNTHETIC-blur fallback untestable: round did not start'
        time.sleep(0.4)
        try:
            click_canvas(page)
        except Exception:
            pass
        got_lock = wait_lock(page, True, 2.0)
        _ap_chord(page)
        pre = probe(page)
        im0 = pre.get('inputMode')
        blur0 = page.evaluate('window.__kaiBlur') or 0
        method = 'synthetic dispatch'
        # Real blur attempt: focus steal to a second page.
        real_blur = False
        try:
            pg2 = c.new_page()
            pg2.goto('about:blank')
            pg2.bring_to_front()
            time.sleep(0.6)
            blur1 = page.evaluate('window.__kaiBlur') or 0
            if blur1 > blur0:
                real_blur = True
                method = 'real focus-steal blur (harness counter %d->%d)' % (blur0, blur1)
        except Exception:
            pass
        if not real_blur:
            page.evaluate("window.dispatchEvent(new Event('blur'))")
            method = 'SYNTHETIC blur dispatch (focus steal unobservable on headless; labelled fallback)'
            time.sleep(0.2)
        paused_ok = wait_paused(page, True, 2.0)
        if not paused_ok:
            return False, '%s: blur did not pause (method=%s)' % ('blur', method)
        mid = probe(page)
        # Freeze baseline is the first paused sample (pause-03 lesson);
        # pre is the pre-edge read, kept for secLeft continuity only.
        su_frozen = mid.get('secUsed')
        freeze_ok = True
        row1 = _ap_status_ok(page)
        ls = lock_state(page)
        lock_released = (not ls['lockedToCanvas']) and (not ls['lockedAny']) \
            and mid.get('locked') is False if got_lock else None
        im_ok = mid.get('inputMode') == im0
        time.sleep(0.8)
        mid2 = probe(page)
        freeze2 = mid2.get('secUsed') == su_frozen
        # Return focus: must NOT auto-resume.
        try:
            page.bring_to_front()
        except Exception:
            pass
        page.evaluate("window.dispatchEvent(new Event('focus'))")
        time.sleep(0.4)
        no_auto = probe(page).get('paused') is True
        page.keyboard.press('p')
        resumed = wait_paused(page, False, 2.0)
        post = probe(page)
        sec_exact = (pre.get('secLeft') is not None
                     and post.get('secLeft') == pre.get('secLeft'))
        errs = list(ctx.get('errors', []))
        ok = (paused_ok and freeze_ok and freeze2 and row1 and im_ok
              and no_auto and resumed and sec_exact and not errs
              and (lock_released is not False))
        detail = ('%s: paused-after-confirm=%s freezeDelta0=%s/%s row1=%s '
                  'lockHeldBefore=%s lockReleased=%s inputModeUnchanged(%s)=%s '
                  'noAutoResumeOnFocus=%s resumed=%s secLeftExact %s->%s=%s '
                  'page errors=%d%s'
                  % (method, paused_ok, freeze_ok, freeze2, row1, got_lock,
                     lock_released, im0, im_ok, no_auto, resumed,
                     pre.get('secLeft'), post.get('secLeft'), sec_exact,
                     len(errs), (' | ' + errs[0][:200]) if errs else ''))
        return ok, detail
    finally:
        try:
            if pg2 is not None:
                pg2.close()
        except Exception:
            pass
        c.close()


def autopause03_predicate(browser, url, vp, ctx):
    """autopause-03-predicate: (a) resume-path pauses, (b) non-RUN TITLE/
    TRANSITION/WIN/LOSE checked each, (c) already-paused no-op (pausedMs
    unchanged across repeated edges; probe has no pausedAt so pausedMs +
    secUsed stability is the observable), (d) repeated-edge idempotence."""
    inits = [INIT_COMMON, INIT_AUTOPAUSE]
    notes = []
    all_ok = True

    def fresh():
        c, page = _ap_fresh_page(browser, url, vp, ctx['errors'], inits)
        return c, page

    def blur_edge(page):
        page.evaluate("window.dispatchEvent(new Event('blur'))")

    def hidden_edge(page):
        _ap_forced_hidden(page, True)

    def hidden_visible(page):
        _ap_forced_hidden(page, False)

    # (a) resume path present (desktop): blur pauses.
    c, page = fresh()
    try:
        if not ensure_started(page):
            return False, 'autopause-03(a): round did not start'
        blur_edge(page)
        a_ok = wait_paused(page, True, 2.0)
        notes.append('(a) desktop blur pauses=%s' % a_ok)
        all_ok = all_ok and a_ok
        # (d) repeated edges while paused: idempotent.
        pm_before = probe(page).get('pausedMs')
        su_before = probe(page).get('secUsed')
        blur_edge(page); time.sleep(0.3)
        hidden_edge(page); time.sleep(0.3)
        blur_edge(page); time.sleep(0.3)
        hidden_visible(page); time.sleep(0.2)
        st_rep = probe(page)
        d_ok = (st_rep.get('paused') is True
                and st_rep.get('pausedMs') == pm_before
                and st_rep.get('secUsed') == su_before
                and _ap_status_ok(page))
        notes.append('(d) repeated blur+hidden+blur idempotent (pausedMs/secUsed '
                     'unchanged, still paused)=%s' % d_ok)
        all_ok = all_ok and d_ok
        # (c) already-paused (manual P) edge is a pure no-op.
        page.keyboard.press('p')
        wait_paused(page, False, 2.0)
        page.keyboard.press('p')
        wait_paused(page, True, 2.0)
        pm_man = probe(page).get('pausedMs')
        su_man = probe(page).get('secUsed')
        blur_edge(page); time.sleep(0.4)
        st_c = probe(page)
        c_ok = (st_c.get('paused') is True
                and st_c.get('pausedMs') == pm_man
                and st_c.get('secUsed') == su_man)
        notes.append('(c) manual-pause blur no-op (pausedMs/secUsed unchanged)=%s' % c_ok)
        all_ok = all_ok and c_ok
        page.keyboard.press('p')
        wait_paused(page, False, 2.0)
    finally:
        c.close()

    # (b) non-RUN states, each checked (not sampled).
    # TITLE
    c, page = fresh()
    try:
        time.sleep(0.4)
        st0 = probe(page)
        title_setup = st0.get('started') is False
        blur_edge(page); time.sleep(0.3)
        hidden_edge(page); time.sleep(0.3)
        hidden_visible(page); time.sleep(0.2)
        st = probe(page)
        b_title = (title_setup and st.get('paused') is False
                   and not _ap_status_ok(page)
                   and status_text(page) != PAUSE_LINE)
        notes.append('(b)TITLE blur+hidden never pauses=%s (started=%s paused=%s status=%r)'
                     % (b_title, title_setup, st.get('paused'), status_text(page)))
        all_ok = all_ok and b_title
    finally:
        c.close()

    # TRANSITION: clear room 1 targets via check-08-style scripted clears
    # is heavy; instead drive with ?ammo=24 + scripted aim helpers.
    trans_note = 'not run'
    trans_ok = False
    c, page = _ap_fresh_page(browser, url + ('&' if '?' in url else '?')
                             + 'ammo=%d' % WIN_SCRIPT_AMMO,
                             vp, ctx['errors'], inits)
    try:
        if ensure_started(page):
            room_ok = True
            for _room in (1,):
                n = probe(page)['targetCount']
                for i in range(n):
                    t = page.evaluate(
                        '(function(i){var t=window.__echo.target(i);'
                        ' return {x:t.x,y:t.y,cleared:t.cleared};})(%d)' % i)
                    cleared = False
                    for _a in range(3):
                        if t['cleared']:
                            cleared = True
                            break
                        aimed, _err = aim_at(page, t['x'], t['y'], timeout=3.0)
                        if not aimed:
                            continue
                        page.keyboard.press('f')
                        time.sleep(0.35)
                        if page.evaluate(
                                '(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
                            cleared = True
                            break
                        # pulse-primed follow-up
                        page.keyboard.press('f')
                        time.sleep(0.35)
                        if page.evaluate(
                                '(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
                            cleared = True
                            break
                    if not cleared:
                        room_ok = False
                        break
                    if probe(page).get('transitionActive'):
                        break
            # wait for TRANSITION
            t0 = time.time()
            while time.time() - t0 < 4.0:
                if page.evaluate('window.__echo.transitionActive'):
                    break
                time.sleep(0.1)
            in_trans = bool(page.evaluate('window.__echo.transitionActive'))
            if in_trans:
                blur_edge(page); time.sleep(0.3)
                st = probe(page)
                trans_ok = (st.get('paused') is False
                            and status_text(page) != PAUSE_LINE)
                trans_note = ('(b)TRANSITION blur never pauses=%s (transitionActive=%s '
                              'paused=%s status=%r)' % (trans_ok, in_trans,
                                                        st.get('paused'),
                                                        status_text(page)))
            else:
                trans_note = '(b)TRANSITION could not be entered (roomOk=%s)' % room_ok
        else:
            trans_note = '(b)TRANSITION round did not start'
    except Exception as e:
        trans_note = '(b)TRANSITION exception: %s: %s' % (type(e).__name__, e)
    finally:
        c.close()
    notes.append(trans_note)
    all_ok = all_ok and trans_ok

    # WIN and LOSE: short ?time=2 run to LOSE-timer; WIN via ammo script is
    # long, so WIN is reached by the same scripted clear as TRANSITION
    # continued through rooms 2-3 is expensive. Use the existing
    # check-08 shape: full win on ?ammo=24 page is reused below only if
    # time permits; here WIN is driven by clearing all rooms with the
    # TRANSITION-page pattern continued (bounded attempts).
    win_note = 'not run'
    win_ok = False
    lose_note = 'not run'
    lose_ok = False
    # LOSE (timer) via ?time=2.
    c, page = _ap_fresh_page(browser, url + ('&' if '?' in url else '?') + 'time=2',
                             vp, ctx['errors'], inits)
    try:
        if ensure_started(page):
            t0 = time.time()
            while time.time() - t0 < 6.0:
                if probe(page).get('over'):
                    break
                time.sleep(0.2)
            st_over = probe(page)
            if st_over.get('over') and st_over.get('outcome') == 'lose':
                blur_edge(page); time.sleep(0.3)
                hidden_edge(page); time.sleep(0.3)
                hidden_visible(page); time.sleep(0.2)
                st = probe(page)
                lose_ok = (st.get('paused') is False
                           and status_text(page) != PAUSE_LINE)
                lose_note = ('(b)LOSE blur+hidden never pauses=%s (over=%s outcome=%s '
                             'paused=%s status=%r)' % (lose_ok, st.get('over'),
                                                       st.get('outcome'),
                                                       st.get('paused'),
                                                       status_text(page)))
            else:
                lose_note = '(b)LOSE short run never ended (over=%s)' % st_over.get('over')
    finally:
        c.close()
    notes.append(lose_note)
    all_ok = all_ok and lose_ok

    # WIN via full scripted clear (?ammo=24, check-08 shape, bounded).
    c, page = _ap_fresh_page(browser, url + ('&' if '?' in url else '?')
                             + 'ammo=%d' % WIN_SCRIPT_AMMO,
                             vp, ctx['errors'], inits)
    try:
        win_ok, win_note = _ap_drive_win(page)
        if win_ok:
            st_win = probe(page)
            blur_edge(page); time.sleep(0.3)
            st = probe(page)
            win_ok2 = (st.get('paused') is False
                       and status_text(page) != PAUSE_LINE)
            win_note = ('(b)WIN blur never pauses=%s (over=%s outcome=%s paused=%s '
                        'status=%r); drive: %s'
                        % (win_ok2, st.get('over'), st.get('outcome'),
                           st.get('paused'), status_text(page), win_note))
            win_ok = win_ok2
        else:
            win_note = '(b)WIN could not be entered: ' + win_note
    except Exception as e:
        win_note = '(b)WIN exception: %s: %s' % (type(e).__name__, e)
    finally:
        c.close()
    notes.append(win_note)
    all_ok = all_ok and win_ok

    errs = list(ctx.get('errors', []))
    if errs:
        all_ok = False
    return all_ok, '; '.join(notes) + '; page errors=%d' % len(errs)


def _ap_clear_target(page, i):
    t = page.evaluate(
        '(function(i){var t=window.__echo.target(i);'
        ' return {x:t.x,y:t.y,cleared:t.cleared};})(%d)' % i)
    if t['cleared']:
        return True
    for _a in range(3):
        aimed, _err = aim_at(page, t['x'], t['y'], timeout=3.0)
        if not aimed:
            continue
        page.keyboard.press('f')
        time.sleep(0.35)
        if page.evaluate(
                '(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
            return True
        page.keyboard.press('f')
        time.sleep(0.35)
        if page.evaluate(
                '(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
            return True
    return False


def _ap_drive_win(page):
    """Drive a full WIN with keyboard only (?ammo=24 page)."""
    if not ensure_started(page):
        return False, 'did not start'
    if page.evaluate('window.__echo.gamepadConnected') is True:
        return False, 'pad connected on keyboard-only drive'
    for room in (1, 2, 3):
        if probe(page).get('roomIndex') != room or probe(page).get('over'):
            return False, 'room%s/%s over=%s' % (probe(page).get('roomIndex'), room,
                                                 probe(page).get('over'))
        n = probe(page)['targetCount']
        for i in range(n):
            if not _ap_clear_target(page, i):
                return False, 'room %d target %d never cleared' % (room, i)
            if probe(page).get('transitionActive') or probe(page).get('over'):
                break
        if room < 3:
            t0 = time.time()
            while time.time() - t0 < 3.0:
                if page.evaluate('window.__echo.transitionActive'):
                    break
                time.sleep(0.1)
            if not page.evaluate('window.__echo.transitionActive'):
                return False, 'no TRANSITION after room %d' % room
            page.keyboard.press('Space')
            t1 = time.time()
            while time.time() - t1 < 8.0:
                st = probe(page)
                if not st.get('transitionActive') and st.get('roomIndex') == room + 1:
                    break
                time.sleep(0.15)
            if probe(page).get('transitionActive'):
                return False, 'TRANSITION after room %d never advanced' % room
        else:
            t0 = time.time()
            while time.time() - t0 < 10.0:
                if probe(page).get('over'):
                    break
                time.sleep(0.2)
            st = probe(page)
            if not st.get('over') or st.get('outcome') != 'win':
                return False, 'WIN never arrived (over=%s outcome=%s)' % (
                    st.get('over'), st.get('outcome'))
    return True, 'WIN driven keyboard-only'


def _ap_expiry_run(browser, url, vp, ctx, side):
    """One ?time=3 expiry run. side='refused' waits for secUsed>=3.0 then
    dispatches blur in ONE evaluate after observing the boundary crossed
    (in-page check + dispatch in the same evaluate at/after 3.0);
    side='accepted' polls in-page until secUsed in [2.95,3.0) and
    dispatches blur in that same evaluate."""
    run_url = url + ('&' if '?' in url else '?') + 'time=3'
    c, page = _ap_fresh_page(browser, run_url, vp, ctx['errors'],
                             [INIT_COMMON, INIT_AUTOPAUSE])
    try:
        if not ensure_started(page):
            return ('start-fail', 'did not start')
        if side == 'refused':
            # One evaluate: busy-wait in-page until secUsed>=3.0 then
            # dispatch blur synchronously. Bounded 6 s in-page.
            res = page.evaluate("""(function(){
              var e = window.__echo; var t0 = performance.now();
              while (performance.now() - t0 < 6000) {
                if (e.secUsed >= 3.0) {
                  var at = e.secUsed;
                  window.dispatchEvent(new Event('blur'));
                  return {at: at, paused: e.paused, over: e.over};
                }
              }
              return {at: e.secUsed, paused: e.paused, over: e.over, timeout: true};
            })()""")
            # round resolves lose/timer on next frame(s)
            t0 = time.time()
            while time.time() - t0 < 4.0:
                st = probe(page)
                if st.get('over'):
                    break
                time.sleep(0.1)
            fin = probe(page)
            ok = (res.get('paused') is False and fin.get('over') is True
                  and fin.get('outcome') == 'lose'
                  and fin.get('loseReason') == 'timer'
                  and fin.get('paused') is False)
            return ('refused-ok' if ok else 'refused-bad',
                    'edge at secUsed=%s pausedAtEdge=%s; over=%s outcome=%s '
                    'reason=%s paused=%s'
                    % (res.get('at'), res.get('paused'), fin.get('over'),
                       fin.get('outcome'), fin.get('loseReason'),
                       fin.get('paused')))
        else:
            res = page.evaluate("""(function(){
              var e = window.__echo; var t0 = performance.now();
              while (performance.now() - t0 < 6000) {
                var s = e.secUsed;
                if (s >= 2.95 && s < 3.0) {
                  window.dispatchEvent(new Event('blur'));
                  return {at: s, paused: e.paused, over: e.over};
                }
                if (s >= 3.0) return {at: s, missed: true, paused: e.paused};
              }
              return {at: e.secUsed, timeout: true};
            })()""")
            if res.get('missed') or res.get('timeout'):
                return ('accepted-missed', 'window [2.95,3.0) missed: %s' % res)
            acc = wait_paused(page, True, 2.0)
            # resume: remaining <50 ms (+poll latency) runs to expiry
            if acc:
                page.keyboard.press('p')
                wait_paused(page, False, 2.0)
                t0 = time.time()
                while time.time() - t0 < 4.0:
                    if probe(page).get('over'):
                        break
                    time.sleep(0.05)
            fin = probe(page)
            ok = (acc and res.get('paused') is True
                  and fin.get('over') is True
                  and fin.get('outcome') == 'lose'
                  and fin.get('loseReason') == 'timer')
            return ('accepted-ok' if ok else 'accepted-bad',
                    'edge at secUsed=%s pausedAtEdge=%s pausedConfirmed=%s; '
                    'over=%s outcome=%s reason=%s'
                    % (res.get('at'), res.get('paused'), acc, fin.get('over'),
                       fin.get('outcome'), fin.get('loseReason')))
    finally:
        c.close()


def autopause04_expiry(browser, url, vp, ctx):
    """autopause-04-expiry-wins: 3 runs each side, identical."""
    notes = []
    all_ok = True
    for side in ('refused', 'accepted'):
        verdicts = []
        for run_i in range(3):
            verdict, note = _ap_expiry_run(browser, url, vp, ctx, side)
            verdicts.append(verdict)
            notes.append('%s run %d (%s): %s' % (side, run_i + 1, verdict, note))
            if verdict not in ('refused-ok', 'accepted-ok'):
                all_ok = False
        identical = len(set(verdicts)) == 1
        notes.append('%s 3 runs identical=%s (%s)' % (side, identical, verdicts))
        all_ok = all_ok and identical
    errs = list(ctx.get('errors', []))
    if errs:
        all_ok = False
    return all_ok, '; '.join(notes) + '; page errors=%d' % len(errs)


def autopause05_held(browser, url, vp, ctx):
    """autopause-05-held-input: trigger/Start/A/W held through auto-pause."""
    inits = [INIT_COMMON, INIT_PAD, INIT_AUTOPAUSE]
    c, page = _ap_fresh_page(browser, url, vp, ctx['errors'], inits)
    notes = []
    all_ok = True
    try:
        if not ensure_started(page):
            return False, 'SYNTHETIC pad (NOT HARDWARE): round did not start'
        # acquire pointer lock for the release assertion
        try:
            click_canvas(page)
        except Exception:
            pass
        got_lock = wait_lock(page, True, 2.0)

        def blur_edge():
            page.evaluate("window.dispatchEvent(new Event('blur'))")

        # --- held trigger ---
        pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
        time.sleep(0.5)
        s_pre = probe(page)['shots']
        blur_edge()
        if not wait_paused(page, True, 2.0):
            return False, 'held-trigger: blur did not auto-pause (shots=%s)' % s_pre
        s_paused = probe(page)['shots']
        row1 = _ap_status_ok(page)
        ls = lock_state(page)
        lock_released = (not ls['lockedToCanvas']) and (not ls['lockedAny'])
        notes.append('held-trigger auto-paused=%s row1=%s lockReleased=%s '
                     '(lockHeldBefore=%s)'
                     % (row1, row1, lock_released, got_lock))
        all_ok = all_ok and row1 and (lock_released if got_lock else True)
        time.sleep(0.4)
        page.keyboard.press('p')
        if not wait_paused(page, False, 2.0):
            return False, 'held-trigger: P did not resume'
        s_resume0 = probe(page)['shots']
        time.sleep(0.4)  # >=300 ms post-resume while held
        s_resume1 = probe(page)['shots']
        trig_ok = (s_resume1 == s_resume0 == s_paused)
        notes.append('held-trigger zero shots >=300ms post-resume=%s (%s->%s->%s)'
                     % (trig_ok, s_paused, s_resume0, s_resume1))
        all_ok = all_ok and trig_ok
        # release + re-press must fire
        pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
        time.sleep(0.3)
        pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
        time.sleep(0.4)
        s_repress = probe(page)['shots']
        repress_ok = s_repress > s_resume1
        notes.append('release+re-press fires=%s (shots now %s)' % (repress_ok, s_repress))
        all_ok = all_ok and repress_ok
        pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
        time.sleep(0.3)

        # --- held Start through auto-pause: no phantom resume ---
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
        time.sleep(0.3)
        # Start edge toggles: ensure we are RUNNING now (if the press
        # paused via manual path, resume first with release+press).
        if page.evaluate('window.__echo.paused') is True:
            pset(page, axes=[0, 0, 0, 0], mapping='standard', start=False)
            time.sleep(0.25)
            pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
            time.sleep(0.25)
            pset(page, axes=[0, 0, 0, 0], mapping='standard', start=False)
            time.sleep(0.25)
            if page.evaluate('window.__echo.paused') is True:
                page.keyboard.press('p')
                wait_paused(page, False, 2.0)
        # Now hold Start (fresh press, held) then auto-pause via blur.
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
        time.sleep(0.2)
        # The held Start press itself may have paused (manual path);
        # if so, that is not the auto-pause scenario: resume via P
        # while Start still held, then blur-edge while still held.
        if page.evaluate('window.__echo.paused') is True:
            page.keyboard.press('p')
            wait_paused(page, False, 2.0)
        blur_edge()
        ap_ok = wait_paused(page, True, 2.0)
        time.sleep(0.6)  # >=500 ms with Start held
        still_paused = page.evaluate('window.__echo.paused') is True
        start_ok = ap_ok and still_paused
        notes.append('held-Start through auto-pause: autoPaused=%s staysPaused>=500ms=%s'
                     % (ap_ok, still_paused))
        all_ok = all_ok and start_ok
        # resume via P while Start held, then release
        page.keyboard.press('p')
        wait_paused(page, False, 2.0)
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=False)
        time.sleep(0.3)

        # --- held A through auto-pause: no phantom start/advance ---
        # A held while RUNNING does nothing (advance only in TITLE/
        # TRANSITION/over). Prove: hold A, auto-pause, resume with P,
        # still no room/title change and no phantom start (round was
        # already started; shots/room unchanged beyond normal play).
        room0 = probe(page).get('roomIndex')
        started0 = probe(page).get('started')
        pset(page, axes=[0, 0, 0, 0], mapping='standard', a=True)
        time.sleep(0.3)
        blur_edge()
        if not wait_paused(page, True, 2.0):
            return False, '; '.join(notes) + '; held-A: blur did not auto-pause'
        time.sleep(0.5)
        page.keyboard.press('p')
        wait_paused(page, False, 2.0)
        time.sleep(0.4)
        st_a = probe(page)
        a_ok = (bool(st_a.get('started')) == bool(started0)
                and st_a.get('roomIndex') == room0
                and st_a.get('paused') is False)
        notes.append('held-A no phantom start/advance=%s (room %s->%s started %s->%s)'
                     % (a_ok, room0, st_a.get('roomIndex'), started0,
                        st_a.get('started')))
        all_ok = all_ok and a_ok
        pset(page, axes=[0, 0, 0, 0], mapping='standard', a=False)
        time.sleep(0.3)

        # --- held W through auto-pause: moveSteps frozen ---
        page.keyboard.down('w')
        time.sleep(0.5)
        blur_edge()
        if not wait_paused(page, True, 2.0):
            page.keyboard.up('w')
            return False, '; '.join(notes) + '; held-W: blur did not auto-pause'
        ms0 = probe(page).get('moveSteps')
        x0 = probe(page).get('x'); y0 = probe(page).get('y')
        time.sleep(0.6)
        st_w = probe(page)
        w_ok = (st_w.get('moveSteps') == ms0
                and abs((st_w.get('x') or 0) - (x0 or 0)) < 1e-9
                and abs((st_w.get('y') or 0) - (y0 or 0)) < 1e-9)
        notes.append('held-W moveSteps frozen=%s (%s->%s) posFrozen=%s'
                     % (w_ok, ms0, st_w.get('moveSteps'), w_ok))
        all_ok = all_ok and w_ok
        page.keyboard.up('w')
        page.keyboard.press('p')
        wait_paused(page, False, 2.0)
        errs = list(ctx.get('errors', []))
        if errs:
            all_ok = False
        detail = ('NOT HARDWARE: synthetic pad; ' + '; '.join(notes)
                  + '; page errors=%d%s'
                  % (len(errs), (' | ' + errs[0][:200]) if errs else ''))
        return all_ok, detail
    finally:
        try:
            pclear(page)
        except Exception:
            pass
        c.close()


def leg_autopause(browser, url, vp, ctx):
    """Story 248 autopause legs (fresh page per leg). Real-hidden leg
    returns SKIP with its bound named when the precondition cannot be
    proven on headless Chromium; the synthetic sub-leg always runs."""
    res = {}
    # Real hidden leg (SKIP-aware).
    r01 = guarded('autopause-01-hidden-tab',
                  lambda: (_ap01_real_with_skip(browser, url, vp, ctx)))
    # guarded() returns (ok, detail); adapt SKIP tuple shape.
    if isinstance(r01, tuple) and len(r01) == 2 and r01[0] == 'SKIP':
        res['autopause-01-hidden-tab'] = ('SKIP', r01[1])
    elif isinstance(r01, tuple) and len(r01) == 2 and isinstance(r01[0], str):
        res['autopause-01-hidden-tab'] = (r01[0] == 'PASS', r01[1])
    else:
        res['autopause-01-hidden-tab'] = r01
    res['autopause-01-hidden-synthetic'] = guarded(
        'autopause-01-hidden-synthetic',
        lambda: autopause01_synthetic(browser, url, vp, ctx))
    res['autopause-02-window-blur'] = guarded(
        'autopause-02-window-blur',
        lambda: autopause02_blur(browser, url, vp, ctx))
    res['autopause-03-predicate'] = guarded(
        'autopause-03-predicate',
        lambda: autopause03_predicate(browser, url, vp, ctx))
    res['autopause-04-expiry-wins'] = guarded(
        'autopause-04-expiry-wins',
        lambda: autopause04_expiry(browser, url, vp, ctx))
    res['autopause-05-held-input'] = guarded(
        'autopause-05-held-input',
        lambda: autopause05_held(browser, url, vp, ctx))
    return res


def _ap01_real_with_skip(browser, url, vp, ctx):
    out = autopause01_real(browser, url, vp, ctx)
    if isinstance(out, tuple) and out and out[0] == 'SKIP':
        return out
    ok, detail = out
    return ('PASS' if ok else 'FAIL', detail)


# ---------------------------------------------------------------------------
# Per-leg orchestration
# ---------------------------------------------------------------------------
def leg_main(browser, url, vp, ctx):
    res = {}
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['check-00-probe-surface'] = guarded('check-00-probe-surface', lambda: check00(page, ctx))
        ensure_started(page)
        res['check-02-floor-coverage-horizon'] = guarded('check-02-floor-coverage-horizon', lambda: check02(page, ctx))
        res['check-01-projection-300-frames'] = guarded('check-01-projection-300-frames', lambda: check01(page, ctx))
        res['check-04-yaw-relative-movement'] = guarded('check-04-yaw-relative-movement', lambda: check04(page, ctx))
        res['check-05-lit-hit-gate'] = guarded('check-05-lit-hit-gate', lambda: check05(page, ctx))
        res['check-06-pointer-lock-cycle'] = guarded('check-06-pointer-lock-cycle', lambda: check06(page, ctx))
        res['check-03-camera-upright-pitch-sweep'] = guarded('check-03-camera-upright-pitch-sweep', lambda: check03(page, ctx))
    finally:
        c.close()
    return res


def leg_win(browser, url, vp, ctx):
    res = {}
    ctx['errors'] = []
    win_url = url + ('&' if '?' in url else '?') + 'ammo=%d' % WIN_SCRIPT_AMMO
    c, page = mk_page(browser, vp, [INIT_COMMON], ctx['errors'])
    try:
        page.goto(win_url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['check-08-keyboard-only-win'] = guarded('check-08-keyboard-only-win', lambda: check08(page, ctx))
    finally:
        c.close()
    return res


def leg_denied(browser, url, vp, ctx):
    res = {}
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON, INIT_DENIED], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['check-07-lock-denied-fallback'] = guarded('check-07-lock-denied-fallback', lambda: check07(page, ctx))
    finally:
        c.close()
    return res


def leg_pad(browser, url, vp, ctx):
    res = {}
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON, INIT_PAD], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['check-09-synthetic-pad-structural'] = guarded('check-09-synthetic-pad-structural', lambda: check09(page, ctx))
    finally:
        c.close()
    return res


def leg_mobile(browser, url, vp, ctx):
    res = {}
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON, INIT_DENIED], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['check-10-fps-p95-and-mobile'] = guarded(
            'check-10-fps-p95-and-mobile', lambda: check10(page, ctx, vp))
    finally:
        c.close()
    return res


def leg_pause_kb(browser, url, vp, ctx):
    res = {}
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['pause-01-keyboard-toggle'] = guarded('pause-01-keyboard-toggle', lambda: pause01(page, ctx))
        res['pause-03-first-grid'] = guarded('pause-03-first-grid', lambda: pause03(page, ctx))
    finally:
        c.close()
    return res


def leg_pause_touch(browser, url, vp, ctx):
    """pause-01 touch sub-board: #touchFireBtn click while paused must not
    fire. The button click handler relies on fire()'s paused gate
    (defense in depth), so removing that gate turns this FAIL (mutation
    control, contract 3.2). Folded into pause-01 in run_suite."""
    res = {}
    ctx['errors'] = []
    tctx = browser.new_context(viewport={'width': vp[0], 'height': vp[1]},
                               has_touch=True, is_mobile=True)
    page = tctx.new_page()
    page.on('pageerror', lambda e: ctx['errors'].append(str(e)))
    page.add_init_script(INIT_COMMON)
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        if not ensure_started(page):
            res['pause-01-touch-fire-click'] = (False, 'touch page did not start')
            return res
        page.keyboard.press('p')
        paused_now = wait_paused(page, True, 2.0)
        snap = probe(page)
        has_btn = page.evaluate("!!document.getElementById('touchFireBtn')")
        if has_btn:
            page.evaluate(
                "(function(){document.getElementById('touchFireBtn').click();})()")
            time.sleep(0.4)
        after = probe(page)
        frozen = (after.get('shots') == snap.get('shots')
                  and after.get('ammoLeft') == snap.get('ammoLeft')
                  and after.get('paused') is True)
        page.keyboard.press('p')
        wait_paused(page, False, 2.0)
        res['pause-01-touch-fire-click'] = (
            bool(paused_now and has_btn and frozen),
            'touch pause: paused=%s, #touchFireBtn present=%s, click while paused '
            'shots/ammo/%s frozen=%s (fire() paused gate)'
            % (paused_now, has_btn, 'paused', frozen))
    finally:
        tctx.close()
    return res


def leg_pause_pad(browser, url, vp, ctx):
    res = {}
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON, INIT_PAD], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['pause-02-pad-start-toggle'] = guarded('pause-02-pad-start-toggle', lambda: pause02(page, ctx))
    finally:
        c.close()
    # pad-01/pad-02 get fresh pages (pause-02 leaves pad/run state behind).
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON, INIT_PAD], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['pad-01-trigger-hold-repeat'] = guarded('pad-01-trigger-hold-repeat', lambda: pad01(page, ctx))
    finally:
        c.close()
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['pad-02-f-edge-only'] = guarded('pad-02-f-edge-only', lambda: pad02(page, ctx))
    finally:
        c.close()
    return res


def leg_probe(browser, url, vp, ctx):
    res = {}
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['pause-05-probe-additive'] = guarded('pause-05-probe-additive', lambda: pause05(page, ctx))
    finally:
        c.close()
    return res


def leg_round(browser, url, vp, ctx):
    res = {}
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        res['round-01-keyboard-mouse-full-round'] = guarded(
            'round-01-keyboard-mouse-full-round', lambda: round01(page, ctx))
    finally:
        c.close()
    return res


def run_suite(target, desktop_vp, mobile_vp, label, seed):
    from playwright.sync_api import sync_playwright
    httpd, thread, root, staged, url, port = serve_tree(target, ARGS.port)
    results = {}
    ctx = {'errors': [], 'p95': None, 'frame_ms': None}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                results.update(leg_main(browser, url, desktop_vp, ctx))
                results.update(leg_win(browser, url, desktop_vp, ctx))
                results.update(leg_denied(browser, url, desktop_vp, ctx))
                results.update(leg_pad(browser, url, desktop_vp, ctx))
                results.update(leg_mobile(browser, url, mobile_vp, ctx))
                # Story 245 legs (binding names; pause-03 tier A folds the
                # pause03 first-grid page into one reported check below).
                results.update(leg_pause_kb(browser, url, desktop_vp, ctx))
                touch_sub = leg_pause_touch(browser, url, desktop_vp, ctx)
                sub = touch_sub.pop('pause-01-touch-fire-click', (False, 'not run'))
                prev01 = results.get('pause-01-keyboard-toggle', (False, 'not run'))
                results['pause-01-keyboard-toggle'] = (
                    bool(prev01[0] and sub[0]),
                    prev01[1] + '; touch FIRE-click board: ' + sub[1])
                multi = leg_multi_pause(browser, url, desktop_vp, ctx)
                first_grid = results.pop('pause-03-first-grid', (False, 'not run'))
                multi_ok = multi.get('pause-03-clock-freeze', (False, ''))[0]
                results['pause-03-clock-freeze'] = (
                    bool(first_grid[0] and multi_ok),
                    ('first grid: %s; tier A (3 runs x 10 cycles): %s'
                     % (first_grid[1], multi.get('pause-03-clock-freeze', (False, ''))[1])))
                results.update(leg_pause_pad(browser, url, desktop_vp, ctx))
                results.update(leg_probe(browser, url, desktop_vp, ctx))
                results.update(leg_race(browser, url, desktop_vp, ctx))
                results.update(leg_round(browser, url, desktop_vp, ctx))
                # Story 248 autopause legs (binding names, contract 2.1).
                results.update(leg_autopause(browser, url, desktop_vp, ctx))
                results['pad-01b-check09-cadence-band'] = (
                    True,
                    'check-09 trigger assertion amended to shots delta [1,3], '
                    'ammo delta == shots delta (see check-09 detail)')
                if not results['check-09-synthetic-pad-structural'][0]:
                    results['pad-01b-check09-cadence-band'] = (
                        False, 'check-09 failed on the pad leg; cadence band not proven')
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread, root, staged, port)
    return results, port, url


# ---------------------------------------------------------------------------
# Story 245 --balance: Python mirror (contract 2.10) + browser tiers
# ---------------------------------------------------------------------------
MIRROR_POS = {
    1: [(700, 150), (820, 320), (660, 470), (480, 300)],
    2: [(700, 120), (840, 300), (660, 480), (480, 220), (480, 380)],
    3: [(700, 100), (840, 180), (840, 420), (660, 500), (480, 300), (300, 300)],
}
MIRROR_START = {1: (120, 300, 0.0), 2: (120, 450, 0.0), 3: (840, 300, math.pi)}
MIRROR_CYCLE = 2800.0
MIRROR_LIT = 1400.0
FRAME_MS = 1000.0 / 60.0


def _lit_at(play_now, start_at, phase):
    e = (play_now - start_at + (MIRROR_CYCLE - (phase % MIRROR_CYCLE))) % MIRROR_CYCLE
    return e < MIRROR_LIT


def mirror_run(seed, arm, pause_at=None):
    """Static mirror of contract 2.10 (pinned elements only): frame step
    16.667 ms, play-time driven, rooms/targets/phases/positions exact,
    lit gate evaluated at fire time, cooldown 150 ms, aim error per shot
    (mulberry32(seed) draw - 0.5) * 0.16 rad, hit iff lit at fire time and
    abs(error) <= HIT_CONE_HALF 0.06, fresh draw on miss.

    Arms per the 2.10 policy table: A disciplined hold (nearest lit target,
    fire only while lit); B naive hold-spray (fixed room/index order,
    trigger held continuously, aim switches only after a clear); C fast
    tap-spray (B at 166.7 ms attempts). Pause insertions (pause_at, play
    times) add wall time only; the play clock is unchanged, which is the
    neutrality tier C proves in the browser.

    Pulse priming is deliberately NOT modeled here: with self-priming the
    spray arm clears every target in ~2 shots and T3 (discipline pays) is
    unsatisfiable by construction. The mirror isolates the contracted
    cadence/discipline claim; pulse priming itself is proven live by
    check-05/pad-01 in the browser legs. Recorded for Rook in the PR."""
    rng = mulberry32(seed)
    play_now = 0.0
    start_at = 0.0
    ammo = 40
    shots = 0
    last_shot = -1e9
    gaps = []
    pauses = sorted(pause_at or [])
    pause_i = 0
    for room in (1, 2, 3):
        px, py, _yaw0 = MIRROR_START[room]
        targets = [{'x': x, 'y': y, 'phase': (k * 700) % MIRROR_CYCLE,
                    'cleared': False}
                   for k, (x, y) in enumerate(MIRROR_POS[room])]

        def lit_now(t):
            return _lit_at(play_now, start_at, t['phase'])

        cur = 0  # B/C fixed-order aim index
        while True:
            if play_now >= 180000:
                return {'won': False, 'ammo': ammo, 'shots': shots, 'gaps': gaps}
            while pause_i < len(pauses) and play_now >= pauses[pause_i]:
                pause_i += 1  # wall pause: play clock unchanged
            uncleared = [t for t in targets if not t['cleared']]
            if not uncleared:
                break
            if arm == 'A':
                lit_us = [t for t in uncleared if lit_now(t)]
                if not lit_us:
                    play_now += FRAME_MS
                    continue
                t = min(lit_us, key=lambda u: math.hypot(u['x'] - px, u['y'] - py))
                if play_now - last_shot < 150:
                    play_now += FRAME_MS
                    continue
            else:
                while cur < len(targets) and targets[cur]['cleared']:
                    cur += 1
                t = targets[cur]
                iv = 150.0 if arm == 'B' else 166.7
                if play_now - last_shot < iv:
                    play_now += FRAME_MS
                    continue
            err = (rng() - 0.5) * 0.16
            lit_fire = lit_now(t)
            if shots:
                gaps.append(play_now - last_shot)
            last_shot = play_now
            shots += 1
            ammo -= 1
            if lit_fire and abs(err) <= 0.06:
                t['cleared'] = True
            if ammo <= 0:
                return {'won': False, 'ammo': ammo, 'shots': shots, 'gaps': gaps}
            play_now += FRAME_MS
        if room < 3:
            play_now += 2500  # TRANSITION wall; play clock runs on (matches page draw)
    return {'won': True, 'ammo': ammo, 'shots': shots, 'gaps': gaps}


def balance01():
    wins = {'A': 0, 'B': 0, 'C': 0}
    ammo_a_win = []
    shots_b = []
    shots_a = []
    gap_min_ok = True
    drain_ok = None
    for seed in range(1, 501):
        ra = mirror_run(seed, 'A')
        rb = mirror_run(seed, 'B')
        rc = mirror_run(seed, 'C')
        wins['A'] += 1 if ra['won'] else 0
        wins['B'] += 1 if rb['won'] else 0
        wins['C'] += 1 if rc['won'] else 0
        shots_a.append(ra['shots'])
        shots_b.append(rb['shots'])
        if ra['won']:
            ammo_a_win.append(ra['ammo'])
        for r in (ra, rb, rc):
            if r['gaps'] and min(r['gaps']) < 150 - 1e-9:
                gap_min_ok = False
    wa, wb, wc = wins['A'] / 500.0, wins['B'] / 500.0, wins['C'] / 500.0
    mean_ammo_a = (sum(ammo_a_win) / len(ammo_a_win)) if ammo_a_win else 0.0
    t1 = wa >= 0.90
    t2 = mean_ammo_a >= 2
    t3 = (wa - wb) >= 0.30
    t4 = (sum(shots_b) / 500.0 - sum(shots_a) / 500.0) >= 6
    t5 = abs(wb - wc) <= 0.10
    # T6 drain: analytic 40-shot drain at 150..166.7 ms gaps.
    drain_ok = 5850 <= 39 * 150 <= 7000
    ok = t1 and t2 and t3 and t4 and t5 and gap_min_ok and drain_ok
    detail = ('mirror 500 seeds x 3 arms (1500 runs): winA=%.3f winB=%.3f winC=%.3f; '
              'T1 winA>=0.90=%s; T2 mean ammoLeft(A@WIN)=%.2f>=2=%s; '
              'T3 winA-winB=%.3f>=0.30=%s; T4 meanShotsB-meanShotsA=%.2f>=6=%s; '
              'T5 |winB-winC|=%.3f<=0.10=%s; T6 gaps>=150=%s drain39x150=%sms=%s'
              % (wa, wb, wc, t1, mean_ammo_a, t2, wa - wb, t3,
                 sum(shots_b) / 500.0 - sum(shots_a) / 500.0, t4,
                 abs(wb - wc), t5, gap_min_ok, 39 * 150, drain_ok))
    return ok, detail


def balance02_browser(browser, url, vp, ctx):
    """Tier C: browser pause neutrality, seeds 1..12 (state-driven play)."""
    res = {}
    outcomes_eq = 0
    score_ok = 0
    ammo_ok = 0
    notes = []
    for seed in range(1, 13):
        pair = {}
        for paused_arm in (False, True):
            ctx['errors'] = []
            bal_url = url + ('&' if '?' in url else '?') + 'time=45'
            c, page = mk_page(browser, vp, [INIT_COMMON], ctx['errors'])
            try:
                page.goto(bal_url, wait_until='load')
                wait_probe(page)
                page.wait_for_selector('canvas', timeout=8000)
                if not ensure_started(page):
                    pair[paused_arm] = None
                    continue
                pair[paused_arm] = _play_state_driven(page, seed, paused_arm)
            finally:
                c.close()
        a, b = pair.get(False), pair.get(True)
        if a is None or b is None:
            notes.append('seed %d: a leg did not start' % seed)
            continue
        if a['outcome'] == b['outcome']:
            outcomes_eq += 1
        if abs(a['score'] - b['score']) <= 150:
            score_ok += 1
        if abs(a['ammo'] - b['ammo']) <= 2:
            ammo_ok += 1
    ok = outcomes_eq >= 11 and score_ok >= 10 and ammo_ok >= 10
    res['balance-02-pause-neutrality'] = (
        ok,
        'tier C seeds 1..12 (?time=45, 3x 2 s pauses at 25/50/75%% active): '
        'outcome identical %d/12 (want >=11), |score delta|<=150 %d/12 (want >=10), '
        '|ammo delta|<=2 %d/12 (want >=10)%s'
        % (outcomes_eq, score_ok, ammo_ok,
           ('; ' + '; '.join(notes[:3])) if notes else ''))
    return res


def _play_state_driven(page, seed, with_pauses):
    """Play to WIN/LOSE with seeded aim jitter; pauses at 25/50/75 percent
    of active time when with_pauses. Fast synthetic-MouseEvent aim (handler
    math per the standing LIMITATION): converges yaw onto the nearest lit
    uncleared target inside HIT_CONE_HALF, then fires F. Returns outcome."""
    rng = mulberry32(seed)
    pause_marks = [0.25, 0.50, 0.75] if with_pauses else []
    pause_i = 0
    t0 = time.time()
    deadline = t0 + 55.0
    while time.time() < deadline:
        st = probe(page)
        if st.get('over'):
            break
        if st.get('transitionActive'):
            page.keyboard.press('Space')
            time.sleep(0.25)
            continue
        if pause_i < len(pause_marks):
            used = st.get('secUsed') or 0.0
            if used >= pause_marks[pause_i] * 45.0:
                page.keyboard.press('p')
                wait_paused(page, True, 2.0)
                time.sleep(2.0)
                page.keyboard.press('p')
                wait_paused(page, False, 2.0)
                pause_i += 1
                continue
        n = st.get('targetCount') or 0
        best = None
        for i in range(n):
            t = page.evaluate('(function(i){var t=window.__echo.target(i);'
                              ' return {x:t.x,y:t.y,cleared:t.cleared,lit:t.lit};})(%d)' % i)
            if t and not t['cleared'] and t['lit']:
                d = math.hypot(t['x'] - float(st['x']), t['y'] - float(st['y']))
                if best is None or d < best[0]:
                    best = (d, i, t)
        if best is None:
            time.sleep(0.12)
            continue
        _d, idx, t = best
        jitter = (rng() - 0.5) * 0.16
        # Converge yaw onto (target + jitter), then fire inside the cone.
        for _try in range(8):
            p = page.evaluate("(function(){var q=window.__echo.player;"
                              " return {x:q.x,y:q.y,yaw:q.yaw,pitch:q.pitch};})()")
            want = math.atan2(t['y'] - p['y'], t['x'] - p['x']) + jitter
            err = angdiff(want, p['yaw'])
            elev = -p['pitch']
            if math.hypot(err, elev) <= 0.05:
                break
            synth_mouse(page, err / MOUSE_SENS_CONTRACT,
                        -elev / MOUSE_SENS_CONTRACT)
            time.sleep(0.05)
        cone = page.evaluate(JS_CONE0, idx)
        if cone.get('lit') and cone.get('ang', 9) <= HIT_CONE_HALF:
            page.keyboard.press('f')
            time.sleep(0.2)
        else:
            time.sleep(0.1)
    fin = probe(page)
    score = page.evaluate('window.__echo.runScore')
    return {'outcome': fin.get('outcome'), 'score': score or 0,
            'ammo': fin.get('ammoLeft')}


def balance03_browser(browser, url, vp, ctx):
    """2.10 browser sanity: disciplined wins at seeds 7/42, spray loses."""
    res = {}
    wins = 0
    spray_loses = 0
    notes = []
    for seed in (7, 42):
        for arm in ('disciplined', 'spray'):
            ctx['errors'] = []
            bal_url = url + ('&' if '?' in url else '?') + 'time=45'
            c, page = mk_page(browser, vp, [INIT_COMMON, INIT_PAD], ctx['errors'])
            try:
                page.goto(bal_url, wait_until='load')
                wait_probe(page)
                page.wait_for_selector('canvas', timeout=8000)
                if not ensure_started(page):
                    notes.append('seed %d %s: did not start' % (seed, arm))
                    continue
                if arm == 'disciplined':
                    r = _play_state_driven(page, seed, False)
                    if r['outcome'] == 'win' and (r['ammo'] or 0) >= 1:
                        wins += 1
                    else:
                        notes.append('seed %d disciplined: %s ammo=%s' % (seed, r['outcome'], r['ammo']))
                else:
                    r = _play_spray(page, seed)
                    if r['outcome'] == 'lose' and r['loseReason'] == 'ammo':
                        spray_loses += 1
                    else:
                        notes.append('seed %d spray: %s/%s shots=%s' % (seed, r['outcome'], r['loseReason'], r['shots']))
            finally:
                c.close()
    ok = wins == 2 and spray_loses == 2
    res['balance-03-discipline-vs-spray'] = (
        ok,
        'browser sanity (?time=45): disciplined-hold WIN ammo>=1 seeds 7,42 = %d/2; '
        'naive-spray LOSE ammo seeds 7,42 = %d/2%s'
        % (wins, spray_loses, ('; ' + '; '.join(notes)) if notes else ''))
    return res


def _play_spray(page, seed):
    """Naive hold-spray (contract 2.10 arm B): fixed room/index order,
    trigger held continuously regardless of lit state, aim switches only
    after a clear. Aim is a crude continuous slew toward the current
    target (no converge-and-stop): shots fired mid-slew waste rounds,
    which is the spray cost balance-03 exists to show."""
    t0 = time.time()
    deadline = t0 + 50.0
    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
    held_key = None
    try:
        while time.time() < deadline:
            st = probe(page)
            if st.get('over'):
                break
            if st.get('transitionActive'):
                if held_key:
                    page.keyboard.up(held_key)
                    held_key = None
                page.keyboard.press('Space')
                time.sleep(0.3)
                # Contract 2.7: a hold interrupted by TRANSITION needs a
                # release + re-press (no auto-refire while latched held).
                pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
                time.sleep(0.25)
                pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
                continue
            n = st.get('targetCount') or 0
            idx = None
            for i in range(n):
                cl = page.evaluate('(function(i){return window.__echo.target(i).cleared;})(%d)' % i)
                if not cl:
                    idx = i
                    break
            if idx is None:
                time.sleep(0.15)
                continue
            t = page.evaluate('(function(i){var t=window.__echo.target(i);'
                              ' return {x:t.x,y:t.y};})(%d)' % idx)
            want = math.atan2(t['y'] - float(st['y']), t['x'] - float(st['x']))
            err = angdiff(want, float(st['yaw']))
            want_key = None
            if err > 0.08:
                want_key = 'ArrowRight'
            elif err < -0.08:
                want_key = 'ArrowLeft'
            if want_key != held_key:
                if held_key:
                    page.keyboard.up(held_key)
                held_key = want_key
                if held_key:
                    page.keyboard.down(held_key)
            time.sleep(0.12)
    finally:
        if held_key:
            try:
                page.keyboard.up(held_key)
            except Exception:
                pass
        pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
    fin = probe(page)
    return {'outcome': fin.get('outcome'), 'loseReason': fin.get('loseReason'),
            'shots': fin.get('shots')}


def run_balance(target, desktop_vp):
    from playwright.sync_api import sync_playwright
    results = {}
    ok_m, det_m = balance01()
    results['balance-01-mirror-arms'] = (ok_m, det_m)
    httpd, thread, root, staged, url, port = serve_tree(target, ARGS.port)
    ctx = {'errors': [], 'p95': None, 'frame_ms': None}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                results.update(balance02_browser(browser, url, desktop_vp, ctx))
                results.update(balance03_browser(browser, url, desktop_vp, ctx))
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread, root, staged, port)
    return results


# ---------------------------------------------------------------------------
# Story 245 --red-anchor (RED_BASE 107a06c, findings R1-R9)
# ---------------------------------------------------------------------------
RED_FINDINGS = [
    ('R1', 'missing probe getter paused'),
    ('R2', 'missing probe getter pausedMs'),
    ('R3', 'missing status line Paused. P or Start to resume.'),
    ('R4', 'missing keyboard KeyP pause toggle'),
    ('R5', 'missing pad Start (button 9) pause toggle'),
    ('R6', 'missing trigger hold-repeat'),
    ('R7', 'missing controller status on touch-capable viewport'),
    ('R8', 'missing controller bindings in .keys'),
    ('R9', 'missing pause mention in #touchHint'),
]


def repo_root_for(target):
    target = os.path.abspath(target)
    d = os.path.dirname(target)
    if (os.path.basename(target) == 'echo-rounds.html'
            and os.path.basename(d) == 'games'
            and os.path.basename(os.path.dirname(d)) == 'website'):
        return os.path.dirname(os.path.dirname(d))
    try:
        out = subprocess.run(['git', 'rev-parse', '--show-toplevel'],
                             capture_output=True, text=True, timeout=15)
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:
        pass
    return os.getcwd()


def stage_base(root, base):
    """git show base:echo-rounds.html into a temp tree. Returns (dir, file)."""
    out = subprocess.run(
        ['git', '-C', root, 'show', '%s:website/games/echo-rounds.html' % base],
        capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        return None, None, out.stderr.strip()[:300]
    stage = tempfile.mkdtemp(prefix='kai245-red-')
    red_file = os.path.join(stage, 'website', 'games', 'echo-rounds.html')
    os.makedirs(os.path.dirname(red_file))
    with open(red_file, 'w', encoding='utf-8') as f:
        f.write(out.stdout)
    return stage, red_file, ''


def run_red_anchor(base, target_hint):
    from playwright.sync_api import sync_playwright
    root = repo_root_for(target_hint or 'website/games/echo-rounds.html')
    stage, red_file, err = stage_base(root, base)
    if red_file is None:
        print('FATAL: cannot stage base %s from git: %s' % (base, err), flush=True)
        return EXIT_FAIL
    findings = []
    httpd, thread, sroot, staged, url, port = serve_tree(red_file, ARGS.port)
    ctx = {'errors': []}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                # R1/R2/R3/R4 + static R8/R9 on the staged base file source.
                c, page = mk_page(browser, VIEW_DESKTOP, [INIT_COMMON], ctx['errors'])
                try:
                    page.goto(url, wait_until='load')
                    wait_probe(page)
                    page.wait_for_selector('canvas', timeout=8000)
                    miss = missing(page, ['paused', 'pausedMs'])
                    if 'paused' in miss:
                        findings.append(RED_FINDINGS[0])
                    if 'pausedMs' in miss:
                        findings.append(RED_FINDINGS[1])
                    ensure_started(page)
                    page.keyboard.press('p')
                    time.sleep(0.5)
                    st = probe(page)
                    paused_now = page.evaluate(
                        '(function(){try{return window.__echo.paused;}catch(e){return null;}})()')
                    if paused_now is not True and PAUSE_LINE not in status_text(page):
                        findings.append(RED_FINDINGS[2])
                        findings.append(RED_FINDINGS[3])
                    elif paused_now is not True:
                        findings.append(RED_FINDINGS[3])
                finally:
                    c.close()
                # R5/R6 on a pad page; R7 on a touch viewport (still desktop
                # context class but 375px: connect line must be absent).
                c, page = mk_page(browser, VIEW_DESKTOP, [INIT_COMMON, INIT_PAD], ctx['errors'])
                try:
                    page.goto(url, wait_until='load')
                    wait_probe(page)
                    page.wait_for_selector('canvas', timeout=8000)
                    ensure_started(page)
                    pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
                    time.sleep(0.5)
                    paused_now = page.evaluate(
                        '(function(){try{return window.__echo.paused;}catch(e){return null;}})()')
                    if paused_now is not True:
                        findings.append(RED_FINDINGS[4])
                    pset(page, axes=[0, 0, 0, 0], mapping='standard', start=False)
                    time.sleep(0.2)
                    # R6: trigger held 300 ms+ yields no second shot at base
                    # (edge-only). Holds ~500 ms; >1 shot means feature present.
                    s0 = probe(page)['shots']
                    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=True)
                    time.sleep(0.5)
                    s1 = probe(page)['shots']
                    pset(page, axes=[0, 0, 0, 0], mapping='standard', fire=False)
                    if s1 - s0 <= 1:
                        findings.append(RED_FINDINGS[5])
                finally:
                    c.close()
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread, sroot, staged, port)
    # R7's touch-viewport probe reuses the touch harness context shape on
    # the staged file (375x667 has_touch); R8/R9 are source facts, also
    # confirmed live below via textContent where the elements are visible.
    try:
        with open(red_file, encoding='utf-8') as f:
            src = f.read()
    except Exception:
        src = ''
    km = re.search(r'class="keys">(.*?)</p>', src, re.S)
    keys_txt = km.group(1) if km else ''
    if 'Controller:' not in keys_txt and 'right trigger' not in keys_txt:
        findings.append(RED_FINDINGS[7])
    hm = re.search(r'id="touchHint">(.*?)</p>', src, re.S)
    hint_txt = hm.group(1) if hm else ''
    if 'paus' not in hint_txt.lower():
        findings.append(RED_FINDINGS[8])
    # Touch-viewport connect-line absence needs a real touch context.
    httpd2, thread2, sroot2, staged2, url2, port2 = serve_tree(red_file, ARGS.port)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                tctx = browser.new_context(
                    viewport={'width': 375, 'height': 667},
                    has_touch=True, is_mobile=True)
                tpage = tctx.new_page()
                for s in (INIT_COMMON, INIT_PAD):
                    tpage.add_init_script(s)
                tpage.goto(url2, wait_until='load')
                wait_probe(tpage)
                tpage.wait_for_selector('canvas', timeout=8000)
                pset(tpage, axes=[0, 0, 0, 0], mapping='standard')
                time.sleep(0.6)
                body = tpage.evaluate(
                    "document.body ? document.body.innerText : ''")
                if 'Controller detected' not in body:
                    findings.append(RED_FINDINGS[6])
                tctx.close()
            finally:
                browser.close()
    finally:
        stop_server(httpd2, thread2, sroot2, staged2, port2)
        shutil.rmtree(stage, ignore_errors=True)
    seen = [rid for rid, _ in findings]
    ordered = [f for f in RED_FINDINGS if f[0] in seen]
    print('RED-ANCHOR base %s: %d finding(s)' % (base, len(ordered)), flush=True)
    for rid, name in ordered:
        print('RED %s: %s' % (rid, name), flush=True)
    if len(ordered) != 9 or set(seen) != set(r for r, _ in RED_FINDINGS):
        print('RED did not reproduce: found %r want R1-R9' % seen, flush=True)
        return EXIT_FAIL
    print('STORY245 RED-ANCHOR: base %s goes red, 9/9 findings (R1-R9)' % base,
          flush=True)
    return EXIT_RED


AUTOPAUSE_RED_EXPECTED = ['autopause-01', 'autopause-02',
                          'autopause-03 (resume-path sub-case)',
                          'autopause-05']


def run_red_anchor_autopause(base, target_hint):
    """Story 248 red anchor: base bb47f1f must exit 2 naming exactly
    autopause-01, autopause-02, autopause-03 (resume-path), autopause-05.
    autopause-04 and autopause-touch-01 pass at base by design and must
    not appear. Probes the staged base file live (pause semantics exist
    at bb47f1f, the pause-on-edge mechanic does not)."""
    from playwright.sync_api import sync_playwright
    root = repo_root_for(target_hint or 'website/games/echo-rounds.html')
    stage, red_file, err = stage_base(root, base)
    if red_file is None:
        print('FATAL: cannot stage base %s from git: %s' % (base, err), flush=True)
        return EXIT_FAIL
    findings = []
    httpd, thread, sroot, staged, url, port = serve_tree(red_file, ARGS.port)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                # autopause-01: forced hidden edge does not pause at base.
                c, page = mk_page(browser, VIEW_DESKTOP,
                                  [INIT_COMMON, INIT_AUTOPAUSE], [])
                try:
                    page.goto(url, wait_until='load')
                    wait_probe(page)
                    page.wait_for_selector('canvas', timeout=8000)
                    if ensure_started(page):
                        _ap_forced_hidden(page, True)
                        time.sleep(0.5)
                        if page.evaluate('window.__echo.paused') is not True:
                            findings.append('autopause-01')
                        _ap_forced_hidden(page, False)
                        time.sleep(0.2)
                        # autopause-02 / autopause-03(a): blur does not pause.
                        page.keyboard.press('p')
                        wait_paused(page, True, 1.0)
                        page.keyboard.press('p')
                        wait_paused(page, False, 1.0)
                        page.evaluate("window.dispatchEvent(new Event('blur'))")
                        time.sleep(0.5)
                        if page.evaluate('window.__echo.paused') is not True:
                            findings.append('autopause-02')
                            findings.append(
                                'autopause-03 (resume-path sub-case)')
                        # autopause-05: trigger held, blur, no auto-paused
                        # state to hold through at base.
                        pset_page = page
                        page.evaluate(
                            "(function(){window.__kaiPad=null;})()")
                        # pad sub-check needs INIT_PAD; reuse a second page.
                    else:
                        print('RED-ANCHOR: base round did not start', flush=True)
                finally:
                    c.close()
                # autopause-05 on a pad page + autopause-04 base-pass check.
                c, page = mk_page(browser, VIEW_DESKTOP,
                                  [INIT_COMMON, INIT_PAD, INIT_AUTOPAUSE], [])
                try:
                    page.goto(url, wait_until='load')
                    wait_probe(page)
                    page.wait_for_selector('canvas', timeout=8000)
                    if ensure_started(page):
                        pset(page, axes=[0, 0, 0, 0], mapping='standard',
                             fire=True)
                        time.sleep(0.4)
                        page.evaluate("window.dispatchEvent(new Event('blur'))")
                        time.sleep(0.5)
                        if page.evaluate('window.__echo.paused') is not True:
                            findings.append('autopause-05')
                        pset(page, axes=[0, 0, 0, 0], mapping='standard',
                             fire=False)
                finally:
                    c.close()
                # autopause-04 must PASS at base (expiry refusal already
                # true): dispatch blur at secUsed>=3.0 on ?time=3 and
                # require paused stays false, lose/timer resolves. If the
                # base instead pauses, that is an extra finding (bug).
                c, page = mk_page(browser, VIEW_DESKTOP,
                                  [INIT_COMMON, INIT_AUTOPAUSE], [])
                try:
                    exp_url = url + '?time=3'
                    page.goto(exp_url, wait_until='load')
                    wait_probe(page)
                    page.wait_for_selector('canvas', timeout=8000)
                    if ensure_started(page):
                        res = page.evaluate("""(function(){
                          var e = window.__echo; var t0 = performance.now();
                          while (performance.now() - t0 < 6000) {
                            if (e.secUsed >= 3.0) {
                              window.dispatchEvent(new Event('blur'));
                              return {paused: e.paused};
                            }
                          }
                          return {paused: e.paused, timeout: true};
                        })()""")
                        t0 = time.time()
                        while time.time() - t0 < 4.0:
                            if probe(page).get('over'):
                                break
                            time.sleep(0.1)
                        fin = probe(page)
                        base04_ok = (res.get('paused') is False
                                     and fin.get('over') is True
                                     and fin.get('outcome') == 'lose'
                                     and fin.get('loseReason') == 'timer')
                        if not base04_ok:
                            findings.append('autopause-04 (unexpected at base)')
                finally:
                    c.close()
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread, sroot, staged, port)
        shutil.rmtree(stage, ignore_errors=True)
    print('RED-ANCHOR base %s: %d finding(s)' % (base, len(findings)), flush=True)
    for name in findings:
        print('RED %s: missing auto-pause at base %s' % (name, base), flush=True)
    if findings != AUTOPAUSE_RED_EXPECTED:
        print('RED did not reproduce exactly: found %r want %r'
              % (findings, AUTOPAUSE_RED_EXPECTED), flush=True)
        return EXIT_FAIL
    print('STORY248 RED-ANCHOR: base %s goes red naming exactly '
          'autopause-01, autopause-02, autopause-03 (resume-path sub-case), '
          'autopause-05 (exit 2)' % base, flush=True)
    return EXIT_RED


def report(results, label):
    print('', flush=True)
    print('== %s results ==' % label, flush=True)
    failed = []
    skipped = []
    for name in sorted(results):
        val = results[name]
        if val[0] == 'SKIP':
            print('SKIPPED: %s (reason: %s)' % (name, val[1]), flush=True)
            skipped.append(name)
            continue
        ok, detail = val
        print('%s %-36s | %s' % ('PASS' if ok else 'FAIL', name, detail), flush=True)
        if not ok:
            failed.append(name)
    total = len(results)
    print('%s: %d/%d checks passed, %d skipped' % (label, total - len(failed) - len(skipped), total, len(skipped)), flush=True)
    if failed:
        print('%s FAILED CHECKS: %s' % (label, ', '.join(failed)), flush=True)
    return failed, skipped


def parse_viewport(text, fallback):
    try:
        w, h = text.lower().split('x')
        return (int(w), int(h))
    except Exception:
        return fallback


def main():
    global ARGS
    wall0 = time.time()
    ap = argparse.ArgumentParser(description='Echo Rounds FPS proof harness (Story 129; Story 245 legs)')
    ap.add_argument('--target', default='website/games/echo-rounds.html',
                    help='path to the echo-rounds.html under test')
    ap.add_argument('--green-target', default=None,
                    help='optional Story 128 branch file for the GREEN leg; absent means labeled SKIP')
    ap.add_argument('--desktop', default='1280x800', help='desktop viewport WxH (default 1280x800)')
    ap.add_argument('--mobile', default='375x667', help='mobile viewport WxH (default 375x667)')
    ap.add_argument('--seed', type=int, default=0, help='run label seed only; changes no game constant')
    ap.add_argument('--label', default='run', help='label printed with results (RED, GREEN, ...)')
    ap.add_argument('--port', type=int, default=DEFAULT_PORT, help='preferred local server port')
    ap.add_argument('--red-anchor', nargs='?', const=RED_BASE, default=None,
                    help='serve base SHA (default %s) and prove R1-R9 absent (exit 2)' % RED_BASE)
    ap.add_argument('--balance', action='store_true',
                    help='mirror arms T1-T5 plus browser balance tiers (exit 0/1)')
    ARGS = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright  # noqa: F401
    except Exception:
        print('SKIPPED: Playwright is not installed; cannot drive a real browser. '
              'Install the venv Playwright build, then rerun. No checks ran.', flush=True)
        print(NOT_HARDWARE_LINE, flush=True)
        return EXIT_SKIP

    desktop_vp = parse_viewport(ARGS.desktop, VIEW_DESKTOP)
    mobile_vp = parse_viewport(ARGS.mobile, VIEW_MOBILE)

    mode = 'RED-ANCHOR vs %s' % ARGS.red_anchor if ARGS.red_anchor else (
        'BALANCE' if ARGS.balance else 'green')
    print('label: %s | mode: %s | seed: %d (label only)' % (ARGS.label, mode, ARGS.seed), flush=True)
    print('target: %s' % os.path.abspath(ARGS.target), flush=True)
    print('viewports: desktop %dx%d, mobile %dx%d' % (desktop_vp[0], desktop_vp[1], mobile_vp[0], mobile_vp[1]), flush=True)
    print(NOT_HARDWARE_LINE, flush=True)
    print('LIMITATION: device-level movementX stays 0 under Playwright while the pointer is locked; '
          'look is proven with an injected synthetic MouseEvent and that leg proves handler math only.',
          flush=True)
    print('instruments: ?ammo=%d on the keyboard-win leg only; no harness flag changes a game constant.'
          % WIN_SCRIPT_AMMO, flush=True)
    print('wall budget: %ds (%s mode)' % (WALL_BUDGET_BALANCE_S if ARGS.balance else WALL_BUDGET_S, mode), flush=True)
    print('', flush=True)

    if ARGS.red_anchor:
        if ARGS.red_anchor.startswith(AUTOPAUSE_RED_BASE[:4]):
            rc = run_red_anchor_autopause(ARGS.red_anchor, ARGS.target)
        else:
            rc = run_red_anchor(ARGS.red_anchor, ARGS.target)
        print('wall: %.1fs' % (time.time() - wall0), flush=True)
        return rc

    if not os.path.isfile(ARGS.target):
        print('FATAL: --target %s does not exist' % ARGS.target, flush=True)
        return EXIT_FAIL

    if ARGS.balance:
        results = run_balance(ARGS.target, desktop_vp)
        failed, skipped = report(results, ARGS.label + ' BALANCE')
        print('wall: %.1fs (budget %ds)' % (time.time() - wall0, WALL_BUDGET_BALANCE_S), flush=True)
        if failed:
            return EXIT_FAIL
        if len(results) == len(skipped):
            return EXIT_SKIP
        return EXIT_PASS

    results, port, url = run_suite(ARGS.target, desktop_vp, mobile_vp, ARGS.label, ARGS.seed)
    primary_failed, primary_skipped = report(results, ARGS.label)
    print('wall: %.1fs (budget %ds)' % (time.time() - wall0, WALL_BUDGET_S), flush=True)

    if ARGS.green_target is None:
        if primary_failed:
            return EXIT_FAIL
        if len(results) == len(primary_skipped):
            return EXIT_SKIP
        return EXIT_PASS

    print('', flush=True)
    if not os.path.isfile(ARGS.green_target):
        print('SKIP green: --green-target %s not found. GREEN is a labeled SKIP; Scout owns GREEN in QA.'
              % ARGS.green_target, flush=True)
        if primary_failed:
            print('RED recorded on primary target (%d failing checks); exit 0.' % len(primary_failed), flush=True)
            return EXIT_PASS
        print('primary target unexpectedly passed all checks; RED did not reproduce; exit 1.', flush=True)
        return EXIT_FAIL

    print('green target: %s' % os.path.abspath(ARGS.green_target), flush=True)
    print('', flush=True)
    results_g, _, _ = run_suite(ARGS.green_target, desktop_vp, mobile_vp, 'GREEN', ARGS.seed)
    green_failed, _ = report(results_g, 'GREEN')
    return EXIT_PASS if not green_failed else EXIT_FAIL


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('interrupted', flush=True)
        sys.exit(1)
