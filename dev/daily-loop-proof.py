#!/usr/bin/env python3
"""Daily-loop proof harness (Story 212, Session 86, Kai).

Proves the TRACE share line and the hub daily block with zero website
bytes: this file is the only touch.

Runs under:
    env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python dev/daily-loop-proof.py

Legs (design-handoff Section 3.1 plus Story 212 contract, all normative):
  static-hub     hub holds exactly five daily entries (Cinder, Wordfire,
                 TRACE, Afterglow, TINT) with on-disk-resolvable links.
  static-share   trace.html holds the exact Section 1.2 share strings
                 (byte match on both templates and the URL).
  static-pin     share builder pins triple.D, no fresh dayIndexNow() on
                 the copy path.
  browser WIN    1280x800 + 375x667: win a TRACE day with real input,
                 assert copied text equals displayed day/outcome/moves/pct.
  browser DENIED clipboard-denied path: fallback shows, fake success never
                 appears. If the browser cannot deny clipboard headlessly,
                 loud SKIPPED + SKIP 3 for that leg, never a pass.
  browser LOSE   exactly 80 moves produces the exact lose share text
                 (both viewports).
  hub browser    both viewports: five entries visible, links 200 over
                 local serve, hub TRACE day equals page Day label,
                 zero horizontal overflow.
  --red-anchor   against base 0b5ebef: exits 2 naming the missing fifth
                 TINT row (proves the harness goes red without the
                 feature).

Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3. FAIL dominates SKIP.
Playwright absent exits 3 loudly before any check. Port busy refuses
before spawn; cleanup kills only the spawned server PID, never a
stranger process.

Normative copy lives in website/games/trace.html and website/index.html.
On drift the harness fails and the page wins.
"""

import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from collections import deque
from pathlib import Path

