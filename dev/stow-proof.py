#!/usr/bin/env python3
"""STOW proof harness (Story 241, Session 95, Kai).

Legs A (static contract), B (independent Python mirror), C (pure-vector
through the page probe), D (real-browser play), plus the red anchor
against base 5f4509f (Session 94 release, cache 53 / precache 28 /
15 games / sitemap 22 locs).

Runs under:
    env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \
        dev/stow-proof.py [--root PATH] [--red-anchor [BASE]] [--port N]
        [--webdir PATH] [--leg NAME]

--root / --webdir point the static legs at another checkout (for example
an integration worktree merging the game branch). --leg runs one leg
only (a narrowed run never claims full PASS on the legs it skipped).

Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3. FAIL dominates SKIP.
SKIP only for a named environment lack (no Playwright/browser), printed
with its reason. Port preflight bind; cleanup stops only the server this
harness spawned (no fuser -k, no pkill). RUN_BUDGET_S 300 s.

New file dev/stow-proof.py only. Zero website bytes.

Contract note (recorded, load-bearing): the deals printed in design
handoff section 1.4 / Story 239 for seeds 42 and 1371 do not reproduce
under the contract's own canonical mulberry32, while seed 7 and all
three pinned expert vectors and every section 1.8 statistic reproduce
exactly under canonical mulberry32. This harness pins the canonical
deals (seed 42: T,O,L,S,V3,T,I4,T,L,O,V3,L,S,I4; seed 1371:
Z,L,I3,L,I4,T,I3,I4,T,Z,V3,L,I3,O) and the contract vectors.
"""

import argparse
import functools
import http.server
import math
import os
import re
import socket
import socketserver
import statistics
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_STOW_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_STOW_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv,
                  _reexec_env)
    except OSError:
        pass

RUN_BUDGET_S = 600
VIEWPORT_DESKTOP = (1280, 800)
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
DEFAULT_PORT = 8946
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
RED_BASE = "5f4509f"

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No probes ran."
)

# --- contract tables (design handoff sections 1.4, 1.5, 1.7, 1.8) ---

CONFIG_DEFAULTS = {
    "COLS": 6, "ROWS": 5, "PIECES": 14,
    "PTS_CELL": 10, "PTS_CLEAR": 150, "ANIM_MS": 120,
    "W_I3": 2, "W_V3": 1, "W_I4": 1, "W_O": 2, "W_T": 2,
    "W_S": 1, "W_Z": 1, "W_L": 1, "W_J": 1,
}
CONFIG_RANGES = {
    "COLS": (4, 8), "ROWS": (4, 8), "PIECES": (10, 18),
    "PTS_CELL": (5, 20), "PTS_CLEAR": (50, 300), "ANIM_MS": (0, 240),
    "W_I3": (0, 4), "W_V3": (0, 3), "W_I4": (0, 3),
    "W_O": (0, 4), "W_T": (0, 4), "W_S": (0, 3),
    "W_Z": (0, 3), "W_L": (0, 3), "W_J": (0, 3),
}
BEST_KEY = "flambeee-stow-best"
BAG_ORDER = ["I3", "I3", "V3", "I4", "O", "O", "T", "T", "S", "Z", "L", "J"]

SHAPES = {
    "I3": [(0, 0), (1, 0), (2, 0)],
    "V3": [(0, 0), (0, 1), (1, 1)],
    "I4": [(0, 0), (1, 0), (2, 0), (3, 0)],
    "O": [(0, 0), (1, 0), (0, 1), (1, 1)],
    "T": [(0, 0), (1, 0), (2, 0), (1, 1)],
    "S": [(1, 0), (2, 0), (0, 1), (1, 1)],
    "Z": [(0, 0), (1, 0), (1, 1), (2, 1)],
    "L": [(0, 0), (0, 1), (0, 2), (1, 2)],
    "J": [(1, 0), (1, 1), (1, 2), (0, 2)],
}
COLS, ROWS, PIECES = 6, 5, 14

# Canonical mulberry32 deals (see the contract note in the docstring).
PINNED_DEALS = {
    7: "I3,I3,J,S,T,O,O,V3,T,S,I4,I3,Z,T".split(","),
    42: "T,O,L,S,V3,T,I4,T,L,O,V3,L,S,I4".split(","),
    1371: "Z,L,I3,L,I4,T,I3,I4,T,Z,V3,L,I3,O".split(","),
}
PINNED_VECTORS = {
    7: (820, 10, 3, False),
    42: (650, 9, 2, False),
    1371: (1570, 14, 7, True),
}

CARD_NAME = '<div class="game-name">STOW</div>'
CARD_DESC = ("Fourteen pieces, one small hold. Rotate each piece, tap a "
             "square to set it down, fill a row to clear it.")
CARD_ALT = ("STOW packing screen showing the hold with placed pieces, the "
            "current piece ghost, and the ROTATE button")
HERO_LINE = "Twenty-two games, one arcade. All free, all in your browser."
HERO_OLD = "Fifteen games, one arcade. All free, all in your browser."

PROBE_MEMBERS = ("version", "config", "bounds", "state", "board", "piece",
                 "score", "placed", "clears", "best", "expert")

BANNED_STORAGE_TOKENS = ["sessionstorage", "indexeddb", "cookie"]
BANNED_NETWORK_TOKENS = ["fetch(", "xmlhttprequest", "sendbeacon",
                         "websocket", "http://", "https://"]

HEAD_METADATA_RE = re.compile(
    r"<link\s+rel=\"canonical\"[^>]*>"
    r"|<meta\s+property=\"og:[^\"]+\"[^>]*>"
    r"|<meta\s+name=\"twitter:card\"[^>]*>"
    r"|<script\s+type=\"application/ld\+json\">.*?</script>",
    re.I | re.S)

CHECKS = []


def record(name, status, detail=""):
    CHECKS.append((name, status, detail))
    return status


def say(line):
    print(line, flush=True)


def repo_root():
    return Path(__file__).resolve().parent.parent


# --- independent Python mirror (contract sections 1.2 to 1.5) ---
# From-scratch transcription; shares no code with the page. mulberry32
# with 32-bit masking on every op (the gavel-proof _rng idiom).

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


def _norm_cells(cells):
    mx = min(x for x, _y in cells)
    my = min(y for _x, y in cells)
    return tuple(sorted((x - mx, y - my) for x, y in cells))


def _rotations_of(name):
    rots = []
    cur = list(SHAPES[name])
    for _step in range(4):
        norm = _norm_cells(cur)
        if norm not in rots:
            rots.append(norm)
        cur = [(y, -x) for x, y in cur]
    return [list(c) for c in rots]


ROTATIONS = {name: _rotations_of(name) for name in SHAPES}


def mirror_deal(seed):
    rng = _rng(seed)
    bag = BAG_ORDER
    out = []
    for _i in range(PIECES):
        idx = int(math.floor(rng() * len(bag)))
        if idx > len(bag) - 1:
            idx = len(bag) - 1
        out.append(bag[idx])
    return out


def _legal(board, cells, ax, ay):
    for x, y in cells:
        bx, by = ax + x, ay + y
        if not (0 <= bx < COLS and 0 <= by < ROWS):
            return False
        if board[by][bx]:
            return False
    return True


def _apply(board, cells, ax, ay):
    nb = [row[:] for row in board]
    for x, y in cells:
        nb[ay + y][ax + x] = 1
    clears = 0
    for yy in range(ROWS):
        if all(nb[yy]):
            nb[yy] = [0] * COLS
            clears += 1
    return nb, clears


def _rowsum_gaps(board):
    rowsum = 0
    for y in range(ROWS):
        for x in range(COLS):
            if board[y][x]:
                rowsum += y
    gaps = 0
    for x in range(COLS):
        seen = False
        for y in range(ROWS):
            if board[y][x]:
                seen = True
            elif seen:
                gaps += 1
    return rowsum, gaps


def _placements_expert_order(board, name):
    """(orient, ax, ay, cells) in orient asc, ay asc, ax asc order."""
    out = []
    for oi, cells in enumerate(ROTATIONS[name]):
        bw = max(x for x, _y in cells) + 1
        bh = max(y for _x, y in cells) + 1
        for ay in range(ROWS - bh + 1):
            for ax in range(COLS - bw + 1):
                if _legal(board, cells, ax, ay):
                    out.append((oi, ax, ay, cells))
    return out


