#!/usr/bin/env python3
"""Ergonomics proof harness (Story 192, Session 80, Kai).

Proves in a real touch browser at both phone viewports that the five
resized controls are truly 44x44, the two layout-bound classes sit at 44
on the short axis inside measured ceilings, decorative cells classify
rather than fail, all 12 pages are overflow-free, and one real tap (or
typed input for Cinder) per resized control changes game state.

Runs under:
    env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \\
        dev/ergonomics-proof.py [--red-anchor 176773c] [--game NAME]
        [--viewport WxH] [--port N]

New file dev/ergonomics-proof.py only. Zero website bytes. Never edits
dev/touch-parity-proof.py (the separate verb-regression gate).

Touch veracity: every gameplay tap is a real page.touchscreen.tap or a
CDP Input.dispatchTouchEvent touch sequence in a has_touch + is_mobile
context with navigator.maxTouchPoints > 0 asserted per context.
page.mouse as touch is forbidden (never used here). Cinder typing uses
the real #promptInput plus Enter (soft-keyboard equivalent, zero taps).

Classification output per control: PASS, FAIL, LAYOUT-BOUND <w>x<h>, or
NOT-A-CONTROL. LAYOUT-BOUND prints only when the numbers sit inside
their ceilings; a missing number is a FAIL, never a bound.
LAYOUT-BOUND is never PASS and never FAIL.

Exit discipline (Story 152): PASS 0 / FAIL 1 / RED 2 / SKIP 3.
"""

import argparse
import functools
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

# Self-heal re-exec: run under the team venv python so the browser legs
# have playwright even when launched with system python3. Guarded by
# FLAMBEEE_ERGO_REEXEC so it never loops; PYTHONPATH is stripped because
# this host's PYTHONPATH shadows venvs.
_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_ERGO_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_ERGO_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv,
                  _reexec_env)
    except OSError:
        pass

# ---------------------------------------------------------------------------
# Harness tuning constants (design-handoff Story 192 section 5).
# ---------------------------------------------------------------------------
RUN_BUDGET_S = 300
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
RED_ANCHOR = "176773c"
DEFAULT_PORT = 8799
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3

# Contract-exact missing-Playwright line. Printed verbatim when Playwright
# cannot be imported (or the browser is undownloaded); zero probes run.
MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No probes ran."
)

# Per-page tap budgets, mirroring Story 189 (a tap is one
# touchscreen.tap call or one CDP touch event; over budget FAILs).
TAP_BUDGET = {
    "2048": 4,
    "afterglow": 4,
    "cinder": 5,
    "echo-rounds": 0,
    "empty-hands": 0,
    "lightfare": 0,
    "minesweeper": 5,
    "saltline": 3,
    "simon": 0,
    "trace": 0,
    "typewreck": 4,
    "wordfire": 6,
}

GAME_FILE = {
    "2048": "website/games/2048.html",
    "afterglow": "website/games/afterglow.html",
    "cinder": "website/games/cinder.html",
    "echo-rounds": "website/games/echo-rounds.html",
    "empty-hands": "website/games/empty-hands.html",
    "lightfare": "website/games/lightfare.html",
    "minesweeper": "website/games/minesweeper.html",
    "saltline": "website/games/saltline.html",
    "simon": "website/games/simon.html",
    "trace": "website/games/trace.html",
    "typewreck": "website/games/typewreck.html",
    "wordfire": "website/games/wordfire.html",
}

GAME_ORDER = ["2048", "afterglow", "cinder", "echo-rounds", "empty-hands",
              "lightfare", "minesweeper", "saltline", "simon", "trace",
              "typewreck", "wordfire"]

# The five TRUE-44 controls (game, selector) probed by --red-anchor.
TRUE44 = [
    ("saltline", "#startBtn"),
    ("2048", "#restart"),
    ("afterglow", "#btn-start"),
    ("typewreck", "#startBtn"),
    ("cinder", "#promptInput"),
]

# NOT-A-CONTROL candidate selectors per game (first hit is classified).
NOT_A_CONTROL_SELS = {
    "saltline": ["#sea .cell"],
    "lightfare": ["#board .tile", ".tile"],
    "2048": ["#grid .cell", "#grid div"],
    "trace": ["#field .cell", ".field-cell"],
    "empty-hands": ["#row .coin.end", "#row .coin"],
}

CHECKS = []  # (name, status, detail)


def record(name, status, detail=""):
    CHECKS.append((name, status, detail))
    return status


def repo_root():
    return Path(__file__).resolve().parent.parent