# Self-heal re-exec: run under the team venv python so the browser legs
# reach PASS even when launched with system python3 (no playwright).
# Guarded by FLAMBEEE_DAILY_LOOP_REEXEC, never loops.
_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_DAILY_LOOP_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _env = os.environ.copy()
        _env.pop("PYTHONPATH", None)
        _env["FLAMBEEE_DAILY_LOOP_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv, _env)
    except OSError:
        pass

# ---------------------------------------------------------------------------
# Tuning constants (design-handoff 3.3, all live here).
# ---------------------------------------------------------------------------
RED_BASE = "0b5ebef"
VIEWPORTS = (("desktop", 1280, 800), ("mobile", 375, 667))
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
LOSE_MOVES_ASSERT = 80

SHARE_URL = "https://flambeee.com/games/trace.html"
WIN_TEMPLATE = ("TRACE Day {D}: EXIT REACHED in {M} moves, "
                "{P}% brushed. " + SHARE_URL)
LOSE_TEMPLATE = ("TRACE Day {D}: OUT OF MOVES after 80 moves, "
                 "{P}% brushed. " + SHARE_URL)
COPY_OK = "Copied"
COPY_FAIL = "Copy unavailable. Select the result text and copy it."
HUB_DAY_EXPR = "Math.floor(Date.now() / 86400000)"

HUB_ROWS = [
    ("cinder", "Cinder daily quest",
     "A new quest every UTC day. Fight, earn, and bank the bonus.",
     "games/cinder.html"),
    ("wordfire", "Wordfire daily word",
     "One word a day. Guess it and keep your streak alive.",
     "games/wordfire.html"),
    ("trace", "TRACE daily frame",
     "Day {D}: one frame per UTC day. Draw the walls, then walk out.",
     "games/trace.html"),
    ("afterglow", "Afterglow daily run",
     "One seeded field per UTC day. Clear levels, then copy your result.",
     "games/afterglow.html"),
    ("tint", "TINT daily mix",
     "Five colors a day. Mix each one back from memory and score it.",
     "games/tint.html"),
]

TRACE_FRAGMENTS = [
    "EXIT REACHED in ",
    "OUT OF MOVES after 80 moves",
    SHARE_URL,
    COPY_OK,
    COPY_FAIL,
]

CHECKS = []  # (name, passed: bool, detail: str)
SKIPS = []   # (what, reason)


def record(name, passed, detail=""):
    CHECKS.append((name, bool(passed), detail))
    return passed


def skip(what, reason):
    SKIPS.append((what, reason))


def repo_root():
    # dev/daily-loop-proof.py -> repo root is the parent of dev/.
    return Path(__file__).resolve().parent.parent


def playwright():
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except Exception as exc:  # noqa: BLE001
        print("SKIP: Playwright absent: %s" % exc, flush=True)
        print("Refusing to claim checks without a browser. "
              "Install Playwright and re-run.", flush=True)
        print("RESULT: SKIP (exit 3)", flush=True)
        sys.exit(EXIT_SKIP)


# ---------------------------------------------------------------------------
# Static legs.
# ---------------------------------------------------------------------------
def check_static_hub(root):
    text = (root / "website" / "index.html").read_text()
    m = re.search(r"var\s+DAILY_ORDER\s*=\s*\[(.*?)\];", text, re.S)
    if not m:
        return record("static-hub", False, "DAILY_ORDER block not found")
    body = m.group(1)
    objs = re.findall(r"\{[^{}]*\}", body)
    keys = re.findall(r"key:\s*'([^']+)'", body)
    names = re.findall(r"name:\s*'([^']+)'", body)
    links = re.findall(r"playLink:\s*'([^']+)'", body)
    want_keys = [r[0] for r in HUB_ROWS]
    want_names = [r[1] for r in HUB_ROWS]
    want_links = [r[3] for r in HUB_ROWS]
    ok = (len(objs) == len(HUB_ROWS) and keys == want_keys
          and names == want_names and links == want_links)
    detail = "entries=%d keys=%s" % (len(objs), keys)
    if not ok:
        return record("static-hub", False,
                      "want 5 rows %s, got %s (%s)"
                      % (want_keys, keys, detail))
    # Exact row copy: cinder/wordfire/afterglow/tint descs are static
    # literals; TRACE desc is computed with Day {D} so check its fixed
    # fragments instead.
    for key, _, want_desc, _ in HUB_ROWS:
        if key == "trace":
            continue
        if want_desc not in text:
            return record("static-hub", False,
                          "hub desc missing: %r" % want_desc)
    trace_frags = ["TRACE daily frame",
                   "one frame per UTC day. Draw the walls, then walk out."]
    for frag in trace_frags:
        if frag not in text:
            return record("static-hub", False,
                          "hub TRACE row missing: %r" % frag)
    if HUB_DAY_EXPR not in text:
        return record("static-hub", False,
                      "hub day expr missing: %r" % HUB_DAY_EXPR)
    # Copy budgets: names <= 24, descs <= 72 ({D} counts 5).
    for key, name, desc, _ in HUB_ROWS:
        d = desc.replace("{D}", "00000")
        if len(name) > 24 or len(d) > 72:
            return record("static-hub", False,
                          "budget: row %s name=%d desc=%d"
                          % (key, len(name), len(d)))
    # Links resolve on disk.
    for _, _, _, link in HUB_ROWS:
        if not (root / "website" / link).is_file():
            return record("static-hub", False,
                          "link missing on disk: %s" % link)
    return record("static-hub", True,
                  "5 rows cinder/wordfire/trace/afterglow/tint, links on disk, "
                  "budgets ok (%s)" % detail)


def check_static_share(root):
    try:
        text = (root / "website" / "games" / "trace.html").read_text()
    except Exception as exc:  # noqa: BLE001
        return record("static-share", False, "trace.html unreadable: %s" % exc)
    missing = [f for f in TRACE_FRAGMENTS if f not in text]
    if missing:
        return record("static-share", False,
                      "share block missing in trace.html: %s" % missing)
    if not re.search(r"<button[^>]*>[^<]*[Cc]opy[^<]*</button>", text):
        return record("static-share", False, "Copy button missing")
    if "aria-live" not in text:
        return record("static-share", False, "aria-live status missing")
    # Worst case LOSE line: 5-digit D, 3-digit P.
    worst = LOSE_TEMPLATE.replace("{D}", "00000").replace("{P}", "100")
    if len(worst) > 120:
        return record("static-share", False,
                      "SHARE_CHAR_BUDGET blown: %d > 120" % len(worst))
    return record("static-share", True,
                  "WIN/LOSE templates + URL + Copy states byte-present, "
                  "worst LOSE %d chars <= 120" % len(worst))


def check_static_pin(root):
    text = (root / "website" / "games" / "trace.html").read_text()
    calls = len(re.findall(r"dayIndexNow\(\)", text))
    defines = len(re.findall(r"function\s+dayIndexNow", text))
    # One definition + exactly one call site (refreshDay). A fresh call
    # inside the copy handler is a design defect.
    if calls - defines != 1:
        return record("static-pin", False,
                      "dayIndexNow() call sites want 1, got %d"
                      % (calls - defines))
    idx = text.find("EXIT REACHED in ")
    if idx < 0 or "triple.D" not in text[max(0, idx - 800):idx + 800]:
        return record("static-pin", False,
                      "share builder does not pin triple.D")
    return record("static-pin", True,
                  "share pins triple.D, no fresh dayIndexNow() on copy path")


# ---------------------------------------------------------------------------
# Local server with port ownership: refuse before spawn, kill only our child.
# ---------------------------------------------------------------------------
def pick_port(want):
    if want is not None:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", want))
            s.close()
            return want
        except OSError:
            return None
        finally:
            try:
                s.close()
            except Exception:  # noqa: BLE001
                pass
    for port in range(8961, 8970):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("127.0.0.1", port))
            s.close()
            return port
        except OSError:
            continue
        finally:
            try:
                s.close()
            except Exception:  # noqa: BLE001
                pass
    return None


