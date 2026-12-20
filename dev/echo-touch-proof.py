#!/usr/bin/env python3
"""Echo Rounds touch proof harness (Story 183, Session 77, Kai;
Story 248 leg added Session 97: autopause-touch-01-no-strand).

Zero-website-bytes proof that the desktop path did not regress and the
Story 180 touch surface works in a real browser with emulated touch.

Usage:
  env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \\
      dev/echo-touch-proof.py [--target website/games/echo-rounds.html]
      [--red-anchor] [--skip-touch] [--skip-desktop] [--port 8741]
      [--artifact PATH] [--label green]

Exit codes:
  0  PASS: every non-skipped check passed (FAIL dominates SKIP)
  1  FAIL: at least one check failed; also a red run that passed
     (RED did not reproduce)
  2  RED: only in --red-anchor mode, base d2632b8 goes red by naming
     the missing touch surface
  3  SKIP: no Playwright at all (loud line before any check), a leg
     explicitly narrowed, or CDP touch unavailable

Honesty rules that print on every run:
  NOT HARDWARE: the pad legs inject a synthetic navigator.getGamepads
  before page scripts. Structural proof only. This run verifies no pad
  on real hardware and makes no controller-support claim.
  LIMITATION: Playwright device-level movementX stays 0 while the pointer
  is locked, so desktop look is proven with an injected synthetic
  MouseEvent. That leg proves handler math only, not device deltas.
  TOUCH EMULATION: touch legs drive real CDP Input.dispatchTouchEvent
  (touchStart/touchMove/touchEnd) in a has_touch + is_mobile context.
  If CDP touch injection is unavailable, the touch legs SKIP loudly
  (never pass silently) and the desktop regression still gates.

No harness flag changes a game constant. ?ammo=24 is a labeled
instrument for the keyboard-win leg only. Missing window.__echo probe
fields fail loudly by name; nothing is silently defaulted.
clearHeld is intentionally NOT in the frozen-span list: Story 180 may
extend it with touch state (blur/visibilitychange clearing of tracked
touch ids) while keeping the keyboard/pad reset lines untouched.
"""

import argparse
import functools
import http.server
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
# Harness tuning constants (contract section 4.3; normative values live in
# the game file and the contract, repeated here for assertion only)
# ---------------------------------------------------------------------------
N_FRAMES = 300            # counted frames for the projection/perf bar
WARMUP_FRAMES = 30        # excluded from p95
P95_MAX_MS = 20.0         # 60 fps headless bar (mirrors fps proof)
FLOOR_MIN = 0.25
FLOOR_MAX = 0.90
VIEW_DESKTOP = (1280, 800)
VIEW_MOBILE = (375, 667)
VIEWPORTS = [(375, 667), (320, 568)]
SYNTH_LOOK_PX = 100       # injected MouseEvent movementX for handler math
MOUSE_SENS_CONTRACT = 0.0025   # contract default, rad/px
PITCH_MAX_RAD = 1.2       # contract PITCH_MAX
MOVE_ASSERT_S = 1.0       # seconds held per yaw-relative leg
HIT_CONE_HALF = 0.06      # contract hit cone, rad (harness reads as fixed bar)
WIN_SCRIPT_AMMO = 24      # ?ammo=24 instrument for the keyboard-only win leg
DEFAULT_PORT = 8741       # tried first, ephemeral fallback on collision
SAMPLE_TIMEOUT_S = 75.0
RED_BASE = 'd2632b8'      # pre-feature base for frozen spans and red anchor
TOUCH_YAW_LO = 0.40       # 120 px drag yaw delta band, rad
TOUCH_YAW_HI = 0.60
STICK_ASSERT_WU = 40      # 1 s full stick displacement, world units
STICK_DRIFT_WU = 2        # release drift over 500 ms, world units
FIRE_HOLD_MAX = 8         # 1 s FIRE hold fires at most 8 shots
BUTTON_MIN_PX = 44        # every button at least 44 px on both axes
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3

REQUIRED_PROBE = [
    'started', 'over', 'outcome', 'loseReason', 'ammoLeft', 'shots',
    'litHits', 'unlitShots', 'unlitHits', 'reveals',
    'player.x', 'player.y', 'player.yaw', 'player.pitch',
    'locked', 'lockDenied', 'inputMode', 'gamepadConnected',
    'projectedNaNCount', 'frames', 'p95ms', 'slowFrames',
    'floorCoverage', 'horizonPresent', 'moveSteps', 'lookEvents',
    'target', 'targetCount',
]

# Touch probe fields added by Riven (Story 180). Every touch leg requires
# them; a missing field FAILs loudly naming the exact field.
REQUIRED_TOUCH_PROBE = [
    'touchActive', 'stick', 'touchStarts', 'touchCapable', 'fireHeld', 'plays',
]

FORBIDDEN_CLAIM = 'full ' + 'controller' + ' support'

# Frozen spans: (name, start anchor, end anchor). The span text is extracted
# from RED_BASE and must appear byte-identical in the target file.
# Story 245 re-baseline (contract 3.7): keydown, mousemove, canvas mousedown
# and pollPad are REMOVED (Stories 243/244 legitimately edit them: pause
# gates, Start handling, hold-repeat). 12 spans -> 8. pointerlockchange
# stays frozen but is re-pinned to its Session-96 text below (Riven's
# setPadMsg('') one-line equivalent, required by Story 244 freshness
# stamping); the other 7 spans + 6 constant lines stay byte-identical
# to RED_BASE, and the requestPointerLock call-line equality check stands.
FROZEN_SPANS = [
    ('keyup', "window.addEventListener('keyup', function (e) { keys[e.code] = false; });",
     '/* Input: mouse.'),
    ('pointerlockerror', "document.addEventListener('pointerlockerror', function () {",
     '/* Canvas click:'),
    ('gamepadconnected', "window.addEventListener('gamepadconnected', function (e) {",
     "window.addEventListener('gamepaddisconnected'"),
    ('gamepaddisconnected', "window.addEventListener('gamepaddisconnected', function () {",
     'function pollPad(dt) {'),
    ('applyLook', 'function applyLook(dt) {',
     'function applyMove(dt) {'),
    ('applyMove', 'function applyMove(dt) {',
     '/* Animation loop.'),
    ('dz', 'function dz(v) {',
     'function handlePadDisconnect()'),
]

# pointerlockchange re-pinned to the merged Session-96 head (Story 245
# contract 3.7 re-extraction option): identical to RED_BASE except the
# Story 244 setPadMsg('') line below (was padMsg = '').
FROZEN_SPAN_S96_POINTERLOCKCHANGE = (
    "document.addEventListener('pointerlockchange', function () {\n"
    "  locked = document.pointerLockElement === canvas;\n"
    "  if (document.pointerLockElement === canvas) {\n"
    "    /* Story 130 T2: genuine canvas acquisition only, never a foreign element. */\n"
    "    lockAcqs += 1;\n"
    "    lockPending = true;\n"
    "    firstMx = null;\n"
    "    firstMy = null;\n"
    "  } else {\n"
    "    /* Story 130 T3: unlock keeps the pair and counter readable. */\n"
    "    lockPending = false;\n"
    "  }\n"
    "  acquiring = false;\n"
    "  clearTimeout(acqTimer);\n"
    "  setPadMsg('');\n"
    "  updateStatus();\n"
    "});\n"
)

# Frozen constant lines (contract 1.3): exact source lines, values frozen.
FROZEN_CONSTANTS = [
    'var MOVE_SPEED = 180, MOUSE_SENS = 0.0025;',
    'var ARROW_YAW_RATE = 1.8, ARROW_PITCH_RATE = 1.2;',
    'var PAD_DEADZONE = 0.15, PAD_YAW_RATE = 2.5, PAD_PITCH_RATE = 1.8;',
    'var PAD_TRIGGER_THRESHOLD = 0.25;',
    'var PITCH_MAX = 1.2;',
    'var FIRE_COOLDOWN_MS = 150, PULSE_TTL = 500, REVEAL_MS = 600;',
]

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
window.addEventListener('blur', function () { window.__kaiBlur++; }, true);
document.addEventListener('visibilitychange', function () { window.__kaiVis++; }, true);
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

