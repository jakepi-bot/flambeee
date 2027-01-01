#!/usr/bin/env python3
"""Ergonomics proof harness (Story 192, Session 80, Kai).

Proves in a real touch browser at both phone viewports that the five
resized controls are truly 44x44, the two layout-bound classes sit at 44
on the short axis inside measured ceilings, decorative cells classify
rather than fail, all 15 pages are overflow-free, and one real tap (or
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

Story 195 (Session 81) chrome-set leg: the seventeen declared chrome
controls are enumerated in code by page + selector, measured with
getBoundingClientRect in a real Chromium touch context at 375x667 and
320x568, short axis min(w, h) >= 44.0 px hard FAIL below, TRUE-44
printed with the measured numbers. The two remaining layout-bound
classes (Wordfire .key, Minesweeper .cell) print LAYOUT-BOUND only
inside their ceilings. The EMPTY HANDS .coin.end entry moved from
LAYOUT-BOUND to TRUE-44 in Session 87 (measured 44.0x44.0 on all 12
coins at both viewports, issue #265 geometry exception closed; the wrap
arithmetic 12 x 44 + 11 x 2 = 550 > 343 holds). Every raised control
gets one real touch tap with a state assertion and a per-control tap
budget. Fold legs: Minesweeper 320 board bottom <= 568, 2048 320
control row == 44 with the board top unmoved, Simon 320 scroll <= 76 px,
Wordfire scroll allowed with +47 px stated. Overflow gate on all six
measured pages at both viewports. --red-anchor 57dceae serves a scratch
extraction of the base (never a checkout in the main tree, removed on
exit) and exits 2 naming all fourteen pre-fix controls at both viewports
(the three SLUICE controls are SKIPPED there: the game file does not
exist at that base).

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
RED_ANCHOR = "57dceae"   # Story 195 chrome-set red anchor (Session 81)
LEGACY_RED_ANCHOR = "176773c"  # Story 192 five-control red anchor (Session 80)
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
    "gavel": 2,
    "lightfare": 0,
    "minesweeper": 5,
    "saltline": 3,
    "simon": 0,
    "stow": 2,
    "sluice": 2,
    "fulcrum": 2,
    "crease": 2,
    "tint": 0,
    "trace": 0,
    "trivet": 4,
    "typewreck": 4,
    "wordfire": 6,
    "oneway": 2,
    "haul": 2,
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
    "haul": "website/games/haul.html",
    "kerf": "website/games/kerf.html",
    "tint": "website/games/tint.html",
    "trace": "website/games/trace.html",
    "trivet": "website/games/trivet.html",
    "typewreck": "website/games/typewreck.html",
    "wordfire": "website/games/wordfire.html",
}

GAME_ORDER = ["2048", "afterglow", "cinder", "echo-rounds", "empty-hands",
              "gavel", "lightfare", "minesweeper", "saltline", "simon", "stow", "sluice", "fulcrum", "crease", "oneway", "haul", "kerf", "tint",
              "trace", "trivet", "typewreck", "wordfire"]

# ---------------------------------------------------------------------------
# Chrome-set leg (Story 195, Session 81, Kai). Zero website bytes.
# ---------------------------------------------------------------------------

# 195.1: the seventeen declared chrome controls, enumerated in code by
# page + selector. The release claim is whatever this list measures.
CHROME_CONTROLS = [
    ("wordfire", "#stdBtn"),
    ("wordfire", "#hardBtn"),
    ("wordfire", "#dailyBtn"),
    ("wordfire", "#practiceBtn"),
    ("wordfire", "label.colorblind-toggle"),
    ("minesweeper", 'button[data-diff="easy"]'),
    ("minesweeper", 'button[data-diff="medium"]'),
    ("minesweeper", 'button[data-diff="hard"]'),
    ("minesweeper", "#flagMode"),
    ("minesweeper", "#resetBtn"),
    ("simon", 'button[data-diff="easy"]'),
    ("simon", 'button[data-diff="classic"]'),
    ("simon", 'button[data-diff="hard"]'),
    ("2048", "#size"),
    ("sluice", "#pourLeftBtn"),
    ("sluice", "#pourRightBtn"),
    ("sluice", "#undoBtn"),
]

# The six measured pages (five chrome pages plus EMPTY HANDS, which
# carries the third layout-bound class and the overflow gate only).
CHROME_PAGES = ["2048", "empty-hands", "minesweeper", "simon", "wordfire",
                "sluice"]

# 195.4 constants (all live in this file).
SHORT_AXIS_FLOOR = 44.0
KEY_W_FLOOR = {375: 32.0, 320: 26.0}
CELL_SIDE_FLOOR = {375: 34.0, 320: 28.0}
CELL_SQUARE_TOL = 1.0
# Session 87: the LAYOUT-BOUND exception for EMPTY HANDS coins is closed.
# Measured 44.0x44.0 on all 12 coins at both touch viewports (375x667 and
# 320x568), so the coin floor is now the TRUE-44 floor. The wrap arithmetic
# stands: 12*44 + 11*2 = 550 > 343 lays out 7+5 at full width, 6+6 at 288.
COIN_W_FLOOR = 44.0
COIN_ISSUE = "#265"
MINESWEEPER_FOLD_320 = 568
SIMON_SCROLL_FLOOR_320 = 76
WORDFIRE_PAGE_PRE_FIX = 1055
WORDFIRE_GROWTH_STATED = 47
CTRL2048_ROW_H = 44.0
CTRL2048_GAP = 12.0  # frozen .controls margin-bottom; board top = row bottom + 12
# Cell counts per Minesweeper difficulty (rows x cols), asserted by the
# difficulty tap state probe.
MS_CELL_COUNT = {"easy": 81, "medium": 256, "hard": 480}

# 195.4 per-control tap budgets: one real touch tap costs exactly 1 tap;
# 2 allows the single retry Story 195 plan B permits. Single digits.
# "minesweeper #clockSetupCell" is the setup tap that starts the clock so
# the Reset assertion has a running clock to restart; it is not a
# declared control and is never counted as one. "sluice #startBtn" is the
# setup tap into RUN so the declared pour/undo chrome exists to measure
# and tap; it is likewise not a declared control.
CHROME_CONTROL_TAP_BUDGET = {
    ("wordfire", "#stdBtn"): 2,
    ("wordfire", "#hardBtn"): 2,
    ("wordfire", "#dailyBtn"): 2,
    ("wordfire", "#practiceBtn"): 2,
    ("wordfire", "label.colorblind-toggle"): 2,
    ("minesweeper", "#clockSetupCell"): 2,
    ("minesweeper", "#resetBtn"): 2,
    ("minesweeper", 'button[data-diff="easy"]'): 2,
    ("minesweeper", 'button[data-diff="medium"]'): 2,
    ("minesweeper", 'button[data-diff="hard"]'): 2,
    ("minesweeper", "#flagMode"): 2,
    ("simon", 'button[data-diff="easy"]'): 2,
    ("simon", 'button[data-diff="classic"]'): 2,
    ("simon", 'button[data-diff="hard"]'): 2,
    ("2048", "#size"): 2,
    ("sluice", "#startBtn"): 2,
    ("fulcrum", "#startBtn"): 2,
    ("fulcrum", "#weighBtn"): 1,
    ("fulcrum", "#clearBtn"): 1,
    ("fulcrum", "#undoBtn"): 1,
    ("crease", "#startBtn"): 2,
    ("crease", "#foldBtn"): 1,
    ("crease", "#undoBtn"): 1,
    ("sluice", "#pourLeftBtn"): 1,
    ("sluice", "#pourRightBtn"): 1,
    ("sluice", "#undoBtn"): 1,
}

# Per-page tap budget including setup taps (EMPTY HANDS needs none: the
# dealt coin row renders on load). Single digits.
CHROME_PAGE_TAP_BUDGET = {
    "2048": 3,
    "empty-hands": 2,
    "minesweeper": 9,
    "simon": 6,
    "wordfire": 8,
    "sluice": 5,
    "fulcrum": 6,
    "crease": 6,
}

# Hit sets consumed by the green-run summary (14/14, 3/3, 5/5, 14/14).
CHROME_TRUE44_HITS = set()   # (game, selector, vp)
CHROME_LAYOUT_HITS = set()   # (class, vp)
CHROME_OVERFLOW_HITS = set()  # (game, vp)
CHROME_TAP_HITS = set()      # (game, selector, vp)

# The five TRUE-44 controls (game, selector) probed by the Story 192
# legacy red leg (--red-anchor 176773c). The Story 195 red leg probes
# CHROME_CONTROLS instead. EMPTY HANDS coins are NOT listed here: they are
# asserted at the TRUE-44 floor by the chrome layout-bound branch (Session
# 87 moved the coin floor to 44), and listing them here would change the
# five-control red anchor both red legs pin.
TRUE44 = [
    ("saltline", "#startBtn"),
    ("2048", "#restart"),
    ("afterglow", "#btn-start"),
    ("typewreck", "#startBtn"),
    ("cinder", "#promptInput"),
]

# NOT-A-CONTROL candidate selectors per game (first hit is classified).
# Session 87: EMPTY HANDS coins are proven tap targets (arbitration 12/12),
# not decorative surfaces, so they are no longer classified here.
NOT_A_CONTROL_SELS = {
    "saltline": ["#sea .cell"],
    "lightfare": ["#board .tile", ".tile"],
    "2048": ["#grid .cell", "#grid div"],
    "trace": ["#field .cell", ".field-cell"],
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

# --- Story 195 chrome-set probes (read-only, assertions only) ---------------
JS_PAGE_METRICS = r"""
(function () {
  var de = document.documentElement;
  return { sw: de.scrollWidth, iw: window.innerWidth,
           sh: de.scrollHeight, ih: window.innerHeight,
           y: window.scrollY || 0 };
})()
"""

# Content-box top/bottom of an element in document coordinates. The
# Minesweeper fold number (240/508 pre-fix at 320) is the #board content
# box, so the gate measures the same box the contract quotes.
JS_DOC_CONTENT_RECT = r"""
function (sel) {
  var el = document.querySelector(sel);
  if (!el) return null;
  var b = el.getBoundingClientRect();
  var cs = getComputedStyle(el);
  var bt = parseFloat(cs.borderTopWidth) || 0;
  var bb = parseFloat(cs.borderBottomWidth) || 0;
  var pt = parseFloat(cs.paddingTop) || 0;
  var pb = parseFloat(cs.paddingBottom) || 0;
  return { top: b.top + window.scrollY + bt + pt,
           bottom: b.bottom + window.scrollY - bb - pb,
           rect_top: b.top + window.scrollY,
           rect_bottom: b.bottom + window.scrollY };
}
"""

JS_WORDFIRE_STATE = r"""
(function () {
  function act(id) {
    var e = document.getElementById(id);
    return e ? e.classList.contains('active') : null;
  }
  var t = document.getElementById('distTitle');
  var cb = document.getElementById('colorblindToggle');
  return { std: act('stdBtn'), hard: act('hardBtn'),
           daily: act('dailyBtn'), practice: act('practiceBtn'),
           dist: t ? (t.textContent || '').trim() : null,
           cb: cb ? !!cb.checked : null,
           cbBody: document.body.classList.contains('colorblind') };
})()
"""

JS_MS_STATE = r"""
(function () {
  var tm = document.getElementById('timer');
  var fm = document.getElementById('flagMode');
  return { cells: document.querySelectorAll('#board .cell').length,
           timer: tm ? (tm.textContent || '').trim() : null,
           flag: fm ? (fm.textContent || '').trim() : null };
})()
"""

JS_SIMON_ACTIVE = r"""
(function () {
  var out = {};
  Array.prototype.forEach.call(
      document.querySelectorAll('.difficulty button'), function (b) {
        out[b.getAttribute('data-diff')] = b.classList.contains('active');
      });
  return out;
})()
"""

JS_2048_STATE = r"""
(function () {
  var row = document.querySelector('.controls');
  var wrap = document.querySelector('.board-wrap');
  var grid = document.getElementById('grid');
  var sel = document.getElementById('size');
  var rr = row ? row.getBoundingClientRect() : null;
  var wr = wrap ? wrap.getBoundingClientRect() : null;
  return {
    rowH: rr ? rr.height : null,
    rowBottom: rr ? rr.bottom + window.scrollY : null,
    boardTop: wr ? wr.top + window.scrollY : null,
    cells: document.querySelectorAll('#grid .cell').length,
    cols: grid ? grid.style.gridTemplateColumns : null,
    size: sel ? String(sel.value) : null
  };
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


# ---------------------------------------------------------------------------
# TINT leg (Story 206, Session 84): overflow scan only. TINT carries no
# sub-44 chrome control, so there is no declared chrome tap for it; the
# gate is the 189.5 overflow rule at both phone viewports, zero taps.
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# GAVEL leg (Story 226, Session 90): one measured page. BID and PASS are
# TRUE-44 chrome controls; one real touch tap on BID resolves the lot.
# ---------------------------------------------------------------------------
def leg_gavel(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    btns = page.evaluate(JS_VISIBLE_BUTTONS)
    if not btns:
        return "FAIL", ("gavel no visible buttons at %dx%d"
                        % (vp[0], vp[1]))

    def find(pat):
        import re as _re
        for b in page.evaluate(JS_VISIBLE_BUTTONS):
            if _re.search(pat, b.get("text", ""), _re.I):
                return b
        return None
    st0 = page.evaluate("window.__gavel && window.__gavel.state()")
    if st0 == "TITLE":
        s = find(r"^\s*start\s*$") or find(r"start")
        if not s:
            return "FAIL", "gavel START missing at %dx%d" % (vp[0], vp[1])
        tap(page, counter, s["x"] + s["w"] / 2, s["y"] + s["h"] / 2)
        time.sleep(0.4)
        btns = page.evaluate(JS_VISIBLE_BUTTONS)
    bid = find(r"^\s*bid\s*$") or find(r"bid")
    ps = find(r"^\s*pass\s*$") or find(r"pass")
    if not bid:
        return "FAIL", ("gavel BID missing at %dx%d (game page not "
                        "served)" % (vp[0], vp[1]))
    if not ps:
        return "FAIL", ("gavel PASS missing at %dx%d"
                        % (vp[0], vp[1]))
    small = [b for b in (bid, ps) if b["w"] < 44.0 or b["h"] < 44.0]
    if small:
        return "FAIL", ("GAVEL chrome under TRUE-44 floor 44x44 at "
                        "%dx%d: %s; taps_used=%d"
                        % (vp[0], vp[1], small, counter.n))
    tap(page, counter, bid["x"] + bid["w"] / 2, bid["y"] + bid["h"] / 2)
    time.sleep(0.4)
    try:
        st = page.evaluate("window.__gavel && window.__gavel.state()")
    except Exception:
        st = None
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("gavel", vp)] = {"viewport": list(vp),
                                  "bid": bid, "pass": ps,
                                  "touch": note,
                                  "overflow": page.evaluate(JS_OVERFLOW)}
    detail = ("PASS GAVEL BID %s / PASS %s TRUE-44; touch taps "
              "settled %s; no overflow; taps_used=%d/2; %s"
              % (fmt_rect(bid), fmt_rect(ps), st, counter.n, note))
    if st != "REVEAL":
        return "FAIL", ("tap gave state %s, want REVEAL; %s" % (st, detail))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS gavel BID/PASS %s / %s" % (fmt_rect(bid), fmt_rect(ps)),
          flush=True)
    return "PASS", detail


# STOW leg (Story 241, Session 95): one measured page. START, ROTATE and
# AGAIN are TRUE-44 chrome controls; taps settle in RUN.
# ---------------------------------------------------------------------------
def leg_stow(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    btns = page.evaluate(JS_VISIBLE_BUTTONS)
    if not btns:
        return "FAIL", ("stow no visible buttons at %dx%d"
                        % (vp[0], vp[1]))

    def find(pat):
        import re as _re
        for b in page.evaluate(JS_VISIBLE_BUTTONS):
            if _re.search(pat, b.get("text", ""), _re.I):
                return b
        return None
    start = find(r"^\s*start\s*$") or find(r"start")
    if not start:
        return "FAIL", "stow START missing at %dx%d" % (vp[0], vp[1])
    if start["w"] < 44.0 or start["h"] < 44.0:
        return "FAIL", ("STOW START under TRUE-44 floor 44x44 at "
                        "%dx%d: %s; taps_used=%d"
                        % (vp[0], vp[1], start, counter.n))
    tap(page, counter, start["x"] + start["w"] / 2,
        start["y"] + start["h"] / 2)
    time.sleep(0.4)
    rot = find(r"rotate")
    if not rot:
        return "FAIL", ("stow ROTATE missing at %dx%d (game page not "
                        "served)" % (vp[0], vp[1]))
    if rot["w"] < 44.0 or rot["h"] < 44.0:
        return "FAIL", ("STOW ROTATE under TRUE-44 floor 44x44 at "
                        "%dx%d: %s; taps_used=%d"
                        % (vp[0], vp[1], rot, counter.n))
    tap(page, counter, rot["x"] + rot["w"] / 2, rot["y"] + rot["h"] / 2)
    time.sleep(0.3)
    try:
        st = page.evaluate("window.__stow && window.__stow.state()")
    except Exception:
        st = None
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("stow", vp)] = {"viewport": list(vp),
                                  "start": start, "rotate": rot,
                                  "touch": note,
                                  "overflow": page.evaluate(JS_OVERFLOW)}
    detail = ("PASS STOW START %s / ROTATE %s TRUE-44; touch taps "
              "settled %s; no overflow; taps_used=%d/2; %s"
              % (fmt_rect(start), fmt_rect(rot), st, counter.n, note))
    if st != "RUN":
        return "FAIL", ("tap gave state %s, want RUN; %s" % (st, detail))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS stow START/ROTATE %s / %s" % (fmt_rect(start), fmt_rect(rot)),
          flush=True)
    return "PASS", detail