def serve(root, port):
    webdir = root / "website"
    srv = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port),
         "--directory", str(webdir)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = "http://127.0.0.1:%d" % port
    for _ in range(50):
        if srv.poll() is not None:
            return None, ("local server exited code %s (port %d busy?)"
                          % (srv.returncode, port))
        try:
            urllib.request.urlopen(base + "/games/trace.html", timeout=1)
            return srv, base
        except Exception:  # noqa: BLE001
            time.sleep(0.2)
    try:
        srv.terminate()
    except Exception:  # noqa: BLE001
        pass
    return None, "local server did not start (port %d busy?)" % port


def stop_child(srv):
    try:
        if srv is not None and srv.poll() is None:
            srv.terminate()
            try:
                srv.wait(timeout=5)
            except Exception:  # noqa: BLE001
                try:
                    srv.kill()
                except Exception:  # noqa: BLE001
                    pass
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# Browser driving: real input only.
# ---------------------------------------------------------------------------
ARROW = {(-1, 0): "ArrowUp", (1, 0): "ArrowDown",
         (0, -1): "ArrowLeft", (0, 1): "ArrowRight"}


def state_of(page):
    return page.evaluate("window.__trace.state()")


def wait_state(page, want, timeout_ms=8000):
    end = time.time() + timeout_ms / 1000.0
    while time.time() < end:
        try:
            if state_of(page) == want:
                return True
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(100)
    return False


def click_handle(page, handle, mobile):
    try:
        handle.scroll_into_view_if_needed()
    except Exception:  # noqa: BLE001
        pass
    page.wait_for_timeout(100)
    box = handle.bounding_box()
    if not box:
        handle.click()
        return
    x = box["x"] + box["width"] / 2
    y = box["y"] + box["height"] / 2
    if mobile:
        try:
            page.touchscreen.tap(x, y)
        except Exception:  # noqa: BLE001
            page.mouse.click(x, y)
    else:
        page.mouse.click(x, y)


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


def drive_to_run(page, mobile, tag):
    """TITLE -> DRAW (real Start click, real arrow paint) -> RUN (Enter).

    Returns (ok, detail). Leaves the page in RUN on success.
    """
    if not wait_state(page, "TITLE", 8000):
        return False, "%s: never reached TITLE" % tag
    start = page.query_selector("#startBtn")
    if start is None or not start.is_visible():
        start = find_button(page, r"start|begin|play")
    if start is None:
        return False, "%s: no Start button" % tag
    click_handle(page, start, mobile)
    if not wait_state(page, "DRAW", 8000):
        return False, "%s: Start did not reach DRAW" % tag
    # Paint a line with real arrow keys: right then down from the paint
    # cursor. Clamped moves repaint, so overshoot is harmless; skeleton
    # cells are skipped by the page, so paint extra.
    for key in (["ArrowRight"] * 10 + ["ArrowDown"] * 6
                + ["ArrowRight"] * 2 + ["ArrowUp"] * 2):
        page.keyboard.press(key)
        page.wait_for_timeout(15)
    # Move focus off the Start button so Enter forges instead of
    # re-clicking it.
    try:
        page.evaluate("document.activeElement && "
                      "document.activeElement.blur()")
    except Exception:  # noqa: BLE001
        pass
    page.keyboard.press("Enter")
    if not wait_state(page, "RUN", 8000):
        # Too-short forge stays in DRAW; paint more and retry once.
        try:
            if state_of(page) == "DRAW":
                for key in (["ArrowLeft"] * 6 + ["ArrowDown"] * 4
                             + ["ArrowRight"] * 6):
                    page.keyboard.press(key)
                    page.wait_for_timeout(15)
                page.keyboard.press("Enter")
        except Exception:  # noqa: BLE001
            pass
        if not wait_state(page, "RUN", 8000):
            return False, "%s: forge never reached RUN" % tag
    return True, "%s: DRAW painted, forged to RUN" % tag


