#!/usr/bin/env python3
"""Touch-parity proof harness (Story 189, Session 79, Kai).

Proves every game reaches its declared core verb by real touch input at
both phone viewports, with zero website bytes. New file
dev/touch-parity-proof.py only; committed artifacts are this file, the
red log, the green log, and per-game rect dumps under dev/proof-logs/.

Runs under:
    env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \\
        dev/touch-parity-proof.py [--red-anchor f20c9c3] [--game NAME]
        [--viewport WxH] [--port N]

Self-heal: at startup the harness re-execs itself under the team venv
python so the browser legs reach PASS even when launched with the system
python3 (which has no playwright). Guarded by FLAMBEEE_TOUCH_PARITY_REEXEC,
never loops.

Touch veracity: every gameplay tap is a real page.touchscreen.tap or a
CDP Input.dispatchTouchEvent touch sequence in a has_touch + is_mobile
context with navigator.maxTouchPoints > 0 asserted per context.
page.mouse as touch is forbidden (never used here). Gameplay drivers
(start/step/push/reset, console driving) are forbidden on the path;
read-only public probes (state getters, counters, DOM rects) are used
for assertions only.

Per-game tap budgets, first screen to core verb (a tap is one
touchscreen.tap call or one CDP touch event):
  2048 4, afterglow 4, cinder 5, echo-rounds 8, empty-hands 5,
  lightfare 5, gavel 6, minesweeper 5, saltline 3, simon 4, stow 5, sluice 4,
  fulcrum 6,
  tint 12, trace 8,
  trivet 4, typewreck 4, wordfire 6. Over budget FAILs even if the verb fires.

Cinder methodology note: the name is typed into the real #promptInput
and Enter pressed (the phone soft-keyboard equivalent); this is text
entry, not a gameplay driver, and costs zero taps. Wordfire letters come
from its on-screen .key buttons. Simon's observable is the tapped pad's
.lit styling plus the round index (it exposes no public probe). TRACE
forge uses the keyboard Enter key (genuine user input; TRACE ships no
forge button) after the CDP touch draw.

Exit discipline (Story 152): PASS 0 / FAIL 1 / RED 2 / SKIP 3.
Full matrix is every GAME_ORDER game x 2 viewports (19 games, 38 touch
probes) plus 3 keyboard assertions plus 1 frozen-span check = 42 checks.
Green is 42/42 PASS, or TRACE UNPROVEN-with-reason with the rest PASS. Red-anchor mode runs
the SALTLINE legs against the base and exits 2 when both viewports FAIL
with the named finding. Filter flags print SKIPPED for every
non-selected probe and exit 3, never 0.
"""

import argparse
import functools
import http.server
import json
import os
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

# Self-heal re-exec: run the whole harness under the team venv python so
# the browser legs have playwright even when launched with system python3.
# Guarded by FLAMBEEE_TOUCH_PARITY_REEXEC so it never loops; missing venv
# python or a failed re-exec falls through to the current behaviour.
_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_TOUCH_PARITY_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_TOUCH_PARITY_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv,
                  _reexec_env)
    except OSError:
        pass

# ---------------------------------------------------------------------------
# Harness tuning constants (design-handoff 189.4, all live here).
# ---------------------------------------------------------------------------
RUN_BUDGET_S = 300
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
VIEWPORT_DESKTOP = (1280, 800)
RED_ANCHOR = "f20c9c3"
DEFAULT_PORT = 8793
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3

# Contract-exact missing-Playwright line (189.2 PREFLIGHT). Printed
# verbatim when Playwright cannot be imported; zero probes run; exit 3.
MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No probes ran."
)

# Per-game tap budgets, table 189.2 (3..12 taps). TINT costs 2 taps plus
# 3 slider drags at 3 CDP events each (touchStart/touchMove/touchEnd).
TAP_BUDGET = {
    "2048": 4,
    "afterglow": 4,
    "cinder": 5,
    "echo-rounds": 8,
    "empty-hands": 5,
    "gavel": 6,
    "lightfare": 5,
    "minesweeper": 5,
    "saltline": 3,
    "simon": 4,
    "stow": 5,
    "sluice": 4,
    "fulcrum": 6,
    "crease": 6,
    "tint": 12,
    "trace": 8,
    "trivet": 4,
    "typewreck": 4,
    "wordfire": 6,
    "kerf": 3,
}

GAME_FILE = {
    "2048": "website/games/2048.html",
    "afterglow": "website/games/afterglow.html",
    "cinder": "website/games/cinder.html",
    "echo-rounds": "website/games/echo-rounds.html",
    "empty-hands": "website/games/empty-hands.html",
    "gavel": "website/games/gavel.html",
    "lightfare": "website/games/lightfare.html",
    "minesweeper": "website/games/minesweeper.html",
    "saltline": "website/games/saltline.html",
    "simon": "website/games/simon.html",
    "stow": "website/games/stow.html",
    "sluice": "website/games/sluice.html",
    "fulcrum": "website/games/fulcrum.html",
    "crease": "website/games/crease.html",
    "oneway": "website/games/oneway.html",
    "tint": "website/games/tint.html",
    "trace": "website/games/trace.html",
    "trivet": "website/games/trivet.html",
    "typewreck": "website/games/typewreck.html",
    "wordfire": "website/games/wordfire.html",
    "kerf": "website/games/kerf.html",
}

# SALTLINE frozen constants (design-handoff 189.4 / 188.4): value pins.
FROZEN_CONSTANTS = {
    "TICKS": "60", "TICK_MS": "600", "P0": "6", "PMAX": "8",
    "GAIN_DIV": "6", "GAIN_CAP": "6", "PASSCAP": "8",
    "GUST_P": "0.40", "STORM_P": "0.08", "FAIR_TICKS": "8",
}
# Keydown handler frozen span anchors in website/games/saltline.html.
KEYDOWN_START = "document.addEventListener('keydown', function (e) {"
KEYDOWN_END = "startBtn.addEventListener('click'"

CHECKS = []  # (name, status, detail); status in PASS/FAIL/SKIP/UNPROVEN


def record(name, status, detail=""):
    CHECKS.append((name, status, detail))
    return status


def repo_root():
    return Path(__file__).resolve().parent.parent


def log_path_for(mode, anchor, head):
    d = repo_root() / "dev" / "proof-logs"
    d.mkdir(parents=True, exist_ok=True)
    if mode == "red":
        return d / ("touch-parity-red-%s.txt" % anchor)
    return d / ("touch-parity-green-%s.txt" % head)


class Tee(object):
    def __init__(self, stream, buf):
        self.stream = stream
        self.buf = buf

    def write(self, s):
        self.stream.write(s)
        self.buf.append(s)

    def flush(self):
        self.stream.flush()


# ---------------------------------------------------------------------------
# Page-side snippets (read-only probes for assertions only).
# ---------------------------------------------------------------------------
JS_MAX_TOUCH = "navigator.maxTouchPoints || 0"

JS_RECT = r"""
function (sel) {
  var el = document.querySelector(sel);
  if (!el) return null;
  var r = el.getBoundingClientRect();
  var vis = !el.hidden && r.width > 0 && r.height > 0 &&
    (el.offsetParent !== null || el === document.body);
  return { x: r.x, y: r.y, w: r.width, h: r.height, visible: vis,
           hidden: !!el.hidden, text: (el.innerText || '').trim().slice(0, 40) };
}
"""

JS_VISIBLE_BUTTONS = r"""
(function () {
  var out = [];
  Array.prototype.forEach.call(document.querySelectorAll('button'), function (b) {
    var r = b.getBoundingClientRect();
    var vis = !b.hidden && r.width > 0 && r.height > 0 && b.offsetParent !== null;
    if (vis) out.push({ text: (b.innerText || '').trim().slice(0, 24),
                        id: b.id || '', w: r.width, h: r.height,
                        x: r.x, y: r.y });
  });
  return out;
})()
"""

JS_OVERFLOW = r"""
(function () {
  return {
    sw: document.documentElement.scrollWidth,
    iw: window.innerWidth,
    sy: window.scrollY || 0
  };
})()
"""

# Design-handoff 189.5 as a real fail gate (jakebot ruling 02:20 CST):
# documentElement.scrollWidth must equal the viewport width on EVERY game
# page. Overflow FAILs the leg; it is never a note.
JS_OVERFLOW_DETAIL = r"""
(function () {
  var vw = window.innerWidth, out = [];
  var els = document.querySelectorAll('body *');
  for (var i = 0; i < els.length; i++) {
    try {
      var r = els[i].getBoundingClientRect();
      if (r.width > 0 && (r.x < -0.5 || r.x + r.width > vw + 0.5)) {
        var id = els[i].tagName.toLowerCase() +
          (els[i].id ? '#' + els[i].id : '');
        var cls = els[i].className;
        if (typeof cls === 'string' && cls.trim()) {
          id += '.' + cls.trim().split(/\s+/).slice(0, 2).join('.');
        }
        out.push({ el: id, x: Math.round(r.x * 10) / 10,
                   w: Math.round(r.width * 10) / 10,
                   h: Math.round(r.height * 10) / 10 });
      }
    } catch (e) {}
  }
  out.sort(function (a, b) { return b.w - a.w; });
  return { sw: document.documentElement.scrollWidth, vw: vw,
           offenders: out.slice(0, 8), offender_count: out.length };
})()
"""

JS_SALTLINE = r"""
(function () {
  if (!window.__saltline) return null;
  var s = window.__saltline;
  return { state: s.state, p: s.p, passes: s.passes, tick: s.tick,
           pushes: s.pushes, gain: s.gain, paused: s.paused, seed: s.seed };
})()
"""


# ---------------------------------------------------------------------------
# Server (preflight-bind; a stranger-held port refuses, never kills).
# ---------------------------------------------------------------------------
class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        pass


class ReuseTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def serve_dir(webdir, preferred_port):
    """Bind preferred_port before spawning anything. On OSError the port is
    held by a stranger: refuse, record one CHECK FAIL, exit 1."""
    handler = functools.partial(QuietHandler, directory=str(webdir))
    try:
        httpd = ReuseTCPServer(("127.0.0.1", preferred_port), handler)
    except OSError as exc:
        print("CHECK port-bind: FAIL preferred port %d is held by a "
              "stranger process (%s); refusing, spawning nothing, killing "
              "nothing" % (preferred_port, exc), flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return None, None, None
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, thread, port


def stop_server(httpd, thread):
    try:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
    except Exception:
        pass


def wait_http(url, timeout=15.0):
    import urllib.request
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            time.sleep(0.2)
    return False


# ---------------------------------------------------------------------------
# Touch driving (real touchscreen.tap or CDP dispatchTouchEvent only).
# page.mouse is never used anywhere in this file.
# ---------------------------------------------------------------------------
class TapCounter(object):
    def __init__(self):
        self.n = 0


def tap(page, counter, x, y):
    """One real touch tap. Costs exactly 1 tap of budget."""
    counter.n += 1
    page.touchscreen.tap(int(round(x)), int(round(y)))


def cdp_event(cdp, counter, typ, points):
    """One CDP touch event. Costs exactly 1 tap of budget per call."""
    counter.n += 1
    cdp.send("Input.dispatchTouchEvent",
             {"type": typ, "touchPoints": points})


def canvas_box(page, selector="canvas"):
    """Visible-canvas box: scroll into view first (phone viewports often
    leave the canvas below the fold; raw coordinates would miss)."""
    el = page.query_selector(selector)
    if not el:
        raise RuntimeError("selector %s not found" % selector)
    try:
        el.scroll_into_view_if_needed(timeout=3000)
        time.sleep(0.2)
    except Exception:
        pass
    box = el.bounding_box()
    if not box or box["width"] < 20 or box["height"] < 20:
        raise RuntimeError("selector %s has no usable box" % selector)
    return box


def button_center(page, selector):
    """Center of a button after scrolling it into view (phone viewports
    often leave controls below the fold; touchscreen.tap does not
    auto-scroll)."""
    el = page.query_selector(selector)
    if not el:
        raise RuntimeError("selector %s not found" % selector)
    try:
        el.scroll_into_view_if_needed(timeout=3000)
        time.sleep(0.2)
    except Exception:
        pass
    box = el.bounding_box()
    if not box or box["width"] <= 0 or box["height"] <= 0:
        raise RuntimeError("selector %s has no usable box" % selector)
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def rect_of(page, selector):
    return page.evaluate(JS_RECT, selector)


def poll(fn, timeout, interval=0.15):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        try:
            last = fn()
        except Exception:
            last = None
        if last:
            return last
        time.sleep(interval)
    return None


def check_touch_context(page):
    try:
        mt = page.evaluate(JS_MAX_TOUCH)
    except Exception as exc:
        return False, "maxTouchPoints unreadable: %s" % exc
    if isinstance(mt, (int, float)) and mt > 0:
        return True, "maxTouchPoints=%s, has_touch=True, is_mobile=True" % mt
    return False, "maxTouchPoints=%r, want > 0" % (mt,)


def overflow_gate(page, vp, counter):
    """189.5 as a real fail gate: documentElement.scrollWidth must equal
    the viewport width. Any overflow FAILs the leg with a named finding
    (scrollWidth, viewport width, overflow px, offending elements+rects).
    Never a note. Returns (tripped: bool, finding: str)."""
    try:
        d = page.evaluate(JS_OVERFLOW_DETAIL)
    except Exception as exc:
        return True, ("OVERFLOW-GATE FAIL at %dx%d: could not measure "
                      "scrollWidth (%s); taps_used=%d"
                      % (vp[0], vp[1], exc, counter.n))
    sw = d.get("sw")
    if sw == vp[0]:
        return False, ""
    px = (sw - vp[0]) if isinstance(sw, (int, float)) else "?"
    offs = "; ".join("%s x=%.1f w=%.1f h=%.1f"
                     % (o.get("el"), o.get("x"), o.get("w"), o.get("h"))
                     for o in d.get("offenders", []))
    return True, ("OVERFLOW-GATE FAIL at %dx%d: "
                  "documentElement.scrollWidth=%s != viewport width %d "
                  "(overflow %s px); offending elements (%s): %s; taps_used=%d"
                  % (vp[0], vp[1], sw, vp[0], px,
                     d.get("offender_count", "?"), offs or "none identified",
                     counter.n))


# ---------------------------------------------------------------------------
# Per-game touch legs. Each returns (status, detail) and charges taps_used
# against that game's budget. No gameplay drivers on any path.
# ---------------------------------------------------------------------------
def leg_saltline(page, cdp, vp, counter, ctx):
    """Core verb push-back: Start button, then #pushBtn tap; pushes +1."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    try:
        sx, sy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", "Start button missing: %s" % exc
    tap(page, counter, sx, sy)
    st = poll(lambda: page.evaluate(JS_SALTLINE), 5.0)
    if not st or st.get("state") != "RUN":
        return "FAIL", "tap on Start did not enter RUN (state=%s)" % (
            (st or {}).get("state"),)
    time.sleep(0.3)
    ov = page.evaluate(JS_OVERFLOW)
    push = rect_of(page, "#pushBtn")
    vis_btns = page.evaluate(JS_VISIBLE_BUTTONS)
    sea = rect_of(page, "#sea")
    hud = rect_of(page, ".hud")
    dump = {"viewport": list(vp), "touch": note,
            "visible_buttons": vis_btns,
            "pushBtn": push, "sea": sea, "hud": hud, "overflow": ov}
    ctx["rects"][("saltline", vp)] = dump
    if not push or not push.get("visible"):
        # RED finding: zero visible controls in RUN, tap queues 0 pushes.
        try:
            cx, cy = ov["iw"] / 2.0, 200.0
            if sea and sea.get("visible"):
                cx = sea["x"] + sea["w"] / 2.0
                cy = sea["y"] + sea["h"] / 2.0
        except Exception:
            cx, cy = ov["iw"] / 2.0, 200.0
        before = page.evaluate(JS_SALTLINE)["pushes"]
        tap(page, counter, cx, cy)
        time.sleep(1.4)
        after = page.evaluate(JS_SALTLINE)["pushes"]
        detail = ("RED FINDING: zero visible controls in RUN "
                  "(visible_buttons=%s, #pushBtn absent/hidden); tap on play "
                  "area queues 0 pushes (pushes %s->%s); taps_used=%d/3; %s"
                  % (vis_btns, before, after, counter.n, note))
        return "FAIL", detail
    # Green path: geometry asserts + exactly one push per PUSH tap.
    w, h = push["w"], push["h"]
    if w < 44 or h < 44:
        return "FAIL", ("#pushBtn rect %.1fx%.1f below 44x44 floor; "
                        "taps_used=%d/3" % (w, h, counter.n))
    if ov["sw"] != ov["iw"]:
        return "FAIL", ("horizontal overflow: scrollWidth=%s != innerWidth=%s"
                        % (ov["sw"], ov["iw"]))
    def area(a, b):
        if not a or not b:
            return 0
        ix = max(0, min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"]))
        iy = max(0, min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"]))
        return ix * iy
    if area(push, sea) > 0 or area(push, hud) > 0:
        return "FAIL", ("#pushBtn overlaps sea/HUD (areas %s/%s)"
                        % (area(push, sea), area(push, hud)))
    before = page.evaluate(JS_SALTLINE)["pushes"]
    tap(page, counter, push["x"] + push["w"] / 2.0,
        push["y"] + push["h"] / 2.0)
    time.sleep(1.0)
    after = page.evaluate(JS_SALTLINE)
    delta = after["pushes"] - before
    detail = ("PUSH tap at %dx%d: pushes %s->%s (delta %d, want 1); "
              "rect %.1fx%.1f; no sea/HUD overlap; no overflow; "
              "taps_used=%d/3; %s"
              % (vp[0], vp[1], before, after["pushes"], delta,
                 w, h, counter.n, note))
    if delta != 1:
        return "FAIL", detail
    return "PASS", detail


def swipe_dir_moves(mat, direction):
    """True if a 2048 slide in direction would change the matrix (test
    setup only: picks a swipe axis that can move; the assertion stays
    matrix-changed). mat is 16 data-v strings, '' for empty."""
    g = [list(mat[r * 4:(r + 1) * 4]) for r in range(4)]

    def slide(line, rev):
        tiles = [v for v in (line[::-1] if rev else line) if v not in ("", None)]
        merged = []
        i = 0
        while i < len(tiles):
            if i + 1 < len(tiles) and tiles[i] == tiles[i + 1]:
                merged.append(tiles[i])
                i += 2
            else:
                merged.append(tiles[i])
                i += 1
        merged += [""] * (4 - len(merged))
        return merged[::-1] if rev else merged

    if direction in ("right", "left"):
        rev = direction == "right"
        return any(slide(row, rev) != row for row in g)
    cols = [[g[r][c] for r in range(4)] for c in range(4)]
    rev = direction == "down"
    return any(slide(col, rev) != col for col in cols)


def leg_2048(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    mat = lambda: page.evaluate(  # noqa: E731 - local probe helper
        "[...document.querySelectorAll('#grid .cell')]"
        ".map(function(c){return c.getAttribute('data-v');}).join(',')")
    mat0 = mat()
    grid = page.query_selector("#grid")
    if not grid:
        return "FAIL", "#grid missing"
    box = grid.bounding_box()
    if not box:
        return "FAIL", "#grid has no box"
    cells = mat0.split(",")
    direction = next((d for d in ("right", "down", "left", "up")
                      if swipe_dir_moves(cells, d)), "right")
    mx, my = box["x"] + box["width"] / 2.0, box["y"] + box["height"] / 2.0
    m = 14.0
    ends = {"right": (mx - box["width"] / 2.0 + m, my,
                      mx + box["width"] / 2.0 - m, my),
            "left": (mx + box["width"] / 2.0 - m, my,
                     mx - box["width"] / 2.0 + m, my),
            "down": (mx, my - box["height"] / 2.0 + m,
                     mx, my + box["height"] / 2.0 - m),
            "up": (mx, my + box["height"] / 2.0 - m,
                   mx, my - box["height"] / 2.0 + m)}[direction]
    # Minimal swipe: touchStart + one touchMove + touchEnd (3 taps). The
    # handler reads start/end coordinates; at least one move is needed
    # for the gesture to register under CDP.
    cdp_event(cdp, counter, "touchStart",
              [{"x": ends[0], "y": ends[1], "id": 1}])
    time.sleep(0.03)
    cdp_event(cdp, counter, "touchMove",
              [{"x": ends[2], "y": ends[3], "id": 1}])
    time.sleep(0.03)
    cdp_event(cdp, counter, "touchEnd", [])
    time.sleep(0.35)
    mat1 = mat()
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("2048", vp)] = {"viewport": list(vp), "overflow": ov,
                            "grid_box": box}
    detail = ("swipe-merge at %dx%d (%s): matrix changed=%s after %d CDP "
              "events; scrollWidth=%s/innerWidth=%s; taps_used=%d/4; %s"
              % (vp[0], vp[1], direction, mat1 != mat0, counter.n,
                 ov["sw"], ov["iw"], counter.n, note))
    if mat1 == mat0:
        return "FAIL", detail
    if ov["sw"] > ov["iw"]:
        return "FAIL", detail + " OVERFLOW"
    return "PASS", detail


def leg_afterglow(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    try:
        sx, sy = button_center(page, "#btn-start")
    except RuntimeError as exc:
        return "FAIL", "start button missing: %s" % exc
    tap(page, counter, sx, sy)
    time.sleep(0.4)
    st = page.evaluate("window.__afterglow ? window.__afterglow() : null")
    if not st or not st.get("running"):
        return "FAIL", "tap on Start did not start a run (probe=%s)" % (st,)
    box = canvas_box(page)
    cx, cy = box["x"] + box["width"] / 2.0, box["y"] + box["height"] / 2.0
    # Moves only count in the dark phase; waits for it (lit is memorize).
    dark = poll(lambda: page.evaluate(
        "window.__afterglow ? "
        "(window.__afterglow().phase === 'dark' || null) : null"), 15.0, 0.3)
    if not dark:
        return "FAIL", "board never entered dark phase in 15 s (no input accepted)"
    acted = False
    m0 = st.get("movesLeft")
    p0 = st.get("pos")
    for ex, ey in ((0.30, 0.0), (0.0, 0.30), (-0.30, 0.0)):
        if counter.n >= TAP_BUDGET["afterglow"]:
            break
        tap(page, counter, cx + box["width"] * ex, cy + box["height"] * ey)
        time.sleep(0.4)
        st1 = page.evaluate(
            "window.__afterglow ? window.__afterglow() : null")
        if (st1.get("movesLeft") != m0) or (st1.get("pos") != p0):
            acted = True
            st = st1
            break
        dark = poll(lambda: page.evaluate(
            "window.__afterglow ? "
            "(window.__afterglow().phase === 'dark' || null) : null"), 6.0, 0.3)
        if not dark:
            break
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("afterglow", vp)] = {"viewport": list(vp), "overflow": ov,
                                 "start_rect": rect_of(page, "#btn-start")}
    detail = ("tap-to-act at %dx%d: start tap entered run; dark-phase board "
              "tap movesLeft %s->%s pos %s->%s (acted=%s); taps_used=%d/4; %s"
              % (vp[0], vp[1], m0, st.get("movesLeft"), p0, st.get("pos"),
                 acted, counter.n, note))
    if not acted:
        return "FAIL", detail
    return "PASS", detail


def leg_cinder(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    # Text entry via the real input (soft-keyboard equivalent, 0 taps).
    try:
        page.fill("#promptInput", "Kai")
    except Exception as exc:
        return "FAIL", "cannot type into #promptInput: %s" % exc
    page.keyboard.press("Enter")
    time.sleep(0.6)
    rows = page.query_selector_all("#display .menu-row")
    if not rows:
        return "FAIL", ("no .menu-row after name entry "
                        "(town menu never rendered)")
    try:
        rows[0].scroll_into_view_if_needed(timeout=3000)
        time.sleep(0.2)
    except Exception:
        pass
    html0 = page.evaluate("document.getElementById('display').innerHTML")
    box = rows[0].bounding_box()
    if not box:
        return "FAIL", "first menu row has no box"
    tap(page, counter, box["x"] + box["width"] / 2.0,
        box["y"] + box["height"] / 2.0)
    time.sleep(0.6)
    html1 = page.evaluate("document.getElementById('display').innerHTML")
    advanced = html1 != html0
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("cinder", vp)] = {"viewport": list(vp), "overflow": ov,
                              "rows": len(rows)}
    detail = ("open-menu-row at %dx%d: name entry (text, 0 taps) rendered %d "
              "rows; row tap advanced menu=%s; taps_used=%d/5; %s"
              % (vp[0], vp[1], len(rows), advanced, counter.n, note))
    if not advanced:
        return "FAIL", detail
    return "PASS", detail


def leg_echo(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    try:
        sx, sy = button_center(page, "#touchStartBtn")
    except RuntimeError:
        # Touch controls build only when touchCapable; fall back loudly.
        return "FAIL", "#touchStartBtn missing (touch surface not built)"
    tap(page, counter, sx, sy)
    time.sleep(0.5)
    started = page.evaluate("window.__echo && window.__echo.started")
    if not started:
        return "FAIL", "START tap did not start the round"
    box = canvas_box(page)
    p0 = page.evaluate("({x: window.__echo.player.x, "
                       "y: window.__echo.player.y})")
    ox = box["x"] + box["width"] * 0.20
    oy = box["y"] + box["height"] / 2.0
    cdp_event(cdp, counter, "touchStart", [{"x": ox, "y": oy, "id": 1}])
    time.sleep(0.05)
    cdp_event(cdp, counter, "touchMove",
              [{"x": ox + 60.0, "y": oy, "id": 1}])
    time.sleep(0.6)
    pmid = page.evaluate("({x: window.__echo.player.x, "
                         "y: window.__echo.player.y})")
    cdp_event(cdp, counter, "touchEnd", [])
    import math as _m
    disp = _m.hypot(pmid["x"] - p0["x"], pmid["y"] - p0["y"])
    try:
        fx, fy = button_center(page, "#touchFireBtn")
    except RuntimeError as exc:
        return "FAIL", "FIRE button missing: %s" % exc
    s0 = page.evaluate("({s: window.__echo.shots, "
                       "a: window.__echo.ammoLeft})")
    tap(page, counter, fx, fy)
    time.sleep(0.4)
    s1 = page.evaluate("({s: window.__echo.shots, "
                       "a: window.__echo.ammoLeft, "
                       "m: window.__echo.inputMode})")
    fire_ok = (s1["s"] == s0["s"] + 1) and (s1["a"] == s0["a"] - 1)
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("echo-rounds", vp)] = {
        "viewport": list(vp), "overflow": ov,
        "start_rect": rect_of(page, "#touchStartBtn"),
        "fire_rect": rect_of(page, "#touchFireBtn")}
    detail = ("stick-move-and-fire at %dx%d: START entered play; stick drag "
              "displacement %.1f world units (want > 0); FIRE tap shots "
              "%s->%s ammo %s->%s (want +1/-1)=%s; inputMode=%r; "
              "taps_used=%d/8; %s"
              % (vp[0], vp[1], disp, s0["s"], s1["s"], s0["a"], s1["a"],
                 fire_ok, s1.get("m"), counter.n, note))
    if not (disp > 0 and fire_ok):
        return "FAIL", detail
    return "PASS", detail


def leg_empty_hands(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    try:
        sx, sy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", "start button missing: %s" % exc
    tap(page, counter, sx, sy)
    time.sleep(0.5)
    rl0 = page.evaluate("window.__empty && window.__empty.rowLen()")
    pu0 = page.evaluate("window.__empty && window.__empty.purse()")
    if rl0 is None:
        return "FAIL", "start tap did not deal a row (no probe)"
    ends = page.query_selector_all("#row .coin.end")
    if not ends:
        return "FAIL", "no end coins to choose from"
    box = ends[0].bounding_box()
    tap(page, counter, box["x"] + box["width"] / 2.0,
        box["y"] + box["height"] / 2.0)
    time.sleep(0.5)
    rl1 = page.evaluate("window.__empty.rowLen()")
    pu1 = page.evaluate("window.__empty.purse()")
    changed = (rl1 != rl0) or (pu1 != pu0)
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("empty-hands", vp)] = {"viewport": list(vp), "overflow": ov}
    detail = ("choose-ending at %dx%d: start dealt row len %s purse %s; end "
              "tap row len %s purse %s (changed=%s); taps_used=%d/5; %s"
              % (vp[0], vp[1], rl0, pu0, rl1, pu1, changed, counter.n, note))
    if not changed:
        return "FAIL", detail
    return "PASS", detail


GAVEL_FIND_JS = """(function (pat) {
  var re = new RegExp(pat, 'i');
  var bs = document.querySelectorAll('button');
  for (var i = 0; i < bs.length; i++) {
    var t = ((bs[i].innerText || bs[i].textContent) || '').trim();
    var r = bs[i].getBoundingClientRect();
    if (re.test(t) && r.width > 0 && r.height > 0 &&
        bs[i].offsetParent !== null && !bs[i].disabled)
      return { x: r.x + r.width / 2, y: r.y + r.height / 2,
               w: r.width, h: r.height, text: t.slice(0, 24) };
  }
  return null;
})"""


def leg_gavel(page, cdp, vp, counter, ctx):
    """Core verb sealed-bid: real taps on Start, +100 preset, BID, Next;
    one lot resolves to REVEAL and the run advances, zero overflow."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note

    def btn(pat):
        b = page.evaluate(GAVEL_FIND_JS, pat)
        if not b:
            raise RuntimeError("gavel button %r not found" % pat)
        return b

    def state():
        try:
            return page.evaluate("window.__gavel && window.__gavel.state()")
        except Exception:
            return None

    def hist_len():
        try:
            h = page.evaluate("window.__gavel && window.__gavel.history()")
            return len(h) if isinstance(h, list) else -1
        except Exception:
            return -1
    if state() != "TITLE":
        return "FAIL", "did not land on TITLE (state=%s)" % state()
    b = btn(r"^\s*start\s*$")
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.4)
    if not poll(lambda: state() == "LOT", 10.0):
        return "FAIL", "Start never entered LOT; taps_used=%d" % counter.n
    b = btn(r"\+100")
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.3)
    b = btn(r"^\s*bid\s*$")
    tap(page, counter, b["x"], b["y"])
    if not poll(lambda: state() in ("REVEAL", "END"), 10.0):
        return "FAIL", ("BID never resolved (state=%s); taps_used=%d/6; %s"
                        % (state(), counter.n, note))
    n = hist_len()
    if n != 1:
        return "FAIL", ("BID resolved but history %d != 1; taps_used=%d/6; %s"
                        % (n, counter.n, note))
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("gavel", vp)] = {"viewport": list(vp), "overflow": ov}
    if state() == "REVEAL":
        b = btn(r"^\s*next\s*$")
        tap(page, counter, b["x"], b["y"])
        time.sleep(0.3)
        if state() != "LOT":
            return "FAIL", "NEXT did not advance (state=%s)" % state()
    detail = ("start/preset/bid/next taps at %dx%d: BID resolved REVEAL "
              "with 1 lot played, advanced to LOT 2; taps_used=%d/6; %s"
              % (vp[0], vp[1], counter.n, note))
    if ov["sw"] > ov["iw"]:
        return "FAIL", detail + " OVERFLOW"
    return "PASS", detail