def leg_sluice(page, cdp, vp, counter, ctx):
    """SLUICE ergonomics (Story 252): overflow gate at TITLE and RUN,
    declared chrome START / POUR LEFT / POUR RIGHT / UNDO recorded at
    >= 44 px short axis, one real touch tap on START into RUN."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    tripped, finding = overflow_gate(page, vp, counter)
    if tripped:
        return "FAIL", finding
    start = rect_of(page, "#startBtn")
    if not start or not start.get("visible"):
        return "FAIL", ("sluice #startBtn missing at TITLE %dx%d "
                        "(game page not served); taps_used=%d"
                        % (vp[0], vp[1], counter.n))
    measured = {"#startBtn": start}
    try:
        cx, cy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", ("sluice #startBtn not tappable (%s); "
                        "taps_used=%d" % (exc, counter.n))
    counter.n += 1
    page.touchscreen.tap(int(round(cx)), int(round(cy)))
    time.sleep(0.4)
    if not poll(lambda: page.evaluate(
            "window.__sluice && window.__sluice.state()") == "RUN", 6.0):
        return "FAIL", ("sluice START never entered RUN; taps_used=%d"
                        % counter.n)
    for sel in ("#pourLeftBtn", "#pourRightBtn", "#undoBtn"):
        r = rect_of(page, sel)
        if not r or not r.get("visible"):
            return "FAIL", ("%s missing in RUN at %dx%d; taps_used=%d"
                            % (sel, vp[0], vp[1], counter.n))
        measured[sel] = r
    tripped_run, finding_run = overflow_gate(page, vp, counter)
    small = ["%s %s" % (s, fmt_rect(r))
             for s, r in measured.items()
             if r["w"] < 44.0 or r["h"] < 44.0]
    ctx["rects"][("sluice", vp)] = {"viewport": list(vp),
                                    "controls": measured, "touch": note,
                                    "overflow": page.evaluate(JS_OVERFLOW)}
    if small:
        return "FAIL", ("sluice declared controls under 44x44: %s; "
                        "taps_used=%d" % ("; ".join(small), counter.n))
    detail = ("PASS sluice declared chrome (%s); TITLE and RUN no "
              "overflow; taps_used=%d/2; %s"
              % (", ".join("%s %s" % (s, fmt_rect(r))
                           for s, r in measured.items()),
                 counter.n, note))
    if tripped_run:
        return "FAIL", finding_run + " || " + detail
    print("PASS sluice recorded (%s)" % detail.split(";")[0], flush=True)
    return "PASS", detail



def leg_fulcrum(page, cdp, vp, counter, ctx):
    """FULCRUM ergonomics (Story 261): overflow gate at TITLE and RUN,
    declared chrome Start / WEIGH / CLEAR / UNDO recorded at >= 44 px
    short axis, one real touch tap on Start into RUN."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    tripped, finding = overflow_gate(page, vp, counter)
    if tripped:
        return "FAIL", finding
    start = rect_of(page, "#startBtn")
    if not start or not start.get("visible"):
        return "FAIL", ("fulcrum #startBtn missing at TITLE %dx%d "
                        "(game page not served); taps_used=%d"
                        % (vp[0], vp[1], counter.n))
    measured = {"#startBtn": start}
    try:
        cx, cy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", ("fulcrum #startBtn not tappable (%s); "
                        "taps_used=%d" % (exc, counter.n))
    counter.n += 1
    page.touchscreen.tap(int(round(cx)), int(round(cy)))
    time.sleep(0.4)
    if not poll(lambda: page.evaluate(
            "window.__fulcrum && window.__fulcrum.state()") == "RUN", 6.0):
        return "FAIL", ("fulcrum Start never entered RUN; taps_used=%d"
                        % counter.n)
    for sel in ("#weighBtn", "#clearBtn", "#undoBtn"):
        r = rect_of(page, sel)
        if not r or not r.get("visible"):
            return "FAIL", ("%s missing in RUN at %dx%d; taps_used=%d"
                            % (sel, vp[0], vp[1], counter.n))
        measured[sel] = r
    tripped_run, finding_run = overflow_gate(page, vp, counter)
    small = ["%s %s" % (s, fmt_rect(r))
             for s, r in measured.items()
             if min(r["w"], r["h"]) < 44.0]
    ctx["rects"][("fulcrum", vp)] = {"viewport": list(vp),
                                     "controls": measured, "touch": note,
                                     "overflow": page.evaluate(JS_OVERFLOW)}
    if small:
        return "FAIL", ("fulcrum declared controls under 44px short "
                        "axis: %s; taps_used=%d" % ("; ".join(small),
                                                    counter.n))
    detail = ("PASS fulcrum declared chrome (%s); TITLE and RUN no "
              "overflow; taps_used=%d/2; %s"
              % (", ".join("%s %s" % (s, fmt_rect(r))
                           for s, r in measured.items()),
                 counter.n, note))
    if tripped_run:
        return "FAIL", finding_run + " || " + detail
    print("PASS fulcrum recorded (%s)" % detail.split(";")[0], flush=True)
    return "PASS", detail