def bfs_path(walls, start, goal):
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


def drive_win(page, mobile, tag):
    """Assumes drive_to_run already reached RUN. BFS-walks to EXIT."""
    triple = page.evaluate("window.__trace.triple()")
    goal = (triple["exit"]["r"], triple["exit"]["c"])
    walls = page.evaluate("window.__trace.walls()")
    pos = page.evaluate("window.__trace.pos()")
    path = bfs_path(walls, (pos["r"], pos["c"]), goal)
    if path is None:
        return False, "%s: no BFS path to exit" % tag, None
    for d in path:
        page.keyboard.press(ARROW[d])
        page.wait_for_timeout(20)
    if not wait_state(page, "WIN", 10000):
        try:
            st = state_of(page)
        except Exception:  # noqa: BLE001
            st = "?"
        return False, "%s: walk ended state=%s, want WIN" % (tag, st), None
    return True, "%s: walked %d steps to WIN" % (tag, len(path)), triple


def displayed(page):
    d = page.inner_text("#dayLabel").strip()
    m = int(page.evaluate("window.__trace.moves()"))
    p = int(page.evaluate("window.__trace.pct()"))
    outcome = page.inner_text("#endTitle").strip()
    return d, m, p, outcome


def install_write_capture(page):
    page.evaluate(
        "(function () {"
        " window.__writeArg = null;"
        " try {"
        "  var cb = navigator.clipboard;"
        "  if (!cb || !cb.writeText) { window.__writeArg = 'NO-API'; return; }"
        "  var orig = cb.writeText.bind(cb);"
        "  cb.writeText = function (t) {"
        "   window.__writeArg = t; return orig(t); };"
        " } catch (e) { window.__writeArg = 'HOOK-FAIL'; }"
        "})()")


def end_text(page):
    try:
        el = page.query_selector("#endBlock")
        return el.inner_text() if el else ""
    except Exception:  # noqa: BLE001
        return ""


def copy_flow(page, mobile, tag):
    """Real Copy click. Returns (ok, status, captured, real, detail)."""
    install_write_capture(page)
    btn = find_button(page, r"^copy$")
    if btn is None:
        btn = find_button(page, r"copy")
    if btn is None:
        return False, "", None, None, "%s: no Copy button" % tag
    click_handle(page, btn, mobile)
    page.wait_for_timeout(500)
    txt = end_text(page)
    status = ""
    if COPY_OK in txt and COPY_FAIL not in txt:
        status = COPY_OK
    elif COPY_FAIL in txt:
        status = COPY_FAIL
    try:
        captured = page.evaluate("window.__writeArg")
    except Exception:  # noqa: BLE001
        captured = None
    real = None
    try:
        real = page.evaluate("navigator.clipboard.readText()")
    except Exception:  # noqa: BLE001
        real = None
    return True, status, captured, real, "%s: copy clicked" % tag


def result_line(page):
    try:
        els = page.query_selector_all("#endBlock *")
    except Exception:  # noqa: BLE001
        return ""
    for el in els:
        try:
            if not el.is_visible():
                continue
            t = (el.inner_text() or "").strip()
        except Exception:  # noqa: BLE001
            continue
        if t.startswith("TRACE Day "):
            return t
    return ""


