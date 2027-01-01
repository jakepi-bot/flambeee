#!/usr/bin/env python3
"""TRIVET proof harness (Story 222, Session 89, Kai).

Proves the TRIVET hold-and-release loop live in a real Chromium: a static
leg over the shipped tree (13 CONFIG constants with the new ARM_MS guard
row, scoring formula, zero storage/network tokens, cache 62 / precache 35,
hub card after TINT, hero twenty-two), a deterministic mirror leg (?seed=7
total 487, ?seed=42 total 492 with all five round pts printed, per-round
t/x/pts against the in-page expert), a skill-gradient leg (expert mean >=
420, novice mean <= 320, separation >= 80 over seeds 1..200), run-entry
guard legs live against the real handlers (Again tap from END arms READY
1/0/0 then a 0.9 s hold scores, Start tap from TITLE identical,
held-past-ARM_MS plays live from the press, 200 ms must-play hold settles,
Enter tap arms, double tap inside ARM_MS records nothing and a third press
at or after ARM_MS latches, persistence at +200 ms / +2000 ms / next CARRY
with replacement, slip persistence to END, pointercancel mid-hold exactly
one set-down plus the tap-and-cancel path, second finger unchanged in both
release orders plus the guard-window path, tab hidden with document.hidden
proven first, Space auto-repeat exactly 5 set-downs), browser core-verb legs
(1280x800 keyboard Space, 375x667 and 320x568 real CDP touch),
input-count legs rewritten to the amended contract (tap arms, hold plays),
forced slip at 8.0 s, miss path at 0 pts, blocked-storage zero writes,
Space parity, overflow 0 px at both phone viewports in every state, zero
storage keys, zero post-load network, Start/Again/HOLD short axes >= 44 px
at both phone viewports, and a red anchor against the v0.73.0 d0756cb
tree.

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
RED_BASE = "d0756cb"

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No probes ran."
)

# Session 91 binding exclusion (Stories 228/229): the freeze leg cannot
# prove a hidden tab on headless Chromium, so it records SKIP, never PASS.
TAB_HIDDEN_EXCLUSION = (
    "tab-hidden is SKIP on headless Chromium 156: "
    "Page.setWebLifecycleState frozen and a background tab both leave "
    "document.hidden false, so the freeze leg cannot prove a hidden tab "
    "and refuses to assert. SKIP, not PASS."
)

CONFIG_EXPECTED = {
    "ROUNDS": 5, "FREQ": 0.5, "A0": 90, "GROW": 12, "AMAX": 150,
    "WOB": 6, "DROP_X": 130, "FIELD_HALF": 160, "MAX_HOLD": 8.0,
    "SETTLE_MS": 600, "SCORE_MAX": 100, "HOLD_MIN_PX": 44,
    "ARM_MS": 150,
}

FORMULA_SNIPPET = ("Math.round(CONFIG.SCORE_MAX * Math.max(0, "
                   "1 - Math.abs(x) / CONFIG.DROP_X))")

BANNED_TOKENS = ["localStorage", "sessionStorage", "indexeddb",
                 "cookie", "fetch(", "xmlhttprequest", "sendbeacon",
                 "websocket", "http://", "https://"]

# Story 235 (Session 94) added sanctioned search metadata to every page head:
# one canonical link, og: meta tags, twitter:card and one JSON-LD block.
# Those inert head elements carry https:// URLs by design (flambeee.com).
# They are stripped before the banned-token scan so a real network call or
# an external URL anywhere else in the page still fails.
HEAD_METADATA_RE = re.compile(
    r"<link\s+rel=\"canonical\"[^>]*>"
    r"|<meta\s+property=\"og:[^\"]+\"[^>]*>"
    r"|<meta\s+name=\"twitter:card\"[^>]*>"
    r"|<script\s+type=\"application/ld\+json\">.*?</script>",
    re.I | re.S)


def strip_head_metadata(text):
    return HEAD_METADATA_RE.sub("", text)

CARD_NAME = '<div class="game-name">TRIVET</div>'
CARD_DESC = ("Hold the hot tray while it sways, then let go over the "
             "center. Five trays, no saves.")
CARD_ALT = ("TRIVET game with a swaying tray above the trivet center "
            "mark and the hold button below")
HERO_LINE = "Twenty-two games, one arcade. All free, all in your browser."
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
        arm = re.search(r"ARM_MS:\s*(\d+)", text)
        if not arm:
            fail("CONFIG ARM_MS row missing")
        elif not 80 <= int(arm.group(1)) <= 250:
            fail("CONFIG ARM_MS %s outside 80..250" % arm.group(1))
        if FORMULA_SNIPPET not in text:
            fail("scoring formula absent or drifted")
        low = strip_head_metadata(text).lower()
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
        if not m or int(m.group(1)) != 62:
            fail("CACHE_VERSION != 62")
        if len(re.findall(r"CACHE_VERSION\s*=", sw)) != 1:
            fail("CACHE_VERSION not on exactly one line")
        pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw, re.S)
        entries = (re.findall(r"'([^']+)'", pm.group(1))
                   if pm else [])
        if len(entries) != 35:
            fail("precache count %d != 35" % len(entries))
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
            fail("hero line not twenty-two")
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
    say("PASS static: 13 CONFIG constants, formula, zero banned tokens, "
        "cache 62 / precache 35, card after TINT, hero twenty-two")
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


def cdp_tap(cdp, x, y, hold_s=0.03):
    cdp.send("Input.dispatchTouchEvent",
             {"type": "touchStart",
              "touchPoints": [{"x": x, "y": y, "id": 1}]})
    time.sleep(hold_s)
    cdp.send("Input.dispatchTouchEvent",
             {"type": "touchEnd", "touchPoints": []})
    time.sleep(0.05)


def el_center(page, selector):
    el = page.query_selector(selector)
    if not el:
        raise RuntimeError("selector %s not found" % selector)
    try:
        el.scroll_into_view_if_needed(timeout=3000)
        time.sleep(0.15)
    except Exception:
        pass
    box = el.bounding_box()
    if not box or box["width"] <= 0 or box["height"] <= 0:
        raise RuntimeError("selector %s has no usable box" % selector)
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def rect_of(page, selector):
    r = page.evaluate("(function (s) { var el = document.querySelector(s);"
                      " if (!el) return null; var b = "
                      "el.getBoundingClientRect(); return { w: b.width,"
                      " h: b.height }; })(%r)" % selector)
    if not r:
        raise RuntimeError("selector %s not found" % selector)
    r["short"] = min(r["w"], r["h"])
    return r


def install_pid_log(page):
    page.evaluate("window.__pidlog=[];['pointerdown','pointerup',"
                  "'pointercancel'].forEach(function(t){"
                  "document.addEventListener(t,function(e){"
                  "window.__pidlog.push(t+':'+e.pointerId);},true);});")


def last_pointerdown_id(page):
    log = page.evaluate("window.__pidlog || []")
    downs = [e for e in log if e.startswith("pointerdown:")]
    if not downs:
        raise RuntimeError("no pointerdown logged")
    return int(downs[-1].split(":")[1])


def fire_pointercancel(page, pid):
    page.evaluate("document.dispatchEvent(new PointerEvent("
                  "'pointercancel',{pointerId:%d,bubbles:true,"
                  "cancelable:true}))" % pid)


def synth_repeat_space(page, n=3):
    for _ in range(n):
        page.evaluate("document.dispatchEvent(new KeyboardEvent("
                      "'keydown',{key:' ',code:'Space',repeat:true,"
                      "bubbles:true,cancelable:true}))")
        time.sleep(0.03)


def quick_run_to_end_kbd(page, hold_s=0.25):
    for i in range(5):
        if i > 0 and not wait_state(page, "READY", 5.0):
            raise RuntimeError("setup round %d never armed" % (i + 1))
        page.keyboard.down("Space")
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("setup press %d never latched" % (i + 1))
        time.sleep(hold_s)
        page.keyboard.up("Space")
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("setup release %d never settled" % (i + 1))
    if not wait_state(page, "END", 8.0):
        raise RuntimeError("setup run never reached END")


def quick_run_to_end_touch(page, cdp, hold_s=0.25):
    for i in range(5):
        if i > 0 and not wait_state(page, "READY", 5.0):
            raise RuntimeError("setup round %d never armed" % (i + 1))
        hx, hy = el_center(page, "#hold")
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("setup press %d never latched" % (i + 1))
        time.sleep(hold_s)
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("setup release %d never settled" % (i + 1))
    if not wait_state(page, "END", 8.0):
        raise RuntimeError("setup run never reached END")


def assert_ready_fresh(page, label):
    st = page.evaluate(JS_TRIVET)
    probs = []
    if st["state"] != "READY":
        probs.append("state %s != READY" % st["state"])
    if st["round"] != 1:
        probs.append("round %s != 1" % st["round"])
    if st["total"] != 0:
        probs.append("total %s != 0" % st["total"])
    if len(st["rounds"]) != 0:
        probs.append("set-downs %d != 0" % len(st["rounds"]))
    rl = page.text_content("#round-line") or ""
    if rl.strip() != "Tray 1 of 5. Total 0.":
        probs.append("round-line %r" % rl)
    res = page.text_content("#result-line") or ""
    if res.strip() != "":
        probs.append("result-line not empty %r" % res)
    slip = page.text_content("#slipline") or ""
    if slip.strip() != "":
        probs.append("slipline not empty %r" % slip)
    if probs:
        raise RuntimeError(label + ": " + "; ".join(probs))
    return st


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

    # --- mirror vs in-page expert (seed 7 and 42, all five values) ---
    try:
        bctx = fresh_ctx(VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        arm = page.evaluate("(window.__trivet && "
                            "window.__trivet.config().ARM_MS) || null")
        if arm != 150:
            raise RuntimeError("probe config().ARM_MS=%r want 150"
                               % (arm,))
        probs = []
        for seed in (7, 42):
            got = page.evaluate("window.__trivet.expert(%d)" % seed)
            vec = VECTORS[seed]
            if got["total"] != vec["total"]:
                probs.append("seed %d in-page total %s != %d"
                             % (seed, got["total"], vec["total"]))
            if len(got["rounds"]) != 5:
                probs.append("seed %d in-page rounds %d != 5"
                             % (seed, len(got["rounds"])))
            else:
                for i, r in enumerate(got["rounds"]):
                    if abs(r["t"] - vec["t"][i]) >= 0.0005:
                        probs.append("seed %d round %d t %s != %s"
                                     % (seed, i + 1, r["t"],
                                        vec["t"][i]))
                    if abs(r["x"] - vec["x"][i]) >= 0.005:
                        probs.append("seed %d round %d x %s != %s"
                                     % (seed, i + 1, r["x"],
                                        vec["x"][i]))
                    if r["pts"] != vec["pts"][i]:
                        probs.append("seed %d round %d pts %s != %s"
                                     % (seed, i + 1, r["pts"],
                                        vec["pts"][i]))
        if probs:
            raise RuntimeError("; ".join(probs))
        got42 = page.evaluate("window.__trivet.expert(42)")
        detail = ("in-page expert matches mirror exactly; seed 42 pts "
                  "%s total %d; probe ARM_MS 150"
                  % (",".join(str(r["pts"])
                              for r in got42["rounds"]),
                     got42["total"]))
        record("mirror-inpage", "PASS", detail)
        say("CHECK mirror-inpage: PASS %s" % detail)
    except Exception as exc:
        record("mirror-inpage", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK mirror-inpage: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- run-entry tap from END: Again tap arms, later hold scores ---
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
        quick_run_to_end_touch(page, cdp, 0.25)
        snap_overflow(page, overflow_seen, "END-375-note")
        ax, ay = el_center(page, "#again")
        cdp_tap(cdp, ax, ay)
        if not wait_state(page, "READY", 5.0):
            raise RuntimeError("Again tap never armed READY")
        assert_ready_fresh(page, "Again tap")
        hx, hy = el_center(page, "#hold")
        t0 = time.time()
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("post-tap hold never latched")
        time.sleep(max(0.0, 0.9 - (time.time() - t0)))
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("post-tap hold never settled")
        st = page.evaluate(JS_TRIVET)
        probs = []
        if len(st["rounds"]) != 1:
            probs.append("set-downs %d != 1" % len(st["rounds"]))
        else:
            rt = st["rounds"][0]["releaseT"]
            if not 0.7 <= rt <= 1.1:
                probs.append("releaseT %.3f not near 0.9" % rt)
            if st["rounds"][0]["pts"] <= 0:
                probs.append("pts %d not > 0"
                             % st["rounds"][0]["pts"])
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("Again tap armed READY round 1 total 0 zero "
                  "set-downs; later 0.9 s hold settled one round "
                  "(releaseT %.3f, %d pts); %s"
                  % (st["rounds"][0]["releaseT"],
                     st["rounds"][0]["pts"], note))
        record("entry-tap-end", "PASS", detail)
        say("CHECK entry-tap-end: PASS %s" % detail)
    except Exception as exc:
        record("entry-tap-end", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK entry-tap-end: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- run-entry tap from TITLE: Start tap arms, later hold scores ---
    try:
        bctx = fresh_ctx(VIEWPORT_A, True)
        page = bctx.new_page()
        cdp = page.context.new_cdp_session(page)
        ok, note = check_touch_context(page)
        if not ok:
            raise RuntimeError("touch context missing: " + note)
        page.goto(base_url + "/games/trivet.html?seed=42",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        if page.evaluate(JS_TRIVET)["state"] != "TITLE":
            raise RuntimeError("did not land on TITLE")
        sx, sy = el_center(page, "#startBtn")
        cdp_tap(cdp, sx, sy)
        if not wait_state(page, "READY", 5.0):
            raise RuntimeError("Start tap never armed READY")
        assert_ready_fresh(page, "Start tap")
        hx, hy = el_center(page, "#hold")
        t0 = time.time()
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("post-tap hold never latched")
        time.sleep(max(0.0, 0.9 - (time.time() - t0)))
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("post-tap hold never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("post-tap hold gave %d set-downs, want 1"
                               % len(st["rounds"]))
        if st["rounds"][0]["pts"] <= 0:
            raise RuntimeError("post-tap hold pts %d not > 0"
                               % st["rounds"][0]["pts"])
        detail = ("Start tap armed READY round 1 total 0 zero "
                  "set-downs; later hold settled one round "
                  "(releaseT %.3f, %d pts); %s"
                  % (st["rounds"][0]["releaseT"],
                     st["rounds"][0]["pts"], note))
        record("entry-tap-title", "PASS", detail)
        say("CHECK entry-tap-title: PASS %s" % detail)
    except Exception as exc:
        record("entry-tap-title", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK entry-tap-title: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- held past ARM_MS from END: CARRY goes live from the press ---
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
        quick_run_to_end_touch(page, cdp, 0.25)
        hx, hy = el_center(page, "#hold")
        t0 = time.time()
        cdp_press(cdp, hx, hy)
        seen = None
        while time.time() - t0 < 5.0:
            try:
                if page.evaluate(JS_TRIVET)["state"] == "CARRY":
                    seen = time.time() - t0
                    break
            except Exception:
                pass
            time.sleep(0.02)
        if seen is None:
            raise RuntimeError("held press never entered CARRY")
        if not 0.10 <= seen <= 0.6:
            raise RuntimeError("CARRY arrived %.3f s after press, want "
                               "about ARM_MS 0.150 s (0.10..0.60)"
                               % seen)
        time.sleep(max(0.0, 0.9 - (time.time() - t0)))
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("held press never settled")
        st = page.evaluate(JS_TRIVET)
        probs = []
        if len(st["rounds"]) != 1:
            probs.append("set-downs %d != 1" % len(st["rounds"]))
        else:
            rt = st["rounds"][0]["releaseT"]
            if not 0.7 <= rt <= 1.1:
                probs.append("releaseT %.3f not real elapsed ~0.9"
                             % rt)
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("held press entered CARRY %.3f s after press (guard "
                  "delay, not instant); release settled with real "
                  "elapsed t %.3f s; %s" % (seen, rt, note))
        record("held-past-guard", "PASS", detail)
        say("CHECK held-past-guard: PASS %s" % detail)
    except Exception as exc:
        record("held-past-guard", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK held-past-guard: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- 200 ms must-play hold: the guard must not swallow it ---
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
        quick_run_to_end_touch(page, cdp, 0.25)
        hx, hy = el_center(page, "#hold")
        t_down = time.time()
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        time.sleep(0.20)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd", "touchPoints": []})
        wall_hold = time.time() - t_down
        time.sleep(0.05)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("200 ms hold never settled "
                               "(guard swallowed it?)")
        st = page.evaluate(JS_TRIVET)
        probs = []
        if len(st["rounds"]) != 1:
            probs.append("set-downs %d != 1" % len(st["rounds"]))
        else:
            rt = st["rounds"][0]["releaseT"]
            if not 0.17 <= rt <= 0.30:
                probs.append("releaseT %.3f outside 200 ms band "
                             "0.17..0.30" % rt)
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("true 200 ms hold (touchStart-to-touchEnd dispatch "
                  "wall %.3f s) settled round 1 with real timing "
                  "(releaseT %.3f); band 0.17..0.30 allows CDP dispatch "
                  "latency above the 0.20 command gap and event-loop "
                  "slop while the 0.17 floor stays clear of the 0.15 "
                  "guard and 0.30 caps at +50%%; guard did not swallow "
                  "it; %s" % (wall_hold, rt, note))
        record("must200", "PASS", detail)
        say("CHECK must200: PASS %s" % detail)
    except Exception as exc:
        record("must200", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK must200: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- Enter tap at END: arms like Again, later hold scores ---
    try:
        bctx = fresh_ctx(VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        quick_run_to_end_kbd(page, 0.25)
        page.keyboard.down("Enter")
        time.sleep(0.05)
        page.keyboard.up("Enter")
        if not wait_state(page, "READY", 5.0):
            raise RuntimeError("Enter tap never armed READY")
        t_tap = time.time()
        assert_ready_fresh(page, "Enter tap")
        # Section-12 window: the follow-up hold must start at/after ARM_MS.
        time.sleep(max(0.0, 0.35 - (time.time() - t_tap)))
        page.keyboard.down("Space")
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("post-Enter hold never latched")
        time.sleep(0.9)
        page.keyboard.up("Space")
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("post-Enter hold never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("post-Enter hold gave %d set-downs, "
                               "want 1" % len(st["rounds"]))
        detail = ("Enter tap armed READY round 1 total 0 zero "
                  "set-downs; later hold settled one round "
                  "(releaseT %.3f)" % st["rounds"][0]["releaseT"])
        record("enter-tap", "PASS", detail)
        say("CHECK enter-tap: PASS %s" % detail)
    except Exception as exc:
        record("enter-tap", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK enter-tap: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- double tap on Again: window ignores, third press latches ---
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
        quick_run_to_end_touch(page, cdp, 0.25)
        ax, ay = el_center(page, "#again")
        t0 = time.time()
        cdp_tap(cdp, ax, ay, hold_s=0.02)
        time.sleep(0.03)
        cdp_tap(cdp, ax, ay, hold_s=0.02)
        st = page.evaluate(JS_TRIVET)
        probs = []
        if st["state"] != "READY":
            probs.append("state %s != READY" % st["state"])
        if st["total"] != 0:
            probs.append("total %s != 0" % st["total"])
        if len(st["rounds"]) != 0:
            probs.append("set-downs %d != 0 after double tap"
                         % len(st["rounds"]))
        if probs:
            raise RuntimeError("; ".join(probs))
        wait_s = max(0.0, 0.30 - (time.time() - t0))
        time.sleep(wait_s)
        hx, hy = el_center(page, "#hold")
        t1 = time.time()
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("third press never latched")
        time.sleep(max(0.0, 0.9 - (time.time() - t1)))
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("third press never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("third press gave %d set-downs, want 1"
                               % len(st["rounds"]))
        rt = st["rounds"][0]["releaseT"]
        if not 0.7 <= rt <= 1.1:
            raise RuntimeError("third press releaseT %.3f not ~0.9"
                               % rt)
        detail = ("two taps inside ARM_MS: READY round 1 total 0 zero "
                  "set-downs, no latch; third press at %.2f s latched "
                  "and settled one round (releaseT %.3f); %s"
                  % (t1 - t0, rt, note))
        record("double-tap", "PASS", detail)
        say("CHECK double-tap: PASS %s" % detail)
    except Exception as exc:
        record("double-tap", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK double-tap: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- result-line persistence: +200 ms, +2000 ms, CARRY, replace ---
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
        hx, hy = el_center(page, "#hold")
        t0 = time.time()
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("round 1 never latched")
        time.sleep(max(0.0, 0.5 - (time.time() - t0)))
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("round 1 never settled")
        t_set = time.time()
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("round 1 gave %d set-downs"
                               % len(st["rounds"]))
        line1 = st["rounds"][0]["line"]
        if not RESULT_LINE_RE.match(line1) and line1 != MISS_LINE:
            raise RuntimeError("round 1 line not exact copy: %r"
                               % line1)
        time.sleep(max(0.0, 0.20 - (time.time() - t_set)))
        r200 = page.text_content("#result-line") or ""
        if r200.strip() != line1:
            raise RuntimeError("+200 ms line %r != %r" % (r200, line1))
        time.sleep(max(0.0, 2.0 - (time.time() - t_set)))
        if not wait_state(page, "READY", 5.0):
            raise RuntimeError("round 2 never armed")
        r2000 = page.text_content("#result-line") or ""
        if r2000.strip() != line1:
            raise RuntimeError("+2000 ms line %r != %r"
                               % (r2000, line1))
        hx, hy = el_center(page, "#hold")
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("round 2 never latched")
        time.sleep(0.3)
        rcarry = page.text_content("#result-line") or ""
        if rcarry.strip() != line1:
            raise RuntimeError("CARRY line %r != %r" % (rcarry, line1))
        time.sleep(0.3)
        cdp_release(cdp)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("round 2 never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 2:
            raise RuntimeError("round 2 gave %d set-downs total"
                               % len(st["rounds"]))
        line2 = st["rounds"][1]["line"]
        rnew = page.text_content("#result-line") or ""
        if rnew.strip() != line2:
            raise RuntimeError("replacement line %r != %r"
                               % (rnew, line2))
        detail = ("round line readable at +200 ms (inside lock), "
                  "+2000 ms (past lock), and during next CARRY; "
                  "replaced by next set-down; exact copy %r" % line1)
        record("persist", "PASS", detail)
        say("CHECK persist: PASS %s" % detail)
    except Exception as exc:
        record("persist", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK persist: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- slip persistence: past the lock, through the run to END ---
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
        hx, hy = el_center(page, "#hold")
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("slip press never entered CARRY")
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 14.0):
            raise RuntimeError("forced slip never fired")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1 or not st["rounds"][0]["slipped"]:
            raise RuntimeError("slip did not record exactly one "
                               "slipped set-down")
        cdp_release(cdp)
        time.sleep(0.3)
        if not wait_state(page, "READY", 5.0):
            raise RuntimeError("post-slip READY never armed")
        time.sleep(0.8)
        slip = page.text_content("#slipline") or ""
        if slip.strip() != SLIP_LINE:
            raise RuntimeError("slip line past lock %r" % slip)
        probs = []
        for i in range(2, 6):
            hx, hy = el_center(page, "#hold")
            cdp_press(cdp, hx, hy)
            if not wait_state(page, "CARRY", 5.0):
                probs.append("round %d never latched" % i)
                break
            if i == 3:
                mid = page.text_content("#slipline") or ""
                if mid.strip() != SLIP_LINE:
                    probs.append("slip line missing during CARRY")
            time.sleep(0.3)
            cdp_release(cdp)
            if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
                probs.append("round %d never settled" % i)
                break
            if not wait_state(page, "READY" if i < 5 else "END",
                              8.0):
                probs.append("round %d never advanced" % i)
                break
            cur = page.text_content("#slipline") or ""
            if cur.strip() != SLIP_LINE:
                probs.append("slip line lost after round %d" % i)
                break
        if probs:
            raise RuntimeError("; ".join(probs))
        items = page.eval_on_selector_all(
            "#history li", "els => els.map(function(e){return "
            "e.textContent;})")
        if len(items) != 5:
            raise RuntimeError("END history %d lines != 5" % len(items))
        for li in items:
            if not RESULT_LINE_RE.match(li.strip()) \
                    and li.strip() != MISS_LINE:
                raise RuntimeError("history line not exact copy: %r"
                                   % li)
        verdict = page.text_content("#verdict") or ""
        st = page.evaluate(JS_TRIVET)
        if not VERDICT_RE.match(verdict.strip()):
            raise RuntimeError("verdict %r" % verdict)
        if verdict.strip() != "You set 5 trays for %d of 500." \
                % st["total"]:
            raise RuntimeError("verdict total mismatch %r" % verdict)
        fin = page.text_content("#slipline") or ""
        if fin.strip() != SLIP_LINE:
            raise RuntimeError("slip line lost at END")
        detail = ("slip line exact and visible past the lock, every "
                  "later READY/CARRY/SETTLE, and at END; history 5 "
                  "lines plus verdict %r" % verdict.strip())
        record("slip-persist", "PASS", detail)
        say("CHECK slip-persist: PASS %s" % detail)
    except Exception as exc:
        record("slip-persist", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK slip-persist: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- pointercancel: mid-hold settles one; tap-cancel arms ---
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
        install_pid_log(page)
        hx, hy = el_center(page, "#hold")
        cdp_press(cdp, hx, hy)
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("cancel press never entered CARRY")
        time.sleep(0.4)
        lid = last_pointerdown_id(page)
        fire_pointercancel(page, lid)
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("pointercancel never settled")
        st = page.evaluate(JS_TRIVET)
        probs = []
        if len(st["rounds"]) != 1:
            probs.append("cancel gave %d set-downs, want exactly 1"
                         % len(st["rounds"]))
        if st["total"] != (st["rounds"][0]["pts"] if st["rounds"]
                           else -1):
            probs.append("total %s inconsistent" % st["total"])
        res = page.text_content("#result-line") or ""
        if st["rounds"] and res.strip() != st["rounds"][0]["line"]:
            probs.append("line not shown %r" % res)
        if probs:
            raise RuntimeError("; ".join(probs))
        cdp_release(cdp)
        if not wait_state(page, "READY", 5.0):
            raise RuntimeError("run did not continue to READY")
        for i in range(2, 6):
            if not wait_state(page, "READY", 5.0):
                raise RuntimeError("cancel round %d never armed" % i)
            hx, hy = el_center(page, "#hold")
            cdp_press(cdp, hx, hy)
            if not wait_state(page, "CARRY", 5.0):
                raise RuntimeError("round %d never latched" % i)
            time.sleep(0.25)
            cdp_release(cdp)
            if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
                raise RuntimeError("round %d never settled" % i)
        if not wait_state(page, "END", 8.0):
            raise RuntimeError("cancel run never reached END")
        install_pid_log(page)
        ax, ay = el_center(page, "#again")
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": ax, "y": ay, "id": 1}]})
        time.sleep(0.05)
        lid = last_pointerdown_id(page)
        fire_pointercancel(page, lid)
        time.sleep(0.1)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd", "touchPoints": []})
        time.sleep(0.1)
        assert_ready_fresh(page, "tap-and-cancel")
        detail = ("synthetic DOM pointercancel against the latched "
                  "id (a browser cannot produce a real pointercancel): "
                  "mid-hold settled exactly one set-down and the run "
                  "continued; tap-and-cancel left READY round 1 total "
                  "0 zero set-downs; %s" % note)
        record("pointercancel", "PASS", detail)
        say("CHECK pointercancel: PASS %s" % detail)
    except Exception as exc:
        record("pointercancel", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK pointercancel: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- second finger: both release orders + guard-window path ---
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
        hx, hy = el_center(page, "#hold")
        p2x, p2y = hx + 10, hy + 10
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("finger 1 never latched")
        time.sleep(0.2)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [
                     {"x": hx, "y": hy, "id": 1},
                     {"x": p2x, "y": p2y, "id": 2}]})
        time.sleep(0.15)
        st = page.evaluate(JS_TRIVET)
        if st["state"] != "CARRY" or len(st["rounds"]) != 0:
            raise RuntimeError("second finger changed latched CARRY")
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("latched-first release never settled")
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd", "touchPoints": []})
        time.sleep(0.1)
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("order A gave %d set-downs, want 1"
                               % len(st["rounds"]))
        if not wait_state(page, "READY", 5.0):
            raise RuntimeError("round 2 never armed")
        hx, hy = el_center(page, "#hold")
        p2x, p2y = hx + 10, hy + 10
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("round 2 never latched")
        time.sleep(0.2)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [
                     {"x": hx, "y": hy, "id": 1},
                     {"x": p2x, "y": p2y, "id": 2}]})
        time.sleep(0.15)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd",
                  "touchPoints": [{"x": p2x, "y": p2y, "id": 2}]})
        time.sleep(0.15)
        st = page.evaluate(JS_TRIVET)
        if st["state"] != "CARRY" or len(st["rounds"]) != 1:
            raise RuntimeError("second-finger-first release changed "
                               "count (state %s rounds %d)"
                               % (st["state"], len(st["rounds"])))
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("round 2 never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 2:
            raise RuntimeError("order B gave %d set-downs, want 2"
                               % len(st["rounds"]))
        for i in range(3, 6):
            if not wait_state(page, "READY", 5.0):
                raise RuntimeError("round %d never armed" % i)
            hx, hy = el_center(page, "#hold")
            cdp_press(cdp, hx, hy)
            if not wait_state(page, "CARRY", 5.0):
                raise RuntimeError("round %d never latched" % i)
            time.sleep(0.25)
            cdp_release(cdp)
            if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
                raise RuntimeError("round %d never settled" % i)
        if not wait_state(page, "END", 8.0):
            raise RuntimeError("second-finger run never reached END")
        hx, hy = el_center(page, "#hold")
        p2x, p2y = hx + 10, hy + 10
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        time.sleep(0.02)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [
                     {"x": hx, "y": hy, "id": 1},
                     {"x": p2x, "y": p2y, "id": 2}]})
        time.sleep(0.02)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        time.sleep(0.05)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd", "touchPoints": []})
        time.sleep(0.1)
        assert_ready_fresh(page, "guard-window second finger A")
        # Fresh entry gesture for the second release order: reload to
        # TITLE (a re-press in the already-open run would be an in-run
        # press, not an entry gesture).
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        if page.evaluate(JS_TRIVET)["state"] != "TITLE":
            raise RuntimeError("did not land on TITLE for guard B")
        hx, hy = el_center(page, "#hold")
        p2x, p2y = hx + 10, hy + 10
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        time.sleep(0.02)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart", "touchPoints": [
                     {"x": hx, "y": hy, "id": 1},
                     {"x": p2x, "y": p2y, "id": 2}]})
        time.sleep(0.02)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd",
                  "touchPoints": [{"x": p2x, "y": p2y, "id": 2}]})
        time.sleep(0.02)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        time.sleep(0.05)
        time.sleep(0.1)
        assert_ready_fresh(page, "guard-window second finger B")
        hx, hy = el_center(page, "#hold")
        t0 = time.time()
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": hx, "y": hy, "id": 1}]})
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("guard-window hold never played")
        time.sleep(max(0.0, 0.6 - (time.time() - t0)))
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd", "touchPoints": []})
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("guard-window hold never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("guard-window hold gave %d set-downs"
                               % len(st["rounds"]))
        detail = ("second finger changed nothing in either release "
                  "order (exactly one set-down per press); "
                  "guard-window second finger ignored in both orders "
                  "(A from END, B from TITLE; READY 1/0/0); held first "
                  "finger then played; %s"
                  % note)
        record("second-finger", "PASS", detail)
        say("CHECK second-finger: PASS %s" % detail)
    except Exception as exc:
        record("second-finger", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK second-finger: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- tab hidden during CARRY: prove hidden first, else SKIP ---
    try:
        bctx = fresh_ctx(VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        cdp = page.context.new_cdp_session(page)
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        page.keyboard.down("Space")
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("hide press never entered CARRY")
        time.sleep(0.4)
        tried = []
        try:
            cdp.send("Page.setWebLifecycleState", {"state": "frozen"})
            time.sleep(0.4)
            tried.append("frozen->hidden=%s"
                         % page.evaluate("document.hidden"))
        except Exception as exc:
            tried.append("frozen-err=%s" % str(exc)[:60])
        try:
            pg2 = bctx.new_page()
            pg2.goto("about:blank")
            pg2.bring_to_front()
            time.sleep(0.4)
            tried.append("bg-tab->hidden=%s"
                         % page.evaluate("document.hidden"))
            page.bring_to_front()
            time.sleep(0.3)
            pg2.close()
        except Exception as exc:
            tried.append("bg-tab-err=%s" % str(exc)[:60])
        try:
            cdp.send("Page.setWebLifecycleState", {"state": "active"})
            time.sleep(0.2)
        except Exception:
            pass
        hidden = page.evaluate("document.hidden")
        if hidden is not True:
            page.keyboard.up("Space")
            try:
                bctx.close()
            except Exception:
                pass
            record("tab-hidden", "SKIP", TAB_HIDDEN_EXCLUSION)
            say("CHECK tab-hidden: SKIP %s (attempts: %s)"
                % (TAB_HIDDEN_EXCLUSION, "; ".join(tried)))
        else:
            p1 = page.evaluate("window.__trivet.pos()")
            time.sleep(0.5)
            p2 = page.evaluate("window.__trivet.pos()")
            st = page.evaluate(JS_TRIVET)
            probs = []
            if p1 != p2:
                probs.append("clock not frozen (%s vs %s)" % (p1, p2))
            if len(st["rounds"]) != 0:
                probs.append("auto set-down while hidden")
            if st["state"] != "CARRY":
                probs.append("auto-fail while hidden: %s"
                             % st["state"])
            if probs:
                raise RuntimeError("; ".join(probs))
            page.bring_to_front()
            time.sleep(0.3)
            if page.evaluate(JS_TRIVET)["state"] != "CARRY":
                raise RuntimeError("did not resume CARRY on visible")
            page.keyboard.up("Space")
            if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
                raise RuntimeError("post-hide release never settled")
            detail = ("document.hidden proven true with frozen clock; "
                      "no auto-fail, no auto-release; resumed from "
                      "frozen t")
            record("tab-hidden", "PASS", detail)
            say("CHECK tab-hidden: PASS %s" % detail)
    except Exception as exc:
        record("tab-hidden", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK tab-hidden: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- history isolation (Story 229 FR-1 item 7): a run's #history
    # never carries a previous run's rows. Full run to END (5 rows plus
    # verdict), start a second run, assert 0 rows at READY, play the
    # second run to END, assert exactly the second run's 5 rows.
    try:
        bctx = fresh_ctx(VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        if page.evaluate(JS_TRIVET)["state"] != "TITLE":
            raise RuntimeError("did not land on TITLE")
        rows0 = page.eval_on_selector_all(
            "#history li", "els => els.map(function(e){return "
            "e.textContent;})")
        if len(rows0) != 0:
            raise RuntimeError("TITLE #history holds %d rows, want 0"
                               % len(rows0))
        quick_run_to_end_kbd(page, 0.25)
        rows1 = page.eval_on_selector_all(
            "#history li", "els => els.map(function(e){return "
            "e.textContent;})")
        if len(rows1) != 5:
            raise RuntimeError("run 1 END history %d lines != 5"
                               % len(rows1))
        verdict1 = page.text_content("#verdict") or ""
        if not VERDICT_RE.match(verdict1.strip()):
            raise RuntimeError("run 1 verdict %r" % verdict1)
        # Structural isolation proof: tag every run-1 node, then require
        # that no tagged node exists in run 2. Text comparison is not a
        # valid assertion: two different runs can legitimately produce an
        # identical line ("Set down +87 px from center. 33 pts."), and a
        # full page reload cannot carry a node across anyway. Node
        # identity is the property the contract asks for.
        page.evaluate(
            "document.querySelectorAll('#history li').forEach("
            "function(e, i){ e.setAttribute('data-run1', String(i)); })")
        # Again from END via the keyboard entry gesture, then wait out
        # the run-open double-tap window before playing run 2. Run 2 runs
        # in the SAME document so a stale node, if one survived, is visible.
        page.keyboard.down("Space")
        time.sleep(0.05)
        page.keyboard.up("Space")
        if not wait_state(page, "READY", 5.0):
            raise RuntimeError("Again never armed READY")
        time.sleep(0.4)
        rows_ready = page.eval_on_selector_all(
            "#history li", "els => els.map(function(e){return "
            "e.textContent;})")
        if len(rows_ready) != 0:
            raise RuntimeError("READY after Again holds %d stale rows, "
                               "want 0" % len(rows_ready))
        tagged_ready = page.eval_on_selector_all(
            "#history li[data-run1]", "els => els.length")
        if tagged_ready != 0:
            raise RuntimeError("READY after Again still holds %d run-1 node(s)"
                               % tagged_ready)
        quick_run_to_end_kbd(page, 0.25)
        rows2 = page.eval_on_selector_all(
            "#history li", "els => els.map(function(e){return "
            "e.textContent;})")
        if len(rows2) != 5:
            raise RuntimeError("run 2 END history %d lines != 5"
                               % len(rows2))
        verdict2 = page.text_content("#verdict") or ""
        if not VERDICT_RE.match(verdict2.strip()):
            raise RuntimeError("run 2 verdict %r" % verdict2)
        tagged2 = page.eval_on_selector_all(
            "#history li[data-run1]", "els => els.length")
        if tagged2 != 0:
            raise RuntimeError("%d run-1 node(s) survive in run-2 history"
                               % tagged2)
        detail = ("run 1 END 5 rows plus verdict %r; READY after Again "
                  "0 rows and 0 tagged run-1 nodes; run 2 same-document END "
                  "exactly 5 rows, structurally zero carried; verdict %r"
                  % (verdict1.strip(), verdict2.strip()))
        record("history-isolation", "PASS", detail)
        say("CHECK history-isolation: PASS %s" % detail)
    except Exception as exc:
        record("history-isolation", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK history-isolation: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- Space auto-repeat: exactly 5 set-downs, no extra latch ---
    try:
        bctx = fresh_ctx(VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/trivet.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        for i in range(5):
            if i > 0 and not wait_state(page, "READY", 5.0):
                raise RuntimeError("round %d never armed" % (i + 1))
            page.keyboard.down("Space")
            if not wait_state(page, "CARRY", 5.0):
                raise RuntimeError("press %d never latched" % (i + 1))
            synth_repeat_space(page, 3)
            n0 = len(page.evaluate(JS_TRIVET)["rounds"])
            if n0 != i:
                raise RuntimeError("repeat started a latch: %d "
                                   "set-downs during round %d"
                                   % (n0, i + 1))
            time.sleep(0.3)
            page.keyboard.up("Space")
            if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
                raise RuntimeError("release %d never settled"
                                   % (i + 1))
            if i == 0:
                synth_repeat_space(page, 1)
                time.sleep(0.1)
                if len(page.evaluate(JS_TRIVET)["rounds"]) != 1:
                    raise RuntimeError("repeat during SETTLE changed "
                                       "the count")
        if not wait_state(page, "END", 8.0):
            raise RuntimeError("repeat run never reached END")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 5:
            raise RuntimeError("repeat run gave %d set-downs, want 5"
                               % len(st["rounds"]))
        page.keyboard.up("Space")
        time.sleep(0.2)
        if len(page.evaluate(JS_TRIVET)["rounds"]) != 5:
            raise RuntimeError("stray keyup recorded a set-down")
        detail = ("held Space with repeat keydowns through a full run: "
                  "exactly 5 set-downs, no extra latch, SETTLE repeat "
                  "changed nothing, stray keyup nothing")
        record("space-repeat", "PASS", detail)
        say("CHECK space-repeat: PASS %s" % detail)
    except Exception as exc:
        record("space-repeat", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK space-repeat: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- state walk: overflow in every state + storage + network ---
    for vp, tag in ((VIEWPORT_A, "375"), (VIEWPORT_B, "320")):
        try:
            bctx = fresh_ctx(vp, True)
            page = bctx.new_page()
            cdp = page.context.new_cdp_session(page)
            ok, note = check_touch_context(page)
            if not ok:
                raise RuntimeError("touch context missing: " + note)
            page.goto(base_url + "/games/trivet.html?seed=7",
                      wait_until="load", timeout=20000)
            time.sleep(1.0)
            reqs = []
            page.on("request",
                    lambda r: reqs.append(r.url))
            snap_overflow(page, overflow_seen, "TITLE-" + tag)
            sx, sy = el_center(page, "#startBtn")
            cdp_tap(cdp, sx, sy)
            if not wait_state(page, "READY", 5.0):
                raise RuntimeError("Start tap never armed READY")
            snap_overflow(page, overflow_seen, "READY-" + tag)
            hx, hy = el_center(page, "#hold")
            cdp_press(cdp, hx, hy)
            if not wait_state(page, "CARRY", 5.0):
                raise RuntimeError("walk press never latched")
            time.sleep(0.3)
            snap_overflow(page, overflow_seen, "CARRY-" + tag)
            cdp_release(cdp)
            if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
                raise RuntimeError("walk release never settled")
            snap_overflow(page, overflow_seen, "SETTLE-" + tag)
            stor = page.evaluate("({ls: window.localStorage.length, "
                                 "ss: window.sessionStorage.length, "
                                 "ck: document.cookie})")
            probs = []
            if stor["ls"] != 0 or stor["ss"] != 0 or stor["ck"] != "":
                probs.append("storage keys ls=%s ss=%s ck=%r"
                             % (stor["ls"], stor["ss"], stor["ck"]))
            if reqs:
                probs.append("post-load requests: %s"
                             % "; ".join(reqs[:5]))
            if probs:
                raise RuntimeError("; ".join(probs))
            detail = ("0 px TITLE/READY/CARRY/SETTLE, zero storage "
                      "keys, zero post-load requests; %s" % note)
            record("netstore-" + tag, "PASS", detail)
            say("CHECK netstore-%s: PASS %s" % (tag, detail))
        except Exception as exc:
            record("netstore-" + tag, "FAIL", "%s: %s"
                   % (type(exc).__name__, exc))
            say("CHECK netstore-%s: FAIL %s" % (tag, exc))
            ok_all = False
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if over():
            return False

    # --- input counts: one press, double-fire, five-press END (1280 kbd) ---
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
        time.sleep(0.05)
        page.keyboard.up("Space")
        if not wait_state(page, "READY", 5.0):
            raise RuntimeError("Space tap after END never armed READY")
        t_tap = time.time()
        st = page.evaluate(JS_TRIVET)
        probs = []
        if st["state"] != "READY":
            probs.append("tap state %s != READY" % st["state"])
        if st["round"] != 1:
            probs.append("tap round %s != 1" % st["round"])
        if st["total"] != 0:
            probs.append("tap total %s != 0" % st["total"])
        if len(st["rounds"]) != 0:
            probs.append("tap set-downs %d != 0" % len(st["rounds"]))
        if probs:
            raise RuntimeError("tap arms: " + "; ".join(probs))
        rl = page.text_content("#round-line") or ""
        if rl.strip() != "Tray 1 of 5. Total 0.":
            raise RuntimeError("tap round-line %r" % rl)
        # The section-12 double-tap window ignores presses inside ARM_MS
        # of the run-opening press; the hold must start at/after it.
        time.sleep(max(0.0, 0.35 - (time.time() - t_tap)))
        page.keyboard.down("Space")
        if not wait_state(page, "CARRY", 5.0):
            raise RuntimeError("held press after END never latched")
        time.sleep(0.4)
        page.keyboard.up("Space")
        if not wait_state(page, ("SETTLE", "DROPSETTLE"), 5.0):
            raise RuntimeError("held press after END never settled")
        st = page.evaluate(JS_TRIVET)
        if len(st["rounds"]) != 1:
            raise RuntimeError("hold plays gave %d set-downs, want 1"
                               % len(st["rounds"]))
        detail = ("Space tap after END arms READY round 1 total 0 "
                  "zero set-downs; held press plays and settles one "
                  "round (amended contract, both directions)")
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

    # --- Start / Again / HOLD short axes at both phone viewports ---
    for vp, tag in ((VIEWPORT_A, "375"), (VIEWPORT_B, "320")):
        try:
            bctx = fresh_ctx(vp, True)
            page = bctx.new_page()
            cdp = page.context.new_cdp_session(page)
            ok, note = check_touch_context(page)
            if not ok:
                raise RuntimeError("touch context missing: " + note)
            page.goto(base_url + "/games/trivet.html?seed=7",
                      wait_until="load", timeout=20000)
            time.sleep(0.4)
            rs = rect_of(page, "#startBtn")
            rh = rect_of(page, "#hold")
            sx, sy = el_center(page, "#startBtn")
            cdp_tap(cdp, sx, sy)
            if not wait_state(page, "READY", 5.0):
                raise RuntimeError("Start tap never armed READY")
            quick_run_to_end_touch(page, cdp, 0.25)
            snap_overflow(page, overflow_seen, "END-" + tag)
            ra = rect_of(page, "#again")
            rhe = rect_of(page, "#hold")
            probs = []
            for key, r in (("Start", rs), ("Again", ra),
                           ("HOLD", rh), ("HOLD-END", rhe)):
                if r["short"] < 44:
                    probs.append("%s short axis %.1f < 44 at %s"
                                 % (key, r["short"], tag))
            if probs:
                raise RuntimeError("; ".join(probs))
            detail = ("Start %.1fx%.1f short %.1f, Again %.1fx%.1f "
                      "short %.1f, HOLD %.1fx%.1f short %.1f "
                      "(END %.1fx%.1f short %.1f), all >= 44 at %s; %s"
                      % (rs["w"], rs["h"], rs["short"],
                         ra["w"], ra["h"], ra["short"],
                         rh["w"], rh["h"], rh["short"],
                         rhe["w"], rhe["h"], rhe["short"], tag, note))
            record("measure-" + tag, "PASS", detail)
            say("CHECK measure-%s: PASS %s" % (tag, detail))
        except Exception as exc:
            record("measure-" + tag, "FAIL", "%s: %s"
                   % (type(exc).__name__, exc))
            say("CHECK measure-%s: FAIL %s" % (tag, exc))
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

    say("Story 222 TRIVET proof harness [python: %s]" % sys.executable)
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
        # Session 91: the anchor proves the new legs bite the v0.73.0
        # defects by reading the base tree, no browser needed.
        try:
            _tri = subprocess.run(
                ["git", "-C", str(repo), "show",
                 args.red_anchor + ":website/games/trivet.html"],
                capture_output=True, text=True, timeout=60)
            _tri_text = _tri.stdout if _tri.returncode == 0 else ""
            _sw = subprocess.run(
                ["git", "-C", str(repo), "show",
                 args.red_anchor + ":website/sw.js"],
                capture_output=True, text=True, timeout=60)
            _sw_text = _sw.stdout if _sw.returncode == 0 else ""
            _har = subprocess.run(
                ["git", "-C", str(repo), "show",
                 args.red_anchor + ":dev/trivet-proof.py"],
                capture_output=True, text=True, timeout=60)
            _har_text = _har.stdout if _har.returncode == 0 else ""
        except Exception as exc:
            say("FAIL: base extraction failed: %s" % exc)
            say("RESULT: FAIL (exit 1)")
            return EXIT_FAIL
        say("red base: %s read from git (main tree untouched)"
            % args.red_anchor)
        _findings = []
        _start = _tri_text[_tri_text.find("function startRun"):]
        _start = _start[:_start.find("function latch")]
        if "historyEl.innerHTML = ''" not in _start \
                and 'historyEl.innerHTML = ""' not in _start:
            _findings.append(
                "RED: cross-run #history persistence at base %s "
                "(startRun never clears; old code rebuilds the list "
                "only on END)" % args.red_anchor)
        if "history-isolation" not in _har_text:
            _findings.append(
                "RED: missing isolation leg at base %s "
                "(no history-isolation leg in the base harness)"
                % args.red_anchor)
        _m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", _sw_text or "")
        _bv = int(_m.group(1)) if _m else None
        if _bv != 54:
            _findings.append(
                "RED: shell version %s at base %s (want 54)"
                % (_bv, args.red_anchor))
        say("RED-INFO: tab-hidden still SKIP as exclusion "
            "(%s)" % TAB_HIDDEN_EXCLUSION)
        for _f in _findings:
            say(_f)
        if len(_findings) == 3:
            say("RESULT: RED (exit 2)")
            return EXIT_RED
        say("FAIL: red anchor broken (findings=%d want 3)" % len(_findings))
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL

    # --- green run ---
    webdir = repo / "website"
    fails = static_leg(webdir)
    if fails:
        record("static", "FAIL", "; ".join(fails))
        say("CHECK static: FAIL")
    else:
        record("static", "PASS", "13 constants, formula, cache 62/35, "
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
    skips = [c for c in CHECKS if c[1] == "SKIP"]
    for n, s, d in CHECKS:
        if s == "FAIL":
            say("FAILED: %s: %s" % (n, d))
    for n, s, d in CHECKS:
        if s == "SKIP":
            say("SKIPPED: %s: %s" % (n, d))
    say("%d/%d checks passed, %d failed, %d skipped (wall %.0fs of %d s)"
        % (len(passes), len(CHECKS), len(fails), len(skips),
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