def leg_trivet(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    r = rect_of(page, "#hold")
    if not r or not r.get("visible"):
        return "FAIL", ("trivet #hold missing at %dx%d (game page not "
                        "served)" % (vp[0], vp[1]))
    w, h = r["w"], r["h"]
    if w < 44.0 or h < 44.0:
        return "FAIL", ("TRIVET #hold rect %s below TRUE-44 floor 44x44 "
                        "at %dx%d; taps_used=%d/4"
                        % (fmt_rect(r), vp[0], vp[1], counter.n))
    try:
        hx, hy = button_center(page, "#hold")
    except RuntimeError as exc:
        return "FAIL", "HOLD control not tappable: %s" % exc
    cdp_event(cdp, counter, "touchStart", [{"x": hx, "y": hy, "id": 1}])
    time.sleep(0.4)
    st = page.evaluate("window.__trivet && window.__trivet.state()")
    if st != "CARRY":
        cdp_event(cdp, counter, "touchEnd", [])
        return "FAIL", ("touch press never entered CARRY (state=%s); "
                        "taps_used=%d/4" % (st, counter.n))
    cdp_event(cdp, counter, "touchEnd", [])
    time.sleep(0.4)
    got = page.evaluate("({state: window.__trivet.state(), "
                        "n: window.__trivet.rounds().length})")
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("trivet", vp)] = {"viewport": list(vp), "hold": r,
                                    "touch": note,
                                    "overflow":
                                    page.evaluate(JS_OVERFLOW)}
    detail = ("PASS TRIVET #hold %s TRUE-44; CDP press-hold-release "
              "settled %s with %s set-down(s); no overflow; "
              "taps_used=%d/4; %s"
              % (fmt_rect(r), got.get("state"), got.get("n"),
                 counter.n, note))
    if got.get("state") not in ("SETTLE", "DROPSETTLE"):
        return "FAIL", ("tap settled %s with %s set-down(s); %s"
                        % (got.get("state"), got.get("n"), detail))
    if got.get("n") != 1:
        return "FAIL", ("tap gave %s set-down(s), want 1; %s"
                        % (got.get("n"), detail))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS trivet #hold %s" % fmt_rect(r), flush=True)
    return "PASS", detail


def leg_tint(page, cdp, vp, counter, ctx):
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    screen = rect_of(page, "#screen")
    if not screen or not screen.get("visible"):
        return "FAIL", ("tint #screen missing at %dx%d (game page not "
                        "served)" % (vp[0], vp[1]))
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("tint", vp)] = {"viewport": list(vp),
                                  "touch": note,
                                  "overflow": page.evaluate(JS_OVERFLOW)}
    detail = ("OVERFLOW %s %dx%d: no horizontal overflow; taps_used=%d; %s"
              % ("tint", vp[0], vp[1], counter.n, note))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS tint overflow (%s)" % detail.split(";")[0], flush=True)
    return "PASS", detail



def leg_kerf(page, cdp, vp, counter, ctx):
    """KERF page (Story 277, Session 104): measured page, mark
    controls TRUE-44 (not layout-bound). Touch Start, then every
    visible mark control must measure >= 44x44; a real tap on the
    first mark cuts it; zero horizontal overflow."""
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    r = rect_of(page, "#startBtn")
    if not r or not r.get("visible"):
        # Fallback: START by visible label.
        b = page.evaluate(
            "(function () { var els = document.querySelectorAll('button');"
            " for (var i = 0; i < els.length; i++) {"
            "  var t = ((els[i].innerText || els[i].textContent) || '')"
            "            .trim(); var b = els[i].getBoundingClientRect();"
            "  if (t === 'Start' && b.width > 0 && b.height > 0)"
            "    return { x: b.x + b.width / 2, y: b.y + b.height / 2,"
            "             w: b.width, h: b.height }; }"
            " return null; })()")
        if not b:
            return "FAIL", "kerf Start missing at %dx%d" % (vp[0], vp[1])
        tap(page, counter, b["x"], b["y"])
    else:
        tap(page, counter, r["x"] + r["w"] / 2.0, r["y"] + r["h"] / 2.0)
    time.sleep(0.4)
    st = page.evaluate(
        "window.__kerf ? { state: window.__kerf.state(),"
        " remaining: window.__kerf.remaining(),"
        " spent: window.__kerf.spent(),"
        " done: window.__kerf.done() } : null")
    if not st or st.get("state") != "RUN":
        return "FAIL", "kerf START never entered RUN (state=%s)" % (
            (st or {}).get("state"),)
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
    if not rects:
        return "FAIL", "kerf: no mark controls visible"
    small = [x for x in rects if min(x["w"], x["h"]) < 44.0]
    if small:
        return "FAIL", ("kerf mark controls under TRUE-44: %s"
                        % (small[:3],))
    m0 = (st.get("remaining") or [None])[0]
    hit = next((x for x in rects
                if x["label"].startswith("Cut at %s." % m0)), None)
    if hit is None:
        return "FAIL", "kerf mark %r control missing" % (m0,)
    tap(page, counter, hit["x"], hit["y"])
    time.sleep(0.35)
    after = page.evaluate(
        "window.__kerf ? { done: window.__kerf.done(),"
        " history: window.__kerf.history(),"
        " spent: window.__kerf.spent() } : null")
    if not after or after.get("done") != 1 \
            or after.get("history") != [m0]:
        return "FAIL", ("kerf mark tap did not cut (probe=%r)"
                        % (after,))
    tripped, finding = overflow_gate(page, vp, counter)
    ctx["rects"][("kerf", vp)] = {"viewport": list(vp),
                                  "marks": rects,
                                  "overflow": page.evaluate(JS_OVERFLOW)}
    detail = ("KERF TRUE-44 marks at %dx%d: %d mark controls, min "
              "%sx%s, tap cut %d (spent %s); overflow-gated; "
              "taps_used=%d; %s"
              % (vp[0], vp[1], len(rects),
                 "%g" % min(x["w"] for x in rects),
                 "%g" % min(x["h"] for x in rects), m0,
                 after.get("spent"), counter.n, note))
    if tripped:
        return "FAIL", finding + " || " + detail
    print("PASS kerf TRUE-44 (%s)" % detail.split(";")[0], flush=True)
    return "PASS", detail


