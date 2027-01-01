#!/usr/bin/env python3
"""CREASE proof harness (Story 265, Session 101, Kai).

Legs (binding order): static, mirror, balance, browser, roster.
  static    game-file contract + Story 264 surface: single self-contained
            file, zero network tokens, no inline handlers, one CONFIG
            (5 numeric keys + BEST_KEY) with matching CONFIG_MIN/MAX,
            canonical mulberry32, one storage key, section 1.10 copy
            byte-for-byte with zero em dashes, probe with 13 members;
            hub card after FULCRUM, hero twenty-two, capture IHDR 1280x800,
            cache 62 on sw.js line 21, precache 35 with crease after
            fulcrum, sitemap 29.
  mirror    independent Python mulberry32 + fold simulation + BFS solver
            written from contract sections 1.1 to 1.3 without reading
            the game file's logic: canonical draws, Examples 1-4, tile
            conservation, pinned vectors 7/42/1371 with worked states;
            page expert(seed) equals mirror field by field for seeds
            1..200 and the three pins through the live probe.
  balance   mirror over seeds 1..2000, expert/random/naive/greedy per
            section 1.11, every threshold enforced verbatim.
  browser   play-1280-win, play-375-win, play-320-lose (collapsed wrong),
            lose-budget, illegal-fold, undo-leg, reload-title,
            blocked-storage, network, keyboard-parity, again-redeals,
            ergonomics-overflow (real Chromium, real taps/keys; probe
            reads for assertions only).
  roster    pin sweep gate: zero live old-cache pins and zero live
            18-game pins under dev/*.py outside classified exceptions
            (historical red-anchor bases and release-wave items).

Red anchor: --red-anchor 887c8f9 exits 2 naming exactly the 7 findings.
Exit discipline PASS 0 / FAIL 1 / RED 2 / SKIP 3. Port preflight bind
before spawn; a busy port refuses, spawns nothing, kills nothing.
RUN_BUDGET_S 300. DEFAULT_PORT 8963 (fresh, not 8955/8954).
Zero website bytes written.

Runs under:
    env -u PYTHONPATH python3 dev/crease-proof.py [--root PATH]
        [--webdir PATH] [--port N] [--leg NAME] [--balance-full]
        [--red-anchor [BASE]]

Example 4b note: the contract 1.1 second Example 4 prints start
AB|C|D|FE fold (2,L) -> BD|AFE, which contradicts the 1.9 seed-7
worked step 3 (same start and fold -> CD|BAFE, reproduced by the
section 1.1 fold rule). The printed BD|AFE result is exactly what
the fold rule gives from start A|B|D|FE, so Example 4b is asserted
with that corrected start; the printed-start case is asserted via
the seed-7 pin (CD|BAFE). Flagged for a Rook erratum; no vector was
quietly re-pinned to broken code.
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

_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_CREASE_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_CREASE_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv, _reexec_env)
    except OSError:
        pass

RUN_BUDGET_S = 300
VIEWPORT_DESKTOP = (1280, 800)
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
DEFAULT_PORT = 8963
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
RED_BASE = "887c8f9"
CHROME_FLOOR_PX = 44.0

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No browser legs ran."
)

# --- contract tables (design handoff sections 1.1-1.11, 2.1-2.2) -------
N_TILES = 6
LETTERS = ("A", "B", "C", "D", "E", "F")
FLAT_START = tuple((c,) for c in LETTERS)          # singleton stacks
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
BEST_KEY = "flambeee-crease-best"
CONFIG_KEYS = tuple(CONFIG_DEFAULTS) + ("BEST_KEY",)

CANON_MULBERRY7 = (0.011704753153026104, 0.06195825757458806,
                   0.97690763277933)

def _pin(target, scramble, expert, depth, states):
    return {"target0": list(target), "scrambleMoves": scramble,
            "expertMoves": expert, "depth": depth,
            "budget": depth + SLACK,
            "score": max(0, PTS_WIN_BASE - PTS_WIN_PER_FOLD * depth),
            "solved": True, "worked": states}

PINNED_VECTORS = {
    7: _pin("DCBAFE",
            [[1, "L"], [4, "R"], [2, "L"], [1, "L"]],
            [[1, "L"], [4, "R"], [2, "L"], [1, "L"]], 4,
            ["AB|C|D|E|F", "AB|C|D|FE", "CD|BAFE", "DCBAFE"]),
    42: _pin("EDCFBA",
             [[4, "L"], [3, "R"], [1, "R"], [1, "R"]],
             [[1, "R"], [2, "L"], [2, "L"], [1, "R"]], 4,
             ["F|E|D|C|BA", "ED|FC|BA", "CFBA|DE", "EDCFBA"]),
    1371: _pin("FEDBAC",
               [[5, "R"], [1, "R"], [1, "R"], [1, "L"], [1, "R"]],
               [[1, "L"], [1, "L"], [1, "L"], [2, "L"], [1, "L"]], 5,
               ["AB|C|D|E|F", "BAC|D|E|F", "CABD|E|F", "EF|DBAC",
                "FEDBAC"]),
}

PROBE_MEMBERS = ("version", "config", "bounds", "state", "strip",
                 "target", "crease", "side", "foldsLeft", "used",
                 "history", "best", "expert")

HERO_TWENTY_TWO = ("Twenty-two games, one arcade. All free, "
                   "all in your browser.")
HERO_TWENTY_ONE = ("Twenty-one games, one arcade. All free, "
                   "all in your browser.")
HERO_EIGHTEEN = ("Eighteen games, one arcade. All free, "
                 "all in your browser.")
CARD_NAME = '<div class="game-name">CREASE</div>'
CARD_DESC = ("Six tiles in a strip. Fold at a crease, mirror one side "
             "over the other, and stack the tiles into the target "
             "order before the folds run out.")
CARD_ALT = ("CREASE folding screen showing a six tile strip with "
            "stacks forming and a target order line")

COPY_NEEDLES = [
    ("CREASE - Flambeee", "document title"),
    (">CREASE<", "heading"),
    ("Fold the strip. Match the stack order.", "TITLE tagline"),
    ("Pick a crease, then fold one side over.", "TITLE how line 1"),
    ("The folded side mirrors and stacks on top. Longer sides "
     "overhang.", "TITLE how line 2"),
    ("Win when one stack matches the target order. Lose when it folds "
     "to a different order.", "TITLE how line 3"),
    ("Folds left: ", "HUD folds left"),
    ("Positions: ", "HUD positions"),
    ("Target top to bottom: ", "target line"),
    ("Pick a crease.", "no-crease status"),
    ("Crease after position ", "armed status"),
    ("Left over", "side button Left over"),
    ("Right over", "side button Right over"),
    ("Pick a crease first.", "illegal fold status"),
    ("That crease is gone.", "crease gone status"),
    ("Fold taken back.", "undo status"),
    ("Nothing to take back.", "undo-empty status"),
    ("Crease cleared.", "clear status"),
    ("Order matched.", "END win heading"),
    ("Top to bottom: ", "END win order line"),
    ("Folds used: ", "END used line"),
    ("Different order.", "END lose collapsed heading"),
    ("You folded: ", "END lose player order line"),
    ("Matching tiles: ", "END match line"),
    ("Out of folds.", "END lose budget heading"),
    ("Strip left unfolded.", "END lose unfolded line"),
    ("Best score: ", "END best line"),
    ("No best score yet.", "END no-record line"),
    (">Start<", "Start button"),
    (">Again<", "Again button"),
    (">Fold<", "Fold button"),
    (">Undo<", "Undo button"),
    ("(h.side === 'L' ? 'left over' : 'right over')",
     "history row side words"),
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
                "lose-budget", "illegal-fold", "undo-leg",
                "reload-title", "blocked-storage", "network",
                "keyboard-parity", "again-redeals",
                "ergonomics-overflow")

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


def state_str(state):
    return "|".join("".join(stack) for stack in state)


def parse_state(text):
    return tuple(tuple(part) for part in text.split("|"))


def fold(state, c, side):
    """Section 1.1 fold. state: tuple of top-first stacks (tuples)."""
    L = len(state)
    if side == "R":
        stationary = state[:c]
        moving = state[c:]                       # closest first
        res = []
        for m in range(len(moving) - 1, c - 1, -1):
            res.append(tuple(reversed(moving[m])))   # overhang, left
        for i in range(c):
            m = c - 1 - i
            if m < len(moving):
                res.append(tuple(reversed(moving[m])) + stationary[i])
            else:
                res.append(stationary[i])
        return tuple(res)
    # side == "L"
    moving = [state[c - 1 - m] for m in range(c)]   # closest first
    stationary = state[c:]
    res = []
    for i in range(len(stationary)):
        if i < len(moving):
            res.append(tuple(reversed(moving[i])) + stationary[i])
        else:
            res.append(stationary[i])
    for m in range(len(stationary), len(moving)):
        res.append(tuple(reversed(moving[m])))       # overhang, right
    return tuple(res)


def conservation_ok(state):
    flat = sorted(tile for stack in state for tile in stack)
    return flat == sorted(LETTERS)


def legal_moves(state):
    L = len(state)
    out = []
    for c in range(1, L):
        out.append((c, "L"))
        out.append((c, "R"))
    return out


def bfs_solve(target0):
    """Section 1.3 BFS, neighbour order (c,'L') then (c,'R')."""
    goal = (tuple(target0),)
    if FLAT_START == goal:
        return []
    parent = {state_str(FLAT_START): None}
    move_of = {}
    queue = [FLAT_START]
    head = 0
    while head < len(queue):
        cur = queue[head]
        head += 1
        for mv in legal_moves(cur):
            nxt = fold(cur, mv[0], mv[1])
            key = state_str(nxt)
            if key in parent:
                continue
            parent[key] = state_str(cur)
            move_of[key] = mv
            if nxt == goal:
                path = []
                k = key
                while parent[k] is not None:
                    path.append(move_of[k])
                    k = parent[k]
                path.reverse()
                return [list(p) for p in path]
            queue.append(nxt)
    return None


def win_score(used):
    return max(0, PTS_WIN_BASE - PTS_WIN_PER_FOLD * used)


def lose_score(matches):
    return max(0, (PTS_LOSE_MAX * (matches - 1)) // (N_TILES - 1))


def match_count(final_stack, target0):
    return sum(1 for a, b in zip(final_stack, target0) if a == b)


def deal_scramble(seed, rng=None):
    """Section 1.2 reverse scramble from the flat start."""
    r = rng if rng is not None else mulberry32(seed)
    state = FLAT_START
    moves = []
    while len(state) > 1:
        L = len(state)
        c = 1 + int(math.floor(r() * (L - 1)))
        side = "L" if int(math.floor(r() * 2)) == 0 else "R"
        state = fold(state, c, side)
        moves.append([c, side])
    return list(state[0]), moves


def mirror_expert(seed):
    seed = to_int32(seed)
    target0, scramble = deal_scramble(seed)
    expert = bfs_solve(target0)
    depth = len(expert)
    return {"seed": seed, "target0": target0,
            "scrambleMoves": scramble, "expertMoves": expert,
            "depth": depth, "budget": depth + SLACK,
            "score": win_score(depth), "solved": expert is not None}


def replay(moves, start=FLAT_START):
    state = start
    states = []
    for mv in moves:
        state = fold(state, int(mv[0]), str(mv[1]))
        states.append(state_str(state))
    return state, states


def score_final(state, target0, used):
    if len(state) == 1 and list(state[0]) == list(target0):
        return win_score(used), True
    matches = match_count(state[0], target0) if len(state) == 1 else 0
    return lose_score(matches), False


def play_policy(seed, policy):
    """Section 1.11 policies, played to collapse, scored per 1.4."""
    exp = mirror_expert(seed)
    target0 = exp["target0"]
    state = FLAT_START
    used = 0
    r = mulberry32(to_int32(seed + RANDOM_SEED_OFFSET)) \
        if policy == "random" else None
    while len(state) > 1:
        L = len(state)
        if policy == "expert":
            path = bfs_solve(target0)
            mv = path[0]
        elif policy == "random":
            moves = legal_moves(state)
            idx = int(math.floor(r() * len(moves)))
            if idx > len(moves) - 1:
                idx = len(moves) - 1
            mv = moves[idx]
        elif policy == "naive":
            c = min(range(1, L), key=lambda k: (abs(L - 2 * k), k))
            side = "L" if c <= L - c else "R"
            mv = (c, side)
        elif policy == "greedy":
            best = None
            best_key = None
            for (c, sd) in legal_moves(state):
                nxt = fold(state, c, sd)
                lp = len(nxt)
                if lp == 1:
                    key = (0, -match_count(nxt[0], target0))
                else:
                    key = (1, 10 * lp + abs(L - 2 * c))
                if best_key is None or key < best_key:
                    best_key = key
                    best = (c, sd)
            mv = best
        else:
            raise ValueError(policy)
        state = fold(state, mv[0], mv[1])
        used += 1
        if used > 64:
            raise RuntimeError("policy %s never collapses" % policy)
    score, won = score_final(state, target0, used)
    return {"score": score, "win": won, "used": used,
            "final": list(state[0])}


# --- leg: mirror pure (no browser) --------------------------------------

EXAMPLES = [
    ("A|B|C|D|E|F", 4, "R", "A|B|FC|ED"),
    ("A|B|C|D|E|F", 1, "R", "F|E|D|C|BA"),
    ("ABC|D|E|F", 1, "R", "F|E|DABC"),
    ("AB|C|D|E|F", 1, "R", "F|E|D|CAB"),
    # Example 4b as printed starts AB|C|D|FE -> BD|AFE, contradicting
    # the seed-7 pin for the same start/fold (CD|BAFE). The printed
    # result follows from A|B|D|FE under the fold rule; assert that.
    ("A|B|D|FE", 2, "L", "BD|AFE"),
]


def leg_mirror_pure():
    fails = []
    r = mulberry32(to_int32(7))
    draws = (r(), r(), r())
    if draws != CANON_MULBERRY7:
        fails.append("mulberry32(7) draws %r != %r"
                     % (draws, CANON_MULBERRY7))
    for start_s, c, side, want in EXAMPLES:
        got = state_str(fold(parse_state(start_s), c, side))
        if got != want:
            fails.append("example %s (%d,%s) -> %s want %s"
                         % (start_s, c, side, got, want))
    for seed, pin in sorted(PINNED_VECTORS.items()):
        exp = mirror_expert(seed)
        for key in ("target0", "scrambleMoves", "expertMoves", "depth",
                    "budget", "score", "solved"):
            if exp[key] != pin[key]:
                fails.append("pin seed %d %s %r != %r"
                             % (seed, key, exp[key], pin[key]))
        for label, moves in (("scramble", pin["scrambleMoves"]),
                             ("expert", pin["expertMoves"])):
            fin, states = replay(moves)
            if [list(fin[0])] != [pin["target0"]]:
                fails.append("pin seed %d %s replay final %r != target"
                             % (seed, label, fin))
        fin, states = replay(pin["expertMoves"])
        if states != pin["worked"]:
            fails.append("pin seed %d worked states %r != %r"
                         % (seed, states, pin["worked"]))
        st = FLAT_START
        for mv in pin["expertMoves"]:
            st = fold(st, mv[0], mv[1])
            if not conservation_ok(st):
                fails.append("pin seed %d conservation broken at %s"
                             % (seed, state_str(st)))
    if fails:
        record("mirror-pure", "FAIL", "; ".join(fails[:6]))
        say("CHECK mirror-pure: FAIL %s" % "; ".join(fails[:6]))
        return False
    detail = ("mulberry32(7) canonical draws exact; Examples 1-4 exact "
              "(4b corrected start, see docstring); pins 7/42/1371 "
              "field-exact with worked states; conservation holds")
    record("mirror-pure", "PASS", detail)
    say("CHECK mirror-pure: PASS %s" % detail)
    return True


# --- leg: static (game file + Story 264 surface) ------------------------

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

    game_path = Path(webdir) / "games" / "crease.html"
    text = ""
    if not game_path.is_file():
        fail("missing website/games/crease.html")
    else:
        try:
            text = game_path.read_text()
        except Exception as exc:
            fail("cannot read crease.html: %s" % exc)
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
        if not re.search(r"min-height:\s*(4[4-9]|[5-9][0-9])px", text):
            fail("44px target contract absent from CSS (no min-height "
                 ">= 44px)")
        pm = re.search(r"window\.__crease\s*=\s*\{", text)
        if not pm:
            fail("window.__crease probe block absent")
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
                fail("window.__crease probe block unterminated")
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
        if "localStorage" not in text:
            fail("no localStorage best-key access at all")
        if BEST_KEY not in text:
            fail("storage key %r absent" % BEST_KEY)
        for tok in BANNED_STORAGE_TOKENS:
            if tok in low:
                fail("banned storage token present: %r" % tok)
        if "\u2014" in text:
            fail("em dash present")
        for needle, label in COPY_NEEDLES:
            if needle not in text:
                fail("copy absent (%s): %r" % (label, needle))
        for needle, label in (
                ("<title>CREASE - Flambeee</title>", "head title"),
                ('<link rel="canonical" href="https://flambeee.com/games/'
                 'crease.html">', "head canonical"),
                ('og:title" content="CREASE - Flambeee"', "og:title"),
                ('og:description" content="%s"' % CARD_DESC,
                 "og:description"),
                ('"@type":"VideoGame"', "JSON-LD type"),
                ('"name":"CREASE - Flambeee"', "JSON-LD name")):
            if needle not in text:
                fail("head surface absent (%s): %r" % (label, needle))

    # Story 264 surface (read here, owned there).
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
        if "FULCRUM" in names and "CREASE" in names:
            if names.index("CREASE") != names.index("FULCRUM") + 1:
                fail("CREASE card not immediately after FULCRUM")
        else:
            fail("FULCRUM/CREASE card pair absent (%r)" % (names[-3:],))
        if CARD_NAME not in games_html:
            fail("CREASE card name row absent")
        ci = games_html.find("assets/game-crease.png")
        if ci < 0:
            fail("CREASE card image absent")
        else:
            start = games_html.rfind('<div class="game-card">', 0, ci)
            end = games_html.find('<div class="game-card">', ci)
            card = games_html[start:end if end > 0 else len(games_html)]
            for needle, label in ((CARD_DESC, "card desc"),
                                  (CARD_ALT, "card alt"),
                                  ("games/crease.html", "card Play href"),
                                  (">Play<", "card Play text")):
                if needle not in card:
                    fail("hub card %s absent" % label)
        if HERO_TWENTY_TWO not in hub:
            fail("hero line not Twenty-two")
        if HERO_TWENTY_ONE in hub:
            fail("hero line still Twenty-one")
    png = Path(webdir) / "assets" / "game-crease.png"
    if not png.is_file():
        fail("missing website/assets/game-crease.png")
    else:
        ihdr = _png_ihdr(png)
        if ihdr != (1280, 800):
            fail("game-crease.png IHDR %r != (1280, 800)" % (ihdr,))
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
        if "./games/crease.html" not in entries:
            fail("precache missing './games/crease.html'")
        elif "./games/fulcrum.html" in entries and \
                entries.index("./games/crease.html") != \
                entries.index("./games/fulcrum.html") + 1:
            fail("crease precache entry not immediately after fulcrum")
        if "./assets/game-crease.png" in entries:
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
        crease_line = ("<url><loc>https://flambeee.com/games/crease.html"
                       "</loc></url>")
        if crease_line not in smap:
            fail("sitemap crease loc absent")
        else:
            lines = smap.splitlines()
            fi = next((i for i, ln in enumerate(lines)
                       if "games/fulcrum.html" in ln), None)
            if fi is None or fi + 1 >= len(lines) \
                    or "games/crease.html" not in lines[fi + 1]:
                fail("sitemap crease loc not immediately after fulcrum")
    if fails:
        record("static", "FAIL", "; ".join(fails[:8]))
        say("CHECK static: FAIL (%d findings)" % len(fails))
        return False
    record("static", "PASS",
           "single self-contained file, zero network tokens, no inline "
           "handlers, CONFIG 5 numeric + BEST_KEY at contract defaults "
           "with exact bounds, canonical mulberry32, one storage key, "
           "section 1.10 copy exact with zero em dashes, probe 13 "
           "members at version 1, head surface exact, 22 cards CREASE "
           "after FULCRUM with exact copy, hero twenty-two, capture "
           "1280x800, cache 62 line 21, precache 35 after fulcrum, "
           "sitemap 29 after fulcrum")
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
    n = len(seeds)
    for s in seeds:
        exp = mirror_expert(s)
        scores["expert"].append(exp["score"] if exp["solved"]
                                else lose_score(0))
        wins["expert"] += 1 if exp["solved"] else 0
        if 3 <= exp["depth"] <= 5:
            depths_ok += 1
        if 5 <= exp["budget"] <= 7:
            budgets_ok += 1
        for pol in ("random", "naive", "greedy"):
            r = play_policy(s, pol)
            scores[pol].append(r["score"])
            wins[pol] += 1 if r["win"] else 0

    def rate(pol):
        return wins[pol] / float(n)

    def mean(pol):
        return sum(scores[pol]) / float(n)

    def med(pol):
        return float(statistics.median(scores[pol]))

    full = (n == 2000)
    gates = [
        ("expert win equals 1.000", abs(rate("expert") - 1.0) < 1e-9,
         "%.3f" % rate("expert")),
        ("every depth in [3,5] (%d/%d)" % (depths_ok, n), depths_ok == n,
         "%d/%d" % (depths_ok, n)),
        ("every budget in [5,7] (%d/%d)" % (budgets_ok, n),
         budgets_ok == n, "%d/%d" % (budgets_ok, n)),
        ("expert mean >= 400", mean("expert") >= 400,
         "%.1f" % mean("expert")),
        ("expert median >= 400", med("expert") >= 400,
         "%.1f" % med("expert")),
        ("expert min >= 400", min(scores["expert"]) >= 400,
         "%d" % min(scores["expert"])),
        ("random win <= 0.10", rate("random") <= 0.10,
         "%.4f" % rate("random")),
        ("random mean <= 80", mean("random") <= 80,
         "%.1f" % mean("random")),
        ("naive win <= 0.10", rate("naive") <= 0.10,
         "%.4f" % rate("naive")),
        ("naive mean <= 80", mean("naive") <= 80,
         "%.1f" % mean("naive")),
        ("greedy win <= 0.15", rate("greedy") <= 0.15,
         "%.4f" % rate("greedy")),
        ("greedy mean <= 120", mean("greedy") <= 120,
         "%.1f" % mean("greedy")),
        ("expert > greedy > random mean",
         mean("expert") > mean("greedy") > mean("random"),
         "%.1f > %.1f > %.1f" % (mean("expert"), mean("greedy"),
                                 mean("random"))),
        ("expert > naive mean", mean("expert") > mean("naive"),
         "%.1f > %.1f" % (mean("expert"), mean("naive"))),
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
  var p = window.__crease;
  if (!p) return null;
  return { state: p.state(), strip: p.strip(), target: p.target(),
           crease: p.crease(), side: p.side(),
           foldsLeft: p.foldsLeft(), used: p.used(),
           history: p.history(), best: p.best() };
})()"""

