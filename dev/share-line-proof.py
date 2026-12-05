#!/usr/bin/env python3
"""Share-line proof harness (Story 199, Session 82).

Release gate for the four-game copyable result line: Wordfire (Story 010),
TRACE (Story 177), Cinder (Story 197) and Afterglow (Story 198, only when it
lands). Zero website bytes: this file is the only touch.

Runs under:
    env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \
        dev/share-line-proof.py [--red-anchor 4bf0b94] [--game G] \
        [--viewport WxH] [--port N]

Lifecycle (design-handoff 199.2), printed as STATE lines in order:
    SERVE -> RED-CHECK (--red-anchor only, scratch extraction, removed on
    exit) -> FIXTURE (byte-exact rendered line vs pinned fixture) ->
    DISPLAY-PARITY (template variables equal the displayed DOM values) ->
    STATUS (granted 'Copied' 2000 ms with restart; denied exact string,
    line selected, 'Copied' never appears) -> SPOILER (per-game
    forbidden-token audit) -> TAP (one real touch tap per Copy button,
    state unchanged) -> verdict.

Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3. FAIL dominates SKIP.
RUN_BUDGET_S 300. Viewports 1280x800 and 375x667 for every game plus a
320x568 overflow leg. --game/--viewport filters print SKIPPED for every
non-selected probe and exit 3. Missing Playwright prints the contract-exact
FATAL line with zero probes and exits 3, never a fake PASS. Clipboard grant
refusal in headless records the granted leg as SKIP with the reason named,
never as a pass; the line text is still compared from the DOM.

The page clock is pinned to UTC day index 20786 (the fixture day) from an
init script, so every fixture in this file is byte-reproducible on any run
day. Only Date.now is shimmed; timers and the games' day maths are untouched.

Normative copy lives in website/games/*.html. On drift the harness fails and
the page wins.
"""

import argparse
import functools
import http.server
import io
import json
import os
import re
import shutil
import socketserver
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

# Self-heal re-exec under the team venv python; PYTHONPATH stripped because
# this host's PYTHONPATH shadows the 3.13 venv with a 3.14 tree.
_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_SHARE_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _env = os.environ.copy()
        _env.pop("PYTHONPATH", None)
        _env["FLAMBEEE_SHARE_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv, _env)
    except OSError:
        pass

# ---------------------------------------------------------------------------
# Tuning constants (design-handoff 199.4, all live here).
# ---------------------------------------------------------------------------
RUN_BUDGET_S = 300
VIEWPORT_A = (1280, 800)
VIEWPORT_B = (375, 667)
VIEWPORT_O = (320, 568)
RED_ANCHOR = "4bf0b94"
DEFAULT_PORT = 8932
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
COPY_STATUS_MS = 2000
COPY_OK = "Copied"
COPY_DENIED = "Copy unavailable. Select the result text and copy it."

# Contract-exact missing-Playwright line (same wording as Story 192/195).
MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No probes ran."
)

# Fixture day: UTC day index 20786 (2026-11-29). The harness pins the page
# clock here so D is byte-stable on every run.
PINNED_DAY = 20786
CLOCK_MS = PINNED_DAY * 86400000 + 43200000  # 2026-11-29T12:00:00Z
# Free-play seed is 'afterglow-' + Date.now() (startRun), so the pinned clock
# also pins the free-play sequence. The level generator can emit a layout whose
# only route crosses a hazard, and a hazard is an instant level fail, so some
# seeds are unwinnable at level index 1. That is pre-existing generator
# behavior, named as a follow-up and out of scope for Story 198. +1 ms selects
# a pinned sequence whose levels 0 and 1 both have a hazard-free path.
FREEPLAY_SEED_MS = CLOCK_MS + 1

CINDER_BUDGET = 120
AFTERGLOW_BUDGET = 120
TRACE_BUDGET = 120
# Wordfire carries no character budget in the contract (emoji grid).

GAMES = ["wordfire", "trace", "cinder", "afterglow"]
VP_TAGS = ["1280x800", "375x667", "320x568"]
VP_MAIN = ["1280x800", "375x667"]
VP_SIZE = {"1280x800": VIEWPORT_A, "375x667": VIEWPORT_B,
           "320x568": VIEWPORT_O}
MOBILE_VPS = {"375x667", "320x568"}

# Lifecycle order, emitted as STATE lines the first time each phase runs.
PHASE_ORDER = ["SERVE", "RED-CHECK", "FIXTURE", "DISPLAY-PARITY",
               "STATUS", "SPOILER", "TAP"]
_phase_idx = 0


def emit_phase(name):
    """Print STATE: <name> once, only when it is the next lifecycle phase."""
    global _phase_idx
    if _phase_idx < len(PHASE_ORDER) and PHASE_ORDER[_phase_idx] == name:
        print("STATE: %s" % name, flush=True)
        _phase_idx += 1


def phase_not_applicable(name):
    """Advance past a lifecycle phase that does not apply to this run
    (RED-CHECK in green mode) without printing it."""
    global _phase_idx
    if _phase_idx < len(PHASE_ORDER) and PHASE_ORDER[_phase_idx] == name:
        _phase_idx += 1


# ---------------------------------------------------------------------------
# Pinned fixtures (design-handoff 199.8; ASCII for 197/198 lines).
# ---------------------------------------------------------------------------
SHARE_URL = "https://flambeee.com/games/"
CINDER_FIXTURE = ("CINDER Day %d: QUEST COMPLETE, streak 4. " % PINNED_DAY
                  + SHARE_URL + "cinder.html")
AG_DAILY_FIXTURE = ("AFTERGLOW Day %d: 2 levels cleared. " % PINNED_DAY
                    + SHARE_URL + "afterglow.html")
AG_FREE_FIXTURE = ("AFTERGLOW free play: 2 levels cleared. "
                   + SHARE_URL + "afterglow.html")
TRACE_WIN_TEMPLATE = ("TRACE Day {D}: EXIT REACHED in {M} moves, "
                      "{P}% brushed. " + SHARE_URL + "trace.html")
TRACE_LOSE_TEMPLATE = ("TRACE Day {D}: OUT OF MOVES after 80 moves, "
                       "{P}% brushed. " + SHARE_URL + "trace.html")

# Wordfire: 2-guess daily win, no streak. buildShareText() emits the header,
# then one glyph row per board row: committed rows use their evaluated colors,
# rows past the committed rows are flat gray. A two-guess win commits
# [first guess, answer], so the rendered order is ybbgb then ggggg (an
# all-green first row would end the game at guess 1 and read "Wordfire 1/6",
# so 199.8's row listing is a multiset, not a render order). See the dev
# record for the full note.
_WORDFIRE_ROWS = ["ybbgb", "ggggg", "bbbbb", "bbbbb", "bbbbb", "bbbbb"]
_WORDFIRE_HEADER = "Wordfire 2/6"
_WF_GLYPHS = {"g": "\U0001F7E9", "y": "\U0001F7E8", "b": "\u2B1B"}
_WF_CB_GLYPHS = {"g": "\u25CF", "y": "\u25C7", "b": "\u2715"}


def wordfire_fixture(glyphs):
    rows = ["".join(glyphs[c] for c in r) for r in _WORDFIRE_ROWS]
    return _WORDFIRE_HEADER + "\n" + "\n".join(rows)


WF_STD_FIXTURE = wordfire_fixture(_WF_GLYPHS)
WF_CB_FIXTURE = wordfire_fixture(_WF_CB_GLYPHS)
# Fixed first guess for the pinned day's answer, recomputed at run time from
# the served word list (search below); this is the expected value.
WF_GUESS0_PATTERN = ["yellow", "gray", "gray", "green", "gray"]

# Per-game tap budgets: one real touchscreen.tap per Copy button per probe.
TAP_BUDGET = {"wordfire": 1, "trace": 1, "cinder": 1, "afterglow": 1}

# ---------------------------------------------------------------------------
# Spoiler lists (design-handoff 199.7 / story FR-6). Case-sensitive substrings
# unless noted; short tokens are matched on word boundaries.
# ---------------------------------------------------------------------------
CINDER_SPOILER_SUBSTR = [
    # five objectives + five labels (QUEST_TYPES)
    "Defeat 3 monsters", "Defeat 5 monsters", "Earn 100 gold",
    "Earn 100 gold from combat", "Earn 150 gold",
    "Earn 150 gold from combat",
    "Defeat a boss", "Defeat a boss (Shadow Knight or stronger)",
    # named monsters (MONSTERS[])
    "Mud Gremlin", "Forest Rat", "Goblin Scout", "Wild Boar", "Swamp Adder",
    "Orc Grunt", "Dark Cultist", "Stone Golem", "Wraith", "Ogre Brute",
    "Fire Elemental", "Frost Giant", "Shadow Knight", "Ancient Wyrm",
    "Void Horror",
    # code internals
    "BOSS_TIER", "rewardXp", "rewardGold", "QUEST_TYPES", "KIND_CYCLE",
]
CINDER_SPOILER_PAT = [r"\bMud\b", r"\bOrc\b", r"\bWraith\b"]

TRACE_SPOILER_SUBSTR = [
    "skeleton", "deriveTriple", "inkLen", "FIXED_TRIPLE", "skel:",
    "SHARE_CHAR_BUDGET", "dayIndexNow",
]
TRACE_SPOILER_PAT = [r"\btriple\.skel\b", r"\b\d+,\s*\d+\b"]
# Displayed outcome words are allow-listed by construction: they appear only
# inside 'EXIT REACHED' / 'OUT OF MOVES', which the templates carry.

AG_SPOILER_SUBSTR = [
    "afterglow-daily:", "seedFor", "generateLevel", "mulberry32",
    "AG.", "HAZARD", "PHASE_", "lit ", "dark", "reveal",
]
AG_SPOILER_PAT = [r"\blit\b", r"\bdark\b", r"\breveal\b"]

WF_SPOILER_SUBSTR = [
    "WORDFIRE_ANSWERS", "WORDFIRE_GUESSES", "wordfire-words",
    "buildShareText", "committedRows",
]

CHECKS = []   # (name, passed: bool, detail: str)
SKIPS = []    # (what, reason)


def record(name, passed, detail=""):
    CHECKS.append((name, bool(passed), detail))
    return passed


def skip(what, reason):
    SKIPS.append((what, reason))
    print("SKIPPED: %s (reason: %s)" % (what, reason), flush=True)


# ---------------------------------------------------------------------------
# Small helpers.
# ---------------------------------------------------------------------------
def repo_root():
    # dev/share-line-proof.py -> repo root is the parent of dev/.
    return Path(__file__).resolve().parents[1]


def playwright_api():
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except Exception as exc:  # noqa: BLE001
        print(MISSING_PLAYWRIGHT_LINE, flush=True)
        print("detail: %s" % exc, flush=True)
        print("probes: 0 ran, 0 passed", flush=True)
        print("RESULT: SKIP (exit 3)", flush=True)
        sys.exit(EXIT_SKIP)


def check_bytes(name, rendered, fixture, budget=None, ascii_only=False):
    """Byte-exactness: rendered.encode == fixture.encode, plus the explicit
    no-trailing-space / no-double-space / ASCII asserts and budget."""
    emit_phase("FIXTURE")
    r = rendered.encode("utf-8")
    f = fixture.encode("utf-8")
    if r != f:
        return record(name, False,
                      "byte mismatch: rendered %r (%d bytes) != fixture %r "
                      "(%d bytes)" % (rendered, len(r), fixture, len(f)))
    if rendered.endswith(" "):
        return record(name, False, "trailing space in rendered line")
    if "  " in rendered:
        return record(name, False, "double space in rendered line")
    if ascii_only and not rendered.isascii():
        return record(name, False, "non-ASCII bytes in 197/198 line")
    if budget is not None and len(rendered) > budget:
        return record(name, False,
                      "budget blown: %d chars > %d" % (len(rendered), budget))
    return record(name, True,
                  "byte-exact %d bytes%s" % (
                      len(r),
                      ", budget %d/%d" % (len(rendered), budget)
                      if budget is not None else ""))