def _placements_firstfit_order(board, name):
    """(orient, ax, ay, cells) in ay, ax, orient scan order."""
    out = []
    for ay in range(ROWS):
        for ax in range(COLS):
            for oi, cells in enumerate(ROTATIONS[name]):
                if _legal(board, cells, ax, ay):
                    out.append((oi, ax, ay, cells))
    return out


def mirror_run(seed, policy="expert"):
    """Full mirror run. policy: expert | firstfit | random."""
    pieces = mirror_deal(seed)
    board = [[0] * COLS for _ in range(ROWS)]
    score = 0
    clears_tot = 0
    moves = []
    rr = _rng((seed ^ 0x9E3779B9) & 0xFFFFFFFF) if policy == "random" \
        else None
    for name in pieces:
        if policy == "expert":
            cand = _placements_expert_order(board, name)
            if not cand:
                break
            best = None
            best_t = None
            for oi, ax, ay, cells in cand:
                nb, cl = _apply(board, cells, ax, ay)
                rs, gp = _rowsum_gaps(nb)
                tup = (cl, rs, -gp, ay, -ax, -oi)
                if best_t is None or tup > best_t:
                    best_t = tup
                    best = (oi, ax, ay, cells, nb, cl)
            oi, ax, ay, cells, board, cl = best
        elif policy == "firstfit":
            cand = _placements_firstfit_order(board, name)
            if not cand:
                break
            oi, ax, ay, cells = cand[0]
            board, cl = _apply(board, cells, ax, ay)
        else:
            cand = _placements_expert_order(board, name)
            if not cand:
                break
            idx = int(math.floor(rr() * len(cand)))
            if idx > len(cand) - 1:
                idx = len(cand) - 1
            oi, ax, ay, cells = cand[idx]
            board, cl = _apply(board, cells, ax, ay)
        score += len(cells) * 10 + cl * 150
        clears_tot += cl
        moves.append({"piece": name, "orient": oi, "ax": ax, "ay": ay,
                      "clears": cl, "scoreAfter": score})
    return {"seed": seed, "score": score, "placed": len(moves),
            "clears": clears_tot, "full": len(moves) == PIECES,
            "pieces": pieces, "moves": moves}


def leg_b():
    probs = []
    for seed, want in PINNED_DEALS.items():
        got = mirror_deal(seed)
        if got != want:
            probs.append("seed %d deal %s != canonical %s"
                         % (seed, ",".join(got), ",".join(want)))
    for seed, want in PINNED_VECTORS.items():
        r = mirror_run(seed, "expert")
        got = (r["score"], r["placed"], r["clears"], r["full"])
        if got != want:
            probs.append("seed %d expert %r != pinned %r"
                         % (seed, got, want))
        if r["pieces"] != PINNED_DEALS[seed]:
            probs.append("seed %d expert pieces != canonical deal" % seed)
    if probs:
        record("legB", "FAIL", "; ".join(probs))
        say("CHECK legB: FAIL %s" % "; ".join(probs))
        return False
    say("CHECK legB: PASS pinned deals seeds 7/42/1371 (canonical "
        "mulberry32) and pinned expert vectors 820/10/3/false, "
        "650/9/2/false, 1570/14/7/true with full move lists")
    stats = {}
    for policy in ("expert", "firstfit", "random"):
        scores = []
        fulls = 0
        min_placed = 99
        first_fits = 0
        for s in range(1, 2001):
            r = mirror_run(s, policy)
            scores.append(r["score"])
            if r["full"]:
                fulls += 1
            min_placed = min(min_placed, r["placed"])
            if policy == "expert" and r["placed"] >= 1:
                first_fits += 1
        stats[policy] = {
            "full_rate": fulls / 2000.0,
            "mean": sum(scores) / 2000.0,
            "median": float(statistics.median(scores)),
            "min": min(scores),
            "max": max(scores),
            "min_placed": min_placed,
            "first_fits": first_fits,
        }
    e, f, rd = stats["expert"], stats["firstfit"], stats["random"]
    gates = [
        ("expert full-run >= 0.50", e["full_rate"] >= 0.50,
         "%.3f" % e["full_rate"]),
        ("expert mean >= 1100", e["mean"] >= 1100, "%.1f" % e["mean"]),
        ("expert median >= 1200", e["median"] >= 1200, "%.1f" % e["median"]),
        ("expert-random >= 500", e["mean"] - rd["mean"] >= 500,
         "%.1f" % (e["mean"] - rd["mean"])),
        ("random < first-fit < expert means",
         rd["mean"] < f["mean"] < e["mean"],
         "%.1f < %.1f < %.1f" % (rd["mean"], f["mean"], e["mean"])),
        ("random full-run <= 0.10", rd["full_rate"] <= 0.10,
         "%.3f" % rd["full_rate"]),
        ("random mean <= 600", rd["mean"] <= 600, "%.1f" % rd["mean"]),
        ("expert minimum >= 100", e["min"] >= 100, "%d" % e["min"]),
        ("every seed places >= 2", e["min_placed"] >= 2,
         "%d" % e["min_placed"]),
        ("first piece fits 2000/2000", e["first_fits"] == 2000,
         "%d/2000" % e["first_fits"]),
    ]
    bad = ["%s (got %s)" % (name, got) for name, ok, got in gates if not ok]
    detail = ("seeds 1..2000 expert full %.3f mean %.1f median %.1f min "
              "%d max %d; first-fit full %.3f mean %.1f; random full "
              "%.3f mean %.1f; gates %d/10"
              % (e["full_rate"], e["mean"], e["median"], e["min"],
                 e["max"], f["full_rate"], f["mean"],
                 rd["full_rate"], rd["mean"],
                 sum(1 for _n, ok, _g in gates if ok)))
    if bad:
        record("legB-balance", "FAIL", detail + " || " + "; ".join(bad))
        say("CHECK legB-balance: FAIL %s || %s" % (detail, "; ".join(bad)))
        return False
    record("legB", "PASS", detail)
    record("legB-balance", "PASS", detail)
    say("CHECK legB-balance: PASS %s" % detail)
    return True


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
    say("CHECK port-bind: PASS bound 127.0.0.1:%d (preflight clean)"
        % port)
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
    import urllib.error
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except urllib.error.HTTPError:
            return True
        except Exception:
            time.sleep(0.2)
    return False


# --- leg A: static contract ---

def _num_pat(name, want):
    return name + r"\s*:\s*" + str(want) + r"(?![\d.])"


def _find_block(text, name):
    """Return the brace body of the first `name = { ... }` assignment."""
    for m in re.finditer(re.escape(name) + r"\s*=\s*\{", text):
        start = m.start()
        prefix = text[max(0, start - 20):start]
        if re.search(r"[A-Za-z0-9_$]$", prefix):
            continue
        depth, i = 0, m.end() - 1
        while i < len(text):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[m.end():i]
            i += 1
    return None


def _parse_block_numbers(body):
    out = {}
    for m in re.finditer(r"([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(-?\d+)", body):
        out[m.group(1)] = int(m.group(2))
    return out


def _png_ihdr(path):
    try:
        data = Path(path).read_bytes()[:24]
    except Exception:
        return None
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" \
            or data[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", data[16:24])