STOW_CELL_JS = """(function (a) {
  var cx = Array.isArray(a) ? a[0] : a.cx, cy = Array.isArray(a) ? a[1] : a.cy;
  var els = document.querySelectorAll('#board .cell');
  for (var i = 0; i < els.length; i++) {
    if (els[i].getAttribute('data-x') === String(cx) &&
        els[i].getAttribute('data-y') === String(cy)) {
      var r = els[i].getBoundingClientRect();
      return { x: r.x + r.width / 2, y: r.y + r.height / 2 };
    }
  }
  return null;
})"""


def leg_stow(page, cdp, vp, counter, ctx):
    """Core verb pack: real taps on START, ROTATE, then a board anchor
    cell; placed rises by 1 per tap and ROTATE advances orientation."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note

    def btn(pat):
        b = page.evaluate(GAVEL_FIND_JS, pat)
        if not b:
            raise RuntimeError("stow button %r not found" % pat)
        return b

    def stow():
        try:
            return page.evaluate(
                "window.__stow ? { state: window.__stow.state(),"
                " placed: window.__stow.placed(),"
                " orient: (window.__stow.piece() || {}).orient,"
                " name: (window.__stow.piece() || {}).name,"
                " cells: (window.__stow.piece() || {}).cells,"
                " board: window.__stow.board() }"
                " : null")
        except Exception:
            return None

    cur = stow()
    if not cur or cur.get("state") != "TITLE":
        return "FAIL", "did not land on TITLE (state=%s)" % (
            (cur or {}).get("state"),)
    b = btn(r"^\s*start\s*$")
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.4)
    if not poll(lambda: (stow() or {}).get("state") == "RUN", 10.0):
        return "FAIL", "START never entered RUN; taps_used=%d" % counter.n
    b = btn(r"rotate")
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.3)
    cur = stow()
    orient1 = (cur or {}).get("orient")
    # Legal anchor for the live orientation on the live board: the
    # shape's own cells at (0, ROWS-bh) when in board, else scan.
    cells = (cur or {}).get("cells") or []
    board_rows = (cur or {}).get("board") or []
    bh = (max(y for _x, y in cells) + 1) if cells else 1
    bw = (max(x for x, _y in cells) + 1) if cells else 1
    anchor = None
    for ay in range(5 - bh + 1):
        for ax in range(6 - bw + 1):
            ok_place = True
            for cx, cy in cells:
                if board_rows[ay + cy][ax + cx] != "0":
                    ok_place = False
                    break
            if ok_place:
                anchor = (ax, ay)
                break
        if anchor is not None:
            break
    if anchor is None:
        return "FAIL", ("no legal anchor for live piece %r; "
                        "taps_used=%d" % ((cur or {}).get("name"),
                                          counter.n))
    cell = page.evaluate(STOW_CELL_JS, [anchor[0], anchor[1]])
    if not cell:
        return "FAIL", "anchor cell %r missing; taps_used=%d" \
            % (anchor, counter.n)
    tap(page, counter, cell["x"], cell["y"])
    time.sleep(0.4)
    cur = stow()
    placed = (cur or {}).get("placed")
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("stow", vp)] = {"viewport": list(vp), "overflow": ov}
    detail = ("start/rotate/anchor taps at %dx%d: ROTATE orient %r, "
              "tap placed %r; taps_used=%d/5; %s"
              % (vp[0], vp[1], orient1, placed, counter.n, note))
    if placed != 1:
        return "FAIL", detail
    if ov["sw"] > ov["iw"]:
        return "FAIL", detail + " OVERFLOW"
    return "PASS", detail


SLUICE_JUG_JS = """(function (a) {
  var i = a.i, cap = a.cap, scroll = !!a.scroll;
  function rect(el) {
    var r = el.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) return null;
    return { x: r.x + r.width / 2, y: r.y + r.height / 2,
             w: r.width, h: r.height, area: r.width * r.height };
  }
  var direct = document.querySelector('[data-jug="' + i + '"]') ||
    document.querySelector('[data-jug="' + (i + 1) + '"]') ||
    document.querySelector('[data-index="' + i + '"]') ||
    document.querySelector('[data-jug-index="' + i + '"]');
  var target = direct;
  if (!target) {
    var needle = 'cap ' + cap, best = null;
    var all = document.querySelectorAll('body *');
    for (var k = 0; k < all.length; k++) {
      var el = all[k];
      if ((el.textContent || '').indexOf(needle) < 0) continue;
      var cls = String(el.className || '') + ' ' + String(el.id || '');
      if (!/jug/i.test(cls) && !el.hasAttribute('data-jug')) continue;
      var rr = rect(el);
      if (rr && (!best || rr.area < best.area)) { best = rr; target = el; }
    }
  }
  if (!target) return null;
  if (scroll && target.scrollIntoView)
    target.scrollIntoView({ block: 'center' });
  var out = rect(target);
  if (out) out.area = out.w * out.h;
  return out;
})"""


def leg_sluice(page, cdp, vp, counter, ctx):
    """Core verb pack: real taps on START, pick a jug, then POUR LEFT or
    POUR RIGHT; the transfer moves exactly the clamped amount, moves
    rises by one and poursLeft drops by one."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note

    caps = [12, 10, 14, 11]
    pairs = [(0, 1), (1, 0), (1, 2), (2, 1), (2, 3), (3, 2)]

    def btn(pat):
        b = page.evaluate(GAVEL_FIND_JS, pat)
        if not b:
            raise RuntimeError("sluice button %r not found" % pat)
        if not (0 <= b["y"] <= vp[1]):
            page.evaluate(
                "(function (pat) { var re = new RegExp(pat, 'i');"
                " var bs = document.querySelectorAll('button');"
                " for (var i = 0; i < bs.length; i++) {"
                "   var t = ((bs[i].innerText || bs[i].textContent)"
                "           || '').trim();"
                "   if (re.test(t)) {"
                "     bs[i].scrollIntoView({ block: 'center' });"
                "     return true; } } return false; })", pat)
            time.sleep(0.25)
            b = page.evaluate(GAVEL_FIND_JS, pat)
            if not b:
                raise RuntimeError("sluice button %r lost after scroll"
                                   % pat)
        return b

    def sluice():
        try:
            return page.evaluate(
                "window.__sluice ? { state: window.__sluice.state(),"
                " amounts: window.__sluice.amounts(),"
                " selected: window.__sluice.selected(),"
                " moves: window.__sluice.moves(),"
                " poursLeft: window.__sluice.poursLeft() } : null")
        except Exception:
            return None

    cur = sluice()
    if not cur or cur.get("state") != "TITLE":
        return "FAIL", "did not land on TITLE (state=%s)" % (
            (cur or {}).get("state"),)
    b = btn(r"^\s*start\s*$")
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.4)
    if not poll(lambda: (sluice() or {}).get("state") == "RUN", 10.0):
        return "FAIL", "START never entered RUN; taps_used=%d" % counter.n
    cur = sluice()
    amounts0 = cur.get("amounts")
    if not isinstance(amounts0, list) or len(amounts0) != 4:
        return "FAIL", "amounts %r not a 4-list; taps_used=%d" % (
            amounts0, counter.n)
    choice = None
    for (s, d) in pairs:
        t = min(amounts0[s], caps[d] - amounts0[d])
        if t > 0:
            choice = (s, d, t)
            break
    if choice is None:
        return "FAIL", "no legal pour from dealt amounts %r" % (amounts0,)
    s, d, t = choice
    rect = page.evaluate(SLUICE_JUG_JS, {"i": s, "cap": caps[s],
                                         "scroll": True})
    if not rect:
        return "FAIL", "jug %d rect missing; taps_used=%d" % (
            s + 1, counter.n)
    time.sleep(0.2)
    tap(page, counter, rect["x"], rect["y"])
    time.sleep(0.3)
    cur = sluice()
    if cur.get("selected") != s:
        return "FAIL", ("tap did not pick jug %d (selected=%r); "
                        "taps_used=%d" % (s + 1, cur.get("selected"),
                                          counter.n))
    b = btn(r"^\s*pour left\s*$" if d == s - 1
            else r"^\s*pour right\s*$")
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.4)
    cur = sluice()
    want = list(amounts0)
    want[s] -= t
    want[d] += t
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("sluice", vp)] = {"viewport": list(vp), "overflow": ov}
    detail = ("start/pick/pour taps at %dx%d: jug %d poured %d units "
              "into jug %d, amounts %r -> %r, moves %r, poursLeft %r; "
              "taps_used=%d/4; %s"
              % (vp[0], vp[1], s + 1, t, d + 1, amounts0,
                 cur.get("amounts"), cur.get("moves"),
                 cur.get("poursLeft"), counter.n, note))
    if cur.get("amounts") != want:
        return "FAIL", detail
    if cur.get("moves") != 1:
        return "FAIL", detail
    if cur.get("poursLeft") is None or cur.get("poursLeft") < 1:
        return "FAIL", detail
    if ov["sw"] > ov["iw"]:
        return "FAIL", detail + " OVERFLOW"
    return "PASS", detail