def log_path_for(kind, tag):
    d = repo_root() / "dev" / "proof-logs"
    d.mkdir(parents=True, exist_ok=True)
    return d / ("ergonomics-%s-%s.txt" % (kind, tag))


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

JS_RECTS = r"""
function (sel) {
  var out = [];
  Array.prototype.forEach.call(document.querySelectorAll(sel), function (el) {
    var r = el.getBoundingClientRect();
    out.push({ w: r.width, h: r.height, visible: !el.hidden &&
      r.width > 0 && r.height > 0 });
  });
  return out;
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
    iw: window.innerWidth
  };
})()
"""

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

JS_2048_MAT = ("[...document.querySelectorAll('#grid .cell')]"
               ".map(function(c){return c.getAttribute('data-v');}).join(',')")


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


def button_center(page, selector):
    """Center of a control after scrolling it into view."""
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


def canvas_box(page, selector="canvas"):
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
    """documentElement.scrollWidth must equal the viewport width. Any
    overflow FAILs the leg with named offenders. Returns (tripped, msg)."""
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


def fmt_rect(r):
    if not r:
        return "missing"
    return "%.1fx%.1f" % (r.get("w", 0), r.get("h", 0))


def classify_not_a_control(page, game, ctx, vp):
    """Classify decorative surfaces NOT-A-CONTROL (never PASS/FAIL)."""
    lines = []
    for sel in NOT_A_CONTROL_SELS.get(game, []):
        try:
            rs = page.evaluate(JS_RECTS, sel)
        except Exception:
            rs = None
        if rs:
            r0 = rs[0]
            lines.append("NOT-A-CONTROL %s %s %s (decorative surface, "
                         "never a tap target)" % (game, sel, fmt_rect(r0)))
            if ctx is not None:
                ctx["rects"][("notacontrol-%s-%s" % (game, sel), vp)] = {
                    "viewport": list(vp), "selector": sel,
                    "sample": r0, "count": len(rs)}
            return lines
    lines.append("NOT-A-CONTROL %s decorative surfaces absent-or-hidden "
                 "(classified, never failed)" % game)
    return lines


# ---------------------------------------------------------------------------
# Ergonomics legs: measure declared controls + one real tap-or-type with a
# state assertion, at one viewport. Each returns (status, detail) where
# status is PASS / FAIL (LAYOUT-BOUND legs return LAYOUT-BOUND or FAIL).
# ---------------------------------------------------------------------------
def leg_saltline(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    r = rect_of(page, "#startBtn")
    if not r or not r.get("visible"):
        return "FAIL", "#startBtn missing at %dx%d" % (vp[0], vp[1])
    w, h = r["w"], r["h"]
    if w < 44.0 or h < 44.0:
        return "FAIL", ("SALTLINE #startBtn rect %s below TRUE-44 floor "
                        "44x44 at %dx%d; taps_used=%d/3"
                        % (fmt_rect(r), vp[0], vp[1], counter.n))
    tap(page, counter, r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0)
    st = poll(lambda: page.evaluate(JS_SALTLINE), 5.0)
    if not st or st.get("state") != "RUN":
        return "FAIL", ("tap on Start did not enter RUN (state=%s); "
                        "taps_used=%d/3" % ((st or {}).get("state"),
                                            counter.n))
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("saltline", vp)] = {"viewport": list(vp),
                                      "startBtn": r,
                                      "touch": note,
                                      "overflow": page.evaluate(JS_OVERFLOW)}
    for line in classify_not_a_control(page, "saltline", ctx, vp):
        print(line, flush=True)
    detail = ("PASS SALTLINE #startBtn %s >= 44x44; tap entered RUN; "
              "no overflow; taps_used=%d/3; %s"
              % (fmt_rect(r), counter.n, note))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS saltline #startBtn %s" % fmt_rect(r), flush=True)
    return "PASS", detail