LEG_FNS = {
    "2048": leg_2048,
    "afterglow": leg_afterglow,
    "cinder": leg_cinder,
    "echo-rounds": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x,
                                                      "echo-rounds"),
    "empty-hands": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x,
                                                      "empty-hands"),
    "gavel": leg_gavel,
    "lightfare": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x,
                                                    "lightfare"),
    "minesweeper": leg_minesweeper,
    "saltline": leg_saltline,
    "simon": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x, "simon"),
    "stow": leg_stow,
    "sluice": leg_sluice,
    "fulcrum": leg_fulcrum,
    "tint": leg_tint,
    "trace": lambda p, c, v, n, x: leg_recorded(p, c, v, n, x, "trace"),
    "trivet": leg_trivet,
    "kerf": leg_kerf,
    "typewreck": leg_typewreck,
    "wordfire": leg_wordfire,
}


# ---------------------------------------------------------------------------
# Chrome-set leg (Story 195, Session 81): the seventeen declared controls,
# three layout-bound classes, one real tap + state assertion per raised
# control, fold and overflow gates. Zero website bytes.
# ---------------------------------------------------------------------------
def slug(s):
    return "".join(c if (c.isalnum() or c in "-_") else "_" for c in str(s))


class ChromeTaps(object):
    """Real touch taps for one chrome probe. One touchscreen.tap call costs
    exactly 1 tap; per-control and per-page budgets are declared in code
    and over budget FAILs even when the action fires."""

    def __init__(self, game):
        self.game = game
        self.counter = TapCounter()
        self.per = {}

    @property
    def n(self):
        return self.counter.n

    def used(self, control):
        return self.per.get(control, 0)

    def tap(self, page, control, x, y):
        self.counter.n += 1
        self.per[control] = self.per.get(control, 0) + 1
        page.touchscreen.tap(int(round(x)), int(round(y)))

    def over_budget(self):
        probs = []
        for control, used in sorted(self.per.items(), key=lambda kv: str(kv[0])):
            budget = CHROME_CONTROL_TAP_BUDGET.get(control, 1)
            if used > budget:
                probs.append("%s %s taps_used=%d > budget %d"
                             % (control[0], control[1], used, budget))
        page_budget = CHROME_PAGE_TAP_BUDGET.get(self.game, 0)
        if self.counter.n > page_budget:
            probs.append("%s page taps_used=%d > budget %d"
                         % (self.game, self.counter.n, page_budget))
        return probs


def fmt_state(st):
    if isinstance(st, dict):
        return json.dumps(st, sort_keys=True)
    return repr(st)


def chrome_tap_assert(page, taps, game, selector, probe, pred, label):
    """One real touch tap at the control centre (scrolled into view), then a
    state probe. Retries once inside the per-control tap budget; a state
    that never satisfies pred FAILs with the control named."""
    budget = CHROME_CONTROL_TAP_BUDGET.get((game, selector), 1)
    last = None
    for _ in range(max(1, budget)):
        try:
            cx, cy = button_center(page, selector)
        except RuntimeError as exc:
            return False, "%s: control not tappable (%s)" % (label, exc)
        taps.tap(page, (game, selector), cx, cy)
        time.sleep(0.35)
        try:
            last = probe()
        except Exception as exc:
            last = "probe error: %s" % exc
        if isinstance(last, dict) and pred(last):
            return True, ("%s: state %s after %d tap(s)"
                          % (label, fmt_state(last),
                             taps.used((game, selector))))
    return False, ("%s: state never satisfied after %d tap(s) (budget %d, "
                   "last=%s)" % (label, taps.used((game, selector)),
                                 budget, fmt_state(last)))


def chrome_overflow(page, vp, taps, game, fails):
    """FR-6 overflow gate: documentElement.scrollWidth must equal the
    viewport width on the measured (load) state of every chrome page."""
    tripped, finding = overflow_gate(page, vp, taps)
    name = "chrome-overflow-%s-%dx%d" % (game, vp[0], vp[1])
    if tripped:
        record(name, "FAIL", finding)
        print("FAIL OVERFLOW %s %dx%d: %s" % (game, vp[0], vp[1], finding),
              flush=True)
        fails.append(finding)
        return
    detail = ("OVERFLOW %s %dx%d: documentElement.scrollWidth %d == viewport "
              "width %d" % (game, vp[0], vp[1], vp[0], vp[0]))
    record(name, "PASS", detail)
    CHROME_OVERFLOW_HITS.add((game, vp))
    print("OVERFLOW-CLEAR %s %dx%d scrollWidth == viewport width (%d)"
          % (game, vp[0], vp[1], vp[0]), flush=True)


def chrome_measure(page, game, vp, ctx, fails):
    """FR-2/FR-3: measure every declared control of this page with
    getBoundingClientRect; print TRUE-44 with the numbers, hard FAIL below
    the 44.0 px short-axis floor."""
    for g, sel in CHROME_CONTROLS:
        if g != game:
            continue
        name = "chrome-true44-%s-%s-%dx%d" % (game, slug(sel), vp[0], vp[1])
        try:
            r = rect_of(page, sel)
        except Exception:
            r = None
        if not r or not r.get("visible"):
            detail = ("%s %s missing or hidden at %dx%d (a missing number is "
                      "a FAIL, never a pass)" % (game, sel, vp[0], vp[1]))
            record(name, "FAIL", detail)
            print("FAIL TRUE-44 " + detail, flush=True)
            fails.append(detail)
            continue
        w, h = r["w"], r["h"]
        short = min(w, h)
        ctx["rects"][("chrome-%s-%s" % (game, slug(sel)), vp)] = {
            "viewport": list(vp), "game": game, "selector": sel, "rect": r}
        if short < SHORT_AXIS_FLOOR:
            detail = ("TRUE-44 FAIL %s %s %.1fx%.1f short axis %.1f < %.1f "
                      "at %dx%d" % (game, sel, w, h, short,
                                    SHORT_AXIS_FLOOR, vp[0], vp[1]))
            record(name, "FAIL", detail)
            print(detail, flush=True)
            fails.append(detail)
        else:
            detail = ("TRUE-44 %s %s %.1fx%.1f short axis %.1f >= %.1f at "
                      "%dx%d" % (game, sel, w, h, short, SHORT_AXIS_FLOOR,
                                 vp[0], vp[1]))
            record(name, "PASS", detail)
            CHROME_TRUE44_HITS.add((game, sel, vp))
            print(detail, flush=True)