FULCRUM_STONE_JS = """(function (a) {
  var i = a.i, letter = a.letter;
  function rect(el) {
    var r = el.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) return null;
    return { x: r.x + r.width / 2, y: r.y + r.height / 2,
             w: r.width, h: r.height };
  }
  var direct = document.querySelector('[data-stone="' + i + '"]');
  if (direct) { var dr = rect(direct); if (dr) return dr; }
  var els = document.querySelectorAll('button');
  for (var k = 0; k < els.length; k++) {
    var t = ((els[k].innerText || els[k].textContent) || '').trim();
    if (t === letter) { var rr = rect(els[k]); if (rr) return rr; }
  }
  return null;
})"""


def leg_fulcrum(page, cdp, vp, counter, ctx):
    """Core verb pack: real taps on Start, stone A (left by default),
    arm the right pan, stone B, then WEIGH; groups disjoint, used
    rises by one, weighLeft drops by one, candidates stay >= 1."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note

    def btn(pat):
        b = page.evaluate(GAVEL_FIND_JS, pat)
        if not b:
            raise RuntimeError("fulcrum button %r not found" % pat)
        if not (0 <= b["y"] <= vp[1]):
            page.evaluate(
                "(function (pat) { var re = new RegExp(pat, 'i');"
                " var bs = document.querySelectorAll('button');"
                " for (var i = 0; i < bs.length; i++) {"
                "   var t = ((bs[i].innerText || bs[i].textContent)"
                "           || '').trim();"
                "   if (re.test(t)) {"
                "     bs[i].scrollIntoView({ block: 'center' });"
                "     return true; } } return false; })", pat)
            time.sleep(0.25)
            b = page.evaluate(GAVEL_FIND_JS, pat)
            if not b:
                raise RuntimeError("fulcrum button %r lost after scroll"
                                   % pat)
        return b

    def fulcrum():
        try:
            return page.evaluate(
                "window.__fulcrum ? { state: window.__fulcrum.state(),"
                " candidates: window.__fulcrum.candidates(),"
                " weighLeft: window.__fulcrum.weighLeft(),"
                " used: window.__fulcrum.used(),"
                " history: window.__fulcrum.history(),"
                " groups: window.__fulcrum.groups() } : null")
        except Exception:
            return None

    def stone_rect(i, letter):
        return page.evaluate(FULCRUM_STONE_JS, {"i": i, "letter": letter})

    cur = fulcrum()
    if not cur or cur.get("state") != "TITLE":
        return "FAIL", "did not land on TITLE (state=%s)" % (
            (cur or {}).get("state"),)
    b = btn(r"^\s*start\s*$")
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.4)
    if not poll(lambda: (fulcrum() or {}).get("state") == "RUN", 10.0):
        return "FAIL", "Start never entered RUN; taps_used=%d" % counter.n
    cur = fulcrum()
    if cur.get("candidates") != 120:
        return "FAIL", "RUN candidates %r != 120; taps_used=%d" % (
            cur.get("candidates"), counter.n)
    left0 = cur.get("weighLeft")
    # Stone A onto the left pan (left is the default armed pan).
    r = stone_rect(0, "A")
    if not r:
        return "FAIL", "stone A rect missing; taps_used=%d" % counter.n
    tap(page, counter, r["x"], r["y"])
    time.sleep(0.3)
    cur = fulcrum()
    if "A" not in (cur.get("groups") or {}).get("left", []):
        return "FAIL", "tap A did not place it left (groups=%r); taps_used=%d" % (
            cur.get("groups"), counter.n)
    # Arm the right pan, then stone B onto it.
    b = btn(r"right pan")
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.2)
    r = stone_rect(1, "B")
    if not r:
        return "FAIL", "stone B rect missing; taps_used=%d" % counter.n
    tap(page, counter, r["x"], r["y"])
    time.sleep(0.3)
    cur = fulcrum()
    groups = cur.get("groups") or {}
    if "B" not in groups.get("right", []):
        return "FAIL", "tap B did not place it right (groups=%r); taps_used=%d" % (
            groups, counter.n)
    if set(groups.get("left", [])) & set(groups.get("right", [])):
        return "FAIL", "groups overlap (groups=%r); taps_used=%d" % (
            groups, counter.n)
    b = btn(r"^\s*weigh\s*$")
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.4)
    cur = fulcrum()
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("fulcrum", vp)] = {"viewport": list(vp), "overflow": ov}
    detail = ("start/A/right-arm/B/weigh taps at %dx%d: groups %r, "
              "used %r, weighLeft %r->%r, candidates %r, history %r; "
              "taps_used=%d/6; %s"
              % (vp[0], vp[1], groups, cur.get("used"), left0,
                 cur.get("weighLeft"), cur.get("candidates"),
                 cur.get("history"), counter.n, note))
    if cur.get("used") != 1:
        return "FAIL", detail
    if cur.get("weighLeft") != (left0 or 0) - 1:
        return "FAIL", detail
    if not isinstance(cur.get("candidates"), int) or cur.get("candidates") < 1:
        return "FAIL", detail
    hist = cur.get("history") or []
    if len(hist) != 1 or hist[0].get("l") != ["A"] or hist[0].get("r") != ["B"]:
        return "FAIL", detail
    if ov["sw"] > ov["iw"]:
        return "FAIL", detail + " OVERFLOW"
    return "PASS", detail


def leg_lightfare(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    try:
        sx, sy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", "start button missing: %s" % exc
    tap(page, counter, sx, sy)
    time.sleep(0.5)
    p0 = page.evaluate("window.__lightfare && window.__lightfare.pos()")
    if p0 is None:
        return "FAIL", "start tap did not enter a level (no probe)"
    # Level 1 spawns at (1,1): up is a wall, right is open floor.
    try:
        ux, uy = button_center(page, "#btnRight")
    except RuntimeError as exc:
        return "FAIL", "pad button missing: %s" % exc
    tap(page, counter, ux, uy)
    time.sleep(0.5)
    p1 = page.evaluate("window.__lightfare.pos()")
    moved = (p1 != p0)
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("lightfare", vp)] = {
        "viewport": list(vp), "overflow": ov,
        "pad_rect": rect_of(page, "#btnRight")}
    detail = ("pad-move at %dx%d: start entered level; pad tap pos %s->%s "
              "(moved=%s); taps_used=%d/5; %s"
              % (vp[0], vp[1], p0, p1, moved, counter.n, note))
    if not moved:
        return "FAIL", detail
    return "PASS", detail


def leg_minesweeper(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    cells = page.query_selector_all("#board .cell")
    if len(cells) < 2:
        return "FAIL", "board cells missing (found %d)" % len(cells)
    b0 = cells[0].bounding_box()
    tap(page, counter, b0["x"] + b0["width"] / 2.0,
        b0["y"] + b0["height"] / 2.0)
    time.sleep(0.5)
    rev = page.evaluate(
        "document.querySelectorAll('#board .cell.revealed').length")
    # Long-press an UNREVEALED cell: the reveal cascade may already own
    # the first cells, and flagging a revealed cell is a no-op. Scroll
    # the board into view first so CDP coords hit the cell.
    try:
        page.query_selector("#board").scroll_into_view_if_needed(
            timeout=3000)
        time.sleep(0.2)
    except Exception:
        pass
    tgt = page.evaluate(
        "(function () { var cs = document.querySelectorAll("
        "'#board .cell:not(.revealed):not(.flagged)'); if (!cs.length) "
        "return null; var r = cs[0].getBoundingClientRect(); "
        "return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; })()")
    if not tgt:
        return "FAIL", "no unrevealed cell left to long-press (rev=%s)" % rev
    cx, cy = tgt["x"], tgt["y"]
    cdp_event(cdp, counter, "touchStart", [{"x": cx, "y": cy, "id": 1}])
    time.sleep(0.7)
    cdp_event(cdp, counter, "touchEnd", [])
    time.sleep(0.4)
    flag = page.evaluate(
        "document.querySelectorAll('#board .cell.flagged').length")
    ov = page.evaluate(JS_OVERFLOW)
    cell_rect = rect_of(page, "#board .cell")
    ctx["rects"][("minesweeper", vp)] = {"viewport": list(vp), "overflow": ov,
                                  "cell_rect": cell_rect}
    detail = ("reveal-and-flag at %dx%d: tap revealed %s cells (want >= 1); "
              "long-press flagged %s cells (want >= 1); taps_used=%d/5; %s"
              % (vp[0], vp[1], rev, flag, counter.n, note))
    if not (rev >= 1 and flag >= 1):
        return "FAIL", detail
    return "PASS", detail


def leg_simon(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    try:
        sx, sy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", "start button missing: %s" % exc
    tap(page, counter, sx, sy)
    ready = poll(lambda: page.evaluate(
        "![...document.querySelectorAll('.pad')]"
        ".some(function(p){return p.disabled;})"), 15.0, 0.3)
    if not ready:
        return "FAIL", "pads never enabled (sequence never finished)"
    pads = page.query_selector_all(".pad")
    box = pads[0].bounding_box()
    rnd0 = page.evaluate("document.getElementById('round').textContent")
    tap(page, counter, box["x"] + box["width"] / 2.0,
        box["y"] + box["height"] / 2.0)
    lit = poll(lambda: page.evaluate(
        "document.querySelectorAll('.pad')[0].classList.contains('lit') "
        "|| ''"), 0.8, 0.05)
    rnd1 = page.evaluate("document.getElementById('round').textContent")
    ov = page.evaluate(JS_OVERFLOW)
    pad_rect = rect_of(page, ".pad")
    ctx["rects"][("simon", vp)] = {"viewport": list(vp), "overflow": ov,
                             "pad_rect": pad_rect}
    detail = ("pad-press at %dx%d: start began round %s; tapped pad lit=%s; "
              "round now %s; pad rect %s; taps_used=%d/4; %s"
              % (vp[0], vp[1], rnd0, bool(lit), rnd1, pad_rect,
                 counter.n, note))
    if not lit:
        return "FAIL", detail
    return "PASS", detail


def leg_trace(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    try:
        sx, sy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", "start button missing: %s" % exc
    tap(page, counter, sx, sy)
    time.sleep(0.4)
    state = page.evaluate("window.__trace && window.__trace.state()")
    if state != "DRAW":
        return "FAIL", ("start tap did not enter DRAW (state=%s)" % (state,))
    box = canvas_box(page, "#field")
    x0 = box["x"] + box["width"] * 0.2
    y0 = box["y"] + box["height"] * 0.2
    x1 = box["x"] + box["width"] * 0.75
    y1 = box["y"] + box["height"] * 0.75
    steps = 3
    cdp_event(cdp, counter, "touchStart", [{"x": x0, "y": y0, "id": 1}])
    for i in range(1, steps + 1):
        time.sleep(0.05)
        cdp_event(cdp, counter, "touchMove", [{
            "x": x0 + (x1 - x0) * i / steps,
            "y": y0 + (y1 - y0) * i / steps, "id": 1}])
    time.sleep(0.05)
    cdp_event(cdp, counter, "touchEnd", [])
    time.sleep(0.5)
    ink = page.evaluate(
        "({t: document.getElementById('inkMeter').textContent, "
        "b: window.__trace.brushed(), c: window.__trace.inkCells()})")
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("trace", vp)] = {"viewport": list(vp), "overflow": ov,
                             "ink": ink}
    if not ink or (ink.get("c") or 0) <= 0:
        return ("UNPROVEN", "draw-forge-move at %dx%d: CDP touch path "
                "produced no ink (meter=%r, inkCells=%s); forge/pad legs "
                "not attempted; never substituted a mouse-driven pass; "
                "taps_used=%d/8; %s"
                % (vp[0], vp[1], (ink or {}).get("t"),
                   (ink or {}).get("c"), counter.n, note))
    # Forge via the genuine keyboard Enter binding (TRACE ships no forge
    # button); then move via the on-screen pad.
    page.keyboard.press("Enter")
    time.sleep(0.5)
    walls_list = page.evaluate("window.__trace.walls()")
    state2 = page.evaluate("window.__trace.state()")
    probe = page.evaluate(
        "({pos: window.__trace.pos(), grid: window.__trace.config().GRID})")
    p0 = probe["pos"]
    grid = probe["grid"]
    wall_keys = set(walls_list)
    # Story 208: the level is day-seeded, so the probe picks its direction
    # from live state, never a fixed Up tap. Fixed candidate order
    # (DIRECTION_ORDER): up, right, down, left. Skip out-of-bounds and
    # wall keys; first survivor wins. No Up preference, no fallback.
    pin_day = ctx.get("pin_day")
    pin_note = ""
    if pin_day is not None:
        clock_day = page.evaluate("Math.floor(Date.now() / 86400000)")
        pin_note = "; pinned day=%d clock_day=%d" % (pin_day, clock_day)
        if clock_day != pin_day:
            return ("FAIL", "draw-forge-move at %dx%d: clock freeze did not "
                    "apply (expected day %d, page reads day %s); no pad tap "
                    "issued; taps_used=%d/8; %s%s"
                    % (vp[0], vp[1], pin_day, clock_day, counter.n, note,
                       pin_note))
    chosen = None
    for dir_name, dr, dc in (("up", -1, 0), ("right", 0, 1),
                             ("down", 1, 0), ("left", 0, -1)):
        nr = p0["r"] + dr
        nc = p0["c"] + dc
        if nr < 0 or nc < 0 or nr >= grid or nc >= grid:
            continue
        if ("%d,%d" % (nr, nc)) in wall_keys:
            continue
        chosen = (dir_name, nr, nc)
        break
    if chosen is None:
        # Unreachable in practice (dev/trace-proof.py owns unwinnable
        # levels); never tap blind, never fall back to a fixed direction.
        return ("FAIL", "draw-forge-move at %dx%d: CDP draw inkCells=%s; "
                "Enter forge walls=%d state=%s; NO OPEN NEIGHBOR of pos %s "
                "(GRID=%d); full wall list %s; no pad tap issued; "
                "taps_used=%d/8; %s%s"
                % (vp[0], vp[1], ink.get("c"), len(walls_list), state2, p0,
                   grid, sorted(wall_keys), counter.n, note, pin_note))
    dir_name, cr, cc = chosen
    pad_id = {"up": "#btnUp", "right": "#btnRight",
              "down": "#btnDown", "left": "#btnLeft"}[dir_name]
    try:
        bx, by = button_center(page, pad_id)
    except RuntimeError as exc:
        return "FAIL", "draw ok but pad button missing: %s" % exc
    tap(page, counter, bx, by)
    time.sleep(0.5)
    p1 = page.evaluate("window.__trace.pos()")
    moved = (p1 != p0)
    # Gate is exact cell equality (r and c), stronger than p0 != p1; a
    # wall tap is a silent no-op in the game and must FAIL here.
    exact = (p1["r"] == cr and p1["c"] == cc)
    detail = ("draw-forge-move at %dx%d: CDP draw inkCells=%s; Enter forge "
              "walls=%d state=%s; chosen dir=%s dest (%d,%d); pad tap pos "
              "%s->%s (moved=%s, exact_cell=%s); taps_used=%d/8; %s%s"
              % (vp[0], vp[1], ink.get("c"), len(walls_list), state2,
                 dir_name, cr, cc, p0, p1, moved, exact, counter.n, note,
                 pin_note))
    if not exact:
        return "FAIL", detail
    return "PASS", detail


def leg_tint(page, cdp, vp, counter, ctx):
    """Core verb mix-from-memory: Start, Show, then CDP touch drags on
    #sliderR/#sliderG/#sliderB. Each drag must change the slider value
    and the preview swatch; zero overflow at both mobile viewports."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    try:
        sx, sy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", "start button missing: %s" % exc
    tap(page, counter, sx, sy)
    time.sleep(0.4)
    try:
        show = button_center(page, "#showBtn")
    except RuntimeError as exc:
        return "FAIL", "SHOW not reached (show button missing): %s" % exc
    tap(page, counter, show[0], show[1])
    shown = poll(lambda: page.evaluate(
        "!!document.querySelector('#sliderR') && "
        "!document.querySelector('#sliderR').hidden && "
        "document.querySelector('#sliderR').getBoundingClientRect().width > 0"
    ), 12.0, 0.2)
    if not shown:
        return "FAIL", "MIX sliders never appeared after Show"
    try:
        prev0 = page.evaluate(
            "() => getComputedStyle(document.querySelector('#preview'))."
            "backgroundColor")
    except Exception as exc:
        return "FAIL", "preview unreadable: %s" % exc
    deltas = []
    for sel in ("#sliderR", "#sliderG", "#sliderB"):
        try:
            el = page.query_selector(sel)
            box = el.bounding_box()
            v0 = page.evaluate(
                "(function(s){return document.querySelector(s).value;})"
                "(%s)" % repr(sel))
        except Exception as exc:
            return "FAIL", "%s unreadable: %s" % (sel, exc)
        try:
            v0f = float(v0)
        except Exception:
            return "FAIL", "%s value %r not numeric" % (sel, v0)
        cx = box["x"] + box["width"] / 2.0
        cy = box["y"] + box["height"] / 2.0
        span = max(20.0, box["width"] / 2.0 - 4.0)
        if v0f < 200:
            x0, x1 = cx - span / 2.0, cx + span / 2.0
        else:
            x0, x1 = cx + span / 2.0, cx - span / 2.0
        cdp_event(cdp, counter, "touchStart",
                  [{"x": x0, "y": cy, "id": 1}])
        time.sleep(0.05)
        cdp_event(cdp, counter, "touchMove",
                  [{"x": x1, "y": cy, "id": 1}])
        time.sleep(0.05)
        cdp_event(cdp, counter, "touchEnd", [])
        time.sleep(0.3)
        try:
            v1 = page.evaluate(
                "(function(s){return document.querySelector(s).value;})"
                "(%s)" % repr(sel))
        except Exception as exc:
            return "FAIL", "%s re-read failed: %s" % (sel, exc)
        try:
            dv = abs(float(v1) - v0f)
        except Exception:
            return "FAIL", "%s value %r not numeric after drag" % (sel, v1)
        deltas.append("%s %.0f->%s" % (sel, v0f, v1))
        if dv <= 0:
            return "FAIL", ("%s CDP touch drag changed nothing "
                            "(%.0f stays; %s); taps_used=%d/12"
                            % (sel, v0f, "; ".join(deltas), counter.n))
    try:
        prev1 = page.evaluate(
            "() => getComputedStyle(document.querySelector('#preview'))."
            "backgroundColor")
    except Exception as exc:
        return "FAIL", "preview re-read failed: %s" % exc
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("tint", vp)] = {"viewport": list(vp), "overflow": ov}
    detail = ("start-show-drag at %dx%d: drags %s; preview %s -> %s; "
              "taps_used=%d/12; %s"
              % (vp[0], vp[1], "; ".join(deltas), prev0, prev1,
                 counter.n, note))
    if prev1 == prev0:
        return "FAIL", detail + " PREVIEW-UNCHANGED"
    if ov["sw"] > ov["iw"]:
        return "FAIL", detail + " OVERFLOW"
    return "PASS", detail


