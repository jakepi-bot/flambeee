#!/usr/bin/env python3
"""Story 232: cold-browser live channel test of all 17 games and 6 apps.

Session 93 demand-channel verification day. Deterministic Playwright harness.
Default base is the live host https://flambeee.com; the green run is always
against the live host. A --base override exists for triage only.

Per-page state machine: COLD (fresh browser context, cache bypassed, zero
stored state) -> LOADED (HTTP 200, content-type text/html, document.title
equals the expected title) -> ANCHORED (heading marker and primary control
present, visible, nonzero size) -> QUIET (zero console errors, zero page
errors, zero failed requests) -> PASS. Any miss ends FAIL with the exact
URL plus the first failing reason. One retry on navigation timeout only.

Exit codes: 0 PASS, 1 FAIL, 2 RED (self-check fixture, reserved), 3 SKIP
(Playwright/Chromium missing, with HTTP-only fallback reported as fallback
only and the limitation written down). Never retry to green.

Binding contract: flambeee-team/design-handoff.md sections 237.1-237.6.
All tuning constants live ONLY in this file (see CONSTANTS block).
"""
import argparse
import hashlib
import re
import sys
import time
import traceback
import urllib.request
import urllib.error
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# CONSTANTS. Single location for every tuning constant (contract 232.3).
# Do not duplicate these anywhere else.
# ---------------------------------------------------------------------------
BASE_URL = "https://flambeee.com"
NAV_TIMEOUT_MS = 15000          # min 5000, max 60000
HTTP_TIMEOUT_S = 15             # min 5, max 60
RUN_BUDGET_S = 300              # min 120, max 600
DESKTOP_VIEWPORT_W = 1280       # fixed
DESKTOP_VIEWPORT_H = 800        # fixed
EXPECTED_PAGES = 28             # exact
EXPECTED_GAMES = 22             # exact
EXPECTED_APPS = 6               # exact
EXPECTED_GAME_CARDS = 22        # exact
EXPECTED_APP_CARDS = 6          # exact
EXPECTED_CACHE = 62             # pins website/sw.js CACHE_VERSION
EXPECTED_PRECACHE = 35          # pins website/sw.js PRECACHE_URLS entries
FRESH_CONTEXT_PER_PAGE = True   # no shared state, always true
CACHE_BYPASS = True             # always true
MAX_NAV_RETRIES = 1             # timeout path only (0..1)

# Expected shipped order of game slugs in the hub games grid.
EXPECTED_GAME_ORDER = [
    "wordfire", "minesweeper", "simon", "2048", "cinder", "afterglow",
    "echo-rounds", "typewreck", "saltline", "empty-hands", "lightfare",
    "trace", "tint", "trivet", "gavel", "stow", "sluice", "fulcrum", "crease", "oneway",
    "haul", "kerf",
]
# Expected app slugs in the hub apps grid (href apps/<slug>[.html]).
EXPECTED_APP_ORDER = ["index", "timer", "tally", "dice", "coin", "convert"]

HERO_PARAGRAPH = "Twenty-one games, one arcade. All free, all in your browser."
HUB_VERSION = "v0.80.0"

# Leaf rows: (path, expected title, kind) where kind selects the marker and
# control probes implemented in probe_page(). Titles are verbatim shipped
# <title> content (escapes used so this file stays plain ASCII).
# Contract-deviation notes (recorded in the run log, never silent):
# D1. Contract rows say 2048/minesweeper/wordfire ship no h1. The repo and
#     the live pages DO ship an h1 (2048: "Flambeee 2048", minesweeper: fire
#     + "Flambeee Minesweeper", wordfire: fire + "Wordfire"). The probes
#     assert the shipped h1 text plus the board anchor.
# D2. Gavel BID/PASS/stepper live inside #lotBlock[hidden] until Start, and
#     the typewreck canvas lives inside #play[hidden] until start, by design.
#     The probes assert DOM presence plus exact text for those (the rows say
#     "present"), while #screen itself must be visible with nonzero size.
LEAF_ROWS = [
    ("games/2048.html", "Flambeee 2048", "h1-grid"),
    ("games/afterglow.html", "Afterglow - memory in the dark | Flambeee", "afterglow"),
    ("games/cinder.html", "Cinder - A BBS-style Text RPG | Flambeee", "cinder"),
    ("games/echo-rounds.html", "Echo Rounds | Flambeee", "echo-rounds"),
    ("games/empty-hands.html", "Empty Hands | Flambeee", "empty-hands"),
    ("games/gavel.html", "GAVEL | Flambeee", "gavel"),
    ("games/stow.html", "STOW | Flambeee", "stow"),
    ("games/sluice.html", "SLUICE - Flambeee", "sluice"),
    ("games/fulcrum.html", "FULCRUM - Flambeee", "fulcrum"),
    ("games/crease.html", "CREASE - Flambeee", "crease"),
    ("games/oneway.html", "ONEWAY - Flambeee", "oneway"),
    ("games/haul.html", "HAUL - Flambeee", "haul"),
    ("games/kerf.html", "KERF - Flambeee", "kerf"),
    ("games/lightfare.html", "LIGHTFARE | Flambeee", "lightfare"),
    ("games/minesweeper.html", "\U0001F525 Flambeee Minesweeper", "h1-board-full"),
    ("games/saltline.html", "Saltline | Flambeee", "saltline"),
    ("games/simon.html", "\U0001F525 Flambeee Simon", "simon"),
    ("games/tint.html", "TINT | Flambeee", "tint"),
    ("games/trace.html", "TRACE | Flambeee", "trace"),
    ("games/trivet.html", "TRIVET | Flambeee", "trivet"),
    ("games/typewreck.html", "Typewreck | Flambeee", "typewreck"),
    ("games/wordfire.html", "\U0001F525 Wordfire \u2014 Flambeee", "h1-board-keys"),
    ("apps/index.html", "Day Pad | Flambeee Apps", "app-daypad"),
    ("apps/timer.html", "Timer | Flambeee Apps", "app-timer"),
    ("apps/tally.html", "Tally | Flambeee Apps", "app-tally"),
    ("apps/dice.html", "Dice | Flambeee Apps", "app-dice"),
    ("apps/coin.html", "Coin Flip | Flambeee Apps", "app-coin"),
    ("apps/convert.html", "Convert | Flambeee Apps", "app-convert"),
]