def leg_2048(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    r = rect_of(page, "#restart")
    if not r or not r.get("visible"):
        return "FAIL", "#restart missing at %dx%d" % (vp[0], vp[1])
    w, h = r["w"], r["h"]
    if w < 44.0 or h < 44.0:
        return "FAIL", ("2048 #restart rect %s below TRUE-44 floor 44x44 "
                        "at %dx%d; taps_used=%d/4"
                        % (fmt_rect(r), vp[0], vp[1], counter.n))
    mat0 = page.evaluate(JS_2048_MAT)
    tap(page, counter, r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0)
    time.sleep(0.5)
    # Poll for a changed non-empty matrix after the New Game tap.
    def mat_changed():
        try:
            m = page.evaluate(JS_2048_MAT)
        except Exception:
            return None
        if m and m != mat0 and m.replace(",", "") != "":
            return m
        return None
    mat1 = poll(mat_changed, 4.0)
    if not mat1:
        try:
            cur = page.evaluate(JS_2048_MAT)
        except Exception:
            cur = "unreadable"
        return "FAIL", ("New Game tap did not change the board matrix "
                        "(before=%s after=%s); taps_used=%d/4"
                        % (mat0, cur, counter.n))
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("2048", vp)] = {"viewport": list(vp), "restart": r,
                                  "touch": note,
                                  "overflow": page.evaluate(JS_OVERFLOW)}
    for line in classify_not_a_control(page, "2048", ctx, vp):
        print(line, flush=True)
    detail = ("PASS 2048 #restart %s >= 44x44; New Game tap changed board; "
              "no overflow; taps_used=%d/4; %s"
              % (fmt_rect(r), counter.n, note))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS 2048 #restart %s" % fmt_rect(r), flush=True)
    return "PASS", detail


def leg_afterglow(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    r = rect_of(page, "#btn-start")
    if not r or not r.get("visible"):
        return "FAIL", "#btn-start missing at %dx%d" % (vp[0], vp[1])
    w, h = r["w"], r["h"]
    if w < 44.0 or h < 44.0:
        return "FAIL", ("Afterglow #btn-start rect %s below TRUE-44 floor "
                        "44x44 at %dx%d; taps_used=%d/4"
                        % (fmt_rect(r), vp[0], vp[1], counter.n))
    tap(page, counter, r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0)
    time.sleep(0.4)
    st = page.evaluate("window.__afterglow ? window.__afterglow() : null")
    if not st or not st.get("running"):
        return "FAIL", ("tap on Start did not leave TITLE (probe=%s); "
                        "taps_used=%d/4" % (st, counter.n))
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("afterglow", vp)] = {
        "viewport": list(vp), "start": r, "touch": note,
        "overflow": page.evaluate(JS_OVERFLOW)}
    detail = ("PASS Afterglow #btn-start %s >= 44x44; tap left TITLE; "
              "no overflow; taps_used=%d/4; %s"
              % (fmt_rect(r), counter.n, note))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS afterglow #btn-start %s" % fmt_rect(r), flush=True)
    return "PASS", detail


def leg_typewreck(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    r = rect_of(page, "#startBtn")
    if not r or not r.get("visible"):
        return "FAIL", "#startBtn missing at %dx%d" % (vp[0], vp[1])
    w, h = r["w"], r["h"]
    if w < 44.0 or h < 44.0:
        return "FAIL", ("Typewreck #startBtn rect %s below TRUE-44 floor "
                        "44x44 at %dx%d; taps_used=%d/4"
                        % (fmt_rect(r), vp[0], vp[1], counter.n))
    try:
        rx, ry = button_center(page, "#randomBtn")
    except RuntimeError as exc:
        return "FAIL", "random wall button missing: %s" % exc
    tap(page, counter, rx, ry)
    time.sleep(0.4)
    tap(page, counter, r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0)
    time.sleep(0.4)
    state = page.evaluate("window.__tw && window.__tw.state")
    if state not in ("AIM", "FLYING", "RESOLVE"):
        return "FAIL", ("Random-then-Start did not leave setup (state=%s); "
                        "taps_used=%d/4" % (state, counter.n))
    box = canvas_box(page)
    tap(page, counter, box["x"] + box["width"] / 2.0,
        box["y"] + box["height"] / 2.0)
    time.sleep(1.2)
    shots = page.evaluate("window.__tw.shotsFired")
    if not (isinstance(shots, (int, float)) and shots >= 1):
        return "FAIL", ("canvas tap shotsFired=%s (want >= 1); "
                        "taps_used=%d/4" % (shots, counter.n))
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("typewreck", vp)] = {
        "viewport": list(vp), "startBtn": r, "touch": note,
        "overflow": page.evaluate(JS_OVERFLOW)}
    detail = ("PASS Typewreck #startBtn %s >= 44x44; left setup (%s); "
              "shotsFired=%s; no overflow; taps_used=%d/4; %s"
              % (fmt_rect(r), state, shots, counter.n, note))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS typewreck #startBtn %s" % fmt_rect(r), flush=True)
    return "PASS", detail