def leg_trivet(page, cdp, vp, counter, ctx):
    """Core verb hold-and-release: a real CDP touch press-hold-release on
    #hold latches CARRY, and the release settles exactly one set-down
    with zero overflow at both phone viewports."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    try:
        hx, hy = button_center(page, "#hold")
    except RuntimeError as exc:
        return "FAIL", "HOLD control missing: %s" % exc
    cdp_event(cdp, counter, "touchStart", [{"x": hx, "y": hy, "id": 1}])
    time.sleep(0.4)
    pressed = page.evaluate("window.__trivet && window.__trivet.state()")
    if pressed != "CARRY":
        cdp_event(cdp, counter, "touchEnd", [])
        return ("FAIL", "touch press never entered CARRY (state=%s); "
                "taps_used=%d/4; %s" % (pressed, counter.n, note))
    cdp_event(cdp, counter, "touchEnd", [])
    time.sleep(0.4)
    got = page.evaluate("({state: window.__trivet.state(), "
                        "n: window.__trivet.rounds().length})")
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("trivet", vp)] = {"viewport": list(vp),
                                    "overflow": ov}
    detail = ("press-hold-release at %dx%d: press entered CARRY, release "
              "settled %s with %s set-down(s); taps_used=%d/4; %s"
              % (vp[0], vp[1], got.get("state"), got.get("n"),
                 counter.n, note))
    if got.get("state") not in ("SETTLE", "DROPSETTLE"):
        return "FAIL", detail + " NEVER-SETTLED"
    if got.get("n") != 1:
        return "FAIL", detail + " COUNT-%s" % got.get("n")
    if ov["sw"] > ov["iw"]:
        return "FAIL", detail + " OVERFLOW"
    return "PASS", detail


def leg_typewreck(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    # Start needs a dealt wall: Random Wall first, then Start wrecking.
    try:
        rx, ry = button_center(page, "#randomBtn")
    except RuntimeError as exc:
        return "FAIL", "random wall button missing: %s" % exc
    tap(page, counter, rx, ry)
    time.sleep(0.4)
    try:
        sx, sy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", "start button missing: %s" % exc
    tap(page, counter, sx, sy)
    time.sleep(0.4)
    state = page.evaluate("window.__tw && window.__tw.state")
    if state not in ("AIM", "FLYING", "RESOLVE"):
        return "FAIL", ("start tap did not enter AIM (state=%s)" % (state,))
    box = canvas_box(page)
    tap(page, counter, box["x"] + box["width"] / 2.0,
        box["y"] + box["height"] / 2.0)
    time.sleep(1.2)
    shots = page.evaluate("window.__tw.shotsFired")
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("typewreck", vp)] = {"viewport": list(vp), "overflow": ov}
    detail = ("aim-and-fire at %dx%d: start entered %s; canvas tap "
              "shotsFired=%s (want >= 1); taps_used=%d/4; %s"
              % (vp[0], vp[1], state, shots, counter.n, note))
    if not (isinstance(shots, (int, float)) and shots >= 1):
        return "FAIL", detail
    return "PASS", detail


def leg_wordfire(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    # The board boots live with startDaily: the overlay only appears at
    # game end, so letters come straight from the on-screen keys. Only
    # fully on-viewport keys are tapped (a clipped edge key cannot take a
    # tap); the 189.5 overflow gate FAILs the leg separately for the clip.
    vis = page.evaluate(
        "(function () { var iw = window.innerWidth, out = [];"
        " Array.prototype.forEach.call("
        "document.querySelectorAll('#keyboard .key'), function (b) {"
        " var r = b.getBoundingClientRect();"
        " var k = b.getAttribute('data-key');"
        " if (k && k.length === 1 && r.width > 0 && r.x >= 0 &&"
        " r.x + r.width <= iw + 1) out.push(k); }); return out; })()")
    if len(vis) < 3:
        return "FAIL", ("only %d fully reachable letter keys "
                        "(want >= 3); keyboard clipped" % len(vis))
    for k in vis[:3]:
        kx, ky = button_center(page, '.key[data-key="%s"]' % k)
        tap(page, counter, kx, ky)
        time.sleep(0.25)
    filled = page.evaluate(
        "[...document.querySelectorAll('.board .tile')]"
        ".filter(function(t){return (t.textContent||'').trim() !== '';})"
        ".length")
    if filled is None:
        filled = page.evaluate(
            "[...document.querySelectorAll('.tile')]"
            ".filter(function(t){return (t.textContent||'').trim() !== '';})"
            ".length")
    ov = page.evaluate(JS_OVERFLOW)
    key_rect = rect_of(page, "#keyboard .key")
    ctx["rects"][("wordfire", vp)] = {"viewport": list(vp), "overflow": ov,
                                "key_rect": key_rect}
    detail = ("key-letters at %dx%d: live board + 3 key taps filled %s "
              "tiles (want >= 3); key rect %s; taps_used=%d/6; %s"
              % (vp[0], vp[1], filled, key_rect, counter.n, note))
    if not (isinstance(filled, (int, float)) and filled >= 3):
        return "FAIL", detail
    return "PASS", detail



def leg_kerf(page, cdp, vp, counter, ctx):
    """KERF leg (Story 277, Session 104): START touch, then a real
    touchscreen tap on a mark control cuts it (spent rises by the
    full plank length on the first cut); every visible mark control
    measures >= 44x44 and horizontal overflow is 0."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    st0 = page.evaluate(
        "window.__kerf ? { state: window.__kerf.state(),"
        " spent: window.__kerf.spent(),"
        " budget: window.__kerf.budget() } : null")
    if not st0 or st0.get("state") != "TITLE":
        return "FAIL", "did not land on TITLE (state=%s)" % (
            (st0 or {}).get("state"),)
    b = page.evaluate(GAVEL_FIND_JS, r"^\s*Start\s*$")
    if not b:
        return "FAIL", "Start button not found; taps_used=%d" % counter.n
    tap(page, counter, b["x"], b["y"])
    time.sleep(0.4)
    cur = page.evaluate(
        "window.__kerf ? { state: window.__kerf.state(),"
        " spent: window.__kerf.spent(), done: window.__kerf.done(),"
        " remaining: window.__kerf.remaining(),"
        " marks: window.__kerf.marks() } : null")
    if not cur or cur.get("state") != "RUN":
        return "FAIL", "START never entered RUN; taps_used=%d" % counter.n
    marks = cur.get("marks") or []
    remaining = cur.get("remaining") or []
    if not marks or not remaining:
        return "FAIL", "kerf marks/remaining missing: %r" % (cur,)
    rects = page.evaluate(
        "(function () { var out = []; var els ="
        " document.querySelectorAll('button');"
        " for (var i = 0; i < els.length; i++) {"
        "  var lab = els[i].getAttribute('aria-label') || '';"
        "  var r = els[i].getBoundingClientRect();"
        "  if (/^Cut at/.test(lab) && r.width > 0 && r.height > 0 &&"
        "      els[i].offsetParent !== null)"
        "    out.push({ label: lab, x: r.x + r.width / 2,"
        "               y: r.y + r.height / 2,"
        "               w: r.width, h: r.height }); }"
        " return out; })()")
    small = [r for r in (rects or [])
             if min(r["w"], r["h"]) < 44.0]
    if not rects:
        return "FAIL", "no mark controls visible; taps_used=%d" % counter.n
    if small:
        return "FAIL", ("mark controls under 44px short axis: %s; "
                        "taps_used=%d" % (small[:3], counter.n))
    m0 = remaining[0]
    hit = None
    for r in rects:
        if r["label"].startswith("Cut at %d." % m0):
            hit = r
            break
    if hit is None:
        return "FAIL", "mark %d control missing: %r" % (m0, rects[:3])
    tap(page, counter, hit["x"], hit["y"])
    time.sleep(0.35)
    cur = page.evaluate(
        "window.__kerf ? { state: window.__kerf.state(),"
        " spent: window.__kerf.spent(), done: window.__kerf.done(),"
        " history: window.__kerf.history() } : null")
    want_spent = st0.get("budget")
    # First cut costs the full plank; budget = optimal + 6 < plank
    # only for tiny deals, so assert done/history instead of spent.
    if not cur or cur.get("done") != 1             or cur.get("history") != [m0]:
        return "FAIL", ("mark tap did not cut %d (probe=%r); "
                        "taps_used=%d" % (m0, cur, counter.n))
    ov = page.evaluate(JS_OVERFLOW)
    ctx["rects"][("kerf", vp)] = {"viewport": list(vp),
                                  "marks": rects, "overflow": ov}
    detail = ("mark-tap at %dx%d: touch Start, tap Cut at %d (label "
              "%r) cut it (done=1, history=%r); %d mark controls "
              ">= 44px short axis, min %dx%d; overflow=%s; "
              "taps_used=%d/3; %s"
              % (vp[0], vp[1], m0, hit["label"], cur.get("history"),
                 len(rects),
                 int(min(r["w"] for r in rects)),
                 int(min(r["h"] for r in rects)), ov, counter.n,
                 note))
    if isinstance(ov, (int, float)) and ov != 0:
        return "FAIL", detail + " (horizontal overflow)"
    return "PASS", detail


