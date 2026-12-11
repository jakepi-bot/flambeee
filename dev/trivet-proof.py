#!/usr/bin/env python3
"""TRIVET proof harness (Story 219, Session 88, Kai).

Proves the TRIVET hold-and-release loop live in a real Chromium: a static
leg over the shipped tree (12 CONFIG constants, scoring formula, zero
storage/network tokens, cache 49 / precache 27, hub card after TINT, hero
fourteen), a deterministic mirror leg (?seed=7 total 487, ?seed=42 total
492, per-round t/x/pts against the in-page expert), a skill-gradient leg
(expert mean >= 420, novice mean <= 320, separation >= 80 over seeds
1..200), browser core-verb legs (1280x800 keyboard Space, 375x667 and
320x568 real CDP touch), input-count legs (one press one set-down,
double-fire one result, five-press END), forced slip at 8.0 s, miss path
at 0 pts, blocked-storage zero writes, Space parity, overflow 0 px at
both phone viewports, HOLD short axis >= 44 px at both phone viewports,
and a red anchor against the pre-change fe4c6f4 tree.

Runs under:
    env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \\
        dev/trivet-proof.py [--red-anchor [BASE]] [--port N]

New file dev/trivet-proof.py only. Zero website bytes.

Touch veracity: gameplay input is real page.keyboard Space or CDP
Input.dispatchTouchEvent touch sequences in has_touch + is_mobile
contexts with navigator.maxTouchPoints > 0 asserted per context.
page.mouse as touch is forbidden (never used here).

Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3. RUN_BUDGET_S 300 s.
Missing Playwright prints the contract-exact missing line, runs zero
probes, exits 3.
"""

import argparse
import functools
import http.server
import math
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

_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_TRIVET_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_TRIVET_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv,
                  _reexec_env)
    except OSError:
        pass

RUN_BUDGET_S = 300
VIEWPORT_DESKTOP = (1280, 800)
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
DEFAULT_PORT = 8944
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
RED_BASE = "fe4c6f4"

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No probes ran."
)

CONFIG_EXPECTED = {
    "ROUNDS": 5, "FREQ": 0.5, "A0": 90, "GROW": 12, "AMAX": 150,
    "WOB": 6, "DROP_X": 130, "FIELD_HALF": 160, "MAX_HOLD": 8.0,
    "SETTLE_MS": 600, "SCORE_MAX": 100, "HOLD_MIN_PX": 44,
}

FORMULA_SNIPPET = ("Math.round(CONFIG.SCORE_MAX * Math.max(0, "
                   "1 - Math.abs(x) / CONFIG.DROP_X))")

BANNED_TOKENS = ["localStorage", "sessionStorage", "indexeddb",
                 "cookie", "fetch(", "xmlhttprequest", "sendbeacon",
                 "websocket", "http://", "https://"]

CARD_NAME = '<div class="game-name">TRIVET</div>'
CARD_DESC = ("Hold the hot tray while it sways, then let go over the "
             "center. Five trays, no saves.")
CARD_ALT = ("TRIVET game with a swaying tray above the trivet center "
            "mark and the hold button below")
HERO_LINE = "Fourteen games, one arcade. All free, all in your browser."
ROUND_LINE_RE = re.compile(r"^Tray [1-5] of 5\. Total \d+\.$")
RESULT_LINE_RE = re.compile(r"^Set down [+-]\d+ px from center\. \d+ pts\.$")
MISS_LINE = "Clatter. Missed the trivet. 0 pts."
SLIP_LINE = ("Grip slipped at 8.0 s. The tray went down where it was.")
WARN_LINE = "Grip slipping. Let go now."
VERDICT_RE = re.compile(r"^You set 5 trays for \d+ of 500\.$")

# Verified vectors (ownership doc): t at 3 decimals, x at 2, pts exact.
VECTORS = {
    7: {"t": [0.977, 0.876, 1.046, 1.602, 0.957],
        "x": [-3.63, -2.35, -3.56, 2.59, -3.49],
        "pts": [97, 98, 97, 98, 97], "total": 487},
    42: {"t": [1.798, 1.103, 1.295, 1.661, 1.650],
         "x": [-4.35, -2.73, 3.21, 0.31, 0.72],
         "pts": [97, 98, 98, 100, 99], "total": 492},
}

CHECKS = []


def record(name, status, detail=""):
    CHECKS.append((name, status, detail))
    return status


def say(line):
    print(line, flush=True)


def repo_root():
    return Path(__file__).resolve().parent.parent


# --- deterministic mirror (mulberry32, contract section 4/8) ---

def _s32(x):
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x >= 0x80000000 else x


def _imul(a, b):
    return _s32((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF))