def check_spoiler(name, line, substr, pats):
    emit_phase("SPOILER")
    hits = [t for t in substr if t in line]
    for pat in pats:
        m = re.search(pat, line)
        if m:
            hits.append("regex %s -> %r" % (pat, m.group(0)))
    if hits:
        return record(name, False, "spoiler tokens present: %s" % hits)
    return record(name, True,
                  "%d tokens + %d patterns absent" % (len(substr),
                                                      len(pats)))


def check_budget(name, line, budget):
    if len(line) > budget:
        return record(name, False,
                      "%d chars > budget %d" % (len(line), budget))
    return record(name, True, "%d chars <= budget %d" % (len(line), budget))


# ---------------------------------------------------------------------------
# Page-side snippets.
# ---------------------------------------------------------------------------
JS_CLOCK = """
(function () {
  var fixed = %(ms)d;
  Date.now = function () { return fixed; };
  window.__advanceClock = function (ms) { fixed += ms; return fixed; };
  window.__clockNow = function () { return fixed; };
})()
""" % {"ms": CLOCK_MS}

JS_WRITE_CAPTURE = """
(function () {
  window.__writeArg = null;
  try {
    var cb = navigator.clipboard;
    if (!cb || !cb.writeText) { window.__writeArg = 'NO-API'; return; }
    var orig = cb.writeText.bind(cb);
    cb.writeText = function (t) { window.__writeArg = t; return orig(t); };
  } catch (e) { window.__writeArg = 'HOOK-FAIL'; }
})()
"""

JS_NO_SHARE = """
(function () {
  try { Object.defineProperty(navigator, 'share', { value: undefined,
        configurable: true }); } catch (e) {}
})()
"""

JS_BLOCK_STORAGE = """
(function () {
  Storage.prototype.getItem = function () {
    throw new DOMException('storage blocked by harness', 'SecurityError');
  };
  Storage.prototype.setItem = function () {
    throw new DOMException('storage blocked by harness', 'SecurityError');
  };
})()
"""


def js_seed(pairs):
    body = "; ".join(
        "localStorage.setItem(%s, %s)" % (json.dumps(k), json.dumps(v))
        for k, v in pairs)
    return "(function () { %s })()" % body


# Wordfire seed: streak recorded today with current 0 so recordDailyWin()
# returns the stored zero streak (header reads "Wordfire 2/6", no streak).
WORDFIRE_SEED = [
    ("flambeee-wordfire-streak",
     json.dumps({"current": 0, "best": 0, "lastSolvedDay": PINNED_DAY})),
]

CINDER_SEED_DAY = None  # built at run time (quest target from the day hash)


# ---------------------------------------------------------------------------
# Cinder pure replicas (same maths as website/games/cinder.html, so the
# harness can assert D/S against the quest render inputs).
# ---------------------------------------------------------------------------
QUEST_TYPES = [
    {"id": "slay3", "kind": "slay", "target": 3},
    {"id": "slay5", "kind": "slay", "target": 5},
    {"id": "gold100", "kind": "gold", "target": 100},
    {"id": "gold150", "kind": "gold", "target": 150},
    {"id": "boss1", "kind": "boss", "target": 1},
]
KIND_CYCLE = ["slay", "gold", "boss"]