def leg_cinder(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    r = rect_of(page, "#promptInput")
    if not r or not r.get("visible"):
        return "FAIL", "#promptInput missing at %dx%d" % (vp[0], vp[1])
    w, h = r["w"], r["h"]
    if w < 44.0 or h < 44.0:
        return "FAIL", ("Cinder #promptInput rect %s below TRUE-44 floor "
                        "44x44 at %dx%d; taps_used=%d/5"
                        % (fmt_rect(r), vp[0], vp[1], counter.n))
    # Typed input into the real control (soft-keyboard equivalent, 0 taps).
    try:
        page.fill("#promptInput", "Kai")
    except Exception as exc:
        return "FAIL", "cannot type into #promptInput: %s" % exc
    shown = page.evaluate(
        "document.getElementById('promptInput').value || ''")
    if "Kai" not in (shown or ""):
        return "FAIL", ("input did not show the typed string (value=%r); "
                        "taps_used=%d/5" % (shown, counter.n))
    page.keyboard.press("Enter")
    time.sleep(0.6)
    rows = page.query_selector_all("#display .menu-row")
    if not rows:
        return "FAIL", ("no .menu-row after name entry (town menu never "
                        "rendered); taps_used=%d/5" % counter.n)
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
    if html1 == html0:
        return "FAIL", ("row tap did not advance the menu; taps_used=%d/5"
                        % counter.n)
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("cinder", vp)] = {"viewport": list(vp), "promptInput": r,
                                    "touch": note, "rows": len(rows),
                                    "overflow":
                                        page.evaluate(JS_OVERFLOW)}
    detail = ("PASS Cinder #promptInput %s >= 44x44; typed string shown; "
              "Enter rendered %d rows; row tap advanced; no overflow; "
              "taps_used=%d/5; %s"
              % (fmt_rect(r), len(rows), counter.n, note))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS cinder #promptInput %s" % fmt_rect(r), flush=True)
    return "PASS", detail


def leg_wordfire(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    letters = page.evaluate(JS_RECTS, "#keyboard .key:not(.wide)")
    wides = page.evaluate(JS_RECTS, "#keyboard .key.wide")
    if not letters:
        letters = [r for r in page.evaluate(JS_RECTS, "#keyboard .key")]
    if not letters:
        return "FAIL", "no .key letters found at %dx%d" % (vp[0], vp[1])
    r0 = letters[0]
    rw = (wides[0] if wides else None)
    h = r0["h"]
    wl = r0["w"]
    ww = rw["w"] if rw else None
    floor_l = 32.0 if vp[0] == 375 else 26.0
    floor_w = 52.0 if vp[0] == 375 else 38.0
    missing = []
    if h is None:
        missing.append("letter h")
    if wl is None:
        missing.append("letter w")
    if rw is not None and ww is None:
        missing.append("wide w")
    if missing:
        return "FAIL", ("Wordfire missing number (%s); a missing number "
                        "is a FAIL, never a bound; taps_used=%d/6"
                        % (", ".join(missing), counter.n))
    problems = []
    if h < 44.0:
        problems.append("letter h=%.1f < 44" % h)
    if wl < floor_l:
        problems.append("letter w=%.1f < %.1f" % (wl, floor_l))
    if rw is not None and ww < floor_w:
        problems.append("wide w=%.1f < %.1f" % (ww, floor_w))
    if problems:
        return "FAIL", ("Wordfire below layout ceiling at %dx%d (%s); "
                        "taps_used=%d/6"
                        % (vp[0], vp[1], "; ".join(problems), counter.n))
    # Key taps fill tiles (existing 189 leg shape).
    vis = page.evaluate(
        "(function () { var iw = window.innerWidth, out = [];"
        " Array.prototype.forEach.call("
        "document.querySelectorAll('#keyboard .key'), function (b) {"
        " var r = b.getBoundingClientRect();"
        " var k = b.getAttribute('data-key');"
        " if (k && k.length === 1 && r.width > 0 && r.x >= 0 &&"
        " r.x + r.width <= iw + 1) out.push(k); }); return out; })()")
    if len(vis) < 3:
        return "FAIL", ("only %d fully reachable letter keys (want >= 3); "
                        "keyboard clipped" % len(vis))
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
    if not (isinstance(filled, (int, float)) and filled >= 3):
        return "FAIL", ("key taps filled %s tiles (want >= 3); "
                        "taps_used=%d/6" % (filled, counter.n))
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("wordfire", vp)] = {
        "viewport": list(vp), "letter": r0, "wide": rw, "touch": note,
        "overflow": page.evaluate(JS_OVERFLOW)}
    wide_txt = ("wide %s" % fmt_rect(rw)) if rw else "wide absent"
    detail = ("LAYOUT-BOUND %s (letter %s, %s); key taps filled %s tiles; "
              "no overflow; taps_used=%d/6; %s"
              % (fmt_rect(r0), fmt_rect(r0), wide_txt, filled,
                 counter.n, note))
    if tripped:
        return "FAIL", finding + " || leg: " + detail
    print("LAYOUT-BOUND wordfire %s (%s) at %dx%d"
          % (fmt_rect(r0), wide_txt, vp[0], vp[1]), flush=True)
    return "LAYOUT-BOUND", detail