EXPECTED_H1 = {
    "h1-grid": "Flambeee 2048",
    "h1-board-full": "\U0001F525 Flambeee Minesweeper",
    "h1-board-keys": "\U0001F525 Wordfire",
    "afterglow": "Afterglow",
    "cinder": "CINDER",
    "echo-rounds": "ECHO ROUNDS",
    "empty-hands": "EMPTY HANDS",
    "gavel": "GAVEL",
    "stow": "STOW",
    "sluice": "SLUICE",
    "fulcrum": "FULCRUM",
    "crease": "CREASE",
    "oneway": "ONEWAY",
    "haul": "HAUL",
    "kerf": "KERF",
    "lightfare": "LIGHTFARE",
    "saltline": "SALTLINE",
    "simon": "\U0001F525 Flambeee Simon",
    "tint": "TINT",
    "trace": "TRACE",
    "trivet": "TRIVET",
    "typewreck": "TYPEWRECK",
    "app-daypad": "Day Pad",
    "app-timer": "Timer",
    "app-tally": "Tally",
    "app-dice": "Dice",
    "app-coin": "Coin Flip",
    "app-convert": "Convert",
}


def self_check():
    """Harness self-check fixture. Returns a list of violations (empty = ok).
    Any violation means exit 2 RED."""
    problems = []
    if BASE_URL != "https://flambeee.com":
        problems.append("BASE_URL default moved off https://flambeee.com")
    if not (5000 <= NAV_TIMEOUT_MS <= 60000):
        problems.append("NAV_TIMEOUT_MS out of range 5000..60000")
    if not (5 <= HTTP_TIMEOUT_S <= 60):
        problems.append("HTTP_TIMEOUT_S out of range 5..60")
    if not (120 <= RUN_BUDGET_S <= 600):
        problems.append("RUN_BUDGET_S out of range 120..600")
    if DESKTOP_VIEWPORT_W != 1280 or DESKTOP_VIEWPORT_H != 800:
        problems.append("viewport must be exactly 1280x800")
    if EXPECTED_PAGES != 28 or len(LEAF_ROWS) != 28:
        problems.append("EXPECTED_PAGES/LEAF_ROWS must be exactly 28")
    if EXPECTED_GAMES != 22 or EXPECTED_APPS != 6:
        problems.append("game/app split must be 22/6")
    if EXPECTED_GAME_CARDS != 22 or EXPECTED_APP_CARDS != 6:
        problems.append("hub card counts must be 22/6")
    if EXPECTED_CACHE != 62 or EXPECTED_PRECACHE != 35:
        problems.append("cache pins must be 62/35")
    if FRESH_CONTEXT_PER_PAGE is not True or CACHE_BYPASS is not True:
        problems.append("fresh context and cache bypass must be true")
    if MAX_NAV_RETRIES != 1:
        problems.append("MAX_NAV_RETRIES must be 1")
    if len(EXPECTED_GAME_ORDER) != 22 or len(EXPECTED_APP_ORDER) != 6:
        problems.append("hub order lists must be 22/6")
    return problems


class Logger:
    def __init__(self, path):
        self.path = path
        self.fh = open(path, "w", encoding="utf-8")
        self.lines = []

    def log(self, text=""):
        print(text, flush=True)
        self.fh.write(text + "\n")
        self.lines.append(text)

    def close(self):
        self.fh.close()