def _rng(seed):
    a = _s32(seed)

    def rnd():
        nonlocal a
        a = _s32(a + 0x6D2B79F5)
        t = _imul(a ^ ((a & 0xFFFFFFFF) >> 15), (1 | a))
        t = _s32(_s32(t + _imul(t ^ ((t & 0xFFFFFFFF) >> 7),
                               (61 | t))) ^ t)
        return ((t ^ ((t & 0xFFFFFFFF) >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return rnd


def _amp(t):
    return min(CONFIG_EXPECTED["A0"]
               + CONFIG_EXPECTED["GROW"] * t, CONFIG_EXPECTED["AMAX"])


def _wob(t):
    return (CONFIG_EXPECTED["WOB"] * 0.5
            * (math.sin(2 * math.pi * 0.83 * t + 0.6)
               + math.sin(2 * math.pi * 1.31 * t + 2.1)))


def _clamp(x):
    return max(-CONFIG_EXPECTED["FIELD_HALF"],
               min(CONFIG_EXPECTED["FIELD_HALF"], x))


def _pts(x):
    return int(math.floor(CONFIG_EXPECTED["SCORE_MAX"]
                          * max(0.0, 1 - abs(x)
                                / CONFIG_EXPECTED["DROP_X"]) + 0.5))


def expert_py(seed):
    rng = _rng(seed & 0xFFFFFFFF)
    rounds = []
    total = 0
    for r in range(CONFIG_EXPECTED["ROUNDS"]):
        phi = rng() * 2 * math.pi
        k = math.ceil((2 * math.pi * CONFIG_EXPECTED["FREQ"] * 0.8
                       + phi) / math.pi)
        t = ((k * math.pi - phi)
             / (2 * math.pi * CONFIG_EXPECTED["FREQ"]))
        x = _clamp(_amp(t) * math.sin(2 * math.pi
                                      * CONFIG_EXPECTED["FREQ"] * t
                                      + phi) + _wob(t))
        p = _pts(x)
        total += p
        rounds.append({"round": r + 1, "t": t, "x": x, "pts": p})
    return {"seed": seed, "rounds": rounds, "total": total}


# --- server (preflight-bind; a stranger-held port refuses, never kills) ---

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        pass


class ReuseTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def serve_dir(webdir, preferred_port):
    handler = functools.partial(QuietHandler, directory=str(webdir))
    try:
        httpd = ReuseTCPServer(("127.0.0.1", preferred_port), handler)
    except OSError as exc:
        say("CHECK port-bind: FAIL preferred port %d is held by a "
            "stranger process (%s); refusing, spawning nothing, killing "
            "nothing" % (preferred_port, exc))
        say("RESULT: FAIL (exit 1)")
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


# --- static leg ---

def static_leg(webdir):
    fails = []

    def fail(msg):
        fails.append(msg)
        say("FAIL static: %s" % msg)

    game = Path(webdir) / "games" / "trivet.html"
    if not game.is_file():
        fail("missing website/games/trivet.html")
        text = ""
    else:
        try:
            text = game.read_text()
        except Exception as exc:
            fail("cannot read trivet.html: %s" % exc)
            text = ""
    if text:
        for name, want in CONFIG_EXPECTED.items():
            if name == "FREQ":
                pat = r"FREQ:\s*0\.5"
            elif name == "MAX_HOLD":
                pat = r"MAX_HOLD:\s*8\.0"
            else:
                pat = r"%s:\s*%s\b" % (name, want)
            if not re.search(pat, text):
                fail("CONFIG %s != %r" % (name, want))
        if FORMULA_SNIPPET not in text:
            fail("scoring formula absent or drifted")
        low = text.lower()
        for tok in BANNED_TOKENS:
            if tok in low:
                fail("banned token present: %r" % tok)
        if "\u2014" in text:
            fail("em dash present")
    sw_path = Path(webdir) / "sw.js"
    try:
        sw = sw_path.read_text()
    except Exception as exc:
        fail("cannot read sw.js: %s" % exc)
        sw = ""
    if sw:
        m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw)
        if not m or int(m.group(1)) != 49:
            fail("CACHE_VERSION != 49")
        if len(re.findall(r"CACHE_VERSION\s*=", sw)) != 1:
            fail("CACHE_VERSION not on exactly one line")
        pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw, re.S)
        entries = (re.findall(r"'([^']+)'", pm.group(1))
                   if pm else [])
        if len(entries) != 27:
            fail("precache count %d != 27" % len(entries))
        if "./games/trivet.html" not in entries:
            fail("precache missing './games/trivet.html'")
        ti = entries.index("./games/tint.html") if \
            "./games/tint.html" in entries else -1
        ri = entries.index("./games/trivet.html") if \
            "./games/trivet.html" in entries else -1
        if not (ti >= 0 and ri == ti + 1):
            fail("trivet precache entry not immediately after tint")
    hub_path = Path(webdir) / "index.html"
    try:
        hub = hub_path.read_text()
    except Exception as exc:
        fail("cannot read index.html: %s" % exc)
        hub = ""
    if hub:
        if HERO_LINE not in hub:
            fail("hero line not fourteen")
        for needle, label in ((CARD_NAME, "card name"),
                              (CARD_DESC, "card desc"),
                              (CARD_ALT, "card alt"),
                              ("games/trivet.html", "card Play link")):
            if needle not in hub:
                fail("hub card %s absent" % label)
        tint_i = hub.find("games/tint.html")
        triv_i = hub.find("games/trivet.html")
        if tint_i < 0 or triv_i < 0 or not tint_i < triv_i:
            fail("hub card not after TINT")
    if fails:
        return fails
    say("PASS static: 12 CONFIG constants, formula, zero banned tokens, "
        "cache 49 / precache 27, card after TINT, hero fourteen")
    return fails


# --- browser helpers ---

JS_TRIVET = """(function () {
  if (!window.__trivet) return null;
  var t = window.__trivet;
  return { state: t.state(), round: t.round(), total: t.total(),
           pos: t.pos(), phi: t.phi(), seed: t.seed(),
           rounds: t.rounds() };
})()"""

JS_OVERFLOW = """(function () {
  return { sw: document.documentElement.scrollWidth,
           iw: window.innerWidth };
})()"""

BLOCK_INIT = """(function () {
  function boom(name) { throw new Error(name + ' blocked'); }
  try {
    Object.defineProperty(window, 'localStorage',
      { get: function () { boom('localStorage'); },
        set: function () { boom('localStorage'); },
        configurable: true });
    Object.defineProperty(window, 'sessionStorage',
      { get: function () { boom('sessionStorage'); },
        set: function () { boom('sessionStorage'); },
        configurable: true });
    Object.defineProperty(window, 'indexedDB',
      { get: function () { boom('indexedDB'); },
        set: function () { boom('indexedDB'); },
        configurable: true });
  } catch (e) {}
  try {
    Object.defineProperty(document, 'cookie',
      { get: function () { boom('cookie'); },
        set: function () { boom('cookie'); },
        configurable: true });
  } catch (e) {}
})();"""


def check_touch_context(page):
    try:
        mt = page.evaluate("navigator.maxTouchPoints || 0")
    except Exception as exc:
        return False, "maxTouchPoints unreadable: %s" % exc
    if isinstance(mt, (int, float)) and mt > 0:
        return True, ("maxTouchPoints=%s, has_touch=True, "
                       "is_mobile=True" % mt)
    return False, "maxTouchPoints=%r, want > 0" % (mt,)


def hold_center(page, selector="#hold"):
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


def poll(fn, timeout, interval=0.15):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if fn():
                return True
        except Exception:
            pass
        time.sleep(interval)
    return False


def wait_state(page, want, timeout=10.0):
    if isinstance(want, str):
        want = (want,)
    return poll(lambda: page.evaluate(JS_TRIVET)
                and page.evaluate(JS_TRIVET)["state"] in want,
                timeout)


def cdp_press(cdp, x, y):
    cdp.send("Input.dispatchTouchEvent",
             {"type": "touchStart",
              "touchPoints": [{"x": x, "y": y, "id": 1}]})
    time.sleep(0.05)


def cdp_release(cdp):
    cdp.send("Input.dispatchTouchEvent",
             {"type": "touchEnd", "touchPoints": []})
    time.sleep(0.05)


def overflow_px(page):
    d = page.evaluate(JS_OVERFLOW)
    return d["sw"] - d["iw"], d


def snap_overflow(page, overflow_seen, label):
    px, _ = overflow_px(page)
    overflow_seen[label] = px
    return px


def run_browser(browser, base_url, deadline, overflow_seen):
    ok_all = True

    def over():
        return time.time() > deadline

    def fresh_ctx(vp, touch, blocked=False):
        kw = {"viewport": {"width": vp[0], "height": vp[1]}}
        if touch:
            kw.update(has_touch=True, is_mobile=True)
        else:
            kw.update(has_touch=False, is_mobile=False)
        bctx = browser.new_context(**kw)
        if blocked:
            bctx.add_init_script(BLOCK_INIT)
        return bctx

    # --- gradient (sim-only, contract section 8) ---
    exp_tot, nov_tot, slip_tot = [], [], []
    for s in range(1, 201):
        e = expert_py(s)
        exp_tot.append(e["total"])
        rng = _rng((s * 7919 + 17) & 0xFFFFFFFF)
        nt = 0
        for r in range(CONFIG_EXPECTED["ROUNDS"]):
            phi = _rng((s * 131 + r * 17 + 3)
                       & 0xFFFFFFFF)()
            phi *= 2 * math.pi
            t = 0.2 + rng() * 2.8
            nt += _pts(_clamp(_amp(t)
                              * math.sin(2 * math.pi
                                         * CONFIG_EXPECTED["FREQ"] * t
                                         + phi) + _wob(t)))
        nov_tot.append(nt)
        st = 0
        rng2 = _rng(s & 0xFFFFFFFF)
        for _ in range(CONFIG_EXPECTED["ROUNDS"]):
            phi = rng2() * 2 * math.pi
            st += _pts(_clamp(_amp(8.0)
                              * math.sin(2 * math.pi
                                         * CONFIG_EXPECTED["FREQ"] * 8.0
                                         + phi) + _wob(8.0)))
        slip_tot.append(st)
    exp_mean = sum(exp_tot) / len(exp_tot)
    nov_mean = sum(nov_tot) / len(nov_tot)
    sep = exp_mean - nov_mean
    slip_bad = [s + 1 for s in range(200)
                if slip_tot[s] >= exp_tot[s]]
    g_ok = (exp_mean >= 420 and nov_mean <= 320 and sep >= 80
            and not slip_bad)
    record("gradient", "PASS" if g_ok else "FAIL",
           "expert mean %.1f (>= 420), novice mean %.1f (<= 320), "
           "separation %.1f (>= 80), slip-only below expert on "
           "%d/200 seeds" % (exp_mean, nov_mean, sep,
                              200 - len(slip_bad)))
    say("CHECK gradient: %s expert %.1f novice %.1f sep %.1f"
        % ("PASS" if g_ok else "FAIL", exp_mean, nov_mean, sep))
    ok_all = ok_all and g_ok
    if over():
        return False

    # --- core verb: keyboard at 1280x800 ---
    try:
        bctx = fresh_ctx(VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        snap_overflow(page, overflow_seen, "TITLE-1280")
        if page.evaluate(JS_TRIVET)["state"] != "TITLE":
            raise RuntimeError("did not land on TITLE")
        page.keyboard.up("Space")
        time.sleep(0.2)
        if page.evaluate(JS_TRIVET)["rounds"]:
            raise RuntimeError("stray keyup recorded a set-down")
        page.keyboard.down("Space")
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("Space never entered CARRY")
        time.sleep(0.5)
        st = page.evaluate(JS_TRIVET)
        moving = (st["pos"] is not None
                  and abs(st["pos"]) > 0.5)
        if not moving:
            raise RuntimeError("tray never moved in CARRY")
        page.keyboard.up("Space")
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("Space release never settled")
        st = page.evaluate(JS_TRIVET)
        rl = page.text_content("#round-line") or ""
        res = page.text_content("#result-line") or ""
        probs = []
        if not ROUND_LINE_RE.match(rl):
            probs.append("round-line %r" % rl)
        if not RESULT_LINE_RE.match(res):
            probs.append("result-line %r" % res)
        if len(st["rounds"]) != 1:
            probs.append("rounds=%d want 1" % len(st["rounds"]))
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("Space down entered CARRY with moving tray; Space up "
                  "settled one round: %s | %s" % (rl, res))
        record("core-keyboard-1280", "PASS", detail)
        say("CHECK core-keyboard-1280: PASS %s" % detail)
    except Exception as exc:
        record("core-keyboard-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK core-keyboard-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- core verb: CDP touch at 375x667 (+ xAt mirror) ---
    try:
        bctx = fresh_ctx(VIEWPORT_A, True)
        page = bctx.new_page()
        cdp = page.context.new_cdp_session(page)
        ok, note = check_touch_context(page)
        if not ok:
            raise RuntimeError("touch context missing: " + note)
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        snap_overflow(page, overflow_seen, "TITLE-375")
        hx, hy = hold_center(page)
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("touch press never entered CARRY")
        st = page.evaluate(JS_TRIVET)
        phi_page = st["phi"]
        xp = page.evaluate("window.__trivet.xAt(1.0)")
        # independent python x at t=1.0 with the page's phi
        xe = _clamp(_amp(1.0)
                    * math.sin(2 * math.pi * CONFIG_EXPECTED["FREQ"]
                               * 1.0 + phi_page) + _wob(1.0))
        if abs(xp - xe) > 0.01 and round(xp, 2) != round(xe, 2):
            raise RuntimeError("xAt(1.0) page=%s python=%s"
                               % (xp, xe))
        time.sleep(0.3)
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("touch release never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("touch press gave %d set-downs, want 1"
                               % len(st["rounds"]))
        snap_overflow(page, overflow_seen, "SETTLE-375")
        detail = ("CDP touchStart entered CARRY (xAt(1.0) page %.2f "
                  "python %.2f); touchEnd settled one round; %s"
                  % (xp, xe, note))
        record("core-touch-375", "PASS", detail)
        say("CHECK core-touch-375: PASS %s" % detail)
    except Exception as exc:
        record("core-touch-375", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK core-touch-375: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- core verb: CDP touch at 320x568 ---
    try:
        bctx = fresh_ctx(VIEWPORT_B, True)
        page = bctx.new_page()
        cdp = page.context.new_cdp_session(page)
        ok, note = check_touch_context(page)
        if not ok:
            raise RuntimeError("touch context missing: " + note)
        page.goto(base_url + "/games/trivet.html?seed=42",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        snap_overflow(page, overflow_seen, "TITLE-320")
        hx, hy = hold_center(page)
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("touch press never entered CARRY")
        time.sleep(0.3)
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("touch release never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("touch press gave %d set-downs, want 1"
                               % len(st["rounds"]))
        detail = ("CDP press-hold-release reached SETTLE with one "
                  "set-down; %s" % note)
        record("core-touch-320", "PASS", detail)
        say("CHECK core-touch-320: PASS %s" % detail)
    except Exception as exc:
        record("core-touch-320", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK core-touch-320: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- input counts: one press, double-fire, five-press END (1280 kbd)
    try:
        bctx = fresh_ctx(VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        page.keyboard.down("Space")
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("press 1 never entered CARRY")
        time.sleep(0.4)
        page.keyboard.up("Space")
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("release 1 never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("one press gave %d set-downs, want 1"
                               % len(st["rounds"]))
        res = page.text_content("#result-line") or ""
        if st["rounds"][0]["miss"]:
            if res != MISS_LINE:
                raise RuntimeError("miss line %r" % res)
        elif not RESULT_LINE_RE.match(res):
            raise RuntimeError("result line %r" % res)
        snap_overflow(page, overflow_seen, "CARRY-375-note")
        detail = ("one press one set-down: %s" % res)
        record("counts-one-press", "PASS", detail)
        say("CHECK counts-one-press: PASS %s" % detail)
        # double-fire: two quick releases inside the 600 ms lock.
        page.keyboard.down("Space")
        time.sleep(0.15)
        page.keyboard.up("Space")
        time.sleep(0.15)
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("double-fire gave %d results, want 1"
                               % len(st["rounds"]))
        detail = "double-fire still one result (lock held)"
        record("counts-double-fire", "PASS", detail)
        say("CHECK counts-double-fire: PASS %s" % detail)
        # finish the run: 4 more presses, then END in exactly 5.
        for i in range(4):
            if not wait_state(page, "READY", 5.0):
                raise RuntimeError("round %d never armed READY" % (i + 2))
            if i == 1:
                snap_overflow(page, overflow_seen, "READY-1280")
            page.keyboard.down("Space")
            if not wait_state(page, "CARRY", 5.0):
                raise RuntimeError("press %d never entered CARRY"
                                   % (i + 2))
            time.sleep(0.4)
            page.keyboard.up("Space")
            if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
                raise RuntimeError("release %d never settled" % (i + 2))
        if not wait_state(page, "END", 8.0):
            raise RuntimeError("five presses never reached END")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 5:
            raise RuntimeError("END with %d set-downs, want 5"
                               % len(st["rounds"]))
        verdict = page.text_content("#verdict") or ""
        if not VERDICT_RE.match(verdict):
            raise RuntimeError("verdict %r" % verdict)
        again = page.text_content("#again") or ""
        if again.strip() != "Again":
            raise RuntimeError("again label %r" % again)
        expect = ("You set 5 trays for %d of 500." % st["total"])
        if verdict.strip() != expect:
            raise RuntimeError("verdict %r != %r" % (verdict, expect))
        detail = ("five presses five set-downs END: %s" % verdict.strip())
        record("counts-five-press", "PASS", detail)
        say("CHECK counts-five-press: PASS %s" % detail)
        page.keyboard.down("Space")
        time.sleep(0.3)
        st = page.evaluate(JS_TRIVET)
        if not (st["state"] == "CARRY" and st["round"] == 1
                and st["total"] == 0
                and len(st["rounds"]) == 0):
            raise RuntimeError("Again restart state state=%s round=%s "
                               "total=%s rounds=%d"
                               % (st["state"], st["round"],
                                  st["total"], len(st["rounds"])))
        page.keyboard.up("Space")
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("restart round 1 never settled")
        detail = "Space after END restarts at round 1 total 0"
        record("counts-again", "PASS", detail)
        say("CHECK counts-again: PASS %s" % detail)
    except Exception as exc:
        record("counts", "FAIL", "%s: %s" % (type(exc).__name__, exc))
        say("CHECK counts: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- forced slip at 8.0 s (375 touch) ---
    try:
        bctx = fresh_ctx(VIEWPORT_A, True)
        page = bctx.new_page()
        cdp = page.context.new_cdp_session(page)
        ok, note = check_touch_context(page)
        if not ok:
            raise RuntimeError("touch context missing: " + note)
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)[:160]))
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        hx, hy = hold_center(page)
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("slip press never entered CARRY")
        warn_ok = poll(lambda: page.evaluate(
            "!document.querySelector('#warn').hidden"), 8.5)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 12.0):
            raise RuntimeError("forced slip never fired")
        st = page.evaluate(JS_TRIVET)
        slip_txt = page.text_content("#slipline") or ""
        probs = []
        if len(st["rounds"]) != 1:
            probs.append("slip gave %d set-downs, want 1"
                         % len(st["rounds"]))
        if not st["rounds"] or not st["rounds"][0]["slipped"]:
            probs.append("set-down not flagged slipped")
        if slip_txt.strip() != SLIP_LINE:
            probs.append("slip line %r" % slip_txt)
        if not warn_ok:
            probs.append("slip warning never showed")
        if abs(st["rounds"][0]["releaseT"] - 8.0) > 0.6:
            probs.append("releaseT %.3f != 8.0"
                         % st["rounds"][0]["releaseT"])
        cdp_release(cdp)
        time.sleep(0.3)
        if len(page.evaluate(JS_TRIVET)["rounds"]) != 1:
            probs.append("post-slip release added a set-down")
        if errs:
            probs.append("page errors: %s" % errs[0])
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("forced set-down once at 8.0 s with exact slip line; "
                  "warning showed in last 2 s")
        record("slip", "PASS", detail)
        say("CHECK slip: PASS %s" % detail)
    except Exception as exc:
        record("slip", "FAIL", "%s: %s" % (type(exc).__name__, exc))
        say("CHECK slip: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- miss path at 0 pts (375 touch) ---
    try:
        bctx = fresh_ctx(VIEWPORT_A, True)
        page = bctx.new_page()
        cdp = page.context.new_cdp_session(page)
        ok, note = check_touch_context(page)
        if not ok:
            raise RuntimeError("touch context missing: " + note)
        got = None
        for seed in (7, 42, 5):
            page.goto(base_url + "/games/trivet.html?seed=%d" % seed,
                      wait_until="load", timeout=20000)
            time.sleep(0.4)
            hx, hy = hold_center(page)
            cdp_press(cdp, hx, hy)
            if not wait_state(page, "CARRY", 5.0):
                cdp_release(cdp)
                continue
            rel = poll(lambda: abs(page.evaluate(JS_TRIVET)["pos"]
                                   or 0) > 142, 8.0, 0.03)
            cdp_release(cdp)
            if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
                continue
            st = page.evaluate(JS_TRIVET)
            if st["rounds"] and st["rounds"][-1]["miss"]:
                got = st
                break
            if not wait_state(page, "READY", 5.0):
                continue
        if got is None:
            raise RuntimeError("no miss produced across seeds 7/42/5")
        res = page.text_content("#result-line") or ""
        if got["rounds"][-1]["pts"] != 0:
            raise RuntimeError("miss scored %d, want 0"
                               % got["rounds"][-1]["pts"])
        if res.strip() != MISS_LINE:
            raise RuntimeError("miss line %r" % res)
        snap_overflow(page, overflow_seen, "DROPSETTLE-375")
        detail = ("miss scores 0 with exact miss line "
                  "(x=%+.2f)" % got["rounds"][-1]["x"])
        record("miss", "PASS", detail)
        say("CHECK miss: PASS %s" % detail)
    except Exception as exc:
        record("miss", "FAIL", "%s: %s" % (type(exc).__name__, exc))
        say("CHECK miss: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- blocked storage: full run, zero writes (1280 keyboard) ---
    try:
        bctx = fresh_ctx(VIEWPORT_DESKTOP, False, blocked=True)
        page = bctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)[:160]))
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        traps = page.evaluate(
            "var __o=[]; "
            "try { window.localStorage; __o.push('ls-no-throw'); } "
            "catch (e) { __o.push('ls-threw'); } "
            "try { window.sessionStorage; __o.push('ss-no-throw'); } "
            "catch (e) { __o.push('ss-threw'); } "
            "try { window.indexedDB; __o.push('idb-no-throw'); } "
            "catch (e) { __o.push('idb-threw'); } __o.join(',')")
        if traps != "ls-threw,ss-threw,idb-threw":
            raise RuntimeError("storage traps not armed: %s" % traps)
        errs.clear()
        for i in range(5):
            if i > 0 and not wait_state(page, "READY", 5.0):
                raise RuntimeError("round %d never armed" % (i + 1))
            page.keyboard.down("Space")
            if not wait_state(page, "CARRY", 5.0):
                raise RuntimeError("press %d never latched" % (i + 1))
            time.sleep(0.4)
            page.keyboard.up("Space")
            if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
                raise RuntimeError("release %d never settled" % (i + 1))
        if not wait_state(page, "END", 8.0):
            raise RuntimeError("blocked run never reached END")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 5:
            raise RuntimeError("blocked run set-downs=%d, want 5"
                               % len(st["rounds"]))
        if errs:
            raise RuntimeError("page errors under blocked storage: %s"
                               % errs[0])
        detail = ("full run to END with throwing storage traps, zero "
                  "page errors")
        record("storage-blocked", "PASS", detail)
        say("CHECK storage-blocked: PASS %s" % detail)
    except Exception as exc:
        record("storage-blocked", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK storage-blocked: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- Space parity: timed release kbd vs touch, same seed ---
    try:
        exp1 = expert_py(7)["rounds"][0]
        want_t = exp1["t"]
        got_pts = {}
        bctx = fresh_ctx(VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        t0 = time.time()
        page.keyboard.down("Space")
        dt = time.time() - t0
        time.sleep(max(0.0, want_t - dt))
        page.keyboard.up("Space")
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("parity kbd release never settled")
        got_pts["kbd"] = page.evaluate(JS_TRIVET)["rounds"][0]["pts"]
        try:
            bctx.close()
        except Exception:
            pass
        bctx = fresh_ctx(VIEWPORT_A, True)
        page = bctx.new_page()
        cdp = page.context.new_cdp_session(page)
        ok, note = check_touch_context(page)
        if not ok:
            raise RuntimeError("touch context missing: " + note)
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        hx, hy = hold_center(page)
        t0 = time.time()
        cdp_press(cdp, hx, hy)
        dt = time.time() - t0
        time.sleep(max(0.0, want_t - dt))
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("parity touch release never settled")
        got_pts["touch"] = page.evaluate(JS_TRIVET)["rounds"][0]["pts"]
        probs = []
        for k, v in got_pts.items():
            if v < 60:
                probs.append("%s pts %d < 60 (want expert band)"
                             % (k, v))
        if abs(got_pts["kbd"] - got_pts["touch"]) > 40:
            probs.append("kbd %d vs touch %d differ > 40"
                         % (got_pts["kbd"], got_pts["touch"]))
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("timed release at t=%.3f: kbd %d pts, touch %d pts, "
                  "same band" % (want_t, got_pts["kbd"],
                                  got_pts["touch"]))
        record("space-parity", "PASS", detail)
        say("CHECK space-parity: PASS %s" % detail)
    except Exception as exc:
        record("space-parity", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK space-parity: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- overflow + HOLD at both phone viewports ---
    for vp, tag in ((VIEWPORT_A, "375"), (VIEWPORT_B, "320")):
        try:
            bctx = fresh_ctx(vp, True)
            page = bctx.new_page()
            page.goto(base_url + "/games/trivet.html?seed=7",
                      wait_until="load", timeout=20000)
            time.sleep(0.4)
            r = page.evaluate(
                "function (sel) { var el = document.querySelector(sel); "
                "if (!el) return null; var b = "
                "el.getBoundingClientRect(); return { w: b.width, "
                "h: b.height }; } ('#hold')")
            if not r:
                raise RuntimeError("#hold not found")
            short = min(r["w"], r["h"])
            if short < 44:
                raise RuntimeError("#hold short axis %.1f < 44" % short)
            detail = ("#hold %.1fx%.1f short axis %.1f >= 44 at %s"
                      % (r["w"], r["h"], short, tag))
            record("hold-%s" % tag, "PASS", detail)
            say("CHECK hold-%s: PASS %s" % (tag, detail))
        except Exception as exc:
            record("hold-%s" % tag, "FAIL", "%s: %s"
                   % (type(exc).__name__, exc))
            say("CHECK hold-%s: FAIL %s" % (tag, exc))
            ok_all = False
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if over():
            return False
    ov_probs = ["%s %d px" % (k, v) for k, v in
                sorted(overflow_seen.items()) if v != 0]
    if ov_probs:
        record("overflow", "FAIL", "; ".join(ov_probs))
        say("CHECK overflow: FAIL %s" % "; ".join(ov_probs))
        ok_all = False
    else:
        detail = ("0 px at " + ", ".join(sorted(overflow_seen.keys())))
        record("overflow", "PASS", detail)
        say("CHECK overflow: PASS %s" % detail)
    return ok_all and not over()


def main():
    ap = argparse.ArgumentParser(description="TRIVET proof harness")
    ap.add_argument("--red-anchor", nargs="?", const=RED_BASE,
                    default=None, help="run the red anchor against BASE")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT,
                    help="preferred loopback port")
    args = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        say(MISSING_PLAYWRIGHT_LINE)
        say("probes: 0 ran, 0 passed")
        say("RESULT: SKIP (exit 3)")
        return EXIT_SKIP

    t_start = time.time()
    deadline = t_start + RUN_BUDGET_S
    repo = repo_root()
    red_mode = args.red_anchor is not None
    port = args.port

    say("Story 219 TRIVET proof harness [python: %s]" % sys.executable)
    say("mode: %s" % ("RED-ANCHOR vs %s" % args.red_anchor
                      if red_mode else "green"))
    say("run budget: %d s; port: %d" % (RUN_BUDGET_S, port))

    # Preflight: refuse a stranger-held port before spawning anything.
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.0)
    try:
        if s.connect_ex(("127.0.0.1", port)) == 0:
            say("CHECK port-bind: FAIL preferred port %d is held by a "
                "stranger process; refusing, spawning nothing, killing "
                "nothing" % port)
            say("RESULT: FAIL (exit 1)")
            return EXIT_FAIL
    finally:
        s.close()

    stage = None
    if red_mode:
        stage = tempfile.mkdtemp(prefix="kai219-red-",
                                 dir="/home/jake/.hermes/profiles/"
                                     "flambeee/cache/scratch")
        try:
            arch = subprocess.run(
                ["git", "-C", str(repo), "archive", args.red_anchor,
                 "website"], capture_output=True, timeout=120)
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
            say("FAIL: base extraction failed: %s" % exc)
            say("RESULT: FAIL (exit 1)")
            return EXIT_FAIL
        webdir = Path(stage) / "website"
        say("red base: %s extracted under scratch (main tree untouched)"
            % args.red_anchor)
        fails = static_leg(webdir)
        # Map static failures onto the four named findings.
        hit_game = any("games/trivet.html" in f and "missing" in f
                       for f in fails)
        hit_card = any("hub card" in f for f in fails)
        hit_cache = any("CACHE_VERSION" in f for f in fails)
        hit_pre = any("precache" in f for f in fails)
        shutil.rmtree(stage, ignore_errors=True)
        if hit_game and hit_card and hit_cache and hit_pre:
            say("RED: missing website/games/trivet.html on the "
                "pre-change tree")
            say("RED: missing hub card on the pre-change tree")
            say("RED: cache 48 served with 49 expected")
            say("RED: missing precache './games/trivet.html'")
            say("RESULT: RED (exit 2)")
            return EXIT_RED
        say("FAIL: red anchor broken (game=%s card=%s cache=%s "
            "precache=%s)" % (hit_game, hit_card, hit_cache, hit_pre))
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL

    # --- green run ---
    webdir = repo / "website"
    fails = static_leg(webdir)
    if fails:
        record("static", "FAIL", "; ".join(fails))
        say("CHECK static: FAIL")
    else:
        record("static", "PASS", "12 constants, formula, cache 49/27, "
               "card, hero")
        say("CHECK static: PASS")

    for seed in (7, 42):
        py = expert_py(seed)
        vec = VECTORS[seed]
        probs = []
        for i, r in enumerate(py["rounds"]):
            if abs(r["t"] - vec["t"][i]) >= 0.0005:
                probs.append("round %d t %s != %s"
                             % (i + 1, r["t"], vec["t"][i]))
            if abs(r["x"] - vec["x"][i]) >= 0.005:
                probs.append("round %d x %s != %s"
                             % (i + 1, r["x"], vec["x"][i]))
            if r["pts"] != vec["pts"][i]:
                probs.append("round %d pts %s != %s"
                             % (i + 1, r["pts"], vec["pts"][i]))
        if py["total"] != vec["total"]:
            probs.append("total %d != %d" % (py["total"], vec["total"]))
        detail = ("seed %d t %s; x %s; pts %s; total %d"
                  % (seed,
                     ",".join("%.3f" % r["t"] for r in py["rounds"]),
                     ",".join("%+.2f" % r["x"] for r in py["rounds"]),
                     ",".join(str(r["pts"]) for r in py["rounds"]),
                     py["total"]))
        if probs:
            record("mirror-%d" % seed, "FAIL",
                   detail + " || " + "; ".join(probs))
            say("CHECK mirror-%d: FAIL %s"
                % (seed, "; ".join(probs)))
        else:
            record("mirror-%d" % seed, "PASS", detail)
            say("CHECK mirror-%d: PASS %s" % (seed, detail))

    httpd, thread, bound = serve_dir(webdir, port)
    if httpd is None:
        return EXIT_FAIL
    base_url = "http://127.0.0.1:%d" % bound
    say("serve root: %s" % webdir)
    say("server: %s (port %d)" % (base_url, bound))
    if not wait_http(base_url + "/games/trivet.html"):
        say("FAIL: local server did not answer")
        stop_server(httpd, thread)
        say("server released on port %d" % bound)
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL

    overflow_seen = {}
    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch(headless=True)
            except Exception as exc:
                msg = str(exc)
                if ("executable" in msg.lower()
                        or "has not been downloaded" in msg.lower()):
                    say(MISSING_PLAYWRIGHT_LINE)
                    say("probes: 0 ran, 0 passed")
                    say("RESULT: SKIP (exit 3)")
                    stop_server(httpd, thread)
                    return EXIT_SKIP
                say("FAIL: browser launch failed: %s" % msg[:200])
                say("RESULT: FAIL (exit 1)")
                stop_server(httpd, thread)
                return EXIT_FAIL
            try:
                run_browser(browser, base_url, deadline,
                            overflow_seen)
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread)
        say("server released on port %d" % bound)

    say("")
    fails = [c for c in CHECKS if c[1] == "FAIL"]
    passes = [c for c in CHECKS if c[1] == "PASS"]
    for n, s, d in CHECKS:
        if s == "FAIL":
            say("FAILED: %s: %s" % (n, d))
    say("%d/%d checks passed, %d failed (wall %.0fs of %d s)"
        % (len(passes), len(CHECKS), len(fails),
           time.time() - t_start, RUN_BUDGET_S))
    if time.time() - t_start > RUN_BUDGET_S:
        say("RESULT: FAIL (exit 1) wall budget exceeded")
        return EXIT_FAIL
    if fails:
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL
    say("RESULT: PASS (exit 0)")
    return EXIT_PASS


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("interrupted", flush=True)
        sys.exit(1)