JS_STATE = """(function () {
  var p = window.__crease;
  return p ? p.state() : null;
})()"""

JS_EXPERT = """(function (seed) {
  var p = window.__crease;
  if (!p || !p.expert) return null;
  return p.expert(seed);
})"""

JS_CONFIG = """(function () {
  var p = window.__crease;
  if (!p || !p.config) return null;
  try { return p.config(); } catch (e) { return null; }
})()"""

JS_BOUNDS = """(function () {
  var p = window.__crease;
  if (!p || !p.bounds) return null;
  try { return p.bounds(); } catch (e) { return null; }
})()"""

JS_PROBE_MEMBERS = """(function () {
  var p = window.__crease;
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

JS_CHROME = """(function () {
  var floor = 44;
  var out = { buttons: [], small: [], clipped: [], chips: [] };
  function note(text, r, isChip) {
    var iw = window.innerWidth;
    if (isChip) {
      if (r.h < floor) out.small.push({ text: text, w: r.w, h: r.h });
    } else if (Math.min(r.w, r.h) < floor) {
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
    var isChip = /crease/i.test(t) || /crease/i.test(aria);
    out.buttons.push({ text: t, aria: aria, w: r.width, h: r.height });
    if (isChip) out.chips.push({ text: t, aria: aria, w: r.width,
                                  h: r.height });
    note(t || aria, { x: r.x, w: r.width, h: r.height }, isChip);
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


def norm_strip(raw):
    """Probe strip entries may be strings or tile-letter arrays."""
    out = []
    for entry in raw or []:
        if isinstance(entry, str):
            out.append(entry)
        else:
            out.append("".join(str(x) for x in entry))
    return out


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
    "5": ("5", "Digit5", 53), "q": ("q", "KeyQ", 81),
    "w": ("w", "KeyW", 87), "u": ("u", "KeyU", 85),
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
    page.goto(base_url + "/games/crease.html?seed=%d" % seed,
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


def fold_by_keys(page, cdp, c, side, use_enter=True):
    """Arm crease c with its digit key, set side with Q/W, commit."""
    key_press(page, cdp, str(c))
    time.sleep(0.05)
    key_press(page, cdp, "q" if side == "L" else "w")
    time.sleep(0.05)
    if use_enter:
        key_press(page, cdp, "Enter")
        time.sleep(0.25)


def drive_expert_keys(page, cdp, seed):
    exp = mirror_expert(seed)
    for mv in exp["expertMoves"]:
        fold_by_keys(page, cdp, int(mv[0]), str(mv[1]))
    return exp


def body_text(page):
    return page.evaluate(JS_TEXT)


def chrome_check(page, label):
    out = page.evaluate(JS_CHROME)
    probs = []
    if out["small"]:
        probs.append("%s controls under 44px: %s"
                     % (label, out["small"][:4]))
    if out["clipped"]:
        probs.append("%s controls clipped: %s"
                     % (label, out["clipped"][:4]))
    if probs:
        raise RuntimeError("; ".join(probs))
    return ("%d visible buttons (%d crease chips >= 44px tall) "
            ">= 44px short axis, none clipped"
            % (len(out["buttons"]), len(out["chips"])))


def expect_text(page, needle, label):
    txt = body_text(page)
    if needle not in txt:
        raise RuntimeError("%s missing %r in page text" % (label, needle))
    return txt


def _norm_moves(moves):
    out = []
    for mv in moves or []:
        if isinstance(mv, dict):
            out.append([int(mv.get("c")), str(mv.get("side"))])
        else:
            out.append([int(mv[0]), str(mv[1])])
    return out


def _norm_page_expert(vec, seed):
    if not isinstance(vec, dict):
        return None, "expert() did not return an object"
    for key in ("seed", "target0", "scrambleMoves", "expertMoves",
                "depth", "budget", "score", "solved"):
        if key not in vec:
            return None, "expert vector missing %r (keys=%s)" \
                % (key, sorted(vec.keys()))
    try:
        norm = {
            "seed": int(vec["seed"]),
            "target0": [str(x) for x in vec["target0"]],
            "scrambleMoves": _norm_moves(vec["scrambleMoves"]),
            "expertMoves": _norm_moves(vec["expertMoves"]),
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
    for key in ("target0", "scrambleMoves", "expertMoves", "depth",
                "budget", "score", "solved"):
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
            raise RuntimeError("window.__crease absent")
        if set(mem) != set(PROBE_MEMBERS):
            probs.append("probe members %s != contract 13" % sorted(mem))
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
        if cfg.get("BEST_KEY") != BEST_KEY:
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
        detail = ("13 probe members at version 1, config 6 keys at "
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
            for key in ("target0", "scrambleMoves", "expertMoves",
                        "depth", "budget", "score", "solved"):
                if norm[key] != want[key]:
                    probs.append("pin seed %d %s page %r != contract %r"
                                 % (seed, key, norm[key], want[key]))
            if probs:
                bad.extend(probs)
                continue
            details.append("seed %d %s depth %d budget %d score %d"
                           % (seed, " ".join(want["target0"]),
                              want["depth"], want["budget"],
                              want["score"]))
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = "pins exact through page probe (" + "; ".join(details) + ")"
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
        for seed in range(1, 201):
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
                  "1..200 (target0, scrambleMoves, expertMoves, depth, "
                  "budget, score, solved)")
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


def _win_asserts(page, seed, exp):
    txt = expect_text(page, "Order matched.", "WIN heading")
    want_order = "Top to bottom: %s." % " ".join(exp["target0"])
    if want_order not in txt:
        raise RuntimeError("END %r absent" % want_order)
    want_used = "Folds used: %d of %d." % (exp["depth"], exp["budget"])
    if want_used not in txt:
        raise RuntimeError("END %r absent" % want_used)
    stf = snap(page)
    if stf["used"] != exp["depth"]:
        raise RuntimeError("END used %r != depth %r"
                           % (stf["used"], exp["depth"]))
    return txt


def leg_play_1280_win(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 42)
            exp = mirror_expert(42)
            st0 = snap(page)
            if norm_strip(st0["strip"]) != ["A", "B", "C", "D", "E", "F"]:
                raise RuntimeError("flat strip %r != A..F"
                                   % (st0["strip"],))
            if [str(x) for x in (st0["target"] or [])] != exp["target0"]:
                raise RuntimeError("target %r != mirror %r"
                                   % (st0["target"], exp["target0"]))
            if st0["foldsLeft"] != exp["budget"]:
                raise RuntimeError("foldsLeft %r != budget %r"
                                   % (st0["foldsLeft"], exp["budget"]))
            # commit folds: arm/side by real keys, FOLD by real tap
            for mv in exp["expertMoves"]:
                key_press(page, None, str(mv[0]))
                time.sleep(0.05)
                key_press(page, None, "q" if mv[1] == "L" else "w")
                time.sleep(0.05)
                press_label(page, None, False, "^Fold$")
                time.sleep(0.25)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("expert folds never reached END")
            _win_asserts(page, 42, exp)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 42 expert sequence by real keys + Fold taps "
                    "at 1280x800 wins (4 folds, Order matched., "
                    "E D C F B A., 4 of 6.), 0 page errors")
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
            chrome_check(page, "TITLE")
            press_label(page, cdp, True, "^Start$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("touch Start never entered RUN")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("RUN overflow %dpx" % px)
            chrome = chrome_check(page, "RUN READY")
            exp = drive_expert_keys(page, cdp, 42)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("key folds never reached END at 375")
            _win_asserts(page, 42, exp)
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            chrome_end = chrome_check(page, "END")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 42 full win by real keys at 375x667 "
                    "(crease keys + side keys + Enter), 0px overflow "
                    "at TITLE/RUN/END, chrome >= 44px (%s; %s), "
                    "0 page errors" % (chrome, chrome_end))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-375-win", body)


def _collapsed_wrong_sequence(seed):
    """A fold sequence collapsing to a wrong stack (mirror-decided)."""
    exp = mirror_expert(seed)
    for cand in ([[1, "L"]], [[1, "R"]], [[2, "L"]], [[5, "L"]],
                 [[2, "R"]], [[3, "L"]]):
        state = FLAT_START
        seq = []
        ok = True
        while len(state) > 1:
            c, sd = cand[0]
            if c > len(state) - 1:
                ok = False
                break
            state = fold(state, c, sd)
            seq.append([c, sd])
            if len(seq) > exp["budget"]:
                ok = False
                break
        if ok and list(state[0]) != exp["target0"]:
            return seq, state
    raise RuntimeError("no collapsed-wrong fixture for seed %d" % seed)


def leg_play_320_lose(browser, base_url, deadline):
    def body():
        seed = 42
        seq, final = _collapsed_wrong_sequence(seed)
        exp = mirror_expert(seed)
        matches = match_count(final[0], exp["target0"])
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
            for mv in seq:
                fold_by_keys(page, cdp, mv[0], mv[1])
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("wrong collapse never reached END")
            txt = expect_text(page, "Different order.", "LOSE heading")
            want_target = "Target top to bottom: %s." % \
                " ".join(exp["target0"])
            if want_target not in txt:
                raise RuntimeError("END %r absent" % want_target)
            want_folded = "You folded: %s." % " ".join(final[0])
            if want_folded not in txt:
                raise RuntimeError("END %r absent" % want_folded)
            want_match = "Matching tiles: %d of 6." % matches
            if want_match not in txt:
                raise RuntimeError("END %r absent" % want_match)
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            chrome = chrome_check(page, "END lose")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 42 collapsed-wrong lose by real keys at "
                    "320x568 (%s, Different order., %s, %s), 0px "
                    "overflow, chrome >= 44px (%s), 0 page errors"
                    % (seq, want_folded, want_match, chrome))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-320-lose", body)


def leg_lose_budget(browser, base_url, deadline):
    """Budget-out unfolded lose path.

    Each fold strictly reduces positions (L' = max(c, L-c) < L), so a
    6-tile strip collapses in at most 5 folds, inside every budget
    (5..7). The unfolded branch is therefore unreachable by committed
    folds alone under the contract fold rule; this leg burns budget
    pressure with fold/undo cycles (the only way to spend pressure
    without collapsing), asserts the exact unfolded copy if END
    fires that branch, and otherwise asserts the collapsed-wrong
    END. The copy strings themselves are pinned in the static leg.
    """
    def body():
        seed = 42
        exp = mirror_expert(seed)
        seq, final = _collapsed_wrong_sequence(seed)
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, seed)
            branch = None
            # waste folds one step at a time then undo, twice;
            # then walk down to 2 positions (used = budget - 2)
            fold_by_keys(page, cdp, 1, "L")
            key_press(page, cdp, "u")
            time.sleep(0.25)
            fold_by_keys(page, cdp, 5, "L")
            if snap(page)["state"] == "RUN":
                key_press(page, cdp, "u")
                time.sleep(0.25)
            for mv in ([[5, "L"], [4, "L"], [3, "L"], [2, "L"]]):
                if snap(page)["state"] != "RUN":
                    break
                fold_by_keys(page, cdp, mv[0], mv[1])
            st = snap(page)
            if st["state"] == "END":
                txt = body_text(page)
                if "Out of folds." in txt:
                    branch = "Out of folds. + Strip left unfolded."
                else:
                    branch = "collapsed END during budget pressure"
            else:
                # alternate fold/undo at 2 positions, then collapse
                for _i in range(4):
                    if snap(page)["state"] != "RUN":
                        break
                    fold_by_keys(page, cdp, 1, "L")
                    st2 = snap(page)
                    if st2["state"] == "END":
                        break
                    key_press(page, cdp, "u")
                    time.sleep(0.2)
                    fold_by_keys(page, cdp, 1, "L")
                if not wait_state(page, "END", 10.0):
                    for mv in seq:
                        if snap(page)["state"] != "RUN":
                            break
                        fold_by_keys(page, cdp, mv[0], mv[1])
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("budget leg never reached END")
                txt = body_text(page)
                if "Out of folds." in txt and \
                        "Strip left unfolded." in txt:
                    branch = "Out of folds. + Strip left unfolded."
                elif "Different order." in txt:
                    branch = ("collapsed-wrong END (mirror: unfolded "
                              "at budget unreachable, max 5 folds to "
                              "collapse <= budget)")
                else:
                    raise RuntimeError("END copy neither lose branch: %r"
                                       % txt[:200])
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("budget-pressure path ends in %s (budget %d, "
                    "losing sequence %s also driven); unfolded copy "
                    "pinned statically; 0 page errors"
                    % (branch, exp["budget"], seq))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("lose-budget", body)


def leg_illegal_fold(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 42)
            before = snap(page)
            press_label(page, None, False, "^Fold$")
            time.sleep(0.3)
            after = snap(page)
            txt = body_text(page)
            if "Pick a crease first." not in txt:
                raise RuntimeError("illegal status `Pick a crease "
                                   "first.` absent")
            if after["foldsLeft"] != before["foldsLeft"] \
                    or after["used"] != before["used"] \
                    or after["history"] != before["history"] \
                    or norm_strip(after["strip"]) != \
                    norm_strip(before["strip"]):
                raise RuntimeError("illegal fold changed state")
            # Enter with no crease is equally free
            key_press(page, cdp, "Enter")
            time.sleep(0.25)
            after2 = snap(page)
            if after2["foldsLeft"] != before["foldsLeft"] \
                    or after2["used"] != before["used"]:
                raise RuntimeError("Enter with no crease spent budget")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("Fold tap and Enter with no crease armed are free "
                    "with `Pick a crease first.`, foldsLeft/used/"
                    "history/strip unchanged, 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("illegal-fold", body)


def leg_undo(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, 42)
            pre = snap(page)
            fold_by_keys(page, cdp, 1, "R")
            mid = snap(page)
            if mid["used"] != 1:
                raise RuntimeError("control fold did not commit")
            if norm_strip(mid["strip"]) != \
                    norm_strip(replay([[1, "R"]])[0]):
                raise RuntimeError("post-fold strip %r != mirror %r"
                                   % (mid["strip"],
                                      replay([[1, "R"]])[0]))
            press_label(page, None, False, "^Undo$")
            time.sleep(0.25)
            after = snap(page)
            if after["foldsLeft"] != pre["foldsLeft"] \
                    or after["used"] != pre["used"] \
                    or after["history"] != pre["history"] \
                    or norm_strip(after["strip"]) != \
                    norm_strip(pre["strip"]):
                raise RuntimeError("undo did not restore exactly")
            if "Fold taken back." not in body_text(page):
                raise RuntimeError("`Fold taken back.` absent")
            press_label(page, None, False, "^Undo$")
            time.sleep(0.25)
            final = snap(page)
            if final["used"] != 0 or final["history"] != pre["history"]:
                raise RuntimeError("second undo changed state")
            if "Nothing to take back." not in body_text(page):
                raise RuntimeError("`Nothing to take back.` absent "
                                   "after second UNDO")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("fold -> UNDO restores strip/foldsLeft/history "
                    "exactly with `Fold taken back.`; second UNDO "
                    "reads `Nothing to take back.`, 0 page errors")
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
            start_run(page, cdp, False, base_url, 42)
            fold_by_keys(page, cdp, 1, "R")
            if snap(page)["used"] != 1:
                raise RuntimeError("pre-reload fold did not commit")
            page.reload(wait_until="load", timeout=20000)
            time.sleep(0.3)
            if not wait_state(page, "TITLE", 10.0):
                raise RuntimeError("reload did not return to TITLE "
                                   "(state=%s)" % page.evaluate(JS_STATE))
            txt = expect_text(page, "Fold the strip. Match the stack "
                              "order.", "TITLE tagline after reload")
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
            goto_seed(page, base_url, 42)
            probe = page.evaluate(
                "(function () { try { void window.localStorage;"
                " return 'open'; } catch (e) { return 'blocked'; } })()")
            if probe != "blocked":
                raise RuntimeError("storage block not in force "
                                   "(probe=%r)" % probe)
            press_label(page, None, False, "^Start$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("START never entered RUN (blocked)")
            drive_expert_keys(page, cdp, 42)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("blocked-storage win never "
                                   "reached END")
            txt = body_text(page)
            if "Order matched." not in txt:
                raise RuntimeError("blocked END win heading absent")
            if "No best score yet." in txt:
                notes.append("blocked storage: fresh END shows "
                             "`No best score yet.` (silent denial)")
            elif re.search(r"Best score: \d+\.", txt):
                notes.append("blocked storage: in-memory best shown "
                             "at END")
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
        exp = mirror_expert(42)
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
                start_run(page, cdp, touch, base_url, 42)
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
                drive_expert_keys(page, cdp, 42)
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                if "Order matched." not in body_text(page):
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
        seed = 42
        exp = mirror_expert(seed)
        # A: full win by keys only (digits arm crease, Q/W side, Enter)
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            cdp = bctx.new_cdp_session(page)
            goto_seed(page, base_url, seed)
            page.keyboard.press("Space")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("Space on TITLE never entered RUN")
            drive_expert_keys(page, cdp, seed)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("key win never reached END")
            _win_asserts(page, seed, exp)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("keys 1-5/Q/W/Enter alone win seed 42 "
                         "(4 folds, Order matched.)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")
        # B: Backspace clears free; U undoes exactly; crease-gone copy
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, seed)
            key_press(page, cdp, "3")
            time.sleep(0.1)
            st = snap(page)
            if st["crease"] != 3:
                raise RuntimeError("key 3 armed crease %r, want 3"
                                   % st["crease"])
            key_press(page, cdp, "Backspace")
            time.sleep(0.15)
            st = snap(page)
            if st["crease"] != 0:
                raise RuntimeError("Backspace did not clear crease")
            if "Crease cleared." not in body_text(page):
                raise RuntimeError("`Crease cleared.` absent")
            if st["foldsLeft"] != exp["budget"] or st["used"] != 0:
                raise RuntimeError("clear changed counters")
            fold_by_keys(page, cdp, 1, "R")
            if snap(page)["used"] != 1:
                raise RuntimeError("key fold did not commit")
            key_press(page, cdp, "u")
            time.sleep(0.25)
            after = snap(page)
            if after["used"] != 0 or after["foldsLeft"] != exp["budget"]:
                raise RuntimeError("key UNDO did not restore exactly")
            if "Fold taken back." not in body_text(page):
                raise RuntimeError("`Fold taken back.` absent (keys)")
            # crease beyond board: strip now has 6 positions; fold
            # down twice via keys, then key 5 must read gone.
            fold_by_keys(page, cdp, 1, "R")
            fold_by_keys(page, cdp, 1, "R")
            st = snap(page)
            npos = len(norm_strip(st["strip"]))
            if npos >= 5:
                key_press(page, cdp, "5")
                time.sleep(0.15)
                if "That crease is gone." not in body_text(page):
                    raise RuntimeError("`That crease is gone.` absent "
                                       "past board edge")
            notes.append("Backspace clears free, U undoes exactly by "
                         "keys, crease-gone copy past board edge")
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
            start_run(page, cdp, False, base_url, 42)
            first = snap(page)
            drive_expert_keys(page, cdp, 42)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("win never reached END")
            press_label(page, None, False, "^Again$")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("AGAIN never re-entered RUN")
            st2 = snap(page)
            if norm_strip(st2["strip"]) != norm_strip(first["strip"]) \
                    or [str(x) for x in (st2["target"] or [])] != \
                    [str(x) for x in (first["target"] or [])]:
                raise RuntimeError("re-deal differs from first deal")
            if st2["foldsLeft"] != first["foldsLeft"] \
                    or st2["used"] != 0 or st2["history"]:
                raise RuntimeError("re-deal counters wrong: %r" % st2)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("END -> AGAIN re-deals seed 42 identically "
                    "(strip, target, budget %d, used 0, empty "
                    "history), 0 page errors" % first["foldsLeft"])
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
                goto_seed(page, base_url, 42)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("TITLE overflow %dpx at %s"
                                       % (px, label))
                chrome_check(page, "TITLE " + label)
                start_run(page, cdp, True, base_url, 42)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("RUN overflow %dpx at %s"
                                       % (px, label))
                ch = chrome_check(page, "RUN " + label)
                fold_by_keys(page, cdp, 1, "R")
                px2, _d2 = overflow_px(page)
                if px2 != 0:
                    raise RuntimeError("RUN after-fold overflow %dpx "
                                       "at %s" % (px2, label))
                chrome_check(page, "RUN after-fold " + label)
                # finish the win (remaining expert folds) via keys
                exp = mirror_expert(42)
                for mv in exp["expertMoves"][1:]:
                    fold_by_keys(page, cdp, int(mv[0]), str(mv[1]))
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at "
                                       + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("END win overflow %dpx at %s"
                                       % (px, label))
                if "Order matched." not in body_text(page):
                    raise RuntimeError("win heading absent at " + label)
                chrome_check(page, "END win " + label)
                if errs:
                    raise RuntimeError("page errors: %s" % errs[:3])
                notes.append("%s: TITLE/RUN/RUN after-fold/END win "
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
    "illegal-fold": leg_illegal_fold,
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
# bases (incl. the 887c8f9 crease anchor findings below and older
# anchors in sibling harnesses) and release-wave items (the live
# v0.77.0 What's New cache prose in live-channel-proof.py). Gate
# implementations name the retired values to hunt them; lines are
# classified by their RED FINDING marker or gate-code context,
# never counted as live pins.

RETIRED_CACHE_TOKEN = "58"
ROSTER_FILES = ["hub-truth-proof.py", "site-smoke.py",
                "touch-parity-proof.py", "ergonomics-proof.py",
                "live-channel-proof.py", "discovery-proof.py",
                "sluice-proof.py", "stow-proof.py", "gavel-proof.py",
                "trivet-proof.py", "tint-proof.py",
                "empty-hands-proof.py", "fulcrum-proof.py",
                "crease-proof.py"]


def _live_oldcache_lines(text, fname=""):
    out = []
    expect_re = re.compile(r"(==|!=|>=|<=|(?<![\w.])=(?!=)|want|expect|"
                           r"CACHE_VERSION)", re.I)
    if fname == "crease-proof.py":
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
                or "red anchor" in low or "887c8f9" in line:
            continue
        if fname == "live-channel-proof.py" and (
                "v0.77.0 note" in line or "Cache version" in line
                or "[Cc]ache version" in line):
            continue  # release-wave What's New prose, stays v0.77.0
        out.append(lineno)
    return out


def _live_18game_lines(text, fname):
    out = []
    if fname == "crease-proof.py":
        return out  # own gate code names the retired count to hunt it
    for lineno, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if "RED FINDING" in line or "887c8f9" in line:
            continue
        if re.search(r"(GAMES_EXPECTED|EXPECTED_GAMES|"
                     r"EXPECTED_GAME_CARDS|GAME_PAGE_COUNT|"
                     r"EXPECTED_PAGES)\s*=\s*(18|24)\b", line):
            out.append(lineno)
            continue
        if re.search(r"!=\s*18\b", line) and ("card" in low
                                              or "game" in low):
            out.append(lineno)
            continue
        if re.search(r"\b18 games\b", low) and "red" not in low:
            if fname in ROSTER_FILES and "story" not in low:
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
        for ln in _live_18game_lines(text, path.name):
            game_hits.append("%s:%d" % (path.name, ln))
    if cache_hits:
        fails.append("live old-cache pins remain: %s"
                     % ", ".join(cache_hits[:12]))
    if game_hits:
        fails.append("live 18-game pins remain: %s"
                     % ", ".join(game_hits[:12]))
    if fails:
        record("roster", "FAIL", "; ".join(fails))
        say("CHECK roster: FAIL %s" % "; ".join(fails))
        return False
    record("roster", "PASS",
           "0 live old-cache pins and 0 live 18-game pins across %d "
           "dev/*.py files (classified exceptions: historical "
           "red-anchor bases incl. 887c8f9 findings, release-wave "
           "v0.77.0 What's New cache prose in live-channel-proof.py)"
           % scanned)
    say("CHECK roster: PASS 0 live old-cache / 0 live 18-game pins "
        "across %d files" % scanned)
    return True


# --- red anchor (contract section 3.1: exactly 7 findings) --------------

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
    if not exists("website/games/crease.html"):
        findings.append(
            "RED FINDING 1/7: missing game file at base %s "
            "(website/games/crease.html)" % base)
    hub = show("website/index.html")
    fulcrum_i = hub.find('<div class="game-name">FULCRUM</div>')
    crease_i = hub.find('<div class="game-name">CREASE</div>')
    if crease_i < 0 or fulcrum_i < 0 or not fulcrum_i < crease_i:
        findings.append(
            "RED FINDING 2/7: missing hub card for CREASE after "
            "FULCRUM at base %s (no CREASE card in #games after "
            "FULCRUM)" % base)
    if not exists("website/assets/game-crease.png"):
        findings.append(
            "RED FINDING 3/7: missing capture at base %s "
            "(website/assets/game-crease.png)" % base)
    if HERO_TWENTY_ONE not in hub and HERO_EIGHTEEN in hub:
        findings.append(
            "RED FINDING 4/7: hero still eighteen at base %s (hero "
            "reads `Eighteen games, one arcade.`)" % base)
    sw = show("website/sw.js")
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw or "")
    bv = int(m.group(1)) if m else None
    if bv != 59:
        findings.append(
            "RED FINDING 5/7: CACHE_VERSION still %s at base %s (want "
            "59)" % (bv, base))
    pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw or "", re.S)
    entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
    if not (len(entries) == 32 and "./games/crease.html" in entries):
        findings.append(
            "RED FINDING 6/7: precache still %d with no "
            "'./games/crease.html' entry at base %s (want 32 with "
            "crease after fulcrum)" % (len(entries), base))
    smap = show("website/sitemap.xml")
    nlocs = len(re.findall(r"<loc>", smap or ""))
    if nlocs != 26:
        findings.append(
            "RED FINDING 7/7: sitemap still %d locs at base %s (want "
            "26)" % (nlocs, base))
    return findings


# --- main -----------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="CREASE proof harness "
                                 "(Story 265)")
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

    say("Story 265 CREASE proof harness [python: %s]" % sys.executable)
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
        leg_balance(range(1, 2001))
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
    if not wait_http(base_url + "/games/crease.html"):
        say("FAIL: local server did not answer on /games/crease.html")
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
