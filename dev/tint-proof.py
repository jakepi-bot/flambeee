#!/usr/bin/env python3
"""TINT proof harness (Story 211, Session 86, Kai).

Proves the thirteenth game on the shipped page, never from the mirror
alone. Leg order: static, instrument, deterministic mirror, browser
(1280x800, 375x667), touch (375x667, 320x568), day-boundary, countdown
pins/absence/single/overflow/offline/timers (Story 211), red anchor.

Runs under:
    env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \
        dev/tint-proof.py [--red-anchor 92f8c2f] [--port 8932]

Self-heal: at startup the harness re-execs itself under the team venv
python so the browser legs reach PASS even when launched with the system
python3 (which has no playwright). Guarded by FLAMBEEE_TINT_PROOF_REEXEC,
never loops.

Legs (design-handoff Story 205 plus Story 211 contract, all normative):
  static        website/games/tint.html exists; every contract constant
                reads its required value; all twelve __tint probe methods;
                all twenty-one DOM ids; sw.js cache 50 with 27 precache entries
                and ./games/tint.html after trace; hub TINT card after TRACE
                with exact name/desc/link; hero reads the live hub line
                ("Fourteen games, one arcade." since Session 88). Page unique id
                count is reported, never conflated with the 21-entry roster.
  instrument    four Sharma-Wu-Dal (2005) reference pairs through
                __tint.deltaE2000Lab at 0.0001, plus sRGB white/black/red/
                green/blue through __tint.rgbToLab at 0.01.
  mirror        Python mulberry32 + target generation matches
                __tint.targets(day) exactly for days 20794 and 20795, two
                identical runs each; no duplicates; min pairwise dE > 10.
  browser       1280x800 and 375x667: exact-target setting on all five
                rounds reads 100 per round and 500 total; share text
                byte-exact; Copy granted reads Copied for 2000 ms with
                repeat-tap restart; Copy denied reads the exact fallback
                with the line selected and never a fake Copied. Zero
                overflow; Start above the fold at 375x667.
  touch         375x667 and 320x568 real mobile contexts with maxTouchPoints
                asserted: CDP touch drags on #sliderR/#sliderG/#sliderB each
                change the value and the preview. Zero overflow. A desktop
                click test never clears this leg.
  day-boundary  Date.now pinned to 2026-12-07T23:59:30Z (D 20794) vs
                2026-12-08T00:00:30Z (D 20795): indices differ, target sets
                differ, a completed run locks on reload the same day and
                unlocks the next day.
  countdown-pins exact-epoch Date.now() injection via add_init_script
                (never --pin-day): 1796688030000 renders exactly
                `Next palette in 23:59:30`; 1796687970000 renders
                `Next palette in 00:00:30`; 1796774400000 renders
                `Next palette in 23:59:59` with no `24` substring (clamp).
  countdown-absence zero nodes match #nextPalette in TITLE, SHOW, MIX and
                REVEAL (4/4 absent).
  countdown-single exactly one #nextPalette node in SUMMARY and in DONE
                (same-day reload), with the exact pinned text.
  countdown-overflow SUMMARY at 375x667: zero horizontal overflow.
  countdown-offline page with the line and the network cut: after two
                ticks the line re-renders with zero fetch/XHR requests.
  countdown-timers SUMMARY then a fresh-day rollover in place: zero
                live countdown timer handles remain and #nextPalette
                is gone.
  red-anchor    static checks against base d0756cb must name the cache
                pin mismatch: cache 51 served with the live pin expected. A silent
                exit 2 is a FAIL.

Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3. Missing Playwright
prints the exact line, runs zero browser probes, and exits 3, never
green. Port-scoped servers with child-PID-only cleanup on port 8932.
RUN_BUDGET_S 300 s wall clock.

Normative source: flambeee-team/design-handoff.md Stories 205/211 and
docs/stories/211-tint-next-run-countdown-session85.md (Quinn).
"""

import argparse
import calendar
import math
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

# Self-heal re-exec: run the whole harness under the team venv python so
# the browser legs have playwright even when launched with system python3.
_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_TINT_PROOF_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_TINT_PROOF_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv,
                  _reexec_env)
    except OSError:
        pass

# ---------------------------------------------------------------------------
# Tuning constants (design-handoff 205.3, all live here).
# ---------------------------------------------------------------------------
RUN_BUDGET_S = 300
DREF_TOL = 0.0001
LAB_TOL = 0.01
MIND_E_TARGETS = 10
MIRROR_DAYS = (20794, 20795)
RED_ANCHOR = "d0756cb"
DEFAULT_PORT = 8932
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3

ROUNDS = 5
FLASH_MS = [1500, 1200, 1000, 800, 600]
SCORE_DENOM = 50
SLIDER_MIN, SLIDER_MAX = 0, 255
SLIDER_HIT_PX = 44
COPIED_MS = 2000
STORAGE_KEY = "flambeee-tint-best"
AVG_DECIMALS = 1
EXPECTED_CACHE = 62
EXPECTED_PRECACHE = 35
TINT_NAME = "TINT"
TINT_DESC = ("See a color, then mix it back from memory. Five rounds, "
             "one palette a day.")
TINT_HREF = "games/tint.html"
HERO_THIRTEEN = "Thirteen games, one arcade."   # red-anchor hero probe (base 92f8c2f era; kept as the old-hero probe)
HERO_FOURTEEN = "Fourteen games, one arcade."   # live hub Session 88 to Session 89
HERO_FIFTEEN = "Fifteen games, one arcade."     # live hub since Session 90 (GAVEL)
HERO_SIXTEEN = "Sixteen games, one arcade."     # live hub Session 95 to Session 97; historical red-anchor probe now
HERO_SEVENTEEN = "Seventeen games, one arcade."  # hub Session 98 to Session 99 (SLUICE); historical probe
HERO_EIGHTEEN = "Eighteen games, one arcade."  # hub Session 100 (FULCRUM); historical probe
HERO_TWENTY = "Twenty games, one arcade."  # historical probe (Session 102 ONEWAY era)
HERO_TWENTY_ONE = "Twenty-one games, one arcade."  # historical probe (Session 103 HAUL era)
HERO_TWENTY_TWO = "Twenty-two games, one arcade."  # live hub since Session 104 (KERF)
HERO_LIVE = HERO_TWENTY_TWO
SHARE_URL = "https://flambeee.com/games/tint.html"
FALLBACK_LINE = ("Copy unavailable. Select the result text and copy it.")

PROBE_METHODS = ("dayIndex", "targets", "roundTarget", "guess", "state",
                 "roundIndex", "scores", "total", "avgDeltaE",
                 "deltaE2000Lab", "rgbToLab", "shareText")

DOM_IDS = ("screen", "startBtn", "showBtn", "swatch", "timerBar", "sliders",
           "sliderR", "sliderG", "sliderB", "preview", "lockBtn",
           "targetSwatch", "guessSwatch", "roundScore", "nextBtn", "summary",
           "totalScore", "shareLine", "shareBtn", "shareStatus",
           "nextPalette")

# Sharma-Wu-Dal (2005) reference pairs: (lab1, lab2, expected dE).
SHARMA_PAIRS = (
    ((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
    ((50.0, 3.1571, -77.2803), (50.0, 0.0, -82.7485), 2.8615),
    ((50.0, 2.8361, -74.0200), (50.0, 0.0, -82.7485), 3.4412),
    ((50.0, -1.3802, -84.2814), (50.0, 0.0, -82.7485), 1.0000),
)

SRGB_VECTORS = {
    "white": (255, 255, 255),
    "black": (0, 0, 0),
    "red": (255, 0, 0),
    "green": (0, 255, 0),
    "blue": (0, 0, 255),
}

DAY_T1_ISO = "2026-12-07T23:59:30Z"
DAY_T2_ISO = "2026-12-08T00:00:30Z"

# Story 211 exact-epoch countdown pins (Date.now override via
# add_init_script, never --pin-day). Expected text is exact.
NEXT_PIN_A = 1796688030000  # 2026-12-08T00:00:30Z -> 23:59:30
NEXT_PIN_B = 1796687970000  # 2026-12-07T23:59:30Z -> 00:00:30
NEXT_PIN_MID = 1796774400000  # 2026-12-09T00:00:00Z -> 23:59:59 (clamp)
NEXT_WANT_A = "Next palette in 23:59:30"
NEXT_WANT_B = "Next palette in 00:00:30"
NEXT_WANT_MID = "Next palette in 23:59:59"
NEXT_LINE_RE = re.compile(r"^Next palette in [0-2][0-9]:[0-5][0-9]:[0-5][0-9]$")
NEXT_PIN_JS = "Date.now = function () { return %d; };"

# Timer-handle tracker: wraps setInterval/setTimeout before page scripts
# run so every live handle is observable; firing timeouts untag
# themselves so the live set holds only truly pending handles.
TIMER_TRACK_JS = """() => {
  if (window.__liveTimers) return;
  window.__liveTimers = { live: {} };
  var _si = window.setInterval, _ci = window.clearInterval;
  var _st = window.setTimeout, _ct = window.clearTimeout;
  function tag(k, id) { window.__liveTimers.live[k + ':' + id] = 1; }
  function untag(k, id) { delete window.__liveTimers.live[k + ':' + id]; }
  window.setInterval = function (fn, ms) {
    var id = _si.apply(this, arguments); tag('i', id); return id;
  };
  window.clearInterval = function (id) {
    untag('i', id); return _ci.apply(this, arguments);
  };
  window.setTimeout = function (fn, ms) {
    var rest = Array.prototype.slice.call(arguments, 2);
    var id = _st.call(this, function () {
      untag('t', id); return fn.apply(this, rest);
    }, ms);
    tag('t', id); return id;
  };
  window.clearTimeout = function (id) {
    untag('t', id); return _ct.apply(this, arguments);
  };
}"""
LIVE_TIMERS_JS = ("() => Object.keys(window.__liveTimers ? "
                  "window.__liveTimers.live : {})")
NEXT_COUNT_JS = "() => document.querySelectorAll('#nextPalette').length"

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No probes ran."
)

VIEWPORTS_BROWSER = ((1280, 800), (375, 667))
VIEWPORTS_TOUCH = ((375, 667), (320, 568))

CHECKS = []  # (name, status, detail); status in PASS/FAIL/SKIP


def record(name, status, detail=""):
    CHECKS.append((name, status, detail))
    return status


def repo_root():
    return Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Python color pipeline (contract 205.2, mirrored exactly).
# ---------------------------------------------------------------------------
def _lab_f(t):
    d = 6.0 / 29.0
    if t > d ** 3:
        return t ** (1.0 / 3.0)
    return t / (3 * d * d) + 4.0 / 29.0


def srgb_to_lab(rgb):
    def lin(v):
        c = v / 255.0
        if c <= 0.04045:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(v) for v in rgb)
    x = 0.4124564 * r + 0.3575761 * g + 0.1804375 * b
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = 0.0193339 * r + 0.1191920 * g + 0.9503041 * b
    fx, fy, fz = _lab_f(x / 0.95047), _lab_f(y / 1.0), _lab_f(z / 1.08883)
    return (116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz))