def http_get(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "flambeee-story232-proof/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.headers.get_content_type(), resp.read()
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        ctype = ""
        try:
            ctype = e.headers.get_content_type()
        except Exception:
            pass
        return e.code, ctype, body
    except Exception as e:
        return None, "", ("TRANSPORT-ERROR: %s" % e).encode("utf-8", "replace")


def visible_nonzero(locator):
    try:
        if not locator.is_visible():
            return False, "not visible"
    except Exception as e:
        return False, "visibility query failed: %s" % e
    try:
        box = locator.bounding_box()
    except Exception as e:
        return False, "bounding box query failed: %s" % e
    if not box or box.get("width", 0) <= 0 or box.get("height", 0) <= 0:
        return False, "zero bounding box"
    return True, ""


def probe_page(page, kind):
    """Marker + control probes for one loaded leaf page.

    Returns (ok, marker_text, control_text, fail_reason)."""
    # --- marker: every leaf page ships an h1; assert its shipped text ---
    exp = EXPECTED_H1.get(kind)
    if exp is None:
        return False, "", "", "no expected h1 registered for kind %r" % kind
    try:
        h1 = page.locator("h1").first
        ok, why = visible_nonzero(h1)
        if not ok:
            return False, "", "", "h1 not visible/nonzero: %s" % why
        got = h1.inner_text().strip()
    except Exception as e:
        return False, "", "", "h1 read failed: %s" % e
    if got != exp:
        return False, "", "", "h1 mismatch: got %r want %r" % (got, exp)
    marker_text = "h1 %r" % got

    # --- controls ---
    def need(sel, label):
        try:
            loc = page.locator(sel).first
        except Exception as e:
            return False, "selector %s query failed: %s" % (sel, e)
        ok, why = visible_nonzero(loc)
        if not ok:
            return False, "%s (%s) %s" % (label, sel, why)
        return True, ""

    if kind == "h1-grid":
        ok, why = need("#grid", "#grid")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#grid visible nonzero", ""
    if kind == "afterglow":
        for sel, label in (("#board", "canvas #board"), ("#btn-start", "start button")):
            ok, why = need(sel, label)
            if not ok:
                return False, marker_text, "", "control miss: " + why
        return True, marker_text, "canvas #board + #btn-start visible", ""
    if kind == "cinder":
        ok, why = need("#promptInput", "input #promptInput")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#promptInput visible", ""
    if kind == "echo-rounds":
        ok, why = need("canvas#c", "canvas #c")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        # START affordance in normal flow: a visible START button, else the
        # #status line that carries the start instruction.
        start_probe = ""
        try:
            btn = page.get_by_role("button", name=re.compile("start", re.I)).first
            if btn.count() > 0 and btn.is_visible():
                box = btn.bounding_box()
                if box and box["width"] > 0 and box["height"] > 0:
                    start_probe = "START button %r" % btn.inner_text().strip()
        except Exception:
            pass
        if not start_probe:
            ok2, why2 = need("#status", "#status start line")
            if not ok2:
                return False, marker_text, "", "control miss: no START button and " + why2
            start_probe = "#status start line visible"
        return True, marker_text, "canvas #c + " + start_probe, ""
    if kind == "empty-hands":
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            btns = page.locator("#screen button").all()
            nvis = 0
            for b in btns:
                try:
                    if b.is_visible():
                        nvis += 1
                except Exception:
                    pass
            n = len(btns)
        except Exception as e:
            return False, marker_text, "", "control miss: #screen button count failed: %s" % e
        if nvis < 1:
            return False, marker_text, "", "control miss: zero visible buttons inside #screen (%d present)" % n
        return True, marker_text, "#screen + %d visible button(s) inside" % nvis, ""
    if kind == "gavel":
        # #screen must be visible; BID/PASS/stepper are present in the DOM
        # but hidden inside #lotBlock until Start by design (row says
        # "present"), so they are asserted attached plus exact text.
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why

        def present(sel, label):
            try:
                loc = page.locator(sel).first
                if loc.count() < 1:
                    return False, "%s (%s) absent from DOM" % (label, sel)
            except Exception as e:
                return False, "%s (%s) query failed: %s" % (label, sel, e)
            return True, ""

        for sel, label in (("#bidBtn", "BID button"), ("#passBtn", "PASS button"),
                           ("#bidMinus", "bid stepper -"), ("#bidPlus", "bid stepper +"),
                           ("#bidInput", "bid input")):
            ok, why = present(sel, label)
            if not ok:
                return False, marker_text, "", "control miss: " + why
        try:
            bidt = page.locator("#bidBtn").first.inner_text().strip()
            passt = page.locator("#passBtn").first.inner_text().strip()
        except Exception as e:
            return False, marker_text, "", "control miss: button text read failed: %s" % e
        if bidt != "BID" or passt != "PASS":
            return False, marker_text, "", "control miss: BID/PASS text got %r/%r" % (bidt, passt)
        return True, marker_text, "#screen visible + BID/PASS + stepper present-in-DOM", ""
    if kind == "stow":
        # TITLE state: #board lives inside hidden #runBlock until START,
        # so h1 + visible START are the anchored controls (same shape as
        # the gavel row: screen visible, primary button present).
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        ok, why = need("#startBtn", "START button")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            startt = page.locator("#startBtn").first.inner_text().strip()
        except Exception as e:
            return False, marker_text, "", "START text read failed: %s" % e
        if startt != "START":
            return False, marker_text, "", "START text got %r" % startt
        return True, marker_text, "#screen + START visible", ""
    if kind == "sluice":
        # TITLE state: #jugs and the pour/undo panel are hidden until
        # START, so h1 + visible START are the anchored controls (same
        # shape as the stow row).
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        ok, why = need("#startBtn", "START button")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            startt = page.locator("#startBtn").first.inner_text().strip()
        except Exception as e:
            return False, marker_text, "", "START text read failed: %s" % e
        if startt != "START":
            return False, marker_text, "", "START text got %r" % startt
        return True, marker_text, "#screen + START visible", ""
    if kind == "fulcrum":
        # TITLE state: #jugs and the pour/undo panel are hidden until
        # START, so h1 + visible START are the anchored controls (same
        # shape as the stow row).
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        ok, why = need("#startBtn", "START button")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            startt = page.locator("#startBtn").first.inner_text().strip()
        except Exception as e:
            return False, marker_text, "", "START text read failed: %s" % e
        if startt != "Start":
            return False, marker_text, "", "START text got %r" % startt
        return True, marker_text, "#screen + START visible", ""
    if kind == "crease":
        # TITLE state probe, fulcrum shape: #screen + START visible.
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        ok, why = need("#startBtn", "START button")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            startt = page.locator("#startBtn").first.inner_text().strip()
        except Exception as e:
            return False, marker_text, "", "START text read failed: %s" % e
        if startt != "Start":
            return False, marker_text, "", "START text got %r" % startt
        return True, marker_text, "#screen + START visible", ""
    if kind == "oneway":
        # TITLE state probe, crease shape: #screen + START visible.
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        ok, why = need("#startBtn", "START button")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            startt = page.locator("#startBtn").first.inner_text().strip()
        except Exception as e:
            return False, marker_text, "", "START text read failed: %s" % e
        if startt != "Start":
            return False, marker_text, "", "START text got %r" % startt
        return True, marker_text, "#screen + START visible", ""
    if kind == "haul":
        # TITLE state probe: the Start hauling button carries the
        # section 1.10 label; id-free so the probe is
        # shape-agnostic.
        try:
            loc = page.locator('button:has-text("Start hauling")').first
        except Exception as e:
            return False, marker_text, "", "start query failed: %s" % e
        ok, why = visible_nonzero(loc)
        if not ok:
            return False, marker_text, "", (
                "control miss: Start hauling button: " + why)
        return True, marker_text, "Start hauling button visible", ""
    if kind == "kerf":
        # TITLE probe: #screen + Start visible (kerf shape).
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            loc = page.locator('button:has-text("Start")').first
        except Exception as e:
            return False, marker_text, "", "start query failed: %s" % e
        ok, why = visible_nonzero(loc)
        if not ok:
            return False, marker_text, "", (
                "control miss: Start button: " + why)
        return True, marker_text, "#screen + Start visible", ""
    if kind == "lightfare":
        ok, why = need("#board", "#board maze")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#board maze visible nonzero", ""
    if kind == "h1-board-full":
        ok, why = need("#board", "#board")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        for sel, label in (("button[data-diff]", "difficulty buttons"),
                           ("#flagMode", "Flag Mode"), ("#resetBtn", "Reset")):
            try:
                loc = page.locator(sel).first
                ok2, why2 = visible_nonzero(loc)
            except Exception as e:
                return False, marker_text, "", "control miss: %s query failed: %s" % (label, e)
            if not ok2:
                return False, marker_text, "", "control miss: %s %s" % (label, why2)
        try:
            nd = page.locator("button[data-diff]").count()
        except Exception as e:
            return False, marker_text, "", "control miss: difficulty count failed: %s" % e
        return True, marker_text, "#board + %d difficulty + Flag Mode + Reset" % nd, ""
    if kind == "saltline":
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#screen visible", ""
    if kind == "simon":
        ok, why = need(".game-board", ".game-board")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            n = page.locator(".game-board .pad").count()
        except Exception as e:
            return False, marker_text, "", "control miss: pad count failed: %s" % e
        if n != 4:
            return False, marker_text, "", "control miss: .pad children %d, want 4" % n
        return True, marker_text, ".game-board + 4 pads", ""
    if kind == "tint":
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            btns = page.locator("button.action").all()
            nvis = 0
            for b in btns:
                try:
                    if b.is_visible():
                        nvis += 1
                except Exception:
                    pass
        except Exception as e:
            return False, marker_text, "", "control miss: button count failed: %s" % e
        if nvis < 1:
            return False, marker_text, "", "control miss: zero visible action buttons on tint path"
        return True, marker_text, "#screen + %d visible action button(s)" % nvis, ""
    if kind == "trace":
        for sel, label in (("#screen", "#screen"), ("canvas", "canvas")):
            ok, why = need(sel, label)
            if not ok:
                return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#screen + canvas visible", ""
    if kind == "trivet":
        ok, why = need("#screen", "#screen")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        ok, why = need("#hold", "HOLD button")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            ht = page.locator("#hold").first.inner_text().strip()
        except Exception as e:
            return False, marker_text, "", "control miss: HOLD text read failed: %s" % e
        if ht != "HOLD":
            return False, marker_text, "", "control miss: HOLD text got %r" % ht
        try:
            st = page.locator("#screen").first.get_attribute("data-state")
        except Exception:
            st = None
        return True, marker_text, "#screen data-state=%r + HOLD visible" % st, ""
    if kind == "typewreck":
        # Canvas lives inside #play[hidden] until start by design (row says
        # "canvas present"), so assert DOM presence, not visibility.
        try:
            if page.locator("canvas").count() < 1:
                return False, marker_text, "", "control miss: no canvas in DOM"
        except Exception as e:
            return False, marker_text, "", "control miss: canvas query failed: %s" % e
        return True, marker_text, "canvas present-in-DOM", ""
    if kind == "h1-board-keys":
        ok, why = need("#board", "#board")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        ok, why = need("#keyboard", "#keyboard")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        try:
            page.wait_for_selector("#keyboard .key", timeout=10000)
            n = page.locator("#keyboard .key").count()
        except Exception as e:
            return False, marker_text, "", "control miss: .key row never built: %s" % e
        if n < 1:
            return False, marker_text, "", "control miss: zero .key children"
        return True, marker_text, "#board + #keyboard (%d keys)" % n, ""
    if kind == "app-daypad":
        for sel, label in (("#noteInput", "#noteInput"), ("#noteSave", "#noteSave")):
            ok, why = need(sel, label)
            if not ok:
                return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#noteInput + #noteSave visible", ""
    if kind == "app-timer":
        ok, why = need("#minutesInput", "#minutesInput")
        if not ok:
            return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#minutesInput visible", ""
    if kind == "app-tally":
        for sel, label in (("#nameInput", "#nameInput"), ("#plusBtn", "#plusBtn")):
            ok, why = need(sel, label)
            if not ok:
                return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#nameInput + #plusBtn visible", ""
    if kind == "app-dice":
        for sel, label in (("#sidesInput", "#sidesInput"), ("#rollBtn", "#rollBtn")):
            ok, why = need(sel, label)
            if not ok:
                return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#sidesInput + #rollBtn visible", ""
    if kind == "app-coin":
        for sel, label in (("#callInput", "#callInput"), ("#flipBtn", "#flipBtn")):
            ok, why = need(sel, label)
            if not ok:
                return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#callInput + #flipBtn visible", ""
    if kind == "app-convert":
        for sel, label in (("#amountInput", "#amountInput"), ("#convertBtn", "#convertBtn")):
            ok, why = need(sel, label)
            if not ok:
                return False, marker_text, "", "control miss: " + why
        return True, marker_text, "#amountInput + #convertBtn visible", ""
    return False, marker_text, "", "unknown probe kind %r" % kind


def is_timeout_error(e):
    s = ("%s %s" % (type(e).__name__, e)).lower()
    return "timeout" in s


def run_browser_page(pw_browser_new_context, url, kind, expected_title, log, timeout_note):
    """Cold-load one page in a fresh context. Returns result dict."""
    console_errors = []
    page_errors = []
    failed_reqs = []
    resp_status = None
    resp_ctype = ""
    title = ""
    marker_text = ""
    control_text = ""
    fail_reason = ""
    attempts = 0
    t0 = time.time()
    while True:
        attempts += 1
        console_errors = []
        page_errors = []
        failed_reqs = []
        ctx = None
        try:
            ctx = pw_browser_new_context()
            page = ctx.new_page()
            page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: page_errors.append(str(e)))
            page.on("requestfailed", lambda r: failed_reqs.append("%s :: %s" % (r.url, r.failure)))
            resp = page.goto(url, wait_until="load", timeout=NAV_TIMEOUT_MS)
            if resp is None:
                fail_reason = "no response object from goto"
                raise RuntimeError(fail_reason)
            resp_status = resp.status
            try:
                headers = resp.headers or {}
                resp_ctype = headers.get("content-type", "")
            except Exception:
                resp_ctype = ""
            if resp_status != 200:
                fail_reason = "HTTP status %s, want 200" % resp_status
                break
            if "text/html" not in (resp_ctype or ""):
                fail_reason = "content-type %r, want text/html" % resp_ctype
                break
            try:
                title = page.title().strip()
            except Exception as e:
                fail_reason = "document.title read failed: %s" % e
                break
            if title != expected_title:
                fail_reason = "title mismatch: got %r want %r" % (title, expected_title)
                break
            # Settle window so post-load errors are observed, then probe.
            try:
                page.wait_for_timeout(1500)
            except Exception:
                pass
            ok, marker_text, control_text, why = probe_page(page, kind)
            if not ok:
                fail_reason = why
                break
            if console_errors:
                fail_reason = "console errors %d, first: %s" % (len(console_errors), console_errors[0][:300])
                break
            if page_errors:
                fail_reason = "page errors %d, first: %s" % (len(page_errors), page_errors[0][:300])
                break
            if failed_reqs:
                fail_reason = "failed requests %d, first: %s" % (len(failed_reqs), failed_reqs[0][:300])
                break
            fail_reason = ""
            break
        except Exception as e:
            if fail_reason:
                break
            if is_timeout_error(e) and attempts <= MAX_NAV_RETRIES:
                log.log("  RETRY %s (timeout path, attempt %d/%d): %s"
                        % (url, attempts + 1, MAX_NAV_RETRIES + 1, str(e)[:200]))
                try:
                    if ctx is not None:
                        ctx.close()
                except Exception:
                    pass
                ctx = None
                continue
            fail_reason = "navigation/probe exception: %s: %s" % (type(e).__name__, str(e)[:300])
            break
        finally:
            if ctx is not None:
                try:
                    ctx.close()
                except Exception:
                    pass
    dt = time.time() - t0
    status = "PASS" if not fail_reason else "FAIL"
    return {
        "url": url, "kind": kind, "status": status, "reason": fail_reason,
        "http": resp_status, "ctype": resp_ctype, "title": title,
        "marker": marker_text, "control": control_text,
        "console": len(console_errors), "pageerr": len(page_errors),
        "failedreq": len(failed_reqs), "attempts": attempts,
        "seconds": dt,
        "first_console": console_errors[0][:200] if console_errors else "",
        "first_pageerr": page_errors[0][:200] if page_errors else "",
        "first_failedreq": failed_reqs[0][:200] if failed_reqs else "",
    }


