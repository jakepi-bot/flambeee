#!/usr/bin/env python3
"""ONEWAY proof harness (Story 269, Session 102, Kai).

Legs (binding order): static, mirror, balance, browser, roster.
  static    game-file contract + Story 268 surface: single self-contained
            file, zero network tokens, no inline handlers, one CONFIG
            (5 numeric keys + BEST_KEY) with matching CONFIG_MIN/MAX,
            canonical mulberry32, one storage key, section 1.10 copy
            byte-for-byte with zero em dashes, probe with 12 members;
            hub card after CREASE, hero twenty-two, capture IHDR 1280x800,
            cache 62 on sw.js line 21, precache 35 with oneway after
            crease, sitemap 29.
  mirror    independent Python mulberry32 + deal + flip simulation + BFS
            solver written from contract sections 1.1 to 1.3 without
            reading the game file's logic: canonical draws, Examples
            1-3, count integrity invariant (E10), pinned vectors
            7/42/1371 with worked count sequences; page expert(seed)
            equals mirror field by field for seeds 1..200 and the three
            pins through the live probe.
  balance   mirror over seeds 1..2000, expert/random/naive/greedy per
            section 1.11, every threshold enforced verbatim. BALANCE_SEEDS
            2000, MIRROR_SEEDS 200 (contract 3.5).
  browser   play-1280-win (seed 7 by keys and by taps), play-375-win,
            play-320-lose, lose-budget, undo-leg, reload-title,
            blocked-storage, network, keyboard-parity, again-redeals,
            ergonomics-overflow (real Chromium, real taps/keys; probe
            reads for assertions only).
  roster    pin sweep gate: zero live cache-59 pins and zero live
            19-game pins under dev/*.py outside classified exceptions
            (historical red-anchor bases and release-wave items).

Red anchor: --red-anchor 98f9002 exits 2 naming exactly the 6 findings.
Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3. Port preflight bind
before spawn; a busy port refuses, spawns nothing, kills nothing.
RUN_BUDGET_S 600. DEFAULT_PORT 8966 (fresh for Session 102).
Zero website bytes written.

Runs under:
    env -u PYTHONPATH python3 dev/oneway-proof.py [--root PATH]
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
if (not os.environ.get("FLAMBEEE_ONEWAY_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_ONEWAY_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv, _reexec_env)
    except OSError:
        pass

RUN_BUDGET_S = 600
VIEWPORT_DESKTOP = (1280, 800)
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
DEFAULT_PORT = 8966
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
RED_BASE = "98f9002"
CHROME_FLOOR_PX = 44.0
BALANCE_SEEDS = 2000
MIRROR_SEEDS = 200

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No browser legs ran."
)

# --- contract tables (design handoff sections 1.1-1.11, 2.1-2.2) -------
NV = 9
EDGES = [(0, 1), (0, 3), (0, 8), (1, 2), (1, 6), (2, 3), (2, 5),
         (3, 4), (4, 5), (4, 7), (5, 6), (6, 7), (7, 8)]
DEGREES = tuple(sum(1 for (u, v) in EDGES if u == x or v == x)
                for x in range(NV))
SLACK = 2
PTS_WIN_BASE = 500
PTS_WIN_PER_FOLD = 20
PTS_LOSE_MAX = 200
ANIM_MS = 120
RANDOM_SEED_OFFSET = 1000003

CONFIG_DEFAULTS = {
    "SLACK": 2, "PTS_WIN_BASE": 500, "PTS_WIN_PER_FOLD": 20,
    "PTS_LOSE_MAX": 200, "ANIM_MS": 120,
}
CONFIG_RANGES = {
    "SLACK": (1, 3), "PTS_WIN_BASE": (300, 800),
    "PTS_WIN_PER_FOLD": (10, 40), "PTS_LOSE_MAX": (100, 250),
    "ANIM_MS": (80, 250),
}
BEST_KEY = "flambeee-oneway-best"
CONFIG_KEYS = tuple(CONFIG_DEFAULTS) + ("BEST_KEY",)

CANON_MULBERRY7 = (0.011704753153026104, 0.06195825757458806,
                   0.97690763277933)

# Key char per edge index (contract 1.5): 1..9, 0, Q, W, E.
EDGE_KEYS = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0",
             "q", "w", "e")


def _worked(final_counts, steps):
    return steps


PINNED_VECTORS = {
    7: {
        "badges": [1, 1, 3, 1, 2, 2, 0, 1, 2],
        "start": [0, 0, 0, 2, 1, 3, 5, 3, 4, 4, 5, 7, 7],
        "target": [0, 3, 8, 2, 1, 2, 2, 4, 5, 4, 5, 7, 8],
        "scrambleEdges": [2, 5, 1, 8, 6, 12, 7],
        "K": 7, "attempts": 1,
        "expertMoves": [1, 2, 5, 6, 7, 8, 12],
        "depth": 7, "budget": 9, "score": 360, "solved": True,
        "worked": [
            [2, 1, 1, 3, 2, 2, 0, 2, 0],
            [1, 1, 1, 3, 2, 2, 0, 2, 1],
            [1, 1, 2, 2, 2, 2, 0, 2, 1],
            [1, 1, 3, 2, 2, 1, 0, 2, 1],
            [1, 1, 3, 1, 3, 1, 0, 2, 1],
            [1, 1, 3, 1, 2, 2, 0, 2, 1],
            [1, 1, 3, 1, 2, 2, 0, 1, 2],
        ],
    },
    42: {
        "badges": [1, 1, 1, 1, 3, 1, 2, 2, 1],
        "start": [1, 0, 0, 2, 1, 2, 5, 3, 5, 7, 5, 6, 7],
        "target": [0, 3, 8, 1, 6, 2, 5, 4, 4, 4, 6, 7, 7],
        "scrambleEdges": [2, 7, 9, 0, 4, 8, 11, 1, 10, 3],
        "K": 10, "attempts": 1,
        "expertMoves": [2, 4, 5, 7, 8, 9, 10, 11],
        "depth": 8, "budget": 10, "score": 340, "solved": True,
        "worked": [
            [1, 2, 2, 1, 0, 3, 1, 2, 1],
            [1, 1, 2, 1, 0, 3, 2, 2, 1],
            [1, 1, 1, 2, 0, 3, 2, 2, 1],
            [1, 1, 1, 1, 1, 3, 2, 2, 1],
            [1, 1, 1, 1, 2, 2, 2, 2, 1],
            [1, 1, 1, 1, 3, 2, 2, 1, 1],
            [1, 1, 1, 1, 3, 1, 3, 1, 1],
            [1, 1, 1, 1, 3, 1, 2, 2, 1],
        ],
    },
    1371: {
        "badges": [1, 2, 2, 0, 2, 1, 3, 1, 1],
        "start": [0, 3, 8, 2, 1, 3, 5, 3, 4, 7, 6, 7, 8],
        "target": [1, 0, 8, 1, 6, 2, 2, 4, 5, 4, 6, 6, 7],
        "scrambleEdges": [12, 5, 7, 8, 6, 4, 0, 11, 9, 3, 1],
        "K": 11, "attempts": 1,
        "expertMoves": [0, 1, 3, 4, 5, 6, 7, 8, 9, 11, 12],
        "depth": 11, "budget": 13, "score": 280, "solved": True,
        "worked": [
            [0, 2, 1, 3, 1, 1, 1, 2, 2],
            [1, 2, 1, 2, 1, 1, 1, 2, 2],
            [1, 3, 0, 2, 1, 1, 1, 2, 2],
            [1, 2, 0, 2, 1, 1, 2, 2, 2],
            [1, 2, 1, 1, 1, 1, 2, 2, 2],
            [1, 2, 2, 1, 1, 0, 2, 2, 2],
            [1, 2, 2, 0, 2, 0, 2, 2, 2],
            [1, 2, 2, 0, 1, 1, 2, 2, 2],
            [1, 2, 2, 0, 2, 1, 2, 1, 2],
            [1, 2, 2, 0, 2, 1, 3, 0, 2],
            [1, 2, 2, 0, 2, 1, 3, 1, 1],
        ],
    },
}

PROBE_MEMBERS = ("version", "config", "bounds", "state", "badges",
                 "heads", "counts", "used", "flipsLeft", "history",
                 "best", "expert")

HERO_TWENTY_TWO = ("Twenty-two games, one arcade. All free, "
                   "all in your browser.")
HERO_TWENTY_ONE = ("Twenty-one games, one arcade. All free, "
                   "all in your browser.")
HERO_NINETEEN = ("Nineteen games, one arcade. All free, "
                 "all in your browser.")
CARD_NAME = '<div class="game-name">ONEWAY</div>'
CARD_DESC = ("Nine junctions, thirteen one-way streets. Reverse a "
             "street to move its count, and match every badge before "
             "the flips run out.")
CARD_ALT = ("ONEWAY game screen showing a street map with arrows, "
            "junction counts, and a badge line")

COPY_NEEDLES = [
    ("ONEWAY - Flambeee", "document title"),
    (">ONEWAY<", "heading"),
    ("Reverse one street at a time. Match every count.", "TITLE tagline"),
    ("Each street points out of one junction.", "TITLE how line 1"),
    ("Reverse a street to move its count to the other end.",
     "TITLE how line 2"),
    ("Win when every count matches its badge. Lose when the flips "
     "run out.", "TITLE how line 3"),
    ("Badges 1 to 9:", "RUN badge line"),
    (": count ", "junction count line"),
    ("of badge ", "junction badge phrase"),
    (" Matched.", "matched suffix"),
    ("Flips left: ", "HUD flips left"),
    ("Matched: ", "HUD matched"),
    (" reversed. Junction ", "post-flip status"),
    (" now ", "post-flip counts"),
    ("Flip taken back.", "undo status"),
    ("Nothing to take back.", "undo-empty status"),
    ("Counts matched.", "END win heading"),
    ("Your counts: ", "END counts line"),
    ("Flips used: ", "END used line"),
    ("Out of flips.", "END lose heading"),
    ("Matched junctions: ", "END lose matched line"),
    ("Best score: ", "END best line"),
    ("No best score yet.", "END no-record line"),
    (">Start<", "Start button"),
    (">Again<", "Again button"),
    (">Undo<", "Undo button"),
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
                "lose-budget", "undo-leg", "reload-title",
                "blocked-storage", "network", "keyboard-parity",
                "again-redeals", "ergonomics-overflow")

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


def out_counts(heads):
    counts = [0] * NV
    for h in heads:
        counts[h] += 1
    return counts


def flip_heads(heads, edge):
    u, v = EDGES[edge]
    out = list(heads)
    out[edge] = v if out[edge] == u else u
    return out


def invariant_ok(heads):
    """E10: sum(out) = 13, each out in [0, degree], head is an endpoint."""
    if len(heads) != len(EDGES):
        return False
    for i, h in enumerate(heads):
        u, v = EDGES[i]
        if h not in (u, v):
            return False
    counts = out_counts(heads)
    if sum(counts) != len(EDGES):
        return False
    return all(0 <= counts[x] <= DEGREES[x] for x in range(NV))


def _heads_key(heads):
    return ",".join(str(x) for x in heads)


def bfs_solve(start, badges):
    """Section 1.3 BFS: neighbours edge 0..12, comma-joined heads key,
    first satisfying state dequeued wins, parent path reconstructed."""
    start = tuple(start)
    badges = tuple(badges)
    if tuple(out_counts(start)) == badges:
        return []
    parent = {_heads_key(start): None}
    move_of = {}
    queue = deque([start])
    edges = EDGES
    while queue:
        cur = queue.popleft()
        cur_counts = out_counts(cur)
        for edge in range(len(edges)):
            u, v = edges[edge]
            old = cur[edge]
            new_head = v if old == u else u
            nxt = cur[:edge] + (new_head,) + cur[edge + 1:]
            key = _heads_key(nxt)
            if key in parent:
                continue
            parent[key] = _heads_key(cur)
            move_of[key] = edge
            if old == u:
                tc = list(cur_counts)
                tc[u] -= 1
                tc[v] += 1
            else:
                tc = list(cur_counts)
                tc[v] -= 1
                tc[u] += 1
            if tuple(tc) == badges:
                path = []
                k = key
                while parent[k] is not None:
                    path.append(move_of[k])
                    k = parent[k]
                path.reverse()
                return path
            queue.append(nxt)
    return None


def win_score(used):
    return max(0, PTS_WIN_BASE - PTS_WIN_PER_FOLD * used)


def lose_score(matches):
    return max(0, (PTS_LOSE_MAX * matches) // NV)


def match_count(counts, badges):
    return sum(1 for a, b in zip(counts, badges) if a == b)


def mirror_deal(seed):
    """Section 1.2 deal: K, 13 target bits, K Fisher-Yates swaps,
    rejection on BFS depth < 5 with the rng stream continuing."""
    seed = to_int32(seed)
    rng = mulberry32(seed)
    attempts = 0
    while True:
        attempts += 1
        if attempts > 20:
            raise RuntimeError(
                "deal for seed %d needs more than 20 attempts (E12)"
                % seed)
        K = 7 + int(math.floor(rng() * 5))
        target = []
        for i in range(len(EDGES)):
            bit = int(math.floor(rng() * 2))
            target.append(EDGES[i][0] if bit == 0 else EDGES[i][1])
        idx = list(range(len(EDGES)))
        for j in range(K):
            p = j + int(math.floor(rng() * (len(EDGES) - j)))
            idx[j], idx[p] = idx[p], idx[j]
        scramble = idx[:K]
        sset = set(scramble)
        start = []
        for i in range(len(EDGES)):
            if i in sset:
                u, v = EDGES[i]
                start.append(v if target[i] == u else u)
            else:
                start.append(target[i])
        badges = out_counts(target)
        moves = bfs_solve(start, badges)
        depth = len(moves)
        if depth >= 5:
            return {"seed": seed, "badges": badges, "start": start,
                    "target": target, "scrambleEdges": scramble,
                    "K": K, "attempts": attempts,
                    "expertMoves": moves, "depth": depth,
                    "budget": depth + SLACK,
                    "score": win_score(depth), "solved": True}


def mirror_expert(seed):
    return mirror_deal(seed)


def play_policy(deal, seed, policy):
    """Section 1.11 policies on one deal, scored per section 1.4."""
    badges = deal["badges"]
    budget = deal["budget"]
    heads = list(deal["start"])
    used = 0
    won = False
    if policy == "expert":
        for edge in deal["expertMoves"]:
            heads = flip_heads(heads, edge)
            used += 1
        won = out_counts(heads) == badges
        return {"score": win_score(used) if won else lose_score(0),
                "win": won, "used": used}
    rng = None
    if policy == "random":
        rng = mulberry32(to_int32(seed + RANDOM_SEED_OFFSET))
    while used < budget:
        if policy == "random":
            edge = int(math.floor(rng() * len(EDGES)))
            if edge > len(EDGES) - 1:
                edge = len(EDGES) - 1
        elif policy == "naive":
            counts = out_counts(heads)
            edge = 0
            for v in range(NV):
                if counts[v] > badges[v]:
                    for i in range(len(EDGES)):
                        if heads[i] == v:
                            edge = i
                            break
                    break
        elif policy == "greedy":
            best_edge, best_key = None, None
            for e in range(len(EDGES)):
                trial = flip_heads(heads, e)
                tc = out_counts(trial)
                l1 = sum(abs(tc[x] - badges[x]) for x in range(NV))
                key = (0 if tc == badges else 1, l1, e)
                if best_key is None or key < best_key:
                    best_key, best_edge = key, e
            edge = best_edge
        else:
            raise ValueError(policy)
        heads = flip_heads(heads, edge)
        used += 1
        if out_counts(heads) == badges:
            won = True
            break
    if won:
        return {"score": win_score(used), "win": True, "used": used}
    return {"score": lose_score(match_count(out_counts(heads), badges)),
            "win": False, "used": used}


# --- leg: mirror pure (no browser) --------------------------------------

def leg_mirror_pure():
    fails = []
    r = mulberry32(to_int32(7))
    draws = (r(), r(), r())
    if draws != CANON_MULBERRY7:
        fails.append("mulberry32(7) draws %r != %r"
                     % (draws, CANON_MULBERRY7))
    # Example 1: one flip transfers one unit (edge 2, junctions 0 and 8).
    heads0 = [0, 0, 0, 1, 1, 2, 2, 3, 4, 4, 5, 6, 7]
    if out_counts(heads0) != [3, 2, 2, 1, 2, 1, 1, 1, 0]:
        fails.append("Example 1 start counts wrong")
    heads1 = flip_heads(heads0, 2)
    if heads1[2] != 8 or out_counts(heads1) != [2, 2, 2, 1, 2, 1, 1, 1, 1]:
        fails.append("Example 1 flip counts wrong")
    # Example 2: flipping back restores exactly.
    heads2 = flip_heads(heads1, 2)
    if heads2 != heads0:
        fails.append("Example 2 flip-back does not restore")
    for label, hh in (("Example 1 start", heads0), ("Example 1 flip", heads1),
                      ("Example 2 flip-back", heads2)):
        if not invariant_ok(hh):
            fails.append("%s violates E10 invariant" % label)
    # Example 3: seed 7 badges are satisfied by the target (predicate
    # only; uniqueness is never asserted).
    if out_counts(PINNED_VECTORS[7]["target"]) != PINNED_VECTORS[7]["badges"]:
        fails.append("Example 3 seed-7 target does not satisfy badges")
    for seed, pin in sorted(PINNED_VECTORS.items()):
        try:
            exp = mirror_expert(seed)
        except Exception as exc:
            fails.append("pin seed %d mirror raised: %s" % (seed, exc))
            continue
        for key in ("badges", "start", "target", "scrambleEdges", "K",
                    "attempts", "expertMoves", "depth", "budget",
                    "score", "solved"):
            if exp[key] != pin[key]:
                fails.append("pin seed %d %s %r != %r"
                             % (seed, key, exp[key], pin[key]))
        heads = list(pin["start"])
        if not invariant_ok(heads):
            fails.append("pin seed %d start violates E10" % seed)
        seq = []
        for mv in pin["expertMoves"]:
            heads = flip_heads(heads, mv)
            if sum(out_counts(heads)) != 13 or not invariant_ok(heads):
                fails.append("pin seed %d E10 broken after flip %d"
                             % (seed, mv))
            seq.append(out_counts(heads))
        if seq != pin["worked"]:
            fails.append("pin seed %d worked counts %r != %r"
                         % (seed, seq, pin["worked"]))
        if out_counts(heads) != pin["badges"]:
            fails.append("pin seed %d replay does not satisfy badges"
                         % seed)
    if fails:
        record("mirror-pure", "FAIL", "; ".join(fails[:6]))
        say("CHECK mirror-pure: FAIL %s" % "; ".join(fails[:6]))
        return False
    detail = ("mulberry32(7) canonical draws exact; Examples 1-3 exact; "
              "pins 7/42/1371 field-exact with worked count sequences; "
              "E10 invariant (sum(out)=13) after every flip; no unique "
              "winning orientation asserted")
    record("mirror-pure", "PASS", detail)
    say("CHECK mirror-pure: PASS %s" % detail)
    return True


# --- leg: static (game file + Story 268 surface) ------------------------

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

    game_path = Path(webdir) / "games" / "oneway.html"
    text = ""
    if not game_path.is_file():
        fail("missing website/games/oneway.html")
    else:
        try:
            text = game_path.read_text()
        except Exception as exc:
            fail("cannot read oneway.html: %s" % exc)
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
                fail("CONFIG numeric keys %s != contract 5"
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
                fail("CONFIG_MIN/MAX key sets != the 5 numeric keys")
            for name in CONFIG_DEFAULTS:
                lo, hi, dv = pmin.get(name), pmax.get(name), \
                    CONFIG_DEFAULTS[name]
                elo, ehi = CONFIG_RANGES[name]
                if lo is None or hi is None or not (lo <= dv <= hi):
                    fail("bounds %s [%r, %r] excludes default %r"
                         % (name, lo, hi, dv))
                if lo != elo or hi != ehi:
                    fail("bounds %s [%r, %r] != contract [%r, %r]"
                         % (name, lo, hi, elo, ehi))
            if "BEST_KEY" in mn or "BEST_KEY" in mx:
                fail("BEST_KEY present in CONFIG_MIN/CONFIG_MAX")
        for needle in ("a |= 0; a = a + 0x6D2B79F5 | 0;",
                       "Math.imul(a ^ a >>> 15, 1 | a)",
                       "Math.imul(t ^ t >>> 7, 61 | t) ^ t",
                       "((t ^ t >>> 14) >>> 0) / 4294967296"):
            if needle not in text:
                fail("mulberry32 canonical line absent: %r" % needle)
        r7 = mulberry32(to_int32(7))
        if (r7(), r7(), r7()) != CANON_MULBERRY7:
            fail("mirror mulberry32(7) canonical check broken")
        if not re.search(r"(?:min-height|height):\s*(4[4-9]|[5-9][0-9])px",
                         text):
            fail("44px target contract absent from CSS (no min-height "
                 "or height >= 44px)")
        pm = re.search(r"window\.__oneway\s*=\s*\{", text)
        if not pm:
            fail("window.__oneway probe block absent")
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
                fail("window.__oneway probe block unterminated")
            else:
                if not re.search(r"\bversion\s*:\s*1\b", body):
                    fail("probe version != 1")
                for member in PROBE_MEMBERS:
                    if not re.search(r"\b%s\s*:" % re.escape(member), body):
                        fail("probe member %r absent" % member)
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
        # exactly one distinct storage key literal in the file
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
                ("<title>ONEWAY - Flambeee</title>", "head title"),
                ('<link rel="canonical" href="https://flambeee.com/games/'
                 'oneway.html">', "head canonical"),
                ('og:title" content="ONEWAY - Flambeee"', "og:title"),
                ('og:description" content="%s"' % CARD_DESC,
                 "og:description"),
                ('"@type":"VideoGame"', "JSON-LD type"),
                ('"name":"ONEWAY - Flambeee"', "JSON-LD name"),
                ('"description":"%s"' % CARD_DESC, "JSON-LD description")):
            if needle not in text:
                fail("head surface absent (%s): %r" % (label, needle))

    # Story 268 surface (read here, owned there).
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
        if "CREASE" in names and "ONEWAY" in names:
            if names.index("ONEWAY") != names.index("CREASE") + 1:
                fail("ONEWAY card not immediately after CREASE")
        else:
            fail("CREASE/ONEWAY card pair absent (%r)" % (names[-3:],))
        if CARD_NAME not in games_html:
            fail("ONEWAY card name row absent")
        ci = games_html.find("assets/game-oneway.png")
        if ci < 0:
            fail("ONEWAY card image absent")
        else:
            start = games_html.rfind('<div class="game-card">', 0, ci)
            end = games_html.find('<div class="game-card">', ci)
            card = games_html[start:end if end > 0 else len(games_html)]
            for needle, label in ((CARD_DESC, "card desc"),
                                  (CARD_ALT, "card alt"),
                                  ("games/oneway.html", "card Play href"),
                                  (">Play<", "card Play text")):
                if needle not in card:
                    fail("hub card %s absent" % label)
        if HERO_TWENTY_TWO not in hub:
            fail("hero line not Twenty-two")
        if HERO_TWENTY_ONE in hub:
            fail("hero line still Twenty-one")
    png = Path(webdir) / "assets" / "game-oneway.png"
    if not png.is_file():
        fail("missing website/assets/game-oneway.png")
    else:
        ihdr = _png_ihdr(png)
        if ihdr != (1280, 800):
            fail("game-oneway.png IHDR %r != (1280, 800)" % (ihdr,))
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
        pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw, re.S)
        entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
        if len(entries) != 35:
            fail("precache count %d != 35" % len(entries))
        if "./games/oneway.html" not in entries:
            fail("precache missing './games/oneway.html'")
        elif "./games/crease.html" in entries and \
                entries.index("./games/oneway.html") != \
                entries.index("./games/crease.html") + 1:
            fail("oneway precache entry not immediately after crease")
        if "./assets/game-oneway.png" in entries:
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
        oneway_line = ("<url><loc>https://flambeee.com/games/oneway.html"
                       "</loc></url>")
        if oneway_line not in smap:
            fail("sitemap oneway loc absent")
        else:
            lines = smap.splitlines()
            ci2 = next((i for i, ln in enumerate(lines)
                        if "games/crease.html" in ln), None)
            if ci2 is None or ci2 + 1 >= len(lines) \
                    or "games/oneway.html" not in lines[ci2 + 1]:
                fail("sitemap oneway loc not immediately after crease")
    if fails:
        record("static", "FAIL", "; ".join(fails[:8]))
        say("CHECK static: FAIL (%d findings)" % len(fails))
        return False
    record("static", "PASS",
           "single self-contained file, zero network tokens, no inline "
           "handlers, CONFIG 5 numeric + BEST_KEY at contract defaults "
           "with exact bounds, canonical mulberry32, one storage key, "
           "section 1.10 copy exact with zero em dashes, probe 12 "
           "members at version 1, 7 standing head elements, 22 cards "
           "ONEWAY after CREASE with exact copy, hero twenty-two, "
           "capture 1280x800, cache 62 line 21, precache 35 after "
           "crease, sitemap 29 after crease")
    say("CHECK static: PASS self-contained/tokens/handlers/CONFIG/bounds/"
        "rng/storage/copy/probe/head/card/hero/capture/cache/precache/"
        "sitemap")
    return True


# --- leg: balance (mirror only, seeds 1..2000) --------------------------

def leg_balance(seeds):
    t0 = time.time()
    policies = ("expert", "random", "naive", "greedy")
    scores = {p: [] for p in policies}
    wins = {p: 0 for p in policies}
    depths_ok = budgets_ok = 0
    seeds = list(seeds)
    n = len(seeds)
    try:
        for s in seeds:
            deal = mirror_expert(s)
            if 5 <= deal["depth"] <= 11:
                depths_ok += 1
            if 7 <= deal["budget"] <= 13:
                budgets_ok += 1
            for pol in policies:
                r = play_policy(deal, s, pol)
                scores[pol].append(r["score"])
                wins[pol] += 1 if r["win"] else 0
    except Exception as exc:
        record("balance", "FAIL", "mirror raised: %s" % exc)
        say("CHECK balance: FAIL mirror raised: %s" % exc)
        return False

    def rate(pol):
        return wins[pol] / float(n)

    def mean(pol):
        return sum(scores[pol]) / float(n)

    def med(pol):
        return float(statistics.median(scores[pol]))

    full = (n == BALANCE_SEEDS)
    gates = [
        ("expert win equals 1.0000", abs(rate("expert") - 1.0) < 1e-9,
         "%.4f (%d/%d)" % (rate("expert"), wins["expert"], n)),
        ("every depth in [5,11] (%d/%d)" % (depths_ok, n), depths_ok == n,
         "%d/%d" % (depths_ok, n)),
        ("every budget in [7,13] (%d/%d)" % (budgets_ok, n),
         budgets_ok == n, "%d/%d" % (budgets_ok, n)),
        ("expert mean >= 300", mean("expert") >= 300,
         "%.1f" % mean("expert")),
        ("expert median >= 300", med("expert") >= 300,
         "%.1f" % med("expert")),
        ("expert min >= 260", min(scores["expert"]) >= 260,
         "%d" % min(scores["expert"])),
        ("random win = 0.0000", rate("random") == 0.0,
         "%.4f (%d/%d)" % (rate("random"), wins["random"], n)),
        ("random mean <= 90", mean("random") <= 90,
         "%.1f" % mean("random")),
        ("naive win <= 0.12", rate("naive") <= 0.12,
         "%.4f (%d/%d)" % (rate("naive"), wins["naive"], n)),
        ("naive mean <= 150", mean("naive") <= 150,
         "%.1f" % mean("naive")),
        ("greedy win <= 0.30", rate("greedy") <= 0.30,
         "%.4f (%d/%d)" % (rate("greedy"), wins["greedy"], n)),
        ("greedy mean <= 250", mean("greedy") <= 250,
         "%.1f" % mean("greedy")),
        ("expert > greedy > naive > random mean",
         mean("expert") > mean("greedy") > mean("naive") > mean("random"),
         "%.1f > %.1f > %.1f > %.1f" % (mean("expert"), mean("greedy"),
                                        mean("naive"), mean("random"))),
    ]
    bad = ["%s (got %s)" % (nm, got) for nm, ok, got in gates if not ok]
    scope = ("seeds 1..2000" if full else "seeds 1..%d (narrowed)" % n)
    parts = ["%s win %.4f mean %.1f median %.0f min %d max %d"
             % (pol, rate(pol), mean(pol), med(pol),
                min(scores[pol]), max(scores[pol])) for pol in policies]
    detail = ("%s: %s; depths %d/%d budgets %d/%d; gates %d/%d; wall %.1fs"
              % (scope, "; ".join(parts), depths_ok, n, budgets_ok, n,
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
  var p = window.__oneway;
  if (!p) return null;
  return { state: p.state(), badges: p.badges(), heads: p.heads(),
           counts: p.counts(), used: p.used(), flipsLeft: p.flipsLeft(),
           history: p.history(), best: p.best() };
})()"""