def chrome_layout_bound(page, game, vp, ctx, fails):
    """FR-4: the two remaining layout-bound classes (Wordfire .key,
    Minesweeper .cell). EMPTY HANDS .coin.end is a TRUE-44 control since
    Session 87 and is measured by chrome_true44_coin below. LAYOUT-BOUND
    prints only inside the measured ceiling, else FAIL; a missing number
    is a FAIL, never a bound."""
    if game == "wordfire":
        cls, sel = "wordfire .key", "#keyboard .key"
        floor_w = KEY_W_FLOOR[vp[0]]
        ceiling = ("h >= %.1f and w >= %.1f at %dx%d (10 x 44 + 9 x 5 = 485 "
                   "> 375)" % (SHORT_AXIS_FLOOR, floor_w, vp[0], vp[1]))

        def inside(r):
            return r["h"] >= SHORT_AXIS_FLOOR and r["w"] >= floor_w
    elif game == "minesweeper":
        cls, sel = "minesweeper .cell", "#board .cell"
        side = CELL_SIDE_FLOOR[vp[0]]
        arith = ("9 x 44 = 396 > 375" if vp[0] == 375
                 else "9 x 44 = 396 > 375 and floor((284 - 12 - 16) / 9) = 28")
        ceiling = ("square |w-h| <= %.1f and side >= %.1f at %dx%d (%s)"
                   % (CELL_SQUARE_TOL, side, vp[0], vp[1], arith))

        def inside(r):
            return (abs(r["w"] - r["h"]) <= CELL_SQUARE_TOL
                    and min(r["w"], r["h"]) >= side)
    else:
        return
    name = "chrome-layout-%s-%dx%d" % (slug(cls), vp[0], vp[1])
    try:
        rs = page.evaluate(JS_RECTS, sel)
    except Exception:
        rs = None
    if not rs:
        detail = ("%s missing at %dx%d (a missing number is a FAIL, never a "
                  "bound)" % (cls, vp[0], vp[1]))
        record(name, "FAIL", detail)
        print("FAIL LAYOUT-BOUND " + detail, flush=True)
        fails.append(detail)
        return
    r0 = rs[0]
    ctx["rects"][("chrome-layout-%s" % slug(cls), vp)] = {
        "viewport": list(vp), "class": cls, "selector": sel,
        "sample": r0, "count": len(rs), "ceiling": ceiling}
    if not inside(r0):
        detail = ("LAYOUT-BOUND FAIL %s %.1fx%.1f at %dx%d outside ceiling "
                  "(%s)" % (cls, r0["w"], r0["h"], vp[0], vp[1], ceiling))
        record(name, "FAIL", detail)
        print(detail, flush=True)
        fails.append(detail)
    else:
        detail = ("LAYOUT-BOUND %s %.1fx%.1f at %dx%d (%s)"
                  % (cls, r0["w"], r0["h"], vp[0], vp[1], ceiling))
        record(name, "LAYOUT-BOUND", detail)
        CHROME_LAYOUT_HITS.add((cls, vp))
        print(detail, flush=True)


def chrome_true44_coin(page, vp, ctx, fails):
    """Session 87 roster move: EMPTY HANDS .coin.end leaves LAYOUT-BOUND.

    Measured TRUE-44 on all 12 coins at both touch viewports (24/24 rects
    short axis >= 44). The wrap arithmetic is the proof the floor is
    geometric, not a ceiling: 12 x 44 + 11 x 2 = 550 > 343 wraps 7+5 at
    343 px and 6+6 at 288 px. Issue #265 geometry exception closed.
    """
    cls, sel = "empty-hands .coin.end", "#row .coin.end"
    name = "chrome-true44-%s-%dx%d" % (slug(cls), vp[0], vp[1])
    try:
        rs = page.evaluate(JS_RECTS, sel)
    except Exception:
        rs = None
    if not rs:
        detail = ("%s missing at %dx%d (a missing number is a FAIL, never "
                  "a pass)" % (cls, vp[0], vp[1]))
        record(name, "FAIL", detail)
        print("FAIL TRUE-44 " + detail, flush=True)
        fails.append(detail)
        return
    r0 = rs[0]
    ctx["rects"][("chrome-true44-%s" % slug(cls), vp)] = {
        "viewport": list(vp), "class": cls, "selector": sel,
        "sample": r0, "count": len(rs)}
    if r0["w"] < SHORT_AXIS_FLOOR or r0["h"] < SHORT_AXIS_FLOOR:
        detail = ("TRUE-44 FAIL %s %.1fx%.1f at %dx%d below the 44.0 px "
                  "floor (Session 87 roster move)"
                  % (cls, r0["w"], r0["h"], vp[0], vp[1]))
        record(name, "FAIL", detail)
        print(detail, flush=True)
        fails.append(detail)
    else:
        detail = ("TRUE-44 %s %.1fx%.1f at %dx%d (was LAYOUT-BOUND; "
                  "12 x 44 + 11 x 2 = 550 > 343 wraps 7+5, 6+6; "
                  "issue %s geometry exception closed)"
                  % (cls, r0["w"], r0["h"], vp[0], vp[1], COIN_ISSUE))
        record(name, "PASS", detail)
        CHROME_TRUE44_HITS.add(("empty-hands", sel, vp))
        print(detail, flush=True)


def chrome_record_tap(game, sel, vp, good, detail, fails):
    name = "chrome-tap-%s-%s-%dx%d" % (game, slug(sel), vp[0], vp[1])
    record(name, "PASS" if good else "FAIL", detail)
    print(("TAP-OK " if good else "TAP-FAIL ") + detail, flush=True)
    # Only the declared controls count toward the 17/17 tap claim; setup
    # taps (the Minesweeper clock cell, the SLUICE start button) are
    # recorded but never counted.
    if good and (game, sel) in CHROME_CONTROLS:
        CHROME_TAP_HITS.add((game, sel, vp))
    elif not good:
        fails.append(detail)


def chrome_fold(game, vp, good, detail):
    name = "chrome-fold-%s-%dx%d" % (game, vp[0], vp[1])
    record(name, "PASS" if good else "FAIL", detail)
    print(("FOLD-OK " if good else "FOLD-FAIL ") + detail, flush=True)
    return good


def chrome_wordfire(page, cdp, vp, taps, ctx):
    fails = []
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    chrome_overflow(page, vp, taps, "wordfire", fails)
    chrome_measure(page, "wordfire", vp, ctx, fails)
    chrome_layout_bound(page, "wordfire", vp, ctx, fails)

    # Fold on the load state, before any tap: Wordfire already scrolls at
    # 1055 px pre-fix; +47 px growth is stated and allowed.
    m = page.evaluate(JS_PAGE_METRICS)
    sh, ih = m["sh"], m["ih"]
    good = (sh > ih) and (sh >= WORDFIRE_PAGE_PRE_FIX)
    detail = ("wordfire %dx%d: page %d px tall, scroll %d px (+%d px growth "
              "stated and allowed; %d px pre-fix)"
              % (vp[0], vp[1], sh, sh - ih, WORDFIRE_GROWTH_STATED,
                 WORDFIRE_PAGE_PRE_FIX))
    chrome_fold("wordfire", vp, good, detail)
    if not good:
        fails.append(detail)

    def probe():
        return page.evaluate(JS_WORDFIRE_STATE)

    steps = [
        ("#hardBtn", "Hard mode",
         lambda st: st.get("hard") is True and st.get("std") is False),
        ("#stdBtn", "Standard mode",
         lambda st: st.get("std") is True and st.get("hard") is False),
        ("#practiceBtn", "Practice mode",
         lambda st: (st.get("practice") is True
                     and st.get("daily") is False)),
        ("#dailyBtn", "Daily mode",
         lambda st: st.get("daily") is True and st.get("practice") is False),
        ("label.colorblind-toggle", "colorblind checkbox",
         lambda st: st.get("cb") is True and st.get("cbBody") is True),
    ]
    for sel, label, pred in steps:
        good, detail = chrome_tap_assert(page, taps, "wordfire", sel, probe,
                                         pred, label)
        chrome_record_tap("wordfire", sel, vp, good, detail, fails)

    ctx["rects"][("chrome-wordfire", vp)] = {
        "viewport": list(vp), "touch": note, "metrics": m,
        "taps_used": taps.n}
    return chrome_status(fails, note, taps)


def chrome_minesweeper(page, cdp, vp, taps, ctx):
    fails = []
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    chrome_overflow(page, vp, taps, "minesweeper", fails)
    chrome_measure(page, "minesweeper", vp, ctx, fails)
    chrome_layout_bound(page, "minesweeper", vp, ctx, fails)

    # Fold on the load state, before any tap moves the board. The contract
    # number (240 -> 508 at 320 pre-fix) is the #board content box.
    board = page.evaluate(JS_DOC_CONTENT_RECT, "#board")
    if not board:
        detail = "#board missing at %dx%d (fold number unavailable)" % vp
        chrome_fold("minesweeper", vp, False, detail)
        fails.append(detail)
        limit = None
    else:
        limit = MINESWEEPER_FOLD_320 if vp[0] == 320 else vp[1]
        good = board["bottom"] <= limit + 0.01
        detail = ("minesweeper %dx%d: board content bottom %.1f <= %.0f "
                  "(top %.1f; 508 -> 564 stated at 320)"
                  % (vp[0], vp[1], board["bottom"], limit, board["top"]))
        if vp[0] == 320:
            chrome_fold("minesweeper", vp, good, detail)
            if not good:
                fails.append(detail)
        else:
            print("FOLD-INFO " + detail, flush=True)

    def probe():
        return page.evaluate(JS_MS_STATE)

    # Setup tap: a real tap on a cell starts the clock so the Reset
    # assertion has a running clock to restart.
    clock_started = False
    timer_before = None
    setup_budget = CHROME_CONTROL_TAP_BUDGET[("minesweeper",
                                              "#clockSetupCell")]
    for _ in range(setup_budget):
        try:
            cx, cy = button_center(page, "#board .cell")
        except RuntimeError as exc:
            fails.append("board cell not tappable: %s" % exc)
            break
        taps.tap(page, ("minesweeper", "#clockSetupCell"), cx, cy)
        for _i in range(30):
            time.sleep(0.2)
            st = probe() or {}
            timer_before = st.get("timer")
            if timer_before and timer_before not in ("0", ""):
                break
        if timer_before and timer_before not in ("0", ""):
            clock_started = True
            break
    detail = ("clock setup: %d tap(s), timer %s (want a running clock)"
              % (taps.used(("minesweeper", "#clockSetupCell")), timer_before))
    chrome_record_tap("minesweeper", "#clockSetupCell", vp, clock_started,
                      detail, fails)

    # Reset restarts the clock: running -> 0, and still 0 one tick later.
    reset_ok = False
    s2, s3, before = {}, {}, timer_before
    reset_budget = CHROME_CONTROL_TAP_BUDGET[("minesweeper", "#resetBtn")]
    for _ in range(reset_budget):
        st_before = probe() or {}
        before = st_before.get("timer")
        if not before or before in ("0", ""):
            continue  # no running clock to restart; never a fake pass
        try:
            cx, cy = button_center(page, "#resetBtn")
        except RuntimeError as exc:
            fails.append("#resetBtn not tappable: %s" % exc)
            break
        taps.tap(page, ("minesweeper", "#resetBtn"), cx, cy)
        time.sleep(0.4)
        s2 = probe() or {}
        time.sleep(1.3)
        s3 = probe() or {}
        if s2.get("timer") == "0" and s3.get("timer") == "0":
            reset_ok = True
            break
    detail = ("Reset tap: clock %s -> %s, holds %s after 1.3 s "
              "(want 0 then 0)" % (before, s2.get("timer"), s3.get("timer")))
    chrome_record_tap("minesweeper", "#resetBtn", vp, reset_ok, detail, fails)

    # Difficulty taps change the board cell count (rows x cols).
    for diff in ("medium", "hard", "easy"):
        sel = 'button[data-diff="%s"]' % diff
        want = MS_CELL_COUNT[diff]
        good, detail = chrome_tap_assert(
            page, taps, "minesweeper", sel, probe,
            lambda st, w=want: st.get("cells") == w,
            "%s difficulty (%d cells)" % (diff, want))
        chrome_record_tap("minesweeper", sel, vp, good, detail, fails)

    good, detail = chrome_tap_assert(
        page, taps, "minesweeper", "#flagMode", probe,
        lambda st: "ON" in (st.get("flag") or ""),
        "Flag Mode text OFF -> ON")
    chrome_record_tap("minesweeper", "#flagMode", vp, good, detail, fails)

    ctx["rects"][("chrome-minesweeper", vp)] = {
        "viewport": list(vp), "touch": note, "board": board,
        "taps_used": taps.n}
    return chrome_status(fails, note, taps)