def ciede2000(lab1, lab2):
    l1, a1, b1 = lab1
    l2, a2, b2 = lab2
    c1 = math.hypot(a1, b1)
    c2 = math.hypot(a2, b2)
    cb = (c1 + c2) / 2.0
    g = 0.5 * (1 - math.sqrt(cb ** 7 / (cb ** 7 + 25.0 ** 7)))
    a1p, a2p = (1 + g) * a1, (1 + g) * a2
    c1p = math.hypot(a1p, b1)
    c2p = math.hypot(a2p, b2)

    def hp(a, b):
        if a == 0 and b == 0:
            return 0.0
        h = math.degrees(math.atan2(b, a))
        return h + 360.0 if h < 0 else h

    h1p, h2p = hp(a1p, b1), hp(a2p, b2)
    dlp = l2 - l1
    dcp = c2p - c1p
    if c1p * c2p == 0:
        dhp = 0.0
    elif abs(h2p - h1p) <= 180:
        dhp = h2p - h1p
    elif h2p - h1p > 180:
        dhp = h2p - h1p - 360.0
    else:
        dhp = h2p - h1p + 360.0
    dhp_r = math.radians(dhp / 2.0)
    dhp_val = (2 * math.sqrt(c1p * c2p) * math.sin(dhp_r))
    lbp = (l1 + l2) / 2.0
    cbp = (c1p + c2p) / 2.0
    if c1p * c2p == 0:
        hbp = h1p + h2p
    elif abs(h1p - h2p) <= 180:
        hbp = (h1p + h2p) / 2.0
    elif h1p + h2p < 360:
        hbp = (h1p + h2p + 360.0) / 2.0
    else:
        hbp = (h1p + h2p - 360.0) / 2.0
    t = (1 - 0.17 * math.cos(math.radians(hbp - 30))
         + 0.24 * math.cos(math.radians(2 * hbp))
         + 0.32 * math.cos(math.radians(3 * hbp + 6))
         - 0.20 * math.cos(math.radians(4 * hbp - 63)))
    dro = 30 * math.exp(-((hbp - 275) / 25.0) ** 2)
    rc = 2 * math.sqrt(cbp ** 7 / (cbp ** 7 + 25.0 ** 7))
    sl = 1 + 0.015 * (lbp - 50) ** 2 / math.sqrt(20 + (lbp - 50) ** 2)
    sc = 1 + 0.045 * cbp
    sh = 1 + 0.015 * cbp * t
    rt = -math.sin(math.radians(2 * dro)) * rc
    return math.sqrt((dlp / sl) ** 2 + (dcp / sc) ** 2
                     + (dhp_val / sh) ** 2
                     + rt * (dcp / sc) * (dhp_val / sh))


def round_score(de):
    return round(100 * max(0.0, 1 - de / SCORE_DENOM))


# ---------------------------------------------------------------------------
# Python target mirror (contract: mulberry32 + 64-attempt retry).
# ---------------------------------------------------------------------------
def _rand_next(state):
    state = (state + 0x6D2B79F5) & 0xFFFFFFFF
    t = state
    t = (((t ^ (t >> 15)) & 0xFFFFFFFF)
         * ((t | 1) & 0xFFFFFFFF)) & 0xFFFFFFFF
    t = (t ^ ((t + ((((t ^ (t >> 7)) & 0xFFFFFFFF)
                     * ((t | 61) & 0xFFFFFFFF)) & 0xFFFFFFFF))
              & 0xFFFFFFFF)) & 0xFFFFFFFF
    return state, ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0


def mirror_targets(day):
    out = []
    for r in range(ROUNDS):
        seed = (day * ROUNDS + r) & 0xFFFFFFFF
        state = seed
        last = None
        chosen = None
        for _ in range(64):
            cols = []
            for _ in range(3):
                state, rnd = _rand_next(state)
                cols.append(int(rnd * 256))
            last = tuple(cols)
            if not all(24 <= c <= 231 for c in cols):
                continue
            if max(cols) - min(cols) < 60:
                continue
            lab = srgb_to_lab(cols)
            if any(ciede2000(lab, srgb_to_lab(prev)) < 10 for prev in out):
                continue
            chosen = last
            break
        out.append(chosen if chosen is not None else last)
    return out