JS_TOUCH = r"""
(function () {
  var e = window.__echo;
  if (!e) return null;
  function num(v) { return (typeof v === 'number') ? v : null; }
  function bl(v) { return (typeof v === 'boolean') ? v : null; }
  var p = e.player || {};
  var ta = null; try { ta = e.touchActive || null; } catch (x) { ta = null; }
  var st = null; try { st = e.stick || null; } catch (x) { st = null; }
  return {
    started: e.started, over: e.over, shots: e.shots, ammoLeft: e.ammoLeft,
    reveals: e.reveals, clearedTotal: e.clearedTotal, lookEvents: e.lookEvents,
    inputMode: e.inputMode, locked: e.locked,
    lockAcqs: num(e.lockAcqs),
    touchActive: ta, stick: st,
    touchStarts: num(e.touchStarts), touchCapable: bl(e.touchCapable),
    fireHeld: bl(e.fireHeld), plays: num(e.plays),
    x: p.x, y: p.y, yaw: p.yaw, pitch: p.pitch,
    targetCount: (typeof e.targetCount === 'function') ? e.targetCount() : null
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
    if (p && typeof p.pitch === 'number' && isFinite(p)) pitch = p.pitch;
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

JS_NOSCROLL = r"""
(function () {
  var btns = [];
  try {
    Array.prototype.forEach.call(document.querySelectorAll('button'), function (b) {
      var r = b.getBoundingClientRect();
      btns.push({ text: (b.innerText || '').trim(), w: r.width, h: r.height });
    });
  } catch (e) {}
  return {
    scrollY: window.scrollY,
    scrollWidth: Math.max(document.documentElement.scrollWidth, document.body ? document.body.scrollWidth : 0),
    clientWidth: document.documentElement.clientWidth,
    innerWidth: window.innerWidth,
    scrollHeight: Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0),
    innerHeight: window.innerHeight,
    buttons: btns
  };
})()
"""

# ---------------------------------------------------------------------------
# Small helpers (same shapes as dev/echo-fps-proof.py)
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
    stage = tempfile.mkdtemp(prefix='kai183-serve-')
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
        print('port %d in use, fell back to ephemeral port (no-kill hygiene: '
              'never kills a stranger process)' % preferred_port, flush=True)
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


def mk_touch_page(browser, viewport, init_scripts, errors):
    ctx = browser.new_context(viewport={'width': viewport[0], 'height': viewport[1]},
                              has_touch=True, is_mobile=True)
    page = ctx.new_page()
    page.on('pageerror', lambda e: errors.append(str(e)))
    for s in init_scripts:
        page.add_init_script(s)
    cdp = page.context.new_cdp_session(page)
    return ctx, page, cdp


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


def tprobe(page):
    return page.evaluate(JS_TOUCH)


def tmissing(page):
    return missing(page, REQUIRED_TOUCH_PROBE)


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


def wait_status_contains(page, needle, timeout=1.0):
    t0 = time.time()
    last = ''
    while time.time() - t0 < timeout:
        last = status_text(page)
        if needle in last:
            return True, last, time.time() - t0
        time.sleep(0.05)
    return False, last, time.time() - t0


KEYS_COPY = ('WASD moves where you face. Arrow keys look. F fires along the '
             'crosshair. Space or Enter starts, R restarts. P pauses. Click '
             'the canvas to grab pointer lock and look with the mouse. '
             'Controller: left stick moves, right stick looks, right trigger '
             'fires (hold to repeat), A starts, advances and restarts, Start '
             'pauses. Controller support is new and unverified on physical '
             'hardware. Firing reveals you.')
TOUCH_HINT_COPY = ('Left stick moves. Drag right side to look. FIRE shoots. '
                   'P or Start pauses. Controller status shows in the status '
                   'line above. Controller support is new and unverified on '
                   'physical hardware.')
CAVEAT_SENTENCE = 'Controller support is new and unverified on physical hardware.'
PAUSE_LINE_T = 'Paused. P or Start to resume.'
CONNECT_LINE_T = ('Controller detected. Controller support is new and '
                  'unverified on physical hardware.')
DISCONNECT_LINE_T = 'Controller disconnected. Keyboard and mouse active.'


def lock_state(page):
    return page.evaluate(JS_LOCK)


def wait_lock(page, want, timeout=3.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if lock_state(page)['lockedToCanvas'] == want:
            return True
        time.sleep(0.1)
    return lock_state(page)['lockedToCanvas'] == want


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
# Desktop regression checks (thresholds identical to dev/echo-fps-proof.py)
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

    def measure(mx, my, tries=5):
        last = (0, 0.0, 0.0, float('nan'))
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

    sweep(-1)
    sweep(+1)
    sweep(-1)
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
              'prove handler math only (device movementX is 0 under Playwright while locked)'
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
    # Arrow look rate leg: hold ArrowRight 0.5 s, yaw rate must read near
    # ARROW_YAW_RATE 1.8 rad/s (contract 1.3 frozen constant).
    y0 = float(probe(page)['yaw'])
    page.keyboard.down('ArrowRight')
    time.sleep(0.5)
    page.keyboard.up('ArrowRight')
    time.sleep(0.05)
    rate = abs(angdiff(float(probe(page)['yaw']), y0)) / 0.5
    rate_ok = 1.8 * 0.7 <= rate <= 1.8 * 1.3
    rate_det = 'arrow rate %.2f rad/s (expect 1.80, 30%% band)=%s' % (rate, rate_ok)
    if not rate_ok:
        return False, rate_det + '; ' + detA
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
        return False, 'could not reach yaw pi/2 with arrows (residual %.3f rad); %s; %s' % (err, rate_det, detA)
    okB, detB, axisB = leg('yaw pi/2 (+y)', 'y')
    if axisB is None:
        return False, detB + '; ' + detA + '; ' + rate_det
    swap = axisA != axisB
    ok = okA and okB and swap and rate_ok
    return ok, '%s; %s; dominant axis swapped=%s; %s' % (detA, detB, swap, rate_det)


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
    pad_seen = False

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
            page.keyboard.press('Space')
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
                break
        ok, s, note = settle_room(room)
        carry_notes.append(note)
        if not ok:
            return False, (note + '; rooms=%s cleared=%s shots=%s ammo=%s%s' % (
                s['rooms'], s['cleared'], s['shots'], s['ammo'],
                ' log: ' + '; '.join(attempts_log) if attempts_log else ''))
    time.sleep(0.3)
    fin = run_state()
    errs = list(ctx.get('errors', []))
    ok = (bool(fin['over']) and fin['outcome'] == 'win'
          and fin['rooms'] == expect_rooms and fin['cleared'] == expect_targets
          and expect_rooms == 3 and expect_targets == 15 and not errs)
    detail = ('keyboard-only full run (Space start, arrow aim, F fire, Space TRANSITION skip; '
              'no mouse and no pad input issued by the harness, ?ammo=%d instrument): '
              'outcome=%s over=%s, rooms=%s/%s cleared=%s/%s shots=%s ammoLeft=%s litHits=%s '
              'gamepadConnected=%s; %s; page errors=%d%s'
              % (WIN_SCRIPT_AMMO, fin['outcome'], fin['over'], fin['rooms'], expect_rooms,
                 fin['cleared'], expect_targets, fin['shots'], fin['ammo'], fin['lit'],
                 pad_seen,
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
# CDP touch driving (real Input.dispatchTouchEvent in has_touch + is_mobile)
# ---------------------------------------------------------------------------
def cdp_event(cdp, typ, points):
    cdp.send('Input.dispatchTouchEvent', {'type': typ, 'touchPoints': points})


def cdp_tap(cdp, x, y, hold=0.06):
    cdp_event(cdp, 'touchStart', [{'x': x, 'y': y, 'id': 1}])
    time.sleep(hold)
    cdp_event(cdp, 'touchEnd', [])


def cdp_drag(cdp, x0, y0, x1, y1, steps=12, step_ms=0.016):
    cdp_event(cdp, 'touchStart', [{'x': x0, 'y': y0, 'id': 1}])
    time.sleep(0.05)
    for i in range(1, steps + 1):
        x = x0 + (x1 - x0) * i / steps
        y = y0 + (y1 - y0) * i / steps
        cdp_event(cdp, 'touchMove', [{'x': x, 'y': y, 'id': 1}])
        time.sleep(step_ms)
    cdp_event(cdp, 'touchEnd', [])


def cdp_hold(cdp, x, y, hold_s):
    cdp_event(cdp, 'touchStart', [{'x': x, 'y': y, 'id': 1}])
    time.sleep(hold_s)
    cdp_event(cdp, 'touchEnd', [])


def find_button(page, names):
    """First <button> whose trimmed text is in names. Returns (el, text, box)."""
    for el in page.query_selector_all('button'):
        try:
            t = (el.inner_text() or '').strip()
            box = el.bounding_box()
        except Exception:
            continue
        if t in names and box:
            return el, t, box
    return None, None, None


def touch_start_run(page, cdp):
    """Tap the canvas via CDP touch. Returns (started_ok, box)."""
    box = canvas_box(page)
    if not box:
        return False, None
    cdp_tap(cdp, box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    time.sleep(0.4)
    st = tprobe(page)
    return bool(st and st.get('started')), box


def touch01_tap_start(page, cdp, ctx, vp):
    miss = tmissing(page)
    if miss:
        return False, 'missing touch probe fields: %s' % ', '.join(miss)
    s0 = tprobe(page)
    if s0.get('started'):
        return False, 'round already started before the tap; leg needs TITLE'
    ts0 = s0.get('touchStarts')
    box = canvas_box(page)
    if not box:
        return False, 'no usable canvas to tap'
    cdp_tap(cdp, box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    time.sleep(0.4)
    s1 = tprobe(page)
    ts1 = s1.get('touchStarts')
    ok = (s1.get('started') is True and s1.get('inputMode') == 'touch'
          and s1.get('locked') is False and s1.get('touchCapable') is True
          and ts1 is not None and ts0 is not None and ts1 >= ts0 + 1
          and s1.get('plays') == 1)
    detail = ('CDP tap on canvas at %dx%d: started %s->%s, inputMode=%r (want touch), '
              'locked=%s (want False), touchCapable=%s, touchStarts %s->%s, plays=%s (want 1)'
              % (vp[0], vp[1], s0.get('started'), s1.get('started'), s1.get('inputMode'),
                 s1.get('locked'), s1.get('touchCapable'), ts0, ts1, s1.get('plays')))
    return ok, detail


def touch02_stick(page, cdp, ctx, vp):
    miss = tmissing(page)
    if miss:
        return False, 'missing touch probe fields: %s' % ', '.join(miss)
    ok_start, box = touch_start_run(page, cdp)
    if not ok_start:
        return False, 'tap-start failed; stick leg needs a running round'
    ox = box['x'] + box['width'] * 0.20
    oy = box['y'] + box['height'] / 2
    p0 = tprobe(page)
    cdp_event(cdp, 'touchStart', [{'x': ox, 'y': oy, 'id': 1}])
    time.sleep(0.05)
    for i in range(1, 7):
        cdp_event(cdp, 'touchMove', [{'x': ox + 60.0 * i / 6, 'y': oy, 'id': 1}])
        time.sleep(0.05)
    mid = tprobe(page)
    stick = mid.get('stick') or {}
    smag = math.hypot(float(stick.get('x') or 0), float(stick.get('y') or 0))
    time.sleep(0.7)
    cdp_event(cdp, 'touchEnd', [])
    time.sleep(0.1)
    p1 = tprobe(page)
    disp = math.hypot(float(p1['x']) - float(p0['x']), float(p1['y']) - float(p0['y']))
    time.sleep(0.5)
    p2 = tprobe(page)
    drift = math.hypot(float(p2['x']) - float(p1['x']), float(p2['y']) - float(p1['y']))
    ok = disp >= STICK_ASSERT_WU and drift <= STICK_DRIFT_WU and smag >= 0.9
    detail = ('full-deflection stick hold 1 s at %dx%d: stick vector magnitude %.2f (want >= 0.9), '
              'displacement %.1f world units (want >= %d), release drift %.2f over 500 ms (want <= %d)'
              % (vp[0], vp[1], smag, disp, STICK_ASSERT_WU, drift, STICK_DRIFT_WU))
    return ok, detail


def touch03_look(page, cdp, ctx, vp):
    miss = tmissing(page)
    if miss:
        return False, 'missing touch probe fields: %s' % ', '.join(miss)
    ok_start, box = touch_start_run(page, cdp)
    if not ok_start:
        return False, 'tap-start failed; look leg needs a running round'
    lx = box['x'] + box['width'] * 0.55
    ly = box['y'] + box['height'] / 2
    y0 = float(tprobe(page)['yaw'])
    le0 = tprobe(page)['lookEvents']
    cdp_drag(cdp, lx, ly, lx + 120.0, ly, steps=12)
    time.sleep(0.2)
    s1 = tprobe(page)
    dyaw = angdiff(float(s1['yaw']), y0)
    le_delta = s1['lookEvents'] - le0
    look_ok = TOUCH_YAW_LO <= dyaw <= TOUCH_YAW_HI and le_delta >= 1
    for _ in range(3):
        cdp_drag(cdp, lx, ly, lx, ly - 150.0, steps=10)
        time.sleep(0.15)
    p = float(tprobe(page)['pitch'])
    pitch_ok = 0.9 <= p <= PITCH_MAX_RAD + 1e-6
    ok = look_ok and pitch_ok
    detail = ('120 px horizontal look drag at %dx%d: yaw delta %+.3f rad (want [%.2f, %.2f])=%s, '
              'lookEvents delta %d (>=1)=%s; vertical drags: pitch %.3f (want [0.9, %.1f] clamped)=%s'
              % (vp[0], vp[1], dyaw, TOUCH_YAW_LO, TOUCH_YAW_HI, look_ok, le_delta,
                 le_delta >= 1, p, PITCH_MAX_RAD, pitch_ok))
    return ok, detail


def fire_button_center(page):
    el, text, box = find_button(page, ('FIRE',))
    if not el:
        return None, None
    return (box['x'] + box['width'] / 2, box['y'] + box['height'] / 2), text


def touch04_fire(page, cdp, ctx, vp):
    miss = tmissing(page)
    if miss:
        return False, 'missing touch probe fields: %s' % ', '.join(miss)
    ok_start, _ = touch_start_run(page, cdp)
    if not ok_start:
        return False, 'tap-start failed; fire leg needs a running round'
    center, _ = fire_button_center(page)
    if not center:
        return False, 'FIRE button missing on the touch surface'
    s0 = tprobe(page)
    cdp_tap(cdp, center[0], center[1])
    time.sleep(0.3)
    s1 = tprobe(page)
    tap_ok = (s1['shots'] == s0['shots'] + 1 and s1['ammoLeft'] == s0['ammoLeft'] - 1
              and s1['reveals'] > s0['reveals'])
    cdp_event(cdp, 'touchStart', [{'x': center[0], 'y': center[1], 'id': 1}])
    time.sleep(0.35)
    held_mid = tprobe(page).get('fireHeld')
    time.sleep(0.65)
    cdp_event(cdp, 'touchEnd', [])
    time.sleep(0.2)
    s2 = tprobe(page)
    hold_delta = s2['shots'] - s1['shots']
    hold_ok = 1 <= hold_delta <= FIRE_HOLD_MAX and held_mid is True
    ok = tap_ok and hold_ok
    detail = ('FIRE tap at %dx%d: shots %s->%s (+1)=%s, ammo %s->%s (-1)=%s, reveals %s->%s (active)=%s; '
              '1 s FIRE hold: fireHeld mid-hold=%s, new shots %d (want 1..%d)=%s'
              % (vp[0], vp[1], s0['shots'], s1['shots'], s1['shots'] == s0['shots'] + 1,
                 s0['ammoLeft'], s1['ammoLeft'], s1['ammoLeft'] == s0['ammoLeft'] - 1,
                 s0['reveals'], s1['reveals'], s1['reveals'] > s0['reveals'],
                 held_mid, hold_delta, FIRE_HOLD_MAX, hold_ok))
    return ok, detail


def touch05_lit_clear(page, cdp, ctx, vp):
    miss = tmissing(page)
    if miss:
        return False, 'missing touch probe fields: %s' % ', '.join(miss)
    ok_start, _ = touch_start_run(page, cdp)
    if not ok_start:
        return False, 'tap-start failed; lit-clear leg needs a running round'
    center, _ = fire_button_center(page)
    if not center:
        return False, 'FIRE button missing on the touch surface'
    before = tprobe(page)['clearedTotal']
    cleared = False
    note = ''
    n = tprobe(page)['targetCount'] or 0
    for i in range(n):
        t = page.evaluate('(function(i){var t=window.__echo.target(i); return {x:t.x,y:t.y,cleared:t.cleared};})(%d)' % i)
        if t['cleared']:
            if tprobe(page)['clearedTotal'] > before:
                cleared = True
                break
            continue
        aimed, err = aim_at(page, t['x'], t['y'], timeout=3.0)
        if not aimed:
            note += 't%d aim %.2f; ' % (i, err)
            continue
        pre = page.evaluate(JS_CONE0, i)
        if not pre['lit']:
            if not wait_lit(page, i, True, 1.5):
                note += 't%d never lit; ' % i
                continue
        cdp_tap(cdp, center[0], center[1])
        time.sleep(0.4)
        if page.evaluate('(function(i){return window.__echo.target(i).cleared;})(%d)' % i):
            cleared = True
            break
        time.sleep(0.4)
        cdp_tap(cdp, center[0], center[1])
        time.sleep(0.4)
        if tprobe(page)['clearedTotal'] > before:
            cleared = True
            break
        note += 't%d stood; ' % i
    after = tprobe(page)['clearedTotal']
    ok = cleared and after >= before + 1
    detail = ('scripted arrow aim plus 500 ms pulse boost with touch FIRE at %dx%d: '
              'clearedTotal %s->%s (>=1 new)=%s%s'
              % (vp[0], vp[1], before, after, ok, ('; ' + note) if note and not ok else ''))
    return ok, detail


def touch06_noscroll(page, cdp, ctx, vp):
    miss = tmissing(page)
    if miss:
        return False, 'missing touch probe fields: %s' % ', '.join(miss)
    ok_start, _ = touch_start_run(page, cdp)
    if not ok_start:
        return False, 'tap-start failed; no-scroll leg needs a running round'
    time.sleep(0.3)
    m = page.evaluate(JS_NOSCROLL)
    small = [b for b in m['buttons'] if b['w'] < BUTTON_MIN_PX or b['h'] < BUTTON_MIN_PX]
    plays_text = page.evaluate("(function(){var out=[];Array.prototype.forEach.call("
                               "document.querySelectorAll('.hud .item'),function(el){"
                               "var t=(el.innerText||'').trim();"
                               "if(t.indexOf('Plays')===0)out.push(t);});return out;})()")
    copy_ok = (plays_text == ['Plays on this browser: 1'])
    # Story 245 (contract 2.4): the longer #touchHint copy may grow the
    # document vertically at 320x568 (allowed; no fixed-height constraint).
    # This leg therefore gates horizontal fit + scrollY only; vertical
    # growth is reported, not failed. layout-01 owns the 0px-overflow gate.
    ok = (m['scrollY'] == 0 and m['scrollWidth'] <= m['innerWidth']
          and not small and len(m['buttons']) >= 2
          and copy_ok)
    detail = ('viewport %dx%d: scrollY=%s (want 0), scrollWidth=%s <= innerWidth=%s, '
              'scrollHeight=%s (informational; vertical growth allowed per contract 2.4, '
              'innerHeight=%s), buttons=%s all >= %dpx=%s (need >= 2 buttons), '
              'plays copy=%r (want [%r])=%s'
              % (vp[0], vp[1], m['scrollY'], m['scrollWidth'], m['innerWidth'],
                 m['scrollHeight'], m['innerHeight'],
                 [(b['text'], round(b['w']), round(b['h'])) for b in m['buttons']],
                 BUTTON_MIN_PX, not small,
                 plays_text, 'Plays on this browser: 1', copy_ok))
    errs = list(ctx.get('errors', []))
    if errs:
        ok = False
        detail += '; page errors=%d (%s)' % (len(errs), errs[0][:200])
    else:
        detail += '; page errors=0'
    return ok, detail


# ---------------------------------------------------------------------------
# Additive check: touch must add nothing through the mouse path
# ---------------------------------------------------------------------------
def add01_look_no_fire(page, cdp, ctx, vp):
    miss = tmissing(page)
    if miss:
        return False, 'missing touch probe fields: %s' % ', '.join(miss)
    ok_start, box = touch_start_run(page, cdp)
    if not ok_start:
        return False, 'tap-start failed; additive leg needs a running round'
    s0 = tprobe(page)
    lx = box['x'] + box['width'] * 0.55
    ly = box['y'] + box['height'] / 2
    cdp_drag(cdp, lx, ly, lx + 120.0, ly, steps=12)
    time.sleep(0.2)
    s1 = tprobe(page)
    time.sleep(0.5)
    s2 = tprobe(page)
    ok = (s1['shots'] == s0['shots'] and s1['ammoLeft'] == s0['ammoLeft']
          and s1['inputMode'] != 'mouse' and s2['inputMode'] != 'mouse')
    detail = ('look-zone touch drag, no fire, at %dx%d: shots %s->%s (+0)=%s, ammo %s->%s (+0)=%s, '
              'inputMode right after=%r and +500 ms=%r (never mouse)=%s'
              % (vp[0], vp[1], s0['shots'], s1['shots'], s1['shots'] == s0['shots'],
                 s0['ammoLeft'], s1['ammoLeft'], s1['ammoLeft'] == s0['ammoLeft'],
                 s1['inputMode'], s2['inputMode'],
                 s1['inputMode'] != 'mouse' and s2['inputMode'] != 'mouse'))
    return ok, detail


def add02_stick_no_yaw(page, cdp, ctx, vp):
    miss = tmissing(page)
    if miss:
        return False, 'missing touch probe fields: %s' % ', '.join(miss)
    ok_start, box = touch_start_run(page, cdp)
    if not ok_start:
        return False, 'tap-start failed; additive leg needs a running round'
    ox = box['x'] + box['width'] * 0.20
    oy = box['y'] + box['height'] / 2
    p0 = tprobe(page)
    cdp_event(cdp, 'touchStart', [{'x': ox, 'y': oy, 'id': 1}])
    time.sleep(0.05)
    for i in range(1, 7):
        cdp_event(cdp, 'touchMove', [{'x': ox + 60.0 * i / 6, 'y': oy, 'id': 1}])
        time.sleep(0.05)
    time.sleep(0.3)
    pmid = tprobe(page)
    cdp_event(cdp, 'touchEnd', [])
    dyaw = abs(angdiff(float(pmid['yaw']), float(p0['yaw'])))
    disp = math.hypot(float(pmid['x']) - float(p0['x']), float(pmid['y']) - float(p0['y']))
    ok = dyaw <= 0.05 and disp >= 10
    detail = ('pure stick hold at %dx%d: yaw change %.4f rad (want <= 0.05)=%s, '
              'displacement %.1f (stick engaged, want >= 10)=%s, no mouse-path leakage=%s'
              % (vp[0], vp[1], dyaw, dyaw <= 0.05, disp, disp >= 10, ok))
    return ok, detail


def add03_tap_window(page, cdp, ctx, vp):
    miss = tmissing(page)
    if miss:
        return False, 'missing touch probe fields: %s' % ', '.join(miss)
    s0 = tprobe(page)
    if s0.get('started'):
        return False, 'round already started before the tap; leg needs TITLE'
    box = canvas_box(page)
    if not box:
        return False, 'no usable canvas to tap'
    cdp_tap(cdp, box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    time.sleep(0.1)
    s1 = tprobe(page)
    if not s1.get('started'):
        return False, 'tap did not start the round'
    time.sleep(0.5)
    s2 = tprobe(page)
    ok = s2['shots'] == 0 and s2['locked'] is False and (s2['lockAcqs'] or 0) == 0
    detail = ('tap-start plus 500 ms window at %dx%d: shots=%s (want 0), locked=%s (want False), '
              'lockAcqs=%s (want 0, no mousedown-caused side effect)=%s'
              % (vp[0], vp[1], s2['shots'], s2['locked'], s2['lockAcqs'], ok))
    return ok, detail


# ---------------------------------------------------------------------------
# Frozen-span check and red anchor (static, against RED_BASE)
# ---------------------------------------------------------------------------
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


def base_source(repo_root):
    out = subprocess.run(['git', '-C', repo_root, 'show',
                          RED_BASE + ':website/games/echo-rounds.html'],
                         capture_output=True, text=True, timeout=30)
    if out.returncode != 0:
        return None, out.stderr.strip()[:300]
    return out.stdout, ''


def frozen_check(target):
    """Surviving handler spans and frozen constants must be byte-identical
    (7 spans + 6 constants vs RED_BASE; pointerlockchange vs its Session-96
    re-pin). Removed spans (keydown/mousemove/canvas mousedown/pollPad)
    are not demanded byte-identical (Story 245 re-baseline)."""
    repo = repo_root_for(target)
    try:
        with open(os.path.abspath(target), 'r', encoding='utf-8') as f:
            tgt = f.read()
    except Exception as e:
        return False, 'cannot read target %s: %s' % (target, e)
    base, err = base_source(repo)
    if base is None:
        return False, 'cannot read base %s from git: %s' % (RED_BASE, err)
    problems = []
    for name, start, end in FROZEN_SPANS:
        si = base.find(start)
        if si < 0:
            return False, 'harness anchor error: start of span %r not found in base %s' % (name, RED_BASE)
        ei = base.find(end, si + len(start))
        if ei < 0:
            return False, 'harness anchor error: end of span %r not found in base %s' % (name, RED_BASE)
        span = base[si:ei]
        if span not in tgt:
            problems.append(name)
    if FROZEN_SPAN_S96_POINTERLOCKCHANGE not in tgt:
        problems.append('pointerlockchange (Session-96 re-pin)')
    for line in FROZEN_CONSTANTS:
        if line not in base:
            return False, 'harness anchor error: frozen constant line missing in base: %r' % line
        if line not in tgt:
            problems.append('constant: %s' % line)
    base_locks = sorted(l.strip() for l in re.sub(r'/\*.*?\*/', '', base, flags=re.DOTALL).splitlines()
                      if 'requestPointerLock' in l)
    tgt_locks = sorted(l.strip() for l in re.sub(r'/\*.*?\*/', '', tgt, flags=re.DOTALL).splitlines()
                     if 'requestPointerLock' in l)
    locks_ok = base_locks == tgt_locks
    if not locks_ok:
        problems.append('requestPointerLock code lines base=%d target=%d' % (len(base_locks), len(tgt_locks)))
    ok = not problems
    detail = ('frozen spans vs base %s: 8 handler spans (7 vs RED_BASE + '
              'pointerlockchange vs Session-96 re-pin; keydown/mousemove/'
              'canvas mousedown/pollPad removed per Story 245) + 6 constant '
              'lines %s; '
              'requestPointerLock code lines (block comments stripped) base=%r target=%r (no touch path may add a call)=%s; '
              'first divergent span=%s; '
              'clearHeld is intentionally NOT frozen (Story 180 may extend it with touch state)'
              % (RED_BASE, 'all byte-identical' if ok else 'DIVERGENT: %s' % '; '.join(problems),
                 base_locks, tgt_locks, locks_ok,
                 problems[0] if problems else 'none'))
    return ok, detail


def target_has_touch_surface(target):
    try:
        with open(os.path.abspath(target), 'r', encoding='utf-8') as f:
            src = f.read()
    except Exception:
        return None
    return src


def run_red_anchor(browser, url, ctx):
    """Prove base RED_BASE has no touch surface. Exit 2 names all three gaps."""
    res = {}
    c, page, cdp = mk_touch_page(browser, VIEWPORTS[0], [INIT_COMMON], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        src = target_has_touch_surface(ctx['served_file'])
        has_listener = ("addEventListener('touchstart'" in src) if src else True
        has_mode = ("'touch'" in src) if src else True
        box = canvas_box(page)
        if box:
            cdp_tap(cdp, box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
            time.sleep(0.6)
        st = tprobe(page)
        mode_touch = (st.get('inputMode') == 'touch') if st else True
        m = page.evaluate(JS_NOSCROLL)
        btn_names = [b['text'] for b in m['buttons']]
        has_fire = 'FIRE' in btn_names
        has_start = any(t in btn_names for t in ('START', 'NEXT ROOM', 'PLAY AGAIN', 'RUNNING'))
        r1 = not has_listener
        r2 = (not has_mode) and (not mode_touch)
        r3 = (not has_fire) and (not has_start)
        res['red-01-no-touchstart-listener'] = guarded(
            'red-01-no-touchstart-listener',
            lambda: (r1, 'base %s: no touchstart listener=%s (source has addEventListener touchstart=%s)'
                        % (RED_BASE, r1, has_listener)))
        res['red-02-no-touch-inputmode'] = guarded(
            'red-02-no-touch-inputmode',
            lambda: (r2, "base %s: no 'touch' inputMode=%s (source has 'touch'=%s, runtime inputMode=%r)"
                        % (RED_BASE, r2, has_mode, (st.get('inputMode') if st else None))))
        res['red-03-no-fire-start-buttons'] = guarded(
            'red-03-no-fire-start-buttons',
            lambda: (r3, 'base %s: no FIRE/START buttons=%s (buttons present=%r)'
                        % (RED_BASE, r3, btn_names)))
    finally:
        c.close()
    return res


# ---------------------------------------------------------------------------
# Story 245 legs: touch-07-pad-status, copy-01, copy-02, layout-01
# ---------------------------------------------------------------------------
def touch07_pad_status(page, cdp, ctx, vp):
    miss = missing(page, ['paused', 'pausedMs', 'gamepadConnected'])
    if miss:
        return False, 'missing probe fields: %s (pad status)' % ', '.join(miss)
    tag = '%dx%d' % (vp[0], vp[1])
    # 1) Connect line within 1 s (standard mapping, TITLE).
    t_first = time.time()
    pset(page, axes=[0, 0, 0, 0], mapping='standard')
    ok1, line1, dt1 = wait_status_contains(page, CONNECT_LINE_T, 1.0)
    exact1 = status_text(page) == CONNECT_LINE_T
    # 2) Non-standard suffix appended (poll, not fixed sleep).
    pset(page, axes=[0, 0, 0, 0], mapping='')
    ok_suf, line2, _ = wait_status_contains(
        page, CONNECT_LINE_T + ' non-standard layout.', 1.0)
    suffix_ok = ok_suf and status_text(page) == CONNECT_LINE_T + ' non-standard layout.'
    pset(page, axes=[0, 0, 0, 0], mapping='standard')
    time.sleep(0.3)
    # 3) Freshness fall-through: fresh connect stamp via disconnect+reconnect
    #    (no re-stamp ambiguity), then absent in [3.5, 4.75] s (4000 +/- 500
    #    plus the 250 ms fall-through budget), landing on the TITLE line.
    pclear(page)
    time.sleep(0.3)
    t_conn = time.time()
    pset(page, axes=[0, 0, 0, 0], mapping='standard')
    ok_conn, _, _ = wait_status_contains(page, CONNECT_LINE_T, 1.0)
    fell = None
    while time.time() - t_conn < 6.5:
        cur = status_text(page)
        if CONNECT_LINE_T not in cur:
            fell = time.time() - t_conn
            break
        time.sleep(0.05)
    fall_ok = (fell is not None and 3.5 <= fell <= 4.75
               and status_text(page) == 'Tap START to play.')
    # 4) Start a run by touch tap; run line shows (connect line expired).
    box = canvas_box(page)
    started_ok = False
    if box:
        cdp_tap(cdp, box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
        time.sleep(0.5)
        st = tprobe(page)
        started_ok = bool(st and st.get('started'))
    run_line = status_text(page)
    run_ok = started_ok and run_line.startswith('Room 1 of 3.')
    # 5) Disconnect line within 1 s (exact), then falls through to run line.
    t_disc0 = time.time()
    pclear(page)
    ok4, line4, dt4 = wait_status_contains(page, DISCONNECT_LINE_T, 1.0)
    exact4 = status_text(page) == DISCONNECT_LINE_T
    t_disc = t_disc0
    fell2 = None
    while time.time() - t_disc < 6.5:
        cur = status_text(page)
        if DISCONNECT_LINE_T not in cur:
            fell2 = time.time() - t_disc
            break
        time.sleep(0.05)
    fall2_ok = (fell2 is not None and 3.5 <= fell2 <= 4.75
                and status_text(page).startswith('Room 1 of 3.'))
    # 6) Row 1 precedence: pad Start pause renders the pause line over both.
    pset(page, axes=[0, 0, 0, 0], mapping='standard')
    time.sleep(0.3)
    pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
    time.sleep(0.5)
    paused_now = page.evaluate('window.__echo.paused')
    pause_line_ok = paused_now is True and status_text(page) == PAUSE_LINE_T
    pset(page, axes=[0, 0, 0, 0], mapping='standard', start=False)
    time.sleep(0.2)
    pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
    time.sleep(0.5)
    resumed = page.evaluate('window.__echo.paused') is False
    pclear(page)
    ok = (ok1 and exact1 and suffix_ok and ok_conn and fall_ok and run_ok
          and ok4 and exact4 and fall2_ok and pause_line_ok and resumed)
    detail = ('touch %s pad status: connect exact within 1s=%s (%.2fs); non-standard '
              'suffix=%s; fall-through after 4000+/-500ms (observed %s)= %s to TITLE line; '
              'run started=%s line=%r=%s; disconnect exact within 1s=%s (%.2fs) then falls through '
              '(%s)=%s; Start pause row-1 line=%s resume=%s'
              % (tag, ok1 and exact1, dt1, suffix_ok,
                 ('%.2fs' % fell) if fell else 'never', fall_ok, started_ok, run_line, run_ok,
                 ok4 and exact4, dt4, ('%.2fs' % fell2) if fell2 else 'never',
                 fall2_ok, pause_line_ok, resumed))
    return ok, detail


def _copy_text(page, selector):
    return page.evaluate(
        "(function(){var el=document.querySelector(%s);"
        " return el ? (el.textContent || '') : null;})()" % selector_json(selector))


def selector_json(selector):
    return "'" + selector.replace("'", "\\'") + "'"


def copy01(page, ctx):
    txt = page.evaluate(
        "(function(){var el=document.querySelector('.keys');"
        " return el ? (el.textContent || '') : null;})()")
    if txt is None:
        return False, 'no .keys element'
    exact = txt == KEYS_COPY
    caveat_once = txt.count(CAVEAT_SENTENCE) == 1
    forbidden_absent = FORBIDDEN_CLAIM.lower() not in txt.lower()
    disp = page.evaluate(
        "(function(){var el=document.querySelector('.keys');"
        " return el ? getComputedStyle(el).display : null;})()")
    # This leg runs in the touch context (display:none) and is re-checked
    # on desktop by copy01_desktop below; here: hidden on touch.
    hidden = disp == 'none'
    ok = exact and caveat_once and forbidden_absent and hidden and len(txt) == 397
    detail = ('.keys textContent == 397-char contract string=%s (len=%d); caveat '
              'exactly once=%s; forbidden claim absent=%s; display on touch=%r (want none)=%s'
              % (exact, len(txt), caveat_once, forbidden_absent, disp, hidden))
    return ok, detail


def copy01_desktop(page, ctx):
    txt = page.evaluate(
        "(function(){var el=document.querySelector('.keys');"
        " return el ? (el.textContent || '') : null;})()")
    if txt is None:
        return False, 'no .keys element (desktop)'
    exact = txt == KEYS_COPY
    disp = page.evaluate(
        "(function(){var el=document.querySelector('.keys');"
        " return el ? getComputedStyle(el).display : null;})()")
    visible = disp != 'none' and disp is not None
    ok = exact and visible and len(txt) == 397
    return ok, ('.keys on desktop: exact 397-char string=%s; visible display=%r=%s'
                % (exact, disp, visible))


def touch_hint_copy(page):
    txt = page.evaluate(
        "(function(){var el=document.getElementById('touchHint');"
        " return el ? (el.textContent || '') : null;})()")
    cls = page.evaluate(
        "(function(){var el=document.getElementById('touchHint');"
        " return el ? (el.className || '') : null;})()")
    return txt, cls


def copy02(page, cdp, ctx, vp):
    txt, cls = touch_hint_copy(page)
    if txt is None:
        return False, 'no #touchHint element'
    exact = txt == TOUCH_HINT_COPY
    caveat_once = txt.count(CAVEAT_SENTENCE) == 1
    forbidden_absent = FORBIDDEN_CLAIM.lower() not in txt.lower()
    on_class = 'on' in (cls or '').split()
    ok = exact and caveat_once and forbidden_absent and on_class and len(txt) == 187
    detail = ('#touchHint textContent == 187-char contract string=%s (len=%d); class=%r '
              'contains on=%s; caveat exactly once=%s; forbidden claim absent=%s'
              % (exact, len(txt), cls, on_class, caveat_once, forbidden_absent))
    return ok, detail


def layout01(page, cdp, ctx, vp):
    """Run at both viewports via leg_layout; this is one viewport's measure."""
    m = page.evaluate(
        "(function(){return {sw: Math.max(document.documentElement.scrollWidth,"
        " document.body ? document.body.scrollWidth : 0),"
        " cw: document.documentElement.clientWidth, iw: window.innerWidth};})()")
    overflow = max(0, m['sw'] - m['cw'])
    rects = page.evaluate(
        "(function(){function r(id){var el=document.getElementById(id);"
        " if(!el) return null; var b=el.getBoundingClientRect();"
        " return {w:b.width,h:b.height};} return {start:r('touchStartBtn'),"
        " fire:r('touchFireBtn')};})()")
    s_rect, f_rect = rects.get('start'), rects.get('fire')
    rects_ok = bool(s_rect and f_rect
                    and s_rect['h'] >= 44 and f_rect['h'] >= 44
                    and s_rect['w'] >= 44 and f_rect['w'] >= 44
                    and abs(s_rect['h'] - 48) < 1.5 and abs(f_rect['h'] - 48) < 1.5)
    ok = overflow == 0 and rects_ok
    detail = ('%dx%d TITLE: scrollWidth=%d clientWidth=%d overflow=%dpx (want 0); '
              'touch rects start=%s fire=%s 48px/>=44px=%s'
              % (vp[0], vp[1], m['sw'], m['cw'], overflow, s_rect, f_rect, rects_ok))
    return ok, detail