JS_STATE = """(function () {
  var p = window.__oneway;
  return p ? p.state() : null;
})()"""

JS_EXPERT = """(function (seed) {
  var p = window.__oneway;
  if (!p || !p.expert) return null;
  return p.expert(seed);
})"""

JS_CONFIG = """(function () {
  var p = window.__oneway;
  if (!p || !p.config) return null;
  try { return p.config(); } catch (e) { return null; }
})()"""

JS_BOUNDS = """(function () {
  var p = window.__oneway;
  if (!p || !p.bounds) return null;
  try { return p.bounds(); } catch (e) { return null; }
})()"""

JS_PROBE_MEMBERS = """(function () {
  var p = window.__oneway;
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

JS_FIND_STREET = """(function (label) {
  var els = document.querySelectorAll('button, [aria-label]');
  for (var i = 0; i < els.length; i++) {
    var lab = els[i].getAttribute('aria-label') || '';
    var t = ((els[i].innerText || els[i].textContent) || '').trim();
    if (lab === label || t === label) {
      var r = els[i].getBoundingClientRect();
      if (r.width > 0 && r.height > 0) {
        var cx = r.x + r.width / 2, cy = r.y + r.height / 2;
        if (cx < 0 || cy < 0 || cx > window.innerWidth ||
            cy > window.innerHeight) {
          els[i].scrollIntoView({ block: 'center' });
          r = els[i].getBoundingClientRect();
          cx = r.x + r.width / 2; cy = r.y + r.height / 2;
        }
        return { text: lab || t, x: cx, y: cy, w: r.width, h: r.height };
      }
    }
  }
  return null;
})"""

JS_CHROME = """(function () {
  var floor = 44;
  var out = { buttons: [], small: [], clipped: [], streets: [] };
  function note(text, r, isStreet) {
    var iw = window.innerWidth;
    if (Math.min(r.w, r.h) < floor) {
      out.small.push({ text: text, w: r.w, h: r.h });
    }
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
    var aria = b.getAttribute('aria-label') || '';
    var isStreet = /^Street /.test(aria) || /^Street /.test(t);
    out.buttons.push({ text: t, aria: aria, w: r.width, h: r.height });
    if (isStreet) out.streets.push({ text: aria || t, w: r.width,
                                     h: r.height });
    note(t || aria, { x: r.x, w: r.width, h: r.height }, isStreet);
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


def find_street(page, label):
    return page.evaluate(JS_FIND_STREET, label)


def street_label(edge):
    u, v = EDGES[edge]
    return "Street %d-%d" % (u + 1, v + 1)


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


def tap_street(page, cdp, touch, edge):
    label = street_label(edge)
    b = find_street(page, label)
    if not b:
        raise RuntimeError("street control %r not found" % label)
    tap_at(page, cdp, b["x"], b["y"], touch)
    time.sleep(0.22)
    return b


def _cdp_key(cdp, key, code, vk):
    cdp.send("Input.dispatchKeyEvent",
             {"type": "keyDown", "key": key, "code": code,
              "windowsVirtualKeyCode": vk})
    time.sleep(0.02)
    cdp.send("Input.dispatchKeyEvent",
             {"type": "keyUp", "key": key, "code": code,
              "windowsVirtualKeyCode": vk})
    time.sleep(0.02)


KEY_FOR = {
    "1": ("1", "Digit1", 49), "2": ("2", "Digit2", 50),
    "3": ("3", "Digit3", 51), "4": ("4", "Digit4", 52),
    "5": ("5", "Digit5", 53), "6": ("6", "Digit6", 54),
    "7": ("7", "Digit7", 55), "8": ("8", "Digit8", 56),
    "9": ("9", "Digit9", 57), "0": ("0", "Digit0", 48),
    "q": ("q", "KeyQ", 81), "w": ("w", "KeyW", 87),
    "e": ("e", "KeyE", 69), "u": ("u", "KeyU", 85),
    "Enter": ("Enter", "Enter", 13), " ": (" ", "Space", 32),
    "Backspace": ("Backspace", "Backspace", 8),
}


def key_press(page, cdp, name):
    """Real key input: CDP dispatch when available, else keyboard."""
    if cdp is not None and name in KEY_FOR:
        key, code, vk = KEY_FOR[name]
        _cdp_key(cdp, key, code, vk)
    else:
        page.keyboard.press("Space" if name == " " else name)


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
    page.goto(base_url + "/games/oneway.html?seed=%d" % seed,
              wait_until="load", timeout=20000)
    time.sleep(0.3)


def start_run(page, cdp, touch, base_url, seed):
    goto_seed(page, base_url, seed)
    if not wait_state(page, "TITLE", 10.0):
        raise RuntimeError("did not land on TITLE (state=%s)"
                           % page.evaluate(JS_STATE))
    press_label(page, cdp, touch, "^Start$")
    if not wait_state(page, "RUN", 10.0):
        raise RuntimeError("START never entered RUN")


def flip_by_key(page, cdp, edge):
    key_press(page, cdp, EDGE_KEYS[edge])
    time.sleep(0.22)


def drive_expert_keys(page, cdp, seed):
    exp = mirror_expert(seed)
    for mv in exp["expertMoves"]:
        flip_by_key(page, cdp, int(mv))
    return exp


def drive_expert_taps(page, cdp, touch, seed):
    exp = mirror_expert(seed)
    for mv in exp["expertMoves"]:
        tap_street(page, cdp, touch, int(mv))
    return exp


def body_text(page):
    return page.evaluate(JS_TEXT)


def chrome_check(page, label):
    out = page.evaluate(JS_CHROME)
    probs = []
    if out["small"]:
        probs.append("%s controls under 44px short axis: %s"
                     % (label, out["small"][:4]))
    if out["clipped"]:
        probs.append("%s controls clipped: %s"
                     % (label, out["clipped"][:4]))
    if probs:
        raise RuntimeError("; ".join(probs))
    return ("%d visible buttons (%d street controls >= 44px short "
            "axis), none clipped" % (len(out["buttons"]),
                                      len(out["streets"])))


def expect_text(page, needle, label):
    txt = body_text(page)
    if needle not in txt:
        raise RuntimeError("%s missing %r in page text" % (label, needle))
    return txt


def _norm_ints(raw):
    return [int(x) for x in (raw or [])]


def _norm_page_expert(vec, seed):
    if not isinstance(vec, dict):
        return None, "expert() did not return an object"
    for key in ("seed", "badges", "start", "target", "scrambleEdges",
                "K", "attempts", "expertMoves", "depth", "budget",
                "score", "solved"):
        if key not in vec:
            return None, "expert vector missing %r (keys=%s)" \
                % (key, sorted(vec.keys()))
    try:
        norm = {
            "seed": int(vec["seed"]),
            "badges": _norm_ints(vec["badges"]),
            "start": _norm_ints(vec["start"]),
            "target": _norm_ints(vec["target"]),
            "scrambleEdges": _norm_ints(vec["scrambleEdges"]),
            "K": int(vec["K"]),
            "attempts": int(vec["attempts"]),
            "expertMoves": _norm_ints(vec["expertMoves"]),
            "depth": int(vec["depth"]),
            "budget": int(vec["budget"]),
            "score": int(vec["score"]),
            "solved": bool(vec["solved"]),
        }
    except Exception as exc:
        return None, "expert vector not shaped: %s" % exc
    if norm["seed"] != seed:
        return None, "seed %r != %d" % (norm["seed"], seed)
    return norm, ""


def _vec_diff(norm, want, label):
    probs = []
    for key in ("badges", "start", "target", "scrambleEdges", "K",
                "attempts", "expertMoves", "depth", "budget", "score",
                "solved"):
        if norm[key] != want[key]:
            probs.append("%s.%s page %r != %s %r"
                         % (label, key, norm[key], label, want[key]))
    return probs


# --- leg: mirror (page probe vs mirror) ----------------------------------

def leg_mirror(browser, base_url, deadline):
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        probs = []
        mem = page.evaluate(JS_PROBE_MEMBERS)
        if mem is None:
            raise RuntimeError("window.__oneway absent")
        if set(mem) != set(PROBE_MEMBERS):
            probs.append("probe members %s != contract 12" % sorted(mem))
        if mem.get("version") != 1:
            probs.append("probe version %r != 1" % mem.get("version"))
        cfg = page.evaluate(JS_CONFIG)
        if not isinstance(cfg, dict):
            raise RuntimeError("probe config() missing or misshapen")
        if set(cfg) != set(CONFIG_KEYS):
            probs.append("config keys %s != 6 contract keys" % sorted(cfg))
        for name, want in CONFIG_DEFAULTS.items():
            if cfg.get(name) != want:
                probs.append("config %s %r != %r"
                             % (name, cfg.get(name), want))
        if cfg.get(BEST_KEY) != BEST_KEY and cfg.get("BEST_KEY") != BEST_KEY:
            probs.append("config BEST_KEY %r != %r"
                         % (cfg.get("BEST_KEY"), BEST_KEY))
        b = page.evaluate(JS_BOUNDS)
        if not isinstance(b, dict) or "min" not in b or "max" not in b:
            raise RuntimeError("probe bounds() missing or misshapen "
                               "(want {min, max} per contract)")
        mn, mx = b["min"], b["max"]
        if set(mn) != set(CONFIG_DEFAULTS) or set(mx) != set(CONFIG_DEFAULTS):
            probs.append("min/max key sets != the 5 numeric keys")
        for name, want in CONFIG_DEFAULTS.items():
            lo = mn.get(name)
            hi = mx.get(name)
            if lo is None or hi is None or not (lo <= want <= hi):
                probs.append("bounds %s [%r, %r] excludes default %r"
                             % (name, lo, hi, want))
            elo, ehi = CONFIG_RANGES[name]
            if lo != elo or hi != ehi:
                probs.append("bounds %s [%r, %r] != contract [%r, %r]"
                             % (name, lo, hi, elo, ehi))
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("12 probe members at version 1, config 6 keys at "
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

    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        details, bad = [], []
        for seed in sorted(PINNED_VECTORS):
            want = PINNED_VECTORS[seed]
            vec = page.evaluate(JS_EXPERT, seed)
            norm, note = _norm_page_expert(vec, seed)
            if norm is None:
                bad.append("seed %d: %s" % (seed, note))
                continue
            probs = _vec_diff(norm, mirror_expert(seed),
                              "seed %d" % seed)
            for key in ("badges", "start", "scrambleEdges", "K",
                        "expertMoves", "depth", "budget", "score"):
                if norm[key] != want[key]:
                    probs.append("pin seed %d %s page %r != contract %r"
                                 % (seed, key, norm[key], want[key]))
            if probs:
                bad.extend(probs)
                continue
            details.append("seed %d depth %d budget %d score %d"
                           % (seed, want["depth"], want["budget"],
                              want["score"]))
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = ("pins exact through page probe (" + "; ".join(details)
                  + "; worked count sequences in mirror-pure)")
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
            probs = _vec_diff(norm, mirror_expert(seed), "seed %d" % seed)
            if probs:
                bad.extend(probs[:4])
                if len(bad) >= 3:
                    break
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = ("page expert(seed) equals mirror bit-exact for seeds "
                  "1..200 (badges, start, target, scrambleEdges, K, "
                  "attempts, expertMoves, depth, budget, score, solved)")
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
    txt = expect_text(page, "Counts matched.", "WIN heading")
    for needle in ("Badges 1 to 9: 1 1 3 1 2 2 0 1 2.",
                   "Your counts: 1 1 3 1 2 2 0 1 2.",
                   "Flips used: 7 of 9."):
        if needle not in txt:
            raise RuntimeError("END %r absent" % needle)
    st = snap(page)
    if st["used"] != 7:
        raise RuntimeError("END used %r != 7" % (st["used"],))
    if _norm_ints(st["counts"]) != [1, 1, 3, 1, 2, 2, 0, 1, 2]:
        raise RuntimeError("END counts %r != badges" % (st["counts"],))
    return txt


def leg_play_1280_win(browser, base_url, deadline):
    def body():
        notes = []
        # A: seed 7 win by real keys at desktop.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 7)
            st0 = snap(page)
            if _norm_ints(st0["badges"]) != [1, 1, 3, 1, 2, 2, 0, 1, 2]:
                raise RuntimeError("seed 7 badges %r != contract"
                                   % (st0["badges"],))
            if st0["flipsLeft"] != 9:
                raise RuntimeError("seed 7 flipsLeft %r != 9"
                                   % (st0["flipsLeft"],))
            drive_expert_keys(page, cdp, 7)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("key flips never reached END")
            _seed7_win_asserts(page)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("seed 7 by keys 2,3,6,7,8,9,E wins at "
                         "1280x800 (Counts matched., 7 of 9., score "
                         "line present), 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")
        # B: seed 7 win by real pointer taps on street controls.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 7)
            drive_expert_taps(page, None, False, 7)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("tap flips never reached END")
            _seed7_win_asserts(page)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("seed 7 by real street taps wins at 1280x800, "
                         "0 page errors")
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
            ok_t, note = check_touch_context(page)
            if not ok_t:
                raise RuntimeError("touch context missing: " + note)
            cdp = bctx.new_cdp_session(page)
            goto_seed(page, base_url, 7)
            if page.evaluate(JS_STATE) != "TITLE":
                raise RuntimeError("did not land on TITLE at 375x667")
            expect_text(page,
                        "Reverse one street at a time. Match every "
                        "count.", "TITLE tagline")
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
            chrome = chrome_check(page, "RUN READY")
            txt = expect_text(page, "Badges 1 to 9: 1 1 3 1 2 2 0 1 2.",
                              "RUN badge line")
            # HUD matched count is computed from the dealt start
            # counts [3,1,1,2,2,2,0,2,0] vs badges: 4 matched
            # (junctions 2, 5, 6, 7). Design scenario text saying
            # "1 of 9" contradicts the 1.9 worked start counts; the
            # formula wins. Flagged as a contract erratum.
            _st = snap(page)
            _m = match_count(_norm_ints(_st["counts"]),
                             _norm_ints(_st["badges"]))
            if ("Flips left: 9. Matched: %d of 9." % _m) not in txt:
                raise RuntimeError("RUN HUD `Flips left: 9. Matched: "
                                   "%d of 9.` absent" % _m)
            # first flip by real tap names both endpoints
            tap_street(page, cdp, True, 1)
            txt = body_text(page)
            if "Street 1-4 reversed. Junction 1 now 2, junction 4 " \
               "now 3." not in txt:
                raise RuntimeError("first-flip status absent: %r"
                                   % txt[:300])
            # finish the win by real keys for the remaining moves
            for edge in (2, 5, 6, 7, 8, 12):
                flip_by_key(page, cdp, edge)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("flips never reached END at 375")
            _seed7_win_asserts(page)
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            chrome_end = chrome_check(page, "END")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 7 win at 375x667 (tap Start, tap street 1-4 "
                    "with exact status, keys finish; Counts matched., "
                    "7 of 9.), 0px overflow at TITLE/RUN/END, chrome "
                    ">= 44px (%s; %s), 0 page errors" % (chrome,
                                                         chrome_end))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-375-win", body)


def _budget_out_final(seed, edge, flips):
    deal = mirror_expert(seed)
    heads = list(deal["start"])
    for _ in range(flips):
        heads = flip_heads(heads, edge)
    counts = out_counts(heads)
    return deal, heads, counts, match_count(counts, deal["badges"])


def leg_play_320_lose(browser, base_url, deadline):
    def body():
        seed = 7
        deal, _heads, counts, matches = _budget_out_final(seed, 0,
                                                          deal_budget(seed))
        bctx = fresh_ctx(browser, VIEWPORT_B, True)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, True, base_url, seed)
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("RUN overflow %dpx" % px)
            for _i in range(deal["budget"]):
                tap_street(page, cdp, True, 0)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("budget-out never reached END")
            txt = expect_text(page, "Out of flips.", "LOSE heading")
            want_counts = "Your counts: %s." % " ".join(
                str(c) for c in counts)
            if want_counts not in txt:
                raise RuntimeError("END %r absent" % want_counts)
            want_match = "Matched junctions: %d of 9." % matches
            if want_match not in txt:
                raise RuntimeError("END %r absent" % want_match)
            if "Badges 1 to 9: 1 1 3 1 2 2 0 1 2." not in txt:
                raise RuntimeError("END badge line absent")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            chrome = chrome_check(page, "END lose")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 7 budget-out lose by real taps at 320x568 "
                    "(%d flips of street 1-2, Out of flips., %s, %s), "
                    "0px overflow, chrome >= 44px (%s), 0 page errors"
                    % (deal["budget"], want_counts, want_match, chrome))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-320-lose", body)


def deal_budget(seed):
    return mirror_expert(seed)["budget"]


def leg_lose_budget(browser, base_url, deadline):
    def body():
        seed = 42
        deal, _heads, counts, matches = _budget_out_final(
            seed, 0, deal_budget(seed))
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, seed)
            for _i in range(deal["budget"]):
                flip_by_key(page, cdp, 0)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("budget-out never reached END")
            txt = expect_text(page, "Out of flips.", "LOSE heading")
            want_counts = "Your counts: %s." % " ".join(
                str(c) for c in counts)
            if want_counts not in txt:
                raise RuntimeError("END %r absent" % want_counts)
            want_match = "Matched junctions: %d of 9." % matches
            if want_match not in txt:
                raise RuntimeError("END %r absent" % want_match)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 42 budget-out lose by keys at 1280x800 "
                    "(%d flips of edge 0, Out of flips., %s, %s), "
                    "0 page errors" % (deal["budget"], want_counts,
                                       want_match))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("lose-budget", body)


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
            flip_by_key(page, cdp, 1)
            mid = snap(page)
            if mid["used"] != 1:
                raise RuntimeError("control flip did not commit")
            press_label(page, None, False, "^Undo$")
            time.sleep(0.3)
            after = snap(page)
            if after["flipsLeft"] != pre["flipsLeft"] \
                    or after["used"] != pre["used"] \
                    or after["history"] != pre["history"] \
                    or _norm_ints(after["heads"]) != \
                    _norm_ints(pre["heads"]) \
                    or _norm_ints(after["counts"]) != \
                    _norm_ints(pre["counts"]):
                raise RuntimeError("undo did not restore exactly")
            if "Flip taken back." not in body_text(page):
                raise RuntimeError("`Flip taken back.` absent")
            press_label(page, None, False, "^Undo$")
            time.sleep(0.3)
            final = snap(page)
            if final["used"] != 0 or final["history"] != pre["history"]:
                raise RuntimeError("second undo changed state")
            if "Nothing to take back." not in body_text(page):
                raise RuntimeError("`Nothing to take back.` absent "
                                   "after second UNDO")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("flip -> UNDO restores heads/counts/flipsLeft/"
                    "history exactly with `Flip taken back.`; second "
                    "UNDO reads `Nothing to take back.`, 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("undo-leg", body)


def leg_reload_title(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 7)
            flip_by_key(page, cdp, 1)
            if snap(page)["used"] != 1:
                raise RuntimeError("pre-reload flip did not commit")
            page.reload(wait_until="load", timeout=20000)
            time.sleep(0.3)
            if not wait_state(page, "TITLE", 10.0):
                raise RuntimeError("reload did not return to TITLE "
                                   "(state=%s)" % page.evaluate(JS_STATE))
            expect_text(page,
                        "Reverse one street at a time. Match every "
                        "count.", "TITLE tagline after reload")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("mid-run reload returns to TITLE with exact "
                    "tagline, partial progress lost by design, "
                    "0 page errors")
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
            press_label(page, None, False, "^Start$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("START never entered RUN (blocked)")
            drive_expert_keys(page, cdp, 7)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("blocked-storage win never "
                                   "reached END")
            txt = body_text(page)
            if "Counts matched." not in txt:
                raise RuntimeError("blocked END win heading absent")
            if "No best score yet." in txt:
                notes.append("blocked storage: END shows `No best "
                             "score yet.` (silent denial)")
            elif re.search(r"Best score: \d+\.", txt):
                notes.append("blocked storage: in-memory best shown "
                             "at END (no persisted record)")
            else:
                raise RuntimeError("blocked END best line absent")
            real_errs = [e for e in errs if "blocked" not in e.lower()]
            if real_errs:
                raise RuntimeError("page errors under blocked "
                                   "storage: %s" % real_errs[:3])
            if cons:
                raise RuntimeError("console errors under blocked "
                                   "storage: %s" % cons[:3])
            notes.append("full win completes with denial silent, "
                         "0 page/console errors")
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
                drive_expert_keys(page, cdp, 7)
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                if "Counts matched." not in body_text(page):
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
        # A: full win by keys only (Space start, street keys, U undo).
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            goto_seed(page, base_url, 7)
            # street key on TITLE is a silent no-op (E2)
            key_press(page, cdp, "2")
            time.sleep(0.2)
            if page.evaluate(JS_STATE) != "TITLE":
                raise RuntimeError("street key on TITLE left TITLE")
            page.keyboard.press("Space")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("Space on TITLE never entered RUN")
            flip_by_key(page, cdp, 1)
            if snap(page)["used"] != 1:
                raise RuntimeError("key flip did not commit")
            key_press(page, cdp, "u")
            time.sleep(0.3)
            after = snap(page)
            if after["used"] != 0 or after["flipsLeft"] != 9:
                raise RuntimeError("key UNDO did not restore exactly")
            if "Flip taken back." not in body_text(page):
                raise RuntimeError("`Flip taken back.` absent (keys)")
            drive_expert_keys(page, cdp, 7)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("key win never reached END")
            _seed7_win_asserts(page)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("keys alone win seed 7 (Space start, street "
                         "keys 2,3,6,7,8,9,E, U undo by key; TITLE "
                         "street key is a no-op)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        return "; ".join(notes)
    return _run_leg("keyboard-parity", body)


def leg_again_redeals(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 7)
            first = snap(page)
            drive_expert_keys(page, cdp, 7)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("win never reached END")
            press_label(page, None, False, "^Again$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("AGAIN never re-entered RUN")
            st2 = snap(page)
            if _norm_ints(st2["heads"]) != _norm_ints(first["heads"]) \
                    or _norm_ints(st2["badges"]) != \
                    _norm_ints(first["badges"]):
                raise RuntimeError("re-deal differs from first deal")
            if st2["flipsLeft"] != first["flipsLeft"] \
                    or st2["used"] != 0 or st2["history"]:
                raise RuntimeError("re-deal counters wrong: %r" % st2)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("END -> AGAIN re-deals seed 7 identically "
                    "(heads, badges, budget %d, used 0, empty "
                    "history), 0 page errors" % first["flipsLeft"])
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("again-redeals", body)


def leg_ergonomics_overflow(browser, base_url, deadline):
    def body():
        notes = []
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
                goto_seed(page, base_url, 7)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("TITLE overflow %dpx at %s"
                                       % (px, label))
                chrome_check(page, "TITLE " + label)
                start_run(page, cdp, True, base_url, 7)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("RUN overflow %dpx at %s"
                                       % (px, label))
                ch = chrome_check(page, "RUN " + label)
                tap_street(page, cdp, True, 1)
                px2, _d2 = overflow_px(page)
                if px2 != 0:
                    raise RuntimeError("RUN after-flip overflow %dpx "
                                       "at %s" % (px2, label))
                chrome_check(page, "RUN after-flip " + label)
                for edge in (2, 5, 6, 7, 8, 12):
                    tap_street(page, cdp, True, edge)
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("END win overflow %dpx at %s"
                                       % (px, label))
                if "Counts matched." not in body_text(page):
                    raise RuntimeError("win heading absent at " + label)
                chrome_check(page, "END win " + label)
                if errs:
                    raise RuntimeError("page errors: %s" % errs[:3])
                notes.append("%s: TITLE/RUN/RUN after-flip/END win "
                             "all 0px overflow, every control >= 44px "
                             "short axis unclipped (%s; %s), 0 page "
                             "errors" % (label, note, ch))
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
    "lose-budget": leg_lose_budget,
    "undo-leg": leg_undo,
    "reload-title": leg_reload_title,
    "blocked-storage": leg_blocked_storage,
    "network": leg_network,
    "keyboard-parity": leg_keyboard_parity,
    "again-redeals": leg_again_redeals,
    "ergonomics-overflow": leg_ergonomics_overflow,
}


# --- leg: roster (grep gate over dev/*.py) ------------------------------
# Classified exceptions (named in writing): historical red-anchor
# bases (incl. the 98f9002 oneway anchor findings below and older
# anchors in sibling harnesses) and release-wave items (the live
# v0.78.0 What's New cache prose in live-channel-proof.py, which
# rides the release commit). Gate implementations name the retired
# values to hunt them; lines are classified by their RED FINDING
# marker or gate-code context, never counted as live pins.

RETIRED_CACHE_TOKEN = "59"


def _live_oldcache_lines(text, fname=""):
    out = []
    expect_re = re.compile(r"(==|!=|>=|<=|(?<![\w.])=(?!=)|want|expect|"
                           r"CACHE_VERSION)", re.I)
    if fname == "oneway-proof.py":
        return out  # own gate code names the retired value to hunt it
    for lineno, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if "cache" not in low:
            continue
        if not re.search(r"\b" + RETIRED_CACHE_TOKEN + r"\b", line):
            continue
        if not expect_re.search(line):
            continue
        if "RED FINDING" in line or "red-anchor" in low \
                or "red anchor" in low or "98f9002" in line:
            continue
        if fname == "live-channel-proof.py" and (
                "v0.78.0 note" in line or "Cache version" in line
                or "[Cc]ache version" in line):
            continue  # release-wave What's New prose, stays v0.78.0
        out.append(lineno)
    return out


def _live_oldgame_lines(text, fname):
    out = []
    if fname == "oneway-proof.py":
        return out  # own gate code names the retired count to hunt it
    for lineno, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if "RED FINDING" in line or "98f9002" in line:
            continue
        if re.search(r"(GAMES_EXPECTED|EXPECTED_GAMES|"
                     r"EXPECTED_GAME_CARDS|GAME_PAGE_COUNT)"
                     r"\s*=\s*(19|25|26)\b", line):
            out.append(lineno)
            continue
        if re.search(r"!=\s*19\b", line) and ("card" in low
                                              or "game" in low):
            out.append(lineno)
            continue
        if re.search(r"\b19 games\b", low) and "red" not in low:
            out.append(lineno)
            continue
    return out


def leg_roster(devdir):
    fails = []
    scanned = 0
    cache_hits = []
    game_hits = []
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
    if cache_hits:
        fails.append("live cache-59 pins remain: %s"
                     % ", ".join(cache_hits[:12]))
    if game_hits:
        fails.append("live 19-game pins remain: %s"
                     % ", ".join(game_hits[:12]))
    if fails:
        record("roster", "FAIL", "; ".join(fails))
        say("CHECK roster: FAIL %s" % "; ".join(fails))
        return False
    record("roster", "PASS",
           "0 live cache-59 pins and 0 live 19-game pins across %d "
           "dev/*.py files (classified exceptions: historical "
           "red-anchor bases incl. 98f9002 findings, release-wave "
           "v0.78.0 What's New cache prose in live-channel-proof.py)"
           % scanned)
    say("CHECK roster: PASS 0 live cache-59 / 0 live 19-game pins "
        "across %d files" % scanned)
    return True


# --- red anchor (contract section 3.1: exactly 6 findings) --------------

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
    game_file = "website/games/oneway.html"
    if not exists(game_file):
        findings.append(
            "RED FINDING 1/6: missing game file at base %s "
            "(%s)" % (base, game_file))
    game_text = show(game_file)
    if "window.__oneway" not in game_text:
        findings.append(
            "RED FINDING 2/6: missing probe at base %s "
            "(window.__oneway absent with no game file)" % base)
    sw = show("website/sw.js")
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw or "")
    bv = int(m.group(1)) if m else None
    if bv != 60:
        findings.append(
            "RED FINDING 3/6: CACHE_VERSION still %s at base %s (want "
            "60)" % (bv, base))
    pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw or "", re.S)
    entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
    if not (len(entries) == 33 and "./games/oneway.html" in entries):
        findings.append(
            "RED FINDING 4/6: precache still %d with no "
            "'./games/oneway.html' entry at base %s (want 33 with "
            "oneway after crease)" % (len(entries), base))
    hub = show("website/index.html")
    crease_i = hub.find('<div class="game-name">CREASE</div>')
    oneway_i = hub.find('<div class="game-name">ONEWAY</div>')
    if oneway_i < 0 or crease_i < 0 or not crease_i < oneway_i:
        findings.append(
            "RED FINDING 5/6: missing hub card for ONEWAY after "
            "CREASE at base %s (no ONEWAY card in #games after "
            "CREASE)" % base)
    if not exists("website/assets/game-oneway.png"):
        findings.append(
            "RED FINDING 6/6: missing capture at base %s "
            "(website/assets/game-oneway.png)" % base)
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
    ap = argparse.ArgumentParser(description="ONEWAY proof harness "
                                 "(Story 269)")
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
                             "roster") + BROWSER_LEGS,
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

    say("Story 269 ONEWAY proof harness [python: %s]" % sys.executable)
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
        if len(findings) == 6:
            say("RED ANCHOR CONFIRMED: 6 named findings base=%s"
                % args.red_anchor)
            say("RESULT: RED (exit 2)")
            return EXIT_RED
        say("FAIL: red anchor broken (findings=%d want 6): %s"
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
    want_mirror = args.leg in (None, "mirror", "browser") or \
        args.leg in BROWSER_LEGS
    want_pure = args.leg in (None, "mirror", "balance")
    if args.leg == "browser":
        selected = list(BROWSER_LEGS)
        want_mirror = True
        want_static = False
        want_balance = False
        want_roster = False
    elif args.leg in BROWSER_LEGS:
        selected = [args.leg]
        want_mirror = True
        want_static = False
        want_balance = False
        want_roster = False
    elif args.leg is None:
        selected = list(BROWSER_LEGS)
        want_static = want_balance = want_roster = want_mirror = True
        want_pure = True
    else:
        selected = []

    if want_static:
        leg_static(webdir)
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
    if not wait_http(base_url + "/games/oneway.html"):
        say("FAIL: local server did not answer on /games/oneway.html")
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
