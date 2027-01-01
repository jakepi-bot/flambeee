#!/usr/bin/env python3
"""KERF proof harness (Story 277, Session 104, Kai).

Legs (binding order): static, mirror, balance, browser, capture, roster.
  static    single self-contained website/games/kerf.html, zero network
            tokens beyond sanctioned head metadata, no inline handlers,
            exactly one storage key literal flambeee-kerf-best, CONFIG
            with the 13 numeric keys plus BEST_KEY (CONFIG_MIN/
            CONFIG_MAX cover the 13 with min <= default <= max),
            canonical mulberry32 block byte-identical to stow.html
            lines 195-203, probe window.__kerf version kerf-v1 with
            all section 1.3 members, guard-only timer use named,
            section 1.6 copy exact, zero em dashes, 7 standing head
            elements; hub surface: 22 game cards with KERF right after
            HAUL, hero twenty-two, capture IHDR 1280x800, cache 62 on
            sw.js line 21, precache 35 with kerf after haul, sitemap
            29 with kerf after haul.
  mirror    independent Python mulberry32 + deal + interval-DP solver
            written from contract sections 1.1 to 1.3 without reading
            the game file's logic: canonical mulberry32(7) draws,
            pinned vectors 7/42/1371 field exact with worked replays
            under both the deal and the 1.1 cut rule; page probe
            expert(seed) equals the mirror field for field (attempts,
            cuts, plank, gaps, marks, optimal, budget, order, costs,
            score, outcome) for seeds 1..200 and the three pins,
            probe copies are not aliased.
  balance   mirror over seeds 1..2000 with the six section 1.10
            policies (expert, middle-piece, longest-piece,
            left-to-right, right-to-left, seeded random) and every
            threshold enforced verbatim. BALANCE_SEEDS 2000,
            MIRROR_SEEDS 200 (contract 1.10). Any miss is FAIL 1,
            never a re-pin.
  browser   real Chromium, real taps and keys, no state drivers on
            the play path: seed 7 full win by taps at 1280x800, touch
            full win at 375x667, left-to-right lose at 320x568,
            keyboard-only win (number keys plus focus parity),
            number-key index-among-remaining rule, win at spent
            exactly budget (score 380), win at excess 3 (score 440),
            undo ok/empty/inside guard/no-cross-END, double-fire
            collapse inside the 120 ms guard, Again re-deals the
            identical boot seed, reload to TITLE, fresh/stored/
            corrupt/blocked storage copy, zero post-load network,
            zero console/page errors, zero horizontal overflow in
            TITLE/RUN/END at 1280x800, 375x667 and 320x568, 44 px
            mark and chrome targets on the short axis.
  capture   re-opens website/assets/game-kerf.png and asserts IHDR
            1280x800.
  roster    grep gate: zero live cache-61 pins and zero live 21-game
            pins under dev/*.py outside the classified exceptions
            named in this file (red-anchor finding text, the
            release-wave live-channel hero/HUB_VERSION and cache
            prose, historical hero-string probes, this harness's own
            gate code).

Red anchor: --red-anchor d28a164 exits 2 naming exactly the 7
findings (game file, hub card, capture, hero twenty-two, cache 62,
precache 35, sitemap 29).
Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3. Port preflight bind
before spawn; a busy port refuses, spawns nothing, kills nothing.
RUN_BUDGET_S 900. DEFAULT_PORT 8968 (8967 is haul).
Zero website bytes written.

Runs under:
    env -u PYTHONPATH python3 dev/kerf-proof.py [--root PATH]
        [--webdir PATH] [--port N] [--leg NAME] [--balance-full]
        [--red-anchor [BASE]]
"""

import argparse
import functools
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
import http.server
from pathlib import Path

_TEAM_VENV_PY = "/home/jake/projects/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_KERF_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_KERF_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv, _reexec_env)
    except OSError:
        pass

RUN_BUDGET_S = 900
VIEWPORT_DESKTOP = (1280, 800)
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
DEFAULT_PORT = 8968
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
RED_BASE = "d28a164"
CHROME_FLOOR_PX = 44.0
BALANCE_SEEDS = 2000
MIRROR_SEEDS = 200

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No browser legs ran."
)

# --- contract tables (design handoff sections 1.1-1.11, 2) -------------
CUTS_MIN, CUTS_MAX = 6, 8
PLANK_MIN, PLANK_MAX = 56, 80
MIN_GAP = 4
MID_EXCESS_MIN = 2
LEFT_EXCESS_MIN = 40
SLACK = 6
SCORE_MAX = 500
WIN_PENALTY = 20
LOSE_MAX = 200
COMMIT_GUARD_MS = 120
MAX_ATTEMPTS = 1000
BEST_KEY = "flambeee-kerf-best"

CONFIG_DEFAULTS = {
    "CUTS_MIN": 6, "CUTS_MAX": 8, "PLANK_MIN": 56, "PLANK_MAX": 80,
    "MIN_GAP": 4, "MID_EXCESS_MIN": 2, "LEFT_EXCESS_MIN": 40,
    "SLACK": 6, "SCORE_MAX": 500, "WIN_PENALTY": 20, "LOSE_MAX": 200,
    "COMMIT_GUARD_MS": 120, "MAX_ATTEMPTS": 1000,
}
CONFIG_RANGES = {
    "CUTS_MIN": (3, 8), "CUTS_MAX": (6, 12), "PLANK_MIN": (40, 72),
    "PLANK_MAX": (64, 110), "MIN_GAP": (2, 8), "MID_EXCESS_MIN": (0, 6),
    "LEFT_EXCESS_MIN": (0, 80), "SLACK": (0, 20),
    "SCORE_MAX": (300, 800), "WIN_PENALTY": (0, 50),
    "LOSE_MAX": (0, 250), "COMMIT_GUARD_MS": (0, 300),
    "MAX_ATTEMPTS": (100, 10000),
}
CONFIG_KEYS = tuple(CONFIG_DEFAULTS) + ("BEST_KEY",)

CANON_MULBERRY7 = (0.011704753153026104, 0.06195825757458806,
                   0.97690763277933)

PROBE_MEMBERS = ("version", "config", "bounds", "state", "plank",
                 "marks", "remaining", "pieces", "spent", "budget",
                 "left", "done", "history", "best", "expert")

HERO_TWENTY_TWO = ("Twenty-two games, one arcade. All free, "
                   "all in your browser.")
HERO_TWENTY_ONE = ("Twenty-one games, one arcade. All free, "
                   "all in your browser.")
CARD_NAME = '<div class="game-name">KERF</div>'
CARD_DESC = ("One plank, marked cuts. Saw a piece and pay its "
             "length in time, so the order you cut decides the bill.")
CARD_ALT = ("KERF game screen showing a plank with marked cuts, "
            "remaining pieces, and saw time left")

COPY_NEEDLES = [
    ("KERF - Flambeee", "document title"),
    (">KERF<", "heading"),
    ("Cut every mark. Pay the piece length each time.", "TITLE tagline"),
    ("One plank, marked cuts. Every mark must be cut.",
     "TITLE how line 1"),
    ("A cut costs the length of the piece you saw through.",
     "TITLE how line 2"),
    ("Cut near the middle first, then keep dividing the long "
     "pieces. Win inside the saw time budget. Lose when it runs "
     "out.", "TITLE how line 3"),
    (">Start<", "START button"),
    ("Saw time left: ", "RUN status default"),
    ("Cuts left: ", "RUN cuts-left"),
    ("Piece ", "mark preview piece"),
    (" to ", "piece bounds separator"),
    ("Cut at ", "post-cut / history cut prefix"),
    (". Piece ", "post-cut piece"),
    (" cost ", "post-cut cost"),
    ("Cut at ", "mark accessible name prefix"),
    (". Piece ", "mark accessible name piece"),
    (" costs ", "mark accessible name costs"),
    (">Undo<", "Undo button"),
    ("Cut taken back.", "undo ok status"),
    ("Nothing to take back.", "undo empty status"),
    (". Cut at ", "history row"),
    (". Cost ", "history row cost"),
    ("Keys: 1 to 8 cut the remaining marks left to right. U undoes. "
     "Enter or Space starts.", "keys line"),
    ("Plank cut.", "END win heading"),
    ("Saw time used: ", "END used line"),
    ("Best possible: ", "END best-possible line"),
    ("Time over best: ", "END excess line"),
    ("Out of saw time.", "END lose heading"),
    ("Cuts finished: ", "END lose cuts-finished line"),
    ("No best score yet.", "END no-record line"),
    ("Best score: ", "END best line"),
    (">Again<", "AGAIN button"),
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
                "keyboard-win", "number-key-leg", "budget-exact-win",
                "excess3-win", "undo-leg", "guard-leg",
                "reload-title", "blocked-storage", "network",
                "overflow-44")

CHECKS = []


def record(name, status, detail=""):
    CHECKS.append((name, status, detail))
    return status


def say(line):
    print(line, flush=True)


def repo_root():
    return Path(__file__).resolve().parent.parent


# --- independent Python mirror (contract sections 1.1 to 1.3) ---------
# Written from the contract text; shares no code with the page.

def _s32(x):
    x &= 0xFFFFFFFF
    return x - 0x100000000 if x >= 0x80000000 else x


def _imul(a, b):
    return _s32((a & 0xFFFFFFFF) * (b & 0xFFFFFFFF))


def to_int32(v):
    return _s32(int(v) & 0xFFFFFFFF)