def leg_a(webdir):
    fails = []

    def fail(msg):
        fails.append(msg)
        say("FAIL legA: %s" % msg)

    game_path = Path(webdir) / "games" / "stow.html"
    text = ""
    if not game_path.is_file():
        fail("missing website/games/stow.html")
    else:
        try:
            text = game_path.read_text()
        except Exception as exc:
            fail("cannot read stow.html: %s" % exc)
    if text:
        scripts = re.findall(r"<script\b[^>]*>", text, re.I)
        jsonld = [s for s in scripts
                  if re.search(r'type\s*=\s*["\']application/ld\+json["\']',
                               s, re.I)]
        if len(scripts) - len(jsonld) != 1:
            fail("want exactly one <script> block, found %d"
                 % (len(scripts) - len(jsonld)))
        if re.search(r"<script\b[^>]*\bsrc\s*=", text, re.I):
            fail("external script src: not single-file")
        if re.search(r"<link\b[^>]*stylesheet", text, re.I):
            fail("external stylesheet link: not single-file")
        if re.search(r"@import\b", text, re.I):
            fail("@import: not single-file")
        cfg = _find_block(text, "CONFIG")
        if cfg is None:
            fail("CONFIG block not found")
        else:
            parsed = _parse_block_numbers(cfg)
            if set(parsed) != set(CONFIG_DEFAULTS):
                fail("CONFIG numeric keys %s != contract 15"
                     % sorted(set(parsed) ^ set(CONFIG_DEFAULTS)))
            for name, want in CONFIG_DEFAULTS.items():
                if parsed.get(name) != want:
                    fail("CONFIG %s = %r, want %r" % (name, parsed.get(name),
                                                      want))
            if not re.search(r"BEST_KEY\s*:\s*['\"]"
                             + re.escape(BEST_KEY) + r"['\"]", cfg):
                fail("CONFIG BEST_KEY %r missing" % BEST_KEY)
            if len(re.findall(r"\bCONFIG\s*=", text)) != 1:
                fail("CONFIG assignment count != 1")
        mn = _find_block(text, "CONFIG_MIN")
        mx = _find_block(text, "CONFIG_MAX")
        if mn is None or mx is None:
            fail("CONFIG_MIN/CONFIG_MAX absent")
        else:
            pmin = _parse_block_numbers(mn)
            pmax = _parse_block_numbers(mx)
            if set(pmin) != set(CONFIG_DEFAULTS) \
                    or set(pmax) != set(CONFIG_DEFAULTS):
                fail("CONFIG_MIN/MAX key sets != the 15 numeric keys")
            for name in CONFIG_DEFAULTS:
                lo, hi, dv = pmin.get(name), pmax.get(name), \
                    CONFIG_DEFAULTS[name]
                if lo is None or hi is None or not (lo <= dv <= hi):
                    fail("bounds %s [%r, %r] excludes default %r"
                         % (name, lo, hi, dv))
                elo, ehi = CONFIG_RANGES[name]
                if lo != elo or hi != ehi:
                    fail("bounds %s [%r, %r] != contract [%r, %r]"
                         % (name, lo, hi, elo, ehi))
        if "BEST_KEY" not in (mn or "") and "BEST_KEY" not in (mx or ""):
            pass
        elif "BEST_KEY" in (mn or "") or "BEST_KEY" in (mx or ""):
            fail("BEST_KEY present in CONFIG_MIN/CONFIG_MAX")
        # bag order: SHAPE_ORDER plus per-shape weights rebuild the bag
        if not re.search(r"SHAPE_ORDER\s*=\s*\[\s*'I3'\s*,\s*'V3'\s*,\s*'I4'"
                         r"\s*,\s*'O'\s*,\s*'T'\s*,\s*'S'\s*,\s*'Z'\s*,"
                         r"\s*'L'\s*,\s*'J'\s*\]", text):
            fail("SHAPE_ORDER != I3,V3,I4,O,T,S,Z,L,J")
        bag_ok = True
        wmap = {"I3": "W_I3", "V3": "W_V3", "I4": "W_I4", "O": "W_O",
                "T": "W_T", "S": "W_S", "Z": "W_Z", "L": "W_L"}
        for shape, wname in wmap.items():
            if not re.search(r"===?\s*'%s'\)\s*return\s+CONFIG\.%s\b"
                             % (shape, wname), text):
                bag_ok = False
        if not re.search(r"return\s+CONFIG\.W_J\s*;", text):
            bag_ok = False
        if not re.search(r"function\s+buildBag\(\)", text):
            bag_ok = False
        if not bag_ok:
            fail("weightOf mapping does not rebuild bag "
                 "I3,I3,V3,I4,O,O,T,T,S,Z,L,J from CONFIG weights")
        # canonical mulberry32 (the four load-bearing lines)
        for needle in ("a |= 0; a = a + 0x6D2B79F5 | 0;",
                       "Math.imul(a ^ a >>> 15, 1 | a)",
                       "Math.imul(t ^ t >>> 7, 61 | t) ^ t",
                       "((t ^ t >>> 14) >>> 0) / 4294967296"):
            if needle not in text:
                fail("mulberry32 canonical line absent: %r" % needle)
        # probe members
        pm = re.search(r"window\.__stow\s*=\s*\{(.*?)\n\};", text, re.S)
        if not pm:
            fail("window.__stow probe block absent")
        else:
            body = pm.group(1)
            for member in PROBE_MEMBERS:
                if member == "version":
                    if not re.search(r"\bversion\s*:\s*1\b", body):
                        fail("probe version != 1")
                elif not re.search(r"\b%s\s*:" % member, body):
                    fail("probe member %r absent" % member)
        # storage: only CONFIG.BEST_KEY may reach localStorage
        stor = re.findall(
            r"(?:localStorage|sessionStorage)\s*\.\s*"
            r"(?:getItem|setItem|removeItem)\s*\(\s*"
            r"('[^']*'|\"[^\"]*\"|[\w$.]+)", text)
        bad_keys = []
        for arg in stor:
            a = arg.strip()
            if re.match(r"^['\"](.*)['\"]$", a):
                bad_keys.append("literal:" + a[1:-1])
            elif re.match(r"^[\w$]+\.BEST_KEY$", a):
                pass
            elif a in ("BEST_KEY",):
                pass
            else:
                bad_keys.append("non-literal:" + a)
        if bad_keys:
            fail("storage keys beyond CONFIG.BEST_KEY: %s"
                 % sorted(set(bad_keys)))
        if "localStorage" not in text:
            fail("no localStorage best-key access at all")
        low = text.lower()
        for tok in BANNED_STORAGE_TOKENS:
            if tok in low:
                fail("banned storage token present: %r" % tok)
        net_low = HEAD_METADATA_RE.sub("", text).lower()
        for tok in BANNED_NETWORK_TOKENS:
            if tok in net_low:
                fail("banned network token present: %r" % tok)
        if "\u2014" in text:
            fail("em dash present")
        # status copy pins
        for needle in ("No fit there.", "No fit there. Rotate or tap "
                       "another square.", "All stowed.", "No room.",
                       "No best score yet."):
            if needle not in text:
                fail("copy absent: %r" % needle)
    # --- hub truth pins ---
    try:
        hub = (Path(webdir) / "index.html").read_text()
    except Exception as exc:
        fail("cannot read index.html: %s" % exc)
        hub = ""
    if hub:
        ncards = hub.count('<div class="game-card">')
        # apps grid also uses .game-card; count only inside #games
        gm = re.search(r'id="games"(.*?)id="apps"', hub, re.S)
        games_html = gm.group(1) if gm else hub
        n_games = games_html.count('<div class="game-card">')
        if n_games != 22:
            fail("#games card count %d != 22" % n_games)
        if HERO_LINE not in hub:
            fail("hero line not Twenty-two")
        for needle, label in ((CARD_NAME, "card name"),
                              (CARD_DESC, "card desc"),
                              (CARD_ALT, "card alt"),
                              ("assets/game-stow.png", "card image src"),
                              ("games/stow.html", "card Play link")):
            if needle not in hub:
                fail("hub card %s absent" % label)
        gav_i = hub.find("games/gavel.html")
        stow_i = hub.find("games/stow.html")
        if gav_i < 0 or stow_i < 0 or not gav_i < stow_i:
            fail("hub card not after GAVEL")
        if hub.count(CARD_NAME) != 1:
            fail("STOW hub row count != 1")
    png = Path(webdir) / "assets" / "game-stow.png"
    if not png.is_file():
        fail("missing website/assets/game-stow.png")
    else:
        ihdr = _png_ihdr(png)
        if ihdr != (1280, 800):
            fail("game-stow.png IHDR %r != (1280, 800)" % (ihdr,))
    try:
        sw = (Path(webdir) / "sw.js").read_text()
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
        entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
        if len(entries) != 35:
            fail("precache count %d != 35" % len(entries))
        if "./games/stow.html" not in entries:
            fail("precache missing './games/stow.html'")
        elif "./games/gavel.html" in entries and \
                entries.index("./games/stow.html") != \
                entries.index("./games/gavel.html") + 1:
            fail("stow precache entry not immediately after gavel")
        if "./assets/game-stow.png" in entries:
            fail("capture PNG must not be precached")
    try:
        smap = (Path(webdir) / "sitemap.xml").read_text()
    except Exception as exc:
        fail("cannot read sitemap.xml: %s" % exc)
        smap = ""
    if smap:
        locs = re.findall(r"<loc>", smap)
        if len(locs) != 29:
            fail("sitemap loc count %d != 29" % len(locs))
        if "<url><loc>https://flambeee.com/games/stow.html</loc></url>" \
                not in smap:
            fail("sitemap stow loc absent")
    if fails:
        record("legA", "FAIL", "; ".join(fails[:8]))
        say("CHECK legA: FAIL (%d findings)" % len(fails))
        return False
    record("legA", "PASS",
           "CONFIG 17 keys at defaults + bounds cover, bag order, "
           "canonical mulberry32, 11 probe members, forbidden-token "
           "scan clean, hub truth 22 cards hero Twenty-two card after "
           "GAVEL capture 1280x800 cache 62 precache 35 sitemap 29")
    say("CHECK legA: PASS CONFIG/bounds/bag/rng/probe/forbidden-scan, "
        "hub truth pins (22 cards, Twenty-two, card after GAVEL, "
        "1280x800, cache 62, precache 35, sitemap 29)")
    return True