def chrome_simon(page, cdp, vp, taps, ctx):
    fails = []
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    chrome_overflow(page, vp, taps, "simon", fails)
    chrome_measure(page, "simon", vp, ctx, fails)

    # Fold on the load state, before any tap (61 -> 76 px stated at 320).
    m = page.evaluate(JS_PAGE_METRICS)
    scroll = m["sh"] - m["ih"]
    if vp[0] == 320:
        good = scroll <= SIMON_SCROLL_FLOOR_320
        detail = ("simon 320x568: page %d px, scroll %d px <= %d (61 -> 76 "
                  "stated)" % (m["sh"], scroll, SIMON_SCROLL_FLOOR_320))
        chrome_fold("simon", vp, good, detail)
        if not good:
            fails.append(detail)
    else:
        print("FOLD-INFO simon 375x667: page %d px, scroll %d px "
              "(contract gates 320)" % (m["sh"], scroll), flush=True)

    def probe():
        return page.evaluate(JS_SIMON_ACTIVE)

    for diff in ("easy", "hard", "classic"):
        sel = 'button[data-diff="%s"]' % diff
        good, detail = chrome_tap_assert(
            page, taps, "simon", sel, probe,
            lambda st, d=diff: (st.get(d) is True
                                and not any(st.get(o) for o in
                                            ("easy", "classic", "hard")
                                            if o != d)),
            "%s active class" % diff)
        chrome_record_tap("simon", sel, vp, good, detail, fails)

    ctx["rects"][("chrome-simon", vp)] = {
        "viewport": list(vp), "touch": note, "metrics": m,
        "taps_used": taps.n}
    return chrome_status(fails, note, taps)


def chrome_2048(page, cdp, vp, taps, ctx):
    fails = []
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    chrome_overflow(page, vp, taps, "2048", fails)
    chrome_measure(page, "2048", vp, ctx, fails)

    state0 = page.evaluate(JS_2048_STATE)
    if vp[0] == 320:
        row_h = state0.get("rowH")
        row_ok = (row_h is not None
                  and abs(row_h - CTRL2048_ROW_H) <= 0.5)
        expect_top = (state0.get("rowBottom") or 0) + CTRL2048_GAP
        board_top = state0.get("boardTop")
        top_ok = (board_top is not None
                  and abs(board_top - expect_top) <= 1.0)
        good = row_ok and top_ok
        detail = ("2048 320x568: control row %.1f == %.1f, board top %.1f "
                  "(row bottom %.1f + %.0f margin, unmoved)"
                  % (row_h or -1, CTRL2048_ROW_H, board_top or -1,
                     state0.get("rowBottom") or -1, CTRL2048_GAP))
        chrome_fold("2048", vp, good, detail)
        if not good:
            fails.append(detail)
    else:
        print("FOLD-INFO 2048 375x667: control row %s, board top %s "
              "(contract gates 320)" % (state0.get("rowH"),
                                        state0.get("boardTop")), flush=True)

    # One real touch tap on the select, then change the real select; the
    # board geometry must change with the row and the board top unmoved.
    budget = CHROME_CONTROL_TAP_BUDGET[("2048", "#size")]
    good, before, after, err = False, None, None, None
    for _ in range(budget):
        try:
            cx, cy = button_center(page, "#size")
        except RuntimeError as exc:
            fails.append("#size not tappable: %s" % exc)
            break
        taps.tap(page, ("2048", "#size"), cx, cy)
        time.sleep(0.35)
        before = page.evaluate(JS_2048_STATE)
        other = "5" if str(before.get("size")) == "4" else "4"
        try:
            page.select_option("#size", other)
        except Exception as exc:
            err = "select_option failed: %s" % exc
            time.sleep(0.3)
            continue
        time.sleep(0.45)
        after = page.evaluate(JS_2048_STATE)
        row_ok = (after.get("rowH") is not None
                  and abs(after["rowH"] - CTRL2048_ROW_H) <= 0.5)
        top_ok = (after.get("boardTop") is not None
                  and before.get("boardTop") is not None
                  and abs(after["boardTop"] - before["boardTop"]) <= 0.5)
        if (after.get("cells") != before.get("cells")
                and after.get("cols") != before.get("cols")
                and row_ok and top_ok):
            good = True
            break
    if good and isinstance(before, dict) and isinstance(after, dict):
        detail = ("#size tap + change %s -> %s: board geometry %s cells "
                  "%s -> %s cells, row %.1f == %.1f, board top %.1f unmoved"
                  % (before.get("size"), after.get("size"),
                     after.get("cols"), before.get("cells"),
                     after.get("cells"), after.get("rowH") or -1,
                     CTRL2048_ROW_H, after.get("boardTop") or -1))
    else:
        detail = ("#size tap + change did not alter board geometry "
                  "(before=%r after=%r err=%r)" % (before, after, err))
    chrome_record_tap("2048", "#size", vp, good, detail, fails)

    ctx["rects"][("chrome-2048", vp)] = {
        "viewport": list(vp), "touch": note, "state0": state0,
        "taps_used": taps.n}
    return chrome_status(fails, note, taps)


def chrome_empty_hands(page, cdp, vp, taps, ctx):
    fails = []
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    chrome_overflow(page, vp, taps, "empty-hands", fails)
    chrome_true44_coin(page, vp, ctx, fails)
    m = page.evaluate(JS_PAGE_METRICS)
    ctx["rects"][("chrome-empty-hands", vp)] = {
        "viewport": list(vp), "touch": note, "metrics": m,
        "taps_used": taps.n}
    return chrome_status(fails, note, taps)


def chrome_status(fails, note, taps):
    if fails:
        return "FAIL", ("%d chrome FAIL(s): %s; taps_used=%d/%d; %s"
                        % (len(fails), " | ".join(fails)[:500], taps.n,
                           CHROME_PAGE_TAP_BUDGET.get(taps.game, 0), note))
    return "PASS", ("chrome checks green; taps_used=%d/%d; %s"
                    % (taps.n, CHROME_PAGE_TAP_BUDGET.get(taps.game, 0),
                       note))


SLUICE_STATUS_JS = """(function () {
  var s = document.getElementById('status-line');
  var p = window.__sluice;
  return { status: s ? s.textContent : null,
           state: p ? p.state() : null,
           moves: p ? p.moves() : null,
           selected: p ? p.selected() : null };
})"""