def run_hub_browser_checks(browser, base, log):
    """Hub copy/structure checks in a fresh browser context. Returns dict."""
    out = {"checks": [], "ok": True}
    ctx = None
    try:
        ctx = browser.new_context(viewport={"width": DESKTOP_VIEWPORT_W,
                                            "height": DESKTOP_VIEWPORT_H})
        page = ctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        resp = page.goto(base + "/", wait_until="load", timeout=NAV_TIMEOUT_MS)
        page.wait_for_timeout(1500)
        status = resp.status if resp else None
        out["hub_status"] = status
        if status != 200:
            out["checks"].append(("hub HTTP 200", False, "got %r" % status))
            out["ok"] = False
            return out
        # H1 / hero
        try:
            h1t = page.locator("h1").first.inner_text()
        except Exception as e:
            h1t = ""
            out["checks"].append(("hub h1 readable", False, str(e)[:150]))
            out["ok"] = False
        if "zero friction" in h1t:
            out["checks"].append(("h1 contains 'zero friction'", True, h1t.strip()[:80]))
        else:
            out["checks"].append(("h1 contains 'zero friction'", False, repr(h1t.strip()[:120])))
            out["ok"] = False
        try:
            body = page.locator("body").inner_text()
        except Exception:
            body = ""
        if HERO_PARAGRAPH in body:
            out["checks"].append(("hero paragraph exact", True, HERO_PARAGRAPH))
        else:
            out["checks"].append(("hero paragraph exact", False, "paragraph text not found verbatim"))
            out["ok"] = False
        # Game cards in #games
        try:
            game_hrefs = page.locator("#games .game-card a.play-btn").all()
            game_slugs = []
            for a in game_hrefs:
                href = a.get_attribute("href") or ""
                m = re.search(r"games/([A-Za-z0-9-]+)\.html", href)
                if m:
                    game_slugs.append(m.group(1))
            ngame = page.locator("#games .game-card").count()
        except Exception as e:
            game_slugs, ngame = [], -1
            out["checks"].append(("games grid readable", False, str(e)[:150]))
            out["ok"] = False
        if ngame == EXPECTED_GAME_CARDS and game_slugs == EXPECTED_GAME_ORDER:
            out["checks"].append(("16 game cards in shipped order", True, ",".join(game_slugs)))
        else:
            out["checks"].append(("16 game cards in shipped order", False,
                                  "count=%r slugs=%r" % (ngame, game_slugs)))
            out["ok"] = False
        # App cards in #apps
        try:
            app_hrefs = page.locator("#apps .game-card a.play-btn").all()
            app_slugs = []
            for a in app_hrefs:
                href = a.get_attribute("href") or ""
                m = re.search(r"apps/([A-Za-z0-9-]+)(?:\.html)?$", href)
                if m:
                    app_slugs.append(m.group(1))
            napp = page.locator("#apps .game-card").count()
        except Exception as e:
            app_slugs, napp = [], -1
            out["checks"].append(("apps grid readable", False, str(e)[:150]))
            out["ok"] = False
        if napp == EXPECTED_APP_CARDS and app_slugs == EXPECTED_APP_ORDER:
            out["checks"].append(("6 app cards with Open hrefs", True, ",".join(app_slugs)))
        else:
            out["checks"].append(("6 app cards with Open hrefs", False,
                                  "count=%r slugs=%r" % (napp, app_slugs)))
            out["ok"] = False
        # What is New names version + cache
        if HUB_VERSION in body:
            out["checks"].append(("What is New names %s" % HUB_VERSION, True, HUB_VERSION))
        else:
            out["checks"].append(("What is New names %s" % HUB_VERSION, False, "not found"))
            out["ok"] = False
        # The "Cache version 61" prose rides in the v0.80.0 What's New
        # paragraph (re-pinned in the release-wave commit, like HUB_VERSION
        # above); the live cache number is also pinned by EXPECTED_CACHE.
        if re.search(r"[Cc]ache version 61", body):
            out["checks"].append(("hub states cache version 61 (v0.80.0 note)", True, "Cache version 61"))
        else:
            out["checks"].append(("hub states cache version 61", False, "not found"))
            out["ok"] = False
    except Exception as e:
        out["checks"].append(("hub browser load", False, "%s: %s" % (type(e).__name__, str(e)[:200])))
        out["ok"] = False
    finally:
        if ctx is not None:
            try:
                ctx.close()
            except Exception:
                pass
    return out


