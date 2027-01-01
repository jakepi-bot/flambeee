#!/usr/bin/env python3
"""HAUL proof harness (Story 273, Session 103, Kai).

Legs (binding order): static, mirror, balance, browser, capture, roster.
  static    single self-contained website/games/haul.html, zero network
            tokens, no inline handlers, exactly one storage key literal
            flambeee-haul-best, CONFIG with the 16 numeric keys plus
            BEST_KEY (CONFIG_MIN/CONFIG_MAX cover the 16 with
            min <= default <= max), canonical mulberry32 block
            byte-identical to stow.html lines 195-203, frozen 11-road
            list in contract order, probe window.__haul version
            haul-v1 with all section 1.3 members, section 1.10 copy
            exact, zero em dashes, 7 standing head elements; hub
            surface: 21 game cards with HAUL right after ONEWAY, hero
            twenty-one, capture IHDR 1280x800, cache 62 on sw.js line
            21, precache 35 with haul after oneway, sitemap 29 with
            haul after oneway.
  mirror    independent Python mulberry32 + deal + move + BFS solver
            written from contract sections 1.1 to 1.3 without reading
            the game file's logic: canonical mulberry32(7) draws,
            contract Examples 1-3, pinned vectors 7/42/1371 field
            exact with worked pile sequences, E8 pile integrity after
            every move in every replay; page probe expert(seed) equals
            the mirror field for field (piles, dealSeed, tries,
            optimal, budget, moves, score, outcome) for seeds 1..200
            and the three pins, probe copies are not aliased.
  balance   mirror over seeds 1..2000 with the section 1.11 policies
            (expert, greedy, naive, seeded random) and every threshold
            enforced verbatim. BALANCE_SEEDS 2000, MIRROR_SEEDS 200
            (contract 3.5). Any miss is FAIL 1, never a re-pin.
  browser   real Chromium, real taps and keys, no state drivers on the
            play path: seed 7 full win by keys and by taps at 1280x800,
            touch full win at 375x667, budget-out lose at 320x568,
            dead-board lose, undo ok and empty, illegal pick, deselect,
            non-neighbor reselect, reload to TITLE with best persisted,
            blocked storage, keyboard parity, double-commit guard,
            zero horizontal overflow in TITLE/RUN/END at 1280x800,
            375x667 and 320x568, 44 px site targets on the short axis,
            zero post-load network requests, zero page errors.
  capture   re-opens website/assets/game-haul.png and asserts IHDR
            1280x800.
  roster    grep gate: zero live cache-60 pins and zero live 20-game
            pins under dev/*.py outside the classified exceptions
            named in this file (red-anchor finding text, the
            release-wave live-channel hero/HUB_VERSION, the discovery
            served-heading normalization, this harness's own gate
            code).

Red anchor: --red-anchor dbde784 exits 2 naming exactly the 8
findings (game file, probe, hub card, capture, hero twenty-one,
cache 61, precache 34, sitemap 28).
Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3. Port preflight bind
before spawn; a busy port refuses, spawns nothing, kills nothing.
RUN_BUDGET_S 900. DEFAULT_PORT 8967 (8966 is oneway).
Zero website bytes written.

Runs under:
    env -u PYTHONPATH python3 dev/haul-proof.py [--root PATH]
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
from collections import deque
from pathlib import Path

_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_HAUL_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_HAUL_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv, _reexec_env)
    except OSError:
        pass

RUN_BUDGET_S = 900
VIEWPORT_DESKTOP = (1280, 800)
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
DEFAULT_PORT = 8967
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
RED_BASE = "dbde784"
CHROME_FLOOR_PX = 44.0
BALANCE_SEEDS = 2000
MIRROR_SEEDS = 200

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No browser legs ran."
)

# --- contract tables (design handoff sections 1.1-1.11, 2.1-2.2) -------
NSITES = 8
GOAL_SITE = 7
ROADS = [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 4), (3, 5),
         (4, 5), (4, 6), (5, 7), (6, 7)]
ADJ = [[] for _ in range(NSITES)]
for _u, _v in ROADS:
    ADJ[_u].append(_v)
    ADJ[_v].append(_u)
for _a in ADJ:
    _a.sort()
ADJ = tuple(tuple(a) for a in ADJ)
DIST = (4, 3, 3, 2, 2, 1, 1, 0)
CAP = (7, 6, 6, 4, 4, 2, 2)
TOTAL_MIN, TOTAL_MAX = 12, 19
DEPTH_MIN, DEPTH_MAX = 5, 8
SLACK = 2
SCORE_MAX = 500
WIN_PENALTY = 20
LOSE_MAX = 200
COMMIT_GUARD_MS = 120
BEST_KEY = "flambeee-haul-best"

CONFIG_DEFAULTS = {
    "SLACK": 2, "SCORE_MAX": 500, "WIN_PENALTY": 20, "LOSE_MAX": 200,
    "TOTAL_MIN": 12, "TOTAL_MAX": 19, "DEPTH_MIN": 5, "DEPTH_MAX": 8,
    "CAP_0": 7, "CAP_1": 6, "CAP_2": 6, "CAP_3": 4, "CAP_4": 4,
    "CAP_5": 2, "CAP_6": 2, "COMMIT_GUARD_MS": 120,
}
CONFIG_RANGES = {
    "SLACK": (0, 4), "SCORE_MAX": (100, 1000), "WIN_PENALTY": (0, 50),
    "LOSE_MAX": (0, 500), "TOTAL_MIN": (6, 24), "TOTAL_MAX": (12, 30),
    "DEPTH_MIN": (3, 8), "DEPTH_MAX": (5, 12), "CAP_0": (0, 12),
    "CAP_1": (0, 12), "CAP_2": (0, 12), "CAP_3": (0, 12),
    "CAP_4": (0, 12), "CAP_5": (0, 12), "CAP_6": (0, 12),
    "COMMIT_GUARD_MS": (0, 300),
}
CONFIG_KEYS = tuple(CONFIG_DEFAULTS) + ("BEST_KEY",)

CANON_MULBERRY7 = (0.011704753153026104, 0.06195825757458806,
                   0.97690763277933)

PROBE_MEMBERS = ("version", "state", "seed", "dealSeed", "piles",
                 "movesUsed", "budget", "optimal", "initDist",
                 "bestDist", "score", "outcome", "best", "canUndo",
                 "selected", "legalMoves", "expert", "bounds")

HERO_TWENTY_TWO = ("Twenty-two games, one arcade. All free, "
                   "all in your browser.")
HERO_TWENTY_ONE = ("Twenty-one games, one arcade. All free, "
                   "all in your browser.")
HERO_TWENTY = ("Twenty games, one arcade. All free, "
               "all in your browser.")
CARD_NAME = '<div class="game-name">HAUL</div>'
CARD_DESC = ("Eight sites, piles of stones, one road rule: spend two to "
             "send one. Pool stones, cross the map, and deliver one "
             "stone to the goal before the budget runs out.")
CARD_ALT = ("HAUL board: eight sites joined by roads, stone piles on "
            "seven sites, empty goal at the far site.")

COPY_NEEDLES = [
    ("HAUL - Flambeee", "document title"),
    (">HAUL<", "heading"),
    ("Spend two stones to send one along a road.", "TITLE tagline"),
    ("Each site shows how many stones it holds.", "TITLE how line 1"),
    ("Pick a site with two or more stones, then pick a neighboring "
     "site: two are spent, one arrives.", "TITLE how line 2"),
    ("Carrying one stone two roads takes four stones, so pool stones "
     "before you cross.", "TITLE how line 3"),
    ("Win when a stone reaches the goal. Lose when the moves run out.",
     "TITLE how line 4"),
    ("Start hauling", "START button"),
    ("Site ", "site line prefix"),
    (" goal. ", "goal site suffix"),
    (" Selected.", "selected suffix"),
    (" Reachable.", "reachable suffix"),
    ("Moves left: ", "HUD moves left"),
    ("Pick a site with two or more stones.", "default status"),
    ("Now pick a neighboring site.", "selected status"),
    ("Two spent, one sent. Site ", "post-move status"),
    ("That site has fewer than two stones.", "E1 illegal-pick status"),
    (">Undo<", "Undo button"),
    ("Move taken back.", "undo ok status"),
    ("Nothing to take back.", "undo empty status"),
    ("Two spent at site ", "history row"),
    ("one sent to site ", "history row destination"),
    ("Delivered.", "END win heading"),
    ("Solved in ", "END win solved line"),
    (" moves. Optimal was ", "END win optimal line"),
    ("Final piles: ", "END final piles line"),
    ("Out of moves.", "END budget-lose heading"),
    ("No moves left.", "END dead-board-lose heading"),
    ("Moves used: ", "END moves-used line"),
    ("No best score yet.", "END no-record line"),
    ("Best score: ", "END best line"),
    ("Haul again", "AGAIN button"),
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
                "lose-dead-board", "undo-leg", "selection-leg",
                "reload-title", "blocked-storage", "network",
                "keyboard-parity", "guard-leg", "overflow-44")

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


def piles_key(piles):
    return ",".join(str(x) for x in piles)


def legal_moves(piles):
    """Section 1.1 + 1.3 order: source ascending, neighbour ascending."""
    out = []
    for s in range(NSITES):
        if piles[s] >= 2:
            for t in ADJ[s]:
                out.append((s, t))
    return out


def apply_move(piles, s, t):
    """Section 1.1 move; returns a new list. Caller asserts E8."""
    out = list(piles)
    out[s] -= 2
    out[t] += 1
    return out


def e8_ok(before, after):
    """E8: no negatives, total falls by exactly 1 per committed move."""
    if any(x < 0 for x in after):
        return False
    return sum(after) == sum(before) - 1


def bfs_solve(start):
    """Section 1.3 BFS: source ascending, neighbour ascending,
    comma-joined piles key, first goal state dequeued wins."""
    start = tuple(start)
    if start[GOAL_SITE] >= 1:
        return []
    parent = {piles_key(start): None}
    move_of = {}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        ck = piles_key(cur)
        if cur[GOAL_SITE] >= 1:
            path = []
            k = ck
            while parent[k] is not None:
                path.append(move_of[k])
                k = parent[k]
            path.reverse()
            return path
        for s in range(NSITES):
            if cur[s] < 2:
                continue
            for t in ADJ[s]:
                nxt = list(cur)
                nxt[s] -= 2
                nxt[t] += 1
                nk = piles_key(nxt)
                if nk in parent:
                    continue
                parent[nk] = ck
                move_of[nk] = (s, t)
                queue.append(tuple(nxt))
    return None


def mirror_deal(seed):
    """Section 1.2 deal: fresh stream per candidate, rejection on total
    and BFS depth, dealSeed increment reseed."""
    seed = seed & 0xFFFFFFFF
    deal_seed = seed
    tries = 0
    while True:
        tries += 1
        if tries > 1000:
            raise RuntimeError(
                "deal for seed %d needs more than 1000 candidates (E12)"
                % seed)
        rng = mulberry32(deal_seed)
        piles = [int(math.floor(rng() * (CAP[s] + 1)))
                 for s in range(NSITES - 1)]
        piles.append(0)
        total = sum(piles)
        if TOTAL_MIN <= total <= TOTAL_MAX:
            path = bfs_solve(piles)
            if path is not None and DEPTH_MIN <= len(path) <= DEPTH_MAX:
                optimal = len(path)
                return {"seed": seed, "dealSeed": deal_seed,
                        "piles": piles, "optimal": optimal,
                        "budget": optimal + SLACK, "expertMoves": path,
                        "tries": tries, "total": total,
                        "initDist": init_dist(piles)}
        deal_seed = (deal_seed + 1) & 0xFFFFFFFF


def mirror_expert(seed):
    return mirror_deal(seed)


def init_dist(piles):
    ds = [DIST[s] for s in range(NSITES) if piles[s] >= 1]
    return min(ds) if ds else 0


def win_score(used, optimal):
    return max(0, SCORE_MAX - WIN_PENALTY * max(0, used - optimal))


def lose_score(init_d, best_d):
    if init_d <= 0:
        return 0
    return max(0, (LOSE_MAX * (init_d - best_d)) // init_d)


def play_policy(deal, policy):
    """Section 1.11 policies on one deal, scored per section 1.4."""
    piles = list(deal["piles"])
    budget = deal["budget"]
    optimal = deal["optimal"]
    init_d = deal["initDist"]
    best_d = init_d
    used = 0
    rng = mulberry32(deal["seed"]) if policy == "seeded-random" else None
    if policy == "expert":
        for (s, t) in deal["expertMoves"]:
            before = piles
            piles = apply_move(piles, s, t)
            if not e8_ok(before, piles):
                raise RuntimeError("E8 broken in expert replay")
            used += 1
            d = init_dist(piles)
            if d < best_d:
                best_d = d
        if piles[GOAL_SITE] < 1:
            raise RuntimeError("expert replay did not reach the goal")
        return {"win": True, "score": win_score(used, optimal),
                "used": used}
    while used < budget:
        moves = legal_moves(piles)
        if not moves:
            break
        if policy == "naive":
            mv = moves[0]
        elif policy == "seeded-random":
            idx = int(math.floor(rng() * len(moves)))
            if idx >= len(moves):
                idx = len(moves) - 1
            mv = moves[idx]
        elif policy == "greedy":
            # Minimise the resulting minimum graph distance to goal;
            # ties: largest source pile, then lexicographic (s, t).
            best = None
            for (s, t) in moves:
                trial = apply_move(piles, s, t)
                md = min((DIST[i] for i in range(NSITES)
                          if trial[i] >= 1), default=99)
                cand = (md, -piles[s], s, t)
                if best is None or cand < best[0]:
                    best = (cand, (s, t))
            mv = best[1]
        else:
            raise ValueError(policy)
        before = piles
        piles = apply_move(piles, mv[0], mv[1])
        if not e8_ok(before, piles):
            raise RuntimeError("E8 broken under policy %s" % policy)
        used += 1
        d = init_dist(piles)
        if d < best_d:
            best_d = d
        if piles[GOAL_SITE] >= 1:
            return {"win": True, "score": win_score(used, optimal),
                    "used": used}
    return {"win": False, "score": lose_score(init_d, best_d),
            "used": used}


def replay_expert_checked(deal):
    """Replay expert moves; assert piles[7] >= 1 in exactly optimal
    moves and E8 after every move."""
    piles = list(deal["piles"])
    for i, (s, t) in enumerate(deal["expertMoves"]):
        if piles[s] < 2:
            raise RuntimeError(
                "expert move %d from site %d illegal (piles %r)"
                % (i, s, piles))
        before = piles
        piles = apply_move(piles, s, t)
        if not e8_ok(before, piles):
            raise RuntimeError("E8 broken after expert move %d" % i)
    if piles[GOAL_SITE] < 1:
        raise RuntimeError("expert replay ended short of the goal")
    if len(deal["expertMoves"]) != deal["optimal"]:
        raise RuntimeError("expert replay length != optimal")
    return piles


def find_budget_out_path(seed):
    """Exactly `budget` legal moves with the goal never receiving;
    every shorter prefix keeps at least one legal move (no early E7)."""
    dd = mirror_deal(seed)
    budget = dd["budget"]
    start = tuple(dd["piles"])
    stack = [(start, [])]
    seen = set()
    while stack:
        cur, path = stack.pop()
        mark = (piles_key(cur), len(path))
        if mark in seen:
            continue
        seen.add(mark)
        if len(path) == budget:
            if cur[GOAL_SITE] == 0:
                return dd, path
            continue
        for (s, t) in legal_moves(cur):
            if t == GOAL_SITE:
                continue
            nxt = apply_move(cur, s, t)
            if len(path) + 1 < budget and not any(
                    nxt[i] >= 2 for i in range(NSITES - 1)):
                continue  # would fire E7 before the budget runs out
            stack.append((tuple(nxt), path + [(s, t)]))
    return dd, None


def find_dead_board_path(seed_limit=2000):
    """A deal plus a legal move sequence that leaves every site 0..6
    with at most one stone while budget remains (E7 dead board)."""
    for seed in range(1, seed_limit + 1):
        try:
            dd = mirror_deal(seed)
        except RuntimeError:
            continue
        budget = dd["budget"]
        start = tuple(dd["piles"])
        parent = {piles_key(start): None}
        move_of = {}
        queue = deque([start])
        found = None
        while queue:
            cur = queue.popleft()
            ck = piles_key(cur)
            depth = 0
            k = ck
            while parent[k] is not None:
                depth += 1
                k = parent[k]
            if depth >= budget - 1:
                continue
            for (s, t) in legal_moves(cur):
                if t == GOAL_SITE:
                    continue
                nxt = apply_move(cur, s, t)
                nk = piles_key(nxt)
                if nk in parent:
                    continue
                parent[nk] = ck
                move_of[nk] = (s, t)
                if all(nxt[i] <= 1 for i in range(NSITES - 1)):
                    found = nk
                    queue.clear()
                    break
                queue.append(tuple(nxt))
            if found:
                break
        if found:
            path = []
            k = found
            while parent[k] is not None:
                path.append(move_of[k])
                k = parent[k]
            path.reverse()
            return dd, path
    return None, None


# --- contract pinned vectors (section 1.9) ----------------------------

PINNED_VECTORS = {
    7: {
        "dealSeed": 24, "tries": 18,
        "piles": [2, 6, 2, 0, 2, 0, 0, 0],
        "total": 12, "initDist": 2, "optimal": 5, "budget": 7,
        "score": 500, "outcome": "win",
        "moves": [(1, 3), (1, 3), (3, 5), (4, 5), (5, 7)],
        "worked": [
            [2, 4, 2, 1, 2, 0, 0, 0],
            [2, 2, 2, 2, 2, 0, 0, 0],
            [2, 2, 2, 0, 2, 1, 0, 0],
            [2, 2, 2, 0, 0, 2, 0, 0],
            [2, 2, 2, 0, 0, 0, 0, 1],
        ],
    },
    42: {
        "dealSeed": 121, "tries": 80,
        "piles": [0, 6, 5, 1, 1, 0, 0, 0],
        "total": 13, "initDist": 2, "optimal": 5, "budget": 7,
        "score": 500, "outcome": "win",
        "moves": [(1, 3), (2, 4), (3, 5), (4, 5), (5, 7)],
        "worked": [
            [0, 4, 5, 2, 1, 0, 0, 0],
            [0, 4, 3, 2, 2, 0, 0, 0],
            [0, 4, 3, 0, 2, 1, 0, 0],
            [0, 4, 3, 0, 0, 2, 0, 0],
            [0, 4, 3, 0, 0, 0, 0, 1],
        ],
    },
    1371: {
        "dealSeed": 1405, "tries": 35,
        "piles": [4, 5, 5, 1, 0, 0, 0, 0],
        "total": 15, "initDist": 2, "optimal": 6, "budget": 8,
        "score": 500, "outcome": "win",
        "moves": [(1, 3), (1, 3), (2, 3), (3, 5), (3, 5), (5, 7)],
        "worked": [
            [4, 3, 5, 2, 0, 0, 0, 0],
            [4, 1, 5, 3, 0, 0, 0, 0],
            [4, 1, 3, 4, 0, 0, 0, 0],
            [4, 1, 3, 2, 0, 1, 0, 0],
            [4, 1, 3, 0, 0, 2, 0, 0],
            [4, 1, 3, 0, 0, 0, 0, 1],
        ],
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
    # Contract 1.1 Example 1: one move spends two, sends one.
    p = [2, 6, 2, 0, 2, 0, 0, 0]
    p1 = apply_move(p, 1, 3)
    if p1 != [2, 4, 2, 1, 2, 0, 0, 0]:
        fail("Example 1 result %r != [2,4,2,1,2,0,0,0]" % (p1,))
    if not e8_ok(p, p1):
        fail("Example 1 violates E8 (total must fall by exactly 1)")
    # Example 2: pooling beats single-pile carrying (seed 7 vector).
    p2 = apply_move(p1, 1, 3)
    p3 = apply_move(p2, 3, 5)
    p4 = apply_move(p3, 4, 5)
    p5 = apply_move(p4, 5, 7)
    if p2 != [2, 2, 2, 2, 2, 0, 0, 0]:
        fail("Example 2 step 2 %r" % (p2,))
    if p5[GOAL_SITE] != 1:
        fail("Example 2 does not deliver to the goal: %r" % (p5,))
    for label, (a, b) in (("ex2-s2", (p1, p2)), ("ex2-s3", (p2, p3)),
                          ("ex2-s4", (p3, p4)), ("ex2-s5", (p4, p5))):
        if not e8_ok(a, b):
            fail("%s violates E8" % label)
    # Example 3: a site holding 1 stone cannot move.
    if any(s == 0 for (s, _t) in legal_moves([1, 1, 1, 1, 1, 1, 1, 0])):
        fail("Example 3: a 1-stone site produced a legal move")
    # Pinned vectors: fields + worked pile sequences + E8 every move.
    for seed in sorted(PINNED_VECTORS):
        pin = PINNED_VECTORS[seed]
        try:
            deal = mirror_deal(seed)
        except Exception as exc:
            fail("pin seed %d mirror raised: %s" % (seed, exc))
            continue
        for field in ("dealSeed", "tries", "piles", "optimal", "budget"):
            if deal[field] != pin[field]:
                fail("pin seed %d %s %r != contract %r"
                     % (seed, field, deal[field], pin[field]))
        if deal["total"] != pin["total"]:
            fail("pin seed %d total %d != %d"
                 % (seed, deal["total"], pin["total"]))
        if deal["initDist"] != pin["initDist"]:
            fail("pin seed %d initDist %d != %d"
                 % (seed, deal["initDist"], pin["initDist"]))
        if deal["expertMoves"] != pin["moves"]:
            fail("pin seed %d moves %r != contract %r"
                 % (seed, deal["expertMoves"], pin["moves"]))
        if win_score(deal["optimal"], deal["optimal"]) != pin["score"]:
            fail("pin seed %d score formula != %d" % (seed, pin["score"]))
        # Worked sequence replay with E8 after every move.
        piles = list(pin["piles"])
        seq = []
        for (s, t) in pin["moves"]:
            before = piles
            piles = apply_move(piles, s, t)
            if not e8_ok(before, piles):
                fail("pin seed %d E8 broken in worked sequence" % seed)
            seq.append(list(piles))
        if seq != pin["worked"]:
            fail("pin seed %d worked %r != contract %r"
                 % (seed, seq, pin["worked"]))
        if piles[GOAL_SITE] < 1:
            fail("pin seed %d worked sequence does not win" % seed)
        # Consistency rule: replay the mirror's own expert path too.
        try:
            replay_expert_checked(deal)
        except Exception as exc:
            fail("pin seed %d expert replay: %s" % (seed, exc))
    # Seeds 1..200: replay every expert path under E8.
    for seed in range(1, MIRROR_SEEDS + 1):
        try:
            deal = mirror_deal(seed)
            replay_expert_checked(deal)
        except Exception as exc:
            fail("seed %d expert replay: %s" % (seed, exc))
            break
        if not (TOTAL_MIN <= deal["total"] <= TOTAL_MAX
                and DEPTH_MIN <= deal["optimal"] <= DEPTH_MAX):
            fail("seed %d deal outside band: total %d optimal %d"
                 % (seed, deal["total"], deal["optimal"]))
            break
        if deal["tries"] > 1000:
            fail("seed %d tries %d > 1000 (E12)"
                 % (seed, deal["tries"]))
            break
    if fails:
        record("mirror-pure", "FAIL", "; ".join(fails[:6]))
        say("CHECK mirror-pure: FAIL %s" % "; ".join(fails[:6]))
        return False
    detail = ("mulberry32(7) canonical draws exact; Examples 1-3 exact; "
              "pins 7/42/1371 field-exact (dealSeed, tries, piles, "
              "optimal, budget, moves) with worked pile sequences; E8 "
              "after every move in every replay; seeds 1..200 expert "
              "replays win in exactly optimal moves with deals inside "
              "the total and depth bands and tries <= 1000")
    record("mirror-pure", "PASS", detail)
    say("CHECK mirror-pure: PASS %s" % detail)
    return True


# --- leg: static (game file + Story 272 surface) ------------------------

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


def _road_list_present(text):
    """The frozen 11-road list in contract order, whitespace and
    bracket style insensitive."""
    sep = r"[\s,\[\]\)]+"
    parts = []
    for (u, v) in ROADS:
        parts.append(r"\b%d\s*,\s*%d\b" % (u, v))
    pat = sep.join(parts)
    return re.search(pat, text) is not None


def leg_static(webdir):
    fails = []

    def fail(msg):
        fails.append(msg)
        say("FAIL static: %s" % msg)

    game_path = Path(webdir) / "games" / "haul.html"
    text = ""
    if not game_path.is_file():
        fail("missing website/games/haul.html")
    else:
        try:
            text = game_path.read_text()
        except Exception as exc:
            fail("cannot read haul.html: %s" % exc)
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
        # CONFIG: 16 numeric keys + BEST_KEY, contract defaults.
        cfg = _find_block(text, "CONFIG")
        if cfg is None:
            fail("CONFIG block not found")
        else:
            parsed = _parse_block_numbers(cfg)
            if set(parsed) != set(CONFIG_DEFAULTS):
                fail("CONFIG numeric keys %s != contract 16"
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
                fail("CONFIG_MIN/MAX key sets != the 16 numeric keys")
            for name in CONFIG_DEFAULTS:
                lo, hi, dv = pmin.get(name), pmax.get(name), \
                    CONFIG_DEFAULTS[name]
                if lo is None or hi is None or not (lo <= dv <= hi):
                    fail("bounds %s [%r, %r] excludes default %r"
                         % (name, lo, hi, dv))
            if "BEST_KEY" in pmin or "BEST_KEY" in pmax:
                fail("BEST_KEY present in CONFIG_MIN/CONFIG_MAX")
        # Canonical mulberry32 block byte-identical to stow 195-203.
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
                     "195-203) not byte-identical in haul.html")
        r7 = mulberry32(to_int32(7))
        if (r7(), r7(), r7()) != CANON_MULBERRY7:
            fail("mirror mulberry32(7) canonical check broken")
        # Frozen road list in contract order.
        if not _road_list_present(text):
            fail("frozen 11-road list in contract order absent")
        # Probe window.__haul, version haul-v1, all members. Accepts
        # either `window.__haul = { ... }` or `window.__haul = ident;`
        # with the members on the ident (var + defineProperties form).
        probe_body = None
        pm = re.search(r"window\.__haul\s*=\s*\{", text)
        if pm:
            depth, i = 0, pm.end() - 1
            while i < len(text):
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}":
                    depth -= 1
                    if depth == 0:
                        probe_body = text[pm.end():i]
                        break
                i += 1
            if probe_body is None:
                fail("window.__haul probe block unterminated")
        else:
            m2 = re.search(r"window\.__haul\s*=\s*([A-Za-z_$][\w$]*)\s*;",
                           text)
            if not m2:
                fail("window.__haul probe assignment absent")
            else:
                vname = m2.group(1)
                m3 = re.search(
                    r"Object\.defineProperties\s*\(\s*" + re.escape(vname)
                    + r"\s*,\s*\{", text)
                src = m3.end() - 1 if m3 else None
                if src is None:
                    probe_body = _find_block(text, vname)
                else:
                    depth, i = 0, src
                    while i < len(text):
                        if text[i] == "{":
                            depth += 1
                        elif text[i] == "}":
                            depth -= 1
                            if depth == 0:
                                probe_body = text[src + 1:i]
                                break
                        i += 1
                if probe_body is None:
                    fail("window.__haul probe definition not found")
        if probe_body is not None:
            if '"haul-v1"' not in probe_body \
                    and "'haul-v1'" not in probe_body:
                fail("probe version != haul-v1")
            for member in PROBE_MEMBERS:
                if not re.search(r"\b%s\s*[:\(]" % re.escape(member),
                                 probe_body):
                    fail("probe member %r absent" % member)
        # Exactly one storage key literal.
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
            elif re.match(r"^CONFIG\.BEST_KEY$", a):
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
                ("<title>HAUL - Flambeee</title>", "head title"),
                ('<link rel="canonical" href="https://flambeee.com/'
                 'games/haul.html">', "head canonical"),
                ('og:title" content="HAUL - Flambeee"', "og:title"),
                ('og:description" content="%s"' % CARD_DESC,
                 "og:description"),
                ('"@type":"VideoGame"', "JSON-LD type"),
                ('"name":"HAUL - Flambeee"', "JSON-LD name"),
                ('"description":"%s"' % CARD_DESC,
                 "JSON-LD description")):
            if needle not in text:
                fail("head surface absent (%s): %r" % (label, needle))

    # Story 272 hub surface (read here, owned by Riven).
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
        if "ONEWAY" in names and "HAUL" in names:
            if names.index("HAUL") != names.index("ONEWAY") + 1:
                fail("HAUL card not immediately after ONEWAY")
        else:
            fail("ONEWAY/HAUL card pair absent (%r)" % (names[-3:],))
        if CARD_NAME not in games_html:
            fail("HAUL card name row absent")
        ci = games_html.find("assets/game-haul.png")
        if ci < 0:
            fail("HAUL card image absent")
        else:
            start = games_html.rfind('<div class="game-card">', 0, ci)
            end = games_html.find('<div class="game-card">', ci)
            card = games_html[start:end if end > 0 else len(games_html)]
            for needle, label in ((CARD_DESC, "card desc"),
                                  (CARD_ALT, "card alt"),
                                  ("games/haul.html", "card Play href"),
                                  (">Play<", "card Play text")):
                if needle not in card:
                    fail("hub card %s absent" % label)
        if HERO_TWENTY_TWO not in hub:
            fail("hero line not Twenty-two")
        if HERO_TWENTY_ONE in hub:
            fail("hero line still Twenty-one")
    png = Path(webdir) / "assets" / "game-haul.png"
    if not png.is_file():
        fail("missing website/assets/game-haul.png")
    else:
        ihdr = _png_ihdr(png)
        if ihdr != (1280, 800):
            fail("game-haul.png IHDR %r != (1280, 800)" % (ihdr,))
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
        if "./games/haul.html" not in entries:
            fail("precache missing './games/haul.html'")
        elif entries.index("./games/haul.html") != \
                entries.index("./games/oneway.html") + 1:
            fail("haul precache entry not immediately after oneway")
        if "./assets/game-haul.png" in entries:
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
        haul_line = ("<url><loc>https://flambeee.com/games/haul.html"
                     "</loc></url>")
        if haul_line not in smap:
            fail("sitemap haul loc absent")
        else:
            lines = smap.splitlines()
            oi = next((i for i, ln in enumerate(lines)
                       if "games/oneway.html" in ln), None)
            if oi is None or oi + 1 >= len(lines) \
                    or "games/haul.html" not in lines[oi + 1]:
                fail("sitemap haul loc not immediately after oneway")
    if fails:
        record("static", "FAIL", "; ".join(fails[:8]))
        say("CHECK static: FAIL (%d findings) %s"
            % (len(fails), "; ".join(fails[:6])))
        return False
    record("static", "PASS",
           "single self-contained file, zero network tokens, no inline "
           "handlers, CONFIG 16 numeric + BEST_KEY at contract "
           "defaults with min<=default<=max bounds, canonical "
           "mulberry32 block byte-identical to stow 195-203, frozen "
           "11-road list in order, one storage key, section 1.10 copy "
           "exact with zero em dashes, probe haul-v1 with all 18 "
           "members, 7 standing head elements, 22 cards HAUL after "
           "ONEWAY with exact copy, hero twenty-two, capture "
           "1280x800, cache 62 line 21, precache 35 after oneway, "
           "sitemap 29 after oneway")
    say("CHECK static: PASS self-contained/tokens/handlers/CONFIG/"
        "bounds/rng/roads/storage/copy/probe/head/card/hero/capture/"
        "cache/precache/sitemap")
    return True


# --- leg: balance (mirror only, seeds 1..2000) -------------------------

def leg_balance(seeds):
    t0 = time.time()
    policies = ("expert", "greedy", "naive", "seeded-random")
    scores = {p: [] for p in policies}
    wins = {p: 0 for p in policies}
    band_ok = tries_ok = 0
    seeds = list(seeds)
    n = len(seeds)
    try:
        for s in seeds:
            deal = mirror_deal(s)
            if DEPTH_MIN <= deal["optimal"] <= DEPTH_MAX \
                    and TOTAL_MIN <= deal["total"] <= TOTAL_MAX:
                band_ok += 1
            if deal["tries"] <= 1000:
                tries_ok += 1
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
        ("expert mean in [490, 500]",
         490.0 <= mean("expert") <= 500.0, "%.2f" % mean("expert")),
        ("every deal total in [12,19] and optimal in [5,8] "
         "(%d/%d)" % (band_ok, n), band_ok == n, "%d/%d" % (band_ok, n)),
        ("no deal needs more than 1000 candidates (%d/%d)"
         % (tries_ok, n), tries_ok == n, "%d/%d" % (tries_ok, n)),
        ("greedy win <= 0.0500", rate("greedy") <= 0.05,
         "%.4f (%d/%d)" % (rate("greedy"), wins["greedy"], n)),
        ("greedy mean <= 100", mean("greedy") <= 100,
         "%.2f" % mean("greedy")),
        ("naive win <= 0.0500", rate("naive") <= 0.05,
         "%.4f (%d/%d)" % (rate("naive"), wins["naive"], n)),
        ("naive mean <= 50", mean("naive") <= 50,
         "%.2f" % mean("naive")),
        ("seeded-random win <= 0.1000", rate("seeded-random") <= 0.10,
         "%.4f (%d/%d)" % (rate("seeded-random"),
                           wins["seeded-random"], n)),
        ("seeded-random mean <= 100", mean("seeded-random") <= 100,
         "%.2f" % mean("seeded-random")),
        ("expert mean > seeded-random/greedy/naive means",
         mean("expert") > mean("seeded-random")
         and mean("expert") > mean("greedy")
         and mean("expert") > mean("naive"),
         "%.2f > %.2f / %.2f / %.2f"
         % (mean("expert"), mean("seeded-random"), mean("greedy"),
            mean("naive"))),
        ("no non-expert mean reaches 150",
         max(mean("seeded-random"), mean("greedy"), mean("naive")) < 150,
         "max %.2f" % max(mean("seeded-random"), mean("greedy"),
                          mean("naive"))),
    ]
    bad = ["%s (got %s)" % (nm, got) for nm, ok, got in gates if not ok]
    scope = ("seeds 1..2000" if full else "seeds 1..%d (narrowed)" % n)
    parts = ["%s win %.4f mean %.2f min %d max %d"
             % (pol, rate(pol), mean(pol),
                min(scores[pol]), max(scores[pol]))
             for pol in policies]
    detail = ("%s: %s; deals in band %d/%d; tries<=1000 %d/%d; "
              "gates %d/%d; wall %.1fs"
              % (scope, "; ".join(parts), band_ok, n, tries_ok, n,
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


# --- browser helpers -----------------------------------------------------

JS_SNAP = """(function () {
  var p = window.__haul;
  if (!p) return null;
  function v(k) {
    var x = p[k];
    return (typeof x === 'function') ? x.call(p) : x;
  }
  return { version: v('version'), state: v('state'), seed: v('seed'),
           dealSeed: v('dealSeed'), piles: v('piles'),
           movesUsed: v('movesUsed'), budget: v('budget'),
           optimal: v('optimal'), initDist: v('initDist'),
           bestDist: v('bestDist'), score: v('score'),
           outcome: v('outcome'), best: v('best'),
           canUndo: v('canUndo'), selected: v('selected'),
           legalMoves: v('legalMoves') };
})()"""

JS_STATE = """(function () {
  var p = window.__haul;
  if (!p) return null;
  var x = p.state;
  return (typeof x === 'function') ? x.call(p) : x;
})()"""

JS_EXPERT = """(function (seed) {
  var p = window.__haul;
  if (!p || !p.expert) return null;
  return p.expert(seed);
})"""

JS_BOUNDS = """(function () {
  var p = window.__haul;
  if (!p || !p.bounds) return null;
  try { return p.bounds(); } catch (e) { return null; }
})"""

JS_PROBE_MEMBERS = """(function () {
  var p = window.__haul;
  if (!p) return null;
  var own = Object.getOwnPropertyNames(p);
  var out = { own: own, in: [] };
  var want = ['version','state','seed','dealSeed','piles','movesUsed',
              'budget','optimal','initDist','bestDist','score',
              'outcome','best','canUndo','selected','legalMoves',
              'expert','bounds'];
  for (var i = 0; i < want.length; i++) {
    if (want[i] in p) out.in.push(want[i]);
  }
  return out;
})()"""

JS_PILES_ALIAS = """(function () {
  var p = window.__haul;
  var a = p.piles;
  if (!Array.isArray(a)) return 'not-array';
  var before = a.slice();
  a[0] = 999;
  var after = p.piles;
  var ok = !after || after[0] !== 999;
  a[0] = before[0];
  return ok ? 'ok' : 'aliased';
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
    var r = els[i].getBoundingClientRect();
    if (re.test(t) && r.width > 0 && r.height > 0 &&
        els[i].offsetParent !== null && !els[i].disabled) {
      var cx = r.x + r.width / 2, cy = r.y + r.height / 2;
      if (cx < 0 || cy < 0 || cx > window.innerWidth ||
          cy > window.innerHeight) {
        els[i].scrollIntoView({ block: 'center' });
        r = els[i].getBoundingClientRect();
        cx = r.x + r.width / 2; cy = r.y + r.height / 2;
      }
      return { text: t, x: cx, y: cy, w: r.width, h: r.height };
    }
  }
  return null;
})"""

JS_SITE = """(function (k) {
  var want = 'Site ' + k + ':';
  var els = document.querySelectorAll('button, [role="button"]');
  for (var i = 0; i < els.length; i++) {
    var lab = els[i].getAttribute('aria-label') || '';
    var t = ((els[i].innerText || els[i].textContent) || '').trim();
    if (lab.indexOf(want) === 0 || t.indexOf(want) === 0) {
      var r = els[i].getBoundingClientRect();
      if (r.width > 0 && r.height > 0 && els[i].offsetParent !== null) {
        var cx = r.x + r.width / 2, cy = r.y + r.height / 2;
        if (cx < 0 || cy < 0 || cx > window.innerWidth ||
            cy > window.innerHeight) {
          els[i].scrollIntoView({ block: 'center' });
          r = els[i].getBoundingClientRect();
          cx = r.x + r.width / 2; cy = r.y + r.height / 2;
        }
        return { x: cx, y: cy, w: r.width, h: r.height,
                 label: lab || t };
      }
    }
  }
  return null;
})"""

JS_CHROME = """(function () {
  var floor = 44;
  var out = { sites: [], small: [], clipped: [], buttons: [] };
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
    if (/^Site \\d+:/.test(lab) || /^Site \\d+:/.test(t)) {
      out.sites.push({ text: lab || t, w: r.width, h: r.height });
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


def find_site(page, k):
    return page.evaluate(JS_SITE, k)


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
    page.goto(base_url + "/games/haul.html?seed=%d" % seed,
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


def tap_site(page, cdp, touch, code_site):
    """Tap the player-numbered site control (code site + 1)."""
    s = find_site(page, code_site + 1)
    if not s:
        raise RuntimeError("site control %d not found" % (code_site + 1))
    tap_at(page, cdp, s["x"], s["y"], touch)
    time.sleep(0.2)
    return s


KEY_FOR = {
    "1": ("1", "Digit1", 49), "2": ("2", "Digit2", 50),
    "3": ("3", "Digit3", 51), "4": ("4", "Digit4", 52),
    "5": ("5", "Digit5", 53), "6": ("6", "Digit6", 54),
    "7": ("7", "Digit7", 55), "8": ("8", "Digit8", 56),
    "u": ("u", "KeyU", 85), "U": ("U", "KeyU", 85),
    "Escape": ("Escape", "Escape", 27),
    "Enter": ("Enter", "Enter", 13), " ": (" ", "Space", 32),
    "ArrowLeft": ("ArrowLeft", "ArrowLeft", 37),
    "ArrowRight": ("ArrowRight", "ArrowRight", 39),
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


def key_down_only(cdp, name):
    key, code, vk = KEY_FOR[name]
    cdp.send("Input.dispatchKeyEvent",
             {"type": "keyDown", "key": key, "code": code,
              "windowsVirtualKeyCode": vk})
    time.sleep(0.02)


def body_text(page):
    return page.evaluate(JS_TEXT)


def expect_text(page, needle, label):
    txt = body_text(page)
    if needle not in txt:
        raise RuntimeError("%s missing %r in page text" % (label, needle))
    return txt


def chrome_check(page, label, require_sites=False):
    out = page.evaluate(JS_CHROME)
    probs = []
    if out["small"]:
        probs.append("%s controls under 44px short axis: %s"
                     % (label, out["small"][:4]))
    if out["clipped"]:
        probs.append("%s controls clipped: %s"
                     % (label, out["clipped"][:4]))
    if require_sites and not out["sites"]:
        probs.append("%s no site controls visible" % label)
    if probs:
        raise RuntimeError("; ".join(probs))
    return ("%d visible buttons, %d site controls >= 44px short axis, "
            "none clipped" % (len(out["buttons"]), len(out["sites"])))


def start_run(page, cdp, touch, base_url, seed):
    goto_seed(page, base_url, seed)
    if not wait_state(page, "TITLE", 10.0):
        raise RuntimeError("did not land on TITLE (state=%s)"
                           % page.evaluate(JS_STATE))
    st = snap(page)
    if st["piles"] is not None:
        raise RuntimeError("TITLE piles %r != null before first run"
                           % (st["piles"],))
    if st["seed"] is not None:
        raise RuntimeError("TITLE seed %r != null before first run"
                           % (st["seed"],))
    press_label(page, cdp, touch, "^Start hauling$")
    if not wait_state(page, "RUN", 10.0):
        raise RuntimeError("START never entered RUN")


def drive_moves_keys(page, cdp, moves):
    for (s, t) in moves:
        key_press(page, cdp, str(s + 1))
        time.sleep(0.12)
        key_press(page, cdp, str(t + 1))
        time.sleep(0.22)


def drive_moves_taps(page, cdp, touch, moves):
    for (s, t) in moves:
        tap_site(page, cdp, touch, s)
        tap_site(page, cdp, touch, t)


def _norm_ints(raw):
    return [int(x) for x in (raw or [])]


def _norm_moves(raw):
    out = []
    for mv in (raw or []):
        if not isinstance(mv, (list, tuple)) or len(mv) != 2:
            return None
        out.append((int(mv[0]), int(mv[1])))
    return out


def _norm_page_expert(vec, seed):
    if not isinstance(vec, dict):
        return None, "expert() did not return an object"
    for key in ("seed", "dealSeed", "piles", "tries", "optimal",
                "budget", "moves", "score", "outcome"):
        if key not in vec:
            return None, "expert vector missing %r (keys=%s)" \
                % (key, sorted(vec.keys()))
    try:
        norm = {
            "seed": int(vec["seed"]),
            "dealSeed": int(vec["dealSeed"]),
            "piles": _norm_ints(vec["piles"]),
            "tries": int(vec["tries"]),
            "optimal": int(vec["optimal"]),
            "budget": int(vec["budget"]),
            "moves": _norm_moves(vec["moves"]),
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
    for key in ("dealSeed", "piles", "tries", "optimal", "budget",
                "moves", "score", "outcome"):
        if norm[key] != want[key]:
            probs.append("%s.%s page %r != mirror %r"
                         % (label, key, norm[key], want[key]))
    return probs


# --- leg: mirror (page probe vs mirror) ---------------------------------

def leg_mirror(browser, base_url, deadline):
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        probs = []
        mem = page.evaluate(JS_PROBE_MEMBERS)
        if mem is None:
            raise RuntimeError("window.__haul absent")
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
        if st["version"] != "haul-v1":
            probs.append("probe version %r != haul-v1" % st["version"])
        if st["state"] != "TITLE":
            probs.append("probe state %r != TITLE on load" % st["state"])
        if st["piles"] is not None or st["seed"] is not None:
            probs.append("TITLE probe piles/seed not null: %r/%r"
                         % (st["piles"], st["seed"]))
        b = page.evaluate(JS_BOUNDS)
        if not isinstance(b, dict):
            raise RuntimeError("probe bounds() missing or misshapen")
        # bounds() returns {key: {min, max, default}} per contract 1.3.
        mn, mx, dv = {}, {}, {}
        for name, entry in b.items():
            if not isinstance(entry, dict) or "min" not in entry \
                    or "max" not in entry:
                raise RuntimeError(
                    "bounds()[%r] not {min, max, default}" % name)
            mn[name] = entry["min"]
            mx[name] = entry["max"]
            dv[name] = entry.get("default")
        if set(mn) != set(CONFIG_DEFAULTS) or set(mx) != set(CONFIG_DEFAULTS):
            probs.append("bounds key sets != the 16 numeric keys")
        for name, want in CONFIG_DEFAULTS.items():
            lo, hi = mn.get(name), mx.get(name)
            if lo is None or hi is None or not (lo <= want <= hi):
                probs.append("bounds %s [%r, %r] excludes default %r"
                             % (name, lo, hi, want))
            if dv.get(name) is not None and dv[name] != want:
                probs.append("bounds default %s %r != %r"
                             % (name, dv[name], want))
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("18 probe members at haul-v1, TITLE piles/seed null, "
                  "bounds() cover the 16 numeric keys with "
                  "min <= default <= max")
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

    # Probe copies are fresh (not aliased to live state).
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, base_url, 7)
        alias = page.evaluate(JS_PILES_ALIAS)
        if alias != "ok":
            raise RuntimeError("probe piles alias check: %r" % alias)
        lm = snap(page)["legalMoves"]
        if not isinstance(lm, list) or not lm:
            raise RuntimeError("probe legalMoves empty in RUN: %r" % (lm,))
        detail = "probe piles copies mutate without affecting live state"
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

    # Pinned vectors through the page probe.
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
            want = {"dealSeed": mirror["dealSeed"],
                    "piles": mirror["piles"], "tries": mirror["tries"],
                    "optimal": mirror["optimal"],
                    "budget": mirror["budget"],
                    "moves": mirror["expertMoves"],
                    "score": win_score(mirror["optimal"],
                                       mirror["optimal"]),
                    "outcome": "win"}
            probs = _expert_diff(norm, want, "seed %d" % seed)
            for field in ("dealSeed", "piles", "tries", "optimal",
                          "budget", "score"):
                if norm[field] != pin[field]:
                    probs.append("pin seed %d %s page %r != contract %r"
                                 % (seed, field, norm[field], pin[field]))
            if norm["moves"] != pin["moves"]:
                probs.append("pin seed %d moves page %r != contract %r"
                             % (seed, norm["moves"], pin["moves"]))
            if probs:
                bad.extend(probs)
                continue
            details.append("seed %d dealSeed %d tries %d optimal %d "
                           "budget %d score %d"
                           % (seed, norm["dealSeed"], norm["tries"],
                              norm["optimal"], norm["budget"],
                              norm["score"]))
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = ("pins exact through page expert() (" + "; ".join(details)
                  + "; worked pile sequences in mirror-pure)")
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

    # Seeds 1..200 field-for-field equality.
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
            want = {"dealSeed": mirror["dealSeed"],
                    "piles": mirror["piles"], "tries": mirror["tries"],
                    "optimal": mirror["optimal"],
                    "budget": mirror["budget"],
                    "moves": mirror["expertMoves"],
                    "score": win_score(mirror["optimal"],
                                       mirror["optimal"]),
                    "outcome": "win"}
            probs = _expert_diff(norm, want, "seed %d" % seed)
            if probs:
                bad.extend(probs[:4])
                if len(bad) >= 3:
                    break
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = ("page expert(seed) equals mirror bit-exact for seeds "
                  "1..200 (piles, dealSeed, tries, optimal, budget, "
                  "moves, score, outcome); 200/200")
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
    png = Path(webdir) / "assets" / "game-haul.png"
    if not png.is_file():
        record("capture", "FAIL", "missing website/assets/game-haul.png")
        say("CHECK capture: FAIL missing website/assets/game-haul.png")
        return False
    ihdr = _png_ihdr(png)
    if ihdr != (1280, 800):
        record("capture", "FAIL", "IHDR %r != (1280, 800)" % (ihdr,))
        say("CHECK capture: FAIL IHDR %r != (1280, 800)" % (ihdr,))
        return False
    detail = ("website/assets/game-haul.png re-opened, IHDR %dx%d "
              "exactly (real 1280x800 capture)" % ihdr)
    record("capture", "PASS", detail)
    say("CHECK capture: PASS %s" % detail)
    return True


# --- browser legs ---------------------------------------------------------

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


def _seed7_win_asserts(page):
    txt = expect_text(page, "Delivered.", "WIN heading")
    for needle in ("Solved in 5 moves. Optimal was 5.",
                   "Final piles: 2 2 2 0 0 0 0 1."):
        if needle not in txt:
            raise RuntimeError("END %r absent" % needle)
    if not re.search(r"(No best score yet\.|Best score: \d+\.)", txt):
        raise RuntimeError("END score line absent (no best copy)")
    st = snap(page)
    if st["outcome"] != "win" or st["score"] != 500:
        raise RuntimeError("END outcome/score %r/%r != win/500"
                           % (st["outcome"], st["score"]))
    if st["movesUsed"] != 5:
        raise RuntimeError("END movesUsed %r != 5" % (st["movesUsed"],))
    # Contract 1.3 reads probe.piles at END as either the dealt piles
    # or the current (final) piles; both readings are accepted here,
    # the exact final piles are asserted through the END copy above.
    if _norm_ints(st["piles"]) not in ([2, 6, 2, 0, 2, 0, 0, 0],
                                       [2, 2, 2, 0, 0, 0, 0, 1]):
        raise RuntimeError("END piles %r is neither the dealt nor the "
                           "final seed 7 piles" % (st["piles"],))
    return txt


def leg_play_1280_win(browser, base_url, deadline):
    def body():
        notes = []
        # A: seed 7 win by real keys at desktop, with readable-state
        # and selection assertions on the way.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 7)
            st0 = snap(page)
            if _norm_ints(st0["piles"]) != [2, 6, 2, 0, 2, 0, 0, 0]:
                raise RuntimeError("seed 7 piles %r != contract"
                                   % (st0["piles"],))
            if st0["budget"] != 7 or st0["optimal"] != 5:
                raise RuntimeError("seed 7 budget/optimal %r/%r != 7/5"
                                   % (st0["budget"], st0["optimal"]))
            if st0["initDist"] != 2:
                raise RuntimeError("seed 7 initDist %r != 2"
                                   % (st0["initDist"],))
            txt = expect_text(page, "Moves left: 7. Pick a site with "
                              "two or more stones.", "RUN HUD")
            for needle in ("Site 2: 6 stones.", "Site 1: 2 stones.",
                           "Site 8: goal. 0 stones."):
                if needle not in txt:
                    raise RuntimeError("RUN %r absent" % needle)
            # select with key 2: readable state per contract 1.10/1.12
            key_press(page, cdp, "2")
            time.sleep(0.2)
            st = snap(page)
            if st["selected"] != 1:
                raise RuntimeError("key select selected %r != 1"
                                   % (st["selected"],))
            txt = expect_text(page, "Moves left: 7. Now pick a "
                              "neighboring site.", "selected status")
            if "Site 2: 6 stones. Selected." not in txt:
                raise RuntimeError("selected site suffix absent")
            for needle in ("Site 1: 2 stones. Reachable.",
                           "Site 4: 0 stones. Reachable."):
                if needle not in txt:
                    raise RuntimeError("%r absent" % needle)
            # commit move 1 with the neighbour key, then finish by keys
            key_press(page, cdp, "4")
            time.sleep(0.22)
            if snap(page)["movesUsed"] != 1:
                raise RuntimeError("key commit of (1,3) did not land")
            txt = expect_text(page, "Two spent, one sent. Site 2 now 4, "
                              "site 4 now 1.", "post-move status")
            if "Site 4: 1 stone." not in txt:
                raise RuntimeError("singular `Site 4: 1 stone.` absent")
            for (s, t) in ((1, 3), (3, 5), (4, 5), (5, 7)):
                key_press(page, cdp, str(s + 1))
                time.sleep(0.12)
                key_press(page, cdp, str(t + 1))
                time.sleep(0.22)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("key moves never reached END")
            _seed7_win_asserts(page)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("seed 7 by keys (select key 2 with exact "
                         "Selected./Reachable. copy, commit, finish) "
                         "wins at 1280x800: Delivered., Solved in 5 "
                         "moves. Optimal was 5., Final piles 2 2 2 0 "
                         "0 0 0 1, 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")
        # B: seed 7 win by real pointer taps on site controls.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 7)
            drive_moves_taps(page, None, False,
                             [(1, 3), (1, 3), (3, 5), (4, 5), (5, 7)])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("tap moves never reached END")
            _seed7_win_asserts(page)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("seed 7 by real site taps (2->4, 2->4, 4->6, "
                         "5->6, 6->8) wins at 1280x800, 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        return "; ".join(notes)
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
            expect_text(page, "Spend two stones to send one along a "
                        "road.", "TITLE tagline")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("TITLE overflow %dpx" % px)
            chrome_check(page, "TITLE")
            press_label(page, cdp, True, "^Start hauling$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("touch Start never entered RUN")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("RUN overflow %dpx" % px)
            ch = chrome_check(page, "RUN", require_sites=True)
            expect_text(page, "Moves left: 7. Pick a site with two or "
                        "more stones.", "RUN HUD at 375")
            # first move by real tap names both endpoints
            tap_site(page, cdp, True, 1)
            st = snap(page)
            if st["selected"] != 1:
                raise RuntimeError("touch select failed: %r" % st)
            tap_site(page, cdp, True, 3)
            if snap(page)["movesUsed"] != 1:
                raise RuntimeError("touch commit of (1,3) did not land")
            expect_text(page, "Two spent, one sent. Site 2 now 4, site 4 "
                        "now 1.", "touch post-move status")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("RUN after-move overflow %dpx" % px)
            for (s, t) in ((1, 3), (3, 5), (4, 5), (5, 7)):
                key_press(page, cdp, str(s + 1))
                time.sleep(0.12)
                key_press(page, cdp, str(t + 1))
                time.sleep(0.22)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("moves never reached END at 375")
            _seed7_win_asserts(page)
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            ch_end = chrome_check(page, "END")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 7 win at 375x667 (touch Start, tap site 2 -> "
                    "site 4 with exact status, keys finish; Delivered., "
                    "Solved in 5 moves. Optimal was 5.), 0px overflow "
                    "TITLE/RUN/END, chrome >= 44px (%s; %s), 0 page "
                    "errors" % (ch, ch_end))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-375-win", body)


def leg_play_320_lose(browser, base_url, deadline):
    def body():
        dd, path = find_budget_out_path(7)
        if not path:
            raise RuntimeError("mirror found no budget-out path for "
                               "seed 7")
        final = list(dd["piles"])
        for (s, t) in path:
            final = apply_move(final, s, t)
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
            chrome_check(page, "RUN", require_sites=True)
            drive_moves_taps(page, cdp, True, path)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("budget-out never reached END")
            txt = expect_text(page, "Out of moves.", "LOSE heading")
            want_piles = "Final piles: %s." % " ".join(
                str(x) for x in final)
            if want_piles not in txt:
                raise RuntimeError("END %r absent (got %r)"
                                   % (want_piles, txt[:400]))
            if ("Moves used: %d of %d." % (len(path),
                                           dd["budget"])) not in txt:
                raise RuntimeError("END moves-used line absent")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            ch = chrome_check(page, "END lose")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 7 budget-out lose by %d real taps at 320x568 "
                    "(Out of moves., %s, Moves used: %d of %d.), 0px "
                    "overflow, chrome >= 44px (%s), 0 page errors"
                    % (len(path), want_piles, len(path), dd["budget"],
                       ch))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-320-lose", body)


def leg_lose_dead_board(browser, base_url, deadline):
    def body():
        res = find_dead_board_path(2000)
        if res[0] is None:
            raise RuntimeError("mirror found no dead-board deal in "
                               "seeds 1..2000")
        dd, path = res
        final = list(dd["piles"])
        for (s, t) in path:
            final = apply_move(final, s, t)
        if any(final[i] > 1 for i in range(NSITES - 1)) or final[7] != 0:
            raise RuntimeError("dead-board path did not dead-end: %r"
                               % (final,))
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            goto_seed(page, base_url, dd["seed"])
            if page.evaluate(JS_STATE) != "TITLE":
                raise RuntimeError("did not land on TITLE")
            press_label(page, cdp, False, "^Start hauling$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("START never entered RUN")
            drive_moves_keys(page, cdp, path)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("dead board never reached END")
            txt = expect_text(page, "No moves left.",
                              "DEAD-BOARD lose heading")
            want_piles = "Final piles: %s." % " ".join(
                str(x) for x in final)
            if want_piles not in txt:
                raise RuntimeError("END %r absent" % want_piles)
            if ("Moves used: %d of %d." % (len(path),
                                           dd["budget"])) not in txt:
                raise RuntimeError("END moves-used line absent")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("dead-board lose on seed %d (%d moves, budget %d, "
                    "all seven sites <= 1 stone, goal empty): No moves "
                    "left., %s, 0 page errors"
                    % (dd["seed"], len(path), dd["budget"], want_piles))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("lose-dead-board", body)


def leg_undo(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 7)
            pre = snap(page)
            key_press(page, cdp, "2")
            time.sleep(0.12)
            key_press(page, cdp, "4")
            time.sleep(0.22)
            mid = snap(page)
            if mid["movesUsed"] != 1:
                raise RuntimeError("control move did not commit")
            # Undo stays live inside the 120 ms guard window.
            press_label(page, None, False, "^Undo$")
            time.sleep(0.3)
            after = snap(page)
            if after["movesUsed"] != pre["movesUsed"] \
                    or _norm_ints(after["piles"]) != \
                    _norm_ints(pre["piles"]) \
                    or after["bestDist"] != pre["bestDist"] \
                    or after["selected"] != pre["selected"] \
                    or after["budget"] != pre["budget"]:
                raise RuntimeError("undo did not restore exactly "
                                   "(guard-window undo)")
            if "Move taken back." not in body_text(page):
                raise RuntimeError("`Move taken back.` absent")
            if pre["legalMoves"] != after["legalMoves"]:
                raise RuntimeError("undo changed legalMoves")
            # Re-commit, then a second undo with no new move.
            key_press(page, cdp, "2")
            time.sleep(0.12)
            key_press(page, cdp, "4")
            time.sleep(0.35)
            if snap(page)["movesUsed"] != 1:
                raise RuntimeError("re-commit after undo did not land")
            press_label(page, None, False, "^Undo$")
            time.sleep(0.3)
            if snap(page)["movesUsed"] != 0:
                raise RuntimeError("second undo did not restore")
            press_label(page, None, False, "^Undo$")
            time.sleep(0.3)
            final = snap(page)
            if final["movesUsed"] != 0:
                raise RuntimeError("empty undo changed state")
            if "Nothing to take back." not in body_text(page):
                raise RuntimeError("`Nothing to take back.` absent")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("undo inside the guard window restores piles/"
                    "movesUsed/bestDist/selection/legalMoves exactly "
                    "with `Move taken back.`; re-commit then undo "
                    "restores; empty undo reads `Nothing to take "
                    "back.` with no state change, 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("undo-leg", body)


def leg_selection(browser, base_url, deadline):
    def body():
        notes = []
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 7)
            base_st = snap(page)
            # E1: illegal pick with nothing selected.
            tap_site(page, None, False, 3)   # site 4 holds 0 stones
            st = snap(page)
            if st["movesUsed"] != 0 or st["selected"] != -1:
                raise RuntimeError("E1 changed state: %r" % st)
            if _norm_ints(st["piles"]) != _norm_ints(base_st["piles"]):
                raise RuntimeError("E1 changed piles")
            if st["canUndo"]:
                raise RuntimeError("E1 pushed an undo snapshot")
            expect_text(page, "That site has fewer than two stones.",
                        "E1 status")
            notes.append("E1 illegal pick (site 4, 0 stones) shows the "
                         "exact line, no pile/budget/undo change")
            # E2: deselect.
            tap_site(page, None, False, 1)   # site 2, 6 stones
            if snap(page)["selected"] != 1:
                raise RuntimeError("select of site 2 failed")
            tap_site(page, None, False, 1)   # same site again
            st = snap(page)
            if st["selected"] != -1:
                raise RuntimeError("E2 deselect failed: selected %r"
                                   % (st["selected"],))
            if _norm_ints(st["piles"]) != _norm_ints(base_st["piles"]) \
                    or st["movesUsed"] != 0 or st["canUndo"]:
                raise RuntimeError("E2 changed piles/budget/undo")
            notes.append("E2 re-tap of the selected site deselects "
                         "only")
            # E3: non-neighbor reselect.
            tap_site(page, None, False, 1)   # select site 2
            tap_site(page, None, False, 2)   # site 3, non-neighbor
            st = snap(page)
            if st["selected"] != 2:
                raise RuntimeError("E3 reselect failed: selected %r"
                                   % (st["selected"],))
            if st["movesUsed"] != 0:
                raise RuntimeError("E3 spent budget")
            expect_text(page, "Moves left: 7. Now pick a neighboring "
                        "site.", "E3 status")
            # non-neighbor with fewer than two stones clears (E3 tail)
            tap_site(page, None, False, 5)   # site 6, 0 stones
            st = snap(page)
            if st["selected"] != -1:
                raise RuntimeError("E3 clear failed: selected %r"
                                   % (st["selected"],))
            if st["movesUsed"] != 0:
                raise RuntimeError("E3 clear spent budget")
            expect_text(page, "That site has fewer than two stones.",
                        "E3 clear status")
            notes.append("E3 non-neighbor reselects site 3 without "
                         "spending budget; non-neighbor with <2 stones "
                         "clears with the E1 line")
            # Esc deselects (keyboard parity for E2).
            tap_site(page, None, False, 1)
            if snap(page)["selected"] != 1:
                raise RuntimeError("select before Esc failed")
            key_press(page, None, "Escape")
            time.sleep(0.2)
            st = snap(page)
            if st["selected"] != -1:
                raise RuntimeError("Esc deselect failed: %r"
                                   % (st["selected"],))
            if st["movesUsed"] != 0:
                raise RuntimeError("Esc spent budget")
            notes.append("Esc clears the selection only")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return "; ".join(notes)
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("selection-leg", body)


def leg_reload_title(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 7)
            drive_moves_keys(page, cdp,
                             [(1, 3), (1, 3), (3, 5), (4, 5), (5, 7)])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("win never reached END")
            st = snap(page)
            if st["score"] != 500:
                raise RuntimeError("END score %r != 500" % (st["score"],))
            if st["best"] != 500:
                raise RuntimeError("best not persisted at END: %r"
                                   % (st["best"],))
            # Again deals a fresh run (contract: fresh boot seed).
            press_label(page, None, False, "^Haul again$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("AGAIN never re-entered RUN")
            st2 = snap(page)
            if st2["movesUsed"] != 0 or st2["best"] != 500:
                raise RuntimeError("fresh run state wrong: %r" % st2)
            key_press(page, cdp, "2")
            time.sleep(0.12)
            key_press(page, cdp, "4")
            time.sleep(0.3)
            if snap(page)["movesUsed"] != 1:
                raise RuntimeError("pre-reload move did not commit")
            page.reload(wait_until="load", timeout=20000)
            time.sleep(0.3)
            if not wait_state(page, "TITLE", 10.0):
                raise RuntimeError("reload did not return to TITLE "
                                   "(state=%s)" % page.evaluate(JS_STATE))
            expect_text(page, "Spend two stones to send one along a "
                        "road.", "TITLE tagline after reload")
            st3 = snap(page)
            if st3["piles"] is not None or st3["movesUsed"] != 0:
                raise RuntimeError("reload leaked run state: %r" % st3)
            if st3["best"] != 500:
                raise RuntimeError("best not persisted across reload: "
                                   "%r" % (st3["best"],))
            txt = body_text(page)
            # TITLE carries no best line by contract 1.10; if one is
            # present it must be the exact stored record, never a
            # fabricated value.
            m = re.search(r"(No best score yet\.|Best score: \d+\.)",
                          txt)
            if m is not None and m.group(1) not in (
                    "No best score yet.", "Best score: 500."):
                raise RuntimeError("best copy fabricated: %r"
                                   % m.group(1))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("mid-run reload returns to TITLE with no leaked run "
                    "state, best 500 persisted (probe best 500, TITLE "
                    "best line %r), 0 page errors"
                    % (m.group(1) if m else "absent per contract"))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("reload-title", body)


def leg_blocked_storage(browser, base_url, deadline):
    def body():
        notes = []
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False, blocked=True)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cons = []
            page.on("console",
                    lambda m: cons.append(m.text)
                    if m.type == "error" else None)
            cdp = bctx.new_cdp_session(page)
            goto_seed(page, base_url, 7)
            probe = page.evaluate(
                "(function () { try { void window.localStorage;"
                " return 'open'; } catch (e) { return 'blocked'; } })()")
            if probe != "blocked":
                raise RuntimeError("storage block not in force "
                                   "(probe=%r)" % probe)
            press_label(page, cdp, False, "^Start hauling$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("START never entered RUN (blocked)")
            drive_moves_keys(page, cdp,
                             [(1, 3), (1, 3), (3, 5), (4, 5), (5, 7)])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("blocked-storage win never reached "
                                   "END")
            txt = body_text(page)
            if "Delivered." not in txt:
                raise RuntimeError("blocked END win heading absent")
            m = re.search(r"(No best score yet\.|Best score: \d+\.)",
                          txt)
            if m is None:
                raise RuntimeError("blocked END best line absent")
            if m.group(1) == "No best score yet.":
                notes.append("blocked storage: END shows `No best "
                             "score yet.` (silent denial)")
            else:
                notes.append("blocked storage: in-memory best %r shown "
                             "at END (no persisted record)" % m.group(1))
            if snap(page)["outcome"] != "win":
                raise RuntimeError("blocked run did not win")
            real_errs = [e for e in errs if "blocked" not in e.lower()]
            if real_errs:
                raise RuntimeError("page errors under blocked storage: "
                                   "%s" % real_errs[:3])
            if cons:
                raise RuntimeError("console errors under blocked "
                                   "storage: %s" % cons[:3])
            notes.append("full win completes with denial silent, 0 "
                         "page/console errors")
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
                    raise RuntimeError("offline proof fetch returned %r"
                                       % got)
                n0 = len(reqs)
                drive_moves_keys(page, cdp,
                                 [(1, 3), (1, 3), (3, 5), (4, 5),
                                  (5, 7)])
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                if "Delivered." not in body_text(page):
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


def leg_keyboard_parity(browser, base_url, deadline):
    def body():
        notes = []
        # A: keys only (Space start, number keys, U undo, Esc).
        end_keys = None
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            goto_seed(page, base_url, 7)
            key_press(page, cdp, "2")
            time.sleep(0.2)
            if page.evaluate(JS_STATE) != "TITLE":
                raise RuntimeError("number key on TITLE left TITLE")
            page.keyboard.press("Space")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("Space on TITLE never entered RUN")
            key_press(page, cdp, "2")
            time.sleep(0.12)
            key_press(page, cdp, "4")
            time.sleep(0.22)
            if snap(page)["movesUsed"] != 1:
                raise RuntimeError("key move did not commit")
            key_press(page, cdp, "u")
            time.sleep(0.3)
            after = snap(page)
            if after["movesUsed"] != 0:
                raise RuntimeError("key U did not undo")
            if "Move taken back." not in body_text(page):
                raise RuntimeError("`Move taken back.` absent (keys)")
            drive_moves_keys(page, cdp,
                             [(1, 3), (1, 3), (3, 5), (4, 5), (5, 7)])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("key win never reached END")
            _seed7_win_asserts(page)
            st = snap(page)
            end_keys = (list(_norm_ints(st["piles"])), st["score"],
                        st["movesUsed"], st["outcome"])
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("keys alone: Space start, number-key "
                         "select/commit, U undo, full seed 7 win "
                         "(TITLE number key is a no-op)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")
        # B: taps only, same seed: END must match the key run exactly.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 7)
            drive_moves_taps(page, None, False,
                             [(1, 3), (1, 3), (3, 5), (4, 5), (5, 7)])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("tap win never reached END")
            _seed7_win_asserts(page)
            st = snap(page)
            end_taps = (list(_norm_ints(st["piles"])), st["score"],
                        st["movesUsed"], st["outcome"])
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if end_keys != end_taps:
            raise RuntimeError("key/tap parity broken: keys %r != taps "
                               "%r" % (end_keys, end_taps))
        notes.append("tap path END state identical to key path (%r)"
                     % (end_keys,))
        return "; ".join(notes)
    return _run_leg("keyboard-parity", body)


def leg_guard(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 7)
            # Move 1 by taps with no inter-tap sleeps, then a second
            # select+commit pair dispatched inside the 120 ms guard.
            s1 = find_site(page, 2)
            d1 = find_site(page, 4)
            if not s1 or not d1:
                raise RuntimeError("site controls missing")
            tap_at(page, cdp, s1["x"], s1["y"], False, sleep=False)
            time.sleep(0.03)
            tap_at(page, cdp, d1["x"], d1["y"], False, sleep=False)
            time.sleep(0.02)
            mid = snap(page)
            if mid["movesUsed"] != 1:
                raise RuntimeError("first gesture did not commit: %r"
                                   % mid)
            # Second gesture inside the guard window.
            s2 = find_site(page, 2)
            d2 = find_site(page, 4)
            if not s2 or not d2:
                raise RuntimeError("site controls missing (2)")
            tap_at(page, cdp, s2["x"], s2["y"], False, sleep=False)
            time.sleep(0.02)
            tap_at(page, cdp, d2["x"], d2["y"], False, sleep=False)
            time.sleep(0.3)
            st = snap(page)
            if st["movesUsed"] != 1:
                raise RuntimeError("guard failed: second gesture "
                                   "committed (movesUsed %r)"
                                   % (st["movesUsed"],))
            if _norm_ints(st["piles"]) != _norm_ints(mid["piles"]):
                raise RuntimeError("guard failed: piles changed %r -> "
                                   "%r" % (mid["piles"], st["piles"]))
            # After the guard expires a fresh commit lands normally.
            # The guarded gesture may have left a selection behind, so
            # read it and drive from the known state.
            sel = snap(page)["selected"]
            if sel == 1:
                pass                      # site 2 selected: dest commits
            else:
                if sel != -1:
                    key_press(page, cdp, "Escape")
                    time.sleep(0.15)
                s3 = find_site(page, 2)
                if not s3:
                    raise RuntimeError("site 2 missing (post-guard)")
                tap_at(page, cdp, s3["x"], s3["y"], False, sleep=False)
                time.sleep(0.05)
            d3 = find_site(page, 4)
            if not d3:
                raise RuntimeError("site 4 missing (post-guard)")
            tap_at(page, cdp, d3["x"], d3["y"], False, sleep=True)
            time.sleep(0.2)
            st2 = snap(page)
            if st2["movesUsed"] != 2:
                raise RuntimeError("post-guard commit did not land "
                                   "(movesUsed %r)" % (st2["movesUsed"],))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("two rapid gestures: first commits one move, the "
                    "second inside the 120 ms guard is ignored "
                    "(movesUsed stays 1, piles unchanged), a commit "
                    "after expiry lands (movesUsed 2), 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("guard-leg", body)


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
                press_label(page, cdp, touch, "^Start hauling$")
                if not wait_state(page, "RUN", 10.0):
                    raise RuntimeError("Start never entered RUN at "
                                       + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("RUN overflow %dpx at %s"
                                       % (px, label))
                r_chrome = chrome_check(page, "RUN " + label,
                                        require_sites=True)
                tap_site(page, cdp, touch, 1)
                tap_site(page, cdp, touch, 3)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("RUN after-move overflow %dpx "
                                       "at %s" % (px, label))
                a_chrome = chrome_check(page, "RUN after-move " + label,
                                        require_sites=True)
                drive_moves_taps(page, cdp, touch,
                                 [(1, 3), (3, 5), (4, 5), (5, 7)])
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("END overflow %dpx at %s"
                                       % (px, label))
                if "Delivered." not in body_text(page):
                    raise RuntimeError("win heading absent at " + label)
                e_chrome = chrome_check(page, "END " + label)
                if errs:
                    raise RuntimeError("page errors: %s" % errs[:3])
                notes.append("%s: TITLE/RUN/RUN after-move/END win all "
                             "0px horizontal overflow; every visible "
                             "control >= 44px short axis and unclipped "
                             "(%s; %s; %s; %s), 0 page errors"
                             % (label, t_chrome, r_chrome, a_chrome,
                                e_chrome))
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
    "lose-dead-board": leg_lose_dead_board,
    "undo-leg": leg_undo,
    "selection-leg": leg_selection,
    "reload-title": leg_reload_title,
    "blocked-storage": leg_blocked_storage,
    "network": leg_network,
    "keyboard-parity": leg_keyboard_parity,
    "guard-leg": leg_guard,
    "overflow-44": leg_overflow_44,
}


# --- leg: roster (grep gate over dev/*.py) ------------------------------
# Classified exceptions, each named in writing (contract 3.4: fixtures
# are excluded only by explicit paths, never by silent skip):
#   1. haul-proof.py itself: this gate names the retired values it
#      hunts (cache 60, 20-game) in its own source.
#   2. Red-anchor finding text in every harness: lines carrying a RED
#      FINDING / red anchor marker name the base value on purpose.
#   3. live-channel-proof.py release-wave items: HERO_PARAGRAPH and
#      HUB_VERSION pin the SERVED hub and move only in the release
#      wave (collision map, Session 103).
#   4. tint-proof.py historical hero probes: the retired hero strings
#      are kept as red-anchor probes alongside HERO_LIVE, marked
#      historical on the line.

RETIRED_CACHE_TOKEN = "60"
RETIRED_GAMES_TOKEN = "20"

RED_MARKERS = ("RED FINDING", "red-anchor", "red anchor", "RED-ANCHOR",
               "RED-ANCHOR", "RED:")

EXCEPTIONS = [
    ("haul-proof.py", None,
     "own grep-gate source names the retired values it hunts"),
    ("live-channel-proof.py", 'HERO_PARAGRAPH = "Twenty games',
     "release-wave item: served hero paragraph (collision map)"),
    ("live-channel-proof.py", "release-wave",
     "release-wave commentary for HUB_VERSION/hero"),
    ("tint-proof.py", "# historical",
     "retired hero string kept as a named historical probe"),
]

EXPECT_RE = re.compile(r"(==|!=|>=|<=|(?<![\w.])=(?!=)|want|expect|"
                       r"CACHE_VERSION)", re.I)
GAME_CTX_RE = re.compile(r"games?|cards?|roster|GAMES|CARDS", re.I)


def _classified(fname, line):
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
                     r"PAGE_COUNT|URL_COUNT|GAMES)\s*=\s*20\b", line):
            hit = True
        elif re.search(r"!=\s*20\b", line) and ("card" in line.lower()
                                               or "game" in line.lower()):
            hit = True
        elif re.search(r"\b20 (games|cards)\b", line, re.I):
            hit = True
        elif re.search(r"Twenty games", line):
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
        fails.append("live cache-60 pins remain: %s"
                     % ", ".join(cache_hits[:12]))
    if game_hits:
        fails.append("live 20-game pins remain: %s"
                     % ", ".join(game_hits[:12]))
    if fails:
        record("roster", "FAIL", "; ".join(fails))
        say("CHECK roster: FAIL %s" % "; ".join(fails))
        return False
    detail = ("0 live cache-60 pins and 0 live 20-game pins across "
              "%d dev/*.py files; classified exceptions named in "
              "source: haul-proof.py own gate, red-anchor finding "
              "text in every harness, live-channel release-wave "
              "hero/HUB_VERSION, tint historical hero probes; %d "
              "excepted line(s) observed" % (scanned, len(excepted)))
    record("roster", "PASS", detail)
    say("CHECK roster: PASS 0 live cache-60 / 0 live 20-game pins "
        "across %d files (%d classified excepted line(s))"
        % (scanned, len(excepted)))
    return True


# --- red anchor (contract section 3.1: exactly 8 findings) ---------------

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
    game_file = "website/games/haul.html"
    if not exists(game_file):
        findings.append(
            "RED FINDING 1/8: missing game file at base %s (%s)"
            % (base, game_file))
    game_text = show(game_file)
    if "window.__haul" not in game_text:
        findings.append(
            "RED FINDING 2/8: missing probe at base %s (window.__haul "
            "absent with no game file)" % base)
    hub = show("website/index.html")
    oneway_i = hub.find('<div class="game-name">ONEWAY</div>')
    haul_i = hub.find('<div class="game-name">HAUL</div>')
    if oneway_i < 0 or haul_i < 0 or not oneway_i < haul_i:
        findings.append(
            "RED FINDING 3/8: missing hub card for HAUL after ONEWAY "
            "at base %s (no HAUL card in #games after ONEWAY)" % base)
    if not exists("website/assets/game-haul.png"):
        findings.append(
            "RED FINDING 4/8: missing capture at base %s "
            "(website/assets/game-haul.png)" % base)
    if "Twenty-one games, one arcade." not in hub:
        findings.append(
            "RED FINDING 5/8: hero not twenty-one at base %s (hub "
            "still reads \"Twenty games, one arcade.\")" % base)
    sw = show("website/sw.js")
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw or "")
    bv = int(m.group(1)) if m else None
    if bv != 61:
        findings.append(
            "RED FINDING 6/8: CACHE_VERSION still %s at base %s (want "
            "61)" % (bv, base))
    pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw or "", re.S)
    entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
    if not (len(entries) == 34 and "./games/haul.html" in entries):
        findings.append(
            "RED FINDING 7/8: precache still %d with no "
            "'./games/haul.html' entry at base %s (want 34 with haul "
            "after oneway)" % (len(entries), base))
    smap = show("website/sitemap.xml")
    locs = re.findall(r"<loc>", smap or "")
    if not (len(locs) == 28 and "games/haul.html" in (smap or "")):
        findings.append(
            "RED FINDING 8/8: sitemap still %d locs with no "
            "games/haul.html loc at base %s (want 28 with haul after "
            "oneway)" % (len(locs), base))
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
    ap = argparse.ArgumentParser(description="HAUL proof harness "
                                 "(Story 273)")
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
                    help="run one leg only (a narrowed run never claims "
                         "full PASS on the legs it skipped)")
    ap.add_argument("--balance-full", action="store_true",
                    help="balance seeds 1..2000 (the default on a "
                         "full run; kept for parity with siblings)")
    args = ap.parse_args()

    t_start = time.time()
    deadline = t_start + RUN_BUDGET_S
    repo = repo_root()
    red_mode = args.red_anchor is not None
    port = args.port

    say("Story 273 HAUL proof harness [python: %s]" % sys.executable)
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
        if len(findings) == 8:
            say("RED ANCHOR CONFIRMED: 8 named findings base=%s"
                % args.red_anchor)
            say("RESULT: RED (exit 2)")
            return EXIT_RED
        say("FAIL: red anchor broken (findings=%d want 8): %s"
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
    if not wait_http(base_url + "/games/haul.html"):
        say("FAIL: local server did not answer on /games/haul.html")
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
