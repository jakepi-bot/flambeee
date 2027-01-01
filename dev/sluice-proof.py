#!/usr/bin/env python3
"""SLUICE proof harness (Story 252, Session 98, Kai).

Legs (names binding, design handoff section 3.1):
  static         game-file contract: single self-contained file, zero
                 network tokens, no inline handlers, one CONFIG with the
                 14 keys of section 1.3 and matching CONFIG_MIN/MAX,
                 canonical mulberry32, one storage key, section 1.5 copy
                 byte-for-byte with zero em dashes, probe with 11 members
  static-surface Story 251 surface read here (owned there): hub card
                 after STOW, hero twenty-two, capture 1280x800, cache 62,
                 precache 35 with sluice after stow, sitemap 29
  mirror         independent Python mulberry32/deal/BFS/expert written
                 from contract sections 1.1, 1.2 and 1.6: page
                 expert(seed) equals mirror field by field for seeds
                 1..200, pinned vectors 7/42/1371 exact through the page
                 probe, bounds() contains every CONFIG default
  balance        mirror over seeds 1..2000, expert/greedy/random per
                 section 1.8, thresholds and contract ties enforced
  browser legs   play-1280-win, play-375-win, play-320-lose,
                 illegal-pours, keyboard-parity, commit-guard,
                 persistence, again-redeals, undo-leg, network,
                 ergonomics-overflow (real Chromium, real taps/keys)

Red anchor: --red-anchor 479afd7 exits 2 naming exactly the 7 findings
of contract section 3.1. Exit discipline PASS 0 / FAIL 1 / RED 2 /
SKIP 3 (SKIP only for a named environment lack). Port preflight bind
before spawn; a busy port refuses, spawns nothing, kills nothing, exits
1. RUN_BUDGET_S 300. New file dev/sluice-proof.py only; zero website
bytes written.

Runs under:
    env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \\
        dev/sluice-proof.py [--root PATH] [--webdir PATH] [--port N]
        [--leg NAME] [--red-anchor [BASE]]

Contract note (recorded, load-bearing; STOW Story 241 precedent): design
handoff section 1.9 pins seed 42 final amounts [8, 6, 10, 4], which
sums to 28 against the dealt total of 19 and cannot hold under the
contract's own conservation rule (section 1.1: "Total water is conserved
by every pour"). Replaying the contract's own 8 pinned pours for seed 42
conserves water and lands both marks at [8, 0, 10, 1] (score 520, E0 8,
exact 2). Every other pinned field for seed 42 (amounts0, targets,
pours, moves, budget, score, solved) reproduces exactly, as do all
fields for seeds 7 and 1371 including their printed finals. This harness
pins the conserving replay [8, 0, 10, 1] as the seed-42 final state and
asserts the contract's printed [8, 6, 10, 4] is NOT reachable by
replay; the contract line is a transcription error to be amended in
writing, never a harness tolerance.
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
from collections import deque
from pathlib import Path

_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_SLUICE_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_SLUICE_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv, _reexec_env)
    except OSError:
        pass

RUN_BUDGET_S = 300
VIEWPORT_DESKTOP = (1280, 800)
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
DEFAULT_PORT = 8947
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
RED_BASE = "479afd7"
CHROME_FLOOR_PX = 44.0

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No browser legs ran."
)

# --- contract tables (design handoff sections 1.1 to 1.6, 1.8, 1.9) ---

CAPS = [12, 10, 14, 11]
PAIRS = [(0, 1), (1, 0), (1, 2), (2, 1), (2, 3), (3, 2)]

CONFIG_DEFAULTS = {
    "W_MIN": 18, "W_SPAN": 11, "SOL_MIN": 4, "SOL_MAX": 10,
    "E0_MIN": 4, "SLACK": 4, "BFS_MAX": 12, "GEN_MAX_ATTEMPTS": 400,
    "PTS_MARK": 100, "PTS_ERR": 10, "PTS_WIN_BASE": 400,
    "PTS_WIN_PER_POUR": 20, "ANIM_MS": 120,
}
CONFIG_RANGES = {
    "W_MIN": (12, 24), "W_SPAN": (1, 17), "SOL_MIN": (2, 6),
    "SOL_MAX": (6, 12), "E0_MIN": (1, 8), "SLACK": (2, 8),
    "BFS_MAX": (10, 16), "GEN_MAX_ATTEMPTS": (100, 2000),
    "PTS_MARK": (50, 200), "PTS_ERR": (5, 20),
    "PTS_WIN_BASE": (200, 600), "PTS_WIN_PER_POUR": (10, 40),
    "ANIM_MS": (80, 250),
}
BEST_KEY = "flambeee-sluice-best"
CONFIG_KEYS = tuple(sorted(CONFIG_DEFAULTS)) + ("BEST_KEY",)

# section 1.2 constants (mirror)
W_MIN, W_SPAN = 18, 11
SOL_MIN, SOL_MAX, E0_MIN, SLACK = 4, 10, 4, 4
BFS_MAX, GEN_MAX_ATTEMPTS = 12, 400
PTS_MARK, PTS_ERR, PTS_WIN_BASE, PTS_WIN_PER_POUR = 100, 10, 400, 20

# section 1.9 pinned vectors. final = state after replaying the pinned
# pours (seed 42 is the conserving replay, see the contract note above).
PINNED_VECTORS = {
    7: {"amounts0": [5, 4, 8, 6], "targets": [[1, 1], [0, 2]],
        "pours": [[2, 1], [1, 0], [1, 2], [0, 1], [1, 2]],
        "moves": 5, "budget": 9, "score": 560, "solved": True,
        "e0": 6, "final": [2, 1, 14, 6]},
    42: {"amounts0": [5, 6, 5, 3], "targets": [[0, 8], [2, 10]],
         "pours": [[1, 2], [2, 3], [2, 1], [1, 0], [3, 2], [2, 1],
                   [2, 3], [1, 2]],
         "moves": 8, "budget": 12, "score": 520, "solved": True,
         "e0": 8, "final": [8, 0, 10, 1]},
    1371: {"amounts0": [6, 4, 11, 3], "targets": [[1, 3], [2, 3]],
           "pours": [[1, 2], [1, 0], [2, 1], [3, 2], [1, 2], [2, 3]],
           "moves": 6, "budget": 10, "score": 570, "solved": True,
           "e0": 9, "final": [7, 3, 3, 11]},
}

# fixed legal-but-wrong sequence for play-320-lose: the greedy trajectory
# at seed 42 (section 1.8 baseline), 12 pours = the whole budget, ends
# inexact (exact 0, final E 7 against E0 8, score 10, `No marks hit.`).
LOSE_SEQ_SEED = 42
LOSE_SEQ = [[1, 2], [3, 2], [2, 1], [1, 2], [2, 1], [1, 2], [2, 1],
            [1, 2], [2, 1], [1, 2], [2, 1], [1, 2]]

# fixed zero-scoring sequence for persistence: the greedy trajectory at
# seed 1 (score 0, exact 0) so a fresh profile ends with no record.
ZERO_SEQ_SEED = 1
ZERO_SEQ = [[1, 0], [2, 1], [3, 2], [2, 3], [3, 2], [2, 3], [3, 2],
            [2, 3], [3, 2], [2, 3], [3, 2], [2, 3], [3, 2]]

# seed whose deal has an empty jug 3 (index 2): zero-transfer source.
ILLEGAL_SEED = 64

PROBE_MEMBERS = ("version", "config", "bounds", "state", "amounts",
                 "targets", "selected", "poursLeft", "moves", "best",
                 "expert")

HERO_TWENTY_TWO = ("Twenty-two games, one arcade. All free, "
                   "all in your browser.")
HERO_TWENTY_ONE = ("Twenty-one games, one arcade. All free, "
                   "all in your browser.")
HERO_EIGHTEEN = ("Eighteen games, one arcade. All free, "
                 "all in your browser.")
HERO_SEVENTEEN = ("Seventeen games, one arcade. All free, "
                  "all in your browser.")
HERO_SIXTEEN = ("Sixteen games, one arcade. All free, "
                "all in your browser.")
CARD_NAME = '<div class="game-name">SLUICE</div>'
CARD_DESC = ("Four jugs in a row. Pour between neighbours, hit both "
             "marks, and spend every pour like it costs you.")
CARD_ALT = ("SLUICE jug screen showing four neighbouring jugs with "
            "water levels, two target marks, and the pour buttons")

COPY_NEEDLES = [
    ("SLUICE - Flambeee", "document title"),
    (">SLUICE<", "heading"),
    ("Four jugs. Two marks. Every pour counts.", "TITLE tagline"),
    ("Pick a jug, then pour it left or right into its neighbour. "
     "Match both marked jugs exactly before your pours run out.",
     "TITLE how line"),
    ("Press START to play.", "TITLE status"),
    ("Pick a jug, then pour left or right.", "READY status"),
    ("Jug ", "PICKED status prefix"),
    ("picked. Pour left or right.", "PICKED status suffix"),
    ("Pick a jug first.", "no-selection status"),
    ("That pour moves nothing.", "zero-transfer status"),
    ("Pour taken back.", "undo status"),
    ("Nothing to take back.", "undo-empty status"),
    ("Pours left: ", "HUD pours left"),
    ("Moves: ", "HUD moves"),
    ("Marks: ", "HUD marks"),
    (" of 2", "HUD marks denominator"),
    ("Both marks hit.", "WIN heading"),
    ("pours counted.", "WIN status"),
    ("Out of pours.", "LOSE heading"),
    ("One mark hit.", "LOSE one-mark status"),
    ("No marks hit.", "LOSE zero-mark status"),
    ("Score: ", "END score line"),
    ("Best score: ", "END best line"),
    ("No best score yet.", "END no-record line"),
    ("Keys: 1 to 4 pick a jug. A or Left pours left. D or Right pours "
     "right. U takes a pour back. Space starts.", "controls line"),
    ("START", "START button"),
    ("AGAIN", "AGAIN button"),
    ("POUR LEFT", "POUR LEFT button"),
    ("POUR RIGHT", "POUR RIGHT button"),
    ("UNDO", "UNDO button"),
    ("cap ", "jug capacity label"),
    ("mark ", "jug mark label"),
]

BANNED_STORAGE_TOKENS = ["sessionstorage", "indexeddb", "cookie"]
BANNED_NETWORK_TOKENS = ["xmlhttprequest", "sendbeacon", "websocket",
                         "http://", "https://"]
BANNED_NETWORK_RES = [
    (r"(?<![A-Za-z0-9_$])fetch\s*\(", "fetch("),
    (r"\bimport\s*\(", "dynamic import("),
]

HEAD_METADATA_RE = re.compile(
    r"<link\s+rel=\"canonical\"[^>]*>"
    r"|<meta\s+property=\"og:[^\"]+\"[^>]*>"
    r"|<meta\s+name=\"twitter:card\"[^>]*>"
    r"|<script\s+type=\"application/ld\+json\">.*?</script>",
    re.I | re.S)

BROWSER_LEGS = ("play-1280-win", "play-375-win", "play-320-lose",
                "illegal-pours", "keyboard-parity", "commit-guard",
                "persistence", "again-redeals", "undo-leg", "network",
                "ergonomics-overflow")

CHECKS = []


def record(name, status, detail=""):
    CHECKS.append((name, status, detail))
    return status


def say(line):
    print(line, flush=True)


def repo_root():
    return Path(__file__).resolve().parent.parent


# --- independent Python mirror (contract sections 1.1, 1.2, 1.6) ------
# From-scratch transcription written from the contract text; shares no
# code with the page. mulberry32 with 32-bit masking at every op.

def _s32(x):
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x >= 0x80000000 else x


def _imul(a, b):
    return _s32((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF))


def to_int32(v):
    return _s32(int(v) & 0xFFFFFFFF)


def rng32(seed):
    a = to_int32(seed)

    def rnd():
        nonlocal a
        a = _s32(a + 0x6D2B79F5)
        t = _imul(a ^ ((a & 0xFFFFFFFF) >> 15), (1 | a))
        t = _s32(_s32(t + _imul(t ^ ((t & 0xFFFFFFFF) >> 7),
                                (61 | t))) ^ t)
        return ((t ^ ((t & 0xFFFFFFFF) >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return rnd


def error_of(st, t1, v1, t2, v2):
    return abs(st[t1] - v1) + abs(st[t2] - v2)


def exact_of(st, t1, v1, t2, v2):
    return (1 if st[t1] == v1 else 0) + (1 if st[t2] == v2 else 0)


def apply_pour(st, s, d):
    t = min(st[s], CAPS[d] - st[d])
    if t <= 0:
        return None
    ns = list(st)
    ns[s] -= t
    ns[d] += t
    return ns, t


def bfs(start, t1, v1, t2, v2):
    """First goal in BFS order, six-pair expansion, depth cap BFS_MAX."""
    def is_goal(st):
        return st[t1] == v1 and st[t2] == v2

    start_t = tuple(start)
    if is_goal(start_t):
        return []
    q = deque([(start_t, 0)])
    seen = {start_t}
    parent = {}
    while q:
        st, d = q.popleft()
        if d >= BFS_MAX:
            continue
        for (s, dd) in PAIRS:
            res = apply_pour(st, s, dd)
            if res is None:
                continue
            nt = tuple(res[0])
            if nt in seen:
                continue
            parent[nt] = (st, (s, dd))
            if is_goal(nt):
                path = [(s, dd)]
                cur = st
                while cur != start_t:
                    p, mv = parent[cur]
                    path.append(mv)
                    cur = p
                path.reverse()
                return path
            seen.add(nt)
            q.append((nt, d + 1))
    return None


def mirror_deal(seed):
    """Deal generation of section 1.2 with the seed-level fallback."""
    level = to_int32(seed)
    while True:
        r = rng32(level)
        for attempt in range(1, GEN_MAX_ATTEMPTS + 1):
            W = W_MIN + int(math.floor(r() * W_SPAN))
            amt = [0, 0, 0, 0]
            for _ in range(W):
                idx = int(math.floor(r() * 4))
                while amt[idx] >= CAPS[idx]:
                    idx = int(math.floor(r() * 4))
                amt[idx] += 1
            t1 = int(math.floor(r() * 4))
            t2 = int(math.floor(r() * 4))
            while t2 == t1:
                t2 = int(math.floor(r() * 4))
            v1 = 1 + int(math.floor(r() * (CAPS[t1] - 1)))
            v2 = 1 + int(math.floor(r() * (CAPS[t2] - 1)))
            e0 = abs(amt[t1] - v1) + abs(amt[t2] - v2)
            if e0 < E0_MIN:
                continue
            sol = bfs(amt, t1, v1, t2, v2)
            if sol is None or not (SOL_MIN <= len(sol) <= SOL_MAX):
                continue
            return {"amounts": amt, "t1": t1, "v1": v1, "t2": t2,
                    "v2": v2, "sol": sol, "budget": len(sol) + SLACK,
                    "e0": e0, "attempts": attempt}
        level = to_int32(level + 1)


def replay(amounts, pours):
    st = list(amounts)
    for (s, d) in pours:
        res = apply_pour(st, s, d)
        if res is None:
            raise ValueError("illegal pour in replay %r" % ([s, d],))
        st = res[0]
    return st


def score_of(final, e0, moves, t1, v1, t2, v2):
    ex = exact_of(final, t1, v1, t2, v2)
    e = error_of(final, t1, v1, t2, v2)
    sc = PTS_MARK * ex + PTS_ERR * max(0, e0 - e)
    if ex == 2:
        sc += max(0, PTS_WIN_BASE - PTS_WIN_PER_POUR * moves)
    return sc


def mirror_expert(seed):
    d = mirror_deal(seed)
    final = replay(d["amounts"], d["sol"])
    return {
        "seed": to_int32(seed),
        "score": score_of(final, d["e0"], len(d["sol"]),
                          d["t1"], d["v1"], d["t2"], d["v2"]),
        "moves": len(d["sol"]),
        "budget": d["budget"],
        "solved": True,
        "amounts0": list(d["amounts"]),
        "targets": [[d["t1"], d["v1"]], [d["t2"], d["v2"]]],
        "pours": [list(p) for p in d["sol"]],
        "e0": d["e0"],
        "final": final,
        "attempts": d["attempts"],
    }


def greedy_run(seed):
    """Section 1.8 greedy: legal pour minimizing (errorAfter, -t, s, d)."""
    d = mirror_deal(seed)
    st = list(d["amounts"])
    moves = 0
    while moves < d["budget"]:
        if exact_of(st, d["t1"], d["v1"], d["t2"], d["v2"]) == 2:
            break
        best = None
        for (s, dd) in PAIRS:
            res = apply_pour(st, s, dd)
            if res is None:
                continue
            ns, t = res
            key = (error_of(ns, d["t1"], d["v1"], d["t2"], d["v2"]),
                   -t, s, dd)
            if best is None or key < best[0]:
                best = (key, ns)
        if best is None:
            break
        st = best[1]
        moves += 1
    return {"score": score_of(st, d["e0"], moves, d["t1"], d["v1"],
                              d["t2"], d["v2"]),
            "win": exact_of(st, d["t1"], d["v1"], d["t2"], d["v2"]) == 2,
            "moves": moves}


def random_run(seed):
    """Section 1.8 random: uniform legal pour via mulberry32(seed+1000003)."""
    d = mirror_deal(seed)
    r = rng32(to_int32(seed + 1000003))
    st = list(d["amounts"])
    moves = 0
    while moves < d["budget"]:
        if exact_of(st, d["t1"], d["v1"], d["t2"], d["v2"]) == 2:
            break
        legal = []
        for (s, dd) in PAIRS:
            res = apply_pour(st, s, dd)
            if res is not None:
                legal.append(((s, dd), res[0]))
        if not legal:
            break
        idx = int(math.floor(r() * len(legal)))
        if idx > len(legal) - 1:
            idx = len(legal) - 1
        st = legal[idx][1]
        moves += 1
    return {"score": score_of(st, d["e0"], moves, d["t1"], d["v1"],
                              d["t2"], d["v2"]),
            "win": exact_of(st, d["t1"], d["v1"], d["t2"], d["v2"]) == 2,
            "moves": moves}


def replay_check(seed, pours):
    """Replay a hard-coded sequence through the mirror deal."""
    d = mirror_deal(seed)
    final = replay(d["amounts"], pours)
    return {
        "score": score_of(final, d["e0"], len(pours), d["t1"], d["v1"],
                          d["t2"], d["v2"]),
        "exact": exact_of(final, d["t1"], d["v1"], d["t2"], d["v2"]),
        "moves": len(pours),
        "budget": d["budget"],
        "amounts0": list(d["amounts"]),
        "targets": [[d["t1"], d["v1"]], [d["t2"], d["v2"]]],
        "final": final,
    }


# --- leg: static (game file contract) ---------------------------------

def _find_block(text, name):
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


def leg_static(webdir):
    fails = []

    def fail(msg):
        fails.append(msg)
        say("FAIL static: %s" % msg)

    game_path = Path(webdir) / "games" / "sluice.html"
    text = ""
    if not game_path.is_file():
        fail("missing website/games/sluice.html")
    else:
        try:
            text = game_path.read_text()
        except Exception as exc:
            fail("cannot read sluice.html: %s" % exc)
    if text:
        # single self-contained file
        scripts = re.findall(r"<script\b[^>]*>", text, re.I)
        jsonld = [s for s in scripts
                  if re.search(r"type\s*=\s*[\"']application/ld\+json[\"']",
                               s, re.I)]
        if len(scripts) - len(jsonld) != 1:
            fail("want exactly one <script> block, found %d"
                 % (len(scripts) - len(jsonld)))
        if re.search(r"<script\b[^>]*\bsrc\s*=", text, re.I):
            fail("external script src: not single-file")
        if re.search(r"<link\b[^>]*rel\s*=\s*[\"']stylesheet[\"']",
                     text, re.I):
            fail("external stylesheet link: not single-file")
        if re.search(r"@import\b", text):
            fail("@import: not single-file")
        if re.search(r"@font-face\b", text):
            fail("@font-face: not single-file")
        # zero network tokens in game code
        low = HEAD_METADATA_RE.sub("", text).lower()
        for tok in BANNED_NETWORK_TOKENS:
            if tok in low:
                fail("banned network token present: %r" % tok)
        for pat, label in BANNED_NETWORK_RES:
            if re.search(pat, text, re.I):
                fail("banned network pattern present: %r" % label)
        # no inline handler attributes
        if re.search(r"<[a-zA-Z][^>]*\son[a-z]+\s*=", text, re.I):
            fail("inline handler attribute present")
        # exactly one CONFIG with the 14 keys
        cfg = _find_block(text, "CONFIG")
        if cfg is None:
            fail("CONFIG block not found")
        else:
            parsed = _parse_block_numbers(cfg)
            if set(parsed) != set(CONFIG_DEFAULTS):
                fail("CONFIG numeric keys %s != contract 13"
                     % sorted(set(parsed) ^ set(CONFIG_DEFAULTS)))
            for name, want in CONFIG_DEFAULTS.items():
                if parsed.get(name) != want:
                    fail("CONFIG %s = %r, want %r"
                         % (name, parsed.get(name), want))
            if not re.search(r"BEST_KEY\s*:\s*['\"]" + re.escape(BEST_KEY)
                             + r"['\"]", cfg):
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
                fail("CONFIG_MIN/MAX key sets != the 13 numeric keys")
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
            if "BEST_KEY" in mn or "BEST_KEY" in mx:
                fail("BEST_KEY present in CONFIG_MIN/CONFIG_MAX")
        # canonical mulberry32 (the four load-bearing lines)
        for needle in ("a |= 0; a = a + 0x6D2B79F5 | 0;",
                       "Math.imul(a ^ a >>> 15, 1 | a)",
                       "Math.imul(t ^ t >>> 7, 61 | t) ^ t",
                       "((t ^ t >>> 14) >>> 0) / 4294967296"):
            if needle not in text:
                fail("mulberry32 canonical line absent: %r" % needle)
        # probe: window.__sluice with the 11 members at version 1
        pm = re.search(r"window\.__sluice\s*=\s*\{", text)
        if not pm:
            fail("window.__sluice probe block absent")
        else:
            depth, i = 0, pm.end() - 1
            body = None
            while i < len(text):
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                    if depth == 0:
                        body = text[pm.end():i]
                        break
                i += 1
            if body is None:
                fail("window.__sluice probe block unterminated")
            else:
                if not re.search(r"\bversion\s*:\s*1\b", body):
                    fail("probe version != 1")
                for member in PROBE_MEMBERS:
                    if not re.search(r"\b%s\s*:" % re.escape(member), body):
                        fail("probe member %r absent" % member)
        # storage: only flambeee-sluice-best may reach localStorage
        stor = re.findall(
            r"(?:localStorage|sessionStorage)\s*\.\s*"
            r"(?:getItem|setItem|removeItem)\s*\(\s*"
            r"('[^']*'|\"[^\"]*\"|[\w$.]+)", text)
        bad_keys = []
        for arg in stor:
            a = arg.strip()
            if re.match(r"^['\"](.*)['\"]$", a):
                if a[1:-1] != BEST_KEY:
                    bad_keys.append("literal:" + a[1:-1])
            elif re.match(r"^[\w$.]+\.BEST_KEY$", a) or a == "BEST_KEY":
                pass
            else:
                bad_keys.append("non-literal:" + a)
        if bad_keys:
            fail("storage keys beyond %s: %s"
                 % (BEST_KEY, sorted(set(bad_keys))))
        if "localStorage" not in text:
            fail("no localStorage best-key access at all")
        if BEST_KEY not in text:
            fail("storage key %r absent" % BEST_KEY)
        for tok in BANNED_STORAGE_TOKENS:
            if tok in low:
                fail("banned storage token present: %r" % tok)
        # section 1.5 copy byte-for-byte, zero em dashes
        if "\u2014" in text:
            fail("em dash present")
        for needle, label in COPY_NEEDLES:
            if needle not in text:
                fail("copy absent (%s): %r" % (label, needle))
    if fails:
        record("static", "FAIL", "; ".join(fails[:8]))
        say("CHECK static: FAIL (%d findings)" % len(fails))
        return False
    record("static", "PASS",
           "single self-contained file, zero network tokens, no inline "
           "handlers, CONFIG 13 numeric + BEST_KEY at contract defaults "
           "with exact bounds, canonical mulberry32, one storage key, "
           "section 1.5 copy exact with zero em dashes, probe 11 members "
           "at version 1")
    say("CHECK static: PASS self-contained/tokens/handlers/CONFIG/bounds/"
        "rng/storage/copy/probe")
    return True


def leg_surface(webdir):
    """Story 251 surface: read here, owned there."""
    fails = []

    def fail(msg):
        fails.append(msg)
        say("FAIL static-surface: %s" % msg)

    try:
        hub = (Path(webdir) / "index.html").read_text()
    except Exception as exc:
        fail("cannot read index.html: %s" % exc)
        hub = ""
    if hub:
        gm = re.search(r'id="games"(.*?)id="apps"', hub, re.S)
        games_html = gm.group(1) if gm else hub
        names = re.findall(r'<div class="game-name">([^<]*)</div>',
                           games_html)
        if len(names) != 22:
            fail("#games card count %d != 22" % len(names))
        if not names or "FULCRUM" not in names or names[names.index("FULCRUM") - 1] != "SLUICE":
            fail("FULCRUM is not immediately after SLUICE (%r)"
                 % (names[-1] if names else None,))
        if "STOW" in names and names[names.index("STOW") + 1:][:1] \
                != ["SLUICE"]:
            fail("SLUICE card not immediately after STOW")
        if CARD_NAME not in games_html:
            fail("SLUICE card name row absent")
        ci = games_html.find("assets/game-sluice.png")
        if ci < 0:
            fail("SLUICE card image absent")
        else:
            start = games_html.rfind('<div class="game-card">', 0, ci)
            end = games_html.find('<div class="game-card">', ci)
            card = games_html[start:end if end > 0 else len(games_html)]
            for needle, label in ((CARD_DESC, "card desc"),
                                  (CARD_ALT, "card alt"),
                                  ("games/sluice.html", "card Play href"),
                                  (">Play<", "card Play text")):
                if needle not in card:
                    fail("hub card %s absent" % label)
            if len(CARD_DESC) != 100:
                fail("contract desc length note: len(CARD_DESC)=%d"
                     % len(CARD_DESC))
        if HERO_TWENTY_TWO not in hub:
            fail("hero line not Twenty-two")
        if HERO_TWENTY_ONE in hub:
            fail("hero line still Twenty-one")
    png = Path(webdir) / "assets" / "game-sluice.png"
    if not png.is_file():
        fail("missing website/assets/game-sluice.png")
    else:
        ihdr = _png_ihdr(png)
        if ihdr != (1280, 800):
            fail("game-sluice.png IHDR %r != (1280, 800)" % (ihdr,))
    try:
        sw = (Path(webdir) / "sw.js").read_text()
    except Exception as exc:
        fail("cannot read sw.js: %s" % exc)
        sw = ""
    if sw:
        m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw)
        if not m or int(m.group(1)) != 62:
            fail("CACHE_VERSION != 62 (got %s)"
                 % (m.group(1) if m else None))
        if len(re.findall(r"CACHE_VERSION\s*=", sw)) != 1:
            fail("CACHE_VERSION not on exactly one line")
        pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw, re.S)
        entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
        if len(entries) != 35:
            fail("precache count %d != 35" % len(entries))
        if "./games/sluice.html" not in entries:
            fail("precache missing './games/sluice.html'")
        elif "./games/stow.html" in entries and \
                entries.index("./games/sluice.html") != \
                entries.index("./games/stow.html") + 1:
            fail("sluice precache entry not immediately after stow")
        if "./assets/game-sluice.png" in entries:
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
        lines = smap.splitlines()
        sluice_line = ("<url><loc>https://flambeee.com/games/sluice.html"
                       "</loc></url>")
        if sluice_line not in smap:
            fail("sitemap sluice loc absent")
        else:
            si = next((i for i, ln in enumerate(lines)
                       if "games/stow.html" in ln), None)
            if si is None or si + 1 >= len(lines) \
                    or "games/sluice.html" not in lines[si + 1]:
                fail("sitemap sluice loc not immediately after stow")
    if fails:
        record("static-surface", "FAIL", "; ".join(fails[:8]))
        say("CHECK static-surface: FAIL (%d findings)" % len(fails))
        return False
    record("static-surface", "PASS",
           "22 cards FULCRUM after SLUICE with exact copy, hero "
           "twenty-two, capture 1280x800, cache 62, precache 35 "
           "after stow, sitemap 29 after stow")
    say("CHECK static-surface: PASS 22 cards/hero/capture/cache 62/"
        "precache 35/sitemap 29")
    return True


# --- leg: balance (mirror only, seeds 1..2000) ------------------------

def leg_balance():
    scores = {"expert": [], "greedy": [], "random": []}
    wins = {"expert": 0, "greedy": 0, "random": 0}
    lens = []
    max_att = 0
    e0_ok = len_ok = 0
    for s in range(1, 2001):
        e = mirror_expert(s)
        scores["expert"].append(e["score"])
        wins["expert"] += 1 if e["score"] > 0 and e["moves"] > 0 else 0
        lens.append(e["moves"])
        max_att = max(max_att, e["attempts"])
        if e["e0"] >= 4:
            e0_ok += 1
        if SOL_MIN <= e["moves"] <= SOL_MAX:
            len_ok += 1
        g = greedy_run(s)
        scores["greedy"].append(g["score"])
        wins["greedy"] += 1 if g["win"] else 0
        r = random_run(s)
        scores["random"].append(r["score"])
        wins["random"] += 1 if r["win"] else 0

    def rate(p):
        return wins[p] / 2000.0

    def mean(p):
        return sum(scores[p]) / 2000.0

    def med(p):
        return float(statistics.median(scores[p]))

    def sd(p):
        return statistics.pstdev(scores[p])

    gap = mean("expert") - mean("greedy")
    gates = [
        ("expert win equals 1.000", abs(rate("expert") - 1.0) < 1e-9,
         "%.3f" % rate("expert")),
        ("expert mean >= 480", mean("expert") >= 480,
         "%.1f" % mean("expert")),
        ("expert median >= 500", med("expert") >= 500,
         "%.1f" % med("expert")),
        ("expert min >= 250", min(scores["expert"]) >= 250,
         "%d" % min(scores["expert"])),
        ("solution length in [4,10] 2000/2000", len_ok == 2000,
         "%d/2000" % len_ok),
        ("E0 >= 4 on 2000/2000", e0_ok == 2000, "%d/2000" % e0_ok),
        ("greedy win <= 0.10", rate("greedy") <= 0.10,
         "%.3f" % rate("greedy")),
        ("greedy mean <= 150", mean("greedy") <= 150,
         "%.1f" % mean("greedy")),
        ("random win <= 0.10", rate("random") <= 0.10,
         "%.3f" % rate("random")),
        ("random mean <= 80", mean("random") <= 80,
         "%.1f" % mean("random")),
        ("expert mean - greedy mean >= 350", gap >= 350, "%.1f" % gap),
        ("expert > greedy > random mean",
         mean("expert") > mean("greedy") > mean("random"),
         "%.1f > %.1f > %.1f" % (mean("expert"), mean("greedy"),
                                 mean("random"))),
        ("generation attempts <= 400 every seed", max_att <= 400,
         "max %d" % max_att),
        # contract ties: section 1.8 measured values, means to 0.1,
        # rates to 0.001 (a disagreement beyond rounding means the
        # mirror is wrong, section 1.8 closing paragraph).
        ("tie expert mean 539.6", round(mean("expert"), 1) == 539.6,
         "%.1f" % mean("expert")),
        ("tie expert median 540 / min 440 / max 670",
         med("expert") == 540 and min(scores["expert"]) == 440
         and max(scores["expert"]) == 670,
         "%d/%d/%d" % (med("expert"), min(scores["expert"]),
                       max(scores["expert"]))),
        ("tie expert sd 45.9", round(sd("expert"), 1) == 45.9,
         "%.1f" % sd("expert")),
        ("tie greedy win 0.009 / mean 60.2 / median 40",
         round(rate("greedy"), 3) == 0.009
         and round(mean("greedy"), 1) == 60.2 and med("greedy") == 40,
         "%.3f / %.1f / %d" % (rate("greedy"), mean("greedy"),
                               med("greedy"))),
        ("tie greedy sd 74.5 / max 640",
         round(sd("greedy"), 1) == 74.5
         and max(scores["greedy"]) == 640,
         "%.1f / %d" % (sd("greedy"), max(scores["greedy"]))),
        ("tie random win 0.013 / mean 27.6 / median 0",
         round(rate("random"), 3) == 0.013
         and round(mean("random"), 1) == 27.6 and med("random") == 0,
         "%.3f / %.1f / %d" % (rate("random"), mean("random"),
                               med("random"))),
        ("tie random sd 72.4 / max 640",
         round(sd("random"), 1) == 72.4
         and max(scores["random"]) == 640,
         "%.1f / %d" % (sd("random"), max(scores["random"]))),
        ("tie expert-greedy gap 479.4", round(gap, 1) == 479.4,
         "%.1f" % gap),
        ("tie solution length mean 6.76 / max 10 / attempts 36",
         round(sum(lens) / 2000.0, 2) == 6.76 and max(lens) == 10
         and max_att == 36,
         "%.2f / %d / %d" % (sum(lens) / 2000.0, max(lens), max_att)),
    ]
    bad = ["%s (got %s)" % (n, g) for n, ok, g in gates if not ok]
    detail = ("seeds 1..2000: expert win %.3f mean %.1f median %d min %d "
              "max %d sd %.1f; greedy win %.3f mean %.1f; random win "
              "%.3f mean %.1f; gap %.1f; sol len mean %.2f max %d; "
              "attempts max %d; gates %d/%d"
              % (rate("expert"), mean("expert"), med("expert"),
                 min(scores["expert"]), max(scores["expert"]),
                 sd("expert"), rate("greedy"), mean("greedy"),
                 rate("random"), mean("random"), gap,
                 sum(lens) / 2000.0, max(lens), max_att,
                 sum(1 for _n, ok, _g in gates if ok), len(gates)))
    if bad:
        record("balance", "FAIL", detail + " || " + "; ".join(bad))
        say("CHECK balance: FAIL %s || %s" % (detail, "; ".join(bad)))
        return False
    record("balance", "PASS", detail)
    say("CHECK balance: PASS %s" % detail)
    return True


# --- server (preflight bind; a stranger-held port refuses, never kills)-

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
    import urllib.error
    import urllib.request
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


# --- browser helpers ---------------------------------------------------

JS_SNAP = """(function () {
  var p = window.__sluice;
  if (!p) return null;
  return { state: p.state(), amounts: p.amounts(), targets: p.targets(),
           selected: p.selected(), poursLeft: p.poursLeft(),
           moves: p.moves(), best: p.best() };
})()"""

JS_STATE = """(function () {
  var p = window.__sluice;
  return p ? p.state() : null;
})()"""

JS_EXPERT = """(function (seed) {
  var p = window.__sluice;
  if (!p || !p.expert) return null;
  return p.expert(seed);
})"""

JS_BOUNDS = """(function () {
  var p = window.__sluice;
  if (!p || !p.bounds) return null;
  try { return p.bounds(); } catch (e) { return null; }
})"""

JS_PROBE_MEMBERS = """(function () {
  var p = window.__sluice;
  if (!p) return null;
  var out = {};
  for (var k in p) { if (Object.prototype.hasOwnProperty.call(p, k))
    out[k] = (k === 'version') ? p.version : 'fn'; }
  return out;
})()"""

JS_OVERFLOW = """(function () {
  return { sw: document.documentElement.scrollWidth,
           iw: window.innerWidth, sy: window.scrollY };
})()"""

JS_TEXT = """(function () {
  return (document.body && document.body.innerText) || '';
})()"""

JS_FIND_BUTTON = """(function (a) {
  var pat = a, flags = 'i';
  if (Array.isArray(a)) { pat = a[0]; flags = a[1] || 'i'; }
  else if (a && typeof a === 'object') { pat = a.pat;
    flags = a.flags || 'i'; }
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

JS_JUG_RECT = """(function (a) {
  var i = a.i, cap = a.cap;
  function rect(el) {
    var r = el.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) return null;
    return { x: r.x + r.width / 2, y: r.y + r.height / 2,
             w: r.width, h: r.height, area: r.width * r.height,
             tag: el.tagName, cls: String(el.className || '') };
  }
  // The declared control for this jug wins outright (data-jug is the
  // tappable button; never fall through to inner label spans).
  var direct = document.querySelector('[data-jug="' + i + '"]') ||
    document.querySelector('[data-jug="' + (i + 1) + '"]') ||
    document.querySelector('[data-index="' + i + '"]') ||
    document.querySelector('[data-jug-index="' + i + '"]');
  if (direct) {
    var dr = rect(direct);
    if (dr) return dr;
  }
  // Fallback: smallest jug-ish element carrying this jug's capacity
  // label (scoped so a sibling jug's label can never match).
  var needle = 'cap ' + cap, best = null;
  var all = document.querySelectorAll('body *');
  for (var k = 0; k < all.length; k++) {
    var el = all[k];
    if ((el.textContent || '').indexOf(needle) < 0) continue;
    var cls = String(el.className || '') + ' ' + String(el.id || '');
    if (!/jug/i.test(cls) && !el.hasAttribute('data-jug')) continue;
    var rr = rect(el);
    if (rr && (!best || rr.area < best.area)) best = rr;
  }
  if (best) return best;
  for (var k = 0; k < all.length; k++) {
    if ((all[k].textContent || '').indexOf(needle) < 0) continue;
    var rr2 = rect(all[k]);
    if (rr2 && (!best || rr2.area < best.area)) best = rr2;
  }
  return best;
})"""

JS_CHROME = """(function (a) {
  var caps = a.caps, floor = 44;
  var out = { buttons: [], small: [], clipped: [], jugs: {} };
  function rectOf(el) {
    var r = el.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) return null;
    return { x: r.x + r.width / 2, y: r.y + r.height / 2,
             w: r.width, h: r.height, area: r.width * r.height };
  }
  function jugRect(i) {
    var direct = document.querySelector('[data-jug="' + i + '"]') ||
      document.querySelector('[data-jug="' + (i + 1) + '"]') ||
      document.querySelector('[data-index="' + i + '"]') ||
      document.querySelector('[data-jug-index="' + i + '"]');
    if (direct) {
      var dr = rectOf(direct);
      if (dr) return dr;
    }
    var needle = 'cap ' + caps[i], best = null;
    var all = document.querySelectorAll('body *');
    for (var k = 0; k < all.length; k++) {
      var el = all[k];
      if ((el.textContent || '').indexOf(needle) < 0) continue;
      var cls = String(el.className || '') + ' ' + String(el.id || '');
      if (!/jug/i.test(cls) && !el.hasAttribute('data-jug')) continue;
      var rr = rectOf(el);
      if (rr && (!best || rr.area < best.area)) best = rr;
    }
    return best;
  }
  function note(text, r) {
    var iw = window.innerWidth;
    if (Math.min(r.w, r.h) < floor)
      out.small.push({ text: text, w: r.w, h: r.h });
    if (r.x < 0 || r.x + r.w > iw + 0.5)
      out.clipped.push({ text: text, x: r.x, w: r.w, iw: iw });
  }
  var els = document.querySelectorAll('button');
  for (var k = 0; k < els.length; k++) {
    var b = els[k], r = b.getBoundingClientRect();
    var vis = !b.disabled && r.width > 0 && r.height > 0 &&
      b.offsetParent !== null;
    if (!vis) continue;
    var t = ((b.innerText || b.textContent) || '').trim().slice(0, 24);
    out.buttons.push({ text: t, w: r.width, h: r.height });
    note(t, { x: r.x, w: r.width, h: r.height });
  }
  for (var i = 0; i < caps.length; i++) {
    var jr = jugRect(i);
    if (!jr) { out.jugs[i] = null; continue; }
    out.jugs[i] = { w: jr.w, h: jr.h, x: jr.x };
    note('jug' + (i + 1), { x: jr.x - jr.w / 2, w: jr.w, h: jr.h });
  }
  return out;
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


def snap(page):
    return page.evaluate(JS_SNAP)


def find_btn(page, pat):
    return page.evaluate(JS_FIND_BUTTON, pat)


def tap_at(page, cdp, x, y, touch, fast=False):
    if touch:
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": x, "y": y, "id": 1}]})
        time.sleep(0.02 if fast else 0.05)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd", "touchPoints": []})
        time.sleep(0.05 if fast else 0.15)
    else:
        page.mouse.click(x, y)
        time.sleep(0.05 if fast else 0.15)


def press_label(page, cdp, touch, label, fast=False):
    b = find_btn(page, label)
    if not b:
        raise RuntimeError("button %r not found" % label)
    tap_at(page, cdp, b["x"], b["y"], touch, fast=fast)
    return b


def tap_jug(page, cdp, touch, i, caps, fast=False):
    r = page.evaluate(JS_JUG_RECT, {"i": i, "cap": caps[i]})
    if not r:
        raise RuntimeError("jug %d rect not found" % i)
    tap_at(page, cdp, r["x"], r["y"], touch, fast=fast)
    return r


def overflow_px(page):
    d = page.evaluate(JS_OVERFLOW)
    return d["sw"] - d["iw"], d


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
        return True, "maxTouchPoints=%s, has_touch=True" % mt
    return False, "maxTouchPoints=%r, want > 0" % (mt,)


def goto_seed(page, base_url, seed):
    page.goto(base_url + "/games/sluice.html?seed=%d" % seed,
              wait_until="load", timeout=20000)
    time.sleep(0.3)


def start_run(page, cdp, touch, base_url, seed):
    goto_seed(page, base_url, seed)
    if not wait_state(page, "TITLE", 10.0):
        raise RuntimeError("did not land on TITLE (state=%s)"
                           % page.evaluate(JS_STATE))
    press_label(page, cdp, touch, "START")
    if not wait_state(page, "RUN", 10.0):
        raise RuntimeError("START never entered RUN")


def pour_once(page, cdp, touch, s, d, caps, want_amounts=None):
    """Pick jug s by tap, tap the pour button, verify the transfer."""
    tap_jug(page, cdp, touch, s, caps)
    st = snap(page)
    if st is None or st["selected"] != s:
        raise RuntimeError("pick jug %d not selected (selected=%r)"
                           % (s, st and st.get("selected")))
    label = "POUR LEFT" if d == s - 1 else "POUR RIGHT"
    before = st["amounts"]
    press_label(page, cdp, touch, label)
    time.sleep(0.2)
    st2 = snap(page)
    if st2 is None:
        raise RuntimeError("probe lost after pour")
    if want_amounts is not None and st2["amounts"] != want_amounts:
        raise RuntimeError("amounts %r != expected %r after pour (%d->%d)"
                           % (st2["amounts"], want_amounts, s, d))
    if st2["amounts"] == before:
        raise RuntimeError("pour (%d->%d) moved nothing (amounts %r)"
                           % (s, d, before))
    return st2


def drive_pours(page, cdp, touch, pours, caps, trace, moves_offset=0):
    """Execute pours; trace[i] is the amounts tuple after pour i-1.

    moves_offset counts pours already executed in this run before the
    first entry of `pours` (used when a leg pre-pours for its own
    assertions).
    """
    for i, (s, d) in enumerate(pours):
        st = pour_once(page, cdp, touch, s, d, caps, trace[i + 1])
        if st["moves"] != moves_offset + i + 1:
            raise RuntimeError("moves %r != %d after pour %d"
                               % (st["moves"], moves_offset + i + 1,
                                  i + 1))
    return snap(page)


def body_text(page):
    return page.evaluate(JS_TEXT)


def chrome_check(page, caps, label, need_jugs=True):
    out = page.evaluate(JS_CHROME, {"caps": caps})
    probs = []
    if out["small"]:
        probs.append("%s controls under 44px: %s"
                     % (label, out["small"][:4]))
    if out["clipped"]:
        probs.append("%s controls clipped: %s" % (label,
                                                  out["clipped"][:4]))
    if need_jugs:
        missing = [i for i in range(4) if not out["jugs"].get(str(i))
                   and not out["jugs"].get(i)]
        if missing:
            probs.append("%s jugs not found: %s" % (label, missing))
    if probs:
        raise RuntimeError("; ".join(probs))
    return ("%d visible buttons + 4 jugs >= 44px, none clipped"
            % len(out["buttons"]))


def expect_text(page, needle, label):
    txt = body_text(page)
    if needle not in txt:
        raise RuntimeError("%s missing %r in page text" % (label, needle))
    return txt


# --- leg: mirror (page probe vs mirror) --------------------------------

def _norm_page_expert(vec, seed):
    if not isinstance(vec, dict):
        return None, "expert() did not return an object"
    for key in ("seed", "score", "moves", "budget", "solved",
                "amounts0", "targets", "pours"):
        if key not in vec:
            return None, "expert vector missing %r (keys=%s)" \
                % (key, sorted(vec.keys()))
    try:
        norm = {
            "seed": int(vec["seed"]),
            "score": int(vec["score"]),
            "moves": int(vec["moves"]),
            "budget": int(vec["budget"]),
            "solved": bool(vec["solved"]),
            "amounts0": [int(x) for x in vec["amounts0"]],
            "targets": [[int(a), int(b)] for a, b in vec["targets"]],
            "pours": [[int(a), int(b)] for a, b in vec["pours"]],
        }
    except Exception as exc:
        return None, "expert vector not int-shaped: %s" % exc
    if norm["seed"] != seed:
        return None, "seed %r != %d" % (norm["seed"], seed)
    return norm, ""


def compare_page_expert(vec, seed):
    norm, note = _norm_page_expert(vec, seed)
    if norm is None:
        return False, note
    want = mirror_expert(seed)
    probs = []
    for key in ("score", "moves", "budget", "solved", "amounts0",
                "targets", "pours"):
        if norm[key] != want[key]:
            probs.append("%s %r != mirror %r"
                         % (key, norm[key], want[key]))
    if probs:
        return False, "; ".join(probs)
    return True, ("score %d moves %d budget %d, amounts0 %s, %d pours "
                  "exact" % (want["score"], want["moves"], want["budget"],
                             want["amounts0"], len(want["pours"])))


def leg_mirror(browser, base_url, deadline):
    # probe shape, config and bounds
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        probs = []
        mem = page.evaluate(JS_PROBE_MEMBERS)
        if mem is None:
            raise RuntimeError("window.__sluice absent")
        if set(mem) != set(PROBE_MEMBERS):
            probs.append("probe members %s != contract 11"
                         % sorted(mem))
        if mem.get("version") != 1:
            probs.append("probe version %r != 1" % mem.get("version"))
        b = page.evaluate(JS_BOUNDS)
        if not isinstance(b, dict) or "config" not in b \
                or "min" not in b or "max" not in b:
            raise RuntimeError("probe bounds() missing or misshapen "
                               "(want {config, min, max} GAVEL/STOW "
                               "shape)")
        cfg, mn, mx = b["config"], b["min"], b["max"]
        if set(cfg) != set(CONFIG_KEYS):
            probs.append("config keys %s != 14 contract keys"
                         % sorted(cfg))
        for name, want in CONFIG_DEFAULTS.items():
            if cfg.get(name) != want:
                probs.append("config %s %r != %r"
                             % (name, cfg.get(name), want))
        for name, want in CONFIG_DEFAULTS.items():
            lo = mn.get(name)
            hi = mx.get(name)
            if lo is None or hi is None or not (lo <= want <= hi):
                probs.append("bounds %s [%r, %r] excludes default %r"
                             % (name, lo, hi, want))
        if cfg.get("BEST_KEY") != BEST_KEY:
            probs.append("config BEST_KEY %r != %r"
                         % (cfg.get("BEST_KEY"), BEST_KEY))
        if set(mn) != set(CONFIG_DEFAULTS) or set(mx) != set(CONFIG_DEFAULTS):
            probs.append("min/max key sets != the 13 numeric keys")
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("11 probe members at version 1, config 14 keys at "
                  "contract defaults, bounds contain every default")
        record("mirror-bounds", "PASS", detail)
        say("CHECK mirror-bounds: PASS %s" % detail)
    except Exception as exc:
        record("mirror-bounds", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK mirror-bounds: FAIL %s" % exc)
        return False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if time.time() > deadline:
        return False

    # pinned vectors through the page probe
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        details, bad = [], []
        for seed, want in sorted(PINNED_VECTORS.items()):
            vec = page.evaluate(JS_EXPERT, seed)
            good, note = compare_page_expert(vec, seed)
            if not good:
                bad.append("seed %d: %s" % (seed, note))
                continue
            norm, _n = _norm_page_expert(vec, seed)
            final = replay(want["amounts0"], want["pours"])
            if final != want["final"]:
                bad.append("seed %d: pinned final %r unreachable by "
                           "replaying pinned pours (got %r)"
                           % (seed, want["final"], final))
                continue
            if norm["pours"] != want["pours"] \
                    or norm["amounts0"] != want["amounts0"] \
                    or norm["targets"] != want["targets"] \
                    or norm["score"] != want["score"] \
                    or norm["moves"] != want["moves"] \
                    or norm["budget"] != want["budget"] \
                    or norm["solved"] is not True:
                bad.append("seed %d: page fields != section 1.9 pin"
                           % seed)
                continue
            details.append("seed %d score %d moves %d budget %d final %s"
                           % (seed, want["score"], want["moves"],
                              want["budget"], final))
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = ("pins exact through the page probe (" +
                  "; ".join(details) + ")")
        record("mirror-pins", "PASS", detail)
        say("CHECK mirror-pins: PASS %s" % detail)
    except Exception as exc:
        record("mirror-pins", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK mirror-pins: FAIL %s" % exc)
        return False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if time.time() > deadline:
        return False

    # field-by-field equality, seeds 1..200
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        bad = []
        for seed in range(1, 201):
            vec = page.evaluate(JS_EXPERT, seed)
            good, note = compare_page_expert(vec, seed)
            if not good:
                bad.append("seed %d: %s" % (seed, note))
                if len(bad) >= 3:
                    break
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = ("page expert(seed) equals mirror bit-exact for seeds "
                  "1..200 (integers, budgets, scores, pour lists)")
        record("mirror-equality", "PASS", detail)
        say("CHECK mirror-equality: PASS %s" % detail)
        return True
    except Exception as exc:
        record("mirror-equality", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK mirror-equality: FAIL %s" % exc)
        return False
    finally:
        try:
            bctx.close()
        except Exception:
            pass


# --- browser legs ------------------------------------------------------

def _run_leg(name, fn):
    try:
        detail = fn()
        record(name, "PASS", detail)
        say("CHECK %s: PASS %s" % (name, detail))
        return True
    except Exception as exc:
        import traceback
        tb = traceback.format_exc().strip().splitlines()
        where = next((l.strip() for l in reversed(tb)
                      if l.strip().startswith('File "')), "")
        record(name, "FAIL", "%s: %s (%s)" % (type(exc).__name__, exc,
                                              where))
        say("CHECK %s: FAIL %s (%s)" % (name, exc, where))
        return False


def leg_play_1280_win(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 42)
            want = PINNED_VECTORS[42]
            trace = [list(want["amounts0"])]
            st = list(want["amounts0"])
            for (s, d) in want["pours"]:
                res = apply_pour(st, s, d)
                st = res[0]
                trace.append(list(st))
            snap0 = snap(page)
            if snap0["amounts"] != want["amounts0"]:
                raise RuntimeError("dealt amounts %r != pin %r"
                                   % (snap0["amounts"],
                                      want["amounts0"]))
            if snap0["targets"] != want["targets"]:
                raise RuntimeError("targets %r != pin %r"
                                   % (snap0["targets"],
                                      want["targets"]))
            if snap0["poursLeft"] != want["budget"]:
                raise RuntimeError("poursLeft %r != budget %d"
                                   % (snap0["poursLeft"],
                                      want["budget"]))
            drive_pours(page, None, False, want["pours"], CAPS, trace)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("pours never reached END")
            stf = snap(page)
            if stf["moves"] != 8 or stf["poursLeft"] != 4:
                raise RuntimeError("END moves/poursLeft %r/%r != 8/4"
                                   % (stf["moves"], stf["poursLeft"]))
            txt = expect_text(page, "Both marks hit.", "WIN heading")
            if "Score: 520." not in txt:
                raise RuntimeError("END score line `Score: 520.` absent")
            if "All 8 pours counted." not in txt:
                raise RuntimeError("`All 8 pours counted.` absent")
            if "Moves: 8" not in txt or "Pours left: 4" not in txt:
                raise RuntimeError("HUD Moves 8 / Pours left 4 absent "
                                   "from END text")
            if stf["amounts"] != want["final"]:
                raise RuntimeError("final amounts %r != mirror %r"
                                   % (stf["amounts"], want["final"]))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 42 eight pinned pours by real taps, amounts "
                    "exact after every pour, END `Both marks hit.` "
                    "Score 520, Moves 8, poursLeft 4, final %s, 0 page "
                    "errors" % want["final"])
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-1280-win", body)


def leg_play_375_win(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_A, True)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            ok_t, note = check_touch_context(page)
            if not ok_t:
                raise RuntimeError("touch context missing: " + note)
            cdp = bctx.new_cdp_session(page)
            goto_seed(page, base_url, 42)
            if page.evaluate(JS_STATE) != "TITLE":
                raise RuntimeError("did not land on TITLE at 375x667")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("TITLE overflow %dpx" % px)
            chrome = chrome_check(page, CAPS, "TITLE", need_jugs=False)
            start = find_btn(page, "START")
            if not start:
                raise RuntimeError("START not found at TITLE")
            if min(start["w"], start["h"]) < 44:
                raise RuntimeError("START %rx%r < 44px"
                                   % (start["w"], start["h"]))
            press_label(page, cdp, True, "START")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("touch START never entered RUN")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("RUN overflow %dpx" % px)
            chrome = chrome_check(page, CAPS, "RUN READY")
            want = PINNED_VECTORS[42]
            trace = [list(want["amounts0"])]
            st = list(want["amounts0"])
            for (s, d) in want["pours"]:
                res = apply_pour(st, s, d)
                st = res[0]
                trace.append(list(st))
            for i, (s, d) in enumerate(want["pours"]):
                pour_once(page, cdp, True, s, d, CAPS, trace[i + 1])
                sy = page.evaluate(JS_OVERFLOW)["sy"]
                if sy != 0:
                    raise RuntimeError("scrollY %r != 0 during pour %d"
                                       % (sy, i + 1))
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("pours never reached END at 375")
            txt = expect_text(page, "Score: 520.", "END score")
            if "Both marks hit." not in txt:
                raise RuntimeError("WIN heading absent at 375")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            chrome_end = chrome_check(page, CAPS, "END")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 42 win by real touch taps at 375x667, "
                    "scrollWidth == innerWidth (0px) at TITLE/RUN/END, "
                    "chrome >= 44px (%s; %s), scrollY pinned 0 during "
                    "every tap, 0 page errors" % (chrome, chrome_end))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-375-win", body)


def leg_play_320_lose(browser, base_url, deadline):
    def body():
        mirror = replay_check(LOSE_SEQ_SEED, LOSE_SEQ)
        if mirror["moves"] != mirror["budget"] or mirror["exact"] == 2:
            raise RuntimeError("hard-coded lose sequence does not spend "
                               "the budget inexact (mirror %r)" % mirror)
        bctx = fresh_ctx(browser, VIEWPORT_B, True)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, True, base_url, LOSE_SEQ_SEED)
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("RUN overflow %dpx" % px)
            trace = [list(mirror["amounts0"])]
            st = list(mirror["amounts0"])
            for (s, d) in LOSE_SEQ:
                res = apply_pour(st, s, d)
                st = res[0]
                trace.append(list(st))
            drive_pours(page, cdp, True, LOSE_SEQ, CAPS, trace)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("sequence never reached END at 320")
            stf = snap(page)
            if stf["amounts"] != mirror["final"]:
                raise RuntimeError("final amounts %r != mirror %r"
                                   % (stf["amounts"], mirror["final"]))
            txt = expect_text(page, "Out of pours.", "LOSE heading")
            want_exact_line = ("One mark hit." if mirror["exact"] == 1
                               else "No marks hit.")
            if want_exact_line not in txt:
                raise RuntimeError("exactness line %r absent"
                                   % want_exact_line)
            want_score = "Score: %d." % mirror["score"]
            if want_score not in txt:
                raise RuntimeError("score line %r absent (mirror %d)"
                                   % (want_score, mirror["score"]))
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            chrome = chrome_check(page, CAPS, "END lose")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed %d fixed 12-pour wrong sequence by real touch "
                    "taps at 320x568 ends `Out of pours.` %s %s, final "
                    "matches mirror %s, 0px overflow, chrome >= 44px "
                    "(%s), 0 page errors"
                    % (LOSE_SEQ_SEED, want_exact_line, want_score,
                       mirror["final"], chrome))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-320-lose", body)


def leg_illegal_pours(browser, base_url, deadline):
    def body():
        deal = mirror_deal(ILLEGAL_SEED)
        if 0 not in deal["amounts"]:
            raise RuntimeError("seed %d has no empty jug for the "
                               "zero-transfer case (amounts %r)"
                               % (ILLEGAL_SEED, deal["amounts"]))
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, ILLEGAL_SEED)
            steps = []

            # 1. no-selection pour: `Pick a jug first.`
            before = snap(page)
            press_label(page, None, False, "POUR LEFT")
            time.sleep(0.2)
            after = snap(page)
            txt = body_text(page)
            if "Pick a jug first." not in txt:
                raise RuntimeError("no-selection status `Pick a jug "
                                   "first.` absent")
            if after["amounts"] != before["amounts"] \
                    or after["poursLeft"] != before["poursLeft"] \
                    or after["moves"] != before["moves"]:
                raise RuntimeError("no-selection pour changed state")
            if after["selected"] is not None:
                raise RuntimeError("no-selection pour left selected=%r"
                                   % after["selected"])
            steps.append("no-selection: `Pick a jug first.`, state "
                         "unchanged")

            # 2. path-end pour (jug 1 pour left): `That pour moves
            # nothing.`, selection kept
            before = snap(page)
            tap_jug(page, None, False, 0, CAPS)
            if snap(page)["selected"] != 0:
                raise RuntimeError("pick jug 1 failed")
            press_label(page, None, False, "POUR LEFT")
            time.sleep(0.2)
            after = snap(page)
            txt = body_text(page)
            if "That pour moves nothing." not in txt:
                raise RuntimeError("path-end status `That pour moves "
                                   "nothing.` absent")
            if after["amounts"] != before["amounts"] \
                    or after["poursLeft"] != before["poursLeft"] \
                    or after["moves"] != before["moves"]:
                raise RuntimeError("path-end pour changed state")
            if after["selected"] != 0:
                raise RuntimeError("path-end pour cleared selection "
                                   "(want kept at 0)")
            steps.append("path-end: `That pour moves nothing.`, "
                         "amounts/poursLeft unchanged, selection kept")

            # 3. zero-transfer pour from the empty jug 3 (index 2)
            empty = deal["amounts"].index(0)
            before = snap(page)
            tap_jug(page, None, False, empty, CAPS)
            if snap(page)["selected"] != empty:
                raise RuntimeError("pick empty jug %d failed" % empty)
            label = "POUR LEFT" if empty > 0 else "POUR RIGHT"
            press_label(page, None, False, label)
            time.sleep(0.2)
            after = snap(page)
            txt = body_text(page)
            if "That pour moves nothing." not in txt:
                raise RuntimeError("zero-transfer status `That pour "
                                   "moves nothing.` absent")
            if after["amounts"] != before["amounts"] \
                    or after["poursLeft"] != before["poursLeft"] \
                    or after["moves"] != before["moves"]:
                raise RuntimeError("zero-transfer pour changed state")
            if after["selected"] != empty:
                raise RuntimeError("zero-transfer pour cleared "
                                   "selection")
            steps.append("zero-transfer from empty jug %d: `That pour "
                         "moves nothing.`, state unchanged, selection "
                         "kept" % (empty + 1))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("; ".join(steps) + ", 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("illegal-pours", body)


def _cdp_key(cdp, key, code, vk, repeat=False, sleep=0.02):
    cdp.send("Input.dispatchKeyEvent",
             {"type": "keyDown", "key": key, "code": code,
              "windowsVirtualKeyCode": vk, "autoRepeat": bool(repeat)})
    if sleep:
        time.sleep(sleep)
    cdp.send("Input.dispatchKeyEvent",
             {"type": "keyUp", "key": key, "code": code,
              "windowsVirtualKeyCode": vk})
    if sleep:
        time.sleep(sleep)


KEY_FOR_DIGIT = {"1": ("1", "Digit1", 49), "2": ("2", "Digit2", 50),
                 "3": ("3", "Digit3", 51), "4": ("4", "Digit4", 52)}


def leg_keyboard_parity(browser, base_url, deadline):
    def body():
        want = PINNED_VECTORS[42]
        trace = [list(want["amounts0"])]
        st = list(want["amounts0"])
        for (s, d) in want["pours"]:
            res = apply_pour(st, s, d)
            st = res[0]
            trace.append(list(st))
        notes = []

        # A: full win by keys only
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            goto_seed(page, base_url, 42)
            page.keyboard.press("Space")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("Space on TITLE never entered RUN")
            if snap(page)["amounts"] != want["amounts0"]:
                raise RuntimeError("Space-started deal != seed 42 pin")
            for i, (s, d) in enumerate(want["pours"]):
                page.keyboard.press(str(s + 1))
                if snap(page)["selected"] != s:
                    raise RuntimeError("key %d did not pick jug %d"
                                       % (s + 1, s))
                page.keyboard.press("a" if d == s - 1 else "d")
                time.sleep(0.2)
                st2 = snap(page)
                if st2["amounts"] != trace[i + 1]:
                    raise RuntimeError("amounts %r != %r after key pour "
                                       "%d" % (st2["amounts"],
                                               trace[i + 1], i + 1))
                if st2["moves"] != i + 1:
                    raise RuntimeError("moves %r != %d"
                                       % (st2["moves"], i + 1))
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("key win never reached END")
            stf = snap(page)
            if stf["moves"] != 8 or stf["poursLeft"] != 4:
                raise RuntimeError("key END moves/poursLeft %r/%r"
                                   % (stf["moves"], stf["poursLeft"]))
            txt = expect_text(page, "Both marks hit.", "key WIN")
            if "Score: 520." not in txt:
                raise RuntimeError("key END `Score: 520.` absent")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("keys 1-4/A/D alone win seed 42 (8 pours, "
                         "Score 520, Moves 8, poursLeft 4)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # B: held-key auto-repeat counts once
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 42)
            page.keyboard.press("2")
            if snap(page)["selected"] != 1:
                raise RuntimeError("pick key 2 failed")
            cdp.send("Input.dispatchKeyEvent",
                     {"type": "keyDown", "key": "a", "code": "KeyA",
                      "windowsVirtualKeyCode": 65})
            time.sleep(0.03)
            for _ in range(3):
                cdp.send("Input.dispatchKeyEvent",
                         {"type": "keyDown", "key": "a", "code": "KeyA",
                          "windowsVirtualKeyCode": 65,
                          "autoRepeat": True})
                time.sleep(0.03)
            cdp.send("Input.dispatchKeyEvent",
                     {"type": "keyUp", "key": "a", "code": "KeyA",
                      "windowsVirtualKeyCode": 65})
            time.sleep(0.3)
            # held `a` pours jug 2 left into jug 1: [5,6,5,3] -> [11,0,5,3]
            left1 = list(want["amounts0"])
            res = apply_pour(left1, 1, 0)
            left1 = res[0]
            st2 = snap(page)
            if st2["moves"] != 1:
                raise RuntimeError("held `a` executed %r pours, want 1"
                                   % st2["moves"])
            if st2["amounts"] != left1:
                raise RuntimeError("held `a` amounts %r != %r"
                                   % (st2["amounts"], left1))
            notes.append("held-key auto-repeat on `a` counts exactly "
                         "one pour (moves 1, amounts %s)"
                         % left1)
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # C: UNDO by `u` restores the pre-pour tuple
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            start_run(page, None, False, base_url, 42)
            pre = snap(page)["amounts"]
            page.keyboard.press("2")
            page.keyboard.press("a")
            time.sleep(0.25)
            mid = snap(page)
            if mid["amounts"] == pre:
                raise RuntimeError("control pour did not move")
            page.keyboard.press("u")
            time.sleep(0.25)
            after = snap(page)
            if after["amounts"] != pre:
                raise RuntimeError("undo amounts %r != pre-pour %r"
                                   % (after["amounts"], pre))
            if after["poursLeft"] != mid["poursLeft"] + 1:
                raise RuntimeError("undo poursLeft %r != %r + 1"
                                   % (after["poursLeft"],
                                      mid["poursLeft"]))
            notes.append("key UNDO restores the exact pre-pour tuple "
                         "and refunds the pour")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        return "; ".join(notes)
    return _run_leg("keyboard-parity", body)


def leg_commit_guard(browser, base_url, deadline):
    def body():
        notes = []
        want = PINNED_VECTORS[42]

        # A: two taps on POUR inside ANIM_MS execute exactly one pour
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 42)
            tap_jug(page, cdp, False, 1, CAPS, fast=True)
            b = find_btn(page, "POUR LEFT")
            if not b:
                raise RuntimeError("POUR LEFT not found")
            tap_at(page, cdp, b["x"], b["y"], False, fast=True)
            tap_at(page, cdp, b["x"], b["y"], False, fast=True)
            time.sleep(0.3)
            st = snap(page)
            trace1 = list(want["amounts0"])
            res = apply_pour(trace1, 1, 0)
            trace1 = res[0]
            if st["moves"] != 1 or st["amounts"] != trace1:
                raise RuntimeError("double POUR tap gave moves %r "
                                   "amounts %r, want 1 / %r"
                                   % (st["moves"], st["amounts"],
                                      trace1))
            notes.append("two rapid POUR taps inside ANIM_MS execute "
                         "exactly one pour (moves 1)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # B: pour, re-pick (live), pour again inside the guard: the
        # second pour input is ignored
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 42)
            _cdp_key(cdp, "2", "Digit2", 50)
            _cdp_key(cdp, "a", "KeyA", 65, sleep=0.0)
            _cdp_key(cdp, "1", "Digit1", 49, sleep=0.0)
            _cdp_key(cdp, "d", "KeyD", 68, sleep=0.0)
            time.sleep(0.3)
            st = snap(page)
            trace1 = list(want["amounts0"])
            res = apply_pour(trace1, 1, 0)
            trace1 = res[0]
            if st["moves"] != 1:
                raise RuntimeError("guard window let a second pour "
                                   "through (moves %r)" % st["moves"])
            if st["amounts"] != trace1:
                raise RuntimeError("amounts %r != %r after guarded "
                                   "sequence" % (st["amounts"], trace1))
            if st["selected"] != 0:
                raise RuntimeError("re-pick during guard lost "
                                   "(selected=%r, want 0)"
                                   % st["selected"])
            notes.append("pour then re-pick then pour inside ANIM_MS: "
                         "second pour input ignored (moves 1, "
                         "selection kept at jug 1)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # C: two rapid Again taps from END start exactly one run
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 42)
            want = PINNED_VECTORS[42]
            trace = [list(want["amounts0"])]
            st = list(want["amounts0"])
            for (s, d) in want["pours"]:
                res = apply_pour(st, s, d)
                st = res[0]
                trace.append(list(st))
            drive_pours(page, cdp, False, want["pours"], CAPS, trace)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("replay never reached END")
            b = find_btn(page, "AGAIN")
            if not b:
                raise RuntimeError("AGAIN not found at END")
            tap_at(page, cdp, b["x"], b["y"], False, fast=True)
            tap_at(page, cdp, b["x"], b["y"], False, fast=True)
            time.sleep(0.4)
            st2 = snap(page)
            if st2["state"] != "RUN":
                raise RuntimeError("double AGAIN left state %r"
                                   % st2["state"])
            if st2["moves"] != 0 or st2["amounts"] != want["amounts0"]:
                raise RuntimeError("double AGAIN gave moves %r amounts "
                                   "%r, want 0 / %r"
                                   % (st2["moves"], st2["amounts"],
                                      want["amounts0"]))
            if st2["selected"] is not None:
                raise RuntimeError("AGAIN run not READY "
                                   "(selected=%r)" % st2["selected"])
            notes.append("two rapid Again taps from END start exactly "
                         "one run (RUN, moves 0, deal re-dealt, READY)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        return "; ".join(notes)
    return _run_leg("commit-guard", body)


def leg_persistence(browser, base_url, deadline):
    def body():
        notes = []
        want = PINNED_VECTORS[42]

        # A: fresh profile plus a zero-scoring run keeps no record
        zero = replay_check(ZERO_SEQ_SEED, ZERO_SEQ)
        if zero["score"] != 0 or zero["exact"] != 0:
            raise RuntimeError("hard-coded zero sequence does not score "
                               "0 inexact (mirror %r)" % zero)
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, ZERO_SEQ_SEED)
            if snap(page)["best"] != 0:
                raise RuntimeError("fresh best != 0")
            trace = [list(zero["amounts0"])]
            st = list(zero["amounts0"])
            for (s, d) in ZERO_SEQ:
                res = apply_pour(st, s, d)
                st = res[0]
                trace.append(list(st))
            drive_pours(page, None, False, ZERO_SEQ, CAPS, trace)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("zero-score run never reached END")
            txt = expect_text(page, "Out of pours.", "zero-score LOSE")
            if "No best score yet." not in txt:
                raise RuntimeError("fresh zero-score END best line is "
                                   "not `No best score yet.`")
            if snap(page)["best"] != 0:
                raise RuntimeError("zero-score run stored a record")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("fresh profile + zero-scoring run: END `No "
                         "best score yet.`, best 0, 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # B: stored best below the closing score is replaced at END only
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            page.goto(base_url + "/games/sluice.html?seed=42",
                      wait_until="load", timeout=20000)
            time.sleep(0.3)
            page.evaluate("(function () { try { localStorage.setItem("
                          "'%s', '100'); } catch (e) {} })()" % BEST_KEY)
            page.reload(wait_until="load", timeout=20000)
            time.sleep(0.3)
            if snap(page)["best"] != 100:
                raise RuntimeError("stored 100 not read back")
            start_run(page, None, False, base_url, 42)
            # first expert pour (1,2): [5,6,5,3] -> [5,0,11,3]
            pour_once(page, None, False, 1, 2, CAPS,
                      [5, 0, 11, 3])
            if snap(page)["best"] != 100:
                raise RuntimeError("best changed mid-run (%r), the "
                                   "record may only be written at END"
                                   % snap(page)["best"])
            want_v = PINNED_VECTORS[42]
            trace = [[5, 0, 11, 3]]
            st = [5, 0, 11, 3]
            for (s, d) in want_v["pours"][1:]:
                res = apply_pour(st, s, d)
                st = res[0]
                trace.append(list(st))
            drive_pours(page, None, False, want_v["pours"][1:], CAPS,
                        trace, moves_offset=1)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("win never reached END")
            txt = body_text(page)
            if "Best score: 520." not in txt:
                raise RuntimeError("stored 100 not replaced at END "
                                   "(text lacks `Best score: 520.`)")
            if snap(page)["best"] != 520:
                raise RuntimeError("best after END %r != 520"
                                   % snap(page)["best"])
            notes.append("stored 100 kept mid-run, replaced at END only "
                         "(`Best score: 520.`)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # C: stored best above the closing score is kept
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            page.goto(base_url + "/games/sluice.html?seed=42",
                      wait_until="load", timeout=20000)
            time.sleep(0.3)
            page.evaluate("(function () { try { localStorage.setItem("
                          "'%s', '999'); } catch (e) {} })()" % BEST_KEY)
            page.reload(wait_until="load", timeout=20000)
            time.sleep(0.3)
            start_run(page, None, False, base_url, 42)
            want_v = PINNED_VECTORS[42]
            trace = [list(want_v["amounts0"])]
            st = list(want_v["amounts0"])
            for (s, d) in want_v["pours"]:
                res = apply_pour(st, s, d)
                st = res[0]
                trace.append(list(st))
            drive_pours(page, None, False, want_v["pours"], CAPS, trace)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("win never reached END")
            txt = body_text(page)
            if "Best score: 999." not in txt:
                raise RuntimeError("stored 999 not kept (text lacks "
                                   "`Best score: 999.`)")
            if snap(page)["best"] != 999:
                raise RuntimeError("best after END %r != 999"
                                   % snap(page)["best"])
            notes.append("stored 999 above the 520 closing score kept "
                         "(`Best score: 999.`)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # D: corrupt stored values sanitize to no-record
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cases = [('"abc"', "string garbage"), ("-5", "negative"),
                     ("12.5", "fractional"), ("1e20", "oversized"),
                     ('{"a":1}', "JSON object")]
            probs = []
            for raw, label in cases:
                page.goto(base_url + "/games/sluice.html?seed=42",
                          wait_until="load", timeout=20000)
                time.sleep(0.25)
                page.evaluate(
                    "(function (raw) { try { localStorage.setItem("
                    "'%s', raw); } catch (e) {} })" % BEST_KEY, raw)
                page.reload(wait_until="load", timeout=20000)
                time.sleep(0.25)
                got = snap(page)["best"]
                if got != 0:
                    probs.append("%s raw %r best %r != 0"
                                 % (label, raw, got))
            if probs:
                raise RuntimeError("; ".join(probs))
            notes.append("corrupt values abc/-5/12.5/1e20/object all "
                         "sanitize to best 0 (no record)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # E: blocked storage completes a full win, in-memory best shown
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False, blocked=True)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cons = []
            page.on("console",
                    lambda m: cons.append(m.text)
                    if m.type == "error" else None)
            goto_seed(page, base_url, 42)
            probe = page.evaluate(
                "(function () { try { void window.localStorage;"
                " return 'open'; } catch (e) { return 'blocked'; } })()")
            if probe != "blocked":
                raise RuntimeError("storage block not in force (probe=%r)"
                                   % probe)
            press_label(page, None, False, "START")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("START never entered RUN")
            want_v = PINNED_VECTORS[42]
            trace = [list(want_v["amounts0"])]
            st = list(want_v["amounts0"])
            for (s, d) in want_v["pours"]:
                res = apply_pour(st, s, d)
                st = res[0]
                trace.append(list(st))
            drive_pours(page, None, False, want_v["pours"], CAPS, trace)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("blocked-storage win never reached "
                                   "END")
            txt = body_text(page)
            if "Score: 520." not in txt:
                raise RuntimeError("blocked END `Score: 520.` absent")
            if "Best score: 520." not in txt:
                raise RuntimeError("blocked END in-memory best line "
                                   "absent")
            real_errs = [e for e in errs if "blocked" not in e.lower()]
            if real_errs:
                raise RuntimeError("page errors under blocked storage: "
                                   "%s" % real_errs[:3])
            if cons:
                raise RuntimeError("console errors under blocked "
                                   "storage: %s" % cons[:3])
            notes.append("blocked storage proven, full win completes "
                         "with in-memory `Best score: 520.` and zero "
                         "page/console errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        return "; ".join(notes)
    return _run_leg("persistence", body)


def leg_again_redeals(browser, base_url, deadline):
    def body():
        want = PINNED_VECTORS[42]
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 42)
            deal_amt = snap(page)["amounts"]
            deal_tgt = snap(page)["targets"]
            deal_budget = snap(page)["poursLeft"]
            if deal_amt != want["amounts0"]:
                raise RuntimeError("dealt amounts %r != pin %r"
                                   % (deal_amt, want["amounts0"]))
            trace = [list(want["amounts0"])]
            st = list(want["amounts0"])
            for (s, d) in want["pours"]:
                res = apply_pour(st, s, d)
                st = res[0]
                trace.append(list(st))
            drive_pours(page, None, False, want["pours"], CAPS, trace)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("replay never reached END")
            press_label(page, None, False, "AGAIN")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("AGAIN never re-entered RUN")
            st2 = snap(page)
            if st2["amounts"] != deal_amt:
                raise RuntimeError("re-deal amounts %r != first deal %r"
                                   % (st2["amounts"], deal_amt))
            if st2["targets"] != deal_tgt:
                raise RuntimeError("re-deal targets %r != %r"
                                   % (st2["targets"], deal_tgt))
            if st2["moves"] != 0 or st2["poursLeft"] != deal_budget:
                raise RuntimeError("re-deal counters %r/%r != 0/%r"
                                   % (st2["moves"], st2["poursLeft"],
                                      deal_budget))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("END -> AGAIN re-deals seed 42 identically "
                    "(amounts %s, targets %s, budget %d), moves 0, 0 "
                    "page errors"
                    % (deal_amt, deal_tgt, deal_budget))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("again-redeals", body)


def leg_undo(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 42)
            pre = snap(page)
            pour_once(page, None, False, 1, 0, CAPS, [11, 0, 5, 3])
            mid = snap(page)
            press_label(page, None, False, "UNDO")
            time.sleep(0.25)
            after = snap(page)
            if after["amounts"] != pre["amounts"]:
                raise RuntimeError("undo amounts %r != pre-pour %r"
                                   % (after["amounts"], pre["amounts"]))
            if after["poursLeft"] != pre["poursLeft"]:
                raise RuntimeError("undo poursLeft %r != %r"
                                   % (after["poursLeft"],
                                      pre["poursLeft"]))
            if after["moves"] != 0:
                raise RuntimeError("undo moves %r != 0" % after["moves"])
            if mid["poursLeft"] + 1 != after["poursLeft"]:
                raise RuntimeError("undo did not refund exactly one pour")
            press_label(page, None, False, "UNDO")
            time.sleep(0.25)
            final = snap(page)
            if final["amounts"] != pre["amounts"]:
                raise RuntimeError("second undo moved state")
            txt = body_text(page)
            if "Nothing to take back." not in txt:
                raise RuntimeError("`Nothing to take back.` absent after "
                                   "second UNDO")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("pour -> UNDO restores amounts %s and poursLeft %d "
                    "(moves 0); second UNDO reads `Nothing to take "
                    "back.`, 0 page errors"
                    % (pre["amounts"], pre["poursLeft"]))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("undo-leg", body)


def leg_network(browser, base_url, deadline):
    def body():
        notes = []
        want = PINNED_VECTORS[42]
        trace = [list(want["amounts0"])]
        st = list(want["amounts0"])
        for (s, d) in want["pours"]:
            res = apply_pour(st, s, d)
            st = res[0]
            trace.append(list(st))
        for label, vp, touch in (("1280x800", VIEWPORT_DESKTOP, False),
                                 ("375x667", VIEWPORT_A, True)):
            bctx = fresh_ctx(browser, vp, touch)
            try:
                page = bctx.new_page()
                cdp = bctx.new_cdp_session(page) if touch else None
                errs = []
                page.on("pageerror", lambda e: errs.append(str(e)))
                reqs = []
                page.on("request", lambda r: reqs.append(r.url))
                start_run(page, cdp, touch, base_url, 42)
                # prove the block after load, before the snapshot
                page.context.set_offline(True)
                online = page.evaluate("navigator.onLine")
                if online is not False:
                    raise RuntimeError("set_offline did not take "
                                       "(navigator.onLine=%r)" % online)
                got = page.evaluate(
                    "(function () { return fetch('/__offline-proof__')"
                    ".then(function () { return 'ok'; },"
                    " function () { return 'blocked'; }); })()")
                if got != "blocked":
                    raise RuntimeError("offline proof fetch returned %r"
                                       % got)
                n0 = len(reqs)
                drive_pours(page, cdp, touch, want["pours"], CAPS,
                            trace)
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                txt = body_text(page)
                if "Score: 520." not in txt:
                    raise RuntimeError("END score absent at " + label)
                post = reqs[n0:]
                if post:
                    raise RuntimeError("post-load requests at %s: %s"
                                       % (label, post[:4]))
                if errs:
                    raise RuntimeError("page errors: %s" % errs[:3])
                notes.append("%s: block proven (navigator.onLine "
                             "false, proof fetch refused), full win "
                             "with 0 post-load requests" % label)
            finally:
                try:
                    bctx.close()
                except Exception:
                    pass
            if time.time() > deadline:
                raise RuntimeError("wall budget exhausted mid-leg")
        return "; ".join(notes)
    return _run_leg("network", body)


def leg_ergonomics_overflow(browser, base_url, deadline):
    def body():
        notes = []
        want = PINNED_VECTORS[42]
        trace = [list(want["amounts0"])]
        st = list(want["amounts0"])
        for (s, d) in want["pours"]:
            res = apply_pour(st, s, d)
            st = res[0]
            trace.append(list(st))
        lose = replay_check(LOSE_SEQ_SEED, LOSE_SEQ)
        ltrace = [list(lose["amounts0"])]
        st = list(lose["amounts0"])
        for (s, d) in LOSE_SEQ:
            res = apply_pour(st, s, d)
            st = res[0]
            ltrace.append(list(st))
        for label, vp in (("375x667", VIEWPORT_A),
                          ("320x568", VIEWPORT_B)):
            bctx = fresh_ctx(browser, vp, True)
            try:
                page = bctx.new_page()
                errs = []
                page.on("pageerror", lambda e: errs.append(str(e)))
                cdp = bctx.new_cdp_session(page)
                ok_t, note = check_touch_context(page)
                if not ok_t:
                    raise RuntimeError("touch context missing: " + note)
                goto_seed(page, base_url, 42)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("TITLE overflow %dpx at %s"
                                       % (px, label))
                chrome_check(page, CAPS, "TITLE " + label,
                             need_jugs=False)
                start_run(page, cdp, True, base_url, 42)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("RUN READY overflow %dpx at %s"
                                       % (px, label))
                chrome_check(page, CAPS, "RUN READY " + label)
                tap_jug(page, cdp, True, 1, CAPS)
                if snap(page)["selected"] != 1:
                    raise RuntimeError("pick failed at " + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("RUN PICKED overflow %dpx at %s"
                                       % (px, label))
                chrome_check(page, CAPS, "RUN PICKED " + label)
                # toggle the pick back off (tapping the picked jug
                # clears it) so drive_pours starts from READY
                tap_jug(page, cdp, True, 1, CAPS)
                if snap(page)["selected"] is not None:
                    raise RuntimeError("re-tap did not clear the pick "
                                       "at " + label)
                drive_pours(page, cdp, True, want["pours"], CAPS, trace)
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("END win overflow %dpx at %s"
                                       % (px, label))
                txt = body_text(page)
                if "Both marks hit." not in txt:
                    raise RuntimeError("win heading absent at " + label)
                chrome_check(page, CAPS, "END win " + label)
                press_label(page, cdp, True, "AGAIN")
                if not wait_state(page, "RUN", 10.0):
                    raise RuntimeError("AGAIN failed at " + label)
                drive_pours(page, cdp, True, LOSE_SEQ, CAPS, ltrace)
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("lose never reached END at "
                                       + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("END lose overflow %dpx at %s"
                                       % (px, label))
                txt = body_text(page)
                if "Out of pours." not in txt:
                    raise RuntimeError("lose heading absent at "
                                       + label)
                chrome_check(page, CAPS, "END lose " + label)
                if errs:
                    raise RuntimeError("page errors: %s" % errs[:3])
                notes.append("%s: TITLE/RUN READY/RUN PICKED/END win/"
                             "END lose all 0px overflow, every declared "
                             "control >= 44px short axis and unclipped "
                             "(%s), 0 page errors" % (label, note))
            finally:
                try:
                    bctx.close()
                except Exception:
                    pass
            if time.time() > deadline:
                raise RuntimeError("wall budget exhausted mid-leg")
        return "; ".join(notes)
    return _run_leg("ergonomics-overflow", body)


BROWSER_RUNNERS = {
    "play-1280-win": leg_play_1280_win,
    "play-375-win": leg_play_375_win,
    "play-320-lose": leg_play_320_lose,
    "illegal-pours": leg_illegal_pours,
    "keyboard-parity": leg_keyboard_parity,
    "commit-guard": leg_commit_guard,
    "persistence": leg_persistence,
    "again-redeals": leg_again_redeals,
    "undo-leg": leg_undo,
    "network": leg_network,
    "ergonomics-overflow": leg_ergonomics_overflow,
}


# --- red anchor (contract section 3.1: exactly 7 findings) -------------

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
    if not exists("website/games/sluice.html"):
        findings.append(
            "RED FINDING 1/7: missing game file at base %s "
            "(website/games/sluice.html)" % base)
    hub = show("website/index.html")
    stow_i = hub.find("games/stow.html")
    sluice_i = hub.find(CARD_NAME)
    if sluice_i < 0 or stow_i < 0 or not stow_i < sluice_i:
        findings.append(
            "RED FINDING 2/7: missing hub card for SLUICE after STOW "
            "at base %s (no SLUICE card in #games after STOW)" % base)
    if not exists("website/assets/game-sluice.png"):
        findings.append(
            "RED FINDING 3/7: missing capture at base %s "
            "(website/assets/game-sluice.png)" % base)
    if HERO_SEVENTEEN not in hub and HERO_SIXTEEN in hub:
        findings.append(
            "RED FINDING 4/7: hero still sixteen at base %s (hero reads "
            "`Sixteen games, one arcade.`)" % base)
    sw = show("website/sw.js")
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw or "")
    bv = int(m.group(1)) if m else None
    if bv != 57:
        findings.append(
            "RED FINDING 5/7: CACHE_VERSION still %s at base %s (want "
            "57)" % (bv, base))
    pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw or "", re.S)
    entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
    if not (len(entries) == 30 and "./games/sluice.html" in entries):
        findings.append(
            "RED FINDING 6/7: precache still %d with no "
            "'./games/sluice.html' entry at base %s (want 30 with "
            "sluice after stow)" % (len(entries), base))
    smap = show("website/sitemap.xml")
    nlocs = len(re.findall(r"<loc>", smap or ""))
    if nlocs != 24:
        findings.append(
            "RED FINDING 7/7: sitemap still %d locs at base %s (want "
            "24)" % (nlocs, base))
    return findings


# --- main --------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="SLUICE proof harness "
                                 "(Story 252)")
    ap.add_argument("--root", default=None,
                    help="repo root (or website/ dir) under test")
    ap.add_argument("--webdir", default=None,
                    help="website/ directory under test")
    ap.add_argument("--red-anchor", nargs="?", const=RED_BASE,
                    default=None, help="run the red anchor against BASE")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT,
                    help="preferred loopback port")
    ap.add_argument("--leg", default=None,
                    choices=("static", "mirror", "balance", "browser")
                    + BROWSER_LEGS,
                    help="run one leg only (a narrowed run never claims "
                         "full PASS on the legs it skipped)")
    args = ap.parse_args()

    t_start = time.time()
    deadline = t_start + RUN_BUDGET_S
    repo = repo_root()
    red_mode = args.red_anchor is not None
    port = args.port

    say("Story 252 SLUICE proof harness [python: %s]" % sys.executable)
    say("mode: %s" % ("RED-ANCHOR vs %s" % args.red_anchor
                      if red_mode else "green"))
    say("run budget: %d s; port: %d" % (RUN_BUDGET_S, port))
    if args.leg:
        say("leg filter: %s only" % args.leg)

    # busy-port preflight BEFORE any spawn: refuse, kill nothing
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
        red_repo = Path(args.root) if args.root else repo
        say("red base: %s read from git in %s (main tree untouched)"
            % (args.red_anchor, red_repo))
        findings = red_findings(red_repo, args.red_anchor)
        for f in findings:
            say(f)
        if len(findings) == 7:
            say("RED ANCHOR CONFIRMED: 7 named findings base=%s"
                % args.red_anchor)
            say("RESULT: RED (exit 2)")
            return EXIT_RED
        say("FAIL: red anchor broken (findings=%d want 7): %s"
            % (len(findings), "; ".join(findings) or "none"))
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL

    if args.root:
        root = Path(args.root)
        webdir = root / "website" if (root / "website").is_dir() else root
    elif args.webdir:
        webdir = Path(args.webdir)
    else:
        webdir = repo / "website"

    if args.leg in (None, "static"):
        leg_static(webdir)
        leg_surface(webdir)
    if args.leg in (None, "balance"):
        leg_balance()

    want_mirror = args.leg in (None, "mirror")
    if args.leg == "browser":
        selected = list(BROWSER_LEGS)
    elif args.leg in BROWSER_LEGS:
        selected = [args.leg]
    else:
        selected = [] if args.leg in ("static", "mirror",
                                      "balance") else list(BROWSER_LEGS)
    if args.leg is None:
        selected = list(BROWSER_LEGS)
        want_mirror = True

    if not want_mirror and not selected:
        # narrowed to static/balance only: report without claiming the
        # browser legs ran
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

    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        say(MISSING_PLAYWRIGHT_LINE)
        fails = [c for c in CHECKS if c[1] == "FAIL"]
        say("RESULT: %s (exit %d)"
            % ("FAIL" if fails else "SKIP", EXIT_FAIL if fails
               else EXIT_SKIP))
        return EXIT_FAIL if fails else EXIT_SKIP

    httpd, thread, bound = serve_dir(webdir, port)
    if httpd is None:
        return EXIT_FAIL
    base_url = "http://127.0.0.1:%d" % bound
    say("serve root: %s" % webdir)
    say("server: %s (port %d)" % (base_url, bound))
    if not wait_http(base_url + "/games/sluice.html"):
        say("FAIL: local server did not answer on /games/sluice.html")
        stop_server(httpd, thread)
        say("server released on port %d" % bound)
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL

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
                if want_mirror:
                    leg_mirror(browser, base_url, deadline)
                for name in selected:
                    if time.time() > deadline:
                        record(name, "FAIL",
                               "wall budget exhausted before leg")
                        say("CHECK %s: FAIL wall budget exhausted "
                            "before leg" % name)
                        continue
                    BROWSER_RUNNERS[name](browser, base_url, deadline)
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread)
        say("server released on port %d" % bound)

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