def run_http_hub_checks(base, log):
    """HTTP-level hub checks: sw.js pins and served index sha parity."""
    out = {"checks": [], "ok": True}
    sw_url = base + "/sw.js"
    st, ct, body = http_get(sw_url, HTTP_TIMEOUT_S)
    out["sw_status"] = st
    if st != 200:
        out["checks"].append(("served /sw.js HTTP 200", False, "got %r" % st))
        out["ok"] = False
        return out
    try:
        text = body.decode("utf-8", "replace")
    except Exception:
        text = ""
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", text)
    ver = int(m.group(1)) if m else None
    if ver == EXPECTED_CACHE:
        out["checks"].append(("sw CACHE_VERSION = %d" % EXPECTED_CACHE, True, "CACHE_VERSION = %d" % ver))
    else:
        out["checks"].append(("sw CACHE_VERSION = %d" % EXPECTED_CACHE, False, "got %r" % ver))
        out["ok"] = False
    out["sw_version"] = ver
    m2 = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", text, re.S)
    if m2:
        entries = [x.strip() for x in m2.group(1).split(",") if x.strip()]
        n = len(entries)
    else:
        n = -1
    out["precache_n"] = n
    if n == EXPECTED_PRECACHE:
        out["checks"].append(("sw PRECACHE_URLS %d entries" % EXPECTED_PRECACHE, True, "%d entries" % n))
    else:
        out["checks"].append(("sw PRECACHE_URLS %d entries" % EXPECTED_PRECACHE, False, "got %r" % n))
        out["ok"] = False
    # Served index sha vs repo sha.
    st2, ct2, ibody = http_get(base + "/", HTTP_TIMEOUT_S)
    served_sha = hashlib.sha256(ibody).hexdigest() if st2 == 200 else ""
    out["served_sha"] = served_sha
    out["served_status"] = st2
    out["served_ctype"] = ct2
    import os
    repo_index = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "..", "website", "index.html")
    try:
        with open(repo_index, "rb") as fh:
            repo_sha = hashlib.sha256(fh.read()).hexdigest()
    except Exception as e:
        repo_sha = "UNREADABLE: %s" % e
    out["repo_sha"] = repo_sha
    if st2 == 200 and served_sha == repo_sha:
        out["checks"].append(("served index sha == repo sha", True, served_sha[:16] + "..."))
    else:
        out["checks"].append(("served index sha == repo sha", False,
                              "served=%s repo=%s" % (served_sha[:16], str(repo_sha)[:16])))
        out["ok"] = False
    return out