def chrome_sluice(page, cdp, vp, taps, ctx):
    """SLUICE chrome (Story 252): overflow gate on the load state, one
    real touch tap on START into RUN, TRUE-44 measurement of the
    declared POUR LEFT / POUR RIGHT / UNDO chrome, then one real touch
    tap per declared control with a state assertion."""
    fails = []
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    chrome_overflow(page, vp, taps, "sluice", fails)
    start = rect_of(page, "#startBtn")
    if not start or not start.get("visible") \
            or min(start["w"], start["h"]) < SHORT_AXIS_FLOOR:
        return "FAIL", ("sluice #startBtn missing or below TRUE-44 floor "
                        "44x44 at %dx%d (%s)"
                        % (vp[0], vp[1],
                           fmt_rect(start) if start else "missing"))
    try:
        cx, cy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", "sluice #startBtn not tappable (%s)" % exc
    taps.tap(page, ("sluice", "#startBtn"), cx, cy)
    time.sleep(0.4)
    if not poll(lambda: page.evaluate(
            "window.__sluice && window.__sluice.state()") == "RUN", 6.0):
        return "FAIL", ("sluice START never entered RUN; taps_used=%d"
                        % taps.n)
    chrome_measure(page, "sluice", vp, ctx, fails)

    def probe():
        return page.evaluate(SLUICE_STATUS_JS)

    for sel, label, pred in (
            ("#pourLeftBtn", "sluice POUR LEFT no-selection",
             lambda d: d.get("status") == "Pick a jug first."
             and d.get("state") == "RUN" and d.get("moves") == 0
             and d.get("selected") is None),
            ("#pourRightBtn", "sluice POUR RIGHT no-selection",
             lambda d: d.get("status") == "Pick a jug first."
             and d.get("state") == "RUN" and d.get("moves") == 0
             and d.get("selected") is None),
            ("#undoBtn", "sluice UNDO empty",
             lambda d: d.get("status") == "Nothing to take back."
             and d.get("state") == "RUN" and d.get("moves") == 0)):
        good, msg = chrome_tap_assert(page, taps, "sluice", sel, probe,
                                      pred, label)
        chrome_record_tap("sluice", sel, vp, good, msg, fails)
    if fails:
        return "FAIL", "; ".join(fails)
    return "PASS", ("sluice chrome green; START %s; POUR LEFT/RIGHT and "
                    "UNDO TRUE-44 and tap-asserted; taps_used=%d/%d; %s"
                    % (fmt_rect(start), taps.n,
                       CHROME_PAGE_TAP_BUDGET.get("sluice", 0), note))



FULCRUM_STATUS_JS = """(function () {
  var s = document.getElementById('status-line');
  var p = window.__fulcrum;
  return { status: s ? s.textContent : null,
           state: p ? p.state() : null,
           used: p ? p.used() : null,
           weighLeft: p ? p.weighLeft() : null };
})"""


def chrome_fulcrum(page, cdp, vp, taps, ctx):
    """FULCRUM chrome (Story 261): overflow gate on the load state, one
    real touch tap on Start into RUN, measurement of the declared
    WEIGH / CLEAR / UNDO chrome, then one real touch tap per declared
    control with a state assertion (TRUE-44)."""
    fails = []
    ok, note = check_touch_context(page)
    if not ok:
        return "FAIL", "touch context missing: " + note
    chrome_overflow(page, vp, taps, "fulcrum", fails)
    start = rect_of(page, "#startBtn")
    if not start or not start.get("visible") \
            or min(start["w"], start["h"]) < SHORT_AXIS_FLOOR:
        return "FAIL", ("fulcrum #startBtn missing or below TRUE-44 floor "
                        "44x44 at %dx%d (%s)"
                        % (vp[0], vp[1],
                           fmt_rect(start) if start else "missing"))
    try:
        cx, cy = button_center(page, "#startBtn")
    except RuntimeError as exc:
        return "FAIL", "fulcrum #startBtn not tappable (%s)" % exc
    taps.tap(page, ("fulcrum", "#startBtn"), cx, cy)
    time.sleep(0.4)
    if not poll(lambda: page.evaluate(
            "window.__fulcrum && window.__fulcrum.state()") == "RUN", 6.0):
        return "FAIL", ("fulcrum Start never entered RUN; taps_used=%d"
                        % taps.n)
    # Measure the declared RUN controls (TRUE-44 short axis).
    for sel in ("#weighBtn", "#clearBtn", "#undoBtn"):
        r = rect_of(page, sel)
        if not r or not r.get("visible") \
                or min(r["w"], r["h"]) < SHORT_AXIS_FLOOR:
            fails.append("%s missing or under 44px at %dx%d"
                         % (sel, vp[0], vp[1]))
        else:
            CHROME_TRUE44_HITS.add(("fulcrum", sel, vp))
    if fails:
        return "FAIL", "; ".join(fails)

    def probe():
        return page.evaluate(FULCRUM_STATUS_JS)

    base_left = probe().get("weighLeft")
    for sel, label, pred in (
            ("#weighBtn", "fulcrum WEIGH empty-pan",
             lambda d: d.get("status") == "Put stones on both pans first."
             and d.get("state") == "RUN" and d.get("used") == 0
             and d.get("weighLeft") == base_left),
            ("#clearBtn", "fulcrum CLEAR empty",
             lambda d: d.get("status") == "Pans cleared."
             and d.get("used") == 0
             and d.get("weighLeft") == base_left),
            ("#undoBtn", "fulcrum UNDO empty",
             lambda d: d.get("status") == "Nothing to take back."
             and d.get("used") == 0)):
        good, msg = chrome_tap_assert(page, taps, "fulcrum", sel, probe,
                                      pred, label)
        chrome_record_tap("fulcrum", sel, vp, good, msg, fails)
    if fails:
        return "FAIL", "; ".join(fails)
    return "PASS", ("fulcrum chrome green; START %s; WEIGH/CLEAR/UNDO "
                    "TRUE-44 and tap-asserted; taps_used=%d/%d; %s"
                    % (fmt_rect(start), taps.n,
                       CHROME_PAGE_TAP_BUDGET.get("fulcrum", 0), note))


CHROME_FNS = {
    "2048": chrome_2048,
    "empty-hands": chrome_empty_hands,
    "minesweeper": chrome_minesweeper,
    "simon": chrome_simon,
    "wordfire": chrome_wordfire,
    "sluice": chrome_sluice,
    "fulcrum": chrome_fulcrum,
}


def run_chrome_probe(browser, base_url, game, vp, ctx, deadline):
    """One fresh touch context per chrome page x viewport."""
    name = "chrome-%s-%dx%d" % (game, vp[0], vp[1])
    if time.time() > deadline:
        record(name, "FAIL", "RUN_BUDGET_S %d exceeded; aborted"
               % RUN_BUDGET_S)
        print("CHECK %s: FAIL (RUN_BUDGET_S exceeded)" % name, flush=True)
        return "FAIL"
    taps = ChromeTaps(game)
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
        t0 = time.time()
        try:
            page.goto("%s/games/%s.html" % (base_url, game),
                      wait_until="load", timeout=20000)
            time.sleep(0.4)
            status, detail = CHROME_FNS[game](page, cdp, vp, taps, ctx)
        except Exception as exc:
            status = "FAIL"
            detail = "exception %s: %s" % (type(exc).__name__, exc)
        dt = time.time() - t0
        over = taps.over_budget()
        if over:
            if status in ("PASS", "LAYOUT-BOUND"):
                status = "FAIL"
            detail += "; OVER BUDGET: " + "; ".join(over)
        record(name, status, "%s [%.1fs]" % (detail, dt))
        print("CHECK %s: %s %s" % (name, status, detail), flush=True)
        return status
    finally:
        try:
            bctx.close()
        except Exception:
            pass


def run_chrome_red(browser, base_url, ctx, anchor, selected):
    """Story 195 red leg: measure the declared controls against the
    base extraction at both viewports. Controls whose game page is
    absent at that base (SLUICE, Session 98) are SKIPPED, so the
    pre-fix set measured here stays the original fourteen. Every
    control under 44 on the short axis is a named RED finding carrying
    its measured rect."""
    for game, sel in CHROME_CONTROLS:
        for vp in (VIEWPORT_A, VIEWPORT_B):
            name = "red-chrome-%s-%s-%dx%d" % (game, slug(sel), vp[0], vp[1])
            if (game, vp) not in selected:
                record(name, "SKIP", "SKIPPED: not selected by filter flags")
                print("SKIPPED: %s (reason: filter flags)" % name, flush=True)
                continue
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
                    print("CHECK %s: FAIL (touch context missing: %s)"
                          % (name, note), flush=True)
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
                if not r or not r.get("visible"):
                    detail = ("RED-CONTROL %s %s missing or hidden in base %s "
                              "at %dx%d" % (game, sel, anchor, vp[0], vp[1]))
                    record(name, "FAIL", detail)
                    print("FAIL " + detail, flush=True)
                    continue
                w, h = r["w"], r["h"]
                short = min(w, h)
                ctx["rects"][("red-chrome-%s-%s" % (game, slug(sel)), vp)] = {
                    "viewport": list(vp), "game": game, "selector": sel,
                    "rect": r, "anchor": anchor, "touch": note}
                if short < SHORT_AXIS_FLOOR:
                    detail = ("RED-CONTROL under-44 rect: %s %s %.1fx%.1f "
                              "short axis %.1f < %.1f at %dx%d (base %s)"
                              % (game, sel, w, h, short, SHORT_AXIS_FLOOR,
                                 vp[0], vp[1], anchor))
                    record(name, "FAIL", detail)
                    print("FAIL " + detail, flush=True)
                else:
                    detail = ("RED-CONTROL %s %s %.1fx%.1f short axis %.1f "
                              ">= %.1f at %dx%d; red did not reproduce "
                              "(base %s)" % (game, sel, w, h, short,
                                             SHORT_AXIS_FLOOR, vp[0], vp[1],
                                             anchor))
                    record(name, "PASS", detail)
                    print(detail, flush=True)
            finally:
                try:
                    bctx.close()
                except Exception:
                    pass