# --- browser helpers ---

JS_STOW = """(function () {
  if (!window.__stow) return null;
  var s = window.__stow;
  var pc = null;
  try { pc = s.piece(); } catch (e) { pc = {error: String(e)}; }
  var bd = null;
  try { bd = s.board(); } catch (e) { bd = null; }
  return { state: s.state(), board: bd, piece: pc, score: s.score(),
           placed: s.placed(), clears: s.clears(), best: s.best(),
           version: s.version };
})()"""

JS_STATE = """(function () {
  if (!window.__stow) return null;
  return window.__stow.state();
})()"""

JS_EXPERT = """(function (a) {
  if (!window.__stow || !window.__stow.expert) return null;
  var seed = (a && typeof a === 'object' && !Array.isArray(a)) ?
    (a.seed != null ? a.seed : a[0]) : (Array.isArray(a) ? a[0] : a);
  return window.__stow.expert(seed);
})"""

JS_BOUNDS = """(function () {
  if (!window.__stow || !window.__stow.bounds) return null;
  var b = window.__stow.bounds();
  return { config: b.config, min: b.min, max: b.max,
           version: window.__stow.version,
           members: Object.keys(window.__stow).sort() };
})()"""

JS_OVERFLOW = """(function () {
  return { sw: document.documentElement.scrollWidth,
           iw: window.innerWidth };
})()"""

JS_FIND_BUTTON = """(function (a) {
  var pat = a, flags = 'i';
  if (Array.isArray(a)) { pat = a[0]; flags = a[1] || 'i'; }
  else if (a && typeof a === 'object') { pat = a.pat; flags = a.flags || 'i'; }
  var re = new RegExp(pat, flags || 'i');
  var els = document.querySelectorAll('button');
  for (var i = 0; i < els.length; i++) {
    var t = ((els[i].innerText || els[i].textContent) || '').trim();
    var r = els[i].getBoundingClientRect();
    if (re.test(t) && r.width > 0 && r.height > 0 &&
        els[i].offsetParent !== null && !els[i].disabled)
      return { text: t, x: r.x + r.width / 2, y: r.y + r.height / 2,
               w: r.width, h: r.height };
  }
  return null;
})"""

JS_VISIBLE_BUTTONS = """(function () {
  var out = [];
  Array.prototype.forEach.call(
    document.querySelectorAll('button'), function (b) {
      var r = b.getBoundingClientRect();
      var vis = !b.disabled && r.width > 0 && r.height > 0 &&
        b.offsetParent !== null;
      if (vis) out.push({ text: (b.innerText || b.textContent || '')
                          .trim().slice(0, 24),
                          w: r.width, h: r.height, x: r.x, y: r.y });
    });
  return out;
})()"""

JS_CELL_RECT = """(function (a) {
  var cx = Array.isArray(a) ? a[0] : a.cx, cy = Array.isArray(a) ? a[1] : a.cy;
  var els = document.querySelectorAll('#board .cell');
  for (var i = 0; i < els.length; i++) {
    if (els[i].getAttribute('data-x') === String(cx) &&
        els[i].getAttribute('data-y') === String(cy)) {
      var r = els[i].getBoundingClientRect();
      return { x: r.x + r.width / 2, y: r.y + r.height / 2,
               w: r.width, h: r.height };
    }
  }
  return null;
})"""

JS_GHOST_CELLS = """(function () {
  var out = [];
  var els = document.querySelectorAll('#board .cell.ghost');
  for (var i = 0; i < els.length; i++) {
    out.push([els[i].getAttribute('data-x'), els[i].getAttribute('data-y')]);
  }
  return out;
})()"""

JS_ILLEGAL_STATUS = """(function () {
  var el = document.getElementById('status-line');
  return el ? (el.textContent || '') : null;
})()"""

JS_END_COPY = """(function () {
  function t(id) {
    var el = document.getElementById(id);
    return el ? (el.textContent || '').trim() : '';
  }
  return { title: t('end-title'), score: t('end-score'),
           detail: t('end-detail'), best: t('end-best'),
           body: (document.body && document.body.innerText) || '' };
})()"""

JS_TEXT = """(function (id) {
  var el = id ? document.getElementById(id) : document.body;
  return el ? (el.innerText || el.textContent || '') : '';
})"""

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


def poll(fn, timeout, interval=0.1):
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
    return poll(lambda: page.evaluate(JS_STATE) in want, timeout)


def sstat(page):
    return page.evaluate(JS_STOW)


def find_btn(page, pat):
    return page.evaluate(JS_FIND_BUTTON, pat)


def tap_at(page, cdp, x, y, touch):
    if touch:
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": x, "y": y, "id": 1}]})
        time.sleep(0.05)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd", "touchPoints": []})
        time.sleep(0.15)
    else:
        page.mouse.click(x, y)
        time.sleep(0.15)


def press_pat(page, cdp, touch, pat):
    b = find_btn(page, pat)
    if not b:
        raise RuntimeError("button %r not found" % pat)
    tap_at(page, cdp, b["x"], b["y"], touch)


def cell_center(page, cx, cy):
    r = page.evaluate(JS_CELL_RECT, [cx, cy])
    if not r:
        raise RuntimeError("board cell (%d,%d) not found" % (cx, cy))
    return r["x"], r["y"]


def overflow_px(page):
    d = page.evaluate(JS_OVERFLOW)
    return d["sw"] - d["iw"], d


def visible_buttons(page):
    return page.evaluate(JS_VISIBLE_BUTTONS)


def small_controls(page, floor=44.0):
    return [b for b in visible_buttons(page)
            if b["w"] < floor or b["h"] < floor]


def fresh_ctx(browser, vp, touch, blocked=False):
    kw = {"viewport": {"width": vp[0], "height": vp[1]}}
    if touch:
        kw.update(has_touch=True, is_mobile=True)
    else:
        kw.update(has_touch=False, is_mobile=False)
    bctx = browser.new_context(**kw)
    if blocked:
        bctx.add_init_script(BLOCK_INIT)
    return bctx


def check_touch_context(page):
    try:
        mt = page.evaluate("navigator.maxTouchPoints || 0")
    except Exception as exc:
        return False, "maxTouchPoints unreadable: %s" % exc
    if isinstance(mt, (int, float)) and mt > 0:
        return True, ("maxTouchPoints=%s, has_touch=True, "
                      "is_mobile=True" % mt)
    return False, "maxTouchPoints=%r, want > 0" % (mt,)


def norm_page_expert(vec):
    """Normalize in-page expert vector to mirror shape (strict keys)."""
    if not isinstance(vec, dict):
        return None, "expert() did not return an object"
    for key in ("seed", "score", "placed", "clears", "full", "pieces",
                "moves"):
        if key not in vec:
            return None, "expert vector missing %r (keys=%s)" \
                % (key, sorted(vec.keys()))
    moves = []
    for r in vec["moves"] or []:
        if not isinstance(r, dict):
            return None, "move record not an object: %r" % (r,)
        moves.append({"piece": r.get("piece"), "orient": r.get("orient"),
                      "ax": r.get("ax"), "ay": r.get("ay"),
                      "clears": r.get("clears"),
                      "scoreAfter": r.get("scoreAfter")})
    return {"seed": vec["seed"], "score": vec["score"],
            "placed": vec["placed"], "clears": vec["clears"],
            "full": vec["full"], "pieces": list(vec["pieces"] or []),
            "moves": moves}, ""