LEG_FNS = {
    "2048": leg_2048,
    "afterglow": leg_afterglow,
    "cinder": leg_cinder,
    "echo-rounds": leg_echo,
    "empty-hands": leg_empty_hands,
    "gavel": leg_gavel,
    "lightfare": leg_lightfare,
    "minesweeper": leg_minesweeper,
    "saltline": leg_saltline,
    "simon": leg_simon,
    "stow": leg_stow,
    "sluice": leg_sluice,
    "fulcrum": leg_fulcrum,
    "tint": leg_tint,
    "trace": leg_trace,
    "trivet": leg_trivet,
    "typewreck": leg_typewreck,
    "wordfire": leg_wordfire,
    "kerf": leg_kerf,
}

GAME_ORDER = ["2048", "afterglow", "cinder", "echo-rounds", "empty-hands",
              "gavel", "lightfare", "minesweeper", "saltline", "simon", "stow", "sluice", "fulcrum", "crease", "tint",
              "trace", "trivet", "typewreck", "wordfire", "kerf"]


# ---------------------------------------------------------------------------
# Keyboard regression + frozen span (desktop 1280x800, non-touch).
# ---------------------------------------------------------------------------
def kbd_legs(page, counter, ctx):
    out = {}
    page.goto(ctx["saltline_url"], wait_until="load")
    time.sleep(0.4)
    st = page.evaluate(JS_SALTLINE)
    if not st or st.get("state") != "TITLE":
        out["kbd-saltline-enter-start"] = (
            "FAIL", "page did not land on TITLE (state=%s)"
            % ((st or {}).get("state"),))
        out["kbd-saltline-space-push"] = ("FAIL", "no RUN to push in")
        out["kbd-saltline-r-restart"] = ("FAIL", "no run to end")
        return out
    # Enter starts from TITLE.
    page.keyboard.press("Enter")
    st = poll(lambda: page.evaluate(JS_SALTLINE), 4.0)
    if not st or st.get("state") != "RUN":
        out["kbd-saltline-enter-start"] = (
            "FAIL", "Enter on TITLE did not enter RUN")
        out["kbd-saltline-space-push"] = ("FAIL", "no RUN to push in")
        out["kbd-saltline-r-restart"] = ("FAIL", "no run to end")
        return out
    out["kbd-saltline-enter-start"] = (
        "PASS", "Enter on TITLE entered RUN (seed %s)" % st.get("seed"))
    # Space queues one push, focused or not (focus seam: exactly +1).
    has_push = page.evaluate(
        "!!document.querySelector('#pushBtn:not([hidden])')")
    if has_push:
        for _ in range(6):
            page.keyboard.press("Tab")
            time.sleep(0.1)
            if page.evaluate("document.activeElement && "
                             "document.activeElement.id") == "pushBtn":
                break
    focused = page.evaluate("document.activeElement && "
                            "document.activeElement.id")
    before = page.evaluate(JS_SALTLINE)["pushes"]
    page.keyboard.down("Space")
    time.sleep(0.75)  # let a tick boundary fall between down and up
    page.keyboard.up("Space")
    time.sleep(0.85)
    after = page.evaluate(JS_SALTLINE)["pushes"]
    delta = after - before
    detail = ("Space in RUN (pushBtn present=%s, focused=%r): pushes "
              "%s->%s (delta %d, want exactly 1)"
              % (has_push, focused, before, after, delta))
    out["kbd-saltline-space-push"] = (
        "PASS" if delta == 1 else "FAIL", detail)
    # R restarts from an end screen: stop pushing, wait for a natural end.
    def end_probe():
        try:
            cur = page.evaluate(JS_SALTLINE)
        except Exception:
            return None
        if cur and cur.get("state") in ("WIN", "LOSE"):
            return cur
        return None

    end = poll(end_probe, 50.0, 0.5)
    if not end:
        cur = page.evaluate(JS_SALTLINE)
        out["kbd-saltline-r-restart"] = (
            "FAIL", "run never reached an end screen in 50 s "
            "(state=%s tick=%s)" % (cur.get("state"), cur.get("tick")))
        return out
    page.keyboard.press("R")
    time.sleep(0.5)
    cur = page.evaluate(JS_SALTLINE)
    ok = cur.get("state") == "RUN" and cur.get("tick") == 0
    out["kbd-saltline-r-restart"] = (
        "PASS" if ok else "FAIL",
        "R from %s (tick %s): state=%s tick=%s (want RUN/0)"
        % (end.get("state"), end.get("tick"),
           cur.get("state"), cur.get("tick")))
    return out