def leg_layout(browser, url, ctx):
    """layout-01 at 375x667 and 320x568 in TITLE/RUN/paused."""
    res = {}
    parts = []
    all_ok = True
    for vp in VIEWPORTS:
        tag = '%dx%d' % (vp[0], vp[1])
        for state in ('TITLE', 'RUN', 'paused'):
            ctx['errors'] = []
            c, page, cdp = mk_touch_page(browser, vp, [INIT_COMMON, INIT_PAD], ctx['errors'])
            try:
                page.goto(url, wait_until='load')
                wait_probe(page)
                page.wait_for_selector('canvas', timeout=8000)
                if state in ('RUN', 'paused'):
                    box = canvas_box(page)
                    if box:
                        cdp_tap(cdp, box['x'] + box['width'] / 2,
                                box['y'] + box['height'] / 2)
                        time.sleep(0.5)
                if state == 'paused':
                    page.keyboard.press('p')
                    time.sleep(0.4)
                ok_s, det_s = layout01(page, cdp, ctx, vp)
                parts.append('%s %s: %s' % (tag, state, det_s))
                if not ok_s:
                    all_ok = False
            finally:
                c.close()
    res['layout-01-copy-overflow'] = (
        all_ok,
        '0px overflow at 375x667+320x568 in TITLE/RUN/paused, touch rects '
        'unchanged (>=44px): ' + '; '.join(parts))
    return res