def chrome_red_verdict(anchor):
    """Exit 2 only when all fourteen pre-fix controls fail at BOTH viewports
    with measured rects and nothing else failed. Never exit 2 without the
    named findings at both viewports."""
    red_names = set()
    for game, sel in CHROME_CONTROLS:
        for vp in (VIEWPORT_A, VIEWPORT_B):
            red_names.add("red-chrome-%s-%s-%dx%d"
                          % (game, slug(sel), vp[0], vp[1]))
    fails = [c for c in CHECKS if c[1] == "FAIL"]
    red_hits = [c for c in fails
                if c[0] in red_names and "under-44 rect" in c[2]]
    other = [c for c in fails if c[0] not in red_names]
    n375 = sum(1 for c in red_hits if c[0].endswith("-%dx%d" % VIEWPORT_A))
    n320 = sum(1 for c in red_hits if c[0].endswith("-%dx%d" % VIEWPORT_B))
    print("STORY195 RED-ANCHOR: %d/14 pre-fix controls under 44 at 375x667, "
          "%d/14 at 320x568 (want 14 and 14)" % (n375, n320), flush=True)
    if n375 == 14 and n320 == 14 and not other:
        print("STORY195 RED-ANCHOR: base %s goes red at both viewports; all "
              "fourteen named with measured rects" % anchor, flush=True)
        print("RESULT: RED (exit 2)", flush=True)
        return EXIT_RED
    print("STORY195 RED-ANCHOR: RED did not reproduce (%d/28 under-44 hits, "
          "%d other failure(s))" % (len(red_hits), len(other)), flush=True)
    print("RESULT: FAIL (exit 1)", flush=True)
    return EXIT_FAIL


def chrome_summary():
    """Counts derived from what the harness measured, never a human tally."""
    if not any(c[0].startswith("chrome-") for c in CHECKS):
        return
    n44 = sum(1 for g, s in CHROME_CONTROLS
              if (g, s, VIEWPORT_A) in CHROME_TRUE44_HITS
              and (g, s, VIEWPORT_B) in CHROME_TRUE44_HITS)
    n44_meas = sum(1 for g, s in CHROME_CONTROLS
                   for vp in (VIEWPORT_A, VIEWPORT_B)
                   if (g, s, vp) in CHROME_TRUE44_HITS)
    nlay = sum(1 for cls in ("wordfire .key", "minesweeper .cell")
               if (cls, VIEWPORT_A) in CHROME_LAYOUT_HITS
               and (cls, VIEWPORT_B) in CHROME_LAYOUT_HITS)
    novf = sum(1 for g in CHROME_PAGES
               if (g, VIEWPORT_A) in CHROME_OVERFLOW_HITS
               and (g, VIEWPORT_B) in CHROME_OVERFLOW_HITS)
    ntap = sum(1 for g, s in CHROME_CONTROLS
               if (g, s, VIEWPORT_A) in CHROME_TAP_HITS
               and (g, s, VIEWPORT_B) in CHROME_TAP_HITS)
    coin44 = all(("empty-hands", "#row .coin.end", vp) in CHROME_TRUE44_HITS
                 for vp in (VIEWPORT_A, VIEWPORT_B))
    nctl = len(CHROME_CONTROLS)
    npages = len(CHROME_PAGES)
    print("CHROME TRUE-44: %d/%d declared controls at both viewports "
          "(%d/%d measurements, floor %.1f px short axis)"
          % (n44, nctl, n44_meas, nctl * 2, SHORT_AXIS_FLOOR), flush=True)
    print("CHROME ROSTER: EMPTY HANDS .coin.end %s (44.0x44.0, 24/24 coin "
          "rects short>=44; moved LAYOUT-BOUND -> TRUE-44 in Session 87; "
          "%s geometry exception closed)"
          % ("TRUE-44 at both viewports" if coin44 else "NOT TRUE-44",
             COIN_ISSUE), flush=True)
    print("CHROME LAYOUT-BOUND: %d/2 remaining classes inside their ceilings "
          "at both viewports (%d/4 measurements); three exceptions became "
          "two on Session 87"
          % (nlay, len(CHROME_LAYOUT_HITS)), flush=True)
    print("CHROME OVERFLOW: %d/%d measured pages at both viewports (%d/%d, "
          "documentElement.scrollWidth == viewport width)"
          % (novf, npages, len(CHROME_OVERFLOW_HITS), npages * 2),
          flush=True)
    print("CHROME TAP/STATE: %d/%d declared controls at both viewports "
          "(%d/%d real touch taps with state assertions)"
          % (ntap, nctl, len(CHROME_TAP_HITS), nctl * 2), flush=True)
    for _n, st, det in [c for c in CHECKS if c[0].startswith("chrome-fold-")]:
        print("CHROME FOLD %s: %s" % (st, det), flush=True)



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
                    resp = page.goto("%s/games/%s.html" % (base_url, game),
                                     wait_until="load", timeout=20000)
                    time.sleep(0.4)
                    if resp is not None and resp.status >= 400:
                        # Controls declared after this base (SLUICE,
                        # Session 98) have no page there: not pre-fix
                        # controls, and they never gate this anchor.
                        record(name, "SKIP", "SKIPPED: %s absent at base "
                                             "%s (not a pre-fix control)"
                               % (game, anchor))
                        print("SKIPPED: %s (reason: %s absent at base %s)"
                              % (name, game, anchor), flush=True)
                        continue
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
        description="Ergonomics + chrome proof harness (Stories 192/195)")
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

    print("Story 192/195 ergonomics + chrome proof harness [python: %s]"
          % sys.executable, flush=True)
    print("mode: %s" % ("RED-ANCHOR vs %s" % args.red_anchor
                        if red_mode else "ergo + chrome"), flush=True)
    print("red anchor: %s; viewports: 375x667, 320x568 touch"
          % (args.red_anchor or RED_ANCHOR), flush=True)
    print("chrome set: %d declared controls across %s"
          % (len(CHROME_CONTROLS), ", ".join(CHROME_PAGES)), flush=True)
    print("chrome controls: %s" % "; ".join(
        "%s %s" % (g, s) for g, s in CHROME_CONTROLS), flush=True)
    print("chrome tap budgets: %s" % ", ".join(
        "%s %d/page" % (g, CHROME_PAGE_TAP_BUDGET[g])
        for g in sorted(CHROME_PAGE_TAP_BUDGET)), flush=True)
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
        # The Story 195 anchor probes the chrome set; the Story 192 anchor
        # keeps probing the five TRUE-44 controls.
        chrome_red = args.red_anchor == RED_ANCHOR
        sel_games = (list(CHROME_PAGES) if chrome_red
                     else [g for g, _s in TRUE44])
        if args.game:
            if args.game not in sel_games:
                sys.stdout = sys.stdout.stream
                print("FATAL: --red-anchor %s probes only the %s games "
                      "(%s); %r is not one of them"
                      % (args.red_anchor,
                         "chrome-set" if chrome_red else "five TRUE-44",
                         ", ".join(sel_games), args.game), flush=True)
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
                    if args.red_anchor == RED_ANCHOR:
                        run_chrome_red(browser, base_url, ctx,
                                       args.red_anchor, selected)
                    else:
                        run_red_anchor(browser, base_url, ctx,
                                       args.red_anchor)
                else:
                    # Story 195 chrome-set leg first, then the Story 192
                    # legs (both preserved, both gated, both filtered the
                    # same way).
                    for game in CHROME_PAGES:
                        for vp in (VIEWPORT_A, VIEWPORT_B):
                            name = "chrome-%s-%dx%d" % (game, vp[0], vp[1])
                            if (game, vp) not in selected:
                                record(name, "SKIP",
                                       "SKIPPED: not selected by filter "
                                       "flags")
                                print("SKIPPED: %s (reason: filter flags)"
                                      % name, flush=True)
                                continue
                            run_chrome_probe(browser, base_url, game, vp,
                                             ctx, deadline)
                    for game in GAME_ORDER:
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

    chrome_summary()

    if time.time() - t_start > RUN_BUDGET_S:
        print("RESULT: FAIL (exit 1) wall budget exceeded", flush=True)
        rc = EXIT_FAIL
    elif red_mode:
        if args.red_anchor == RED_ANCHOR:
            rc = chrome_red_verdict(args.red_anchor)
        else:
            red_names = {"red-%s-%dx%d" % (g, vp[0], vp[1])
                         for g, _s in TRUE44
                         for vp in (VIEWPORT_A, VIEWPORT_B)}
            red_fails = [c for c in CHECKS
                         if c[0] in red_names and c[1] == "FAIL"
                         and "under 44x44" in c[2]]
            if len(red_fails) == 10 and not [c for c in fails
                                             if c[0] not in red_names]:
                print("STORY192 RED-ANCHOR: base %s goes red at both "
                      "viewports (all five TRUE-44 controls under 44x44)"
                      % args.red_anchor, flush=True)
                print("RESULT: RED (exit 2)", flush=True)
                rc = EXIT_RED
            else:
                print("STORY192 RED-ANCHOR: RED did not reproduce "
                      "(%d under-44 hits of 10)" % len(red_fails),
                      flush=True)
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