def collect_internal_hrefs():
    """Distinct internal games/*.html and apps/*.html hrefs in the hub and
    apps index sources. N is counted at runtime."""
    import os
    found = []
    repo_root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    for rel in ("website/index.html", "website/apps/index.html"):
        try:
            with open(os.path.join(repo_root, rel), encoding="utf-8") as fh:
                src = fh.read()
        except Exception:
            continue
        for m in re.finditer(r'href="([^"]+)"', src):
            href = m.group(1)
            if href.startswith(("http://", "https://")):
                # Map own-host absolute links back to base-relative paths.
                mm = re.match(r"https?://(www\.)?flambeee\.com(/(.*))?$", href)
                if not mm:
                    continue
                href = "/" + (mm.group(3) or "")
            href = href.split("#")[0].split("?")[0]
            if href.startswith(("/", "./", "../", "games/", "apps/")):
                tail = href.rsplit("/", 1)[-1]
                head = href
                if re.search(r"(^|/)games/[A-Za-z0-9-]+\.html$", head) or \
                   re.search(r"(^|/)apps/[A-Za-z0-9-]+(\.html)?$", head):
                    norm = head
                    if norm.startswith("../"):
                        norm = norm[3:]
                    elif norm.startswith("./"):
                        norm = norm[2:]
                    elif norm.startswith("/"):
                        norm = norm[1:]
                    if norm not in found:
                        found.append(norm)
    return sorted(found)