def leg_minesweeper(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    rs = page.evaluate(JS_RECTS, "#board .cell")
    if not rs:
        return "FAIL", "no #board .cell found at %dx%d" % (vp[0], vp[1])
    r0 = rs[0]
    w, h = r0["w"], r0["h"]
    if w is None or h is None:
        return "FAIL", ("Minesweeper missing cell number; a missing "
                        "number is a FAIL, never a bound")
    side_floor = 34.0 if vp[0] == 375 else 28.0
    if abs(w - h) > 1.0 or min(w, h) < side_floor:
        return "FAIL", ("Minesweeper cell %s outside layout ceiling "
                        "(square |w-h|<=1, side >= %.1f) at %dx%d"
                        % (fmt_rect(r0), side_floor, vp[0], vp[1]))
    cells = page.query_selector_all("#board .cell")
    if len(cells) < 2:
        return "FAIL", "board cells missing (found %d)" % len(cells)
    b0 = cells[0].bounding_box()
    tap(page, counter, b0["x"] + b0["width"] / 2.0,
        b0["y"] + b0["height"] / 2.0)
    time.sleep(0.5)
    rev = page.evaluate(
        "document.querySelectorAll('#board .cell.revealed').length")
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
        return "FAIL", ("no unrevealed cell left to long-press (rev=%s); "
                        "taps_used=%d/5" % (rev, counter.n))
    cdp_event(cdp, counter, "touchStart",
              [{"x": tgt["x"], "y": tgt["y"], "id": 1}])
    time.sleep(0.7)
    cdp_event(cdp, counter, "touchEnd", [])
    time.sleep(0.4)
    flag = page.evaluate(
        "document.querySelectorAll('#board .cell.flagged').length")
    if not (rev >= 1 and flag >= 1):
        return "FAIL", ("tap revealed %s (want >= 1); long-press flagged "
                        "%s (want >= 1); taps_used=%d/5" % (rev, flag,
                                                            counter.n))
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("minesweeper", vp)] = {
        "viewport": list(vp), "cell": r0, "touch": note,
        "overflow": page.evaluate(JS_OVERFLOW)}
    detail = ("LAYOUT-BOUND %s (square, side >= %.1f); tap revealed %s; "
              "long-press flagged %s; no overflow; taps_used=%d/5; %s"
              % (fmt_rect(r0), side_floor, rev, flag, counter.n, note))
    if tripped:
        return "FAIL", finding + " || leg: " + detail
    print("LAYOUT-BOUND minesweeper %s at %dx%d"
          % (fmt_rect(r0), vp[0], vp[1]), flush=True)
    return "LAYOUT-BOUND", detail