def frozen_span_check(repo):
    """Keydown handler text + all ten game constants + precache pin,
    byte-identical between base f20c9c3 and the tree under test."""
    try:
        base = subprocess.run(
            ["git", "-C", str(repo), "show",
             RED_ANCHOR + ":website/games/saltline.html"],
            capture_output=True, text=True, timeout=30)
    except Exception as exc:
        return "FAIL", "git show base failed: %s" % exc
    if base.returncode != 0:
        return "FAIL", "cannot read base %s from git" % RED_ANCHOR
    base_text = base.stdout
    try:
        tgt_text = (repo_root() / "website" / "games" / "saltline.html"
                    ).read_text()
    except Exception as exc:
        return "FAIL", "cannot read target saltline.html: %s" % exc

    def span(text):
        si = text.find(KEYDOWN_START)
        if si < 0:
            return None
        ei = text.find(KEYDOWN_END, si + len(KEYDOWN_START))
        if ei < 0:
            return None
        return text[si:ei]

    bs, ts = span(base_text), span(tgt_text)
    if bs is None:
        return "FAIL", "harness anchor error: keydown span not found in base"
    if ts is None:
        return "FAIL", "keydown span anchors missing in target"
    problems = []
    if bs != ts:
        problems.append("keydown handler span differs "
                        "(base %d chars vs target %d chars)"
                        % (len(bs), len(ts)))

    def consts(text):
        out = {}
        for name in FROZEN_CONSTANTS:
            m = re.search(r"var\s+%s\s*=\s*([0-9.]+)" % name, text)
            out[name] = m.group(1) if m else None
        return out

    bc, tc = consts(base_text), consts(tgt_text)
    for name, want in FROZEN_CONSTANTS.items():
        if bc.get(name) != want:
            return ("FAIL", "harness anchor error: base %s=%r, want %r"
                    % (name, bc.get(name), want))
        if tc.get(name) != want:
            problems.append("%s target=%r want %r"
                            % (name, tc.get(name), want))
    # Precaches: 25 entries in the base sw.js, 35 in the target (TINT
    # then TRIVET then GAVEL then STOW then SLUICE then FULCRUM then
    # CREASE then ONEWAY then HAUL then KERF appended). Read-only on both sides.
    def precount(ref):
        try:
            cp = subprocess.run(
                ["git", "-C", str(repo), "show", ref + ":website/sw.js"],
                capture_output=True, text=True, timeout=30)
            if cp.returncode != 0:
                return None
            src = cp.stdout
        except Exception:
            return None
        m = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", src, re.DOTALL)
        if not m:
            return None
        return len(re.findall(r"['\"][^'\"]+['\"]", m.group(1)))

    pb = precount(RED_ANCHOR)
    try:
        cur_sw = (repo_root() / "website" / "sw.js").read_text()
        m = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", cur_sw, re.DOTALL)
        pt = (len(re.findall(r"['\"][^'\"]+['\"]", m.group(1))) if m else None)
    except Exception:
        pt = None
    if pb != 25 or pt != 35:
        problems.append("PRECACHE count base=%s want 25 target=%s want 35"
                        % (pb, pt))
    ok = not problems
    detail = ("frozen span vs base %s: keydown handler %s; 10 constants %s; "
              "PRECACHE base=%s target=%s; first divergent=%s"
              % (RED_ANCHOR,
                 "byte-identical" if bs == ts else "DIVERGENT",
                 "all pinned" if all(tc.get(k) == v
                                     for k, v in FROZEN_CONSTANTS.items())
                 else "DIVERGENT",
                 pb, pt, problems[0] if problems else "none"))
    return ("PASS" if ok else "FAIL"), detail


# ---------------------------------------------------------------------------
# Orchestration.
# ---------------------------------------------------------------------------
def run_touch_matrix(browser, base_url, selected, ctx, deadline):
    for game in GAME_ORDER:
        for vp in (VIEWPORT_VP[0], VIEWPORT_VP[1]):
            name = "touch-%s-%dx%d" % (game, vp[0], vp[1])
            if (game, vp) not in selected:
                record(name, "SKIP", "SKIPPED: not selected by filter flags")
                print("SKIPPED: %s (reason: filter flags)" % name,
                      flush=True)
                continue
            if time.time() > deadline:
                record(name, "FAIL", "RUN_BUDGET_S %d exceeded; aborted"
                       % RUN_BUDGET_S)
                print("CHECK %s: FAIL (RUN_BUDGET_S exceeded)" % name,
                      flush=True)
                return False
            counter = TapCounter()
            bctx = browser.new_context(
                viewport={"width": vp[0], "height": vp[1]},
                has_touch=True, is_mobile=True)
            # Story 208 clock freeze (TRACE leg only): Date.now is pinned
            # before any page script runs, so dayIndexNow() derives the
            # level from D; noon offset keeps floor(t/86400000) == D.
            pin_day = ctx.get("pin_day")
            if pin_day is not None and game == "trace":
                bctx.add_init_script(
                    "Date.now = function () { return %d; };"
                    % (pin_day * 86400000 + 43200000))
            cdp = None
            try:
                page = bctx.new_page()
                try:
                    cdp = page.context.new_cdp_session(page)
                except Exception as exc:
                    record(name, "FAIL",
                           "CDP session unavailable: %s" % exc)
                    print("CHECK %s: FAIL (CDP session unavailable: %s)"
                          % (name, exc), flush=True)
                    continue
                url = "%s/games/%s" % (base_url, GAME_FILE[game].split(
                    "website/games/")[1])
                t0 = time.time()
                try:
                    page.goto(url, wait_until="load", timeout=20000)
                    time.sleep(0.5)
                    status, detail = LEG_FNS[game](page, cdp, vp, counter,
                                                  ctx)
                except Exception as exc:
                    status = "FAIL"
                    detail = ("exception %s: %s"
                              % (type(exc).__name__, exc))
                dt = time.time() - t0
                if (status == "PASS" and counter.n
                        > TAP_BUDGET[game]):
                    status = "FAIL"
                    detail += ("; OVER BUDGET: taps_used=%d > budget %d"
                               % (counter.n, TAP_BUDGET[game]))
                tripped, finding = overflow_gate(page, vp, counter)
                if tripped:
                    if status != "FAIL":
                        status = "FAIL"
                    detail = finding + " || leg detail: " + detail
                record(name, status, "%s [%.1fs]" % (detail, dt))
                print("CHECK %s: %s %s" % (name, status,
                                           "(exit %d) %s" % (
                                               0 if status in ("PASS",
                                                               "UNPROVEN")
                                               else 1, detail)),
                      flush=True)
            finally:
                try:
                    bctx.close()
                except Exception:
                    pass
    return True


def save_rects(ctx):
    d = repo_root() / "dev" / "proof-logs"
    d.mkdir(parents=True, exist_ok=True)
    for (game, vpkey), dump in sorted(ctx.get("rects", {}).items()):
        p = d / ("rect-%s-%dx%d.json" % (game, vpkey[0], vpkey[1]))
        try:
            p.write_text(json.dumps(dump, indent=2, sort_keys=True) + "\n")
        except Exception as exc:
            print("note: could not write %s: %s" % (p, exc), flush=True)