# ---------------------------------------------------------------------------
# Browser legs per viewport.
# ---------------------------------------------------------------------------
def leg_win(sync_playwright, base, vp, mobile, tag):
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(headless=True)
        except Exception as exc:  # noqa: BLE001
            return record("win-%s" % tag, False,
                          "browser launch failed: %s" % str(exc)[:160])
        try:
            ctx = browser.new_context(viewport={"width": vp[0],
                                                "height": vp[1]},
                                      has_touch=mobile, is_mobile=mobile)
            try:
                ctx.grant_permissions(["clipboard-read", "clipboard-write"])
            except Exception:  # noqa: BLE001
                pass
            page = ctx.new_page()
            page.goto(base + "/games/trace.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(600)
            ok, detail = drive_to_run(page, mobile, tag)
            if not ok:
                return record("win-%s" % tag, False, detail)
            ok, detail, _ = drive_win(page, mobile, tag)
            if not ok:
                return record("win-%s" % tag, False, detail)
            d, m, p, outcome = displayed(page)
            if outcome != "EXIT REACHED":
                return record("win-%s" % tag, False,
                              "outcome %r, want EXIT REACHED" % outcome)
            want = (WIN_TEMPLATE.replace("{D}", d).replace("{M}", str(m))
                    .replace("{P}", str(p)))
            ok, status, captured, real, cdetail = copy_flow(page, mobile, tag)
            if not ok:
                return record("win-%s" % tag, False, cdetail)
            if status != COPY_OK:
                return record("win-%s" % tag, False,
                              "status %r, want 'Copied' (%s; %s)"
                              % (status, cdetail, detail))
            if captured != want:
                return record("win-%s" % tag, False,
                              "copied %r != displayed D=%s M=%s P=%s %r"
                              % (captured, d, m, p, want))
            if real is None:
                print("LOUD: %s WIN: real clipboard read unavailable in "
                      "headless browser; asserting via page writeText probe "
                      "(arg) + visible 'Copied' state." % tag, flush=True)
            elif real != want:
                return record("win-%s" % tag, False,
                              "real clipboard %r != %r" % (real, want))
            return record("win-%s" % tag, True,
                          "D=%s M=%s P=%s copied==displayed (%s)"
                          % (d, m, p, detail))
        except Exception as exc:  # noqa: BLE001
            return record("win-%s" % tag, False,
                          "exception %s" % str(exc)[:200])
        finally:
            try:
                browser.close()
            except Exception:  # noqa: BLE001
                pass


def leg_lose(sync_playwright, base, vp, mobile, tag):
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(headless=True)
        except Exception as exc:  # noqa: BLE001
            return record("lose-%s" % tag, False,
                          "browser launch failed: %s" % str(exc)[:160])
        try:
            ctx = browser.new_context(viewport={"width": vp[0],
                                                "height": vp[1]},
                                      has_touch=mobile, is_mobile=mobile)
            try:
                ctx.grant_permissions(["clipboard-read", "clipboard-write"])
            except Exception:  # noqa: BLE001
                pass
            page = ctx.new_page()
            page.goto(base + "/games/trace.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(600)
            ok, detail = drive_to_run(page, mobile, tag)
            if not ok:
                return record("lose-%s" % tag, False, detail)
            triple = page.evaluate("window.__trace.triple()")
            walls = set(page.evaluate("window.__trace.walls()"))
            pos = page.evaluate("window.__trace.pos()")
            start = (pos["r"], pos["c"])
            goal = (triple["exit"]["r"], triple["exit"]["c"])
            # Oscillate between start and one floor neighbor: every step
            # is a real move, the exit (>= 6 away) is never reached.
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
                return record("lose-%s" % tag, False,
                              "no floor neighbor to oscillate on")
            back = (-step[0], -step[1])
            for i in range(LOSE_MOVES_ASSERT):
                page.keyboard.press(ARROW[step if i % 2 == 0 else back])
                page.wait_for_timeout(12)
            if not wait_state(page, "LOSE", 10000):
                try:
                    st = state_of(page)
                except Exception:  # noqa: BLE001
                    st = "?"
                return record("lose-%s" % tag, False,
                              "80 moves ended state=%s, want LOSE" % st)
            d, m, p, outcome = displayed(page)
            if m != LOSE_MOVES_ASSERT:
                return record("lose-%s" % tag, False,
                              "moves=%s, want exactly 80" % m)
            if outcome != "OUT OF MOVES":
                return record("lose-%s" % tag, False,
                              "outcome %r, want OUT OF MOVES" % outcome)
            left = page.inner_text("#movesLeft").strip()
            if left != "0":
                return record("lose-%s" % tag, False,
                              "movesLeft %r, want 0" % left)
            want = LOSE_TEMPLATE.replace("{D}", d).replace("{P}", str(p))
            ok, status, captured, real, cdetail = copy_flow(page, mobile, tag)
            if not ok:
                return record("lose-%s" % tag, False, cdetail)
            if status != COPY_OK:
                return record("lose-%s" % tag, False,
                              "status %r, want 'Copied'" % status)
            if captured != want:
                return record("lose-%s" % tag, False,
                              "copied %r != lose template %r"
                              % (captured, want))
            if real is None:
                print("LOUD: %s LOSE: real clipboard read unavailable; "
                      "asserting via page writeText probe + 'Copied'."
                      % tag, flush=True)
            elif real != want:
                return record("lose-%s" % tag, False,
                              "real clipboard %r != %r" % (real, want))
            return record("lose-%s" % tag, True,
                          "D=%s exactly 80 moves, copied==lose template "
                          "P=%s" % (d, p))
        except Exception as exc:  # noqa: BLE001
            return record("lose-%s" % tag, False,
                          "exception %s" % str(exc)[:200])
        finally:
            try:
                browser.close()
            except Exception:  # noqa: BLE001
                pass


def leg_denied(sync_playwright, base, vp, mobile, tag):
    """Real permission-level denial via --deny-permission-prompts.

    A separate browser instance so the granted legs are untouched. If the
    browser grants clipboard anyway, denial is impossible headlessly:
    loud SKIPPED + SKIP 3 for this leg only, never a pass.
    """
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(
                headless=True, args=["--deny-permission-prompts"])
        except Exception as exc:  # noqa: BLE001
            return record("denied-%s" % tag, False,
                          "denied browser launch failed: %s"
                          % str(exc)[:160])
        try:
            ctx = browser.new_context(viewport={"width": vp[0],
                                                "height": vp[1]},
                                      has_touch=mobile, is_mobile=mobile)
            page = ctx.new_page()
            page.goto(base + "/games/trace.html", wait_until="load",
                      timeout=15000)
            page.wait_for_timeout(600)
            ok, detail = drive_to_run(page, mobile, tag)
            if not ok:
                return record("denied-%s" % tag, False, detail)
            ok, _, _ = drive_win(page, mobile, tag)
            if not ok:
                return record("denied-%s" % tag, False,
                              "denied setup: could not reach WIN")
            # Native denial probe: can this browser actually deny?
            try:
                probe = page.evaluate(
                    "navigator.clipboard.writeText('__probe__')"
                    ".then(function(){return 'GRANTED';},"
                    " function(){return 'DENIED';})")
            except Exception:  # noqa: BLE001
                probe = "DENIED"
            if probe == "GRANTED":
                skip("denied-%s" % tag,
                     "browser grants clipboard despite "
                     "--deny-permission-prompts; cannot deny headlessly")
                print("SKIPPED: denied-%s (reason: browser grants "
                      "clipboard despite --deny-permission-prompts; "
                      "fallback unprovable in this browser, never a pass)"
                      % tag, flush=True)
                return None
            btn = find_button(page, r"^copy$")
            if btn is None:
                btn = find_button(page, r"copy")
            if btn is None:
                return record("denied-%s" % tag, False, "no Copy button")
            click_handle(page, btn, mobile)
            page.wait_for_timeout(600)
            txt = end_text(page)
            if COPY_OK in txt:
                # Rejected write but page claims success: blocking defect.
                # Distinguish: if the click-time write actually resolved,
                # this browser cannot deny (skip); else fake success (fail).
                return record("denied-%s" % tag, False,
                              "fake success: 'Copied' on denied clipboard")
            if COPY_FAIL not in txt:
                return record("denied-%s" % tag, False,
                              "fallback missing; endBlock %r" % txt[:160])
            res = result_line(page)
            if not res.startswith("TRACE Day "):
                return record("denied-%s" % tag, False,
                              "result text not exposed for manual copy")
            # 'Copied' must never appear: poll past the 2000 ms window.
            page.wait_for_timeout(2200)
            if COPY_OK in end_text(page):
                return record("denied-%s" % tag, False,
                              "fake success appeared late: 'Copied'")
            return record("denied-%s" % tag, True,
                          "fallback shown, 'Copied' never appeared, "
                          "result selectable")
        except Exception as exc:  # noqa: BLE001
            return record("denied-%s" % tag, False,
                          "exception %s" % str(exc)[:200])
        finally:
            try:
                browser.close()
            except Exception:  # noqa: BLE001
                pass


def fetch_200(url):
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            return resp.status
    except Exception as exc:  # noqa: BLE001
        m = re.search(r"HTTP Error (\d+)", str(exc))
        return int(m.group(1)) if m else -1


def leg_hub(sync_playwright, base, vp, mobile, tag):
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(headless=True)
        except Exception as exc:  # noqa: BLE001
            return record("hub-%s" % tag, False,
                          "browser launch failed: %s" % str(exc)[:160])
        try:
            ctx = browser.new_context(viewport={"width": vp[0],
                                                "height": vp[1]},
                                      has_touch=mobile, is_mobile=mobile)
            page = ctx.new_page()
            page.goto(base + "/index.html", wait_until="load", timeout=15000)
            page.wait_for_timeout(800)
            el = page.query_selector("#playToday")
            if el is None:
                return record("hub-%s" % tag, False, "no #playToday element")
            try:
                if not el.is_visible():
                    return record("hub-%s" % tag, False,
                                  "#playToday hidden with 5 resolvable rows")
            except Exception as exc:  # noqa: BLE001
                return record("hub-%s" % tag, False,
                              "visibility check threw: %s" % str(exc)[:120])
            body = el.inner_text() or ""
            for _, want_name, _, _ in HUB_ROWS:
                if want_name not in body:
                    return record("hub-%s" % tag, False,
                                  "hub row missing: %r" % want_name)
            hrefs = el.evaluate(
                "e => Array.from(e.querySelectorAll('a[href]'))"
                ".map(a => a.getAttribute('href'))", el)
            play_hrefs = [h for h in (hrefs or [])
                          if h and h.startswith("games/")]
            for _, _, _, want_link in HUB_ROWS:
                if want_link not in play_hrefs:
                    return record("hub-%s" % tag, False,
                                  "hub Play link missing: %s" % want_link)
                code = fetch_200(base + "/" + want_link)
                if code != 200:
                    return record("hub-%s" % tag, False,
                                  "link %s returned %s, want 200"
                                  % (want_link, code))
            m = re.search(r"Day\s+(\d+)", body)
            if not m:
                return record("hub-%s" % tag, False,
                              "hub TRACE row has no Day number")
            hub_d = m.group(1)
            page2 = ctx.new_page()
            page2.goto(base + "/games/trace.html", wait_until="load",
                       timeout=15000)
            page2.wait_for_timeout(600)
            page_d = page2.inner_text("#dayLabel").strip()
            try:
                page2.close()
            except Exception:  # noqa: BLE001
                pass
            if hub_d != page_d:
                return record("hub-%s" % tag, False,
                              "hub Day %s != page Day %s"
                              % (hub_d, page_d))
            over = page.evaluate("document.documentElement.scrollWidth "
                                 "- window.innerWidth")
            if over != 0:
                return record("hub-%s" % tag, False,
                              "overflow scrollWidth-innerWidth=%s" % over)
            return record("hub-%s" % tag, True,
                          "5 rows visible, links 200, Day %s parity, "
                          "overflow 0" % hub_d)
        except Exception as exc:  # noqa: BLE001
            return record("hub-%s" % tag, False,
                          "exception %s" % str(exc)[:200])
        finally:
            try:
                browser.close()
            except Exception:  # noqa: BLE001
                pass


# ---------------------------------------------------------------------------
# Red anchor.
# ---------------------------------------------------------------------------
def run_red_anchor(root):
    print("daily-loop proof harness (Story 212, Session 86) -- RED-anchor mode "
          "[python: %s]" % sys.executable, flush=True)
    try:
        cp = subprocess.run(["git", "cat-file", "-e",
                             RED_BASE + "^{commit}"],
                            cwd=str(root), stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, timeout=30)
    except Exception as exc:  # noqa: BLE001
        print("FAIL: RED anchor git error: %s" % exc, flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    if cp.returncode != 0:
        print("SKIP: RED anchor %s not present in this clone; "
              "RED leg cannot run." % RED_BASE, flush=True)
        print("RESULT: SKIP (exit 3)", flush=True)
        return EXIT_SKIP
    try:
        cp = subprocess.run(["git", "show",
                             RED_BASE + ":website/index.html"],
                            cwd=str(root), stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=30)
    except Exception as exc:  # noqa: BLE001
        print("FAIL: RED anchor git show error: %s" % exc, flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    if cp.returncode != 0:
        print("FAIL: RED anchor git show failed: %s"
              % cp.stderr.decode("utf-8", "replace")[:200], flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    old = cp.stdout.decode("utf-8", "replace")
    m = re.search(r"var\s+DAILY_ORDER\s*=\s*\[(.*?)\];", old, re.S)
    if not m:
        print("FAIL: RED anchor %s:website/index.html holds no "
              "DAILY_ORDER block." % RED_BASE, flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    body = m.group(1)
    keys = re.findall(r"key:\s*'([^']+)'", body)
    if (keys == ["cinder", "wordfire", "trace", "afterglow"]
            and "'tint'" not in body):
        print("RED: base %s DAILY_ORDER holds exactly four keys %s "
              "with no tint entry: the fifth TINT daily row is "
              "missing as expected." % (RED_BASE, keys), flush=True)
        print("DETAIL: missing hub row: tint "
              "('TINT daily mix', 'games/tint.html')", flush=True)
        print("RESULT: RED (exit 2)", flush=True)
        return EXIT_RED
    print("FAIL: RED anchor did not go RED: base %s DAILY_ORDER keys=%s."
          % (RED_BASE, keys), flush=True)
    print("RESULT: FAIL (exit 1)", flush=True)
    return EXIT_FAIL


# ---------------------------------------------------------------------------
# Main.
# ---------------------------------------------------------------------------
def main():
    args = sys.argv[1:]
    red_mode = False
    only_vp = None
    want_port = None
    for arg in args:
        if arg == "--red-anchor":
            red_mode = True
        elif arg.startswith("--viewport="):
            only_vp = arg.split("=", 1)[1]
            if only_vp not in ("desktop", "mobile"):
                print("FAIL: unknown viewport %r (want desktop|mobile)"
                      % only_vp, flush=True)
                print("RESULT: FAIL (exit 1)", flush=True)
                return EXIT_FAIL
        elif arg.startswith("--port="):
            try:
                want_port = int(arg.split("=", 1)[1])
            except ValueError:
                print("FAIL: bad --port value %r: not an integer" % arg,
                      flush=True)
                print("RESULT: FAIL (exit 1)", flush=True)
                return EXIT_FAIL
        else:
            print("FAIL: unknown argument %r "
                  "(want --red-anchor, --viewport=, --port=)" % arg,
                  flush=True)
            print("RESULT: FAIL (exit 1)", flush=True)
            return EXIT_FAIL

    # Playwright check before any check runs: loud SKIP 3.
    sync_playwright = playwright()

    root = repo_root()
    if red_mode:
        return run_red_anchor(root)

    if not (root / "website" / "games" / "trace.html").is_file():
        print("FAIL: page file missing: website/games/trace.html", flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    if not (root / "website" / "index.html").is_file():
        print("FAIL: page file missing: website/index.html", flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL

    check_static_hub(root)
    check_static_share(root)
    check_static_pin(root)

    port = pick_port(want_port)
    if port is None:
        if want_port is not None:
            print("FAIL: port %d busy: refusing before spawn "
                  "(never kill a stranger process)" % want_port, flush=True)
        else:
            print("FAIL: no free port in 8961-8969: refusing before "
                  "spawn", flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    srv, base_or_err = serve(root, port)
    if srv is None:
        print("FAIL: %s" % base_or_err, flush=True)
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    base = base_or_err

    skipped_flags = []
    if only_vp is not None:
        skipped_flags.append("--viewport=%s (all except %s)"
                             % (only_vp, only_vp))
    if want_port is not None:
        skipped_flags.append("--port=%d (default-port serve)" % want_port)

    try:
        for tag, w, h in VIEWPORTS:
            if only_vp is not None and tag != only_vp:
                continue
            mobile = (tag == "mobile")
            leg_win(sync_playwright, base, (w, h), mobile, tag)
            leg_denied(sync_playwright, base, (w, h), mobile, tag)
            leg_lose(sync_playwright, base, (w, h), mobile, tag)
            leg_hub(sync_playwright, base, (w, h), mobile, tag)
    finally:
        stop_child(srv)

    print("daily-loop proof harness (Story 212, Session 86) [python: %s]"
          % sys.executable, flush=True)
    print("", flush=True)
    for name, passed, detail in CHECKS:
        print("CHECK %s: %s (exit %d)%s"
              % (name, "PASS" if passed else "FAIL",
                 0 if passed else 1,
                 " " + detail if detail else ""), flush=True)
    for what, reason in SKIPS:
        print("SKIPPED: %s (reason: %s)" % (what, reason), flush=True)
    for flag in skipped_flags:
        print("SKIPPED: narrowed run (reason: %s)" % flag, flush=True)
    failed = any(not p for (_, p, _) in CHECKS)
    if failed:
        print("RESULT: FAIL (exit 1)", flush=True)
        return EXIT_FAIL
    if SKIPS or skipped_flags:
        print("RESULT: SKIP (exit 3)", flush=True)
        return EXIT_SKIP
    print("RESULT: PASS (exit 0)", flush=True)
    return EXIT_PASS


if __name__ == "__main__":
    sys.exit(main())