def mulberry32(seed):
    a = to_int32(seed)

    def rnd():
        nonlocal a
        a = _s32(a + 0x6D2B79F5)
        t = _imul(a ^ ((a & 0xFFFFFFFF) >> 15), (1 | a))
        t = _s32(_s32(t + _imul(t ^ ((t & 0xFFFFFFFF) >> 7),
                                (61 | t))) ^ t)
        return ((t ^ ((t & 0xFFFFFFFF) >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return rnd


def solve_dp(marks, plank):
    """Section 1.3 interval DP, smallest-k tie-break, preorder order."""
    p = [0] + list(marks) + [plank]
    n = len(p)
    dp = [[0] * n for _ in range(n)]
    choice = [[None] * n for _ in range(n)]
    for span in range(2, n):
        for i in range(n - span):
            j = i + span
            best = None
            bk = None
            for k in range(i + 1, j):
                v = dp[i][k] + dp[k][j]
                if best is None or v < best:
                    best = v
                    bk = k
            dp[i][j] = (p[j] - p[i]) + best
            choice[i][j] = bk

    def rec(i, j):
        if j - i < 2:
            return []
        k = choice[i][j]
        return [p[k]] + rec(i, k) + rec(k, j)

    return dp[0][n - 1], rec(0, n - 1)


def pieces_of(done, plank):
    pts = sorted([0, plank] + list(done))
    return [[pts[i], pts[i + 1]] for i in range(len(pts) - 1)]


def cut_cost(done, plank, m):
    for a, b in pieces_of(done, plank):
        if a < m < b:
            return b - a
    raise ValueError("mark %r not in any piece" % m)


def replay_order(order, plank):
    done = []
    costs = []
    for m in order:
        costs.append(cut_cost(done, plank, m))
        done.append(m)
    return costs


def _policy_mark(remaining, done, plank, policy, rng=None):
    if policy == "left-to-right":
        return remaining[0]
    if policy == "right-to-left":
        return remaining[-1]
    pieces = pieces_of(done, plank)
    bearing = [(a, b) for a, b in pieces
               if any(a < m < b for m in remaining)]
    if policy == "middle-piece":
        a, b = bearing[(len(bearing) - 1) // 2]
    elif policy == "longest-piece":
        a, b = max(bearing, key=lambda ab: (ab[1] - ab[0], -ab[0]))
    elif policy == "seeded-random":
        idx = int(math.floor(rng() * len(remaining)))
        if idx >= len(remaining):
            idx = len(remaining) - 1
        return remaining[idx]
    else:
        raise ValueError(policy)
    cand = [x for x in remaining if a < x < b]
    return min(cand, key=lambda x: (abs(2 * x - (a + b)), x))


def policy_total(marks, plank, policy, seed=None):
    """Full-order total for a policy (deal rejection steps 7-8)."""
    remaining = sorted(marks)
    done = []
    total = 0
    rng = None
    while remaining:
        m = _policy_mark(remaining, done, plank, policy, rng)
        total += cut_cost(done, plank, m)
        done.append(m)
        remaining.remove(m)
    return total


def mirror_deal(seed):
    """Section 1.2 deal: one rng stream across attempts, both
    rejection floors (left excess >= 40, middle excess >= 2)."""
    rng = mulberry32(seed)
    attempts = 0
    while True:
        attempts += 1
        if attempts > MAX_ATTEMPTS:
            raise RuntimeError(
                "deal for seed %d needs more than %d attempts (E12)"
                % (seed, MAX_ATTEMPTS))
        cuts = CUTS_MIN + int(math.floor(
            rng() * (CUTS_MAX - CUTS_MIN + 1)))
        plank = PLANK_MIN + int(math.floor(
            rng() * (PLANK_MAX - PLANK_MIN + 1)))
        gaps = [MIN_GAP] * (cuts + 1)
        rest = plank - (cuts + 1) * MIN_GAP
        for _ in range(rest):
            gaps[int(math.floor(rng() * (cuts + 1)))] += 1
        marks = []
        acc = 0
        for g in gaps[:-1]:
            acc += g
            marks.append(acc)
        optimal, order = solve_dp(marks, plank)
        left_total = policy_total(marks, plank, "left-to-right")
        mid_total = policy_total(marks, plank, "middle-piece")
        if left_total - optimal >= LEFT_EXCESS_MIN \
                and mid_total - optimal >= MID_EXCESS_MIN:
            costs = replay_order(order, plank)
            if sum(costs) != optimal:
                raise RuntimeError("expert replay total != optimal")
            return {"seed": seed, "attempts": attempts, "cuts": cuts,
                    "plank": plank, "gaps": gaps, "marks": marks,
                    "optimal": optimal, "budget": optimal + SLACK,
                    "order": order, "costs": costs, "score": SCORE_MAX,
                    "outcome": "win", "leftTotal": left_total,
                    "midTotal": mid_total}


def mirror_expert(seed):
    return mirror_deal(seed)


def win_score(spent, optimal):
    return max(0, SCORE_MAX - WIN_PENALTY * max(0, spent - optimal))


def play_policy(deal, policy):
    """Section 1.10 policy run, scored per section 1.4. The run
    ends the moment spent exceeds budget (including on the final
    cut); a win requires every cut done with spent <= budget."""
    marks = deal["marks"]
    plank = deal["plank"]
    budget = deal["budget"]
    optimal = deal["optimal"]
    remaining = sorted(marks)
    done = []
    spent = 0
    rng = mulberry32(deal["seed"] + 1000003) \
        if policy == "seeded-random" else None
    if policy == "expert":
        seq = list(deal["order"])
    else:
        seq = None
    while remaining:
        if seq is not None:
            m = seq[len(done)]
        else:
            m = _policy_mark(remaining, done, plank, policy, rng)
        spent += cut_cost(done, plank, m)
        done.append(m)
        remaining.remove(m)
        if spent > budget:
            return {"win": False,
                    "score": max(0, (LOSE_MAX * len(done)) // deal["cuts"]),
                    "spent": spent, "done": len(done)}
        if not remaining:
            return {"win": True, "score": win_score(spent, optimal),
                    "spent": spent, "done": len(done)}
    return {"win": True, "score": win_score(spent, optimal),
            "spent": spent, "done": len(done)}


def find_excess_order(target_excess, seed_limit=500):
    """First seed (ascending) with a winning order spending exactly
    optimal + target_excess; candidates tried expert-order first."""
    for seed in range(1, seed_limit + 1):
        deal = mirror_deal(seed)
        target = deal["optimal"] + target_excess
        rank = {m: i for i, m in enumerate(deal["order"])}
        dead = set()

        def dfs(remaining, done, spent):
            if not remaining:
                return [] if spent == target else None
            if spent >= target:
                return None
            key = (tuple(sorted(remaining)), tuple(sorted(done)), spent)
            if key in dead:
                return None
            for m in sorted(remaining, key=lambda x: rank[x]):
                nxt = spent + cut_cost(done, deal["plank"], m)
                if nxt > target:
                    continue
                rest = dfs([x for x in remaining if x != m],
                           done + [m], nxt)
                if rest is not None:
                    return [m] + rest
            dead.add(key)
            return None

        order = dfs(sorted(deal["marks"]), [], 0)
        if order is not None:
            return deal, order
    return None, None


# --- contract pinned vectors (section 1.11) ---------------------------

PINNED_VECTORS = {
    7: {
        "attempts": 23, "cuts": 7, "plank": 71,
        "gaps": [7, 9, 9, 9, 15, 5, 8, 9],
        "marks": [7, 16, 25, 34, 49, 54, 62],
        "optimal": 211, "budget": 217,
        "order": [34, 16, 7, 25, 49, 62, 54],
        "costs": [71, 34, 16, 18, 37, 22, 13],
        "running": [71, 105, 121, 139, 176, 198, 211],
        "score": 500, "outcome": "win", "leftTotal": 312,
        "midTotal": 213,
    },
    42: {
        "attempts": 13, "cuts": 6, "plank": 72,
        "gaps": [12, 6, 5, 18, 12, 10, 9],
        "marks": [12, 18, 23, 41, 53, 63],
        "optimal": 197, "budget": 203,
        "order": [41, 23, 12, 18, 53, 63],
        "costs": [72, 41, 23, 11, 31, 19],
        "running": [72, 113, 136, 147, 178, 197],
        "score": 500, "outcome": "win", "leftTotal": 285,
        "midTotal": 204,
    },
    1371: {
        "attempts": 4, "cuts": 8, "plank": 60,
        "gaps": [5, 5, 7, 9, 9, 6, 6, 7, 6],
        "marks": [5, 10, 17, 26, 35, 41, 47, 54],
        "optimal": 190, "budget": 196,
        "order": [35, 17, 10, 5, 26, 47, 41, 54],
        "costs": [60, 35, 17, 10, 18, 25, 12, 13],
        "running": [60, 95, 112, 122, 140, 165, 177, 190],
        "score": 500, "outcome": "win", "leftTotal": 299,
        "midTotal": 193,
    },
}


# --- leg: mirror pure (no browser) -------------------------------------

def leg_mirror_pure():
    fails = []

    def fail(msg):
        fails.append(msg)

    r = mulberry32(to_int32(7))
    draws = (r(), r(), r())
    if draws != CANON_MULBERRY7:
        fail("mulberry32(7) draws %r != %r" % (draws, CANON_MULBERRY7))
    # Section 1.1 worked example (seed 7 deal).
    if replay_order([34, 16, 7, 25, 49, 62, 54], 71) != \
            [71, 34, 16, 18, 37, 22, 13]:
        fail("section 1.1 worked example costs wrong")
    if policy_total([7, 16, 25, 34, 49, 54, 62], 71,
                    "left-to-right") != 312:
        fail("section 1.1 left-to-right total != 312")
    for seed in sorted(PINNED_VECTORS):
        pin = PINNED_VECTORS[seed]
        try:
            deal = mirror_deal(seed)
        except Exception as exc:
            fail("pin seed %d mirror raised: %s" % (seed, exc))
            continue
        for field in ("attempts", "cuts", "plank", "gaps", "marks",
                      "optimal", "budget", "order", "costs", "score",
                      "outcome", "leftTotal", "midTotal"):
            if deal[field] != pin[field]:
                fail("pin seed %d %s %r != contract %r"
                     % (seed, field, deal[field], pin[field]))
        # Worked replay under the 1.1 cut rule: per-cut costs and
        # running spent.
        costs = replay_order(pin["order"], pin["plank"])
        running = []
        acc = 0
        for c in costs:
            acc += c
            running.append(acc)
        if costs != pin["costs"] or running != pin["running"]:
            fail("pin seed %d worked replay %r/%r != contract"
                 % (seed, costs, running))
        if costs != deal["costs"]:
            fail("pin seed %d deal costs != replay costs" % seed)
    for seed in range(1, MIRROR_SEEDS + 1):
        try:
            deal = mirror_deal(seed)
            if replay_order(deal["order"], deal["plank"]) != deal["costs"]:
                fail("seed %d expert replay costs drift" % seed)
                break
            if sum(deal["costs"]) != deal["optimal"]:
                fail("seed %d costs sum != optimal" % seed)
                break
        except Exception as exc:
            fail("seed %d mirror raised: %s" % (seed, exc))
            break
    if fails:
        record("mirror-pure", "FAIL", "; ".join(fails[:6]))
        say("CHECK mirror-pure: FAIL %s" % "; ".join(fails[:6]))
        return False
    detail = ("mulberry32(7) canonical draws exact; section 1.1 "
              "worked example exact (expert 211 vs left-to-right "
              "312); pins 7/42/1371 field-exact (attempts, cuts, "
              "plank, gaps, marks, optimal, budget, order, costs, "
              "score) with worked replays under both the deal and "
              "the 1.1 cut rule; seeds 1..200 expert replays sum "
              "to optimal with both rejection floors held")
    record("mirror-pure", "PASS", detail)
    say("CHECK mirror-pure: PASS %s" % detail)
    return True


# --- leg: static (game file + Story 276 surface) ------------------------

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


def _probe_body(text):
    pm = re.search(r"window\.__kerf\s*=\s*\{", text)
    if pm:
        depth, i = 0, pm.end() - 1
        while i < len(text):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[pm.end():i]
            i += 1
        return None
    m2 = re.search(r"window\.__kerf\s*=\s*([A-Za-z_$][\w$]*)\s*;", text)
    if not m2:
        return None
    vname = m2.group(1)
    m3 = re.search(r"Object\.defineProperties\s*\(\s*"
                   + re.escape(vname) + r"\s*,\s*\{", text)
    if m3:
        src = m3.end() - 1
        depth, i = 0, src
        while i < len(text):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    return text[src + 1:i]
            i += 1
        return None
    return _find_block(text, vname)


def leg_static(webdir):
    fails = []

    def fail(msg):
        fails.append(msg)
        say("FAIL static: %s" % msg)

    game_path = Path(webdir) / "games" / "kerf.html"
    text = ""
    if not game_path.is_file():
        fail("missing website/games/kerf.html")
    else:
        try:
            text = game_path.read_text()
        except Exception as exc:
            fail("cannot read kerf.html: %s" % exc)
    timer_note = "0 timer APIs"
    if text:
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
        low = HEAD_METADATA_RE.sub("", text).lower()
        for tok in BANNED_NETWORK_TOKENS:
            if tok in low:
                fail("banned network token present: %r" % tok)
        for pat, label in BANNED_NETWORK_RES:
            if re.search(pat, text, re.I):
                fail("banned network pattern present: %r" % label)
        if re.search(r"<[a-zA-Z][^>]*\son[a-z]+\s*=", text, re.I):
            fail("inline handler attribute present")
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
            if not re.search(r"BEST_KEY\s*:\s*[\"']" + re.escape(BEST_KEY)
                             + r"[\"']", cfg):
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
                wlo, whi = CONFIG_RANGES[name]
                if lo != wlo or hi != whi:
                    fail("bounds %s [%r, %r] != contract [%d, %d]"
                         % (name, lo, hi, wlo, whi))
            if "BEST_KEY" in pmin or "BEST_KEY" in pmax:
                fail("BEST_KEY present in CONFIG_MIN/CONFIG_MAX")
        stow_path = Path(webdir) / "games" / "stow.html"
        if not stow_path.is_file():
            fail("missing website/games/stow.html (mulberry32 reference)")
        else:
            stow_lines = stow_path.read_text().splitlines()
            block = "\n".join(stow_lines[194:203])
            if len(stow_lines) < 203 or stow_lines[194] != \
                    "/* Canonical mulberry32: every intermediate op " \
                    "wraps to 32 bits. */":
                fail("stow.html lines 195-203 are not the canonical "
                     "mulberry32 block (reference drift)")
            elif block not in text:
                fail("canonical mulberry32 block (stow.html lines "
                     "195-203) not byte-identical in kerf.html")
        r7 = mulberry32(to_int32(7))
        if (r7(), r7(), r7()) != CANON_MULBERRY7:
            fail("mirror mulberry32(7) canonical check broken")
        probe_body = _probe_body(text)
        if probe_body is None:
            fail("window.__kerf probe definition not found")
        else:
            if '"kerf-v1"' not in probe_body \
                    and "'kerf-v1'" not in probe_body:
                fail("probe version != kerf-v1")
            for member in PROBE_MEMBERS:
                if not re.search(r"\b%s\s*[:\(]" % re.escape(member),
                                 probe_body):
                    fail("probe member %r absent" % member)
        # Timer discipline: a setTimeout confined to the 120 ms
        # commit guard is the only permitted timer use; it is named
        # here. setInterval / requestAnimationFrame are banned.
        timeouts = list(re.finditer(r"\bsetTimeout\s*\(", text))
        banned_timers = [t for t in ("setInterval",
                                     "requestAnimationFrame")
                         if re.search(r"\b%s\s*\(" % t, text)]
        for t in banned_timers:
            fail("banned timer API present: %s" % t)
        for m in timeouts:
            ctx = text[max(0, m.start() - 300):m.end() + 160]
            if not re.search(r"GUARD|guard|LOCK|lock|120|"
                             r"COMMIT_GUARD_MS", ctx):
                fail("setTimeout at offset %d is not named as the "
                     "commit guard (context: %r)"
                     % (m.start(), ctx[-120:]))
        if timeouts:
            timer_note = ("%d setTimeout call(s), each named as the "
                          "120 ms commit guard; 0 setInterval / "
                          "0 requestAnimationFrame" % len(timeouts))
        if "COMMIT_GUARD_MS" not in text:
            fail("COMMIT_GUARD_MS absent")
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
        if BEST_KEY not in text:
            fail("storage key %r absent" % BEST_KEY)
        lits = set(re.findall(r"['\"](flambeee-[a-z0-9-]+)['\"]", text))
        extra_lits = sorted(k for k in lits if k != BEST_KEY)
        if extra_lits:
            fail("storage key literals beyond %s: %s"
                 % (BEST_KEY, extra_lits))
        for tok in BANNED_STORAGE_TOKENS:
            if tok in low:
                fail("banned storage token present: %r" % tok)
        if "\u2014" in text:
            fail("em dash present")
        for needle, label in COPY_NEEDLES:
            if needle not in text:
                fail("copy absent (%s): %r" % (label, needle))
        head = text.split("</head>")[0]
        nmeta = len(HEAD_METADATA_RE.findall(head))
        if nmeta != 7:
            fail("standing head elements %d != 7" % nmeta)
        for needle, label in (
                ("<title>KERF - Flambeee</title>", "head title"),
                ('<link rel="canonical" href="https://flambeee.com/'
                 'games/kerf.html">', "head canonical"),
                ('og:title" content="KERF - Flambeee"', "og:title"),
                ('og:description" content="%s"' % CARD_DESC,
                 "og:description"),
                ('"@type":"VideoGame"', "JSON-LD type"),
                ('"name":"KERF - Flambeee"', "JSON-LD name"),
                ('"description":"%s"' % CARD_DESC,
                 "JSON-LD description")):
            if needle not in text:
                fail("head surface absent (%s): %r" % (label, needle))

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
        if "HAUL" in names and "KERF" in names:
            if names.index("KERF") != names.index("HAUL") + 1:
                fail("KERF card not immediately after HAUL")
        else:
            fail("HAUL/KERF card pair absent (%r)" % (names[-3:],))
        if CARD_NAME not in games_html:
            fail("KERF card name row absent")
        ci = games_html.find("assets/game-kerf.png")
        if ci < 0:
            fail("KERF card image absent")
        else:
            start = games_html.rfind('<div class="game-card">', 0, ci)
            end = games_html.find('<div class="game-card">', ci)
            card = games_html[start:end if end > 0 else len(games_html)]
            for needle, label in ((CARD_DESC, "card desc"),
                                  (CARD_ALT, "card alt"),
                                  ("games/kerf.html", "card Play href"),
                                  (">Play<", "card Play text")):
                if needle not in card:
                    fail("hub card %s absent" % label)
        if HERO_TWENTY_TWO not in hub:
            fail("hero line not Twenty-two")
        if HERO_TWENTY_ONE in hub:
            fail("hero line still Twenty-one")
    png = Path(webdir) / "assets" / "game-kerf.png"
    if not png.is_file():
        fail("missing website/assets/game-kerf.png")
    else:
        ihdr = _png_ihdr(png)
        if ihdr != (1280, 800):
            fail("game-kerf.png IHDR %r != (1280, 800)" % (ihdr,))
    try:
        sw = (Path(webdir) / "sw.js").read_text()
    except Exception as exc:
        fail("cannot read sw.js: %s" % exc)
        sw = ""
    if sw:
        sw_lines = sw.splitlines()
        if len(sw_lines) < 21 or "CACHE_VERSION" not in sw_lines[20] \
                or not re.search(r"CACHE_VERSION\s*=\s*62\b", sw_lines[20]):
            fail("sw.js line 21 is not CACHE_VERSION 62 (%r)"
                 % (sw_lines[20] if len(sw_lines) >= 21 else None))
        if len(re.findall(r"CACHE_VERSION\s*=", sw)) != 1:
            fail("CACHE_VERSION not on exactly one line")
        pm2 = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw, re.S)
        entries = re.findall(r"'([^']+)'", pm2.group(1)) if pm2 else []
        if len(entries) != 35:
            fail("precache count %d != 35" % len(entries))
        if "./games/kerf.html" not in entries:
            fail("precache missing './games/kerf.html'")
        elif entries.index("./games/kerf.html") != \
                entries.index("./games/haul.html") + 1:
            fail("kerf precache entry not immediately after haul")
        if "./assets/game-kerf.png" in entries:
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
        kerf_line = ("<url><loc>https://flambeee.com/games/kerf.html"
                     "</loc></url>")
        if kerf_line not in smap:
            fail("sitemap kerf loc absent")
        else:
            lines = smap.splitlines()
            oi = next((i for i, ln in enumerate(lines)
                       if "games/haul.html" in ln), None)
            if oi is None or oi + 1 >= len(lines) \
                    or "games/kerf.html" not in lines[oi + 1]:
                fail("sitemap kerf loc not immediately after haul")
    if fails:
        record("static", "FAIL", "; ".join(fails[:8]))
        say("CHECK static: FAIL (%d findings) %s"
            % (len(fails), "; ".join(fails[:6])))
        return False
    record("static", "PASS",
           "single self-contained file, zero network tokens, no "
           "inline handlers, CONFIG 13 numeric + BEST_KEY at "
           "contract defaults with min<=default<=max bounds matching "
           "section 1.7, canonical mulberry32 block byte-identical "
           "to stow 195-203, timers: %s, one storage key, section "
           "1.6 copy exact with zero em dashes, probe kerf-v1 with "
           "all 15 members, 7 standing head elements, 22 cards KERF "
           "after HAUL with exact copy, hero twenty-two, capture "
           "1280x800, cache 62 line 21, precache 35 after haul, "
           "sitemap 29 after haul" % timer_note)
    say("CHECK static: PASS self-contained/tokens/handlers/CONFIG/"
        "bounds/rng/timers/storage/copy/probe/head/card/hero/"
        "capture/cache/precache/sitemap")
    return True


# --- leg: balance (mirror only, seeds 1..2000) -------------------------

def leg_balance(seeds):
    t0 = time.time()
    policies = ("expert", "middle-piece", "longest-piece",
                "left-to-right", "right-to-left", "seeded-random")
    scores = {p: [] for p in policies}
    wins = {p: 0 for p in policies}
    range_ok = 0
    seeds = list(seeds)
    n = len(seeds)
    try:
        for s in seeds:
            deal = mirror_deal(s)
            if CUTS_MIN <= deal["cuts"] <= CUTS_MAX \
                    and PLANK_MIN <= deal["plank"] <= PLANK_MAX \
                    and all(g >= MIN_GAP for g in deal["gaps"]) \
                    and 155 <= deal["optimal"] <= 256 \
                    and 161 <= deal["budget"] <= 262 \
                    and deal["attempts"] <= MAX_ATTEMPTS:
                range_ok += 1
            for pol in policies:
                r = play_policy(deal, pol)
                scores[pol].append(r["score"])
                if r["win"]:
                    wins[pol] += 1
    except Exception as exc:
        record("balance", "FAIL", "mirror raised: %s" % exc)
        say("CHECK balance: FAIL mirror raised: %s" % exc)
        return False

    def rate(pol):
        return wins[pol] / float(n)

    def mean(pol):
        return sum(scores[pol]) / float(n)

    full = (n == BALANCE_SEEDS)
    gates = [
        ("expert win equals 1.0000", abs(rate("expert") - 1.0) < 1e-9,
         "%.4f (%d/%d)" % (rate("expert"), wins["expert"], n)),
        ("expert mean equals 500.0", abs(mean("expert") - 500.0) < 1e-9,
         "%.2f" % mean("expert")),
        ("every deal cuts/plank/gaps/optimal/budget/attempts in "
         "range (%d/%d)" % (range_ok, n), range_ok == n,
         "%d/%d" % (range_ok, n)),
        ("middle-piece win in [0.90, 1.0000]",
         0.90 <= rate("middle-piece") <= 1.0,
         "%.4f (%d/%d)" % (rate("middle-piece"),
                           wins["middle-piece"], n)),
        ("middle-piece mean in [400, 470]",
         400.0 <= mean("middle-piece") <= 470.0,
         "%.2f" % mean("middle-piece")),
        ("longest-piece win in [0.90, 1.0000]",
         0.90 <= rate("longest-piece") <= 1.0,
         "%.4f (%d/%d)" % (rate("longest-piece"),
                           wins["longest-piece"], n)),
        ("longest-piece mean in [400, 470]",
         400.0 <= mean("longest-piece") <= 470.0,
         "%.2f" % mean("longest-piece")),
        ("left-to-right win <= 0.0100", rate("left-to-right") <= 0.01,
         "%.4f (%d/%d)" % (rate("left-to-right"),
                           wins["left-to-right"], n)),
        ("left-to-right mean <= 170", mean("left-to-right") <= 170,
         "%.2f" % mean("left-to-right")),
        ("right-to-left win <= 0.0100", rate("right-to-left") <= 0.01,
         "%.4f (%d/%d)" % (rate("right-to-left"),
                           wins["right-to-left"], n)),
        ("right-to-left mean <= 170", mean("right-to-left") <= 170,
         "%.2f" % mean("right-to-left")),
        ("seeded-random win <= 0.2500", rate("seeded-random") <= 0.25,
         "%.4f (%d/%d)" % (rate("seeded-random"),
                           wins["seeded-random"], n)),
        ("seeded-random mean <= 260", mean("seeded-random") <= 260,
         "%.2f" % mean("seeded-random")),
        ("ordering expert > middle/longest > random > left/right",
         mean("expert") > mean("middle-piece")
         and mean("expert") > mean("longest-piece")
         and mean("middle-piece") > mean("seeded-random")
         and mean("longest-piece") > mean("seeded-random")
         and mean("seeded-random") > mean("left-to-right")
         and mean("seeded-random") > mean("right-to-left"),
         "%.2f > %.2f / %.2f > %.2f > %.2f / %.2f"
         % (mean("expert"), mean("middle-piece"),
            mean("longest-piece"), mean("seeded-random"),
            mean("left-to-right"), mean("right-to-left"))),
    ]
    bad = ["%s (got %s)" % (nm, got) for nm, ok, got in gates if not ok]
    scope = ("seeds 1..2000" if full else "seeds 1..%d (narrowed)" % n)
    parts = ["%s win %.4f mean %.2f min %d max %d"
             % (pol, rate(pol), mean(pol),
                min(scores[pol]), max(scores[pol]))
             for pol in policies]
    detail = ("%s: %s; deals in range %d/%d; gates %d/%d; wall %.1fs"
              % (scope, "; ".join(parts), range_ok, n,
                 sum(1 for _nm, ok, _g in gates if ok), len(gates),
                 time.time() - t0))
    if bad:
        record("balance", "FAIL", detail + " || " + "; ".join(bad))
        say("CHECK balance: FAIL %s || %s" % (detail, "; ".join(bad)))
        return False
    record("balance", "PASS", detail)
    say("CHECK balance: PASS %s" % detail)
    return True


# --- server (preflight bind; a stranger-held port refuses, never kills)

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
            "stranger process (%s); refusing, spawning nothing, "
            "killing nothing" % (preferred_port, exc))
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


# --- browser helpers -----------------------------------------------------

JS_SNAP = """(function () {
  var p = window.__kerf;
  if (!p) return null;
  function v(k) {
    var x = p[k];
    return (typeof x === 'function') ? x.call(p) : x;
  }
  return { version: v('version'), state: v('state'),
           plank: v('plank'), marks: v('marks'),
           remaining: v('remaining'), pieces: v('pieces'),
           spent: v('spent'), budget: v('budget'), left: v('left'),
           done: v('done'), history: v('history'), best: v('best') };
})()"""

JS_STATE = """(function () {
  var p = window.__kerf;
  if (!p) return null;
  var x = p.state;
  return (typeof x === 'function') ? x.call(p) : x;
})()"""

JS_EXPERT = """(function (seed) {
  var p = window.__kerf;
  if (!p || !p.expert) return null;
  return p.expert(seed);
})"""

JS_BOUNDS = """(function () {
  var p = window.__kerf;
  if (!p || !p.bounds) return null;
  try { return p.bounds(); } catch (e) { return null; }
})()"""

JS_CONFIG = """(function () {
  var p = window.__kerf;
  if (!p || !p.config) return null;
  try { return p.config(); } catch (e) { return null; }
})()"""

JS_PROBE_MEMBERS = """(function () {
  var p = window.__kerf;
  if (!p) return null;
  var own = Object.getOwnPropertyNames(p);
  var out = { own: own, in: [] };
  var want = ['version','config','bounds','state','plank','marks',
              'remaining','pieces','spent','budget','left','done',
              'history','best','expert'];
  for (var i = 0; i < want.length; i++) {
    if (want[i] in p) out.in.push(want[i]);
  }
  return out;
})()"""

JS_MARKS_ALIAS = """(function () {
  var p = window.__kerf;
  function v(k) { var x = p[k]; return (typeof x === 'function') ? x.call(p) : x; }
  var a = v('marks');
  if (!Array.isArray(a) || !a.length) return 'not-array';
  var keep = a[0];
  a[0] = 999999;
  var after = v('marks');
  a[0] = keep;
  return (after && after[0] !== 999999) ? 'ok' : 'aliased';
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
  else if (a && typeof a === 'object') { pat = a.pat; flags = a.flags || 'i'; }
  var re = new RegExp(pat, flags || 'i');
  var els = document.querySelectorAll('button');
  for (var i = 0; i < els.length; i++) {
    var t = ((els[i].innerText || els[i].textContent) || '').trim();
    var lab = els[i].getAttribute('aria-label') || '';
    if (re.test(t) && r_ok(els[i])) {
      return box(els[i], t, lab);
    }
    if (re.test(lab) && r_ok(els[i])) {
      return box(els[i], t, lab);
    }
  }
  return null;
  function r_ok(el) {
    var r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && el.offsetParent !== null && !el.disabled;
  }
  function box(el, t, lab) {
    var r = el.getBoundingClientRect();
    var cx = r.x + r.width / 2, cy = r.y + r.height / 2;
    if (cx < 0 || cy < 0 || cx > window.innerWidth || cy > window.innerHeight) {
      el.scrollIntoView({ block: 'center' });
      r = el.getBoundingClientRect();
      cx = r.x + r.width / 2; cy = r.y + r.height / 2;
    }
    return { text: t, aria: lab, x: cx, y: cy, w: r.width, h: r.height };
  }
})"""

JS_MARK = """(function (m) {
  var want = 'Cut at ' + m + '.';
  var els = document.querySelectorAll('button, [role="button"]');
  for (var i = 0; i < els.length; i++) {
    var lab = els[i].getAttribute('aria-label') || '';
    var t = ((els[i].innerText || els[i].textContent) || '').trim();
    if (lab.indexOf(want) === 0) {
      var r = els[i].getBoundingClientRect();
      if (r.width > 0 && r.height > 0 && els[i].offsetParent !== null) {
        var cx = r.x + r.width / 2, cy = r.y + r.height / 2;
        if (cx < 0 || cy < 0 || cx > window.innerWidth || cy > window.innerHeight) {
          els[i].scrollIntoView({ block: 'center' });
          r = els[i].getBoundingClientRect();
          cx = r.x + r.width / 2; cy = r.y + r.height / 2;
        }
        return { x: cx, y: cy, w: r.width, h: r.height, label: lab, text: t };
      }
    }
  }
  return null;
})"""

JS_MARK_FOCUS = """(function (m) {
  var want = 'Cut at ' + m + '.';
  var els = document.querySelectorAll('button, [role="button"]');
  for (var i = 0; i < els.length; i++) {
    var lab = els[i].getAttribute('aria-label') || '';
    if (lab.indexOf(want) === 0) {
      els[i].focus();
      return document.activeElement === els[i] ? 'focused' : 'unfocused';
    }
  }
  return 'missing';
})"""

JS_CHROME = """(function () {
  var floor = 44;
  var out = { marks: [], small: [], clipped: [], buttons: [] };
  function note(text, r) {
    var iw = window.innerWidth;
    if (Math.min(r.w, r.h) < floor) {
      out.small.push({ text: text, w: r.w, h: r.h });
    }
    if (r.x < 0 || r.x + r.w > iw + 0.5) {
      out.clipped.push({ text: text, x: r.x, w: r.w, iw: iw });
    }
  }
  var els = document.querySelectorAll('button, [role="button"]');
  for (var k = 0; k < els.length; k++) {
    var b = els[k], r = b.getBoundingClientRect();
    var vis = !b.disabled && r.width > 0 && r.height > 0 &&
      b.offsetParent !== null;
    if (!vis) continue;
    var lab = b.getAttribute('aria-label') || '';
    var t = ((b.innerText || b.textContent) || '').trim().slice(0, 40);
    out.buttons.push({ text: t, aria: lab, w: r.width, h: r.height });
    if (/^Cut at \\d+\\./.test(lab)) {
      out.marks.push({ text: lab, w: r.width, h: r.height });
    }
    note(lab || t, { x: r.x, w: r.width, h: r.height });
  }
  return out;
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


def find_mark(page, m):
    return page.evaluate(JS_MARK, m)


def overflow_px(page):
    d = page.evaluate(JS_OVERFLOW)
    return d["sw"] - d["iw"], d


def fresh_ctx(browser, vp, touch, blocked=False, preseed=None):
    kw = {"viewport": {"width": vp[0], "height": vp[1]}}
    if touch:
        kw.update(has_touch=True, is_mobile=True)
    else:
        kw.update(has_touch=False, is_mobile=False)
    bctx = browser.new_context(**kw)
    if blocked:
        bctx.add_init_script(BLOCK_INIT)
    if preseed is not None:
        bctx.add_init_script(
            "try { localStorage.setItem('flambeee-kerf-best', %r); } "
            "catch (e) {}" % preseed)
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
    page.goto(base_url + "/games/kerf.html?seed=%d" % seed,
              wait_until="load", timeout=20000)
    time.sleep(0.3)


def tap_at(page, cdp, x, y, touch, fast=False, sleep=True):
    if touch:
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchStart",
                  "touchPoints": [{"x": x, "y": y, "id": 1}]})
        if sleep:
            time.sleep(0.02 if fast else 0.05)
        cdp.send("Input.dispatchTouchEvent",
                 {"type": "touchEnd", "touchPoints": []})
        if sleep:
            time.sleep(0.05 if fast else 0.15)
    else:
        page.mouse.click(x, y)
        if sleep:
            time.sleep(0.05 if fast else 0.15)


def press_label(page, cdp, touch, label, fast=False):
    b = find_btn(page, label)
    if not b:
        raise RuntimeError("button %r not found" % label)
    tap_at(page, cdp, b["x"], b["y"], touch, fast=fast)
    return b


def tap_mark(page, cdp, touch, m, fast=False, instant=False):
    s = find_mark(page, m)
    if not s:
        raise RuntimeError("mark control for cut %d not found" % m)
    # instant: dispatch and return with no post-tap sleep, so the
    # caller can read the transient post-cut status line while it
    # is still inside the 120 ms guard window.
    tap_at(page, cdp, s["x"], s["y"], touch, fast=True,
           sleep=False) if instant else tap_at(
        page, cdp, s["x"], s["y"], touch, fast=fast)
    if instant:
        return s
    if not fast:
        time.sleep(0.22)
    return s


KEY_FOR = {
    "1": ("1", "Digit1", 49), "2": ("2", "Digit2", 50),
    "3": ("3", "Digit3", 51), "4": ("4", "Digit4", 52),
    "5": ("5", "Digit5", 53), "6": ("6", "Digit6", 54),
    "7": ("7", "Digit7", 55), "8": ("8", "Digit8", 56),
    "u": ("u", "KeyU", 85), "U": ("U", "KeyU", 85),
    "Escape": ("Escape", "Escape", 27),
    "Enter": ("Enter", "Enter", 13), " ": (" ", "Space", 32),
}


def _cdp_key(cdp, key, code, vk, repeat=False):
    cdp.send("Input.dispatchKeyEvent",
             {"type": "keyDown", "key": key, "code": code,
              "windowsVirtualKeyCode": vk, "autoRepeat": repeat})
    time.sleep(0.02)
    cdp.send("Input.dispatchKeyEvent",
             {"type": "keyUp", "key": key, "code": code,
              "windowsVirtualKeyCode": vk})
    time.sleep(0.02)


def key_press(page, cdp, name):
    """Real key input: CDP dispatch when available, else keyboard."""
    if cdp is not None and name in KEY_FOR:
        key, code, vk = KEY_FOR[name]
        _cdp_key(cdp, key, code, vk)
    else:
        page.keyboard.press("Escape" if name == "Escape" else name)


def body_text(page):
    return page.evaluate(JS_TEXT)


def expect_text(page, needle, label, timeout=0.0):
    if timeout > 0:
        # Poll briefly: transient status lines (e.g. the post-cut
        # line shown only inside the 120 ms guard window) still pass
        # when the text is present at any poll.
        seen = []

        def _hit():
            txt = body_text(page)
            seen.append(txt)
            return needle in txt

        if poll(_hit, timeout, interval=0.01):
            return seen[-1]
        raise RuntimeError("%s missing %r in page text" % (label, needle))
    txt = body_text(page)
    if needle not in txt:
        raise RuntimeError("%s missing %r in page text" % (label, needle))
    return txt


def chrome_check(page, label, require_marks=False):
    out = page.evaluate(JS_CHROME)
    probs = []
    if out["small"]:
        probs.append("%s controls under 44px short axis: %s"
                     % (label, out["small"][:4]))
    if out["clipped"]:
        probs.append("%s controls clipped: %s"
                     % (label, out["clipped"][:4]))
    if require_marks and not out["marks"]:
        probs.append("%s no mark controls visible" % label)
    if probs:
        raise RuntimeError("; ".join(probs))
    return ("%d visible buttons, %d mark controls >= 44px short "
            "axis, none clipped" % (len(out["buttons"]),
                                    len(out["marks"])))


def start_run(page, cdp, touch, base_url, seed):
    goto_seed(page, base_url, seed)
    if not wait_state(page, "TITLE", 10.0):
        raise RuntimeError("did not land on TITLE (state=%s)"
                           % page.evaluate(JS_STATE))
    press_label(page, cdp, touch, "^Start$")
    if not wait_state(page, "RUN", 10.0):
        raise RuntimeError("START never entered RUN")


def drive_order_taps(page, cdp, touch, order):
    for m in order:
        tap_mark(page, cdp, touch, m)


def drive_order_keys(page, cdp, order, remaining_fn=None):
    done = []
    for m in order:
        if remaining_fn is not None:
            rem = remaining_fn()
        else:
            rem = sorted(set(_norm_ints(snap(page)["marks"]))
                         - set(done)) if False else None
        if rem is None:
            st = snap(page)
            rem = _norm_ints(st["remaining"]) \
                if st["remaining"] is not None else \
                sorted(set(_norm_ints(st["marks"])) - set(done))
        if m not in rem:
            raise RuntimeError("mark %d not remaining %r" % (m, rem))
        idx = rem.index(m) + 1
        key_press(page, cdp, str(idx))
        time.sleep(0.22)
        done.append(m)


def _norm_ints(raw):
    return [int(x) for x in (raw or [])]


def _norm_pieces(raw):
    out = []
    for pr in (raw or []):
        if not isinstance(pr, (list, tuple)) or len(pr) != 2:
            return None
        out.append([int(pr[0]), int(pr[1])])
    return out


def _norm_page_expert(vec, seed):
    if not isinstance(vec, dict):
        return None, "expert() did not return an object"
    for key in ("seed", "attempts", "cuts", "plank", "gaps", "marks",
                "optimal", "budget", "order", "costs", "score",
                "outcome"):
        if key not in vec:
            return None, "expert vector missing %r (keys=%s)" \
                % (key, sorted(vec.keys()))
    try:
        norm = {
            "seed": int(vec["seed"]),
            "attempts": int(vec["attempts"]),
            "cuts": int(vec["cuts"]),
            "plank": int(vec["plank"]),
            "gaps": _norm_ints(vec["gaps"]),
            "marks": _norm_ints(vec["marks"]),
            "optimal": int(vec["optimal"]),
            "budget": int(vec["budget"]),
            "order": _norm_ints(vec["order"]),
            "costs": _norm_ints(vec["costs"]),
            "score": int(vec["score"]),
            "outcome": str(vec["outcome"]),
        }
    except Exception as exc:
        return None, "expert vector not shaped: %s" % exc
    if norm["seed"] != seed:
        return None, "seed %r != %d" % (norm["seed"], seed)
    return norm, ""


def _expert_diff(norm, want, label):
    probs = []
    for key in ("attempts", "cuts", "plank", "gaps", "marks",
                "optimal", "budget", "order", "costs", "score",
                "outcome"):
        if norm[key] != want[key]:
            probs.append("%s.%s page %r != mirror %r"
                         % (label, key, norm[key], want[key]))
    return probs


_SEED7 = PINNED_VECTORS[7]


def _seed7_deal_asserts(page):
    st = snap(page)
    if st["plank"] != 71:
        raise RuntimeError("seed 7 plank %r != 71" % st["plank"])
    if _norm_ints(st["marks"]) != _SEED7["marks"]:
        raise RuntimeError("seed 7 marks %r != contract"
                           % (st["marks"],))
    if st["budget"] != 217:
        raise RuntimeError("seed 7 budget %r != 217" % st["budget"])
    return st


def _seed7_win_asserts(page, spent=211, excess=0, score=500):
    txt = expect_text(page, "Plank cut.", "WIN heading")
    for needle in ("Saw time used: %d of 217." % spent,
                   "Best possible: 211. Time over best: %d." % excess):
        if needle not in txt:
            raise RuntimeError("END %r absent" % needle)
    m = re.search(r"(No best score yet\.|Best score: \d+\.)", txt)
    if m is None:
        raise RuntimeError("END score line absent (no best copy)")
    if not re.search(r"1\. Cut at 34\. Cost 71\.", txt):
        raise RuntimeError("history row 1 absent")
    st = snap(page)
    if st["spent"] != spent or st["done"] != 7 \
            or _norm_ints(st["history"]) != _SEED7["order"]:
        raise RuntimeError("END probe spent/done/history %r/%r/%r"
                           % (st["spent"], st["done"], st["history"]))
    if st["best"] != score:
        raise RuntimeError("END best %r != score %d (copy %r)"
                           % (st["best"], score, m.group(1)))
    return txt, m.group(1)


# --- leg: mirror (page probe vs mirror) ----------------------------------

def leg_mirror(browser, base_url, deadline):
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        probs = []
        mem = page.evaluate(JS_PROBE_MEMBERS)
        if mem is None:
            raise RuntimeError("window.__kerf absent")
        if set(mem.get("in", [])) != set(PROBE_MEMBERS):
            probs.append("probe members missing %s (own=%s)"
                         % (sorted(set(PROBE_MEMBERS)
                                   - set(mem.get("in", []))),
                            sorted(mem.get("own", []))))
        extra = [k for k in mem.get("own", [])
                 if k not in PROBE_MEMBERS]
        if extra:
            probs.append("probe extra members %s" % sorted(extra))
        st = snap(page)
        if st["version"] != "kerf-v1":
            probs.append("probe version %r != kerf-v1" % st["version"])
        if st["state"] != "TITLE":
            probs.append("probe state %r != TITLE on load" % st["state"])
        if st["plank"] != 71 or _norm_ints(st["marks"]) != _SEED7["marks"]:
            probs.append("TITLE boot preview plank/marks %r/%r"
                         % (st["plank"], st["marks"]))
        if _norm_pieces(st["pieces"]) != [[0, 71]]:
            probs.append("TITLE pieces %r != [[0,71]]" % (st["pieces"],))
        cfg = page.evaluate(JS_CONFIG)
        if not isinstance(cfg, dict):
            probs.append("probe config() missing or misshapen")
        else:
            for name, want in CONFIG_DEFAULTS.items():
                if cfg.get(name) != want:
                    probs.append("config() %s %r != %r"
                                 % (name, cfg.get(name), want))
            if cfg.get("BEST_KEY") != BEST_KEY:
                probs.append("config() BEST_KEY %r != %r"
                             % (cfg.get("BEST_KEY"), BEST_KEY))
        b = page.evaluate(JS_BOUNDS)
        if not isinstance(b, dict):
            probs.append("probe bounds() missing or misshapen")
        else:
            mn, mx, dv = {}, {}, {}
            for name, entry in b.items():
                if not isinstance(entry, dict) or "min" not in entry \
                        or "max" not in entry:
                    probs.append("bounds()[%r] not {min, max}" % name)
                    continue
                mn[name] = entry["min"]
                mx[name] = entry["max"]
                dv[name] = entry.get("default")
            if set(mn) != set(CONFIG_DEFAULTS) \
                    or set(mx) != set(CONFIG_DEFAULTS):
                probs.append("bounds key sets != the 13 numeric keys")
            for name, want in CONFIG_DEFAULTS.items():
                lo, hi = mn.get(name), mx.get(name)
                if lo is None or hi is None or not (lo <= want <= hi):
                    probs.append("bounds %s [%r, %r] excludes default "
                                 "%r" % (name, lo, hi, want))
                if dv.get(name) is not None and dv[name] != want:
                    probs.append("bounds default %s %r != %r"
                                 % (name, dv[name], want))
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("15 probe members at kerf-v1, TITLE boot preview "
                  "plank 71/marks/pieces [[0,71]], config() at "
                  "contract defaults + BEST_KEY, bounds() cover the "
                  "13 numeric keys with min <= default <= max")
        record("mirror-probe", "PASS", detail)
        say("CHECK mirror-probe: PASS %s" % detail)
    except Exception as exc:
        record("mirror-probe", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK mirror-probe: FAIL %s" % exc)
        return False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if time.time() > deadline:
        return False

    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, base_url, 7)
        alias = page.evaluate(JS_MARKS_ALIAS)
        if alias != "ok":
            raise RuntimeError("probe marks alias check: %r" % alias)
        detail = "probe marks copies mutate without affecting live state"
        record("mirror-copies", "PASS", detail)
        say("CHECK mirror-copies: PASS %s" % detail)
    except Exception as exc:
        record("mirror-copies", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK mirror-copies: FAIL %s" % exc)
        return False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if time.time() > deadline:
        return False

    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        details, bad = [], []
        for seed in sorted(PINNED_VECTORS):
            pin = PINNED_VECTORS[seed]
            vec = page.evaluate(JS_EXPERT, seed)
            norm, note = _norm_page_expert(vec, seed)
            if norm is None:
                bad.append("seed %d: %s" % (seed, note))
                continue
            mirror = mirror_deal(seed)
            want = {k: mirror[k] for k in
                    ("attempts", "cuts", "plank", "gaps", "marks",
                     "optimal", "budget", "order", "costs", "score",
                     "outcome")}
            probs = _expert_diff(norm, want, "seed %d" % seed)
            for field in ("attempts", "cuts", "plank", "gaps", "marks",
                          "optimal", "budget", "order", "costs",
                          "score"):
                if norm[field] != pin[field]:
                    probs.append("pin seed %d %s page %r != contract %r"
                                 % (seed, field, norm[field], pin[field]))
            if probs:
                bad.extend(probs)
                continue
            details.append("seed %d attempts %d optimal %d budget %d "
                           "score %d"
                           % (seed, norm["attempts"], norm["optimal"],
                              norm["budget"], norm["score"]))
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = ("pins exact through page expert() ("
                  + "; ".join(details)
                  + "; worked replays in mirror-pure)")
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

    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        bad = []
        for seed in range(1, MIRROR_SEEDS + 1):
            vec = page.evaluate(JS_EXPERT, seed)
            norm, note = _norm_page_expert(vec, seed)
            if norm is None:
                bad.append("seed %d: %s" % (seed, note))
                if len(bad) >= 3:
                    break
                continue
            mirror = mirror_deal(seed)
            want = {k: mirror[k] for k in
                    ("attempts", "cuts", "plank", "gaps", "marks",
                     "optimal", "budget", "order", "costs", "score",
                     "outcome")}
            probs = _expert_diff(norm, want, "seed %d" % seed)
            if probs:
                bad.extend(probs[:4])
                if len(bad) >= 3:
                    break
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = ("page expert(seed) equals mirror bit-exact for "
                  "seeds 1..200 (attempts, cuts, plank, gaps, marks, "
                  "optimal, budget, order, costs, score, outcome); "
                  "200/200")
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


# --- leg: capture (PNG IHDR, re-opened) ---------------------------------

def leg_capture(webdir):
    png = Path(webdir) / "assets" / "game-kerf.png"
    if not png.is_file():
        record("capture", "FAIL", "missing website/assets/game-kerf.png")
        say("CHECK capture: FAIL missing website/assets/game-kerf.png")
        return False
    ihdr = _png_ihdr(png)
    if ihdr != (1280, 800):
        record("capture", "FAIL", "IHDR %r != (1280, 800)" % (ihdr,))
        say("CHECK capture: FAIL IHDR %r != (1280, 800)" % (ihdr,))
        return False
    detail = ("website/assets/game-kerf.png re-opened, IHDR %dx%d "
              "exactly (real 1280x800 capture)" % ihdr)
    record("capture", "PASS", detail)
    say("CHECK capture: PASS %s" % detail)
    return True


# --- browser legs --------------------------------------------------------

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
            start_run(page, None, False, base_url, 7)
            _seed7_deal_asserts(page)
            expect_text(page, "Saw time left: 217. Cuts left: 7 of 7.",
                        "RUN status")
            expect_text(page, "Keys: 1 to 8 cut the remaining marks "
                              "left to right. U undoes. Enter or "
                              "Space starts.", "keys line")
            mk = find_mark(page, 34)
            if not mk or mk["label"] != "Cut at 34. Piece 0 to 71 costs 71.":
                raise RuntimeError("mark 34 accessible name %r"
                                   % (mk or {}).get("label"))
            tap_mark(page, None, False, 34, instant=True)
            expect_text(page, "Cut at 34. Piece 0 to 71 cost 71. "
                              "Saw time left: 146.", "post-cut status",
                        timeout=2.0)
            time.sleep(0.22)
            st = snap(page)
            if st["spent"] != 71 or st["done"] != 1 \
                    or _norm_pieces(st["pieces"]) != [[0, 34], [34, 71]]:
                raise RuntimeError("after cut 34 probe %r" % st)
            mk62 = find_mark(page, 62)
            if not mk62 or "Piece 34 to 71 costs 37." not in mk62["label"]:
                raise RuntimeError("mark 62 repriced label %r"
                                   % (mk62 or {}).get("label"))
            for m in (16, 7, 25, 49, 62, 54):
                tap_mark(page, None, False, m)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("expert taps never reached END")
            _txt, bestline = _seed7_win_asserts(page)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 7 by real taps (expert order 34,16,7,25,49,"
                    "62,54; exact post-cut copy and mark repricing "
                    "asserted) wins at 1280x800: Plank cut., Saw "
                    "time used: 211 of 217., Best possible: 211. "
                    "Time over best: 0., best copy %r, 0 page errors"
                    % bestline)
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
            cdp = bctx.new_cdp_session(page)
            ok_t, note = check_touch_context(page)
            if not ok_t:
                raise RuntimeError("touch context missing: " + note)
            goto_seed(page, base_url, 7)
            if page.evaluate(JS_STATE) != "TITLE":
                raise RuntimeError("did not land on TITLE at 375x667")
            expect_text(page, "Cut every mark. Pay the piece length "
                              "each time.", "TITLE tagline")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("TITLE overflow %dpx" % px)
            chrome_check(page, "TITLE")
            press_label(page, cdp, True, "^Start$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("touch Start never entered RUN")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("RUN overflow %dpx" % px)
            r_chrome = chrome_check(page, "RUN", require_marks=True)
            tap_mark(page, cdp, True, 34, instant=True)
            expect_text(page, "Cut at 34. Piece 0 to 71 cost 71. "
                              "Saw time left: 146.", "touch post-cut",
                        timeout=2.0)
            if snap(page)["spent"] != 71:
                raise RuntimeError("touch cut 34 did not land")
            time.sleep(0.22)
            for m in (16, 7, 25, 49, 62, 54):
                tap_mark(page, cdp, True, m)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("taps never reached END at 375")
            _txt, bestline = _seed7_win_asserts(page)
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            e_chrome = chrome_check(page, "END")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 7 win at 375x667 by real touches (touch "
                    "Start, tap mark 34 with exact post-cut status, "
                    "taps finish; Plank cut., 211 of 217., best copy "
                    "%r), 0px overflow TITLE/RUN/END, chrome >= 44px "
                    "(%s; %s), 0 page errors" % (bestline, r_chrome,
                                                 e_chrome))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-375-win", body)


def leg_play_320_lose(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_B, True)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            ok_t, note = check_touch_context(page)
            if not ok_t:
                raise RuntimeError("touch context missing: " + note)
            start_run(page, cdp, True, base_url, 7)
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("RUN overflow %dpx" % px)
            chrome_check(page, "RUN", require_marks=True)
            for m in (7, 16, 25, 34):
                tap_mark(page, cdp, True, m)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("left-to-right never reached END")
            txt = expect_text(page, "Out of saw time.", "LOSE heading")
            for needle in ("Saw time used: 236 of 217.",
                           "Cuts finished: 4 of 7."):
                if needle not in txt:
                    raise RuntimeError("END %r absent (got %r)"
                                       % (needle, txt[:400]))
            st = snap(page)
            if st["spent"] != 236 or st["done"] != 4 or st["left"] != -19:
                raise RuntimeError("lose probe spent/done/left %r/%r/%r"
                                   % (st["spent"], st["done"], st["left"]))
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            ch = chrome_check(page, "END lose")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 7 budget-out lose by 4 real touches "
                    "left-to-right at 320x568 (Out of saw time., Saw "
                    "time used: 236 of 217., Cuts finished: 4 of 7., "
                    "probe left -19), 0px overflow, chrome >= 44px "
                    "(%s), 0 page errors" % ch)
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-320-lose", body)


def leg_keyboard_win(browser, base_url, deadline):
    def body():
        notes = []
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            goto_seed(page, base_url, 7)
            key_press(page, cdp, "1")
            time.sleep(0.2)
            if page.evaluate(JS_STATE) != "TITLE":
                raise RuntimeError("number key on TITLE left TITLE")
            page.keyboard.press("Space")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("Space on TITLE never entered RUN")
            # Focus parity: focus mark 34, Enter cuts exactly it.
            foc = page.evaluate(JS_MARK_FOCUS, 34)
            if foc != "focused":
                raise RuntimeError("mark 34 focus: %r" % foc)
            expect_text(page, "Piece 0 to 71. Cut at 34 costs 71.",
                        "focus preview")
            page.keyboard.press("Enter")
            time.sleep(0.3)
            st = snap(page)
            if _norm_ints(st["history"]) != [34] or st["spent"] != 71:
                raise RuntimeError("focus Enter cut wrong: %r" % st)
            notes.append("focus parity: mark 34 focused (preview "
                         "`Piece 0 to 71. Cut at 34 costs 71.`), "
                         "Enter cuts exactly it")
            # Rest by number keys alone (index among remaining).
            drive_order_keys(page, cdp, [16, 7, 25, 49, 62, 54])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("key win never reached END")
            _txt, bestline = _seed7_win_asserts(page)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("keys alone: Space start, focus+Enter first "
                         "cut, number keys finish seed 7 win (best "
                         "copy %r), TITLE number key no-op" % bestline)
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        return "; ".join(notes)
    return _run_leg("keyboard-win", body)


def leg_number_key(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 7)
            key_press(page, cdp, "1")
            time.sleep(0.3)
            st = snap(page)
            if _norm_ints(st["history"]) != [7] or st["spent"] != 71:
                raise RuntimeError("key 1 first cut wrong: %r" % st)
            # Index-among-remaining: key 1 again cuts the NEW
            # smallest remaining mark (16), not ruler position 1.
            key_press(page, cdp, "1")
            time.sleep(0.3)
            st = snap(page)
            if _norm_ints(st["history"]) != [7, 16] or st["spent"] != 135:
                raise RuntimeError("key 1 second cut wrong: %r" % st)
            # Key beyond the remaining count (5 left) is a no-op.
            key_press(page, cdp, "8")
            time.sleep(0.3)
            st = snap(page)
            if _norm_ints(st["history"]) != [7, 16] or st["spent"] != 135:
                raise RuntimeError("key 8 beyond remaining changed "
                                   "state: %r" % st)
            # Key 5 of 5 remaining cuts the largest (62).
            key_press(page, cdp, "5")
            time.sleep(0.3)
            st = snap(page)
            if _norm_ints(st["history"]) != [7, 16, 62]:
                raise RuntimeError("key 5 cut wrong: %r" % st)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("number-key index-among-remaining: key 1 cuts 7 "
                    "(spent 71), key 1 again cuts new smallest 16 "
                    "(spent 135), key 8 beyond 5 remaining is a "
                    "no-op, key 5 cuts 62; history [7, 16, 62], "
                    "0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("number-key-leg", body)


def _excess_win_leg(browser, base_url, deadline, name, target_excess,
                    want_score):
    def body():
        deal, order = find_excess_order(target_excess, 500)
        if deal is None:
            raise RuntimeError("mirror found no order with excess %d "
                               "in seeds 1..500" % target_excess)
        costs = replay_order(order, deal["plank"])
        if sum(costs) != deal["optimal"] + target_excess:
            raise RuntimeError("mirror excess order total wrong")
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, deal["seed"])
            drive_order_taps(page, None, False, order)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("excess-%d order never reached END"
                                   % target_excess)
            txt = expect_text(page, "Plank cut.", "WIN heading")
            for needle in ("Saw time used: %d of %d."
                           % (deal["optimal"] + target_excess,
                              deal["budget"]),
                           "Best possible: %d. Time over best: %d."
                           % (deal["optimal"], target_excess)):
                if needle not in txt:
                    raise RuntimeError("END %r absent" % needle)
            st = snap(page)
            if st["spent"] != deal["optimal"] + target_excess \
                    or st["best"] != want_score:
                raise RuntimeError("probe spent/best %r/%r want %d/%d"
                                   % (st["spent"], st["best"],
                                      deal["optimal"] + target_excess,
                                      want_score))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed %d order %r (mirror-found, excess %d) by "
                    "taps wins: spent %d of %d, Time over best: %d., "
                    "score/best %d, 0 page errors"
                    % (deal["seed"], order, target_excess,
                       deal["optimal"] + target_excess,
                       deal["budget"], target_excess, want_score))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg(name, body)


def leg_budget_exact(browser, base_url, deadline):
    return _excess_win_leg(browser, base_url, deadline,
                           "budget-exact-win", SLACK, 380)


def leg_excess3(browser, base_url, deadline):
    return _excess_win_leg(browser, base_url, deadline,
                           "excess3-win", 3, 440)


def leg_undo(browser, base_url, deadline):
    def body():
        notes = []
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 7)
            pre = snap(page)
            # Empty undo first.
            press_label(page, None, False, "^Undo$")
            time.sleep(0.3)
            st = snap(page)
            if st["spent"] != 0 or st["done"] != 0:
                raise RuntimeError("empty undo changed state: %r" % st)
            expect_text(page, "Nothing to take back.", "empty undo")
            notes.append("empty undo: `Nothing to take back.`, no "
                         "state change")
            # Cut 34 fast, undo immediately (inside the guard
            # window; undo stays live there per contract 1.5).
            tap_mark(page, cdp, False, 34, fast=True)
            time.sleep(0.02)
            press_label(page, None, False, "^Undo$", fast=True)
            time.sleep(0.3)
            st = snap(page)
            if st["spent"] != pre["spent"] or st["done"] != 0 \
                    or _norm_ints(st["history"]) != [] \
                    or _norm_pieces(st["pieces"]) != [[0, 71]] \
                    or _norm_ints(st["remaining"]) != _SEED7["marks"]:
                raise RuntimeError("guard-window undo did not "
                                   "restore exactly: %r" % st)
            expect_text(page, "Cut taken back.", "undo ok")
            notes.append("undo inside guard window restores spent/"
                         "pieces/remaining/history exactly with "
                         "`Cut taken back.`")
            # Re-commit, undo by keyboard U after guard expiry.
            tap_mark(page, cdp, False, 34)
            key_press(page, cdp, "u")
            time.sleep(0.3)
            st = snap(page)
            if st["spent"] != 0 or st["done"] != 0:
                raise RuntimeError("key U undo failed: %r" % st)
            notes.append("key U undo after re-commit restores")
            # Two cuts, one undo: single level only.
            tap_mark(page, cdp, False, 34)
            tap_mark(page, cdp, False, 16)
            st = snap(page)
            if st["spent"] != 105 or st["done"] != 2:
                raise RuntimeError("two-cut setup wrong: %r" % st)
            press_label(page, None, False, "^Undo$")
            time.sleep(0.3)
            st = snap(page)
            if st["spent"] != 71 or _norm_ints(st["history"]) != [34]:
                raise RuntimeError("undo to one-cut state wrong: %r"
                                   % st)
            press_label(page, None, False, "^Undo$")
            time.sleep(0.3)
            st = snap(page)
            if st["spent"] != 71 or st["done"] != 1:
                raise RuntimeError("second undo crossed single level:"
                                   " %r" % st)
            expect_text(page, "Nothing to take back.", "second undo")
            notes.append("single-level: undo after cuts 34,16 "
                         "returns to spent 71/history [34]; second "
                         "undo reads `Nothing to take back.`")
            # No-cross-END: finish a losing run, undo must not act.
            for m in (7, 16, 25):
                # remaining after [34]: cut left-to-right rest
                pass
            # Current state: done [34], spent 71. Drive to lose by
            # left-to-right from here would need fresh run; use a
            # fresh page instead below via lose path on same page:
            # restart is not available mid-run, so reload seed 7.
            goto_seed(page, base_url, 7)
            if not wait_state(page, "TITLE", 10.0):
                raise RuntimeError("reload to TITLE failed (undo leg)")
            press_label(page, cdp, False, "^Start$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("restart never entered RUN")
            for m in (7, 16, 25, 34):
                tap_mark(page, cdp, False, m)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("lose never reached END")
            key_press(page, cdp, "u")
            time.sleep(0.3)
            undo_btn = find_btn(page, "^Undo$")
            if undo_btn is not None:
                page.mouse.click(undo_btn["x"], undo_btn["y"])
                time.sleep(0.3)
            st = snap(page)
            if page.evaluate(JS_STATE) != "END" or st["spent"] != 236 \
                    or st["done"] != 4:
                raise RuntimeError("undo crossed END: state/spent/"
                                   "done %r/%r/%r"
                                   % (page.evaluate(JS_STATE),
                                      st["spent"], st["done"]))
            notes.append("no-cross-END: U (and Undo button if "
                         "present: %s) on END lose changes nothing "
                         "(spent 236, done 4)" % (undo_btn is not None))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return "; ".join(notes) + ", 0 page errors"
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("undo-leg", body)


def leg_guard(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 7)
            tap_mark(page, None, False, 34, fast=True)
            time.sleep(0.02)
            tap_mark(page, None, False, 16, fast=True)
            time.sleep(0.3)
            st = snap(page)
            if st["done"] != 1 or st["spent"] != 71 \
                    or _norm_ints(st["history"]) != [34]:
                raise RuntimeError("guard failed: second gesture "
                                   "committed: %r" % st)
            tap_mark(page, None, False, 16)
            st = snap(page)
            if st["done"] != 2 or st["spent"] != 105:
                raise RuntimeError("post-guard commit did not land: "
                                   "%r" % st)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("double-fire collapse: first tap commits cut 34 "
                    "(spent 71), second tap inside the 120 ms guard "
                    "is ignored (done stays 1), a tap after expiry "
                    "commits cut 16 (spent 105), 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("guard-leg", body)


def leg_reload_title(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 7)
            drive_order_taps(page, None, False, _SEED7["order"])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("win never reached END")
            st = snap(page)
            if st["best"] != 500:
                raise RuntimeError("best not persisted at END: %r"
                                   % (st["best"],))
            press_label(page, None, False, "^Again$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("AGAIN never re-entered RUN")
            st2 = snap(page)
            if st2["spent"] != 0 or st2["done"] != 0 \
                    or _norm_ints(st2["history"]) != [] \
                    or _norm_ints(st2["marks"]) != _SEED7["marks"] \
                    or st2["plank"] != 71 or st2["best"] != 500:
                raise RuntimeError("Again did not re-deal identical "
                                   "boot seed: %r" % st2)
            tap_mark(page, None, False, 34)
            if snap(page)["done"] != 1:
                raise RuntimeError("pre-reload cut did not commit")
            page.reload(wait_until="load", timeout=20000)
            time.sleep(0.3)
            if not wait_state(page, "TITLE", 10.0):
                raise RuntimeError("reload did not return to TITLE "
                                   "(state=%s)"
                                   % page.evaluate(JS_STATE))
            expect_text(page, "Cut every mark. Pay the piece length "
                              "each time.", "TITLE tagline reload")
            st3 = snap(page)
            if st3["spent"] != 0 or st3["done"] != 0:
                raise RuntimeError("reload leaked run state: %r" % st3)
            if st3["best"] != 500:
                raise RuntimeError("best not persisted across reload:"
                                   " %r" % (st3["best"],))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("Again re-deals identical seed 7 (marks/plank "
                    "exact, spent 0, history empty, best 500 kept); "
                    "mid-run reload returns to TITLE with no leaked "
                    "state, best 500 persisted, 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("reload-title", body)


def leg_blocked_storage(browser, base_url, deadline):
    def body():
        notes = []
        # Blocked storage.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False, blocked=True)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cons = []
            page.on("console",
                    lambda m: cons.append(m.text)
                    if m.type == "error" else None)
            goto_seed(page, base_url, 7)
            probe = page.evaluate(
                "(function () { try { void window.localStorage;"
                " return 'open'; } catch (e) { return 'blocked'; } })()")
            if probe != "blocked":
                raise RuntimeError("storage block not in force "
                                   "(probe=%r)" % probe)
            press_label(page, None, False, "^Start$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("START never entered RUN (blocked)")
            drive_order_taps(page, None, False, _SEED7["order"])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("blocked-storage win never ended")
            txt = body_text(page)
            if "Plank cut." not in txt:
                raise RuntimeError("blocked END win heading absent")
            m = re.search(r"(No best score yet\.|Best score: \d+\.)",
                          txt)
            if m is None:
                raise RuntimeError("blocked END best line absent")
            notes.append("blocked storage: full win completes, END "
                         "copy %r (silent denial)" % m.group(1))
            real_errs = [e for e in errs if "blocked" not in e.lower()]
            if real_errs:
                raise RuntimeError("page errors under blocked "
                                   "storage: %s" % real_errs[:3])
            if cons:
                raise RuntimeError("console errors under blocked "
                                   "storage: %s" % cons[:3])
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")
        # Stored best above the win score stays displayed.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False,
                         preseed="600")
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 7)
            drive_order_taps(page, None, False, _SEED7["order"])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("stored-best win never ended")
            txt = body_text(page)
            if "Best score: 600." not in txt:
                raise RuntimeError("stored END does not show "
                                   "`Best score: 600.` (got %r)"
                                   % txt[:400])
            if snap(page)["best"] != 600:
                raise RuntimeError("stored best probe %r != 600"
                                   % snap(page)["best"])
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("stored best 600: END shows `Best score: "
                         "600.` after a 500 win, probe best 600")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")
        # Corrupt stored value sanitizes to 0, run still records.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False,
                         preseed="garbage")
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cons = []
            page.on("console",
                    lambda m: cons.append(m.text)
                    if m.type == "error" else None)
            start_run(page, None, False, base_url, 7)
            drive_order_taps(page, None, False, _SEED7["order"])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("corrupt-storage win never ended")
            txt = body_text(page)
            if "Plank cut." not in txt:
                raise RuntimeError("corrupt END win heading absent")
            m = re.search(r"(No best score yet\.|Best score: \d+\.)",
                          txt)
            if m is None:
                raise RuntimeError("corrupt END best line absent")
            bNow = snap(page)["best"]
            if bNow not in (500, 0):
                raise RuntimeError("corrupt best probe %r not in "
                                   "(500, 0)" % bNow)
            if m.group(1) == "Best score: 500." and bNow != 500:
                raise RuntimeError("corrupt display/probe mismatch")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            if cons:
                raise RuntimeError("console errors under corrupt "
                                   "storage: %s" % cons[:3])
            notes.append("corrupt stored value: win completes, END "
                         "copy %r, probe best %r, 0 console/page "
                         "errors" % (m.group(1), bNow))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        return "; ".join(notes)
    return _run_leg("blocked-storage", body)


def leg_network(browser, base_url, deadline):
    def body():
        notes = []
        for label, vp, touch in (("1280x800", VIEWPORT_DESKTOP, False),
                                 ("375x667", VIEWPORT_A, True)):
            bctx = fresh_ctx(browser, vp, touch)
            try:
                page = bctx.new_page()
                cdp = bctx.new_cdp_session(page) if touch else None
                errs = []
                page.on("pageerror", lambda e: errs.append(str(e)))
                cons = []
                page.on("console",
                        lambda m: cons.append(m.text)
                        if m.type == "error" else None)
                reqs = []
                page.on("request", lambda r: reqs.append(r.url))
                start_run(page, cdp, touch, base_url, 7)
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
                    raise RuntimeError("offline proof fetch %r" % got)
                n0 = len(reqs)
                drive_order_taps(page, cdp, touch, _SEED7["order"])
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                if "Plank cut." not in body_text(page):
                    raise RuntimeError("END win absent at " + label)
                post = reqs[n0:]
                if post:
                    raise RuntimeError("post-load requests at %s: %s"
                                       % (label, post[:4]))
                if errs:
                    raise RuntimeError("page errors: %s" % errs[:3])
                real_cons = [c for c in cons
                             if "ERR_INTERNET_DISCONNECTED" not in c
                             and "__offline-proof__" not in c]
                if real_cons:
                    raise RuntimeError("console errors at %s: %s"
                                       % (label, real_cons[:3]))
                notes.append("%s: block proven (navigator.onLine "
                             "false, proof fetch refused), full win "
                             "with 0 post-load requests, 0 console/"
                             "page errors" % label)
            finally:
                try:
                    bctx.close()
                except Exception:
                    pass
            if time.time() > deadline:
                raise RuntimeError("wall budget exhausted mid-leg")
        return "; ".join(notes)
    return _run_leg("network", body)


def leg_overflow_44(browser, base_url, deadline):
    def body():
        notes = []
        for label, vp, touch in (("1280x800", VIEWPORT_DESKTOP, False),
                                 ("375x667", VIEWPORT_A, True),
                                 ("320x568", VIEWPORT_B, True)):
            bctx = fresh_ctx(browser, vp, touch)
            try:
                page = bctx.new_page()
                errs = []
                page.on("pageerror", lambda e: errs.append(str(e)))
                cdp = bctx.new_cdp_session(page) if touch else None
                goto_seed(page, base_url, 7)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("TITLE overflow %dpx at %s"
                                       % (px, label))
                t_chrome = chrome_check(page, "TITLE " + label)
                press_label(page, cdp, touch, "^Start$")
                if not wait_state(page, "RUN", 10.0):
                    raise RuntimeError("Start never entered RUN at "
                                       + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("RUN overflow %dpx at %s"
                                       % (px, label))
                r_chrome = chrome_check(page, "RUN " + label,
                                        require_marks=True)
                tap_mark(page, cdp, touch, 34)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("RUN after-cut overflow %dpx "
                                       "at %s" % (px, label))
                a_chrome = chrome_check(page, "RUN after-cut " + label,
                                        require_marks=True)
                for m in (16, 7, 25, 49, 62, 54):
                    tap_mark(page, cdp, touch, m)
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("END overflow %dpx at %s"
                                       % (px, label))
                if "Plank cut." not in body_text(page):
                    raise RuntimeError("win heading absent at " + label)
                e_chrome = chrome_check(page, "END " + label)
                if errs:
                    raise RuntimeError("page errors: %s" % errs[:3])
                notes.append("%s: TITLE/RUN/RUN after-cut/END win "
                             "all 0px horizontal overflow; every "
                             "visible control >= 44px short axis "
                             "and unclipped (%s; %s; %s; %s), 0 page "
                             "errors" % (label, t_chrome, r_chrome,
                                         a_chrome, e_chrome))
            finally:
                try:
                    bctx.close()
                except Exception:
                    pass
            if time.time() > deadline:
                raise RuntimeError("wall budget exhausted mid-leg")
        return "; ".join(notes)
    return _run_leg("overflow-44", body)


BROWSER_RUNNERS = {
    "play-1280-win": leg_play_1280_win,
    "play-375-win": leg_play_375_win,
    "play-320-lose": leg_play_320_lose,
    "keyboard-win": leg_keyboard_win,
    "number-key-leg": leg_number_key,
    "budget-exact-win": leg_budget_exact,
    "excess3-win": leg_excess3,
    "undo-leg": leg_undo,
    "guard-leg": leg_guard,
    "reload-title": leg_reload_title,
    "blocked-storage": leg_blocked_storage,
    "network": leg_network,
    "overflow-44": leg_overflow_44,
}


# --- leg: roster (grep gate over dev/*.py) ------------------------------
# Classified exceptions, each named in writing (contract section 3:
# fixtures are excluded only by explicit paths, never by silent skip):
#   1. kerf-proof.py itself: this gate names the retired values it
#      hunts (cache 61, 21-game) in its own source.
#   2. Red-anchor finding text in every harness: lines carrying a
#      RED FINDING / red anchor marker name the base value on purpose.
#   3. live-channel-proof.py release-wave items: HERO_PARAGRAPH and
#      HUB_VERSION pin the SERVED hub and move only in the release
#      wave; the "Cache version 61" What's New prose is likewise
#      release-wave copy (collision map, Session 104).
#   4. Historical hero-string probes: predecessor harnesses keep the
#      retired hero string in a HERO_TWENTY_ONE constant as a named
#      negative probe alongside the live twenty-two line; tint-proof
#      marks its retired probe with "# historical".

RETIRED_CACHE_TOKEN = "61"
RETIRED_GAMES_TOKEN = "21"

RED_MARKERS = ("RED FINDING", "red-anchor", "red anchor", "RED-ANCHOR",
               "RED:")

EXCEPTIONS = [
    ("kerf-proof.py", None,
     "own grep-gate source names the retired values it hunts"),
    ("live-channel-proof.py", 'HERO_PARAGRAPH = "Twenty-one games',
     "release-wave item: served hero paragraph (collision map)"),
    ("live-channel-proof.py", "release-wave",
     "release-wave commentary for HUB_VERSION/hero/prose"),
    ("tint-proof.py", "# historical",
     "retired hero string kept as a named historical probe"),
]

EXPECT_RE = re.compile(r"(==|!=|>=|<=|(?<![\w.])=(?!=)|want|expect|"
                       r"CACHE_VERSION)", re.I)
GAME_CTX_RE = re.compile(r"games?|cards?|roster|GAMES|CARDS", re.I)


def _classified(fname, line):
    if "HERO_TWENTY_ONE =" in line:
        return True  # historical hero probe constant (see above)
    for name, sub, _reason in EXCEPTIONS:
        if fname == name and (sub is None or sub in line):
            return True
    return False


def _live_oldcache_lines(text, fname):
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if "cache" not in low:
            continue
        if not re.search(r"\b%s\b" % RETIRED_CACHE_TOKEN, line):
            continue
        if not EXPECT_RE.search(line):
            continue
        if any(m in line for m in RED_MARKERS):
            continue
        if _classified(fname, line):
            continue
        out.append(lineno)
    return out


def _live_oldgame_lines(text, fname):
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if not GAME_CTX_RE.search(line):
            continue
        if not re.search(r"\b%s\b" % RETIRED_GAMES_TOKEN, line):
            continue
        hit = False
        if re.search(r"(GAMES_EXPECTED|EXPECTED_GAMES|"
                     r"EXPECTED_GAME_CARDS|GAME_PAGE_COUNT|"
                     r"PAGE_COUNT|URL_COUNT|GAMES)\s*=\s*21\b", line):
            hit = True
        elif re.search(r"!=\s*21\b", line) and ("card" in line.lower()
                                                or "game" in line.lower()):
            hit = True
        elif re.search(r"\b21 (games|cards)\b", line, re.I):
            hit = True
        elif re.search(r"Twenty-one games", line):
            hit = True
        if not hit:
            continue
        if any(m in line for m in RED_MARKERS):
            continue
        if _classified(fname, line):
            continue
        out.append(lineno)
    return out


def leg_roster(devdir):
    fails = []
    scanned = 0
    cache_hits = []
    game_hits = []
    excepted = []
    for path in sorted(Path(devdir).glob("*.py")):
        scanned += 1
        try:
            text = path.read_text(errors="replace")
        except Exception as exc:
            fails.append("%s unreadable: %s" % (path.name, exc))
            continue
        for ln in _live_oldcache_lines(text, path.name):
            cache_hits.append("%s:%d" % (path.name, ln))
        for ln in _live_oldgame_lines(text, path.name):
            game_hits.append("%s:%d" % (path.name, ln))
        for name, sub, reason in EXCEPTIONS:
            if path.name == name:
                for i, line in enumerate(text.splitlines(), 1):
                    if sub is None or sub in line:
                        if (RETIRED_CACHE_TOKEN in line
                                or RETIRED_GAMES_TOKEN in line):
                            excepted.append("%s:%d (%s)"
                                            % (path.name, i, reason))
    if cache_hits:
        fails.append("live cache-61 pins remain: %s"
                     % ", ".join(cache_hits[:12]))
    if game_hits:
        fails.append("live 21-game pins remain: %s"
                     % ", ".join(game_hits[:12]))
    if fails:
        record("roster", "FAIL", "; ".join(fails))
        say("CHECK roster: FAIL %s" % "; ".join(fails))
        return False
    detail = ("0 live retired-cache pins and 0 live retired-game pins across "
              "%d dev/*.py files; classified exceptions named in "
              "source: kerf-proof.py own gate, red-anchor finding "
              "text in every harness, live-channel release-wave "
              "hero/HUB_VERSION/prose, historical hero probes; %d "
              "excepted line(s) observed" % (scanned, len(excepted)))
    record("roster", "PASS", detail)
    say("CHECK roster: PASS 0 live retired-cache / 0 live retired-game pins "
        "across %d files (%d classified excepted line(s))"
        % (scanned, len(excepted)))
    return True


# --- red anchor (contract section 3: exactly 7 findings) ----------------

def red_findings(repo, base):
    """Read the base tree from git; name the exact missing findings."""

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
    game_file = "website/games/kerf.html"
    if not exists(game_file):
        findings.append(
            "RED FINDING 1/7: missing game file at base %s (%s)"
            % (base, game_file))
    hub = show("website/index.html")
    haul_i = hub.find('<div class="game-name">HAUL</div>')
    kerf_i = hub.find('<div class="game-name">KERF</div>')
    if haul_i < 0 or kerf_i < 0 or not haul_i < kerf_i:
        findings.append(
            "RED FINDING 2/7: missing hub card for KERF after HAUL "
            "at base %s (no KERF card in #games after HAUL)" % base)
    if not exists("website/assets/game-kerf.png"):
        findings.append(
            "RED FINDING 3/7: missing capture at base %s "
            "(website/assets/game-kerf.png)" % base)
    if "Twenty-two games, one arcade." not in hub:
        findings.append(
            "RED FINDING 4/7: hero not twenty-two at base %s (hub "
            "still reads \"Twenty-one games, one arcade.\")" % base)
    sw = show("website/sw.js")
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw or "")
    bv = int(m.group(1)) if m else None
    if bv != 62:
        findings.append(
            "RED FINDING 5/7: CACHE_VERSION still %s at base %s "
            "(want 62)" % (bv, base))
    pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw or "", re.S)
    entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
    if not (len(entries) == 35 and "./games/kerf.html" in entries):
        findings.append(
            "RED FINDING 6/7: precache still %d with no "
            "'./games/kerf.html' entry at base %s (want 35 with kerf "
            "after haul)" % (len(entries), base))
    smap = show("website/sitemap.xml")
    locs = re.findall(r"<loc>", smap or "")
    if not (len(locs) == 29 and "games/kerf.html" in (smap or "")):
        findings.append(
            "RED FINDING 7/7: sitemap still %d locs with no "
            "games/kerf.html loc at base %s (want 29 with kerf after "
            "haul)" % (len(locs), base))
    return findings


def launch_browser(pw):
    try:
        return pw.chromium.launch(headless=True)
    except Exception as exc:
        msg = str(exc).lower()
        if ("executable" not in msg and "has not been downloaded" not in msg
                and "doesn't exist" not in msg):
            raise
        import shutil
        for cand in ("/usr/bin/chromium", shutil.which("chromium") or "",
                     shutil.which("google-chrome") or ""):
            if cand and Path(cand).is_file():
                return pw.chromium.launch(
                    headless=True, executable_path=cand,
                    args=["--no-sandbox", "--disable-dev-shm-usage"])
        raise


# --- main -----------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="KERF proof harness "
                                 "(Story 277)")
    ap.add_argument("--root", default=None,
                    help="repo root (or website/ dir) under test")
    ap.add_argument("--webdir", default=None,
                    help="website/ directory under test")
    ap.add_argument("--red-anchor", nargs="?", const=RED_BASE,
                    default=None, help="run the red anchor against BASE")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT,
                    help="preferred loopback port")
    ap.add_argument("--leg", default=None,
                    choices=("static", "mirror", "balance", "browser",
                             "capture", "roster") + BROWSER_LEGS,
                    help="run one leg only (a narrowed run never "
                         "claims full PASS on the legs it skipped)")
    ap.add_argument("--balance-full", action="store_true",
                    help="balance seeds 1..2000 (the default on a "
                         "full run; kept for parity with siblings)")
    args = ap.parse_args()

    t_start = time.time()
    deadline = t_start + RUN_BUDGET_S
    repo = repo_root()
    red_mode = args.red_anchor is not None
    port = args.port

    say("Story 277 KERF proof harness [python: %s]" % sys.executable)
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

    want_static = args.leg in (None, "static")
    want_balance = args.leg in (None, "balance")
    want_roster = args.leg in (None, "roster")
    want_capture = args.leg in (None, "static", "capture")
    want_mirror = args.leg in (None, "mirror", "browser") or \
        args.leg in BROWSER_LEGS
    want_pure = args.leg in (None, "mirror", "balance")
    if args.leg == "browser":
        selected = list(BROWSER_LEGS)
        want_mirror = True
        want_static = False
        want_balance = False
        want_roster = False
        want_capture = False
    elif args.leg in BROWSER_LEGS:
        selected = [args.leg]
        want_mirror = True
        want_static = False
        want_balance = False
        want_roster = False
        want_capture = False
    elif args.leg is None:
        selected = list(BROWSER_LEGS)
        want_static = want_balance = want_roster = want_mirror = True
        want_pure = True
        want_capture = True
    else:
        selected = []
        want_mirror = False

    if want_static:
        leg_static(webdir)
    if want_capture:
        leg_capture(webdir)
    if want_pure:
        leg_mirror_pure()
    if want_balance:
        leg_balance(range(1, BALANCE_SEEDS + 1))
    if want_roster:
        leg_roster(repo / "dev")

    if not want_mirror and not selected:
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
    if not wait_http(base_url + "/games/kerf.html"):
        say("FAIL: local server did not answer on /games/kerf.html")
        stop_server(httpd, thread)
        say("server released on port %d" % bound)
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL

    try:
        with sync_playwright() as pw:
            try:
                browser = launch_browser(pw)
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