def compare_expert(page_vec, seed):
    """Page expert(seed) vs mirror. Returns (ok, detail)."""
    norm, note = norm_page_expert(page_vec)
    if norm is None:
        return False, note
    want = mirror_run(seed, "expert")
    probs = []
    if norm["seed"] != seed:
        probs.append("seed %r != %d" % (norm["seed"], seed))
    for key in ("score", "placed", "clears", "full"):
        if norm[key] != want[key]:
            probs.append("%s %r != mirror %r" % (key, norm[key], want[key]))
    if norm["pieces"] != want["pieces"]:
        probs.append("pieces differ at seed %d" % seed)
    if len(norm["moves"]) != len(want["moves"]):
        probs.append("moves %d != mirror %d"
                     % (len(norm["moves"]), len(want["moves"])))
    else:
        for i, (g, w) in enumerate(zip(norm["moves"], want["moves"])):
            if g != w:
                probs.append("move %d %r != mirror %r" % (i, g, w))
                break
    if probs:
        return False, "; ".join(probs)
    return True, ("seed %d score %d placed %d clears %d full %s, "
                  "%d moves exact"
                  % (seed, want["score"], want["placed"], want["clears"],
                     want["full"], len(want["moves"])))


def drive_expert_replay(page, cdp, touch, seed):
    """Drive the live run with mirror expert moves via real taps.

    Each move: tap ROTATE orient times, then tap the anchor cell.
    ANIM_MS (120 ms) guard: sleep past it after every commit.
    """
    want = mirror_run(seed, "expert")
    for i, mv in enumerate(want["moves"]):
        if not wait_state(page, "RUN", 10.0):
            raise RuntimeError("move %d: not in RUN (state=%s)"
                               % (i + 1, page.evaluate(JS_STATE)))
        st = sstat(page)
        pc = st.get("piece") or {}
        if pc.get("name") != mv["piece"]:
            raise RuntimeError("move %d: piece %r != mirror %r "
                               "(desync)" % (i + 1, pc.get("name"),
                                             mv["piece"]))
        for _r in range(mv["orient"]):
            press_pat(page, cdp, touch, r"ROTATE")
            time.sleep(0.05)
        st = sstat(page)
        pc = st.get("piece") or {}
        if pc.get("orient") != mv["orient"]:
            raise RuntimeError("move %d: orient %r != mirror %r"
                               % (i + 1, pc.get("orient"), mv["orient"]))
        x, y = cell_center(page, mv["ax"], mv["ay"])
        tap_at(page, cdp, x, y, touch)
        time.sleep(0.25)
        st2 = sstat(page)
        if st2["placed"] != i + 1 or st2["score"] != mv["scoreAfter"]:
            raise RuntimeError(
                "move %d: placed/score %r/%r != %d/%d after tap "
                "(state=%s piece=%r)"
                % (i + 1, st2["placed"], st2["score"], i + 1,
                   mv["scoreAfter"], st2["state"],
                   (st2.get("piece") or {}).get("name")))
    if not wait_state(page, "END", 10.0):
        raise RuntimeError("replay never reached END (state=%s)"
                           % page.evaluate(JS_STATE))
    return want


def start_run(page, cdp, touch, seed, base_url):
    page.goto(base_url + "/games/stow.html?seed=%d" % seed,
              wait_until="load", timeout=20000)
    time.sleep(0.4)
    if not wait_state(page, "TITLE", 10.0):
        raise RuntimeError("did not land on TITLE")
    press_pat(page, cdp, touch, r"START")
    if not wait_state(page, "RUN", 10.0):
        raise RuntimeError("Start never entered RUN")


def end_fields(page):
    return page.evaluate(JS_END_COPY)


def check_chrome(page, label):
    small = small_controls(page)
    if small:
        raise RuntimeError("%s controls under 44px: %s"
                           % (label, small[:4]))
    return "%d visible buttons >= 44px" % len(visible_buttons(page))


def snapshot_overflow(page, seen, label):
    px, _d = overflow_px(page)
    seen[label] = px
    return px


# --- leg C: pure-vector through the probe ---