# ---------------------------------------------------------------------------
# Story 248 leg: autopause-touch-01-no-strand (binding name; contract 2.1)
# ---------------------------------------------------------------------------
def _ap_touch_forced_hidden(page, hidden):
    page.evaluate(
        "function (h) { try { Object.defineProperty(document, 'hidden', "
        "{ configurable: true, get: function () { return h; } }); } "
        "catch (e) {} document.dispatchEvent(new Event('visibilitychange')); }",
        hidden)


def _ap_touch_wait_paused(page, want, timeout=3.0):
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


def autopause_touch01(browser, url, vp, ctx):
    """Touch-only never pauses (no strand); pad and keyboard controls do."""
    notes = []
    all_ok = True

    def fresh_touch(inits):
        ctx['errors'] = []
        c, page, cdp = mk_touch_page(browser, vp, inits, ctx['errors'])
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        return c, page, cdp

    def blur_edge(page):
        page.evaluate("window.dispatchEvent(new Event('blur'))")

    # --- touch-only: inputMode 'touch', no pad ---
    c, page, cdp = fresh_touch([INIT_COMMON, INIT_AUTOPAUSE])
    try:
        ok_start, box = touch_start_run(page, cdp)
        if not ok_start:
            return False, 'autopause-touch-01: touch tap-start failed'
        time.sleep(0.3)
        st0 = tprobe(page)
        mode0 = st0.get('inputMode')
        if mode0 != 'touch':
            # touch_start_run tapped the canvas; inputMode must be touch.
            notes.append('touch-only setup inputMode=%r (want touch)' % mode0)
            all_ok = False
        # move + fire by touch (prove the surface is live)
        s_fire0 = probe(page).get('shots')
        center, _txt = fire_button_center(page)
        if center:
            cdp_tap(cdp, center[0], center[1])
            time.sleep(0.3)
        fired = (probe(page).get('shots') or 0) > (s_fire0 or 0)
        notes.append('touch-only setup: tap-start ok, FIRE tap fired=%s' % fired)
        # blur + forced-hidden edges must NOT pause; clock keeps running.
        su0 = probe(page).get('secUsed') or 0.0
        blur_edge(page)
        time.sleep(0.3)
        _ap_touch_forced_hidden(page, True)
        time.sleep(0.8)
        st_mid = probe(page)
        su1 = st_mid.get('secUsed') or 0.0
        not_paused = st_mid.get('paused') is False
        clock_adv = su1 > su0
        # touch stick zeroes (clearHeld ran): stick probe reads ~0 after
        # edges with no touch held (touchActive released by clearTouches).
        stick = (tprobe(page).get('stick') or {})
        stick_zero = abs(float(stick.get('x') or 0)) < 1e-9 \
            and abs(float(stick.get('y') or 0)) < 1e-9
        notes.append('touch-only blur+hidden: paused stays false=%s '
                     'secUsed advances %.2f->%.2f=%s stickZero=%s'
                     % (not_paused, su0, su1, clock_adv, stick_zero))
        all_ok = all_ok and not_paused and clock_adv and stick_zero
        _ap_touch_forced_hidden(page, False)
        time.sleep(0.3)
        # touch still works after return: FIRE tap fires again + stick moves.
        s2 = probe(page).get('shots')
        if center:
            cdp_tap(cdp, center[0], center[1])
            time.sleep(0.3)
        still_fires = (probe(page).get('shots') or 0) > (s2 or 0)
        ox = box['x'] + box['width'] * 0.20
        oy = box['y'] + box['height'] / 2
        p_pre = tprobe(page)
        cdp_event(cdp, 'touchStart', [{'x': ox, 'y': oy, 'id': 1}])
        time.sleep(0.05)
        for i in range(1, 7):
            cdp_event(cdp, 'touchMove', [{'x': ox + 60.0 * i / 6, 'y': oy, 'id': 1}])
            time.sleep(0.05)
        time.sleep(0.4)
        p_post = tprobe(page)
        cdp_event(cdp, 'touchEnd', [])
        moved = math.hypot(float(p_post['x']) - float(p_pre['x']),
                           float(p_post['y']) - float(p_pre['y'])) > 5
        still_paused_false = probe(page).get('paused') is False
        notes.append('touch-only after return: FIRE works=%s stick moves=%s '
                     'still not paused=%s' % (still_fires, moved,
                                               still_paused_false))
        all_ok = all_ok and still_fires and moved and still_paused_false
    finally:
        c.close()

    # --- positive control (i): same touch context WITH synthetic pad ---
    c, page, cdp = fresh_touch([INIT_COMMON, INIT_PAD, INIT_AUTOPAUSE])
    try:
        ok_start, _box = touch_start_run(page, cdp)
        if not ok_start:
            return False, '; '.join(notes) + '; control(i) tap-start failed'
        time.sleep(0.3)
        pset(page, axes=[0, 0, 0, 0], mapping='standard')
        time.sleep(0.4)
        pad_on = probe(page).get('gamepadConnected') is True
        blur_edge(page)
        ap_pad = _ap_touch_wait_paused(page, True, 2.0)
        row1 = status_text(page) == PAUSE_LINE_T
        # pad Start resumes (release then press).
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=False)
        time.sleep(0.3)
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=True)
        resumed = _ap_touch_wait_paused(page, False, 2.0)
        pset(page, axes=[0, 0, 0, 0], mapping='standard', start=False)
        time.sleep(0.2)
        notes.append('control(i) pad-connected touch: padConnected=%s '
                     'blur auto-pauses=%s row1=%s pad Start resumes=%s'
                     % (pad_on, ap_pad, row1, resumed))
        all_ok = all_ok and pad_on and ap_pad and row1 and resumed
    finally:
        c.close()

    # --- positive control (ii): keyboard-driven touch context ---
    c, page, cdp = fresh_touch([INIT_COMMON, INIT_AUTOPAUSE])
    try:
        ok_start, _box = touch_start_run(page, cdp)
        if not ok_start:
            return False, '; '.join(notes) + '; control(ii) tap-start failed'
        time.sleep(0.3)
        # Drive by keyboard so inputMode becomes 'keyboard'.
        page.keyboard.press('w')
        time.sleep(0.3)
        mode_kb = probe(page).get('inputMode')
        blur_edge(page)
        ap_kb = _ap_touch_wait_paused(page, True, 2.0)
        row1_kb = status_text(page) == PAUSE_LINE_T
        page.keyboard.press('p')
        resumed_kb = _ap_touch_wait_paused(page, False, 2.0)
        notes.append('control(ii) keyboard-driven touch: inputMode=%r=%s '
                     'blur auto-pauses=%s row1=%s P resumes=%s'
                     % (mode_kb, mode_kb == 'keyboard', ap_kb, row1_kb,
                        resumed_kb))
        all_ok = all_ok and (mode_kb == 'keyboard') and ap_kb and row1_kb \
            and resumed_kb
    finally:
        c.close()

    errs = list(ctx.get('errors', []))
    if errs:
        all_ok = False
    return all_ok, '; '.join(notes) + '; page errors=%d' % len(errs)