def kind_index_for_day(day_idx):
    return (day_idx // 3 + day_idx % 3) % 3


def day_index_hash(n):
    n &= 0xFFFFFFFF
    h = 0x811c9DC5
    for i in range(4):
        byte = (n >> (8 * i)) & 0xFF
        h ^= byte
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def determine_quest_for_day(day_idx):
    kind = KIND_CYCLE[kind_index_for_day(day_idx)]
    pool = [t for t in QUEST_TYPES if t["kind"] == kind]
    return pool[day_index_hash(day_idx) % len(pool)]


def compute_quest_streak(day_state, today):
    """Mirror of cinder computeQuestStreak(dayState)."""
    if not day_state:
        return 0
    completed = day_state.get("completedQuests")
    if not isinstance(completed, list):
        return 0
    live = bool(day_state.get("quest", {}).get("completed"))
    done = set()
    if live:
        done.add(today)
    for entry in completed:
        if isinstance(entry, dict) and isinstance(entry.get("dayIndex"), int):
            done.add(entry["dayIndex"])
    cursor = today if live else today - 1
    streak = 0
    while cursor in done:
        streak += 1
        cursor -= 1
    return streak


def cinder_seed_pairs():
    quest = determine_quest_for_day(PINNED_DAY)
    day = {
        "dayIndex": PINNED_DAY,
        "fightsUsed": 0,
        "innHealsUsed": 0,
        "quest": {"progress": quest["target"], "completed": True,
                  "rewarded": True},
        "completedQuests": [{"dayIndex": d}
                            for d in (PINNED_DAY, PINNED_DAY - 1,
                                      PINNED_DAY - 2, PINNED_DAY - 3)],
    }
    char = {"name": "Proof", "level": 1, "xp": 0, "hp": 10, "maxHp": 10,
            "attack": 2, "defense": 1, "gold": 20, "bank": 0, "weapon": 0,
            "armor": 0, "wins": 0, "losses": 0, "deaths": 0}
    return [("flambeee-cinder-day", json.dumps(day)),
            ("flambeee-cinder-save", json.dumps(char))], quest, day


# ---------------------------------------------------------------------------
# Server (preferred-port preflight bind; a stranger-held port refuses with one
# CHECK FAIL and exit 1, never kills anything).
# ---------------------------------------------------------------------------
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
        print("CHECK port-bind: FAIL preferred port %d is held by a "
              "stranger process (%s); refusing before spawn, killing "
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
    except Exception:  # noqa: BLE001
        pass


def wait_http(url, timeout=15.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:  # noqa: BLE001
            time.sleep(0.2)
    return False


# ---------------------------------------------------------------------------
# Browser plumbing.
# ---------------------------------------------------------------------------
def launch(pw, deny=False):
    args = ["--deny-permission-prompts"] if deny else []
    return pw.chromium.launch(headless=True, args=args)


def new_ctx(browser, vp_tag, grant=False):
    w, h = VP_SIZE[vp_tag]
    ctx = browser.new_context(viewport={"width": w, "height": h},
                              has_touch=True,
                              is_mobile=vp_tag in MOBILE_VPS)
    if grant:
        try:
            ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        except Exception:  # noqa: BLE001
            pass
    return ctx


def add_seed(ctx, pairs):
    if pairs:
        ctx.add_init_script(js_seed(pairs))


def clipboard_probe(page):
    """'GRANTED' | 'DENIED' | 'ERROR' - does this browser really deny?"""
    try:
        return page.evaluate(
            "navigator.clipboard.writeText('__kai_probe__')"
            ".then(function () { return 'GRANTED'; },"
            " function () { return 'DENIED'; })")
    except Exception:  # noqa: BLE001
        return "DENIED"


def status_text(page, sel):
    try:
        return (page.eval_on_selector(sel, "e => e.textContent") or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def line_text(page, sel):
    try:
        return (page.eval_on_selector(sel, "e => e.textContent") or "")
    except Exception:  # noqa: BLE001
        return ""


def selection_text(page):
    try:
        return (page.evaluate("window.getSelection().toString()") or "").strip()
    except Exception:  # noqa: BLE001
        return ""


def mouse_click(page, sel):
    el = page.query_selector(sel)
    if el is None or not el.is_visible():
        return False, "no visible %s" % sel
    try:
        el.scroll_into_view_if_needed()
    except Exception:  # noqa: BLE001
        pass
    page.wait_for_timeout(80)
    box = el.bounding_box()
    if not box:
        return False, "no box for %s" % sel
    page.mouse.click(box["x"] + box["width"] / 2,
                     box["y"] + box["height"] / 2)
    return True, "clicked %s" % sel


def touch_tap(page, sel):
    """One real touchscreen.tap. Returns (ok, detail)."""
    el = page.query_selector(sel)
    if el is None or not el.is_visible():
        return False, "no visible %s" % sel
    try:
        el.scroll_into_view_if_needed()
    except Exception:  # noqa: BLE001
        pass
    page.wait_for_timeout(80)
    box = el.bounding_box()
    if not box:
        return False, "no box for %s" % sel
    page.touchscreen.tap(box["x"] + box["width"] / 2,
                         box["y"] + box["height"] / 2)
    return True, "tapped %s" % sel


def overflow_delta(page):
    try:
        r = page.evaluate("({sw: document.documentElement.scrollWidth,"
                          " iw: window.innerWidth})")
        return int(r["sw"]) - int(r["iw"])
    except Exception as exc:  # noqa: BLE001
        return "err:%s" % exc


def granted_window(page, btn_sel, status_sel, tag):
    """Tap Copy twice (mouse probes, not counted taps) and assert the
    2000 ms window: visible at +100 ms, still visible at +1950 ms (never
    cleared before 2000 ms), empty at +2300 ms; the repeat tap restarts it.
    Returns ('ok'|'denied'|'fail', detail)."""
    emit_phase("STATUS")
    ok, detail = mouse_click(page, btn_sel)
    if not ok:
        return "fail", detail
    page.wait_for_timeout(100)
    s1 = status_text(page, status_sel)
    page.wait_for_timeout(1850)          # t = 1950 ms
    s2 = status_text(page, status_sel)
    page.wait_for_timeout(350)           # t = 2300 ms
    s3 = status_text(page, status_sel)
    if s1 == COPY_DENIED or s3 == COPY_DENIED:
        return "denied", "writeText rejected in granted context: %r" % s3
    if s1 != COPY_OK:
        return "fail", "status at +100ms %r, want 'Copied'" % s1
    if s2 != COPY_OK:
        return "fail", "status cleared at +1950ms (window < %d ms): %r" % (
            COPY_STATUS_MS, s2)
    if s3 != "":
        return "fail", "status not empty at +2300ms: %r" % s3
    # Repeat tap restarts the window.
    ok, detail = mouse_click(page, btn_sel)
    if not ok:
        return "fail", "repeat: " + detail
    page.wait_for_timeout(100)
    r1 = status_text(page, status_sel)
    page.wait_for_timeout(1850)          # t2 = 1950 ms
    r2 = status_text(page, status_sel)
    page.wait_for_timeout(350)           # t2 = 2300 ms
    r3 = status_text(page, status_sel)
    if r1 != COPY_OK:
        return "fail", "repeat status at +100ms %r, want 'Copied'" % r1
    if r2 != COPY_OK:
        return "fail", ("repeat window did not restart: empty at +1950ms "
                        "(%d ms after second tap): %r" % (COPY_STATUS_MS, r2))
    if r3 != "":
        return "fail", "repeat not empty at +2300ms: %r" % r3
    return "ok", ("'Copied' at +100ms, held past +1950ms, empty at +2300ms; "
                  "repeat tap restarted the %d ms window" % COPY_STATUS_MS)


def denied_leg(browser, base, path, vp_tag, setup, line_sel, btn_sel,
               status_sel, tag, seed_pairs=None, init_extra=None):
    """Permission-denied normative path in a separate deny browser.
    setup(page) leaves the share surface on screen. Returns nothing; records
    or skips."""
    name = "denied-%s-%s" % (tag, vp_tag)
    with launch_pw() as pw:
        b = launch(pw, deny=True)
        try:
            ctx = new_ctx(b, vp_tag, grant=False)
            add_seed(ctx, seed_pairs or [])
            if init_extra:
                for js in init_extra:
                    ctx.add_init_script(js)
            page = ctx.new_page()
            page.goto(base + path, wait_until="load", timeout=15000)
            page.wait_for_timeout(500)
            ok, detail = setup(page)
            if not ok:
                record(name, False, "denied setup failed: %s" % detail)
                return
            probe = clipboard_probe(page)
            if probe == "GRANTED":
                skip(name, "browser grants clipboard despite "
                           "--deny-permission-prompts; cannot deny headlessly "
                           "(never a pass)")
                return
            line = line_text(page, line_sel)
            if not line.strip():
                record(name, False, "share line empty before copy")
                return
            ok, detail = mouse_click(page, btn_sel)
            if not ok:
                record(name, False, detail)
                return
            page.wait_for_timeout(400)
            st = status_text(page, status_sel)
            if st != COPY_DENIED:
                record(name, False,
                       "status %r, want exactly %r" % (st, COPY_DENIED))
                return
            sel = selection_text(page)
            if sel != line.strip():
                record(name, False,
                       "line not selected (selection %r, line %r)"
                       % (sel, line.strip()))
                return
            page.wait_for_timeout(2200)
            st2 = status_text(page, status_sel)
            if COPY_OK in st2:
                record(name, False,
                       "fake success appeared late: 'Copied' after 2200ms")
                return
            if st2 != COPY_DENIED:
                record(name, False,
                       "denied status changed to %r within 2200ms" % st2)
                return
            record(name, True,
                   "exact denied string, line selected, 'Copied' never "
                   "appeared across 2200ms")
        except Exception as exc:  # noqa: BLE001
            record(name, False, "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass


# Global handle for the sync_playwright factory, set in main().
_PW = None


def launch_pw():
    """Context manager yielding the sync_playwright factory (reused)."""
    return _PW()


def status_leg_or_skip(page, btn_sel, status_sel, name, tag):
    """Granted status window; a refused grant records SKIP with the reason
    named, never a pass."""
    state, detail = granted_window(page, btn_sel, status_sel, tag)
    if state == "ok":
        record(name, True, detail)
        return True
    if state == "denied":
        skip(name, "clipboard grant refused in headless browser (%s); "
                   "line text already compared from the DOM" % detail)
        return False
    record(name, False, detail)
    return False


# ---------------------------------------------------------------------------
# TRACE driving (technique reused from dev/daily-loop-proof.py Story 179).
# ---------------------------------------------------------------------------
ARROW = {(-1, 0): "ArrowUp", (1, 0): "ArrowDown",
         (0, -1): "ArrowLeft", (0, 1): "ArrowRight"}


def trace_state(page):
    return page.evaluate("window.__trace.state()")


def wait_trace_state(page, want, timeout_ms=8000):
    end = time.time() + timeout_ms / 1000.0
    while time.time() < end:
        try:
            if trace_state(page) == want:
                return True
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(100)
    return False


def find_button(page, pattern):
    try:
        btns = page.query_selector_all("button")
    except Exception:  # noqa: BLE001
        return None
    for b in btns:
        try:
            if not b.is_visible():
                continue
            txt = (b.inner_text() or "").strip()
        except Exception:  # noqa: BLE001
            continue
        if re.search(pattern, txt, re.IGNORECASE):
            return b
    return None


def drive_to_run(page, tag):
    if not wait_trace_state(page, "TITLE", 8000):
        return False, "%s: never reached TITLE" % tag
    start = page.query_selector("#startBtn")
    if start is None or not start.is_visible():
        start = find_button(page, r"start|begin|play")
    if start is None:
        return False, "%s: no Start button" % tag
    try:
        start.scroll_into_view_if_needed()
    except Exception:  # noqa: BLE001
        pass
    page.wait_for_timeout(80)
    box = start.bounding_box()
    if box:
        page.mouse.click(box["x"] + box["width"] / 2,
                         box["y"] + box["height"] / 2)
    else:
        start.click()
    if not wait_trace_state(page, "DRAW", 2500):
        # Narrow viewports can put the button under the fold or under the
        # title copy: fall back to Playwright's actionability click.
        try:
            start.click()
        except Exception:  # noqa: BLE001
            pass
    if not wait_trace_state(page, "DRAW", 8000):
        return False, "%s: Start did not reach DRAW" % tag
    for key in (["ArrowRight"] * 10 + ["ArrowDown"] * 6
                + ["ArrowRight"] * 2 + ["ArrowUp"] * 2):
        page.keyboard.press(key)
        page.wait_for_timeout(15)
    try:
        page.evaluate("document.activeElement && "
                      "document.activeElement.blur()")
    except Exception:  # noqa: BLE001
        pass
    page.keyboard.press("Enter")
    if not wait_trace_state(page, "RUN", 8000):
        try:
            if trace_state(page) == "DRAW":
                for key in (["ArrowLeft"] * 6 + ["ArrowDown"] * 4
                            + ["ArrowRight"] * 6):
                    page.keyboard.press(key)
                    page.wait_for_timeout(15)
                page.keyboard.press("Enter")
        except Exception:  # noqa: BLE001
            pass
        if not wait_trace_state(page, "RUN", 8000):
            return False, "%s: forge never reached RUN" % tag
    return True, "%s: DRAW painted, forged to RUN" % tag


def bfs_path(walls, start, goal):
    from collections import deque
    wallset = set(walls)
    if start == goal:
        return []
    prev = {start: None}
    q = deque([start])
    while q:
        cur = q.popleft()
        for d in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nb = (cur[0] + d[0], cur[1] + d[1])
            if not (0 <= nb[0] <= 8 and 0 <= nb[1] <= 8):
                continue
            if "%d,%d" % nb in wallset or nb in prev:
                continue
            prev[nb] = (cur, d)
            if nb == goal:
                path = []
                node = nb
                while prev[node] is not None:
                    node, step = prev[node]
                    path.append(step)
                return list(reversed(path))
            q.append(nb)
    return None


def drive_win(page, tag):
    triple = page.evaluate("window.__trace.triple()")
    goal = (triple["exit"]["r"], triple["exit"]["c"])
    walls = page.evaluate("window.__trace.walls()")
    pos = page.evaluate("window.__trace.pos()")
    path = bfs_path(walls, (pos["r"], pos["c"]), goal)
    if path is None:
        return False, "%s: no BFS path to exit" % tag
    for d in path:
        page.keyboard.press(ARROW[d])
        page.wait_for_timeout(20)
    if not wait_trace_state(page, "WIN", 10000):
        try:
            st = trace_state(page)
        except Exception:  # noqa: BLE001
            st = "?"
        return False, "%s: walk ended state=%s, want WIN" % (tag, st)
    return True, "%s: walked %d steps to WIN" % (tag, len(path))


def drive_lose(page, tag, moves_assert=80):
    triple = page.evaluate("window.__trace.triple()")
    walls = set(page.evaluate("window.__trace.walls()"))
    pos = page.evaluate("window.__trace.pos()")
    start = (pos["r"], pos["c"])
    goal = (triple["exit"]["r"], triple["exit"]["c"])
    nbr = None
    step = None
    for d in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        nb = (start[0] + d[0], start[1] + d[1])
        if (nb == goal or "%d,%d" % nb in walls
                or not (0 <= nb[0] <= 8 and 0 <= nb[1] <= 8)):
            continue
        nbr = nb
        step = d
        break
    if nbr is None:
        return False, "%s: no floor neighbor to oscillate on" % tag
    back = (-step[0], -step[1])
    for i in range(moves_assert):
        page.keyboard.press(ARROW[step if i % 2 == 0 else back])
        page.wait_for_timeout(12)
    if not wait_trace_state(page, "LOSE", 10000):
        try:
            st = trace_state(page)
        except Exception:  # noqa: BLE001
            st = "?"
        return False, "%s: %d moves ended state=%s, want LOSE" % (
            tag, moves_assert, st)
    return True, "%s: %d moves to LOSE" % (tag, moves_assert)


def trace_displayed(page):
    """D from the displayed #dayLabel, M from the displayed move counter
    accessor, P from the displayed #cover value."""
    d = page.inner_text("#dayLabel").strip()
    m = int(page.evaluate("window.__trace.moves()"))
    cover = page.inner_text("#cover").strip()
    pm = re.search(r"(\d+)", cover)
    p = int(pm.group(1)) if pm else -1
    return d, m, p


def trace_line(page):
    return line_text(page, "#shareLine")


# ---------------------------------------------------------------------------
# Afterglow driving.
# ---------------------------------------------------------------------------
def ag_state(page):
    return page.evaluate("window.__afterglow()")


def ag_path(page):
    """Shortest safe path (walls and hazards avoided) from the current
    position to the exit, as a list of direction names."""
    return page.evaluate(
        "(function () {"
        " var s = window.__afterglow();"
        " if (!s.pos) return null;"
        " var lv = generateLevel(s.seed, s.levelIndex);"
        " function walk(x, y) {"
        "  if (y < 0 || y >= lv.size || x < 0 || x >= lv.size) return true;"
        "  var c = lv.grid[y][x];"
        "  return c === '#' || c === '^';"
        " }"
        " var start = { x: s.pos.x, y: s.pos.y }, goal = lv.exit;"
        " var key = function (p) { return p.x + ',' + p.y; };"
        " var prev = {}; prev[key(start)] = null;"
        " var q = [start], head = 0;"
        " var dirs = [ ['up', 0, -1], ['down', 0, 1],"
        "              ['left', -1, 0], ['right', 1, 0] ];"
        " while (head < q.length) {"
        "  var cur = q[head++];"
        "  if (cur.x === goal.x && cur.y === goal.y) {"
        "   var path = [], node = cur;"
        "   while (prev[key(node)]) { path.push(prev[key(node)][0]);"
        "     node = prev[key(node)][1]; }"
        "   return path.reverse();"
        "  }"
        "  for (var i = 0; i < dirs.length; i++) {"
        "   var nx = cur.x + dirs[i][1], ny = cur.y + dirs[i][2];"
        "   var np = { x: nx, y: ny };"
        "   if (walk(nx, ny)) continue;"
        "   if (key(np) in prev) continue;"
        "   prev[key(np)] = [dirs[i][0], cur];"
        "   q.push(np);"
        "  }"
        " }"
        " return null;"
        "})()")


AG_KEYS = {"up": "ArrowUp", "down": "ArrowDown",
           "left": "ArrowLeft", "right": "ArrowRight"}


def ag_cleared(page):
    """Levels cleared, read from the displayed #hud-cleared (the debug hook
    does not expose state.cleared; the HUD is the displayed value the
    contract's parity leg compares against anyway)."""
    try:
        return int(page.inner_text("#hud-cleared").strip())
    except Exception:  # noqa: BLE001
        return -1


def ag_seed_delta(page):
    """Free play seeds from 'afterglow-' + Date.now(). A hazard sitting on
    the only route makes a level unwinnable (crossing it always fails and the
    restart regenerates the same grid), so pick the first clock tick whose
    seed gives hazard-free routes through levels 0 and 1. Seed selection
    only: the line template and C=2 fixture are untouched."""
    return page.evaluate(
        "(function (base) {"
        " function safe(seed, idx) {"
        "  var lv = generateLevel(seed, idx);"
        "  function blocked(x, y) {"
        "   if (y < 0 || y >= lv.size || x < 0 || x >= lv.size) return true;"
        "   var c = lv.grid[y][x];"
        "   return c === '#' || c === '^';"
        "  }"
        "  var prev = {}, q = [lv.start], head = 0;"
        "  prev[lv.start.x + ',' + lv.start.y] = true;"
        "  while (head < q.length) {"
        "   var cur = q[head++];"
        "   if (cur.x === lv.exit.x && cur.y === lv.exit.y) return true;"
        "   var dirs = [[0,-1],[0,1],[-1,0],[1,0]];"
        "   for (var i = 0; i < 4; i++) {"
        "    var nx = cur.x + dirs[i][0], ny = cur.y + dirs[i][1];"
        "    if (blocked(nx, ny)) continue;"
        "    var k = nx + ',' + ny;"
        "    if (k in prev) continue;"
        "    prev[k] = true; q.push({ x: nx, y: ny });"
        "   }"
        "  }"
        "  return false;"
        " }"
        " for (var d = 0; d < 5000; d++) {"
        "  var seed = 'afterglow-' + (base + d);"
        "  if (safe(seed, 0) && safe(seed, 1)) return d;"
        " }"
        " return -1;"
        "})", CLOCK_MS)


def ag_clear_until(page, target_cleared, timeout_s=60):
    """Drive real arrow-key input through dark windows until the HUD shows
    `target_cleared` levels cleared. Time-bounded: non-dark phases (reveal +
    lit windows) must not burn the loop. Returns (ok, detail)."""
    end = time.time() + timeout_s
    while time.time() < end:
        cleared = ag_cleared(page)
        if cleared >= target_cleared:
            return True, "cleared=%d" % cleared
        st = ag_state(page)
        if st["phase"] == "dark":
            path = ag_path(page)
            if path:
                for d in path:
                    page.keyboard.press(AG_KEYS[d])
                    page.wait_for_timeout(15)
            else:
                page.wait_for_timeout(120)
        else:
            page.wait_for_timeout(120)
    cleared = ag_cleared(page)
    return (cleared >= target_cleared,
            "gave up at cleared=%d (want %d) after %.0fs"
            % (cleared, target_cleared, timeout_s))


def ag_wait_hud(page, value, timeout_ms=6000):
    end = time.time() + timeout_ms / 1000.0
    while time.time() < end:
        try:
            if page.inner_text("#hud-cleared").strip() == str(value):
                return True
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(80)
    return False


def ag_block_visible(page):
    try:
        el = page.query_selector("#runShareBlock")
        return el is not None and el.is_visible()
    except Exception:  # noqa: BLE001
        return False


def ag_line(page):
    return line_text(page, "#agShareLine")


def ag_snapshot(page):
    """Copy-relevant run state (phase is a clock, excluded by design; the
    timers/phases leg proves the clock still runs)."""
    try:
        st = ag_state(page)
    except Exception:  # noqa: BLE001
        st = {}
    keep = {k: st.get(k) for k in ("running", "mode", "dayIndex", "seed",
                                   "levelIndex", "movesLeft", "pos")}
    keep["cleared"] = ag_cleared(page)
    try:
        keep["hud"] = [page.inner_text("#hud-level").strip(),
                       page.inner_text("#hud-moves").strip(),
                       page.inner_text("#hud-cleared").strip()]
    except Exception:  # noqa: BLE001
        keep["hud"] = None
    try:
        keep["stats"] = page.inner_text("#stats-block").strip()
    except Exception:  # noqa: BLE001
        keep["stats"] = None
    return keep


# ---------------------------------------------------------------------------
# Wordfire driving.
# ---------------------------------------------------------------------------
def wordfire_word_lists(base):
    """Parse the served word list; returns (answers, guesses)."""
    with urllib.request.urlopen(base + "/games/wordfire-words.js",
                                timeout=10) as resp:
        text = resp.read().decode("utf-8", "replace")
    am = re.search(r"const WORDFIRE_ANSWERS = \[(.*?)\];", text, re.S)
    gm = re.search(r"const WORDFIRE_GUESSES = \[(.*?)\];", text, re.S)
    if not am or not gm:
        return None, None
    answers = re.findall(r"'([a-z]+)'", am.group(1))
    guesses = re.findall(r"'([a-z]+)'", gm.group(1))
    return answers, guesses


def wf_evaluate(guess, answer):
    """Mirror of wordfire evaluate() (standard Wordle duplicate rules)."""
    colors = ["gray"] * 5
    remaining = {}
    for ch in answer:
        remaining[ch] = remaining.get(ch, 0) + 1
    for i in range(5):
        if guess[i] == answer[i]:
            colors[i] = "green"
            remaining[guess[i]] -= 1
    for i in range(5):
        if colors[i] == "green":
            continue
        ch = guess[i]
        if remaining.get(ch, 0) > 0:
            colors[i] = "yellow"
            remaining[ch] -= 1
    return colors


def wordfire_daily_plan(base):
    """(answer, guess0) for the pinned day, recomputed from the served
    lists so the fixture is verified against live data, not a hardcode."""
    answers, guesses = wordfire_word_lists(base)
    if not answers or not guesses:
        return None, None
    answer = answers[PINNED_DAY % len(answers)]
    cands = sorted(g for g in guesses
                   if g != answer and g in guesses
                   and wf_evaluate(g, answer) == WF_GUESS0_PATTERN)
    return answer, (cands[0] if cands else None)


def wordfire_share_text(page):
    """The text the page built for the share action: prefer the visible
    manual-fallback node, else the writeText capture."""
    try:
        el = page.query_selector("#shareCopy")
        if el is not None and el.is_visible():
            t = el.inner_text()
            if t.strip():
                return t
    except Exception:  # noqa: BLE001
        pass
    try:
        arg = page.evaluate("window.__writeArg")
    except Exception:  # noqa: BLE001
        arg = None
    if isinstance(arg, str) and arg not in ("NO-API", "HOOK-FAIL"):
        return arg
    return None


def wordfire_play(page, guess0, answer, tag):
    """Two real keystroke guesses: guess0 (pattern ybbgb) then the answer.
    Leaves the daily-win overlay on screen."""
    for word in (guess0, answer):
        page.keyboard.type(word)
        page.wait_for_timeout(60)
        page.keyboard.press("Enter")
        page.wait_for_timeout(750)   # reveal animation
    try:
        el = page.query_selector("#overlay")
        if el is None or not el.is_visible():
            return False, "%s: overlay not visible after 2 guesses" % tag
    except Exception as exc:  # noqa: BLE001
        return False, "%s: overlay check %s" % (tag, exc)
    return True, "%s: daily won in 2 guesses" % tag


def wordfire_snapshot(page):
    out = {}
    for sel in ("#overlayTitle", "#overlayAnswer", "#overlayText",
                "#streakBar", "#message"):
        try:
            out[sel] = page.inner_text(sel).strip()
        except Exception:  # noqa: BLE001
            out[sel] = None
    try:
        out["board"] = page.inner_text("#board")
    except Exception:  # noqa: BLE001
        out["board"] = None
    try:
        out["ls"] = page.evaluate(
            "Object.keys(localStorage).sort().map(function (k) {"
            " return k + '=' + localStorage.getItem(k); }).join('|')")
    except Exception:  # noqa: BLE001
        out["ls"] = None
    return out


# ---------------------------------------------------------------------------
# Legs.
# ---------------------------------------------------------------------------
def leg_wordfire(browser, base, vp_tag, mode):
    """Fixture (standard + colorblind), answer-absent, spoiler, tap."""
    answer, guess0 = wordfire_daily_plan(base)
    if answer is None or guess0 is None:
        record("wordfire-setup-%s" % vp_tag, False,
               "could not derive pinned-day answer/first guess from the "
               "served word list")
        return
    tag = "wordfire-%s" % vp_tag
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, vp_tag, grant=True)
            add_seed(ctx, WORDFIRE_SEED)
            ctx.add_init_script(JS_CLOCK)
            ctx.add_init_script(JS_WRITE_CAPTURE)
            ctx.add_init_script(JS_NO_SHARE)
            page = ctx.new_page()
            page.goto(base + "/games/wordfire.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(500)
            ok, detail = wordfire_play(page, guess0, answer, tag)
            if not ok:
                record("fixture-wordfire-std-%s" % vp_tag, False, detail)
                return
            ok, d = mouse_click(page, "#overlayShareBtn")
            if not ok:
                record("fixture-wordfire-std-%s" % vp_tag, False, d)
                return
            page.wait_for_timeout(300)
            text = wordfire_share_text(page)
            if text is None:
                record("fixture-wordfire-std-%s" % vp_tag, False,
                       "share text unavailable (no DOM fallback, no "
                       "writeText capture)")
                return
            emit_phase("FIXTURE")
            check_bytes("fixture-wordfire-std-%s" % vp_tag, text,
                        WF_STD_FIXTURE)
            rows = text.split("\n")
            if not (len(rows) == 7 and rows[0] == "Wordfire 2/6"
                    and all(len(r) == 5 for r in rows[1:])):
                record("structure-wordfire-std-%s" % vp_tag, False,
                       "want header + 6 rows of 5 glyphs, got %r"
                       % (rows,))
            else:
                record("structure-wordfire-std-%s" % vp_tag, True,
                       "header exact, six rows of five")
            # Answer absent against the LIVE answer, not a list. The page
            # upper-cases the display (CSS text-transform), so compare folded.
            live_answer = page.inner_text("#overlayAnswer").strip().lower()
            if live_answer != answer:
                record("answer-absent-wordfire-%s" % vp_tag, False,
                       "live answer %r != planned %r" % (live_answer,
                                                         answer))
            elif live_answer and live_answer in text:
                record("answer-absent-wordfire-%s" % vp_tag, False,
                       "live answer %r appears in the share text"
                       % live_answer)
            else:
                record("answer-absent-wordfire-%s" % vp_tag, True,
                       "live answer %r absent from share text" % live_answer)
            # Colorblind variant: toggle then share again (glyph choice is
            # read at click time). The win overlay covers the checkbox, so
            # the toggle is flipped with a programmatic click (a fixture
            # control, never the Copy button: tap purity stays on Copy).
            try:
                page.evaluate(
                    "document.getElementById('colorblindToggle').click()")
                page.wait_for_timeout(150)
                cb_on = page.evaluate(
                    "document.body.classList.contains('colorblind')")
                if not cb_on:
                    raise RuntimeError("body colorblind class not set")
            except Exception as exc:  # noqa: BLE001
                record("fixture-wordfire-cb-%s" % vp_tag, False,
                       "colorblind toggle failed: %s" % exc)
                return
            ok, d = mouse_click(page, "#overlayShareBtn")
            if not ok:
                record("fixture-wordfire-cb-%s" % vp_tag, False, d)
                return
            page.wait_for_timeout(300)
            cb_text = wordfire_share_text(page)
            if cb_text is None:
                record("fixture-wordfire-cb-%s" % vp_tag, False,
                       "colorblind share text unavailable")
                return
            check_bytes("fixture-wordfire-cb-%s" % vp_tag, cb_text,
                        WF_CB_FIXTURE)
            check_spoiler("spoiler-wordfire-%s" % vp_tag, text,
                          WF_SPOILER_SUBSTR, [])
            if live_answer and live_answer in cb_text:
                record("answer-absent-wordfire-cb-%s" % vp_tag, False,
                       "live answer %r appears in the colorblind text"
                       % live_answer)
            else:
                record("answer-absent-wordfire-cb-%s" % vp_tag, True,
                       "live answer absent from colorblind text")
            if mode == "red":
                return
            # TAP: one real touch tap, state unchanged except share output.
            before = wordfire_snapshot(page)
            ok, d = touch_tap(page, "#overlayShareBtn")
            taps = 1 if ok else 0
            page.wait_for_timeout(300)
            after = wordfire_snapshot(page)
            emit_phase("TAP")
            if not ok:
                record("tap-wordfire-%s" % vp_tag, False, d)
            elif before != after:
                diff = [k for k in before if before.get(k) != after.get(k)]
                record("tap-wordfire-%s" % vp_tag, False,
                       "state changed on tap: %s" % diff)
            else:
                record("tap-wordfire-%s" % vp_tag, True,
                       "1 touch tap, board/overlay/storage identical "
                       "(budget %d)" % TAP_BUDGET["wordfire"])
            if taps > TAP_BUDGET["wordfire"]:
                record("tap-budget-wordfire-%s" % vp_tag, False,
                       "%d taps > budget %d" % (taps,
                                                TAP_BUDGET["wordfire"]))
            else:
                record("tap-budget-wordfire-%s" % vp_tag, True,
                       "%d tap <= budget %d" % (taps,
                                                TAP_BUDGET["wordfire"]))
        except Exception as exc:  # noqa: BLE001
            record("wordfire-%s" % vp_tag, False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass


def leg_wordfire_overflow(browser, base):
    answer, guess0 = wordfire_daily_plan(base)
    if answer is None or guess0 is None:
        record("overflow-wordfire-320x568", False,
               "pinned-day word plan unavailable")
        return
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, "320x568", grant=True)
            add_seed(ctx, WORDFIRE_SEED)
            ctx.add_init_script(JS_CLOCK)
            ctx.add_init_script(JS_NO_SHARE)
            page = ctx.new_page()
            page.goto(base + "/games/wordfire.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(400)
            ok, detail = wordfire_play(page, guess0, answer, "overflow")
            if not ok:
                record("overflow-wordfire-320x568", False, detail)
                return
            delta = overflow_delta(page)
            if delta == 0:
                record("overflow-wordfire-320x568", True,
                       "zero horizontal overflow with share overlay open")
            else:
                record("overflow-wordfire-320x568", False,
                       "scrollWidth-innerWidth=%s" % delta)
        except Exception as exc:  # noqa: BLE001
            record("overflow-wordfire-320x568", False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass


def trace_setup_win(page, tag):
    ok, detail = drive_to_run(page, tag)
    if not ok:
        return False, detail
    ok, detail = drive_win(page, tag)
    if not ok:
        return False, detail
    return True, detail


def trace_setup_lose(page, tag):
    ok, detail = drive_to_run(page, tag)
    if not ok:
        return False, detail
    return drive_lose(page, tag)


def leg_trace(browser, base, vp_tag, mode):
    tag = "trace-%s" % vp_tag
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, vp_tag, grant=True)
            ctx.add_init_script(JS_CLOCK)
            ctx.add_init_script(JS_WRITE_CAPTURE)
            page = ctx.new_page()
            page.goto(base + "/games/trace.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(500)
            ok, detail = trace_setup_win(page, tag)
            if not ok:
                record("fixture-trace-win-%s" % vp_tag, False, detail)
                return
            d, m, p = trace_displayed(page)
            line = trace_line(page)
            want = (TRACE_WIN_TEMPLATE.replace("{D}", d)
                    .replace("{M}", str(m)).replace("{P}", str(p)))
            emit_phase("DISPLAY-PARITY")
            if d != str(PINNED_DAY):
                record("parity-trace-win-%s" % vp_tag, False,
                       "displayed day %r != pinned %d" % (d, PINNED_DAY))
            else:
                record("parity-trace-win-%s" % vp_tag, True,
                       "D=%s==pinned, M=%d and P=%d equal the displayed "
                       "move/cover values" % (d, m, p))
            check_bytes("fixture-trace-win-%s" % vp_tag, line, want)
            check_budget("budget-trace-win-%s" % vp_tag, line, TRACE_BUDGET)
            check_spoiler("spoiler-trace-%s" % vp_tag, line,
                          TRACE_SPOILER_SUBSTR, TRACE_SPOILER_PAT)
            if mode == "red":
                # Red leg: text only for TRACE.
                pass
            else:
                state, sdetail = granted_window(page, "#shareBtn",
                                                "#shareStatus", tag)
                name = "status-trace-win-%s" % vp_tag
                if state == "ok":
                    record(name, True, sdetail)
                elif state == "denied":
                    skip(name, "clipboard grant refused in headless "
                               "browser (%s); line text compared from the "
                               "DOM" % sdetail)
                else:
                    record(name, False, sdetail)
                # Copied argument must equal the rendered line.
                try:
                    arg = page.evaluate("window.__writeArg")
                except Exception:  # noqa: BLE001
                    arg = None
                if isinstance(arg, str):
                    record("copied-trace-win-%s" % vp_tag, arg == line,
                           "writeText arg %r == line %r" % (arg, line))
                # TAP leg.
                before = trace_state(page)
                ok, d2 = touch_tap(page, "#shareBtn")
                page.wait_for_timeout(250)
                after = trace_state(page)
                emit_phase("TAP")
                if not ok:
                    record("tap-trace-%s" % vp_tag, False, d2)
                elif before != after:
                    record("tap-trace-%s" % vp_tag, False,
                           "state %r -> %r on tap" % (before, after))
                else:
                    record("tap-trace-%s" % vp_tag, True,
                           "1 touch tap, run state identical (budget %d)"
                           % TAP_BUDGET["trace"])
                # LOSE line, fresh page.
                page.goto(base + "/games/trace.html", wait_until="load",
                          timeout=15000)
                page.wait_for_timeout(500)
                ok, detail = trace_setup_lose(page, tag)
                if not ok:
                    record("fixture-trace-lose-%s" % vp_tag, False, detail)
                else:
                    d2, m2, p2 = trace_displayed(page)
                    line2 = trace_line(page)
                    want2 = (TRACE_LOSE_TEMPLATE.replace("{D}", d2)
                             .replace("{P}", str(p2)))
                    if m2 != 80:
                        record("fixture-trace-lose-%s" % vp_tag, False,
                               "displayed moves %d, want 80" % m2)
                    else:
                        check_bytes("fixture-trace-lose-%s" % vp_tag,
                                    line2, want2)
                    if d2 != str(PINNED_DAY):
                        record("parity-trace-lose-%s" % vp_tag, False,
                               "displayed day %r != pinned %d"
                               % (d2, PINNED_DAY))
                    else:
                        record("parity-trace-lose-%s" % vp_tag, True,
                               "D=%s pinned, M=80, P=%d displayed"
                               % (d2, p2))
                    check_spoiler("spoiler-trace-lose-%s" % vp_tag, line2,
                                  TRACE_SPOILER_SUBSTR, TRACE_SPOILER_PAT)
        except Exception as exc:  # noqa: BLE001
            record("trace-%s" % vp_tag, False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass
    if mode == "red":
        return
    # Denied path: separate deny browser.
    denied_leg(None, base, "/games/trace.html", vp_tag,
               lambda pg: trace_setup_win(pg, "denied-trace"),
               "#shareLine", "#shareBtn", "#shareStatus", "trace",
               init_extra=[JS_CLOCK])


def leg_trace_midnight(browser, base, vp_tag):
    """Force a UTC day rollover mid-run: the line keeps the boot day."""
    tag = "trace-midnight-%s" % vp_tag
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, vp_tag, grant=True)
            ctx.add_init_script(JS_CLOCK)
            page = ctx.new_page()
            page.goto(base + "/games/trace.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(500)
            boot_day = page.inner_text("#dayLabel").strip()
            ok, detail = drive_to_run(page, tag)
            if not ok:
                record("midnight-trace-%s" % vp_tag, False, detail)
                return
            # Rollover: the fake clock crosses the next UTC midnight while
            # the run is in progress.
            page.evaluate("window.__advanceClock(86400000)")
            after = page.evaluate("Math.floor(Date.now() / 86400000)")
            ok, detail = drive_win(page, tag)
            if not ok:
                record("midnight-trace-%s" % vp_tag, False, detail)
                return
            d, m, p = trace_displayed(page)
            line = trace_line(page)
            want = (TRACE_WIN_TEMPLATE.replace("{D}", d)
                    .replace("{M}", str(m)).replace("{P}", str(p)))
            problems = []
            if int(after) != int(boot_day) + 1:
                problems.append("clock rollover did not happen (%s -> %s)"
                                % (boot_day, after))
            if d != boot_day or d != str(PINNED_DAY):
                problems.append("displayed day %r != boot day %r"
                                % (d, boot_day))
            if line != want:
                problems.append("line %r != template with displayed values"
                                % line)
            if "Day %s" % boot_day not in line:
                problems.append("line does not name the boot day %s"
                                % boot_day)
            if problems:
                record("midnight-trace-%s" % vp_tag, False,
                       "; ".join(problems))
            else:
                record("midnight-trace-%s" % vp_tag, True,
                       "rollover %s->%s mid-run; line and #dayLabel keep "
                       "boot day %s" % (boot_day, after, boot_day))
        except Exception as exc:  # noqa: BLE001
            record("midnight-trace-%s" % vp_tag, False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass


def leg_trace_overflow(browser, base):
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, "320x568", grant=True)
            ctx.add_init_script(JS_CLOCK)
            page = ctx.new_page()
            page.goto(base + "/games/trace.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(400)
            ok, detail = trace_setup_win(page, "overflow")
            if not ok:
                record("overflow-trace-320x568", False, detail)
                return
            delta = overflow_delta(page)
            if delta == 0:
                record("overflow-trace-320x568", True,
                       "zero horizontal overflow with end block visible")
            else:
                record("overflow-trace-320x568", False,
                       "scrollWidth-innerWidth=%s" % delta)
        except Exception as exc:  # noqa: BLE001
            record("overflow-trace-320x568", False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass


def cinder_setup(page, seed_pairs):
    """Seeded save + completed-and-rewarded day, then open the quest panel
    with a real click on town row 8."""
    page.goto(base_url() + "/games/cinder.html", wait_until="load",
              timeout=15000)
    page.wait_for_timeout(600)
    try:
        text = page.inner_text("#display")
    except Exception as exc:  # noqa: BLE001
        return False, "no #display: %s" % exc
    if "TOWN SQUARE" not in text:
        if "CHARACTER CREATION" in text:
            return False, "character creation shown (seed not applied)"
        return False, "town menu not shown: %r" % text[:120]
    ok, d = mouse_click(page, '.menu-row[data-action="8"]')
    if not ok:
        return False, d
    page.wait_for_timeout(300)
    try:
        panel = page.inner_text("#display")
    except Exception as exc:  # noqa: BLE001
        return False, "quest panel unreadable: %s" % exc
    if "TODAY'S QUEST" not in panel:
        return False, "quest panel not open: %r" % panel[:120]
    if "COMPLETE - reward collected" not in panel:
        return False, "panel not in completed-and-rewarded state: %r" % (
            panel[:160],)
    return True, "quest panel open (completed and rewarded)"


_BASE = {"url": None}


def base_url():
    return _BASE["url"]


def cinder_snapshot(page):
    """Progress, rewards, streak, log and both saves, with the share status
    line blanked (the status is the one allowed difference)."""
    try:
        display = page.evaluate(
            "(function () {"
            " var c = document.getElementById('display').cloneNode(true);"
            " var s = c.querySelector('#cinderShareStatus');"
            " if (s) s.textContent = '';"
            " var l = document.getElementById('log');"
            " return { display: c.innerText,"
            "          log: l ? l.innerText : '',"
            "          status: document.getElementById('statusLine')"
            "                    .innerText };"
            "})()")
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}
    try:
        display["save"] = page.evaluate(
            "localStorage.getItem('flambeee-cinder-save')")
        display["day"] = page.evaluate(
            "localStorage.getItem('flambeee-cinder-day')")
    except Exception:  # noqa: BLE001
        pass
    return display


def leg_cinder(browser, base, vp_tag, mode):
    tag = "cinder-%s" % vp_tag
    seed_pairs, quest, day_record = cinder_seed_pairs()
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, vp_tag, grant=True)
            add_seed(ctx, seed_pairs)
            ctx.add_init_script(JS_CLOCK)
            ctx.add_init_script(JS_WRITE_CAPTURE)
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "/games/cinder.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(600)
            try:
                text = page.inner_text("#display")
            except Exception as exc:  # noqa: BLE001
                record("cinder-panel-%s" % vp_tag, False,
                       "no #display: %s" % exc)
                return
            if mode == "red":
                # Red probe: completed panel must exist WITHOUT any share
                # surface (Story 197 not landed at the anchor).
                if "TOWN SQUARE" not in text:
                    record("red-cinder-%s" % vp_tag, False,
                           "town menu not shown at anchor: %r" % text[:100])
                    return
                ok, d = mouse_click(page, '.menu-row[data-action="8"]')
                page.wait_for_timeout(300)
                if not ok:
                    record("red-cinder-%s" % vp_tag, False, d)
                    return
                panel = page.inner_text("#display")
                if "TODAY'S QUEST" not in panel or \
                        "COMPLETE - reward collected" not in panel:
                    record("red-cinder-%s" % vp_tag, False,
                           "completed panel did not render at anchor: %r"
                           % panel[:140])
                    return
                present = [s for s in ("#cinderShareLine", "#cinderShareBtn",
                                       "#cinderShareStatus")
                           if page.query_selector(s) is not None]
                if present:
                    record("red-cinder-%s" % vp_tag, False,
                           "share surface already present at anchor: %s"
                           % present)
                else:
                    record("red-cinder-%s" % vp_tag, True,
                           "completed-and-rewarded panel renders with no "
                           "share surface (share-absent)")
                return
            ok, detail = cinder_setup(page, seed_pairs)
            if not ok:
                record("cinder-panel-%s" % vp_tag, False, detail)
                return
            line_sel = "#cinderShareLine"
            line = line_text(page, line_sel)
            emit_phase("FIXTURE")
            check_bytes("fixture-cinder-%s" % vp_tag, line,
                        CINDER_FIXTURE, budget=CINDER_BUDGET,
                        ascii_only=True)
            # Display parity: D/S equal the quest render inputs.
            emit_phase("DISPLAY-PARITY")
            try:
                stored = json.loads(
                    page.evaluate(
                        "localStorage.getItem('flambeee-cinder-day')"))
            except Exception as exc:  # noqa: BLE001
                stored = None
                record("parity-cinder-%s" % vp_tag, False,
                       "day record unreadable: %s" % exc)
            if stored is not None:
                s_calc = compute_quest_streak(stored, PINNED_DAY)
                m_d = re.search(r"CINDER Day (\d+):", line)
                m_s = re.search(r"streak (\d+)\.", line)
                problems = []
                if not m_d or not m_s:
                    problems.append("line has no Day/streak fields: %r"
                                    % line)
                else:
                    if int(m_d.group(1)) != stored.get("dayIndex"):
                        problems.append("line D=%s != render input "
                                        "dayIndex=%s"
                                        % (m_d.group(1),
                                           stored.get("dayIndex")))
                    if int(m_d.group(1)) != PINNED_DAY:
                        problems.append("line D=%s != pinned %d"
                                        % (m_d.group(1), PINNED_DAY))
                    if int(m_s.group(1)) != s_calc:
                        problems.append("line S=%s != computeQuestStreak"
                                        "=%d" % (m_s.group(1), s_calc))
                panel = page.inner_text("#display")
                pm = re.search(r"Progress:\s+(\d+) / (\d+)", panel)
                if not pm:
                    problems.append("panel has no Progress line")
                else:
                    if int(pm.group(1)) != quest["target"] or \
                            int(pm.group(2)) != quest["target"]:
                        problems.append(
                            "Progress %s/%s != quest target %d"
                            % (pm.group(1), pm.group(2), quest["target"]))
                if problems:
                    record("parity-cinder-%s" % vp_tag, False,
                           "; ".join(problems))
                else:
                    record("parity-cinder-%s" % vp_tag, True,
                           "D=%d==dayState.dayIndex==pinned, "
                           "S=%d==computeQuestStreak, Progress %d/%d"
                           % (PINNED_DAY, s_calc, quest["target"],
                              quest["target"]))
            check_spoiler("spoiler-cinder-%s" % vp_tag, line,
                          CINDER_SPOILER_SUBSTR, CINDER_SPOILER_PAT)
            # Snapshot for repeated-tap purity (side effects).
            before = cinder_snapshot(page)
            state, sdetail = granted_window(page, "#cinderShareBtn",
                                            "#cinderShareStatus", tag)
            name = "status-cinder-%s" % vp_tag
            if state == "ok":
                record(name, True, sdetail)
            elif state == "denied":
                skip(name, "clipboard grant refused in headless browser "
                           "(%s); line text compared from the DOM"
                     % sdetail)
            else:
                record(name, False, sdetail)
            after = cinder_snapshot(page)
            if before != after:
                diff = [k for k in before if before.get(k) != after.get(k)]
                record("repeated-tap-cinder-%s" % vp_tag, False,
                       "progress/rewards/streak/log changed: %s" % diff)
            else:
                record("repeated-tap-cinder-%s" % vp_tag, True,
                       "progress, rewards, streak, log and both saves "
                       "identical across two taps")
            # TAP leg: one real touch tap, state unchanged.
            before = cinder_snapshot(page)
            ok, d2 = touch_tap(page, "#cinderShareBtn")
            page.wait_for_timeout(250)
            after = cinder_snapshot(page)
            emit_phase("TAP")
            if not ok:
                record("tap-cinder-%s" % vp_tag, False, d2)
            elif before != after:
                diff = [k for k in before if before.get(k) != after.get(k)]
                record("tap-cinder-%s" % vp_tag, False,
                       "state changed on tap: %s" % diff)
            else:
                record("tap-cinder-%s" % vp_tag, True,
                       "1 touch tap, panel/saves identical (budget %d)"
                       % TAP_BUDGET["cinder"])
            if errors:
                record("cinder-errors-%s" % vp_tag, False,
                       "page errors: %s" % errors[:3])
            else:
                record("cinder-errors-%s" % vp_tag, True,
                       "no page errors in granted session")
        except Exception as exc:  # noqa: BLE001
            record("cinder-%s" % vp_tag, False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass
    if mode == "red":
        return
    # Denied path (separate deny browser, same seed).
    denied_leg(None, base, "/games/cinder.html", vp_tag,
               lambda pg: cinder_setup(pg, seed_pairs),
               "#cinderShareLine", "#cinderShareBtn", "#cinderShareStatus",
               "cinder", seed_pairs=seed_pairs, init_extra=[JS_CLOCK])
    # Blocked-storage leg: block reads and writes AFTER the seeded load, so
    # the panel renders from in-memory state and the copy path must not touch
    # storage at all.
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, vp_tag, grant=True)
            add_seed(ctx, seed_pairs)
            ctx.add_init_script(JS_CLOCK)
            ctx.add_init_script(JS_WRITE_CAPTURE)
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "/games/cinder.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(500)
            page.evaluate(JS_BLOCK_STORAGE)
            ok, d = mouse_click(page, '.menu-row[data-action="8"]')
            page.wait_for_timeout(300)
            name = "blocked-storage-cinder-%s" % vp_tag
            if not ok:
                record(name, False, "quest row click failed: %s" % d)
            else:
                try:
                    panel = page.inner_text("#display")
                except Exception as exc:  # noqa: BLE001
                    panel = ""
                    record(name, False, "panel unreadable: %s" % exc)
                    panel = None
                if panel is not None:
                    if "TODAY'S QUEST" not in panel or \
                            "COMPLETE - reward collected" not in panel:
                        record(name, False,
                               "panel did not render with storage "
                               "blocked: %r" % panel[:120])
                    else:
                        line = line_text(page, "#cinderShareLine")
                        st, sd = granted_window(page, "#cinderShareBtn",
                                                "#cinderShareStatus",
                                                tag + "-blocked")
                        if line.encode("utf-8") != \
                                CINDER_FIXTURE.encode("utf-8"):
                            record(name, False,
                                   "line %r != fixture with storage "
                                   "blocked" % line)
                        elif st == "fail":
                            record(name, False, sd)
                        elif st == "denied":
                            skip(name, "clipboard grant refused in headless "
                                       "browser (%s); line still "
                                       "byte-compared with storage blocked"
                                 % sd)
                        elif errors:
                            record(name, False,
                                   "page errors with storage blocked: %s"
                                   % errors[:3])
                        else:
                            record(name, True,
                                   "byte-exact line and copy path clean "
                                   "with reads and writes blocked, no page "
                                   "errors")
        except Exception as exc:  # noqa: BLE001
            record("blocked-storage-cinder-%s" % vp_tag, False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass


def leg_cinder_overflow(browser, base):
    seed_pairs, _quest, _day = cinder_seed_pairs()
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, "320x568", grant=True)
            add_seed(ctx, seed_pairs)
            ctx.add_init_script(JS_CLOCK)
            page = ctx.new_page()
            page.goto(base + "/games/cinder.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(500)
            ok, detail = cinder_setup(page, seed_pairs)
            if not ok:
                record("overflow-cinder-320x568", False, detail)
                return
            delta = overflow_delta(page)
            if delta == 0:
                record("overflow-cinder-320x568", True,
                       "zero horizontal overflow with share block visible")
            else:
                record("overflow-cinder-320x568", False,
                       "scrollWidth-innerWidth=%s" % delta)
        except Exception as exc:  # noqa: BLE001
            record("overflow-cinder-320x568", False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass


def ag_setup_daily(page):
    """Start the daily run (share block must be hidden at cleared == 0)."""
    page.goto(base_url() + "/games/afterglow.html", wait_until="load",
              timeout=15000)
    page.wait_for_timeout(500)
    if page.query_selector("#runShareBlock") is None:
        return False, "share-absent"
    if ag_block_visible(page):
        return False, "share block visible before Start (cleared == 0)"
    ok, d = mouse_click(page, "#btn-start")
    if not ok:
        return False, d
    page.wait_for_timeout(400)
    st = ag_state(page)
    if not st.get("running"):
        return False, "run did not start"
    if ag_block_visible(page):
        return False, "share block visible at cleared == 0 after Start"
    return True, "daily run started, share block hidden at cleared == 0"


def leg_afterglow(browser, base, vp_tag, mode):
    tag = "afterglow-%s" % vp_tag
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, vp_tag, grant=True)
            ctx.add_init_script(JS_CLOCK)
            ctx.add_init_script(JS_WRITE_CAPTURE)
            page = ctx.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(base + "/games/afterglow.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(500)
            has_block = page.query_selector("#runShareBlock") is not None
            if not has_block:
                if mode == "red":
                    record("red-afterglow-%s" % vp_tag, True,
                           "no #runShareBlock/#agShareLine/#agShareBtn in "
                           "the served tree (share-absent)")
                    return
                skip("afterglow-%s" % vp_tag,
                     "Story 198 share block absent in the served tree "
                     "(198 cut; release claim names three sharing games)")
                return
            if mode == "red":
                # 198 markup present at the anchor: drive to cleared >= 1
                # (the state where the line must show) and probe again.
                ok, d = mouse_click(page, "#btn-start")
                page.wait_for_timeout(300)
                if not ok:
                    record("red-afterglow-%s" % vp_tag, False, d)
                    return
                ok, d = ag_clear_until(page, 1)
                ag_wait_hud(page, 1, 8000)
                present = [s for s in ("#runShareBlock", "#agShareLine",
                                       "#agShareBtn")
                           if page.query_selector(s) is not None]
                visible = ag_block_visible(page)
                if present or visible:
                    record("red-afterglow-%s" % vp_tag, False,
                           "share surface present at cleared>=1 at the "
                           "anchor: %s visible=%s (drive: %s)"
                           % (present, visible, d))
                else:
                    record("red-afterglow-%s" % vp_tag, True,
                           "share-absent at cleared>=1 (drive: %s)" % d)
                return
            # ---- green legs ----
            ok, detail = ag_setup_daily(page)
            if not ok:
                record("afterglow-hidden-%s" % vp_tag, False, detail)
                return
            record("hidden-cleared0-afterglow-%s" % vp_tag, True,
                   "share block hidden at cleared == 0 (idle and running)")
            ok, d = ag_clear_until(page, 2)
            if not ok or not ag_wait_hud(page, 2, 8000):
                record("fixture-afterglow-daily-%s" % vp_tag, False,
                       "could not reach cleared=2: %s" % d)
                return
            page.wait_for_timeout(400)
            line = ag_line(page)
            emit_phase("FIXTURE")
            check_bytes("fixture-afterglow-daily-%s" % vp_tag, line,
                        AG_DAILY_FIXTURE, budget=AFTERGLOW_BUDGET,
                        ascii_only=True)
            # Display parity: C equals displayed #hud-cleared, D pinned.
            emit_phase("DISPLAY-PARITY")
            st = ag_state(page)
            hud = page.inner_text("#hud-cleared").strip()
            m_c = re.search(r": (\d+) levels cleared\.", line)
            m_d = re.search(r"Day (\d+):", line)
            problems = []
            if not m_c or not m_d:
                problems.append("line missing Day/count fields: %r" % line)
            else:
                if m_c.group(1) != hud:
                    problems.append("line C=%s != displayed #hud-cleared %s"
                                    % (m_c.group(1), hud))
                if int(m_d.group(1)) != st.get("dayIndex"):
                    problems.append("line D=%s != run dayIndex %s"
                                    % (m_d.group(1), st.get("dayIndex")))
                if int(m_d.group(1)) != PINNED_DAY:
                    problems.append("line D=%s != pinned %d"
                                    % (m_d.group(1), PINNED_DAY))
            if st.get("mode") != "daily":
                problems.append("mode %r != daily" % st.get("mode"))
            if problems:
                record("parity-afterglow-daily-%s" % vp_tag, False,
                       "; ".join(problems))
            else:
                record("parity-afterglow-daily-%s" % vp_tag, True,
                       "C=%s==#hud-cleared, D=%d==run dayIndex==pinned, "
                       "mode=daily" % (hud, PINNED_DAY))
            check_spoiler("spoiler-afterglow-%s" % vp_tag, line,
                          AG_SPOILER_SUBSTR + ["%s" % st.get("seed", "")],
                          AG_SPOILER_PAT)
            # Status window (granted), then tap purity.
            state, sdetail = granted_window(page, "#agShareBtn",
                                            "#agShareStatus", tag)
            name = "status-afterglow-daily-%s" % vp_tag
            if state == "ok":
                record(name, True, sdetail)
            elif state == "denied":
                skip(name, "clipboard grant refused in headless browser "
                           "(%s); line text compared from the DOM" % sdetail)
            else:
                record(name, False, sdetail)
            before = ag_snapshot(page)
            ok, d2 = touch_tap(page, "#agShareBtn")
            page.wait_for_timeout(250)
            after = ag_snapshot(page)
            emit_phase("TAP")
            if not ok:
                record("tap-afterglow-%s" % vp_tag, False, d2)
            elif before != after:
                diff = [k for k in before if before.get(k) != after.get(k)]
                record("tap-afterglow-%s" % vp_tag, False,
                       "run state changed on tap: %s" % diff)
            else:
                record("tap-afterglow-%s" % vp_tag, True,
                       "1 touch tap, run state identical (budget %d)"
                       % TAP_BUDGET["afterglow"])
            # Timers/phases continue: the banner must advance on its own and
            # a dark window must still accept a move.
            banner1 = page.inner_text("#phase-banner").strip()
            advanced = False
            end = time.time() + 5.0
            while time.time() < end:
                b2 = page.inner_text("#phase-banner").strip()
                if b2 != banner1:
                    advanced = True
                    break
                page.wait_for_timeout(100)
            moved = False
            end = time.time() + 8.0
            while time.time() < end:
                st2 = ag_state(page)
                if st2["phase"] == "dark":
                    before_pos = st2["pos"]
                    before_moves = st2["movesLeft"]
                    page.keyboard.press("ArrowRight")
                    page.wait_for_timeout(150)
                    st3 = ag_state(page)
                    if st3["pos"] != before_pos or \
                            st3["movesLeft"] != before_moves:
                        moved = True
                    break
                page.wait_for_timeout(80)
            if advanced and moved:
                record("timers-afterglow-%s" % vp_tag, True,
                       "banner advanced and a dark-phase move was accepted")
            else:
                record("timers-afterglow-%s" % vp_tag, False,
                       "banner advanced=%s, dark move accepted=%s"
                       % (advanced, moved))
            # Restart hides; the fresh run shows no stale line.
            ok, d2 = mouse_click(page, "#btn-restart")
            page.wait_for_timeout(400)
            if not ok:
                record("restart-hides-afterglow-%s" % vp_tag, False, d2)
            elif ag_block_visible(page):
                record("restart-hides-afterglow-%s" % vp_tag, False,
                       "share block visible after Restart (cleared reset)")
            else:
                record("restart-hides-afterglow-%s" % vp_tag, True,
                       "Restart clears the run; no stale line at "
                       "cleared == 0 (fresh Start)")
            # Free-play fixture: switch mode, clear two levels. Pick a
            # solvable free seed tick first (see ag_seed_delta).
            delta = ag_seed_delta(page)
            if not isinstance(delta, int) or delta < 0:
                record("fixture-afterglow-free-%s" % vp_tag, False,
                       "no solvable free-play seed tick within 5000 ms")
                return
            page.evaluate("window.__advanceClock(%d)" % delta)
            ok, d2 = mouse_click(page, "#btn-free")
            page.wait_for_timeout(300)
            if not ok:
                record("fixture-afterglow-free-%s" % vp_tag, False, d2)
                return
            # Pin the free-play seed (see FREEPLAY_SEED_MS): the free seed is
            # Date.now()-derived, and this value yields two winnable levels.
            page.evaluate("Date.now = function () { return %d; }"
                          % FREEPLAY_SEED_MS)
            ok, d2 = mouse_click(page, "#btn-start")
            page.wait_for_timeout(300)
            if not ok:
                record("fixture-afterglow-free-%s" % vp_tag, False, d2)
                return
            ok, d = ag_clear_until(page, 2)
            if not ok or not ag_wait_hud(page, 2, 8000):
                record("fixture-afterglow-free-%s" % vp_tag, False,
                       "could not reach cleared=2 in free play: %s" % d)
                return
            page.wait_for_timeout(400)
            free_line = ag_line(page)
            check_bytes("fixture-afterglow-free-%s" % vp_tag, free_line,
                        AG_FREE_FIXTURE, budget=AFTERGLOW_BUDGET,
                        ascii_only=True)
            st = ag_state(page)
            hud = page.inner_text("#hud-cleared").strip()
            if st.get("mode") == "free" and \
                    free_line.endswith("https://flambeee.com/games/"
                                       "afterglow.html") and \
                    (": %s levels cleared." % hud) in free_line:
                record("parity-afterglow-free-%s" % vp_tag, True,
                       "mode=free, C=%s==#hud-cleared" % hud)
            else:
                record("parity-afterglow-free-%s" % vp_tag, False,
                       "mode=%r C=%s line=%r"
                       % (st.get("mode"), hud, free_line))
            if errors:
                record("afterglow-errors-%s" % vp_tag, False,
                       "page errors: %s" % errors[:3])
            else:
                record("afterglow-errors-%s" % vp_tag, True,
                       "no page errors in session")
        except Exception as exc:  # noqa: BLE001
            record("afterglow-%s" % vp_tag, False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass
    if mode == "red":
        return

    def denied_setup(pg):
        return ag_denied_setup(pg)
    del denied_setup

    # Denied path: one cleared level is enough (visibility floor is 1).
    denied_leg(None, base, "/games/afterglow.html", vp_tag,
               lambda pg: ag_denied_setup(pg),
               "#agShareLine", "#agShareBtn", "#agShareStatus", "afterglow",
               init_extra=[JS_CLOCK])


def ag_denied_setup(pg):
    ok, d = ag_setup_daily(pg)
    if not ok:
        return False, d
    ok, d = ag_clear_until(pg, 1)
    if not ok:
        return False, d
    if not ag_wait_hud(pg, 1, 8000):
        return False, "hud-cleared never reached 1"
    return True, "daily run with cleared=1"


def leg_afterglow_overflow(browser, base):
    with launch_pw() as pw:
        b = launch(pw)
        try:
            ctx = new_ctx(b, "320x568", grant=True)
            ctx.add_init_script(JS_CLOCK)
            page = ctx.new_page()
            page.goto(base + "/games/afterglow.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(400)
            if page.query_selector("#runShareBlock") is None:
                skip("overflow-afterglow-320x568",
                     "Story 198 share block absent in the served tree")
                return
            ok, d = mouse_click(page, "#btn-start")
            page.wait_for_timeout(300)
            if not ok:
                record("overflow-afterglow-320x568", False, d)
                return
            ok, d = ag_clear_until(page, 1)
            ag_wait_hud(page, 1, 8000)
            page.wait_for_timeout(300)
            if not ag_block_visible(page):
                record("overflow-afterglow-320x568", False,
                       "share block not visible at cleared>=1 (drive: %s)"
                       % d)
                return
            delta = overflow_delta(page)
            if delta == 0:
                record("overflow-afterglow-320x568", True,
                       "zero horizontal overflow with share block visible")
            else:
                record("overflow-afterglow-320x568", False,
                       "scrollWidth-innerWidth=%s" % delta)
        except Exception as exc:  # noqa: BLE001
            record("overflow-afterglow-320x568", False,
                   "exception %s" % str(exc)[:200])
        finally:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass


# ---------------------------------------------------------------------------
# Red anchor (scratch extraction, never a checkout in the main tree).
# ---------------------------------------------------------------------------
def run_red(repo, anchor, browser, base, selected):
    """Serve the anchor tree and prove it red: Cinder and Afterglow
    share-absent at both viewports, plus any Wordfire/TRACE text mismatch.
    Returns (exit_code, findings)."""
    findings = []
    for game in GAMES:
        for vp in VP_MAIN:
            name = "red-%s-%s" % (game, vp)
            if (game, vp) not in selected:
                print("SKIPPED: %s-%s (reason: filter flags)" % (game, vp),
                      flush=True)
                continue
            if game == "wordfire":
                leg_wordfire(browser, base, vp, "red")
            elif game == "trace":
                leg_trace(browser, base, vp, "red")
            elif game == "cinder":
                leg_cinder(browser, base, vp, "red")
            else:
                leg_afterglow(browser, base, vp, "red")
    # Collect findings from the red checks.
    for cname, passed, detail in CHECKS:
        if not cname.startswith("red-"):
            if cname.startswith(("fixture-wordfire", "fixture-trace",
                                 "answer-absent-wordfire")) and not passed:
                findings.append("%s: %s" % (cname, detail))
    absent = {}
    for cname, passed, detail in CHECKS:
        if cname.startswith("red-"):
            game = cname.split("-")[1]
            vp = cname.split("-")[2]
            absent.setdefault(game, {})[vp] = (passed, detail)
    return findings, absent


# ---------------------------------------------------------------------------
# Main.
# ---------------------------------------------------------------------------
def parse_args(argv):
    ap = argparse.ArgumentParser(
        description="Share-line proof harness (Story 199)")
    ap.add_argument("--red-anchor", default=None, metavar="SHA",
                    help="base commit to extract and prove red against")
    ap.add_argument("--game", default=None,
                    help="narrow to one game: %s" % ", ".join(GAMES))
    ap.add_argument("--viewport", default=None,
                    help="narrow to one viewport: %s"
                         % ", ".join(VP_TAGS))
    ap.add_argument("--port", type=int, default=DEFAULT_PORT,
                    help="preferred loopback port (default %d)"
                         % DEFAULT_PORT)
    return ap.parse_args(argv)


def main(argv=None):
    global _PW, _BASE, _phase_idx
    args = parse_args(sys.argv[1:] if argv is None else argv)
    t0 = time.time()

    print("share-line proof harness (Story 199, Session 82) [python: %s]"
          % sys.executable, flush=True)
    mode = "RED-ANCHOR vs %s" % args.red_anchor if args.red_anchor \
        else "green matrix"
    print("mode: %s" % mode, flush=True)
    print("viewports: 1280x800, 375x667 (+320x568 overflow); "
          "budget %d s; pinned day %d" % (RUN_BUDGET_S, PINNED_DAY),
          flush=True)

    # Filters.
    if args.game is not None and args.game not in GAMES:
        print("FATAL: unknown --game %r (want one of %s)"
              % (args.game, ", ".join(GAMES)), flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    if args.viewport is not None and args.viewport not in VP_TAGS:
        print("FATAL: bad --viewport %r (want %s)"
              % (args.viewport, " or ".join(VP_TAGS)), flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    sel_games = [args.game] if args.game else list(GAMES)
    sel_vps = [args.viewport] if args.viewport else list(VP_TAGS)
    filtered = (args.game is not None) or (args.viewport is not None)

    # Playwright before any probe: contract-exact FATAL, zero probes.
    sync_playwright = playwright_api()
    _PW = sync_playwright

    repo = repo_root()
    red_mode = args.red_anchor is not None

    # RED-CHECK: anchor presence first (FATAL exit 1, never exit 2 without
    # the named findings).
    stage = None
    if red_mode:
        try:
            cp = subprocess.run(
                ["git", "-C", str(repo), "cat-file", "-e",
                 args.red_anchor + "^{commit}"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=30)
        except Exception as exc:  # noqa: BLE001
            print("FATAL: git cat-file error: %s" % exc, flush=True)
            print("RESULT: FAIL (exit 1)", flush=True)
            return EXIT_FAIL
        if cp.returncode != 0:
            print("FATAL: red anchor %s not present in this clone; RED leg "
                  "cannot run" % args.red_anchor, flush=True)
            print("RESULT: FAIL (exit 1)", flush=True)
            return EXIT_FAIL
        try:
            arch = subprocess.run(
                ["git", "-C", str(repo), "archive", args.red_anchor,
                 "website"],
                capture_output=True, timeout=120)
            if arch.returncode != 0:
                raise RuntimeError("git archive failed")
            scratch = Path(os.environ.get(
                "TMPDIR", "/home/jake/.hermes/profiles/flambeee"
                          "/cache/scratch"))
            scratch.mkdir(parents=True, exist_ok=True)
            stage = tempfile.mkdtemp(prefix="kai199-red-", dir=str(scratch))
            with tarfile.open(fileobj=io.BytesIO(arch.stdout)) as tf:
                try:
                    tf.extractall(path=stage, filter="data")
                except TypeError:
                    tf.extractall(path=stage)
        except Exception as exc:  # noqa: BLE001
            if stage:
                shutil.rmtree(stage, ignore_errors=True)
            print("FATAL: anchor extraction failed: %s" % exc, flush=True)
            print("RESULT: FAIL (exit 1)", flush=True)
            return EXIT_FAIL
        webdir = Path(stage) / "website"
        print("red base: %s extracted under scratch (worktree-free; main "
              "tree untouched)" % args.red_anchor, flush=True)
    else:
        # Served root: resolve from this file so a scratch worktree works.
        webdir = Path(__file__).resolve().parents[1] / "website"

    if not (webdir / "games").is_dir():
        print("FATAL: served tree has no games/ directory: %s" % webdir,
              flush=True)
        if stage:
            shutil.rmtree(stage, ignore_errors=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL

    # SERVE: preferred-port preflight bind, refuse a busy port with one
    # CHECK FAIL and exit 1, never kill a stranger.
    print("STATE: SERVE", flush=True)
    _phase_idx = 1
    if red_mode:
        print("STATE: RED-CHECK", flush=True)
    _phase_idx = 2   # FIXTURE is the next lifecycle phase in both modes
    httpd, thread, port = serve_dir(webdir, args.port)
    if httpd is None:
        if stage:
            shutil.rmtree(stage, ignore_errors=True)
        return EXIT_FAIL
    base = "http://127.0.0.1:%d" % port
    _BASE["url"] = base
    print("serve root: %s" % webdir, flush=True)
    print("server: %s (port %d)" % (base, port), flush=True)
    if not wait_http(base + "/games/wordfire.html"):
        print("FATAL: local server did not answer", flush=True)
        stop_server(httpd, thread)
        if stage:
            shutil.rmtree(stage, ignore_errors=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL

    # Probe matrix and SKIPPED lines for every non-selected probe.
    if red_mode:
        probes = [(g, vp) for g in GAMES for vp in VP_MAIN]
    else:
        probes = [(g, vp) for g in GAMES for vp in VP_TAGS]
    selected = {(g, vp) for (g, vp) in probes
                if g in sel_games and vp in sel_vps}
    for (g, vp) in probes:
        if (g, vp) not in selected:
            print("SKIPPED: %s-%s (reason: filter flags)" % (g, vp),
                  flush=True)

    # Release claim: which games ship a share line in the served tree.
    cinder_html = (webdir / "games" / "cinder.html").read_text(
        errors="replace")
    ag_html = (webdir / "games" / "afterglow.html").read_text(
        errors="replace")
    sharing = ["wordfire", "trace"]
    if "cinderShareLine" in cinder_html:
        sharing.append("cinder")
    if "runShareBlock" in ag_html:
        sharing.append("afterglow")
    print("release claim: sharing games = %s (%d)"
          % (", ".join(sharing), len(sharing)), flush=True)

    # Browser availability preflight: a missing browser prints the
    # contract-exact FATAL line with zero probes and exits 3, never a fake
    # PASS. Each leg below opens its own sync_playwright instance (the
    # daily-loop-proof pattern), sequentially.
    try:
        with sync_playwright() as pw:
            probe_browser = launch(pw)
            probe_browser.close()
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        stop_server(httpd, thread)
        if stage:
            shutil.rmtree(stage, ignore_errors=True)
        if ("executable" in msg.lower()
                or "has not been downloaded" in msg.lower()
                or "playwright" in msg.lower()):
            print(MISSING_PLAYWRIGHT_LINE, flush=True)
            print("detail: %s" % msg[:200], flush=True)
            print("probes: 0 ran, 0 passed", flush=True)
            print("RESULT: SKIP (exit 3)", flush=True)
            return EXIT_SKIP
        print("FAIL: browser launch failed: %s" % msg[:200], flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL

    try:
        if red_mode:
            run_red(repo, args.red_anchor, None, base, selected)
        else:
            for (g, vp) in probes:
                if (g, vp) not in selected:
                    continue
                if time.time() - t0 > RUN_BUDGET_S:
                    record("wall-budget", False,
                           "wall budget exceeded before %s-%s"
                           % (g, vp))
                    break
                if vp == "320x568":
                    {"wordfire": leg_wordfire_overflow,
                     "trace": leg_trace_overflow,
                     "cinder": leg_cinder_overflow,
                     "afterglow": leg_afterglow_overflow}[g](None, base)
                    continue
                if g == "wordfire":
                    leg_wordfire(None, base, vp, "green")
                elif g == "trace":
                    leg_trace(None, base, vp, "green")
                elif g == "cinder":
                    leg_cinder(None, base, vp, "green")
                else:
                    leg_afterglow(None, base, vp, "green")
            # TRACE midnight leg (desktop only, boot-day pin).
            if ("trace", "1280x800") in selected:
                leg_trace_midnight(None, base, "1280x800")
    finally:
        stop_server(httpd, thread)
        print("server released on port %d" % port, flush=True)
        if stage:
            shutil.rmtree(stage, ignore_errors=True)
            print("red base extraction removed (main tree never touched)",
                  flush=True)

    # Verdict.
    print("", flush=True)
    fails = [c for c in CHECKS if not c[1]]
    passes = [c for c in CHECKS if c[1]]
    wall = time.time() - t0
    for n, p, d in CHECKS:
        print("CHECK %s: %s (exit %d)%s"
              % (n, "PASS" if p else "FAIL", 0 if p else 1,
                 " " + d if d else ""), flush=True)
    # SKIPPED lines were printed the moment each skip was recorded.
    print("%d/%d checks passed, %d failed, %d skipped (wall %.0fs of %d s)"
          % (len(passes), len(CHECKS), len(fails), len(SKIPS), wall,
             RUN_BUDGET_S), flush=True)
    for n, p, d in fails:
        print("FAILED: %s: %s" % (n, d), flush=True)

    if red_mode:
        # Named findings: Cinder and Afterglow share-absent at both viewports.
        red_checks = {c[0]: c for c in CHECKS if c[0].startswith("red-")}
        absent_lines = []
        missing = []
        for game in ("cinder", "afterglow"):
            for vp in VP_MAIN:
                key = "red-%s-%s" % (game, vp)
                c = red_checks.get(key)
                if c is None:
                    missing.append(key)
                elif c[1]:
                    if game == "cinder":
                        absent_lines.append(
                            "RED: Cinder share-absent at %s: no "
                            "#cinderShareLine/#cinderShareBtn/"
                            "#cinderShareStatus at the "
                            "completed-and-rewarded quest panel"
                            % vp)
                    else:
                        absent_lines.append(
                            "RED: Afterglow share-absent at %s: no "
                            "#runShareBlock/#agShareLine/#agShareBtn "
                            "(share surface absent at cleared >= 1)" % vp)
                else:
                    missing.append("%s (%s)" % (key, c[2]))
        text_mismatches = [
            "RED-FINDING: %s: %s" % (n, d) for n, p, d in CHECKS
            if not p and n.startswith(("fixture-wordfire", "answer-absent",
                                       "structure-wordfire",
                                       "fixture-trace"))]
        other_fails = [c for c in fails
                       if c[0] not in red_checks
                       and not c[0].startswith(("fixture-wordfire",
                                                "answer-absent",
                                                "structure-wordfire",
                                                "fixture-trace"))]
        for line in absent_lines:
            print(line, flush=True)
        for line in text_mismatches:
            print(line, flush=True)
        if filtered:
            print("STORY199 FILTERED: subset ran; every non-selected probe "
                  "printed SKIPPED; RED verdict withheld, never a "
                  "standalone claim", flush=True)
            print("RESULT: SKIP (exit 3)", flush=True)
            return EXIT_SKIP
        if other_fails:
            print("RESULT: FAIL (exit 1)", flush=True)
            return EXIT_FAIL
        if missing:
            print("FAIL: RED did not reproduce; missing or non-red: %s"
                  % missing, flush=True)
            print("RESULT: FAIL (exit 1)", flush=True)
            return EXIT_FAIL
        print("RED: base %s is share-absent for Cinder and Afterglow at "
              "both viewports (1280x800, 375x667)%s"
              % (args.red_anchor,
                 "; plus Wordfire/TRACE text findings above"
                 if text_mismatches else
                 "; Wordfire and TRACE text byte-exact (no mismatch)"),
              flush=True)
        print("RESULT: RED (exit 2)", flush=True)
        return EXIT_RED

    if fails:
        print("STORY199: FAIL (%d failed checks)" % len(fails), flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    if filtered:
        print("STORY199 FILTERED: subset ran; every non-selected probe "
              "printed SKIPPED; never a full PASS", flush=True)
        print("RESULT: SKIP (exit 3)", flush=True)
        return EXIT_SKIP
    if SKIPS:
        print("STORY199: SKIP (%d skipped legs; SKIP never promotes a "
              "release claim)" % len(SKIPS), flush=True)
        print("RESULT: SKIP (exit 3)", flush=True)
        return EXIT_SKIP
    if not CHECKS:
        print("STORY199: nothing ran", flush=True)
        print("RESULT: SKIP (exit 3)", flush=True)
        return EXIT_SKIP
    if wall > RUN_BUDGET_S:
        print("STORY199: FAIL wall budget %d s exceeded (%.0fs)"
              % (RUN_BUDGET_S, wall), flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    print("STORY199: PASS (%d checks, sharing games: %s, wall %.0fs)"
          % (len(CHECKS), ", ".join(sharing), wall), flush=True)
    print("RESULT: PASS (exit 0)", flush=True)
    return EXIT_PASS


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("interrupted", flush=True)
        sys.exit(1)