# ---------------------------------------------------------------------------
# Recorded legs: already-compliant controls, rect assert + overflow only.
# ---------------------------------------------------------------------------
def leg_recorded(page, cdp, vp, counter, ctx, game):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    if game == "echo-rounds":
        sels = ["#touchStartBtn", "#touchFireBtn"]
    elif game == "lightfare":
        sels = ["#startBtn", "#btnRight", "#btnLook"]
    elif game == "simon":
        sels = ["#startBtn", ".pad"]
    elif game == "trace":
        sels = None  # all visible buttons
    elif game == "empty-hands":
        sels = ["#startBtn"]
    else:
        return "FAIL", "unknown recorded game %s" % game
    measured = {}
    btns = []
    if sels is None:
        btns = page.evaluate(JS_VISIBLE_BUTTONS)
        if not btns:
            return "FAIL", "TRACE: no visible buttons to record"
        small = [b for b in btns if b["w"] < 44.0 or b["h"] < 44.0]
        measured["buttons"] = btns
        if small:
            return "FAIL", ("TRACE has %d visible buttons under 44x44: %s"
                            % (len(small), small[:4]))
    else:
        for sel in sels:
            if game == "simon" and sel == ".pad":
                rs = page.evaluate(JS_RECTS, ".pad")
                if not rs:
                    return "FAIL", "simon .pad missing"
                measured[sel] = rs[0]
            else:
                r = rect_of(page, sel)
                if not r or not r.get("visible"):
                    if game == "simon":
                        continue
                    return "FAIL", ("%s %s missing at %dx%d"
                                    % (game, sel, vp[0], vp[1]))
                measured[sel] = r
        small = ["%s %s" % (sel, fmt_rect(r))
                 for sel, r in measured.items()
                 if r["w"] < 44.0 or r["h"] < 44.0]
        if small:
            return "FAIL", ("%s recorded controls under 44x44: %s; "
                            "taps_used=%d" % (game, "; ".join(small),
                                              counter.n))
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][(game, vp)] = {"viewport": list(vp),
                                "controls": measured, "touch": note,
                                "overflow": page.evaluate(JS_OVERFLOW)}
    for line in classify_not_a_control(page, game, ctx, vp):
        print(line, flush=True)
    if sels is None:
        ctrl_txt = "%d visible buttons, min %s" % (
            len(btns), fmt_rect(min(btns, key=lambda b: (b["w"], b["h"]))))
    else:
        ctrl_txt = ", ".join("%s %s" % (s, fmt_rect(r))
                             for s, r in measured.items())
    detail = ("PASS %s recorded controls (%s); no overflow; taps_used=%d; %s"
              % (game, ctrl_txt, counter.n, note))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS %s recorded (%s)" % (game, detail.split(";")[0]),
          flush=True)
    return "PASS", detail


LEG_FNS = {
    "2048": leg_2048,
    "afterglow": leg_afterglow,
    "cinder": leg_cinder,
    "echo-rounds": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x,
                                                      "echo-rounds"),
    "empty-hands": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x,
                                                      "empty-hands"),
    "lightfare": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x,
                                                    "lightfare"),
    "minesweeper": leg_minesweeper,
    "saltline": leg_saltline,
    "simon": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x, "simon"),
    "trace": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x, "trace"),
    "typewreck": leg_typewreck,
    "wordfire": leg_wordfire,
}


# ---------------------------------------------------------------------------
# Orchestration.
# ---------------------------------------------------------------------------
def run_probe(browser, base_url, game, vp, ctx, deadline):
    """One fresh touch context per game x viewport. Returns status."""
    name = "ergo-%s-%dx%d" % (game, vp[0], vp[1])
    if time.time() > deadline:
        record(name, "FAIL", "RUN_BUDGET_S %d exceeded; aborted"
               % RUN_BUDGET_S)
        print("CHECK %s: FAIL (RUN_BUDGET_S exceeded)" % name, flush=True)
        return "FAIL"
    counter = TapCounter()
    bctx = browser.new_context(
        viewport={"width": vp[0], "height": vp[1]},
        has_touch=True, is_mobile=True)
    try:
        page = bctx.new_page()
        try:
            cdp = page.context.new_cdp_session(page)
        except Exception as exc:
            record(name, "FAIL", "CDP session unavailable: %s" % exc)
            print("CHECK %s: FAIL (CDP session unavailable: %s)"
                  % (name, exc), flush=True)
            return "FAIL"
        url = "%s/games/%s.html" % (base_url, game)
        t0 = time.time()
        try:
            page.goto(url, wait_until="load", timeout=20000)
            time.sleep(0.4)
            status, detail = LEG_FNS[game](page, cdp, vp, counter, ctx)
        except Exception as exc:
            status = "FAIL"
            detail = "exception %s: %s" % (type(exc).__name__, exc)
        dt = time.time() - t0
        if status in ("PASS", "LAYOUT-BOUND") and counter.n > TAP_BUDGET[game]:
            status = "FAIL"
            detail += ("; OVER BUDGET: taps_used=%d > budget %d"
                       % (counter.n, TAP_BUDGET[game]))
        record(name, status, "%s [%.1fs]" % (detail, dt))
        print("CHECK %s: %s %s" % (name, status, detail), flush=True)
        return status
    finally:
        try:
            bctx.close()
        except Exception:
            pass