def main():
    ap = argparse.ArgumentParser(description="Story 232 cold-browser live channel proof")
    ap.add_argument("--base", default=BASE_URL, help="base URL (green run always uses default)")
    ap.add_argument("--pages", default="",
                    help="subset triage only, e.g. gavel.html,trivet.html (never the green run)")
    args = ap.parse_args()
    base = args.base.rstrip("/")
    cmd_text = " ".join(sys.argv)

    import os
    log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "proof-logs", "live-channel-green-2026-12-16.txt")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    log = Logger(log_path)
    start_ts = datetime.now(timezone.utc).astimezone()
    run_start = time.time()

    log.log("Story 232 cold-browser live channel proof - Session 93 - 2026-12-16")
    log.log("command: python3 dev/live-channel-proof.py %s"
            % " ".join(sys.argv[1:]))
    log.log("started: %s" % start_ts.strftime("%Y-%m-%d %H:%M:%S %Z"))
    log.log("base: %s" % base)
    log.log("python: %s" % sys.version.split()[0])
    try:
        import subprocess as _sp
        gitsha = _sp.check_output(["git", "rev-parse", "--short", "HEAD"],
                                  cwd=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."),
                                  stderr=_sp.DEVNULL, timeout=10).decode().strip()
    except Exception:
        gitsha = "unknown"
    log.log("repo HEAD: %s" % gitsha)
    log.log("constants: BASE_URL=%s NAV_TIMEOUT_MS=%d HTTP_TIMEOUT_S=%d RUN_BUDGET_S=%d "
            "viewport=%dx%d EXPECTED_PAGES=%d EXPECTED_GAMES=%d EXPECTED_APPS=%d "
            "EXPECTED_GAME_CARDS=%d EXPECTED_APP_CARDS=%d EXPECTED_CACHE=%d EXPECTED_PRECACHE=%d "
            "fresh_context=%s cache_bypass=%s MAX_NAV_RETRIES=%d"
            % (BASE_URL, NAV_TIMEOUT_MS, HTTP_TIMEOUT_S, RUN_BUDGET_S,
               DESKTOP_VIEWPORT_W, DESKTOP_VIEWPORT_H, EXPECTED_PAGES, EXPECTED_GAMES,
               EXPECTED_APPS, EXPECTED_GAME_CARDS, EXPECTED_APP_CARDS, EXPECTED_CACHE,
               EXPECTED_PRECACHE, FRESH_CONTEXT_PER_PAGE, CACHE_BYPASS, MAX_NAV_RETRIES))

    # Self-check fixture (RED reserved).
    problems = self_check()
    if problems:
        for p in problems:
            log.log("SELF-CHECK FAIL: %s" % p)
        log.log("RESULT: RED (exit 2)")
        log.close()
        return 2

    subset = [s.strip() for s in args.pages.split(",") if s.strip()] if args.pages else []
    rows = LEAF_ROWS
    if subset:
        rows = [r for r in LEAF_ROWS if r[0].rsplit("/", 1)[-1] in subset or r[0] in subset]
        log.log("SUBSET TRIAGE ONLY (never the green run): %s" % ",".join(subset))
        if not rows:
            log.log("RESULT: FAIL (exit 1) - subset matched zero rows")
            log.close()
            return 1

    # Playwright import. Missing piece -> SKIP with HTTP-only fallback.
    try:
        from playwright.sync_api import sync_playwright
        import playwright
        pw_version = getattr(playwright, "__version__", "unknown")
    except Exception as e:
        log.log("SKIP: playwright import failed: %s: %s" % (type(e).__name__, e))
        log.log("missing piece: playwright module (system python has no playwright; "
                "use the flambeee venv)")
        fallback = http_fallback(base, rows, log)
        log.log("LIMITATION: browser legs unclaimed; HTTP-only fallback %s." % fallback)
        log.log("RESULT: SKIP (exit 3)")
        log.close()
        return 3
    log.log("NOTE D1: story rows claim 2048/minesweeper/wordfire ship no h1; repo and live "
            "ship h1 (Flambeee 2048 / fire+Flambeee Minesweeper / fire+Wordfire). "
            "Probes assert the shipped h1 plus the board anchor.")
    log.log("NOTE D2: gavel BID/PASS/stepper (inside #lotBlock[hidden]) and typewreck canvas "
            "(inside #play[hidden]) stay hidden until Start by design; rows say 'present', "
            "so probes assert DOM presence plus exact text, #screen stays visible.")
    log.log("playwright: %s" % pw_version)

    results = []
    hub_browser = None
    hub_http = None
    sweep = None
    overall_fail = ""
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:
            log.log("SKIP: chromium launch failed: %s: %s" % (type(e).__name__, e))
            log.log("missing piece: chromium launch (see error above)")
            fallback = http_fallback(base, rows, log)
            log.log("LIMITATION: browser legs unclaimed; HTTP-only fallback %s." % fallback)
            log.log("RESULT: SKIP (exit 3)")
            log.close()
            return 3
        try:
            log.log("chromium: %s" % browser.version)
        except Exception:
            pass

        def new_context():
            ctx = browser.new_context(viewport={"width": DESKTOP_VIEWPORT_W,
                                                "height": DESKTOP_VIEWPORT_H})
            if CACHE_BYPASS:
                try:
                    ctx.set_extra_http_headers({"Cache-Control": "no-cache",
                                                "Pragma": "no-cache"})
                except Exception:
                    pass
            return ctx

        log.log("")
        log.log("--- leaf pages: %d rows ---" % len(rows))
        for i, (rel, title, kind) in enumerate(rows, 1):
            elapsed = time.time() - run_start
            url = base + "/" + rel
            if elapsed > RUN_BUDGET_S:
                log.log("[%02d/%02d] %s FAIL: run budget %ds exceeded at %.1fs"
                        % (i, len(rows), url, RUN_BUDGET_S, elapsed))
                results.append({"url": url, "kind": kind, "status": "FAIL",
                                "reason": "run budget exceeded", "http": None,
                                "ctype": "", "title": "", "marker": "", "control": "",
                                "console": -1, "pageerr": -1, "failedreq": -1,
                                "attempts": 0, "seconds": 0.0,
                                "first_console": "", "first_pageerr": "", "first_failedreq": ""})
                overall_fail = overall_fail or "run budget exceeded"
                continue
            r = run_browser_page(new_context, url, kind, title, log, "")
            results.append(r)
            if r["status"] == "PASS":
                log.log("[%02d/%02d] %s PASS http=%s title=match marker=[%s] control=[%s] "
                        "console=0 pageerr=0 failedreq=0 attempts=%d %.1fs"
                        % (i, len(rows), url, r["http"], r["marker"], r["control"],
                           r["attempts"], r["seconds"]))
            else:
                log.log("[%02d/%02d] %s FAIL: %s (http=%s title=%r console=%d pageerr=%d "
                        "failedreq=%d attempts=%d %.1fs)"
                        % (i, len(rows), url, r["reason"], r["http"], r["title"],
                           r["console"], r["pageerr"], r["failedreq"], r["attempts"],
                           r["seconds"]))

        log.log("")
        log.log("--- hub checks (%s/) ---" % base)
        hub_browser = run_hub_browser_checks(browser, base, log)
        for name, ok, detail in hub_browser["checks"]:
            log.log("hub [%s] %s :: %s" % ("PASS" if ok else "FAIL", name, detail))
        hub_http = run_http_hub_checks(base, log)
        for name, ok, detail in hub_http["checks"]:
            log.log("hub [%s] %s :: %s" % ("PASS" if ok else "FAIL", name, detail))
        # Mid-run deploy guard: re-read served sw version at the end.
        try:
            st, _ct, body = http_get(base + "/sw.js", HTTP_TIMEOUT_S)
            mend = re.search(r"CACHE_VERSION\s*=\s*(\d+)",
                             body.decode("utf-8", "replace")) if st == 200 else None
            vend = int(mend.group(1)) if mend else None
            if vend != hub_http.get("sw_version"):
                log.log("hub [FAIL] sw version moved mid-run: start=%r end=%r -> run VOID"
                        % (hub_http.get("sw_version"), vend))
                hub_http["ok"] = False
            else:
                log.log("hub [PASS] sw version stable at %r through run" % vend)
        except Exception as e:
            log.log("hub [FAIL] end-of-run sw re-read failed: %s" % e)
            hub_http["ok"] = False

        log.log("")
        log.log("--- dead-link sweep ---")
        hrefs = collect_internal_hrefs()
        log.log("internal hrefs found in website/index.html + website/apps/index.html: %d" % len(hrefs))
        dead = []
        for h in hrefs:
            st, _ct, _b = http_get(base + "/" + h, HTTP_TIMEOUT_S)
            flag = "" if st == 200 else "  DEAD (got %r)" % st
            log.log("  %s -> %s%s" % (h, st, flag))
            if st != 200:
                dead.append((h, st))
        sweep = {"n": len(hrefs), "dead": dead}
        log.log("dead-link sweep: %d failures of %d found" % (len(dead), len(hrefs)))

        try:
            browser.close()
        except Exception:
            pass

    npass = sum(1 for r in results if r["status"] == "PASS")
    nfail = len(results) - npass
    hub_ok = bool(hub_browser and hub_browser["ok"] and hub_http and hub_http["ok"])
    sweep_ok = bool(sweep is not None and len(sweep["dead"]) == 0)
    full_green = (not subset) and npass == EXPECTED_PAGES and nfail == 0 and hub_ok and sweep_ok

    log.log("")
    log.log("summary: leaf %d/%d PASS (%d FAIL), hub %s, links %d/%d ok" %
            (npass, len(results), nfail, "PASS" if hub_ok else "FAIL",
             (sweep["n"] - len(sweep["dead"])) if sweep else 0, sweep["n"] if sweep else 0))
    for r in results:
        if r["status"] != "PASS":
            log.log("  FAIL %s :: %s" % (r["url"], r["reason"]))
    if hub_browser:
        for name, ok, detail in hub_browser["checks"]:
            if not ok:
                log.log("  HUB-FAIL %s :: %s" % (name, detail))
    if hub_http:
        for name, ok, detail in hub_http["checks"]:
            if not ok:
                log.log("  HUB-FAIL %s :: %s" % (name, detail))
    if sweep:
        for h, st in sweep["dead"]:
            log.log("  DEAD %s%s :: got %r" % (base + "/", h, st))
    total = time.time() - run_start
    log.log("elapsed: %.1fs of %ds budget" % (total, RUN_BUDGET_S))
    log.log("ended: %s" % datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"))
    if subset:
        code = 0 if (nfail == 0 and hub_ok and sweep_ok) else 1
        log.log("RESULT: SUBSET %s (exit %d; subset is never the green run)" %
                ("PASS" if code == 0 else "FAIL", code))
        log.close()
        return code
    if full_green:
        log.log("RESULT: PASS (exit 0) - 21/21 + hub PASS + 0 dead links")
        log.close()
        return 0
    log.log("RESULT: FAIL (exit 1)")
    log.close()
    return 1


def http_fallback(base, rows, log):
    """Plan B HTTP-only probes. Returns 'done' summary string. Never claims
    a browser test ran."""
    log.log("")
    log.log("--- HTTP-only fallback (NOT a browser test) ---")
    ok = 0
    for rel, title, kind in rows:
        st, ct, _b = http_get(base + "/" + rel, HTTP_TIMEOUT_S)
        good = (st == 200 and "text/html" in (ct or ""))
        log.log("  %s -> %s %s %s" % (rel, st, ct, "ok" if good else "BAD"))
        ok += good
    hub = run_http_hub_checks(base, log)
    for name, passed, detail in hub["checks"]:
        log.log("  fallback [%s] %s :: %s" % ("PASS" if passed else "FAIL", name, detail))
    return "%d/%d http-ok" % (ok, len(rows))


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        traceback.print_exc()
        code = 1
    sys.exit(code)