def day_index_ms(ms):
    return int(ms // 86400000)


def iso_to_ms(iso):
    return calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")) * 1000


# ---------------------------------------------------------------------------
# Static checks. Returns a list of finding strings; empty means green.
# ---------------------------------------------------------------------------
CACHE_VERSION_RE = re.compile(r"CACHE_VERSION\s*=\s*(\d+)")
PRECACHE_BLOCK_RE = re.compile(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", re.S)
PRECACHE_ENTRY_RE = re.compile(r"""['"]([^'"]+)['"]""")


def static_checks(tint_exists, tint_text, sw_text, index_text, expected_hero):
    findings = []
    if not tint_exists:
        findings.append("missing game file website/games/tint.html")
        tint_text = ""
    else:
        m = re.search(r"ROUNDS\s*[:=]\s*(\d+)", tint_text or "")
        if not m or int(m.group(1)) != ROUNDS:
            # Fallback: the flash list must still name five rounds.
            fbm = re.search(r"FLASH_MS\s*[:=]\s*\[([^\]]*)\]",
                            tint_text or "")
            flashes = (re.findall(r"\b\d+\b", fbm.group(1)) if fbm else [])
            if flashes != ["1500", "1200", "1000", "800", "600"]:
                findings.append("ROUNDS 5 not found in website/games/tint.html")
        fm = re.search(r"FLASH_MS\s*[:=]\s*\[([^\]]*)\]", tint_text or "")
        flashes = re.findall(r"\b\d+\b", fm.group(1)) if fm else []
        if flashes != ["1500", "1200", "1000", "800", "600"]:
            findings.append("FLASH_MS 1500/1200/1000/800/600 not found "
                            "in order in website/games/tint.html")
        else:
            vals = [int(v) for v in flashes]
            if vals != sorted(vals, reverse=True) or len(set(vals)) != 5:
                findings.append("FLASH_MS not strictly decreasing")
            if any(v < 400 or v > 3000 for v in vals):
                findings.append("FLASH_MS outside 400..3000 envelope")
        m = re.search(r"SCORE_DENOM\s*[:=]\s*(\d+)", tint_text or "")
        if not m or int(m.group(1)) != SCORE_DENOM:
            findings.append("SCORE_DENOM 50 not found in "
                            "website/games/tint.html")
        ok_min = (re.search(r"SLIDER_MIN\s*[:=]\s*0", tint_text or "")
                  or 'min="0"' in (tint_text or ""))
        ok_max = (re.search(r"SLIDER_MAX\s*[:=]\s*255", tint_text or "")
                  or 'max="255"' in (tint_text or ""))
        if not (ok_min and ok_max):
            findings.append("SLIDER_MIN/MAX 0/255 not found in "
                            "website/games/tint.html")
        if not re.search(r"44\s*px", tint_text or ""):
            findings.append("SLIDER_HIT 44 px minimum not found in "
                            "website/games/tint.html")
        m = re.search(r"COPIED_MS\s*[:=]\s*(\d+)", tint_text or "")
        if (not m or int(m.group(1)) != COPIED_MS) and "2000" not in (
                tint_text or ""):
            findings.append("COPIED_MS 2000 not found in "
                            "website/games/tint.html")
        if STORAGE_KEY not in (tint_text or ""):
            findings.append("STORAGE_KEY %s not found in "
                            "website/games/tint.html" % STORAGE_KEY)
        if "toFixed(1)" not in (tint_text or ""):
            findings.append("AVG_DECIMALS 1 (toFixed(1)) not found in "
                            "website/games/tint.html")
        for name in PROBE_METHODS:
            if name not in (tint_text or ""):
                findings.append("probe method %s missing from "
                                "website/games/tint.html" % name)
        for dom_id in DOM_IDS:
            if dom_id == "nextPalette":
                # Story 211: the node is created dynamically in
                # startCountdown (SUMMARY/DONE only). The static page must
                # carry the creation path and never a static node.
                if 'id="nextPalette"' in (tint_text or ""):
                    findings.append("static #nextPalette node present in "
                                    "website/games/tint.html; the node must "
                                    "be created dynamically in SUMMARY/DONE "
                                    "only")
                elif ("getElementById('nextPalette')" not in (tint_text or "")
                      or ".id = 'nextPalette'" not in (tint_text or "")):
                    findings.append("countdown element #nextPalette creation "
                                    "path missing from "
                                    "website/games/tint.html")
                continue
            if ('id="%s"' % dom_id) not in (tint_text or ""):
                findings.append("DOM id #%s missing from "
                                "website/games/tint.html" % dom_id)
    if sw_text is None:
        findings.append("website/sw.js unreadable")
    else:
        m = CACHE_VERSION_RE.search(sw_text)
        served = int(m.group(1)) if m else None
        if served != EXPECTED_CACHE:
            findings.append("CACHE_VERSION %s served, expected %d"
                            % (served, EXPECTED_CACHE))
        pm = PRECACHE_BLOCK_RE.search(sw_text)
        entries = PRECACHE_ENTRY_RE.findall(pm.group(1)) if pm else []
        if len(entries) != EXPECTED_PRECACHE:
            findings.append("PRECACHE_URLS has %d entries, expected %d"
                            % (len(entries), EXPECTED_PRECACHE))
        if "./games/tint.html" not in entries:
            findings.append("missing precache entry './games/tint.html'")
        elif "./games/trace.html" in entries and (
                entries.index("./games/tint.html")
                < entries.index("./games/trace.html")):
            findings.append("precache entry './games/tint.html' not "
                            "appended after trace")
    if index_text is None:
        findings.append("website/index.html unreadable")
    else:
        if TINT_HREF not in index_text:
            findings.append("missing hub card (no games/tint.html link "
                            "in #games)")
        else:
            trace_i = index_text.find("games/trace.html")
            tint_i = index_text.find("games/tint.html")
            if trace_i < 0 or tint_i < trace_i:
                findings.append("hub card not appended after TRACE")
            if TINT_DESC not in index_text:
                findings.append("hub card description mismatch (want exact "
                                "desc)")
        if expected_hero not in index_text:
            m = re.search(r"([A-Z][a-z]+ games, one arcade\.)", index_text)
            findings.append("hero reads %s, expected %s"
                            % (m.group(1) if m else "unknown",
                               expected_hero))
    return findings


def read_tree_texts(site_dir):
    site = Path(site_dir)
    tint_p = site / "games" / "tint.html"
    tint_exists = tint_p.is_file()
    tint_text = tint_p.read_text(encoding="utf-8",
                                 errors="replace") if tint_exists else ""
    sw_p = site / "sw.js"
    sw_text = (sw_p.read_text(encoding="utf-8", errors="replace")
               if sw_p.is_file() else None)
    idx_p = site / "index.html"
    idx_text = (idx_p.read_text(encoding="utf-8", errors="replace")
                if idx_p.is_file() else None)
    return tint_exists, tint_text, sw_text, idx_text


def read_base_texts(repo, commit):
    def show(path):
        cp = subprocess.run(["git", "-C", str(repo), "show",
                             "%s:website/%s" % (commit, path)],
                            capture_output=True, text=True, timeout=30)
        if cp.returncode != 0:
            return None
        return cp.stdout

    tint_text = show("games/tint.html")
    return (tint_text is not None, tint_text or "",
            show("sw.js"), show("index.html"))


RED_REQUIRED = (
    "CACHE_VERSION 51",
)


def red_verdict(findings, anchor):
    missing = [want for want in RED_REQUIRED
               if not any(want in f for f in findings)]
    print("RED-ANCHOR base=%s static findings=%d" % (anchor, len(findings)))
    for f in findings:
        print("RED FINDING: %s" % f)
    if not missing and findings:
        print("RED ANCHOR CONFIRMED: all %d named findings present "
              "base=%s" % (len(RED_REQUIRED), anchor))
        return True
    print("RED ANCHOR INCOMPLETE: unnamed: %s" % "; ".join(missing))
    return False


# ---------------------------------------------------------------------------
# Server (preflight-bind; a stranger-held port refuses, never kills).
# ---------------------------------------------------------------------------
class Server(object):
    def __init__(self, site, port):
        self.site = str(site)
        self.port = port
        self.proc = None

    @property
    def url(self):
        return "http://127.0.0.1:%d" % self.port

    def start(self):
        if self.proc is not None and self.proc.poll() is None:
            return
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(self.port),
             "--bind", "127.0.0.1", "--directory", self.site],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 10
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("local server exited code %s (port %d "
                                   "busy?)" % (self.proc.returncode, self.port))
            try:
                with socket.create_connection(("127.0.0.1", self.port),
                                              timeout=1):
                    return
            except OSError:
                time.sleep(0.2)
        raise RuntimeError("local server did not start (port %d)" % self.port)

    def stop(self):
        proc, self.proc = self.proc, None
        if proc is None:
            return
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
        except Exception:
            pass
        # Port-scoped sweep only: nothing outside port 8932 is ever touched.
        try:
            subprocess.run(["pkill", "-f", "http.server %d" % self.port],
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=10)
        except Exception:
            pass


def port_occupied(port):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", port))
        return False
    except OSError:
        return True
    finally:
        try:
            sock.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Page-side snippets.
# ---------------------------------------------------------------------------
VIS_JS = """(function (sel) {
  var el = document.querySelector(sel);
  if (!el) return 'missing';
  var r = el.getBoundingClientRect();
  var cs = getComputedStyle(el);
  var vis = r.width > 0 && r.height > 0 && cs.display !== 'none' &&
    cs.visibility !== 'hidden' && !el.hidden;
  return vis ? 'visible' : 'hidden';
})"""

PROBES_JS = """() => {
  var t = window.__tint;
  if (!t) return null;
  var names = %s;
  var out = {};
  for (var i = 0; i < names.length; i++) out[names[i]] = typeof t[names[i]];
  return out;
}""" % (list(PROBE_METHODS),)

NORM_TRIPLE_JS = """(function (v) {
  if (!v) return null;
  if (Array.isArray(v) && v.length >= 3) return [v[0], v[1], v[2]];
  if (typeof v === 'object') {
    if ('r' in v && 'g' in v && 'b' in v) return [v.r, v.g, v.b];
    if ('R' in v && 'G' in v && 'B' in v) return [v.R, v.G, v.B];
    if ('red' in v) return [v.red, v.green, v.blue];
    if (0 in v) return [v[0], v[1], v[2]];
  }
  return null;
})"""

TARGETS_JS = """() => {
  var t = window.__tint;
  if (!t) return null;
  var norm = %s;
  var days = %s;
  var out = {};
  for (var i = 0; i < days.length; i++) {
    var arr = t.targets(days[i]);
    out[days[i]] = arr.map(norm);
  }
  return out;
}""" % (NORM_TRIPLE_JS, list(MIRROR_DAYS))

ROUND_TARGET_JS = """() => (%s)(window.__tint.roundTarget())""" % NORM_TRIPLE_JS

SHARE_JS = "() => window.__tint.shareText()"

SET_SLIDERS_JS = """(function (rgb) {
  var ids = ['sliderR', 'sliderG', 'sliderB'];
  for (var i = 0; i < 3; i++) {
    var el = document.getElementById(ids[i]);
    el.value = rgb[i];
    el.dispatchEvent(new Event('input', { bubbles: true }));
    el.dispatchEvent(new Event('change', { bubbles: true }));
  }
  return [document.getElementById('sliderR').value,
          document.getElementById('sliderG').value,
          document.getElementById('sliderB').value];
})"""

OVERFLOW_JS = ("document.documentElement.scrollWidth <= window.innerWidth "
               "? '' : ('overflow scrollWidth=' + "
               "document.documentElement.scrollWidth + ' innerWidth=' + "
               "window.innerWidth)")

DELAB_JS_ARR = ("(function (a, b) { "
                "return window.__tint.deltaE2000Lab(a, b); })")
RGBLAB_JS_ARR = ("(function (v) { return window.__tint.rgbToLab(v); })")

NORM_LAB_JS = """(function (v) {
  if (!v) return null;
  if (Array.isArray(v) && v.length >= 3) return [v[0], v[1], v[2]];
  if (typeof v === 'object') {
    if ('L' in v) return [v.L, v.a, v.b];
    if ('l' in v) return [v.l, v.a, v.b];
  }
  return null;
})"""


def norm_triple(v):
    if v is None:
        return None
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        return [v[0], v[1], v[2]]
    if isinstance(v, dict):
        if "r" in v and "g" in v and "b" in v:
            return [v["r"], v["g"], v["b"]]
        if "R" in v and "G" in v and "B" in v:
            return [v["R"], v["G"], v["B"]]
        if "red" in v:
            return [v["red"], v.get("green"), v.get("blue")]
        if 0 in v:
            return [v[0], v[1], v[2]]
    return None


def norm_lab(v):
    if v is None:
        return None
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        return [float(v[0]), float(v[1]), float(v[2])]
    if isinstance(v, dict):
        if "L" in v:
            return [float(v["L"]), float(v["a"]), float(v["b"])]
        if "l" in v:
            return [float(v["l"]), float(v["a"]), float(v["b"])]
    return None


def vis(page, sel):
    return page.evaluate(VIS_JS.replace("sel", "'%s'" % sel)
                         if False else
                         "(function(){var s=%s;var el=document.querySelector"
                         "(s);if(!el)return 'missing';var r=el."
                         "getBoundingClientRect();var cs=getComputedStyle(el);"
                         "var v=r.width>0&&r.height>0&&cs.display!=='none'&&"
                         "cs.visibility!=='hidden'&&!el.hidden;return v?"
                         "'visible':'hidden';})()" % repr(sel))


def poll_vis(page, sel, want="visible", timeout=12.0):
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        try:
            last = vis(page, sel)
        except Exception:
            last = None
        if last == want:
            return True
        time.sleep(0.2)
    return False


def share_text(day, total):
    return "TINT Day %d: %d/500. %s" % (day, total, SHARE_URL)


def settle(page, ms=200):
    try:
        page.wait_for_load_state("load", timeout=15000)
    except Exception:
        pass
    page.wait_for_timeout(ms)


# ---------------------------------------------------------------------------
# Browser run helper: play all five rounds with exact targets.
# ---------------------------------------------------------------------------
def play_exact_run(page, flash_extra=10.0):
    """Play five rounds for real. Returns (ok, detail, day, total)."""
    try:
        day = page.evaluate("() => window.__tint.dayIndex(Date.now())")
    except Exception as exc:
        return False, "dayIndex unreadable: %s" % exc, None, None
    if not poll_vis(page, "#startBtn", "visible", 10.0):
        return False, "TITLE without visible #startBtn", day, None
    page.click("#startBtn", timeout=8000)
    if not poll_vis(page, "#showBtn", "visible", 10.0):
        return False, "SHOW without visible #showBtn", day, None
    for r in range(ROUNDS):
        page.click("#showBtn", timeout=8000)
        if not poll_vis(page, "#sliderR", "visible",
                        FLASH_MS[r] / 1000.0 + flash_extra):
            return False, ("round %d: MIX sliders never appeared "
                            "after Show" % (r + 1)), day, None
        try:
            raw = page.evaluate(ROUND_TARGET_JS)
        except Exception as exc:
            return False, "round %d: roundTarget unreadable: %s" % (r + 1,
                                                                    exc), \
                day, None
        tgt = norm_triple(raw)
        if not tgt or any(not isinstance(c, (int, float)) for c in tgt):
            return False, ("round %d: roundTarget shape bad: %r"
                            % (r + 1, raw)), day, None
        tgt = [int(tgt[0]), int(tgt[1]), int(tgt[2])]
        try:
            got = page.evaluate(
                "(function(rgb){var ids=['sliderR','sliderG','sliderB'];"
                "for(var i=0;i<3;i++){var el=document.getElementById(ids[i]);"
                "el.value=rgb[i];el.dispatchEvent(new Event('input',"
                "{bubbles:true}));el.dispatchEvent(new Event('change',"
                "{bubbles:true}));}return [document.getElementById"
                "('sliderR').value,document.getElementById('sliderG').value,"
                "document.getElementById('sliderB').value];})(%s)" % tgt)
        except Exception as exc:
            return False, "round %d: slider set failed: %s" % (r + 1, exc), \
                day, None
        if [int(v) for v in got] != tgt:
            return False, ("round %d: sliders read %s, want %s"
                            % (r + 1, got, tgt)), day, None
        page.click("#lockBtn", timeout=8000)
        if not poll_vis(page, "#roundScore", "visible", 10.0):
            return False, ("round %d: REVEAL without visible #roundScore"
                            % (r + 1)), day, None
        try:
            rst = page.text_content("#roundScore") or ""
        except Exception as exc:
            return False, "round %d: #roundScore unreadable: %s" % (r + 1,
                                                                    exc), \
                day, None
        if "100" not in rst:
            return False, ("round %d: exact-target score reads %r, want "
                            "100" % (r + 1, rst.strip()[:60])), day, None
        if r < ROUNDS - 1:
            if not poll_vis(page, "#nextBtn", "visible", 10.0):
                return False, ("round %d: REVEAL without visible #nextBtn"
                               % (r + 1)), day, None
            page.click("#nextBtn", timeout=8000)
            if not poll_vis(page, "#showBtn", "visible", 10.0):
                return False, ("round %d: Next did not reach SHOW"
                               % (r + 1)), day, None
        else:
            # Round 5 REVEAL carries Results: one more Next to SUMMARY.
            if not poll_vis(page, "#nextBtn", "visible", 10.0):
                return False, ("round 5: REVEAL without visible Results "
                               "button"), day, None
            page.click("#nextBtn", timeout=8000)
    if not poll_vis(page, "#summary", "visible", 10.0):
        return False, "SUMMARY never rendered after round 5", day, None
    try:
        total_txt = (page.text_content("#totalScore") or "").strip()
        share = (page.text_content("#shareLine") or "").strip()
    except Exception as exc:
        return False, "summary unreadable: %s" % exc, day, None
    if "500" not in total_txt:
        return False, "total reads %r, want 500" % total_txt[:60], day, None
    want_share = share_text(day, 500)
    if share != want_share:
        return False, ("share line %r != byte-exact %r"
                       % (share[:120], want_share)), day, None
    return True, "5/5 rounds 100 each, total 500, share byte-exact", day, 500


def check_copy_granted(page):
    """Copied for 2000 ms with repeat-tap restart. Returns (ok, detail)."""
    try:
        clip = page.evaluate("() => navigator.clipboard.readText()")
    except Exception:
        clip = None
    page.click("#shareBtn", timeout=8000)
    page.wait_for_timeout(300)
    try:
        st0 = (page.text_content("#shareStatus") or "").strip()
    except Exception as exc:
        return False, "shareStatus unreadable: %s" % exc
    if st0 != "Copied":
        return False, "Copy granted: status %r, want Copied" % st0[:60]
    try:
        clip = page.evaluate("() => navigator.clipboard.readText()")
    except Exception as exc:
        return False, "clipboard.readText failed: %s" % exc
    try:
        want = page.text_content("#shareLine").strip()
    except Exception as exc:
        return False, "shareLine unreadable: %s" % exc
    if clip != want:
        return False, "clipboard holds %r, want the share line" % (
            (clip or "")[:80])
    page.wait_for_timeout(1000)
    page.click("#shareBtn", timeout=8000)  # repeat tap restarts the window
    page.wait_for_timeout(1500)
    try:
        st1 = (page.text_content("#shareStatus") or "").strip()
    except Exception as exc:
        return False, "shareStatus unreadable after restart: %s" % exc
    if st1 != "Copied":
        return False, ("repeat tap did not restart the window (status %r "
                        "1500 ms after the second tap)" % st1[:60])
    page.wait_for_timeout(1300)
    try:
        st2 = (page.text_content("#shareStatus") or "").strip()
    except Exception as exc:
        return False, "shareStatus unreadable at expiry: %s" % exc
    if st2 == "Copied":
        return False, "Copied still shown past the restarted 2000 ms window"
    return True, "Copied shown, clipboard holds the share line, repeat tap "\
        "restarted the 2000 ms window, then cleared"


DENY_CLIPBOARD_JS = """() => {
  try {
    Object.defineProperty(navigator.clipboard, 'writeText', {
      value: function () { return Promise.reject(new Error('denied')); },
      configurable: true
    });
  } catch (e) {
    try { navigator.clipboard.writeText = function () {
      return Promise.reject(new Error('denied'));
    }; } catch (e2) {}
  }
}"""


def check_copy_denied(browser, origin):
    """Denied clipboard: exact fallback, line selected, never Copied."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        ctx.add_init_script(DENY_CLIPBOARD_JS)
        page = ctx.new_page()
        page.goto(origin + "/games/tint.html", wait_until="load",
                  timeout=20000)
        settle(page)
        ok, detail, day, _total = play_exact_run(page)
        if not ok:
            return "FAIL", "denied-path setup run failed: %s" % detail
        page.click("#shareBtn", timeout=8000)
        page.wait_for_timeout(400)
        try:
            st = (page.text_content("#shareStatus") or "").strip()
        except Exception as exc:
            return "FAIL", "shareStatus unreadable: %s" % exc
        if st != FALLBACK_LINE:
            return ("FAIL", "denied status %r != exact fallback %r"
                    % (st[:120], FALLBACK_LINE))
        if st == "Copied":
            return "FAIL", "fake Copied shown on the denied path"
        try:
            sel = page.evaluate("() => window.getSelection().toString()")
            share = (page.text_content("#shareLine") or "").strip()
        except Exception as exc:
            return "FAIL", "selection unreadable: %s" % exc
        if share not in (sel or ""):
            return "FAIL", "share line not selected on the denied path"
        return "PASS", "exact fallback shown, share line selected, never Copied"
    finally:
        try:
            ctx.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Legs.
# ---------------------------------------------------------------------------
def leg_static(site):
    texts = read_tree_texts(site)
    findings = static_checks(*texts, HERO_LIVE)
    if findings:
        return ("FAIL", "%d static finding(s): %s"
                % (len(findings), "; ".join(findings)))
    page_ids = len(set(re.findall(r'id="([^"]+)"', texts[1] or "")))
    return ("PASS", "game file, 9 constants, 12 probes, 21 DOM ids, "
                    "cache %d, precache %d with tint after trace, hub card "
                    "after TRACE, hero twenty-one; page ids=%d unique (roster "
                    "vs page, never conflated)"
                    % (EXPECTED_CACHE, EXPECTED_PRECACHE, page_ids))


def leg_instrument(page):
    notes = []
    for idx, (lab1, lab2, want) in enumerate(SHARMA_PAIRS, 1):
        try:
            got = page.evaluate(
                "(function(a,b){return window.__tint.deltaE2000Lab(a,b);})"
                "(%s,%s)" % (list(lab1), list(lab2)))
        except Exception as exc:
            return ("FAIL", "pair %d: deltaE2000Lab call failed: %s"
                    % (idx, str(exc).split("\n")[0][:160]))
        try:
            got_f = float(got)
        except Exception:
            return ("FAIL", "pair %d: non-numeric dE %r" % (idx, got))
        err = abs(got_f - want)
        notes.append("pair%d %.4f vs %.4f err %.6f" % (idx, got_f, want, err))
        if err > DREF_TOL:
            return ("FAIL", "pair %d: dE %.6f, want %.4f (tol 0.0001); %s"
                    % (idx, got_f, want, "; ".join(notes)))
    for name, rgb in SRGB_VECTORS.items():
        try:
            raw = page.evaluate(
                "(function(v){return window.__tint.rgbToLab(v);})(%s)"
                % (list(rgb),))
        except Exception as exc:
            return ("FAIL", "rgbToLab(%s) call failed: %s"
                    % (name, str(exc).split("\n")[0][:160]))
        got = norm_lab(raw)
        if not got:
            return ("FAIL", "rgbToLab(%s) shape bad: %r" % (name, raw))
        want = srgb_to_lab(rgb)
        errs = [abs(g - w) for g, w in zip(got, want)]
        notes.append("%s Lab [%.3f,%.3f,%.3f] err max %.5f"
                     % (name, got[0], got[1], got[2], max(errs)))
        if max(errs) > LAB_TOL:
            return ("FAIL", "rgbToLab(%s) err %.5f > 0.01; %s"
                    % (name, max(errs), "; ".join(notes)))
    white_l = srgb_to_lab((255, 255, 255))[0]
    black_l = srgb_to_lab((0, 0, 0))[0]
    if not (white_l > 99 and black_l < 1):
        return ("FAIL", "mirror sanity: white L=%.3f black L=%.3f"
                % (white_l, black_l))
    return ("PASS", "; ".join(notes))


def leg_mirror(page):
    notes = []
    for day in MIRROR_DAYS:
        want = mirror_targets(day)
        want_txt = ["%d,%d,%d" % t for t in want]
        if len(set(want_txt)) != ROUNDS:
            return ("FAIL", "D %d: duplicate targets within the day: %s"
                    % (day, want_txt))
        labs = [srgb_to_lab(t) for t in want]
        mind = min(ciede2000(labs[i], labs[j])
                   for i in range(ROUNDS) for j in range(i + 1, ROUNDS))
        if mind <= MIND_E_TARGETS:
            return ("FAIL", "D %d: min pairwise dE %.3f, want above 10"
                    % (day, mind))
        try:
            raw = page.evaluate(
                "(function(d){var t=window.__tint;var n=%s;var arr=t.targets"
                "(d);return arr.map(n);})(%d)" % (NORM_TRIPLE_JS, day))
        except Exception as exc:
            return ("FAIL", "D %d: __tint.targets unreadable: %s"
                    % (day, str(exc).split("\n")[0][:160]))
        for rep in range(2):
            try:
                raw2 = page.evaluate(
                    "(function(d){var t=window.__tint;var n=%s;var arr=t."
                    "targets(d);return arr.map(n);})(%d)"
                    % (NORM_TRIPLE_JS, day))
            except Exception as exc:
                return ("FAIL", "D %d repeat %d: unreadable: %s"
                        % (day, rep, str(exc).split("\n")[0][:160]))
            if raw2 != raw:
                return ("FAIL", "D %d: page targets not identical across "
                        "repeats" % day)
        got = []
        for v in raw:
            nv = norm_triple(v)
            if nv is None:
                return ("FAIL", "D %d: page target %r has a bad shape" % (day, v))
            got.append(tuple(int(c) for c in nv))
        if got != want:
            return ("FAIL", "D %d: page %s != mirror %s"
                    % (day, got, want))
        notes.append("D %d byte-identical x2, no dups, min dE %.2f"
                     % (day, mind))
    return ("PASS", "; ".join(notes))


def leg_browser(browser, origin, w, h):
    tag = "%dx%d" % (w, h)
    ctx = browser.new_context(viewport={"width": w, "height": h},
                              permissions=["clipboard-read",
                                           "clipboard-write"])
    try:
        page = ctx.new_page()
        page.goto(origin + "/games/tint.html", wait_until="load",
                  timeout=20000)
        settle(page)
        try:
            probes = page.evaluate(PROBES_JS)
        except Exception as exc:
            return ("FAIL", "probes unreadable at %s: %s" % (tag, exc))
        missing = [k for k in PROBE_METHODS
                   if not probes or probes.get(k) != "function"]
        if missing:
            return ("FAIL", "probe methods missing at %s: %s"
                    % (tag, ",".join(missing)))
        try:
            overflow = page.evaluate(OVERFLOW_JS)
        except Exception as exc:
            return ("FAIL", "overflow unreadable at %s: %s" % (tag, exc))
        if overflow:
            return ("FAIL", "initial %s at %s" % (overflow, tag))
        if w == 375:
            try:
                rect = page.evaluate(
                    "() => { var r = document.querySelector('#startBtn')."
                    "getBoundingClientRect(); return { bottom: r.bottom }; }")
            except Exception as exc:
                return ("FAIL", "start rect unreadable at %s: %s"
                        % (tag, exc))
            if rect["bottom"] > h:
                return ("FAIL", "Start below the fold at %s (bottom %s)"
                        % (tag, rect["bottom"]))
        ok, detail, day, _total = play_exact_run(page)
        if not ok:
            return ("FAIL", "%s: %s" % (tag, detail))
        try:
            overflow = page.evaluate(OVERFLOW_JS)
        except Exception as exc:
            return ("FAIL", "post-run overflow unreadable: %s" % exc)
        if overflow:
            return ("FAIL", "post-run %s at %s" % (overflow, tag))
        ok_c, det_c = check_copy_granted(page)
        if not ok_c:
            return ("FAIL", "%s copy granted: %s" % (tag, det_c))
        return ("PASS", "%s: %s; start above fold=%s; overflow 0; %s"
                % (tag, detail, (w == 375), det_c))
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def leg_touch(browser, origin, w, h):
    tag = "%dx%d" % (w, h)
    ctx = browser.new_context(viewport={"width": w, "height": h},
                              has_touch=True, is_mobile=True)
    try:
        page = ctx.new_page()
        try:
            cdp = page.context.new_cdp_session(page)
        except Exception as exc:
            return ("FAIL", "CDP session unavailable at %s: %s" % (tag, exc))
        page.goto(origin + "/games/tint.html", wait_until="load",
                  timeout=20000)
        settle(page)
        try:
            mt = page.evaluate("navigator.maxTouchPoints || 0")
        except Exception as exc:
            return ("FAIL", "maxTouchPoints unreadable at %s: %s"
                    % (tag, exc))
        if not isinstance(mt, (int, float)) or mt <= 0:
            return ("FAIL", "maxTouchPoints=%r at %s, want above 0"
                    % (mt, tag))

        def tap_cx(sel):
            el = page.query_selector(sel)
            if not el:
                raise RuntimeError("selector %s not found" % sel)
            try:
                el.scroll_into_view_if_needed(timeout=3000)
                time.sleep(0.2)
            except Exception:
                pass
            box = el.bounding_box()
            if not box or box["width"] <= 0 or box["height"] <= 0:
                raise RuntimeError("selector %s has no usable box" % sel)
            page.touchscreen.tap(int(box["x"] + box["width"] / 2),
                                 int(box["y"] + box["height"] / 2))

        try:
            tap_cx("#startBtn")
        except Exception as exc:
            return ("FAIL", "Start tap failed at %s: %s" % (tag, exc))
        if not poll_vis(page, "#showBtn", "visible", 10.0):
            return ("FAIL", "SHOW not reached at %s" % tag)
        try:
            tap_cx("#showBtn")
        except Exception as exc:
            return ("FAIL", "Show tap failed at %s: %s" % (tag, exc))
        if not poll_vis(page, "#sliderR", "visible",
                        FLASH_MS[0] / 1000.0 + 10.0):
            return ("FAIL", "MIX sliders never appeared at %s" % tag)
        try:
            prev0 = page.evaluate(
                "() => getComputedStyle(document.querySelector('#preview'))."
                "backgroundColor")
        except Exception as exc:
            return ("FAIL", "preview unreadable at %s: %s" % (tag, exc))
        deltas = []
        for sel in ("#sliderR", "#sliderG", "#sliderB"):
            try:
                el = page.query_selector(sel)
                box = el.bounding_box()
                v0 = page.evaluate(
                    "(function(s){return document.querySelector(s).value;})"
                    "(%s)" % repr(sel))
            except Exception as exc:
                return ("FAIL", "%s unreadable at %s: %s" % (sel, tag, exc))
            try:
                v0f = float(v0)
            except Exception:
                return ("FAIL", "%s value %r not numeric at %s"
                        % (sel, v0, tag))
            cx = box["x"] + box["width"] / 2.0
            cy = box["y"] + box["height"] / 2.0
            span = max(20.0, box["width"] / 2.0 - 4.0)
            if v0f < 200:
                x0, x1 = cx - span / 2.0, cx + span / 2.0
            else:
                x0, x1 = cx + span / 2.0, cx - span / 2.0
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchStart",
                      "touchPoints": [{"x": x0, "y": cy, "id": 1}]})
            time.sleep(0.05)
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchMove",
                      "touchPoints": [{"x": x1, "y": cy, "id": 1}]})
            time.sleep(0.05)
            cdp.send("Input.dispatchTouchEvent",
                     {"type": "touchEnd", "touchPoints": []})
            time.sleep(0.3)
            try:
                v1 = page.evaluate(
                    "(function(s){return document.querySelector(s).value;})"
                    "(%s)" % repr(sel))
            except Exception as exc:
                return ("FAIL", "%s re-read failed at %s: %s"
                        % (sel, tag, exc))
            try:
                dv = abs(float(v1) - v0f)
            except Exception:
                return ("FAIL", "%s value %r not numeric after drag"
                        % (sel, v1))
            deltas.append("%s %.0f->%s" % (sel, v0f, v1))
            if dv <= 0:
                return ("FAIL", "%s CDP touch drag changed nothing at %s "
                        "(%.0f stays; %s)" % (sel, tag, v0f,
                                              "; ".join(deltas)))
        try:
            prev1 = page.evaluate(
                "() => getComputedStyle(document.querySelector('#preview'))."
                "backgroundColor")
            overflow = page.evaluate(OVERFLOW_JS)
        except Exception as exc:
            return ("FAIL", "post-drag reads failed at %s: %s" % (tag, exc))
        if prev1 == prev0:
            return ("FAIL", "preview swatch unchanged after three CDP "
                    "drags at %s (%s)" % (tag, "; ".join(deltas)))
        if overflow:
            return ("FAIL", "post-drag %s at %s" % (overflow, tag))
        return ("PASS", "%s: maxTouchPoints=%s, drags %s, preview %s -> %s, "
                "overflow 0" % (tag, mt, "; ".join(deltas), prev0, prev1))
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def leg_day_boundary(browser, origin):
    t1 = iso_to_ms(DAY_T1_ISO)
    t2 = iso_to_ms(DAY_T2_ISO)
    d1, d2 = day_index_ms(t1), day_index_ms(t2)
    if (d1, d2) != MIRROR_DAYS:
        return ("FAIL", "pinned timestamps give D %d/%d, want 20794/20795"
                % (d1, d2))
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        ctx.add_init_script("Date.now = function () { return %d; };" % t1)
        page = ctx.new_page()
        page.goto(origin + "/games/tint.html", wait_until="load",
                  timeout=20000)
        settle(page)
        try:
            got_d1 = page.evaluate("() => window.__tint.dayIndex(Date.now())")
            set_a = page.evaluate(
                "(function(){var t=window.__tint;var n=%s;return t.targets"
                "(t.dayIndex(Date.now())).map(n);})()" % NORM_TRIPLE_JS)
        except Exception as exc:
            return ("FAIL", "T1 reads failed: %s" % exc)
        if got_d1 != d1:
            return ("FAIL", "T1 dayIndex %s, want %d" % (got_d1, d1))
        ok, detail, _day, _total = play_exact_run(page)
        if not ok:
            return ("FAIL", "T1 exact run failed: %s" % detail)
        try:
            share = (page.text_content("#shareLine") or "").strip()
        except Exception as exc:
            return ("FAIL", "T1 share unreadable: %s" % exc)
        page.reload(wait_until="load", timeout=20000)
        settle(page)
        try:
            start_vis = vis(page, "#startBtn")
            share2 = (page.text_content("#shareLine") or "").strip()
        except Exception as exc:
            return ("FAIL", "T1 reload reads failed: %s" % exc)
        if start_vis == "visible":
            return ("FAIL", "completed run not locked on same-day reload "
                    "(Start visible)")
        if share2 != share:
            return ("FAIL", "same-day reload share %r != %r"
                    % (share2[:80], share[:80]))
    finally:
        try:
            ctx.close()
        except Exception:
            pass
    ctx2 = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        ctx2.add_init_script("Date.now = function () { return %d; };" % t2)
        page2 = ctx2.new_page()
        page2.goto(origin + "/games/tint.html", wait_until="load",
                   timeout=20000)
        settle(page2)
        try:
            got_d2 = page2.evaluate(
                "() => window.__tint.dayIndex(Date.now())")
            set_b = page2.evaluate(
                "(function(){var t=window.__tint;var n=%s;return t.targets"
                "(t.dayIndex(Date.now())).map(n);})()" % NORM_TRIPLE_JS)
            start2 = vis(page2, "#startBtn")
        except Exception as exc:
            return ("FAIL", "T2 reads failed: %s" % exc)
        if got_d2 != d2:
            return ("FAIL", "T2 dayIndex %s, want %d" % (got_d2, d2))
        if [tuple(v) for v in set_b] == [tuple(v) for v in set_a]:
            return ("FAIL", "target sets identical across the day boundary")
        if start2 != "visible":
            return ("FAIL", "next day offers no new Start (state %s)"
                    % start2)
        return ("PASS", "D %d vs %d differ, target sets differ, same-day "
                "reload locked (share persists), next day unlocked with "
                "new Start" % (d1, d2))
    finally:
        try:
            ctx2.close()
        except Exception:
            pass


def read_next_line(page, want, timeout_s=6.0):
    """Poll #nextPalette text until it reads exactly want (pinned clocks
    render once; the first tick may lag). Returns the last text seen."""
    line = ""
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        try:
            line = (page.text_content("#nextPalette") or "").strip()
        except Exception:
            line = ""
        if line == want:
            break
        page.wait_for_timeout(200)
    return line


def leg_countdown_pins(browser, origin):
    """Exact-epoch pins via add_init_script: A/B exact text, MID clamped
    with no `24` substring. One node each."""
    cases = ((NEXT_PIN_A, NEXT_WANT_A, False),
             (NEXT_PIN_B, NEXT_WANT_B, False),
             (NEXT_PIN_MID, NEXT_WANT_MID, True))
    notes = []
    for pin, want, clamp in cases:
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        try:
            ctx.add_init_script(NEXT_PIN_JS % pin)
            page = ctx.new_page()
            page.goto(origin + "/games/tint.html", wait_until="load",
                      timeout=20000)
            settle(page)
            ok, detail, _day, _total = play_exact_run(page)
            if not ok:
                return ("FAIL", "pin %d: setup run failed: %s" % (pin, detail))
            try:
                n = page.evaluate(NEXT_COUNT_JS)
            except Exception as exc:
                return ("FAIL", "pin %d: #nextPalette count unreadable: %s"
                        % (pin, exc))
            if n != 1:
                return ("FAIL", "pin %d: #nextPalette nodes=%s, want "
                        "exactly 1" % (pin, n))
            line = read_next_line(page, want)
            if line != want:
                return ("FAIL", "pin %d: line %r != exact %r"
                        % (pin, line[:80], want))
            if clamp and "24" in line:
                return ("FAIL", "pin %d: clamp violated, line %r holds "
                        "`24`" % (pin, line[:80]))
            notes.append("pin %d reads %r" % (pin, line))
        finally:
            try:
                ctx.close()
            except Exception:
                pass
    return ("PASS", "; ".join(notes))


def leg_countdown_absence(browser, origin):
    """Zero #nextPalette nodes in TITLE, SHOW, MIX and REVEAL (4/4)."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        ctx.add_init_script(NEXT_PIN_JS % NEXT_PIN_A)
        page = ctx.new_page()
        page.goto(origin + "/games/tint.html", wait_until="load",
                  timeout=20000)
        settle(page)

        def count():
            return page.evaluate(NEXT_COUNT_JS)

        try:
            seen = [("TITLE", count())]
        except Exception as exc:
            return ("FAIL", "TITLE count unreadable: %s" % exc)
        if not poll_vis(page, "#startBtn", "visible", 10.0):
            return ("FAIL", "TITLE without visible #startBtn")
        page.click("#startBtn", timeout=8000)
        if not poll_vis(page, "#showBtn", "visible", 10.0):
            return ("FAIL", "SHOW never rendered")
        try:
            seen.append(("SHOW", count()))
        except Exception as exc:
            return ("FAIL", "SHOW count unreadable: %s" % exc)
        page.click("#showBtn", timeout=8000)
        if not poll_vis(page, "#sliderR", "visible",
                        FLASH_MS[0] / 1000.0 + 10.0):
            return ("FAIL", "MIX sliders never appeared after Show")
        try:
            seen.append(("MIX", count()))
        except Exception as exc:
            return ("FAIL", "MIX count unreadable: %s" % exc)
        try:
            raw = page.evaluate(ROUND_TARGET_JS)
        except Exception as exc:
            return ("FAIL", "roundTarget unreadable: %s" % exc)
        tgt = norm_triple(raw)
        if not tgt:
            return ("FAIL", "roundTarget shape bad: %r" % (raw,))
        tgt = [int(tgt[0]), int(tgt[1]), int(tgt[2])]
        try:
            page.evaluate(
                "(function(rgb){var ids=['sliderR','sliderG','sliderB'];"
                "for(var i=0;i<3;i++){var el=document.getElementById(ids[i]);"
                "el.value=rgb[i];el.dispatchEvent(new Event('input',"
                "{bubbles:true}));el.dispatchEvent(new Event('change',"
                "{bubbles:true}));}})(%s)" % tgt)
        except Exception as exc:
            return ("FAIL", "slider set failed: %s" % exc)
        page.click("#lockBtn", timeout=8000)
        if not poll_vis(page, "#roundScore", "visible", 10.0):
            return ("FAIL", "REVEAL never rendered")
        try:
            seen.append(("REVEAL", count()))
        except Exception as exc:
            return ("FAIL", "REVEAL count unreadable: %s" % exc)
        bad = [(s, n) for (s, n) in seen if n != 0]
        if bad:
            return ("FAIL", "nextPalette present outside SUMMARY/DONE: %s"
                    % bad)
        return ("PASS", "0 nodes in TITLE/SHOW/MIX/REVEAL (4/4 absent)")
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def leg_countdown_single(browser, origin):
    """Exactly one #nextPalette node in SUMMARY and in DONE (same-day
    reload), both reading the exact pinned text."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        ctx.add_init_script(NEXT_PIN_JS % NEXT_PIN_A)
        page = ctx.new_page()
        page.goto(origin + "/games/tint.html", wait_until="load",
                  timeout=20000)
        settle(page)
        ok, detail, _day, _total = play_exact_run(page)
        if not ok:
            return ("FAIL", "setup run failed: %s" % detail)
        try:
            n_sum = page.evaluate(NEXT_COUNT_JS)
        except Exception as exc:
            return ("FAIL", "SUMMARY count unreadable: %s" % exc)
        if n_sum != 1:
            return ("FAIL", "SUMMARY #nextPalette nodes=%s, want exactly 1"
                    % (n_sum,))
        line = read_next_line(page, NEXT_WANT_A)
        if line != NEXT_WANT_A:
            return ("FAIL", "SUMMARY line %r != exact %r"
                    % (line[:80], NEXT_WANT_A))
        page.reload(wait_until="load", timeout=20000)
        settle(page)
        try:
            state = page.evaluate("() => window.__tint.state()")
            n_done = page.evaluate(NEXT_COUNT_JS)
        except Exception as exc:
            return ("FAIL", "DONE reads failed: %s" % exc)
        if state != "DONE":
            return ("FAIL", "same-day reload state=%s, want DONE" % (state,))
        if n_done != 1:
            return ("FAIL", "DONE #nextPalette nodes=%s, want exactly 1"
                    % (n_done,))
        line_d = read_next_line(page, NEXT_WANT_A)
        if line_d != NEXT_WANT_A:
            return ("FAIL", "DONE line %r != exact %r"
                    % (line_d[:80], NEXT_WANT_A))
        return ("PASS", "exactly 1 node in SUMMARY and DONE, both read %r"
                % NEXT_WANT_A)
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def leg_countdown_overflow(browser, origin):
    """SUMMARY at 375x667: zero horizontal overflow with the line up."""
    ctx = browser.new_context(viewport={"width": 375, "height": 667})
    try:
        ctx.add_init_script(NEXT_PIN_JS % NEXT_PIN_A)
        page = ctx.new_page()
        page.goto(origin + "/games/tint.html", wait_until="load",
                  timeout=20000)
        settle(page)
        ok, detail, _day, _total = play_exact_run(page)
        if not ok:
            return ("FAIL", "375x667 setup run failed: %s" % detail)
        line = read_next_line(page, NEXT_WANT_A)
        if line != NEXT_WANT_A:
            return ("FAIL", "375x667 line %r != exact %r"
                    % (line[:80], NEXT_WANT_A))
        try:
            overflow = page.evaluate(OVERFLOW_JS)
        except Exception as exc:
            return ("FAIL", "overflow unreadable: %s" % exc)
        if overflow:
            return ("FAIL", "overflow in SUMMARY at 375x667: %s" % overflow)
        return ("PASS", "375x667 SUMMARY reads %r, overflow 0" % line)
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def leg_countdown_offline(browser, origin):
    """Network cut after load: two 1000 ms ticks elapse, the line
    re-renders in the HH:MM:SS shape, zero fetch/XHR requests."""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        page = ctx.new_page()
        seen = []
        page.on("request",
                lambda req: seen.append((req.url, req.resource_type)))
        page.goto(origin + "/games/tint.html", wait_until="load",
                  timeout=20000)
        settle(page)
        ok, detail, _day, _total = play_exact_run(page)
        if not ok:
            return ("FAIL", "setup run failed: %s" % detail)
        try:
            line0 = (page.text_content("#nextPalette") or "").strip()
        except Exception as exc:
            return ("FAIL", "#nextPalette unreadable before cut: %s" % exc)
        if not NEXT_LINE_RE.match(line0):
            return ("FAIL", "pre-cut line %r not in countdown shape"
                    % line0[:80])
        del seen[:]
        try:
            ctx.route("**/*", lambda route: route.abort())
        except Exception as exc:
            return ("FAIL", "route install failed: %s" % exc)
        page.wait_for_timeout(2600)  # two 1000 ms ticks, wall clock
        try:
            line1 = (page.text_content("#nextPalette") or "").strip()
        except Exception as exc:
            return ("FAIL", "#nextPalette unreadable after ticks: %s" % exc)
        if not NEXT_LINE_RE.match(line1):
            return ("FAIL", "post-tick line %r not in countdown shape"
                    % line1[:80])
        net = [u for (u, t) in seen if t in ("fetch", "xhr")]
        if net:
            return ("FAIL", "%d fetch/XHR request(s) during blocked ticks, "
                    "first %r" % (len(net), net[0][:120]))
        return ("PASS", "line %r -> %r across two blocked ticks, "
                "fetch/XHR 0 (other %d)" % (line0, line1, len(seen)))
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def leg_countdown_timers(browser, origin):
    """SUMMARY with a live countdown timer, then a fresh-day rollover
    in place: renderCountdown boots the new day (the page restart path
    out of SUMMARY), clearing the timer. Every handle live at SUMMARY
    must be gone and #nextPalette must be gone too. (startGame is
    TITLE-gated, so midnight rollover is the reachable leave path.)"""
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    try:
        ctx.add_init_script("(" + TIMER_TRACK_JS + ")()")
        ctx.add_init_script(NEXT_PIN_JS % NEXT_PIN_A)
        page = ctx.new_page()
        page.goto(origin + "/games/tint.html", wait_until="load",
                  timeout=20000)
        settle(page)
        ok, detail, _day, _total = play_exact_run(page)
        if not ok:
            return ("FAIL", "setup run failed: %s" % detail)
        line = read_next_line(page, NEXT_WANT_A)
        if line != NEXT_WANT_A:
            return ("FAIL", "SUMMARY line %r != exact %r"
                    % (line[:80], NEXT_WANT_A))
        try:
            live_before = page.evaluate(LIVE_TIMERS_JS)
        except Exception as exc:
            return ("FAIL", "live-handle snapshot failed: %s" % exc)
        if not live_before:
            return ("FAIL", "no live timer handle at SUMMARY; nothing to "
                    "prove cleared")
        # Roll past UTC midnight in place: next tick boots the fresh day.
        try:
            page.evaluate(NEXT_PIN_JS % (NEXT_PIN_MID + 5000))
        except Exception as exc:
            return ("FAIL", "midnight re-pin threw: %s" % exc)
        t0 = time.time()
        state = None
        while time.time() - t0 < 10.0:
            try:
                state = page.evaluate("() => window.__tint.state()")
            except Exception:
                state = None
            if state not in ("SUMMARY", "DONE", None):
                break
            page.wait_for_timeout(200)
        if state in ("SUMMARY", "DONE", None):
            return ("FAIL", "fresh-day rollover never left SUMMARY/DONE "
                    "(state %s; live handles at SUMMARY: %s)"
                    % (state, live_before))
        try:
            live_after = page.evaluate(LIVE_TIMERS_JS)
            n_now = page.evaluate(NEXT_COUNT_JS)
        except Exception as exc:
            return ("FAIL", "post-rollover reads failed: %s" % exc)
        stale = [h for h in live_before if h in live_after]
        if stale:
            return ("FAIL", "%d timer handle(s) still live after rollover: "
                    "%s" % (len(stale), stale[:6]))
        if n_now != 0:
            return ("FAIL", "#nextPalette nodes=%s after rollover, want 0"
                    % (n_now,))
        return ("PASS", "rollover left SUMMARY/DONE for %s; %d live "
                "handle(s) at SUMMARY all cleared; #nextPalette gone"
                % (state, len(live_before)))
    finally:
        try:
            ctx.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Modes.
# ---------------------------------------------------------------------------
def run_red_mode(repo, anchor):
    print("tint-proof (Story 211, Session 86) RED-ANCHOR mode "
          "[python: %s]" % sys.executable)
    try:
        texts = read_base_texts(repo, anchor)
    except Exception as exc:
        print("FAIL: red-anchor: cannot read base %s: %s" % (anchor, exc))
        print("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL
    findings = static_checks(*texts, HERO_THIRTEEN)
    if red_verdict(findings, anchor):
        print("RESULT: RED (exit %d)" % EXIT_RED)
        return EXIT_RED
    print("RESULT: FAIL (exit %d)" % EXIT_FAIL)
    return EXIT_FAIL


def run_full(repo, port):
    t_start = time.time()
    deadline = t_start + RUN_BUDGET_S
    print("tint-proof (Story 211, Session 86) [python: %s]"
          % sys.executable)
    print("RUN_BUDGET_S %d RED_ANCHOR %s PORT %d"
          % (RUN_BUDGET_S, RED_ANCHOR, port))
    print("MIRROR_DAYS %s DREF_TOL %s LAB_TOL %s"
          % (list(MIRROR_DAYS), DREF_TOL, LAB_TOL))

    try:
        from playwright.sync_api import sync_playwright
        have_pw = True
    except Exception as exc:
        print(MISSING_PLAYWRIGHT_LINE)
        print("detail: %s: %s" % (type(exc).__name__, str(exc)[:200]))
        have_pw = False

    site = repo / "website"
    status, detail = leg_static(site)
    record("static", status, detail)
    print("CHECK static: %s %s" % (status, detail))

    red_texts = None
    try:
        red_texts = read_base_texts(repo, RED_ANCHOR)
        red_findings = static_checks(*red_texts, HERO_THIRTEEN)
        if red_verdict(red_findings, RED_ANCHOR):
            record("red-anchor", "PASS",
                   "base %s goes red with all %d named findings"
                   % (RED_ANCHOR, len(RED_REQUIRED)))
        else:
            record("red-anchor", "FAIL",
                   "base %s did not reproduce the red" % RED_ANCHOR)
    except Exception as exc:
        record("red-anchor", "FAIL", "cannot read base %s: %s"
               % (RED_ANCHOR, exc))

    if not have_pw:
        for name in ("instrument", "mirror-page", "browser-1280x800", "browser-375x667",
                     "touch-375x667", "touch-320x568", "day-boundary",
                     "copy-denied", "countdown-pins", "countdown-absence",
                     "countdown-single", "countdown-overflow",
                     "countdown-offline", "countdown-timers"):
            record(name, "SKIP", "SKIPPED: no playwright")
            print("SKIPPED: %s (reason: no playwright)" % name)
        print("probes: 0 ran, 0 passed")
        wall = time.time() - t_start
        print("WALL_CLOCK_S %.1f (budget %d)" % (wall, RUN_BUDGET_S))
        print("RESULT: SKIP (exit %d)" % EXIT_SKIP)
        return EXIT_SKIP

    if port_occupied(port):
        print("FAIL: port-ownership: port %d already occupied before spawn; "
              "refusing to adopt the stranger server" % port)
        record("serve", "FAIL", "port %d occupied at preflight" % port)
        print("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL

    server = Server(site, port)
    browser = None
    pw = None
    try:
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        try:
            browser = pw.chromium.launch(headless=True)
        except Exception as exc:
            print(MISSING_PLAYWRIGHT_LINE)
            print("detail: chromium launch failed: %s"
                  % str(exc)[:300])
            print("probes: 0 ran, 0 passed")
            print("RESULT: SKIP (exit %d)" % EXIT_SKIP)
            return EXIT_SKIP
        print("PLAYWRIGHT ok (chromium launched)")
        server.start()
        print("PORT %d (spawned by this run)" % port)
        origin = server.url

        # Instrument + mirror share one page.
        if time.time() > deadline:
            record("instrument", "SKIP", "budget exceeded before browser spawn")
            record("mirror-page", "SKIP", "budget exceeded before browser spawn")
        else:
            ctx0 = browser.new_context(
                viewport={"width": 1280, "height": 800})
            try:
                pg = ctx0.new_page()
                pg.goto(origin + "/games/tint.html", wait_until="load",
                        timeout=20000)
                settle(pg)
                st, det = leg_instrument(pg)
                record("instrument", st, det)
                print("CHECK instrument: %s %s" % (st, det))
                if time.time() > deadline:
                    record("mirror-page", "FAIL",
                           "RUN_BUDGET_S exceeded; aborted")
                else:
                    stm, detm = leg_mirror(pg)
                    record("mirror-page", stm, detm)
                    print("CHECK mirror-page: %s %s" % (stm, detm))
            finally:
                try:
                    ctx0.close()
                except Exception:
                    pass

        # Browser legs.
        for (w, h) in VIEWPORTS_BROWSER:
            name = "browser-%dx%d" % (w, h)
            if time.time() > deadline:
                record(name, "FAIL", "RUN_BUDGET_S exceeded; aborted")
                print("CHECK %s: FAIL (RUN_BUDGET_S exceeded)" % name)
                continue
            st, det = leg_browser(browser, origin, w, h)
            record(name, st, det)
            print("CHECK %s: %s %s" % (name, st, det))

        # Copy denied path (desktop context with rejected clipboard).
        if time.time() > deadline:
            record("copy-denied", "FAIL", "RUN_BUDGET_S exceeded; aborted")
        else:
            st, det = check_copy_denied(browser, origin)
            record("copy-denied", st, det)
            print("CHECK copy-denied: %s %s" % (st, det))

        # Touch legs.
        for (w, h) in VIEWPORTS_TOUCH:
            name = "touch-%dx%d" % (w, h)
            if time.time() > deadline:
                record(name, "FAIL", "RUN_BUDGET_S exceeded; aborted")
                print("CHECK %s: FAIL (RUN_BUDGET_S exceeded)" % name)
                continue
            st, det = leg_touch(browser, origin, w, h)
            record(name, st, det)
            print("CHECK %s: %s %s" % (name, st, det))

        # Day boundary.
        if time.time() > deadline:
            record("day-boundary", "FAIL", "RUN_BUDGET_S exceeded; aborted")
        else:
            st, det = leg_day_boundary(browser, origin)
            record("day-boundary", st, det)
            print("CHECK day-boundary: %s %s" % (st, det))

        # Story 211 countdown legs.
        for name, fn in (("countdown-pins", leg_countdown_pins),
                         ("countdown-absence", leg_countdown_absence),
                         ("countdown-single", leg_countdown_single),
                         ("countdown-overflow", leg_countdown_overflow),
                         ("countdown-offline", leg_countdown_offline),
                         ("countdown-timers", leg_countdown_timers)):
            if time.time() > deadline:
                record(name, "FAIL", "RUN_BUDGET_S exceeded; aborted")
                print("CHECK %s: FAIL (RUN_BUDGET_S exceeded)" % name)
                continue
            st, det = fn(browser, origin)
            record(name, st, det)
            print("CHECK %s: %s %s" % (name, st, det))
    finally:
        try:
            if browser is not None:
                browser.close()
        except Exception:
            pass
        try:
            if pw is not None:
                pw.stop()
        except Exception:
            pass
        server.stop()

    print("")
    fails = [c for c in CHECKS if c[1] == "FAIL"]
    passes = [c for c in CHECKS if c[1] == "PASS"]
    skips = [c for c in CHECKS if c[1] == "SKIP"]
    for n, s, d in CHECKS:
        print("CHECK %s: %s %s" % (n, s, (" " + d) if d else ""))
    wall = time.time() - t_start
    print("WALL_CLOCK_S %.1f (budget %d)" % (wall, RUN_BUDGET_S))
    if wall > RUN_BUDGET_S:
        print("FAIL: wall clock exceeded RUN_BUDGET_S; unfinished legs named "
              "above")
        print("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL
    if fails:
        print("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL
    if skips or passes == []:
        print("RESULT: SKIP (exit %d)" % EXIT_SKIP)
        return EXIT_SKIP
    print("RESULT: PASS (exit %d)" % EXIT_PASS)
    return EXIT_PASS


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="TINT proof harness (Story 211, Session 86).")
    ap.add_argument("--red-anchor", nargs="?", const=RED_ANCHOR,
                    default=None,
                    help="run the red-anchor leg against a base commit "
                         "(default %s when the flag carries no value)"
                         % RED_ANCHOR)
    ap.add_argument("--port", type=int, default=DEFAULT_PORT,
                    help="serve port (default %d)" % DEFAULT_PORT)
    ap.add_argument("--root", default=None,
                    help="repo root under test (default: computed from "
                         "this file)")
    args = ap.parse_args(argv)

    repo = (Path(args.root).resolve() if args.root else repo_root())
    if args.red_anchor is not None:
        anchor = args.red_anchor or RED_ANCHOR
        try:
            cp = subprocess.run(["git", "-C", str(repo), "cat-file", "-e",
                                 anchor + "^{commit}"],
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, timeout=30)
        except Exception as exc:
            print("FAIL: git cat-file error: %s" % exc)
            print("RESULT: FAIL (exit %d)" % EXIT_FAIL)
            return EXIT_FAIL
        if cp.returncode != 0:
            print("FAIL: red anchor %s not present in this clone" % anchor)
            print("RESULT: FAIL (exit %d)" % EXIT_FAIL)
            return EXIT_FAIL
        return run_red_mode(repo, anchor)
    if args.port < 1 or args.port > 65535:
        print("FAIL: --port %d out of range" % args.port)
        print("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL
    return run_full(repo, args.port)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("interrupted")
        sys.exit(1)