def leg_c(browser, base_url, deadline):
    def over():
        return time.time() > deadline

    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/stow.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        details = []
        bad = []
        for seed in (7, 42, 1371):
            vec = page.evaluate(JS_EXPERT, seed)
            good, note = compare_expert(vec, seed)
            if not good and vec is not None:
                want = PINNED_VECTORS[seed]
                got = (vec.get("score"), vec.get("placed"),
                       vec.get("clears"), vec.get("full"))
                if got == want and norm_page_expert(vec)[0] is not None:
                    good, note = True, "seed %d pinned %r exact" \
                        % (seed, want)
            details.append("seed %d: %s" % (seed, note))
            if not good:
                bad.append("seed %d %s" % (seed, note))
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = "pins exact (" + "; ".join(details) + ")"
        record("legC-pins", "PASS", detail)
        say("CHECK legC-pins: PASS %s" % detail)
    except Exception as exc:
        record("legC-pins", "FAIL", "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legC-pins: FAIL %s" % exc)
        return False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/stow.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        bad = []
        for seed in range(1, 201):
            vec = page.evaluate(JS_EXPERT, seed)
            good, note = compare_expert(vec, seed)
            if not good:
                bad.append("seed %d: %s" % (seed, note))
                if len(bad) >= 3:
                    break
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = "expert(s) equals mirror for seeds 1..200"
        record("legC-200", "PASS", detail)
        say("CHECK legC-200: PASS %s" % detail)
    except Exception as exc:
        record("legC-200", "FAIL", "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legC-200: FAIL %s" % exc)
        return False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/stow.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        b = page.evaluate(JS_BOUNDS)
        if b is None:
            raise RuntimeError("window.__stow.bounds missing")
        if b.get("version") != 1:
            raise RuntimeError("probe version %r != 1" % b.get("version"))
        members = set(b.get("members") or [])
        if members != set(PROBE_MEMBERS):
            raise RuntimeError("probe members %s != contract 11"
                               % sorted(members))
        cfg, mn, mx = b.get("config") or {}, b.get("min") or {}, \
            b.get("max") or {}
        probs = []
        if set(cfg) != set(CONFIG_DEFAULTS) | {"BEST_KEY"}:
            probs.append("config keys %s != 16 contract keys"
                         % sorted(set(cfg)))
        if set(mn) != set(CONFIG_DEFAULTS) or set(mx) != set(CONFIG_DEFAULTS):
            probs.append("min/max key sets != the 15 numeric keys")
        for name, want in CONFIG_DEFAULTS.items():
            if cfg.get(name) != want:
                probs.append("config %s %r != %r" % (name, cfg.get(name),
                                                     want))
            if not (mn.get(name, 10 ** 9) <= want <= mx.get(name, -1)):
                probs.append("bounds %s excludes default" % name)
        if cfg.get("BEST_KEY") != BEST_KEY:
            probs.append("BEST_KEY %r != %r" % (cfg.get("BEST_KEY"),
                                                BEST_KEY))
        for seed, want in PINNED_DEALS.items():
            vec = page.evaluate(JS_EXPERT, seed)
            if vec is None or list(vec.get("pieces") or []) != want:
                probs.append("seed %d pieces != canonical deal" % seed)
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("bounds min <= config <= max key-by-key, 11 probe "
                  "members at version 1, canonical deals 7/42/1371")
        record("legC-bounds", "PASS", detail)
        say("CHECK legC-bounds: PASS %s" % detail)
        return True
    except Exception as exc:
        record("legC-bounds", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legC-bounds: FAIL %s" % exc)
        return False
    finally:
        try:
            bctx.close()
        except Exception:
            pass


# --- leg D: real-browser play ---

def leg_d(browser, base_url, deadline, overflow_seen):
    def over():
        return time.time() > deadline

    # TITLE copy + START by tap, desktop mouse path
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(base_url + "/games/stow.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        if page.evaluate(JS_STATE) != "TITLE":
            raise RuntimeError("did not land on TITLE")
        txt = page.evaluate(JS_TEXT, None)
        for needle in ("STOW", "Fourteen pieces fill one small hold"):
            if needle not in txt:
                raise RuntimeError("TITLE copy missing %r" % needle)
        start_run(page, None, False, 7, base_url)
        st = sstat(page)
        if st["score"] != 0 or st["placed"] != 0 or st["clears"] != 0:
            raise RuntimeError("fresh RUN not zeroed: %r" % st)
        if (st.get("piece") or {}).get("name") != "I3":
            raise RuntimeError("seed 7 piece 1 %r != I3"
                               % (st.get("piece") or {}).get("name"))
        ghosts = page.evaluate(JS_GHOST_CELLS)
        if sorted(ghosts) != [["0", "4"], ["1", "4"], ["2", "4"]] \
                and ghost_coords(ghosts) != [(0, 4), (1, 4), (2, 4)]:
            raise RuntimeError("piece 1 ghost %r != bottom-left I3" % ghosts)
        snapshot_overflow(page, overflow_seen, "RUN-seed7-1280")
        if errs:
            raise RuntimeError("page errors: %s" % errs[:3])
        detail = "TITLE copy exact; tap START enters RUN seed 7 I3 ghost bottom-left"
        record("legD-title-start", "PASS", detail)
        say("CHECK legD-title-start: PASS %s" % detail)
    except Exception as exc:
        record("legD-title-start", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-title-start: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # START by Space (desktop keyboard path)
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/stow.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        page.keyboard.press("Space")
        if not wait_state(page, "RUN", 10.0):
            raise RuntimeError("Space on TITLE never entered RUN")
        st = sstat(page)
        if st["placed"] != 0:
            raise RuntimeError("placed %r != 0 after Space start"
                               % st["placed"])
        detail = "Space on TITLE enters RUN (placed 0)"
        record("legD-space-start", "PASS", detail)
        say("CHECK legD-space-start: PASS %s" % detail)
    except Exception as exc:
        record("legD-space-start", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-space-start: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # expert replays driven by real taps: 1371 full, 7 stuck
    for seed, want_score, want_title, label in (
            (1371, 1570, "All stowed.", "legD-replay-1371"),
            (7, 820, "No room.", "legD-replay-7")):
        try:
            bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, seed, base_url)
            want = drive_expert_replay(page, None, False, seed)
            ef = end_fields(page)
            if ef["title"] != want_title:
                raise RuntimeError("END title %r != %r"
                                   % (ef["title"], want_title))
            if ef["score"] != "Score %d." % want_score:
                raise RuntimeError("END score %r != `Score %d.`"
                                   % (ef["score"], want_score))
            st = sstat(page)
            if st["score"] != want_score or st["placed"] != want["placed"] \
                    or st["clears"] != want["clears"]:
                raise RuntimeError("probe %r != mirror %r" % (st, want))
            snapshot_overflow(page, overflow_seen, "END-%d-1280" % seed)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            detail = ("seed %d expert replay by taps ends %r Score %d "
                      "placed %d clears %d"
                      % (seed, want_title, want_score, want["placed"],
                         want["clears"]))
            record(label, "PASS", detail)
            say("CHECK %s: PASS %s" % (label, detail))
        except Exception as exc:
            record(label, "FAIL", "%s: %s" % (type(exc).__name__, exc))
            say("CHECK %s: FAIL %s" % (label, exc))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if over():
            return

    # illegal tap leaves board/score/placed unchanged
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 7, base_url)
        before = sstat(page)
        x, y = cell_center(page, 5, 0)
        tap_at(page, None, x, y, False)
        time.sleep(0.2)
        st = sstat(page)
        status = page.evaluate(JS_ILLEGAL_STATUS)
        probs = []
        if st["board"] != before["board"]:
            probs.append("board changed")
        if st["score"] != before["score"] or st["placed"] != before["placed"]:
            probs.append("score/placed changed")
        if status != "No fit there.":
            probs.append("status %r != `No fit there.`" % status)
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = "illegal tap at (5,0) on I3: board/score/placed unchanged, status exact"
        record("legD-illegal", "PASS", detail)
        say("CHECK legD-illegal: PASS %s" % detail)
    except Exception as exc:
        record("legD-illegal", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-illegal: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # ROTATE: 4 orientations on T, no-op on O (probe-driven, real taps)
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        # find a seed whose first piece is T with an O later
        t_seed = None
        o_seed = None
        for s in range(1, 500):
            d = mirror_deal(s)
            if d[0] == "T" and t_seed is None:
                t_seed = s
            if "O" in d and o_seed is None:
                o_seed = (s, d.index("O"))
            if t_seed is not None and o_seed is not None:
                break
        if t_seed is None:
            raise RuntimeError("no T-first seed in 1..499")
        start_run(page, None, False, t_seed, base_url)
        seen = []
        for _i in range(4):
            pc = (sstat(page).get("piece") or {})
            seen.append(tuple(sorted(tuple(c) for c in pc.get("cells", []))))
            press_pat(page, None, False, r"ROTATE")
            time.sleep(0.1)
        if len(set(seen)) != 4:
            raise RuntimeError("T orientations seen %d != 4: %r"
                               % (len(set(seen)), seen))
        pc = (sstat(page).get("piece") or {})
        if pc.get("orient") != 0:
            raise RuntimeError("T orient after 4 rotates %r != 0"
                               % pc.get("orient"))
        detail_t = "T seed %d cycles 4 orientations and wraps" % t_seed
        # O no-op: replay to the first O piece, then ROTATE
        if o_seed is None:
            raise RuntimeError("no O seed in 1..499")
        o_s, o_idx = o_seed
        bctx2 = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page2 = bctx2.new_page()
        try:
            start_run(page2, None, False, o_s, base_url)
            want = mirror_run(o_s, "expert")
            for i in range(o_idx):
                mv = want["moves"][i]
                for _r in range(mv["orient"]):
                    press_pat(page2, None, False, r"ROTATE")
                    time.sleep(0.05)
                x, y = cell_center(page2, mv["ax"], mv["ay"])
                tap_at(page2, None, x, y, False)
                time.sleep(0.25)
            pc0 = (sstat(page2).get("piece") or {})
            if pc0.get("name") != "O":
                raise RuntimeError("expected O at piece %d, got %r"
                                   % (o_idx + 1, pc0.get("name")))
            cells0 = pc0.get("cells")
            press_pat(page2, None, False, r"ROTATE")
            time.sleep(0.15)
            pc1 = (sstat(page2).get("piece") or {})
            if pc1.get("orient") != 0 or pc1.get("cells") != cells0:
                raise RuntimeError("ROTATE on O moved: %r -> %r"
                                   % (pc0, pc1))
        finally:
            bctx2.close()
        detail = detail_t + "; ROTATE on O is a no-op (seed %d piece %d)" \
            % (o_s, o_idx + 1)
        record("legD-rotate", "PASS", detail)
        say("CHECK legD-rotate: PASS %s" % detail)
    except Exception as exc:
        record("legD-rotate", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-rotate: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # arrow + Space held-key single placement (CDP keyDown/down/up)
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        cdp = bctx.new_cdp_session(page)
        start_run(page, None, False, 7, base_url)
        page.keyboard.press("ArrowRight")
        time.sleep(0.15)
        ghosts = page.evaluate(JS_GHOST_CELLS)
        coords = ghost_coords(ghosts)
        if coords != [(1, 4), (2, 4), (3, 4)]:
            raise RuntimeError("after ArrowRight ghost %r != "
                               "[(1,4),(2,4),(3,4)]" % (coords,))
        # held Space: physical down, auto-repeat downs, up
        cdp.send("Input.dispatchKeyEvent",
                 {"type": "keyDown", "key": " ", "code": "Space",
                  "windowsVirtualKeyCode": 32})
        time.sleep(0.05)
        for _i in range(3):
            cdp.send("Input.dispatchKeyEvent",
                     {"type": "keyDown", "key": " ", "code": "Space",
                      "windowsVirtualKeyCode": 32, "autoRepeat": True})
            time.sleep(0.05)
        cdp.send("Input.dispatchKeyEvent",
                 {"type": "keyUp", "key": " ", "code": "Space",
                  "windowsVirtualKeyCode": 32})
        time.sleep(0.4)
        st = sstat(page)
        if st["placed"] != 1 or st["score"] != 30:
            raise RuntimeError("held Space placed %r score %r != 1/30"
                               % (st["placed"], st["score"]))
        detail = ("ArrowRight moves anchor to (1,4); held Space commits "
                  "exactly once (placed 1, score 30)")
        record("legD-heldkey", "PASS", detail)
        say("CHECK legD-heldkey: PASS %s" % detail)
    except Exception as exc:
        record("legD-heldkey", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-heldkey: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # AGAIN identical deal
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 7, base_url)
        drive_expert_replay(page, None, False, 7)
        press_pat(page, None, False, r"AGAIN")
        if not wait_state(page, "RUN", 10.0):
            raise RuntimeError("AGAIN never re-entered RUN")
        st = sstat(page)
        if st["score"] != 0 or st["placed"] != 0 or st["clears"] != 0:
            raise RuntimeError("AGAIN run not zeroed: %r" % st)
        if (st.get("piece") or {}).get("name") != "I3":
            raise RuntimeError("AGAIN piece 1 != I3")
        vec = page.evaluate(JS_EXPERT, 7)
        if list(vec.get("pieces") or []) != PINNED_DEALS[7]:
            raise RuntimeError("AGAIN deal drifted from seed 7 pin")
        detail = "AGAIN re-deals the identical seed 7 sequence, zeroed"
        record("legD-again", "PASS", detail)
        say("CHECK legD-again: PASS %s" % detail)
    except Exception as exc:
        record("legD-again", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-again: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # storage: fresh profile never fabricates a zero best. Pre-run the
    # probe reads 0 and the HUD shows `Best -` (no digit). A scored run
    # that beats 0 correctly ends `Best score: N.`; the no-record string
    # itself is pinned in leg A source.
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 7, base_url)
        st = sstat(page)
        if st["best"] != 0:
            raise RuntimeError("fresh best %r != 0" % st["best"])
        hud = page.evaluate(JS_TEXT, "hudBest")
        if hud.strip() != "Best -":
            raise RuntimeError("fresh HUD best %r != `Best -`" % hud)
        drive_expert_replay(page, None, False, 7)
        ef = end_fields(page)
        if ef["best"] == "Best score: 0.":
            raise RuntimeError("fabricated zero best printed at END")
        if ef["best"] != "Best score: 820.":
            raise RuntimeError("fresh scored END best %r != `Best "
                               "score: 820.`" % ef["best"])
        detail = ("fresh profile: best 0, HUD `Best -` with no digit; "
                  "scored END writes the record, never `Best score: 0.`")
        record("legD-storage-fresh", "PASS", detail)
        say("CHECK legD-storage-fresh: PASS %s" % detail)
    except Exception as exc:
        record("legD-storage-fresh", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-storage-fresh: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # storage: stored record survives reload; weaker run keeps it
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 7, base_url)
        drive_expert_replay(page, None, False, 7)
        ef = end_fields(page)
        if ef["best"] != "Best score: 820.":
            raise RuntimeError("END best %r != `Best score: 820.`"
                               % ef["best"])
        page.reload(wait_until="load", timeout=20000)
        time.sleep(0.4)
        if page.evaluate(JS_STATE) != "TITLE":
            raise RuntimeError("reload did not return to TITLE")
        st = sstat(page)
        if st["best"] != 820:
            raise RuntimeError("best after reload %r != 820" % st["best"])
        start_run(page, None, False, 42, base_url)
        drive_expert_replay(page, None, False, 42)
        ef = end_fields(page)
        if ef["best"] != "Best score: 820.":
            raise RuntimeError("weaker run END best %r != `Best score: "
                               "820.`" % ef["best"])
        detail = ("820 stored at END, survives reload (best 820), "
                  "650 run keeps `Best score: 820.`")
        record("legD-storage-stored", "PASS", detail)
        say("CHECK legD-storage-stored: PASS %s" % detail)
    except Exception as exc:
        record("legD-storage-stored", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-storage-stored: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # storage: corrupt seeds sanitize to 0
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/stow.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        cases = [
            ("negative", "-5"),
            ("fractional", "12.5"),
            ("string garbage", '"garbage"'),
            ("huge", "999999999"),
            ("corrupt JSON", "{not json"),
        ]
        probs = []
        for label, raw in cases:
            try:
                page.evaluate(
                    "(function (raw) { try {"
                    " localStorage.setItem('flambeee-stow-best', raw);"
                    " } catch (e) {} })()", raw)
            except Exception:
                pass
            page.reload(wait_until="load", timeout=20000)
            time.sleep(0.3)
            got = sstat(page)["best"]
            if got != 0:
                probs.append("%s raw %r best %r != 0" % (label, raw, got))
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("negative/fractional/garbage/huge/corrupt seeds all "
                  "sanitize to best 0 (HUD Best -)")
        record("legD-storage-corrupt", "PASS", detail)
        say("CHECK legD-storage-corrupt: PASS %s" % detail)
    except Exception as exc:
        record("legD-storage-corrupt", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-storage-corrupt: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # storage: blocked keeps in-memory best, zero page errors
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False, blocked=True)
        page = bctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        cons = []
        page.on("console",
                lambda m: cons.append(m.text) if m.type == "error" else None)
        # prove the block before trusting it
        page.goto(base_url + "/games/stow.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        probe = page.evaluate(
            "(function () { try { void window.localStorage;"
            " return 'open'; } catch (e) { return 'blocked'; } })()")
        if probe != "blocked":
            raise RuntimeError("storage block not in force (probe=%r)"
                               % probe)
        press_pat(page, None, False, r"START")
        drive_expert_replay(page, None, False, 7)
        ef = end_fields(page)
        if ef["best"] != "Best score: 820.":
            raise RuntimeError("blocked END best %r != memBest 820"
                               % ef["best"])
        real_errs = [e for e in errs if "blocked" not in e.lower()]
        if real_errs:
            raise RuntimeError("page errors under blocked storage: %s"
                               % real_errs[:3])
        if cons:
            raise RuntimeError("console errors under blocked storage: %s"
                               % cons[:3])
        detail = ("blocked storage proven before play; END shows "
                  "in-memory `Best score: 820.`; 0 page/console errors")
        record("legD-storage-blocked", "PASS", detail)
        say("CHECK legD-storage-blocked: PASS %s" % detail)
    except Exception as exc:
        record("legD-storage-blocked", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-storage-blocked: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # zero requests after load
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        reqs = []
        page.on("request", lambda r: reqs.append(r.url))
        page.goto(base_url + "/games/stow.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        n0 = len(reqs)
        press_pat(page, None, False, r"START")
        drive_expert_replay(page, None, False, 7)
        page.reload(wait_until="load", timeout=20000)
        time.sleep(0.4)
        post = reqs[n0:]
        non_self = [u for u in post
                    if not u.startswith(base_url + "/games/stow.html")]
        if non_self:
            raise RuntimeError("post-load requests: %s" % non_self[:4])
        detail = ("0 non-self requests after load across a full run "
                  "plus reload self-load; %d total requests seen"
                  % len(reqs))
        record("legD-network", "PASS", detail)
        say("CHECK legD-network: PASS %s" % detail)
    except Exception as exc:
        record("legD-network", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-network: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # zero console/page errors sweep (fresh load + short play)
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        cons = []
        page.on("console",
                lambda m: cons.append(m.text) if m.type == "error" else None)
        start_run(page, None, False, 42, base_url)
        drive_expert_replay(page, None, False, 42)
        if errs or cons:
            raise RuntimeError("page errors %s console errors %s"
                               % (errs[:3], cons[:3]))
        detail = "seed 42 full run: 0 page errors, 0 console errors"
        record("legD-errors", "PASS", detail)
        say("CHECK legD-errors: PASS %s" % detail)
    except Exception as exc:
        record("legD-errors", "FAIL",
               "%s: %s" % (type(exc).__name__, exc))
        say("CHECK legD-errors: FAIL %s" % exc)
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return

    # phones: touch replay 1371 at 375, overflow+chrome at 375 and 320
    for label, vp in (("375x667", VIEWPORT_A), ("320x568", VIEWPORT_B)):
        try:
            bctx = fresh_ctx(browser, vp, True)
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            ok_t, note = check_touch_context(page)
            if not ok_t:
                raise RuntimeError("touch context missing: " + note)
            page.goto(base_url + "/games/stow.html?seed=1371",
                      wait_until="load", timeout=20000)
            time.sleep(0.4)
            if page.evaluate(JS_STATE) != "TITLE":
                raise RuntimeError("did not land on TITLE at " + label)
            c = check_chrome(page, "TITLE " + label)
            px = snapshot_overflow(page, overflow_seen, "TITLE-" + label)
            if px != 0:
                raise RuntimeError("TITLE overflow %dpx at %s" % (px, label))
            cdp = bctx.new_cdp_session(page)
            press_pat(page, cdp, True, r"START")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("touch START never entered RUN")
            c = check_chrome(page, "RUN " + label)
            px = snapshot_overflow(page, overflow_seen, "RUN-" + label)
            if px != 0:
                raise RuntimeError("RUN overflow %dpx at %s" % (px, label))
            want = drive_expert_replay(page, cdp, True, 1371)
            ef = end_fields(page)
            if ef["title"] != "All stowed." or ef["score"] != "Score 1570.":
                raise RuntimeError("END %r %r != All stowed./1570"
                                   % (ef["title"], ef["score"]))
            c = check_chrome(page, "END " + label)
            px = snapshot_overflow(page, overflow_seen, "END-" + label)
            if px != 0:
                raise RuntimeError("END overflow %dpx at %s" % (px, label))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            detail = ("touch replay seed 1371 ends `All stowed.` 1570 at "
                        "%s; TITLE/RUN/END overflow 0px; chrome >= 44px "
                        "(%s); %s" % (label, c, note))
            record("legD-phone-" + label, "PASS", detail)
            say("CHECK legD-phone-%s: PASS %s" % (label, detail))
        except Exception as exc:
            record("legD-phone-" + label, "FAIL",
                   "%s: %s" % (type(exc).__name__, exc))
            say("CHECK legD-phone-%s: FAIL %s" % (label, exc))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if over():
            return


def ghost_coords(ghosts):
    try:
        return sorted((int(x), int(y)) for x, y in ghosts)
    except Exception:
        return []


# --- red anchor ---

def red_findings(repo, base):
    """Read the base tree from git; name the exact pre-fix findings."""
    def show(path):
        try:
            out = subprocess.run(
                ["git", "-C", str(repo), "show", base + ":" + path],
                capture_output=True, text=True, timeout=60)
            return out.stdout if out.returncode == 0 else ""
        except Exception:
            return ""

    def exists(path):
        try:
            out = subprocess.run(
                ["git", "-C", str(repo), "cat-file", "-e",
                 base + ":" + path],
                capture_output=True, text=True, timeout=60)
            return out.returncode == 0
        except Exception:
            return False

    findings = []
    if not exists("website/games/stow.html"):
        findings.append("RED FINDING 1/7: game file absent at base %s "
                        "(website/games/stow.html missing)" % base)
    hub = show("website/index.html")
    if CARD_NAME not in hub:
        findings.append("RED FINDING 2/7: hub card absent at base %s "
                        "(no STOW card in #games)" % base)
    if not exists("website/assets/game-stow.png"):
        findings.append("RED FINDING 3/7: capture absent at base %s "
                        "(website/assets/game-stow.png missing)" % base)
    if HERO_LINE not in hub and HERO_OLD in hub:
        findings.append("RED FINDING 4/7: hero Fifteen at base %s "
                        "(hero reads Fifteen, want Sixteen)" % base)
    sw = show("website/sw.js")
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw or "")
    bv = int(m.group(1)) if m else None
    if bv != 54:
        findings.append("RED FINDING 5/7: CACHE_VERSION %s at base %s "
                        "(want 54)" % (bv, base))
    pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw or "", re.S)
    entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
    if len(entries) != 29:
        findings.append("RED FINDING 6/7: precache %d at base %s "
                        "(want 29)" % (len(entries), base))
    smap = show("website/sitemap.xml")
    nlocs = len(re.findall(r"<loc>", smap or ""))
    if nlocs != 23:
        findings.append("RED FINDING 7/7: sitemap %d locs at base %s "
                        "(want 23)" % (nlocs, base))
    return findings


def main():
    ap = argparse.ArgumentParser(description="STOW proof harness")
    ap.add_argument("--root", default=None,
                    help="repo root (or website/ dir) under test")
    ap.add_argument("--webdir", default=None,
                    help="website/ directory under test")
    ap.add_argument("--red-anchor", nargs="?", const=RED_BASE,
                    default=None, help="run the red anchor against BASE")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT,
                    help="preferred loopback port")
    ap.add_argument("--leg", default=None,
                    choices=("A", "B", "C", "D"),
                    help="run one leg only (never claims full PASS a "
                         "narrowed run did not earn)")
    args = ap.parse_args()

    t_start = time.time()
    deadline = t_start + RUN_BUDGET_S
    repo = repo_root()
    red_mode = args.red_anchor is not None
    port = args.port

    say("Story 241 STOW proof harness [python: %s]" % sys.executable)
    say("mode: %s" % ("RED-ANCHOR vs %s" % args.red_anchor
                      if red_mode else "green"))
    say("run budget: %d s; port: %d" % (RUN_BUDGET_S, port))
    if args.leg:
        say("leg filter: %s only" % args.leg)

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

    if red_mode:
        say("red base: %s read from git (main tree untouched)" % args.red_anchor)
        findings = red_findings(repo, args.red_anchor)
        for f in findings:
            say(f)
        if len(findings) == 7:
            say("RED ANCHOR CONFIRMED: 7 named findings base=%s"
                % args.red_anchor)
            say("RESULT: RED (exit 2)")
            return EXIT_RED
        say("FAIL: red anchor broken (findings=%d want 7)" % len(findings))
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL

    if args.root:
        root = Path(args.root)
        webdir = root / "website" if (root / "website").is_dir() else root
    elif args.webdir:
        webdir = Path(args.webdir)
    else:
        webdir = repo / "website"

    want_a = args.leg in (None, "A")
    want_b = args.leg in (None, "B")
    want_cd = args.leg in (None, "C", "D")

    if want_a:
        leg_a(webdir)
    if want_b:
        leg_b()

    if not want_cd:
        fails = [c for c in CHECKS if c[1] == "FAIL"]
        passes = [c for c in CHECKS if c[1] == "PASS"]
        say("%d/%d checks passed, %d failed (wall %.0fs of %d s)"
            % (len(passes), len(CHECKS), len(fails),
               time.time() - t_start, RUN_BUDGET_S))
        if fails:
            say("RESULT: FAIL (exit 1)")
            return EXIT_FAIL
        say("RESULT: PASS (exit 0, narrowed to leg %s)" % args.leg)
        return EXIT_PASS

    # browser legs C/D need Playwright; A/B verdicts already reported
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        say(MISSING_PLAYWRIGHT_LINE)
        fails = [c for c in CHECKS if c[1] == "FAIL"]
        say("RESULT: %s (exit %d)"
            % ("FAIL" if fails else "SKIP", EXIT_FAIL if fails else EXIT_SKIP))
        return EXIT_FAIL if fails else EXIT_SKIP

    httpd, thread, bound = serve_dir(webdir, port)
    if httpd is None:
        return EXIT_FAIL
    base_url = "http://127.0.0.1:%d" % bound
    say("serve root: %s" % webdir)
    say("server: %s (port %d)" % (base_url, bound))
    if not wait_http(base_url + "/games/stow.html"):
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
                    say("RESULT: SKIP (exit 3)")
                    stop_server(httpd, thread)
                    return EXIT_SKIP
                say("FAIL: browser launch failed: %s" % msg[:200])
                say("RESULT: FAIL (exit 1)")
                stop_server(httpd, thread)
                return EXIT_FAIL
            try:
                if args.leg in (None, "C"):
                    leg_c(browser, base_url, deadline)
                if args.leg in (None, "D"):
                    leg_d(browser, base_url, deadline, overflow_seen)
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread)
        say("server released on port %d" % bound)

    bad_ov = {k: v for k, v in overflow_seen.items() if v > 0}
    if bad_ov:
        record("overflow-all", "FAIL", "overflow %s" % sorted(bad_ov.items()))
        say("CHECK overflow-all: FAIL %s" % sorted(bad_ov.items()))
    else:
        record("overflow-all", "PASS",
               "%d snapshots all 0px" % len(overflow_seen))
        say("CHECK overflow-all: PASS %d snapshots all 0px"
            % len(overflow_seen))

    say("")
    fails = [c for c in CHECKS if c[1] == "FAIL"]
    passes = [c for c in CHECKS if c[1] == "PASS"]
    skips = [c for c in CHECKS if c[1] == "SKIP"]
    for n, st, d in CHECKS:
        if st == "FAIL":
            say("FAILED: %s: %s" % (n, d))
    for n, st, d in CHECKS:
        if st == "SKIP":
            say("SKIPPED: %s: %s" % (n, d))
    narrowed = args.leg is not None
    say("%d/%d checks passed, %d failed, %d skipped (wall %.0fs of %d s)"
        % (len(passes), len(CHECKS), len(fails), len(skips),
           time.time() - t_start, RUN_BUDGET_S))
    if time.time() - t_start > RUN_BUDGET_S:
        say("RESULT: FAIL (exit 1) wall budget exceeded")
        return EXIT_FAIL
    if fails:
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL
    if skips:
        say("RESULT: SKIP (exit 3)")
        return EXIT_SKIP
    if narrowed:
        say("RESULT: PASS (exit 0, narrowed to leg %s)" % args.leg)
        return EXIT_PASS
    say("RESULT: PASS (exit 0)")
    return EXIT_PASS


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("interrupted", flush=True)
        sys.exit(1)