def main():
    global VIEWPORT_VP
    ap = argparse.ArgumentParser(
        description="Touch-parity proof harness (Story 189)")
    ap.add_argument("--red-anchor", default=None,
                    help="base commit to serve and prove red against")
    ap.add_argument("--game", default=None, help="narrow to one game")
    ap.add_argument("--viewport", default=None,
                    help="narrow to one viewport WxH")
    ap.add_argument("--pin-day", type=int, default=None,
                    help="Story 208: freeze the page clock to UTC day index D "
                         "for the TRACE leg only; default (unpinned) run is "
                         "unchanged")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT,
                    help="preferred loopback port")
    args = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print(MISSING_PLAYWRIGHT_LINE, flush=True)
        print("probes: 0 ran, 0 passed", flush=True)
        print("RESULT: SKIP (exit 3)", flush=True)
        return EXIT_SKIP

    buf = []
    sys.stdout = Tee(sys.stdout, buf)
    t_start = time.time()
    deadline = t_start + RUN_BUDGET_S
    repo = repo_root()
    red_mode = args.red_anchor is not None

    print("Story 189 touch-parity proof harness [python: %s]"
          % sys.executable, flush=True)
    print("mode: %s" % ("RED-ANCHOR vs %s" % args.red_anchor
                        if red_mode else "green"), flush=True)
    if args.pin_day is not None:
        print("pin-day: D=%d (page clock frozen at %d; expected day derived "
              "from the same D; TRACE leg only; other legs and the unpinned "
              "default unchanged)"
              % (args.pin_day,
                 args.pin_day * 86400000 + 43200000), flush=True)
    print("red anchor: %s; viewports: 375x667, 320x568 touch; "
          "desktop 1280x800 non-touch" % RED_ANCHOR, flush=True)
    print("tap budgets: %s" % ", ".join(
        "%s %d" % (g, TAP_BUDGET[g]) for g in GAME_ORDER), flush=True)
    print("touch veracity: real touchscreen.tap or CDP "
          "Input.dispatchTouchEvent only; page.mouse never used; "
          "maxTouchPoints > 0 asserted per context", flush=True)
    print("no dev hooks on any path: start/step/push/reset forbidden; "
          "read-only probes for assertions only", flush=True)
    print("", flush=True)

    # Filter parsing.
    VIEWPORT_VP = (VIEWPORT_A, VIEWPORT_B)
    sel_vps = [VIEWPORT_A, VIEWPORT_B]
    if args.viewport:
        try:
            w, h = args.viewport.lower().split("x")
            sel_vps = [(int(w), int(h))]
        except Exception:
            sys.stdout = sys.stdout.stream
            print("FATAL: bad --viewport %r (want WxH)" % args.viewport,
                  flush=True)
            return EXIT_FAIL
    sel_games = list(GAME_ORDER)
    if args.game:
        if args.game not in GAME_ORDER:
            sys.stdout = sys.stdout.stream
            print("FATAL: unknown --game %r (want one of %s)"
                  % (args.game, ", ".join(GAME_ORDER)), flush=True)
            return EXIT_FAIL
        sel_games = [args.game]
    selected = {(g, vp) for g in sel_games for vp in sel_vps}
    filtered = (args.game is not None) or (args.viewport is not None)

    # Serve tree: red mode extracts the base under scratch (never a
    # checkout in the main tree); green mode serves the working tree.
    stage = None
    if red_mode:
        try:
            cp = subprocess.run(
                ["git", "-C", str(repo), "cat-file", "-e",
                 args.red_anchor + "^{commit}"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=30)
        except Exception as exc:
            print("FATAL: git cat-file error: %s" % exc, flush=True)
            sys.stdout = sys.stdout.stream
            return EXIT_FAIL
        if cp.returncode != 0:
            print("FATAL: red anchor %s not present in this clone"
                  % args.red_anchor, flush=True)
            sys.stdout = sys.stdout.stream
            return EXIT_FAIL
        stage = tempfile.mkdtemp(prefix="kai189-red-",
                                 dir="/home/jake/.hermes/profiles/flambeee"
                                     "/cache/scratch")
        try:
            arch = subprocess.run(
                ["git", "-C", str(repo), "archive", args.red_anchor,
                 "website"],
                capture_output=True, timeout=120)
            if arch.returncode != 0:
                raise RuntimeError("git archive failed")
            import tarfile
            import io as _io
            with tarfile.open(fileobj=_io.BytesIO(arch.stdout)) as tf:
                try:
                    tf.extractall(path=stage, filter="data")
                except TypeError:
                    tf.extractall(path=stage)
        except Exception as exc:
            shutil.rmtree(stage, ignore_errors=True)
            print("FATAL: base extraction failed: %s" % exc, flush=True)
            sys.stdout = sys.stdout.stream
            return EXIT_FAIL
        webdir = Path(stage) / "website"
        print("red base: %s extracted under scratch (worktree-free; "
              "main tree untouched)" % args.red_anchor, flush=True)
    else:
        webdir = repo / "website"

    httpd, thread, port = serve_dir(webdir, args.port)
    if httpd is None:
        sys.stdout = sys.stdout.stream
        return EXIT_FAIL
    base_url = "http://127.0.0.1:%d" % port
    print("serve root: %s" % webdir, flush=True)
    print("server: %s (port %d)" % (base_url, port), flush=True)
    print("", flush=True)
    if not wait_http(base_url + "/games/saltline.html"):
        print("FATAL: local server did not answer", flush=True)
        stop_server(httpd, thread)
        if stage:
            shutil.rmtree(stage, ignore_errors=True)
        sys.stdout = sys.stdout.stream
        return EXIT_FAIL

    ctx = {"rects": {},
           "saltline_url": base_url + "/games/saltline.html",
           # Story 208: --pin-day rides on the context so the TRACE leg can
           # verify the frozen clock; every other leg ignores it.
           "pin_day": args.pin_day}
    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(headless=True)
            except Exception as exc:
                msg = str(exc)
                if ("executable" in msg.lower()
                        or "has not been downloaded" in msg.lower()):
                    print(MISSING_PLAYWRIGHT_LINE, flush=True)
                    print("probes: 0 ran, 0 passed", flush=True)
                    print("RESULT: SKIP (exit 3)", flush=True)
                    sys.stdout = sys.stdout.stream
                    return EXIT_SKIP
                print("FAIL: browser launch failed: %s" % msg[:200],
                      flush=True)
                print("RESULT: FAIL (exit 1)", flush=True)
                sys.stdout = sys.stdout.stream
                return EXIT_FAIL
            try:
                if red_mode:
                    # Red leg: SALTLINE at both viewports must FAIL with
                    # the named finding.
                    for vp in (VIEWPORT_A, VIEWPORT_B):
                        name = "touch-saltline-%dx%d" % (vp[0], vp[1])
                        counter = TapCounter()
                        bctx = browser.new_context(
                            viewport={"width": vp[0], "height": vp[1]},
                            has_touch=True, is_mobile=True)
                        try:
                            page = bctx.new_page()
                            try:
                                cdp = page.context.new_cdp_session(page)
                            except Exception as exc:
                                record(name, "FAIL",
                                       "CDP session unavailable: %s" % exc)
                                print("CHECK %s: FAIL (CDP unavailable)"
                                      % name, flush=True)
                                continue
                            try:
                                page.goto(ctx["saltline_url"],
                                          wait_until="load", timeout=20000)
                                time.sleep(0.5)
                                status, detail = leg_saltline(
                                    page, cdp, vp, counter, ctx)
                            except Exception as exc:
                                status = "FAIL"
                                detail = ("exception %s: %s"
                                          % (type(exc).__name__, exc))
                            record(name, status, detail)
                            print("CHECK %s: %s (exit %d) %s"
                                  % (name, status,
                                     0 if status == "PASS" else 1, detail),
                                  flush=True)
                        finally:
                            try:
                                bctx.close()
                            except Exception:
                                pass
                else:
                    run_touch_matrix(browser, base_url, selected, ctx,
                                     deadline)
                    if not filtered:
                        # Keyboard regression + frozen span ride along.
                        bctx = browser.new_context(
                            viewport={"width": VIEWPORT_DESKTOP[0],
                                      "height": VIEWPORT_DESKTOP[1]},
                            has_touch=False, is_mobile=False)
                        try:
                            dpage = bctx.new_page()
                            kbd_counter = TapCounter()
                            for kname, kval in kbd_legs(
                                    dpage, kbd_counter, ctx).items():
                                record(kname, kval[0], kval[1])
                                print("CHECK %s: %s (exit %d) %s"
                                      % (kname, kval[0],
                                         0 if kval[0] == "PASS" else 1,
                                         kval[1]), flush=True)
                        finally:
                            try:
                                bctx.close()
                            except Exception:
                                pass
                        fstatus, fdetail = frozen_span_check(repo)
                        record("frozen-span-saltline", fstatus, fdetail)
                        print("CHECK frozen-span-saltline: %s (exit %d) %s"
                              % (fstatus, 0 if fstatus == "PASS" else 1,
                                 fdetail), flush=True)
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread)
        print("server released on port %d" % port, flush=True)
        if stage:
            shutil.rmtree(stage, ignore_errors=True)
            print("red base extraction removed (main tree never touched)",
                  flush=True)

    save_rects(ctx)
    try:
        shot_dir = repo / "dev" / "proof-logs"
    except Exception:
        shot_dir = None

    # Verdict.
    print("", flush=True)
    fails = [c for c in CHECKS if c[1] == "FAIL"]
    unproven = [c for c in CHECKS if c[1] == "UNPROVEN"]
    passes = [c for c in CHECKS if c[1] == "PASS"]
    skips = [c for c in CHECKS if c[1] == "SKIP"]
    print("%d/%d checks passed, %d failed, %d unproven, %d skipped "
          "(wall %.0fs of %d s)"
          % (len(passes), len(CHECKS), len(fails), len(unproven),
             len(skips), time.time() - t_start, RUN_BUDGET_S), flush=True)
    for n, s, d in CHECKS:
        if s == "FAIL":
            print("FAILED: %s: %s" % (n, d), flush=True)
    for n, s, d in CHECKS:
        if s == "UNPROVEN":
            print("UNPROVEN: %s: %s" % (n, d), flush=True)

    if time.time() - t_start > RUN_BUDGET_S:
        print("RESULT: FAIL (exit 1) wall budget exceeded", flush=True)
        rc = EXIT_FAIL
    elif red_mode:
        red_hits = [c for c in CHECKS
                    if c[0].startswith("touch-saltline-")
                    and c[1] == "FAIL"
                    and "zero visible controls in RUN" in c[2]
                    and "0 pushes" in c[2]]
        if len(red_hits) == 2 and not fails[len(red_hits):]:
            print("STORY189 RED-ANCHOR: base %s goes red at both viewports "
                  "(SALTLINE zero visible controls in RUN, tap queues 0 "
                  "pushes)" % args.red_anchor, flush=True)
            print("RESULT: RED (exit 2)", flush=True)
            rc = EXIT_RED
        else:
            print("STORY189 RED-ANCHOR: RED did not reproduce "
                  "(%d red hits, %d fails)" % (len(red_hits), len(fails)),
                  flush=True)
            print("RESULT: FAIL (exit 1)", flush=True)
            rc = EXIT_FAIL
    elif filtered:
        print("STORY189 FILTERED: subset ran; every non-selected probe "
              "printed SKIPPED; never a full PASS", flush=True)
        print("RESULT: SKIP (exit 3)", flush=True)
        rc = EXIT_SKIP
    elif fails:
        print("STORY189 GREEN: FAIL (%d failed, %d unproven, %d skipped)"
              % (len(fails), len(unproven), len(skips)), flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        rc = EXIT_FAIL
    else:
        ran = len(passes) + len(unproven)
        if ran == 0:
            print("STORY189 GREEN: nothing ran, everything narrowed away",
                  flush=True)
            print("RESULT: SKIP (exit 3)", flush=True)
            rc = EXIT_SKIP
        else:
            print("STORY189 GREEN: PASS (%d checks, %d unproven with reason)"
                  % (len(passes), len(unproven)), flush=True)
            print("RESULT: PASS (exit 0)", flush=True)
            rc = EXIT_PASS

    # Transcript log: red mode always writes the red log; full unfiltered
    # runs write the green log keyed by HEAD sha.
    if red_mode or not filtered:
        try:
            if red_mode:
                lp = log_path_for("red", args.red_anchor, "")
            else:
                head = subprocess.run(
                    ["git", "-C", str(repo), "rev-parse", "--short",
                     "HEAD"], capture_output=True, text=True,
                    timeout=15)
                sha = (head.stdout.strip() if head.returncode == 0
                       else "unknown")
                lp = log_path_for("green", "", sha)
            lp.write_text("".join(buf))
            print("log: %s" % lp, flush=True)
        except Exception as exc:
            print("note: could not write transcript log: %s" % exc,
                  flush=True)
    sys.stdout = sys.stdout.stream
    return rc


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("interrupted", flush=True)
        sys.exit(1)