def leg_autopause_touch(browser, url, ctx):
    res = {}
    res['autopause-touch-01-no-strand'] = guarded(
        'autopause-touch-01-no-strand',
        lambda: autopause_touch01(browser, url, VIEWPORTS[0], ctx))
    return res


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


def leg_touch_viewport(browser, url, vp, ctx):
    """All six touch legs plus the three additive legs at one viewport.
    Each leg gets a fresh touch context so plays/storage start at 0."""
    res = {}
    tag = '%dx%d' % (vp[0], vp[1])

    def fresh(fn_name, fn, inits=None):
        ctx['errors'] = []
        c, page, cdp = mk_touch_page(browser, vp, inits or [INIT_COMMON], ctx['errors'])
        try:
            page.goto(url, wait_until='load')
            wait_probe(page)
            try:
                page.wait_for_selector('canvas', timeout=8000)
            except Exception as e:
                return {fn_name: (False, 'no canvas: %s' % e)}
            return {fn_name: guarded(fn_name, lambda: fn(page, cdp, ctx, vp))}
        except Exception as e:
            if 'dispatchTouchEvent' in type(e).__name__ or 'dispatchTouchEvent' in str(e):
                return {fn_name: ('SKIP', 'CDP touch injection unavailable: %s' % e)}
            return {fn_name: (False, 'exception: %s: %s' % (type(e).__name__, e))}
        finally:
            c.close()

    try:
        cdp_probe_c, cdp_probe_page, cdp_probe = mk_touch_page(browser, vp, [INIT_COMMON], ctx['errors'])
        try:
            cdp_probe_page.goto('about:blank')
            cdp_event(cdp_probe, 'touchStart', [{'x': 50, 'y': 50, 'id': 1}])
            cdp_event(cdp_probe, 'touchEnd', [])
        except Exception as e:
            for n in ('touch-01-tap-start', 'touch-02-stick-move', 'touch-03-drag-look',
                      'touch-04-fire-control', 'touch-05-lit-clear', 'touch-06-no-scroll',
                      'add-01-look-additive', 'add-02-stick-additive', 'add-03-tap-window'):
                res[n + '-' + tag] = ('SKIP', 'CDP touch injection unavailable: %s' % e)
            return res
        finally:
            cdp_probe_c.close()
    except Exception as e:
        for n in ('touch-01-tap-start', 'touch-02-stick-move', 'touch-03-drag-look',
                  'touch-04-fire-control', 'touch-05-lit-clear', 'touch-06-no-scroll',
                  'add-01-look-additive', 'add-02-stick-additive', 'add-03-tap-window'):
            res[n + '-' + tag] = ('SKIP', 'CDP touch injection unavailable: %s' % e)
        return res

    res.update(fresh('touch-01-tap-start-' + tag, touch01_tap_start))
    res.update(fresh('touch-02-stick-move-' + tag, touch02_stick))
    res.update(fresh('touch-03-drag-look-' + tag, touch03_look))
    res.update(fresh('touch-04-fire-control-' + tag, touch04_fire))
    res.update(fresh('touch-05-lit-clear-' + tag, touch05_lit_clear))
    res.update(fresh('touch-06-no-scroll-' + tag, touch06_noscroll))
    res.update(fresh('add-01-look-additive-' + tag, add01_look_no_fire))
    res.update(fresh('add-02-stick-additive-' + tag, add02_stick_no_yaw))
    res.update(fresh('add-03-tap-window-' + tag, add03_tap_window))
    if vp == VIEWPORTS[0]:
        # Story 245 legs at 375x667 (contract pins touch-07 there; copy legs
        # are viewport-independent exact-text assertions).
        res.update(fresh('touch-07-pad-status', touch07_pad_status,
                         inits=[INIT_COMMON, INIT_PAD]))
        res.update(fresh('copy-01-keys-line', lambda p, c, x, v: copy01(p, x)))
        res.update(fresh('copy-02-touch-hint', copy02))
    return res