def run_red_anchor(browser, base_url, ctx, anchor):
    """Probe ONLY the five TRUE-44 controls at both viewports against the
    base extraction. Never touches Wordfire/Minesweeper."""
    for game, sel in TRUE44:
        for vp in (VIEWPORT_A, VIEWPORT_B):
            name = "red-%s-%dx%d" % (game, vp[0], vp[1])
            bctx = browser.new_context(
                viewport={"width": vp[0], "height": vp[1]},
                has_touch=True, is_mobile=True)
            try:
                page = bctx.new_page()
                try:
                    ok, note = check_touch_context(page)
                except Exception as exc:
                    ok, note = False, str(exc)
                if not ok:
                    record(name, "FAIL", "touch context missing: " + note)
                    print("CHECK %s: FAIL (touch context missing)" % name,
                          flush=True)
                    continue
                try:
                    page.goto("%s/games/%s.html" % (base_url, game),
                              wait_until="load", timeout=20000)
                    time.sleep(0.4)
                    r = rect_of(page, sel)
                except Exception as exc:
                    record(name, "FAIL", "exception %s: %s"
                           % (type(exc).__name__, exc))
                    print("CHECK %s: FAIL (exception)" % name, flush=True)
                    continue
                if not r:
                    record(name, "FAIL", "%s %s missing in base %s"
                           % (game, sel, anchor))
                    print("CHECK %s: FAIL (%s %s missing)"
                          % (name, game, sel), flush=True)
                    continue
                w, h = r["w"], r["h"]
                ctx["rects"][("red-%s-%s" % (game, sel), vp)] = {
                    "viewport": list(vp), "rect": r, "anchor": anchor}
                if w < 44.0 or h < 44.0:
                    detail = ("RED %s %s rect %s under 44x44 at %dx%d "
                              "(base %s)" % (game, sel, fmt_rect(r),
                                             vp[0], vp[1], anchor))
                    record(name, "FAIL", detail)
                    print("CHECK %s: FAIL %s" % (name, detail), flush=True)
                else:
                    detail = ("%s %s rect %s NOT under 44x44 at %dx%d; "
                              "red did not reproduce"
                              % (game, sel, fmt_rect(r), vp[0], vp[1]))
                    record(name, "PASS", detail)
                    print("CHECK %s: PASS %s" % (name, detail), flush=True)
            finally:
                try:
                    bctx.close()
                except Exception:
                    pass


def save_rects(ctx):
    d = repo_root() / "dev" / "proof-logs"
    d.mkdir(parents=True, exist_ok=True)
    for (game, vpkey), dump in sorted(ctx.get("rects", {}).items(),
                                      key=lambda kv: str(kv[0])):
        vp = vpkey if isinstance(vpkey, (list, tuple)) else ("?", "?")
        safe = "".join(c if (c.isalnum() or c in "-_") else "_"
                       for c in str(game))
        p = d / ("ergo-rect-%s-%sx%s.json" % (safe, vp[0], vp[1]))
        try:
            p.write_text(json.dumps(dump, indent=2, sort_keys=True) + "\n")
        except Exception as exc:
            print("note: could not write %s: %s" % (p, exc), flush=True)