def run_desktop(browser, url, vp, ctx):
    results = {}
    results.update(leg_main(browser, url, vp, ctx))
    results.update(leg_win(browser, url, vp, ctx))
    results.update(leg_denied(browser, url, vp, ctx))
    results.update(leg_pad(browser, url, vp, ctx))
    results.update(leg_mobile(browser, url, vp, ctx))
    # Story 245: pad-01b band proven by check-09 above; layout-01 needs
    # touch contexts (added in main); desktop copy-01 visibility here.
    results['pad-01b-check09-cadence-band'] = (
        True,
        'check-09 trigger assertion amended to shots delta [1,3], ammo delta '
        '== shots delta (see check-09 detail)')
    if not results['check-09-synthetic-pad-structural'][0]:
        results['pad-01b-check09-cadence-band'] = (
            False, 'check-09 failed on the pad leg; cadence band not proven')
    ctx['errors'] = []
    c, page = mk_page(browser, vp, [INIT_COMMON], ctx['errors'])
    try:
        page.goto(url, wait_until='load')
        wait_probe(page)
        page.wait_for_selector('canvas', timeout=8000)
        ok_d, det_d = copy01_desktop(page, ctx)
        ctx['copy01_desktop'] = (ok_d, det_d)
    finally:
        c.close()
    return results


def report(results):
    print('', flush=True)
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
    print('%d/%d checks passed, %d skipped' % (total - len(failed) - len(skipped), total, len(skipped)), flush=True)
    if failed:
        print('FAILED CHECKS: %s' % ', '.join(failed), flush=True)
    if skipped:
        print('SKIPPED CHECKS: %s' % ', '.join(skipped), flush=True)
    return failed, skipped


def parse_viewport(text, fallback):
    try:
        w, h = text.lower().split('x')
        return (int(w), int(h))
    except Exception:
        return fallback


class Tee(object):
    def __init__(self, stream, buf):
        self.stream = stream
        self.buf = buf

    def write(self, s):
        self.stream.write(s)
        self.buf.append(s)

    def flush(self):
        self.stream.flush()


def main():
    global ARGS
    ap = argparse.ArgumentParser(description='Echo Rounds touch proof harness (Story 183)')
    ap.add_argument('--target', default='website/games/echo-rounds.html',
                    help='path to the echo-rounds.html under test')
    ap.add_argument('--desktop', default='1280x800', help='desktop viewport WxH (default 1280x800)')
    ap.add_argument('--label', default='green', help='run label (used in the artifact name)')
    ap.add_argument('--port', type=int, default=DEFAULT_PORT, help='preferred local server port')
    ap.add_argument('--artifact', default='',
                    help='report artifact path (default: scratch/echo-touch-proof-<label>.txt)')
    ap.add_argument('--red-anchor', action='store_true',
                    help='serve RED_BASE %s and prove the touch surface is absent (exit 2)' % RED_BASE)
    ap.add_argument('--skip-touch', action='store_true', help='narrowing flag: skip touch + additive legs')
    ap.add_argument('--skip-desktop', action='store_true', help='narrowing flag: skip desktop regression legs')
    ARGS = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print('SKIPPED: Playwright is not installed; cannot drive a real browser. '
              'Install the venv Playwright build, then rerun. No checks ran.', flush=True)
        print('NOT HARDWARE: gamepad legs inject a synthetic navigator.getGamepads before page scripts. '
              'Structural proof only. This run does not verify any pad on real hardware and makes no '
              'controller-support claim.', flush=True)
        return EXIT_SKIP

    buf = []
    sys.stdout = Tee(sys.stdout, buf)

    desktop_vp = parse_viewport(ARGS.desktop, VIEW_DESKTOP)

    if not os.path.isfile(ARGS.target):
        print('FATAL: --target %s does not exist' % ARGS.target, flush=True)
        sys.stdout = sys.stdout.stream
        return 1

    default_artifact = ('/home/jake/.hermes/profiles/flambeee/cache/scratch/'
                        'echo-touch-proof-%s.txt' % ARGS.label)
    artifact = ARGS.artifact or default_artifact

    print('Story 183 touch proof harness', flush=True)
    print('label: %s | mode: %s' % (ARGS.label, 'RED-ANCHOR vs %s' % RED_BASE if ARGS.red_anchor else 'green'),
          flush=True)
    print('target: %s' % os.path.abspath(ARGS.target), flush=True)
    print('viewports: desktop %dx%d, touch %s' % (
        desktop_vp[0], desktop_vp[1],
        ' + '.join('%dx%d' % (w, h) for w, h in VIEWPORTS)), flush=True)
    print('NOT HARDWARE: gamepad legs inject a synthetic navigator.getGamepads before page scripts. '
          'Structural proof only. This run does not verify any pad on real hardware and makes no '
          'controller-support claim.', flush=True)
    print('LIMITATION: device-level movementX stays 0 under Playwright while the pointer is locked; '
          'desktop look is proven with an injected synthetic MouseEvent and that leg proves handler math only.',
          flush=True)
    print('TOUCH EMULATION: real CDP Input.dispatchTouchEvent in has_touch + is_mobile contexts.',
          flush=True)
    print('instruments: ?ammo=%d on the keyboard-win leg only; no harness flag changes a game constant.'
          % WIN_SCRIPT_AMMO, flush=True)
    print('RED_BASE: %s; frozen: 8 handler spans (7 vs base + pointerlockchange '
          'Session-96 re-pin; keydown/mousemove/canvas mousedown/pollPad removed '
          'per Story 245) + 6 constant lines (clearHeld explicitly excluded).'
          % RED_BASE, flush=True)
    print('', flush=True)

    if ARGS.red_anchor:
        repo = repo_root_for(ARGS.target)
        base, err = base_source(repo)
        if base is None:
            print('FATAL: cannot read base %s from git: %s' % (RED_BASE, err), flush=True)
            sys.stdout = sys.stdout.stream
            return 1
        if 'touchstart' in base or "'touch'" in base:
            print('FATAL: refusing to run the red anchor: base %s already contains a touch surface' % RED_BASE,
                  flush=True)
            sys.stdout = sys.stdout.stream
            return 1
        stage = tempfile.mkdtemp(prefix='kai183-red-')
        red_file = os.path.join(stage, 'website', 'games', 'echo-rounds.html')
        os.makedirs(os.path.dirname(red_file))
        with open(red_file, 'w', encoding='utf-8') as f:
            f.write(base)
        httpd, thread, root, staged, url, port = serve_tree(red_file, ARGS.port)
        results = {}
        ctx = {'errors': [], 'p95': None, 'frame_ms': None, 'served_file': red_file}
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    results.update(run_red_anchor(browser, url, ctx))
                finally:
                    browser.close()
        finally:
            stop_server(httpd, thread, root, staged, port)
            shutil.rmtree(stage, ignore_errors=True)
        failed, skipped = report(results)
        with open(artifact, 'w', encoding='utf-8') as f:
            f.write(''.join(buf))
        sys.stdout = sys.stdout.stream
        print(artifact, flush=True)
        if not failed and not skipped:
            print('STORY183 RED-ANCHOR: base %s goes red, touch surface absent (3/3 red legs)' % RED_BASE,
                  flush=True)
            return EXIT_RED
        print('STORY183 RED-ANCHOR: RED did not reproduce (%d failed, %d skipped)' % (len(failed), len(skipped)),
              flush=True)
        return EXIT_FAIL

    results = {}
    if ARGS.skip_desktop:
        for n in ('check-00-probe-surface', 'check-01-projection-300-frames', 'check-02-floor-coverage-horizon',
                  'check-03-camera-upright-pitch-sweep', 'check-04-yaw-relative-movement', 'check-05-lit-hit-gate',
                  'check-06-pointer-lock-cycle', 'check-07-lock-denied-fallback', 'check-08-keyboard-only-win',
                  'check-09-synthetic-pad-structural', 'check-10-fps-p95-and-mobile', 'frozen-span-check',
                  'pad-01b-check09-cadence-band'):
            results[n] = ('SKIP', '--skip-desktop')
    if ARGS.skip_touch:
        for vp in VIEWPORTS:
            tag = '%dx%d' % (vp[0], vp[1])
            for n in ('touch-01-tap-start', 'touch-02-stick-move', 'touch-03-drag-look',
                      'touch-04-fire-control', 'touch-05-lit-clear', 'touch-06-no-scroll',
                      'add-01-look-additive', 'add-02-stick-additive', 'add-03-tap-window'):
                results[n + '-' + tag] = ('SKIP', '--skip-touch')
        for n in ('touch-07-pad-status', 'copy-01-keys-line', 'copy-02-touch-hint',
                  'layout-01-copy-overflow', 'autopause-touch-01-no-strand'):
            results[n] = ('SKIP', '--skip-touch')

    src = target_has_touch_surface(ARGS.target)
    if src is None:
        print('FATAL: cannot read target file', flush=True)
        sys.stdout = sys.stdout.stream
        return 1
    if not ARGS.skip_touch and ('touchstart' not in src or "'touch'" not in src):
        print('note: target has no touch surface; touch legs will FAIL loudly on missing probe fields',
              flush=True)

    httpd, thread, root, staged, url, port = serve_tree(ARGS.target, ARGS.port)
    ctx = {'errors': [], 'p95': None, 'frame_ms': None}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                if not ARGS.skip_desktop:
                    results.update(run_desktop(browser, url, desktop_vp, ctx))
                    results['frozen-span-check'] = guarded('frozen-span-check',
                                                           lambda: frozen_check(ARGS.target))
                if not ARGS.skip_touch:
                    for vp in VIEWPORTS:
                        results.update(leg_touch_viewport(browser, url, vp, ctx))
                    results.update(leg_layout(browser, url, ctx))
                    # Story 248: autopause-touch-01-no-strand (binding name).
                    results.update(leg_autopause_touch(browser, url, ctx))
                    # Merge the desktop copy-01 visibility leg (run_desktop
                    # stored it in ctx; touch leg stored the hidden-on-touch
                    # half under the same binding name).
                    desk = ctx.get('copy01_desktop')
                    if desk is not None:
                        prev = results.get('copy-01-keys-line')
                        if prev is None:
                            results['copy-01-keys-line'] = (desk[0], desk[1] + ' [desktop leg]')
                        elif prev[0] != 'SKIP':
                            results['copy-01-keys-line'] = (
                                bool(prev[0] and desk[0]),
                                prev[1] + '; ' + desk[1] + ' [desktop leg]')
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread, root, staged, port)

    failed, skipped = report(results)
    with open(artifact, 'w', encoding='utf-8') as f:
        f.write(''.join(buf))
    sys.stdout = sys.stdout.stream
    print(artifact, flush=True)
    if failed:
        print('STORY183 GREEN: FAIL (%d failed, %d skipped)' % (len(failed), len(skipped)), flush=True)
        return EXIT_FAIL
    ran = len(results) - len(skipped)
    if ran == 0:
        print('STORY183 GREEN: nothing ran, everything narrowed away', flush=True)
        return EXIT_SKIP
    print('STORY183 GREEN: PASS (%d checks, %d skipped)' % (ran, len(skipped)), flush=True)
    return EXIT_PASS


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('interrupted', flush=True)
        sys.exit(1)