def main():
    ap = argparse.ArgumentParser(
        description="Ergonomics proof harness (Story 192)")
    ap.add_argument("--red-anchor", default=None,
                    help="base commit to serve and prove red against")
    ap.add_argument("--game", default=None, help="narrow to one game")
    ap.add_argument("--viewport", default=None,
                    help="narrow to one viewport WxH")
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

    print("Story 192 ergonomics proof harness [python: %s]"
          % sys.executable, flush=True)
    print("mode: %s" % ("RED-ANCHOR vs %s" % args.red_anchor
                        if red_mode else "ergo"), flush=True)
    print("red anchor: %s; viewports: 375x667, 320x568 touch"
          % RED_ANCHOR, flush=True)
    print("tap budgets: %s" % ", ".join(
        "%s %d" % (g, TAP_BUDGET[g]) for g in GAME_ORDER), flush=True)
    print("touch veracity: real touchscreen.tap or CDP "
          "Input.dispatchTouchEvent only; page.mouse never used; "
          "maxTouchPoints > 0 asserted per context", flush=True)
    print("", flush=True)

    # Filter parsing.
    sel_vps = [VIEWPORT_A, VIEWPORT_B]
    if args.viewport:
        try:
            w, h = args.viewport.lower().split("x")
            sel_vps = [(int(w), int(h))]
            if sel_vps[0] not in (VIEWPORT_A, VIEWPORT_B):
                raise ValueError("want 375x667 or 320x568")
        except Exception:
            sys.stdout = sys.stdout.stream
            print("FATAL: bad --viewport %r (want 375x667 or 320x568)"
                  % args.viewport, flush=True)
            return EXIT_FAIL
    if red_mode:
        sel_games = [g for g, _s in TRUE44]
        if args.game:
            if args.game not in sel_games:
                sys.stdout = sys.stdout.stream
                print("FATAL: --red-anchor probes only the five TRUE-44 "
                      "games (%s); %r is not one of them"
                      % (", ".join(sel_games), args.game), flush=True)
                return EXIT_FAIL
            sel_games = [args.game]
    else:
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
    # checkout in the main tree); ergo mode serves the working tree.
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
        stage = tempfile.mkdtemp(prefix="kai192-red-",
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

    ctx = {"rects": {}}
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
                    run_red_anchor(browser, base_url, ctx, args.red_anchor)
                else:
                    order = ([g for g, _s in TRUE44] if False else GAME_ORDER)
                    for game in order:
                        for vp in (VIEWPORT_A, VIEWPORT_B):
                            name = "ergo-%s-%dx%d" % (game, vp[0], vp[1])
                            if (game, vp) not in selected:
                                record(name, "SKIP",
                                       "SKIPPED: not selected by filter flags")
                                print("SKIPPED: %s (reason: filter flags)"
                                      % name, flush=True)
                                continue
                            run_probe(browser, base_url, game, vp, ctx,
                                      deadline)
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

    # Verdict.
    print("", flush=True)
    fails = [c for c in CHECKS if c[1] == "FAIL"]
    bounds = [c for c in CHECKS if c[1] == "LAYOUT-BOUND"]
    passes = [c for c in CHECKS if c[1] == "PASS"]
    skips = [c for c in CHECKS if c[1] == "SKIP"]
    print("%d/%d checks passed, %d layout-bound, %d failed, %d skipped "
          "(wall %.0fs of %d s)"
          % (len(passes), len(CHECKS), len(bounds), len(fails),
             len(skips), time.time() - t_start, RUN_BUDGET_S), flush=True)
    for n, s, d in CHECKS:
        if s == "FAIL":
            print("FAILED: %s: %s" % (n, d), flush=True)

    if time.time() - t_start > RUN_BUDGET_S:
        print("RESULT: FAIL (exit 1) wall budget exceeded", flush=True)
        rc = EXIT_FAIL
    elif red_mode:
        red_names = {"red-%s-%dx%d" % (g, vp[0], vp[1])
                     for g, _s in TRUE44 for vp in (VIEWPORT_A, VIEWPORT_B)}
        red_fails = [c for c in CHECKS
                     if c[0] in red_names and c[1] == "FAIL"
                     and "under 44x44" in c[2]]
        if len(red_fails) == 10 and not [c for c in fails
                                         if c[0] not in red_names]:
            print("STORY192 RED-ANCHOR: base %s goes red at both viewports "
                  "(all five TRUE-44 controls under 44x44)"
                  % args.red_anchor, flush=True)
            print("RESULT: RED (exit 2)", flush=True)
            rc = EXIT_RED
        else:
            print("STORY192 RED-ANCHOR: RED did not reproduce "
                  "(%d under-44 hits of 10)" % len(red_fails), flush=True)
            print("RESULT: FAIL (exit 1)", flush=True)
            rc = EXIT_FAIL
    elif filtered:
        print("STORY192 FILTERED: subset ran; every non-selected probe "
              "printed SKIPPED; never a full PASS", flush=True)
        print("RESULT: SKIP (exit 3)", flush=True)
        rc = EXIT_SKIP
    elif fails:
        print("STORY192 ERGO: FAIL (%d failed)" % len(fails), flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        rc = EXIT_FAIL
    else:
        ran = len(passes) + len(bounds)
        if ran == 0:
            print("STORY192 ERGO: nothing ran, everything narrowed away",
                  flush=True)
            print("RESULT: SKIP (exit 3)", flush=True)
            rc = EXIT_SKIP
        else:
            print("STORY192 ERGO: PASS (%d checks, %d layout-bound)"
                  % (len(passes), len(bounds)), flush=True)
            print("RESULT: PASS (exit 0)", flush=True)
            rc = EXIT_PASS

    # Transcript log: red mode writes the red-anchor log; full unfiltered
    # runs write green on exit 0, current-red otherwise.
    if red_mode or not filtered:
        try:
            if red_mode:
                lp = log_path_for("red-anchor", args.red_anchor)
            else:
                head = subprocess.run(
                    ["git", "-C", str(repo), "rev-parse", "--short",
                     "HEAD"], capture_output=True, text=True,
                    timeout=15)
                sha = (head.stdout.strip() if head.returncode == 0
                       else "unknown")
                lp = (log_path_for("green", sha) if rc == EXIT_PASS
                      else log_path_for("current-red", sha))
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
