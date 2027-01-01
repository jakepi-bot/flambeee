#!/usr/bin/env python3
"""FULCRUM proof harness (Story 261, Session 100, Kai).

Legs (binding order): static, mirror, balance, browser, roster.
  static    game-file contract + Story 260 surface: single self-contained
            file, zero network tokens, no inline handlers, one CONFIG
            (5 numeric keys + BEST_KEY) with matching CONFIG_MIN/MAX,
            canonical mulberry32, one storage key, section 1.7 copy
            byte-for-byte with zero em dashes, probe with 13 members;
            hub card after SLUICE, hero twenty-two, capture IHDR 1280x800,
            cache 62, precache 35 after sluice, sitemap 29 after sluice.
  mirror    independent Python mulberry32 + Fisher-Yates deal + greedy
            minimax solver written from contract sections 1.1 to 1.3
            without reading the game file's logic: page expert(seed)
            equals mirror field by field for seeds 1..200, contract
            section 9.2 corrected pinned vectors exact through page
            and mirror (Rook AMENDMENT 2026-12-23, superseding 1.9),
            bounds() contains every CONFIG default.
  balance   mirror over seeds 1..2000, expert/random/pairwise per
            section 1.8, every FR-4 threshold enforced verbatim.
  browser   play-1280-win, play-375-win, play-320-lose, illegal-weigh,
            keyboard-parity, commit-guard, persistence, again-redeals,
            undo-leg, network, ergonomics-overflow (real Chromium,
            real taps/keys; probe reads for assertions only).
  roster    pin sweep gate: zero live cache-57 pins and zero live
            17-game pins under dev/*.py outside classified exceptions
            (historical red-anchor bases incl. the 11ac4bc fulcrum
            anchor, and the FR-6 release-wave items).

Red anchor: --red-anchor 11ac4bc exits 2 naming exactly the 7 findings
of contract section 3.1. Exit discipline PASS 0 / FAIL 1 / RED 2 /
SKIP 3 (SKIP only with its bound named). Port preflight bind before
spawn; a busy port refuses, spawns nothing, kills nothing, exits 1.
RUN_BUDGET_S 300. DEFAULT_PORT 8955 (fresh, not 8947).
Zero website bytes written.

Runs under:
    env -u PYTHONPATH python3 dev/fulcrum-proof.py [--root PATH]
        [--webdir PATH] [--port N] [--leg NAME] [--balance-full]
        [--red-anchor [BASE]]

Contract-pin note (amended 2026-12-23, binding): Rook AMENDMENT
section 9 supersedes the section 1.9 printed vectors and the section
1.8 seeded figures. The printed vectors were a transcription erratum
unreachable under the section 1.2 deal (canonical mulberry32 +
Fisher-Yates i=4..1, j=min(i, floor(rng()*(i+1)))): Node replay, the
shipped page, and this mirror all give seed 7 [4,2,3,5,1], seed 42
[1,5,3,2,4], seed 1371 [3,2,1,4,5]. Section 9.2 corrected vectors are
pinned in PINNED_VECTORS below and asserted field by field through
both page and mirror; section 9.3 corrected measured figures
(expert 1.000/313.2, random 0.097/188.7, pairwise 0.446/216.4) match
this harness's measured balance. Algorithms, tuning constants, and
FR-4 thresholds are unchanged by the amendment. Any mismatch still
FAILs naming the field; nothing is widened or skipped.
"""

import argparse
import functools
import http.server
import itertools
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
if (not os.environ.get("FLAMBEEE_FULCRUM_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_FULCRUM_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv, _reexec_env)
    except OSError:
        pass

RUN_BUDGET_S = 300
VIEWPORT_DESKTOP = (1280, 800)
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
DEFAULT_PORT = 8955
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
RED_BASE = "11ac4bc"
CHROME_FLOOR_PX = 44.0

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No browser legs ran."
)

# --- contract tables (design handoff sections 1.2, 1.5, 1.8, 1.9) -----
N_STONES = 5
LETTERS = ("A", "B", "C", "D", "E")
WEIGHT_VALUES = [1, 2, 3, 4, 5]
SLACK_DEFAULT = 2
PTS_WIN_BASE = 500
PTS_WIN_PER_WEIGH = 40
PTS_LOSE_MAX = 200
ANIM_MS_DEFAULT = 120
TOTAL = 120

CONFIG_DEFAULTS = {
    "SLACK": 2, "PTS_WIN_BASE": 500, "PTS_WIN_PER_WEIGH": 40,
    "PTS_LOSE_MAX": 200, "ANIM_MS": 120,
}
CONFIG_RANGES = {
    "SLACK": (1, 3), "PTS_WIN_BASE": (300, 800),
    "PTS_WIN_PER_WEIGH": (20, 80), "PTS_LOSE_MAX": (100, 250),
    "ANIM_MS": (80, 250),
}
BEST_KEY = "flambeee-fulcrum-best"
CONFIG_KEYS = tuple(CONFIG_DEFAULTS) + ("BEST_KEY",)

# Section 9.2 corrected pinned vectors (Rook AMENDMENT 2026-12-23,
# binding; supersedes the section 1.9 printed vectors, which were a
# transcription erratum unreachable under the section 1.2 deal).
# Asserted verbatim, field by field, through both page and mirror.
PINNED_VECTORS = {
    7: {"weights0": [4, 2, 3, 5, 1],
        "weighings": [[["A", "B"], ["C", "D"], -1],
                      [["A", "C"], ["B", "D"], 0],
                      [["A", "B"], ["C"], 1],
                      [["A"], ["B", "E"], 1]],
        "depth": 4, "budget": 6, "score": 340, "solved": True,
        "order": ["E", "B", "C", "A", "D"]},
    42: {"weights0": [1, 5, 3, 2, 4],
         "weighings": [[["A", "B"], ["C", "D"], 1],
                       [["A", "C"], ["B", "D"], -1],
                       [["A", "D"], ["B", "C"], -1],
                       [["A", "C"], ["E"], 0],
                       [["A"], ["C"], -1]],
         "depth": 5, "budget": 7, "score": 300, "solved": True,
         "order": ["A", "D", "C", "E", "B"]},
    1371: {"weights0": [3, 2, 1, 4, 5],
           "weighings": [[["A", "B"], ["C", "D"], 0],
                         [["A", "C"], ["B", "E"], -1],
                         [["A", "C"], ["B"], 1],
                         [["A"], ["B"], 1]],
           "depth": 4, "budget": 6, "score": 340, "solved": True,
           "order": ["C", "B", "A", "D", "E"]},
}

PROBE_MEMBERS = ("version", "config", "bounds", "state", "weights",
                 "candidates", "weighLeft", "used", "history", "groups",
                 "order", "best", "expert")

HERO_TWENTY_TWO = ("Twenty-two games, one arcade. All free, "
                   "all in your browser.")
HERO_TWENTY_ONE = ("Twenty-one games, one arcade. All free, "
                   "all in your browser.")
HERO_EIGHTEEN = ("Eighteen games, one arcade. All free, "
                 "all in your browser.")
HERO_SEVENTEEN = ("Seventeen games, one arcade. All free, "
                  "all in your browser.")
CARD_NAME = '<div class="game-name">FULCRUM</div>'
CARD_DESC = ("Five stones, hidden weights. Put any stones on each pan, "
             "weigh, and narrow the possible orders to one.")
CARD_ALT = ("FULCRUM balance screen showing five stones split across "
            "two pans with a weighing history")

COPY_NEEDLES = [
    ("FULCRUM - Flambeee", "document title"),
    (">FULCRUM<", "heading"),
    ("Five stones. Hidden weights. Weigh, narrow the order to one.",
     "TITLE tagline"),
    ("Put stones on the left and right pans, then weigh.",
     "TITLE how line 1"),
    ("Left heavier, balanced, or right heavier narrows the orders "
     "still possible.", "TITLE how line 2"),
    ("Win when exactly one order remains. Lose when the weighings "
     "run out.", "TITLE how line 3"),
    ("Press Start to play.", "TITLE status"),
    ("Weighings left: ", "HUD weighings left"),
    ("Candidates: ", "HUD candidates"),
    (" of 120", "HUD candidates denominator"),
    ("Left pan", "left pan label"),
    ("Right pan", "right pan label"),
    ("Left heavier.", "left heavier outcome"),
    ("Balanced.", "balanced outcome"),
    ("Right heavier.", "right heavier outcome"),
    ("Put stones on both pans first.", "illegal weigh status"),
    ("Pans cleared.", "clear status"),
    ("Weighing taken back.", "undo status"),
    ("Nothing to take back.", "undo-empty status"),
    ("Left pan armed.", "left armed status"),
    ("Right pan armed.", "right armed status"),
    ("Order found.", "END win heading"),
    ("Light to heavy: ", "END order line"),
    ("Weighings used: ", "END used line"),
    ("Out of weighings.", "END lose heading"),
    ("Orders still possible: ", "END remain line"),
    ("Score: ", "END score line"),
    ("Best score: ", "END best line"),
    ("No best score yet.", "END no-record line"),
    (">Start<", "Start button"),
    (">Again<", "Again button"),
    ("WEIGH", "WEIGH button"),
    ("CLEAR", "CLEAR button"),
    ("UNDO", "UNDO button"),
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
                "illegal-weigh", "keyboard-parity", "commit-guard",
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


# --- independent Python mirror (contract sections 1.1 to 1.3) ---------
# Written from the contract text; shares no code with the page.
# mulberry32 with 32-bit wrapping after every add/multiply; Math.imul
# as low-32 signed multiplication re-wrapped unsigned.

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


def mirror_deal(seed):
    """Section 1.2: Fisher-Yates of [1..5], i=4..1, j=min(i, floor)."""
    r = rng32(seed)
    w = list(WEIGHT_VALUES)
    for i in (4, 3, 2, 1):
        j = min(i, int(math.floor(r() * (i + 1))))
        w[i], w[j] = w[j], w[i]
    return w


ALL_PERMS = list(itertools.permutations(WEIGHT_VALUES))


def _canonical_weighings():
    out = []
    for code in range(3 ** N_STONES):
        left, right, x = [], [], code
        for idx in range(N_STONES):
            d = x % 3
            x = (x - d) // 3
            if d == 1:
                left.append(idx)
            elif d == 2:
                right.append(idx)
        if not left or not right:
            continue
        if min(left[0], right[0]) in right:
            continue
        out.append((tuple(left), tuple(right)))
    out.sort()
    return out


CANONICAL = _canonical_weighings()


def sign_of(w, left, right):
    s = sum(w[i] for i in left) - sum(w[i] for i in right)
    return (s > 0) - (s < 0)


def filter_candidates(cands, left, right, outcome):
    return [c for c in cands if sign_of(c, left, right) == outcome]


def expert_step(cands):
    """Greedy minimax: argmin (maxBucket, -nonEmpty, L, R) lexicographic."""
    best = None
    best_key = None
    for (left, right) in CANONICAL:
        buckets = [0, 0, 0]
        for c in cands:
            buckets[sign_of(c, left, right) + 1] += 1
        nonempty = sum(1 for b in buckets if b > 0)
        if nonempty < 2:
            continue
        key = (max(buckets), -nonempty, left, right)
        if best_key is None or key < best_key:
            best_key = key
            best = (left, right)
    return best


def order_letters(w):
    return [LETTERS[i] for i in sorted(range(N_STONES), key=lambda i: w[i])]


def win_score(used):
    return PTS_WIN_BASE - PTS_WIN_PER_WEIGH * used


def lose_score(remaining):
    return (PTS_LOSE_MAX * (TOTAL - remaining)) // (TOTAL - 1)


def expert_from_weights(weights):
    """Play the expert policy against true weights; return the vector."""
    cands = list(ALL_PERMS)
    weighings = []
    guard = 0
    while len(cands) > 1 and guard < 64:
        guard += 1
        step = expert_step(cands)
        if step is None:
            break
        left, right = step
        outcome = sign_of(weights, left, right)
        weighings.append([[LETTERS[i] for i in left],
                          [LETTERS[i] for i in right], outcome])
        cands = filter_candidates(cands, left, right, outcome)
    depth = len(weighings)
    solved = len(cands) == 1
    return {
        "weights0": list(weights),
        "weighings": weighings,
        "depth": depth,
        "budget": depth + SLACK_DEFAULT,
        "score": win_score(depth) if solved else lose_score(len(cands)),
        "solved": solved,
        "order": order_letters(weights),
    }


def mirror_expert(seed):
    seed = to_int32(seed)
    vec = expert_from_weights(mirror_deal(seed))
    vec["seed"] = seed
    return vec


def play_weighing_sequence(weights, seq):
    """Replay [(L,R)] index groups; return (used, remaining, solved)."""
    cands = list(ALL_PERMS)
    for (left, right) in seq:
        def _idx(g):
            return tuple(LETTERS.index(x) if isinstance(x, str) else x
                         for x in g)
        li, ri = _idx(left), _idx(right)
        o = sign_of(weights, li, ri)
        cands = filter_candidates(cands, li, ri, o)
    solved = len(cands) == 1
    return len(seq), len(cands), solved


def random_run(seed):
    """Section 1.8 random: uniform over the 90 canonical weighings via
    mulberry32(seed + 1000003), charged per commit incl. uninformative."""
    weights = mirror_deal(seed)
    budget = mirror_expert(seed)["budget"]
    r = rng32(to_int32(seed + 1000003))
    cands = list(ALL_PERMS)
    used = 0
    while used < budget and len(cands) > 1:
        idx = int(math.floor(r() * len(CANONICAL)))
        if idx > len(CANONICAL) - 1:
            idx = len(CANONICAL) - 1
        left, right = CANONICAL[idx]
        o = sign_of(weights, left, right)
        cands = filter_candidates(cands, left, right, o)
        used += 1
    if len(cands) == 1:
        return {"score": win_score(used), "win": True, "used": used}
    return {"score": lose_score(len(cands)), "win": False, "used": used}


def mergesort_comparisons(weights):
    """Strict 1-vs-1 mergesort over stones [0..4] by true weight.

    Yields comparisons in merge order (section 1.8 pairwise)."""
    comps = []

    def sort_idx(idxs):
        if len(idxs) <= 1:
            return list(idxs)
        mid = len(idxs) // 2
        left = sort_idx(idxs[:mid])
        right = sort_idx(idxs[mid:])
        merged = []
        i = j = 0
        while i < len(left) and j < len(right):
            a, b = left[i], right[j]
            comps.append((a, b))
            if weights[a] < weights[b]:
                merged.append(a)
                i += 1
            else:
                merged.append(b)
                j += 1
        merged.extend(left[i:])
        merged.extend(right[j:])
        return merged

    sort_idx([0, 1, 2, 3, 4])
    return comps


def pairwise_run(seed):
    """Section 1.8 pairwise: 1-vs-1 mergesort through the same filter."""
    weights = mirror_deal(seed)
    budget = mirror_expert(seed)["budget"]
    cands = list(ALL_PERMS)
    used = 0
    for (a, b) in mergesort_comparisons(weights):
        if used >= budget or len(cands) <= 1:
            break
        o = sign_of(weights, (a,), (b,))
        cands = filter_candidates(cands, (a,), (b,), o)
        used += 1
    if len(cands) == 1:
        return {"score": win_score(used), "win": True, "used": used}
    return {"score": lose_score(len(cands)), "win": False, "used": used}


# --- leg: static (game file + Story 260 surface) ------------------------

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

    game_path = Path(webdir) / "games" / "fulcrum.html"
    text = ""
    if not game_path.is_file():
        fail("missing website/games/fulcrum.html")
    else:
        try:
            text = game_path.read_text()
        except Exception as exc:
            fail("cannot read fulcrum.html: %s" % exc)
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
                if lo is None or hi is None or not (lo <= dv <= hi):
                    fail("bounds %s [%r, %r] excludes default %r"
                         % (name, lo, hi, dv))
                elo, ehi = CONFIG_RANGES[name]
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
        if not re.search(r"var\s+N\s*=\s*5\b", text):
            fail("frozen constant N = 5 absent")
        if not re.search(r"\[1,\s*2,\s*3,\s*4,\s*5\]", text):
            fail("frozen weight values [1, 2, 3, 4, 5] absent")
        pm = re.search(r"window\.__fulcrum\s*=\s*\{", text)
        if not pm:
            fail("window.__fulcrum probe block absent")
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
                fail("window.__fulcrum probe block unterminated")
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
        # Head surface (Story 260, exactly the standing 7 elements).
        for needle, label in (
                ("<title>FULCRUM - Flambeee</title>", "head title"),
                ('<link rel="canonical" href="https://flambeee.com/games/fulcrum.html">',
                 "head canonical"),
                ('og:title" content="FULCRUM - Flambeee"', "og:title"),
                ('og:description" content="%s"' % CARD_DESC, "og:description"),
                ('"@type":"VideoGame"', "JSON-LD type"),
                ('"name":"FULCRUM - Flambeee"', "JSON-LD name")):
            if needle not in text:
                fail("head surface absent (%s): %r" % (label, needle))

    # Story 260 surface (read here, owned there).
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
        if "SLUICE" in names and "FULCRUM" in names:
            if names.index("FULCRUM") != names.index("SLUICE") + 1:
                fail("FULCRUM card not immediately after SLUICE")
        else:
            fail("SLUICE/FULCRUM card pair absent (%r)" % (names[-3:],))
        if CARD_NAME not in games_html:
            fail("FULCRUM card name row absent")
        ci = games_html.find("assets/game-fulcrum.png")
        if ci < 0:
            fail("FULCRUM card image absent")
        else:
            start = games_html.rfind('<div class="game-card">', 0, ci)
            end = games_html.find('<div class="game-card">', ci)
            card = games_html[start:end if end > 0 else len(games_html)]
            for needle, label in ((CARD_DESC, "card desc"),
                                  (CARD_ALT, "card alt"),
                                  ("games/fulcrum.html", "card Play href"),
                                  (">Play<", "card Play text")):
                if needle not in card:
                    fail("hub card %s absent" % label)
        if len(CARD_DESC) != 102:
            fail("contract desc length note: len(CARD_DESC)=%d"
                 % len(CARD_DESC))
        if HERO_TWENTY_TWO not in hub:
            fail("hero line not Twenty-two")
        if HERO_TWENTY_ONE in hub:
            fail("hero line still Twenty-one")
    png = Path(webdir) / "assets" / "game-fulcrum.png"
    if not png.is_file():
        fail("missing website/assets/game-fulcrum.png")
    else:
        ihdr = _png_ihdr(png)
        if ihdr != (1280, 800):
            fail("game-fulcrum.png IHDR %r != (1280, 800)" % (ihdr,))
    try:
        sw = (Path(webdir) / "sw.js").read_text()
    except Exception as exc:
        fail("cannot read sw.js: %s" % exc)
        sw = ""
    if sw:
        m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw)
        if not m or int(m.group(1)) != 62:
            fail("CACHE_VERSION != 62 (got %s)" % (m.group(1) if m else None))
        if len(re.findall(r"CACHE_VERSION\s*=", sw)) != 1:
            fail("CACHE_VERSION not on exactly one line")
        pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw, re.S)
        entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
        if len(entries) != 35:
            fail("precache count %d != 35" % len(entries))
        if "./games/fulcrum.html" not in entries:
            fail("precache missing './games/fulcrum.html'")
        elif "./games/sluice.html" in entries and \
                entries.index("./games/fulcrum.html") != \
                entries.index("./games/sluice.html") + 1:
            fail("fulcrum precache entry not immediately after sluice")
        if "./assets/game-fulcrum.png" in entries:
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
        fulcrum_line = ("<url><loc>https://flambeee.com/games/fulcrum.html"
                        "</loc></url>")
        if fulcrum_line not in smap:
            fail("sitemap fulcrum loc absent")
        else:
            lines = smap.splitlines()
            si = next((i for i, ln in enumerate(lines)
                       if "games/sluice.html" in ln), None)
            if si is None or si + 1 >= len(lines) \
                    or "games/fulcrum.html" not in lines[si + 1]:
                fail("sitemap fulcrum loc not immediately after sluice")
    if fails:
        record("static", "FAIL", "; ".join(fails[:8]))
        say("CHECK static: FAIL (%d findings)" % len(fails))
        return False
    record("static", "PASS",
           "single self-contained file, zero network tokens, no inline "
           "handlers, CONFIG 5 numeric + BEST_KEY at contract defaults "
           "with exact bounds, canonical mulberry32, one storage key, "
           "section 1.7 copy exact with zero em dashes, probe 13 "
           "members at version 1, head surface exact, 22 cards FULCRUM "
           "after SLUICE with exact copy, hero twenty-two, capture "
           "1280x800, cache 62, precache 35 after sluice, sitemap 29 "
           "after sluice")
    say("CHECK static: PASS self-contained/tokens/handlers/CONFIG/bounds/"
        "rng/storage/copy/probe/head/card/hero/capture/cache/precache/"
        "sitemap")
    return True


# --- leg: balance (mirror only) -----------------------------------------

def leg_balance(seeds):
    t0 = time.time()
    scores = {"expert": [], "random": [], "pairwise": []}
    wins = {"expert": 0, "random": 0, "pairwise": 0}
    depths_ok = budgets_ok = 0
    first22 = balanced_first = 0
    n = len(seeds)
    for s in seeds:
        e = mirror_expert(s)
        scores["expert"].append(e["score"] if e["solved"]
                                else lose_score(2))
        wins["expert"] += 1 if e["solved"] else 0
        if 4 <= e["depth"] <= 5:
            depths_ok += 1
        if 6 <= e["budget"] <= 7:
            budgets_ok += 1
        if e["weighings"]:
            lg, rg, o = e["weighings"][0]
            if len(lg) == 2 and len(rg) == 2:
                first22 += 1
            if o == 0:
                balanced_first += 1
        r = random_run(s)
        scores["random"].append(r["score"])
        wins["random"] += 1 if r["win"] else 0
        p = pairwise_run(s)
        scores["pairwise"].append(p["score"])
        wins["pairwise"] += 1 if p["win"] else 0

    # exhaustive 120-permutation depth bounds (pure mirror, no seeds)
    ex_depths = []
    for w in ALL_PERMS:
        ex_depths.append(expert_from_weights(list(w))["depth"])
    ex_ok = all(4 <= d <= 5 for d in ex_depths)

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
        ("every depth in [4,5] (%d/%d)" % (depths_ok, n), depths_ok == n,
         "%d/%d" % (depths_ok, n)),
        ("every budget in [6,7] (%d/%d)" % (budgets_ok, n),
         budgets_ok == n, "%d/%d" % (budgets_ok, n)),
        ("exhaustive 120-perm depths in [4,5]", ex_ok,
         "min %d max %d mean %.2f" % (min(ex_depths), max(ex_depths),
                                     sum(ex_depths) / 120.0)),
        ("expert mean >= 300", mean("expert") >= 300,
         "%.1f" % mean("expert")),
        ("expert median >= 300", med("expert") >= 300,
         "%.1f" % med("expert")),
        ("expert min >= 300", min(scores["expert"]) >= 300,
         "%d" % min(scores["expert"])),
        ("random win <= 0.20", rate("random") <= 0.20,
         "%.3f" % rate("random")),
        ("random mean <= 220", mean("random") <= 220,
         "%.1f" % mean("random")),
        ("pairwise win in [0.25, 0.65]", 0.25 <= rate("pairwise") <= 0.65,
         "%.3f" % rate("pairwise")),
        ("pairwise mean <= 250", mean("pairwise") <= 250,
         "%.1f" % mean("pairwise")),
        ("expert > pairwise > random mean",
         mean("expert") > mean("pairwise") > mean("random"),
         "%.1f > %.1f > %.1f" % (mean("expert"), mean("pairwise"),
                                 mean("random"))),
        ("expert first weighing 2v2 >= 99%",
         (first22 / float(n)) >= 0.99, "%.4f" % (first22 / float(n))),
        ("balanced first rate in [0.10, 0.30]",
         0.10 <= (balanced_first / float(n)) <= 0.30,
         "%.4f" % (balanced_first / float(n))),
    ]
    bad = ["%s (got %s)" % (nm, got) for nm, ok, got in gates if not ok]
    scope = ("seeds 1..2000" if full else "seeds 1..%d (narrowed; "
             "full 1..2000 requires --balance-full)" % n)
    detail = (
        "%s: expert win %.3f mean %.1f median %.0f min %d max %d; "
        "random win %.3f mean %.1f median %.0f min %d max %d; "
        "pairwise win %.3f mean %.1f median %.0f min %d max %d; "
        "depths %d/%d budgets %d/%d; first2v2 %.4f balancedFirst %.4f; "
        "gates %d/%d; wall %.1fs"
        % (scope, rate("expert"), mean("expert"), med("expert"),
           min(scores["expert"]), max(scores["expert"]),
           rate("random"), mean("random"), med("random"),
           min(scores["random"]), max(scores["random"]),
           rate("pairwise"), mean("pairwise"), med("pairwise"),
           min(scores["pairwise"]), max(scores["pairwise"]),
           depths_ok, n, budgets_ok, n,
           first22 / float(n), balanced_first / float(n),
           sum(1 for _nm, ok, _g in gates if ok), len(gates),
           time.time() - t0))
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


# --- browser helpers -----------------------------------------------------

JS_SNAP = """(function () {
  var p = window.__fulcrum;
  if (!p) return null;
  return { state: p.state(), weights: p.weights(),
           candidates: p.candidates(), weighLeft: p.weighLeft(),
           used: p.used(), history: p.history(), groups: p.groups(),
           order: p.order(), best: p.best() };
})()"""

JS_STATE = """(function () {
  var p = window.__fulcrum;
  return p ? p.state() : null;
})()"""

JS_EXPERT = """(function (seed) {
  var p = window.__fulcrum;
  if (!p || !p.expert) return null;
  return p.expert(seed);
})"""

JS_CONFIG = """(function () {
  var p = window.__fulcrum;
  if (!p || !p.config) return null;
  try { return p.config(); } catch (e) { return null; }
})()"""

JS_BOUNDS = """(function () {
  var p = window.__fulcrum;
  if (!p || !p.bounds) return null;
  try { return p.bounds(); } catch (e) { return null; }
})()"""

JS_PROBE_MEMBERS = """(function () {
  var p = window.__fulcrum;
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

JS_STONE_RECT = """(function (a) {
  var letter = a.letter;
  function rect(el) {
    var r = el.getBoundingClientRect();
    if (!(r.width > 0 && r.height > 0)) return null;
    return { x: r.x + r.width / 2, y: r.y + r.height / 2,
             w: r.width, h: r.height };
  }
  var direct = document.querySelector('[data-stone="' + a.i + '"]');
  if (direct) { var dr = rect(direct); if (dr) return dr; }
  var els = document.querySelectorAll('button');
  for (var k = 0; k < els.length; k++) {
    var t = ((els[k].innerText || els[k].textContent) || '').trim();
    if (t === letter) { var rr = rect(els[k]); if (rr) return rr; }
  }
  return null;
})"""

JS_CHROME = """(function () {
  var floor = 44;
  var out = { buttons: [], small: [], clipped: [], stones: {} };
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
  for (var i = 0; i < 5; i++) {
    var el = document.querySelector('[data-stone="' + i + '"]');
    if (!el) continue;
    var r2 = el.getBoundingClientRect();
    if (!(r2.width > 0 && r2.height > 0)) continue;
    out.stones[i] = { w: r2.width, h: r2.height, x: r2.x };
    note('stone' + i, { x: r2.x, w: r2.width, h: r2.height });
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


def tap_stone(page, cdp, touch, letter, fast=False):
    i = LETTERS.index(letter)
    r = page.evaluate(JS_STONE_RECT, {"i": i, "letter": letter})
    if not r:
        raise RuntimeError("stone %s rect not found" % letter)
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
    page.goto(base_url + "/games/fulcrum.html?seed=%d" % seed,
              wait_until="load", timeout=20000)
    time.sleep(0.3)


def start_run(page, cdp, touch, base_url, seed):
    goto_seed(page, base_url, seed)
    if not wait_state(page, "TITLE", 10.0):
        raise RuntimeError("did not land on TITLE (state=%s)"
                           % page.evaluate(JS_STATE))
    press_label(page, cdp, touch, "Start")
    if not wait_state(page, "RUN", 10.0):
        raise RuntimeError("START never entered RUN")


def letter_groups(weighing):
    """Page weighings are [[letters],[letters],o]; return index groups."""
    left = tuple(LETTERS.index(x) for x in weighing[0])
    right = tuple(LETTERS.index(x) for x in weighing[1])
    return left, right, int(weighing[2])


def compose_weighing(page, cdp, touch, left_letters, right_letters):
    """Compose one weighing by real taps: arm left, tap left stones,
    arm right pan button, tap right stones. Probe reads only assert."""
    # Arm left explicitly (left is the default armed pan).
    press_label(page, cdp, touch, "Left pan")
    for ch in left_letters:
        tap_stone(page, cdp, touch, ch)
        st = snap(page)
        if ch not in st["groups"]["left"]:
            raise RuntimeError("stone %s not on left pan after tap "
                               "(groups=%r)" % (ch, st["groups"]))
    press_label(page, cdp, touch, "Right pan")
    for ch in right_letters:
        tap_stone(page, cdp, touch, ch)
        st = snap(page)
        if ch not in st["groups"]["right"]:
            raise RuntimeError("stone %s not on right pan after tap "
                               "(groups=%r)" % (ch, st["groups"]))


def weigh_once(page, cdp, touch, left_letters, right_letters,
               want_outcome=None, want_left=None):
    """Compose + WEIGH by real taps; verify groups/outcome/candidates."""
    before = snap(page)
    compose_weighing(page, cdp, touch, left_letters, right_letters)
    mid = snap(page)
    if mid["groups"]["left"] != sorted(left_letters,
                                       key=lambda c: LETTERS.index(c)) \
            and set(mid["groups"]["left"]) != set(left_letters):
        raise RuntimeError("left groups %r != %r"
                           % (mid["groups"]["left"], left_letters))
    if set(mid["groups"]["left"]) != set(left_letters) \
            or set(mid["groups"]["right"]) != set(right_letters):
        raise RuntimeError("groups %r != L=%r R=%r"
                           % (mid["groups"], left_letters, right_letters))
    if set(mid["groups"]["left"]) & set(mid["groups"]["right"]):
        raise RuntimeError("groups overlap: %r" % (mid["groups"],))
    press_label(page, cdp, touch, "WEIGH")
    time.sleep(0.25)
    after = snap(page)
    if after is None:
        raise RuntimeError("probe lost after WEIGH")
    if after["used"] != before["used"] + 1:
        raise RuntimeError("used %r != %r + 1 after WEIGH"
                           % (after["used"], before["used"]))
    if after["weighLeft"] != before["weighLeft"] - 1:
        raise RuntimeError("weighLeft %r != %r - 1 after WEIGH"
                           % (after["weighLeft"], before["weighLeft"]))
    if after["candidates"] < 1:
        raise RuntimeError("candidates %r < 1 (E10 invariant broken)"
                           % after["candidates"])
    if after["candidates"] > before["candidates"]:
        raise RuntimeError("candidates grew %r -> %r"
                           % (before["candidates"], after["candidates"]))
    exp_hist = after["history"][-1] if after["history"] else None
    if exp_hist is None or set(exp_hist["l"]) != set(left_letters) \
            or set(exp_hist["r"]) != set(right_letters):
        raise RuntimeError("history row %r != L=%r R=%r"
                           % (exp_hist, left_letters, right_letters))
    if want_outcome is not None and exp_hist["o"] != want_outcome:
        raise RuntimeError("outcome %r != want %r for %r vs %r"
                           % (exp_hist["o"], want_outcome,
                              left_letters, right_letters))
    if want_left is not None and after["weighLeft"] != want_left:
        raise RuntimeError("weighLeft %r != want %r"
                           % (after["weighLeft"], want_left))
    return after


def drive_mirror_weighings(page, cdp, touch, seed, want_budget=None):
    """Drive the mirror expert weighings for seed by real taps."""
    exp = mirror_expert(seed)
    st0 = snap(page)
    if list(st0["weights"]) != exp["weights0"]:
        raise RuntimeError("dealt weights %r != mirror %r"
                           % (st0["weights"], exp["weights0"]))
    if st0["weighLeft"] != exp["budget"]:
        raise RuntimeError("weighLeft %r != mirror budget %r"
                           % (st0["weighLeft"], exp["budget"]))
    if want_budget is not None and st0["weighLeft"] != want_budget:
        raise RuntimeError("budget %r != want %r"
                           % (st0["weighLeft"], want_budget))
    for wv in exp["weighings"]:
        left, right, o = wv[0], wv[1], int(wv[2])
        weigh_once(page, cdp, touch, left, right, want_outcome=o)
    return exp, snap(page)


def body_text(page):
    return page.evaluate(JS_TEXT)


def chrome_check(page, label, need_stones=True):
    out = page.evaluate(JS_CHROME)
    probs = []
    if out["small"]:
        probs.append("%s controls under 44px: %s"
                     % (label, out["small"][:4]))
    if out["clipped"]:
        probs.append("%s controls clipped: %s" % (label,
                                                  out["clipped"][:4]))
    if need_stones:
        missing = [i for i in range(5) if str(i) not in out["stones"]
                   and i not in out["stones"]]
        if missing:
            probs.append("%s stones not found: %s" % (label, missing))
    if probs:
        raise RuntimeError("; ".join(probs))
    return ("%d visible buttons + 5 stones >= 44px, none clipped"
            % len(out["buttons"]))


def expect_text(page, needle, label):
    txt = body_text(page)
    if needle not in txt:
        raise RuntimeError("%s missing %r in page text" % (label, needle))
    return txt


# --- leg: mirror (page probe vs mirror) ----------------------------------

def _order_list(v):
    """Page order() returns letters list; expert order may be list/str."""
    if isinstance(v, str):
        return v.split()
    return [str(x) for x in v]


def _norm_page_expert(vec, seed):
    if not isinstance(vec, dict):
        return None, "expert() did not return an object"
    for key in ("seed", "weights0", "weighings", "depth", "budget",
                "score", "solved", "order"):
        if key not in vec:
            return None, "expert vector missing %r (keys=%s)" \
                % (key, sorted(vec.keys()))
    try:
        norm = {
            "seed": int(vec["seed"]),
            "weights0": [int(x) for x in vec["weights0"]],
            "weighings": [[[str(x) for x in wv[0]],
                           [str(x) for x in wv[1]], int(wv[2])]
                          for wv in vec["weighings"]],
            "depth": int(vec["depth"]),
            "budget": int(vec["budget"]),
            "score": int(vec["score"]),
            "solved": bool(vec["solved"]),
            "order": _order_list(vec["order"]),
        }
    except Exception as exc:
        return None, "expert vector not int-shaped: %s" % exc
    if norm["seed"] != seed:
        return None, "seed %r != %d" % (norm["seed"], seed)
    return norm, ""


def _vec_diff(norm, want, label):
    probs = []
    for key in ("weights0", "weighings", "depth", "budget", "score",
                "solved", "order"):
        if norm[key] != want[key]:
            probs.append("%s.%s page %r != %s %r"
                         % (label, key, norm[key], label, want[key]))
    return probs


def leg_mirror(browser, base_url, deadline):
    # probe shape, config and bounds
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        probs = []
        mem = page.evaluate(JS_PROBE_MEMBERS)
        if mem is None:
            raise RuntimeError("window.__fulcrum absent")
        if set(mem) != set(PROBE_MEMBERS):
            probs.append("probe members %s != contract 13"
                         % sorted(mem))
        if mem.get("version") != 1:
            probs.append("probe version %r != 1" % mem.get("version"))
        cfg = page.evaluate(JS_CONFIG)
        if not isinstance(cfg, dict):
            raise RuntimeError("probe config() missing or misshapen")
        if set(cfg) != set(CONFIG_KEYS):
            probs.append("config keys %s != 6 contract keys"
                         % sorted(cfg))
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
                               "(want {min, max} per contract 1.10)")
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

    # pinned vectors (Rook AMENDMENT section 9.2, binding): (a) page ==
    # mirror on section 1.2 deals, (b) section 9.2 pins vs solver on the
    # pinned weights and vs the section 1.2 deal of the seed.
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        goto_seed(page, base_url, 7)
        details, bad = [], []
        reachable_seeds = []
        for seed in sorted(PINNED_VECTORS):
            want_printed = PINNED_VECTORS[seed]
            vec = page.evaluate(JS_EXPERT, seed)
            norm, note = _norm_page_expert(vec, seed)
            if norm is None:
                bad.append("seed %d: %s" % (seed, note))
                continue
            want_mirror = mirror_expert(seed)
            probs_a = _vec_diff(norm, want_mirror, "seed %d" % seed)
            if probs_a:
                bad.extend(probs_a)
                continue
            # (b) section 9.2 pin vs solver on the pinned weights, and
            # pinned weights vs the section 1.2 deal of the seed.
            on_printed = expert_from_weights(list(want_printed["weights0"]))
            probs_b = []
            for key in ("weighings", "depth", "budget", "score",
                        "solved", "order"):
                if want_printed[key] != on_printed[key]:
                    probs_b.append(
                        "section 9.2 pin seed %d field %s %r != solver %r"
                        % (seed, key, want_printed[key], on_printed[key]))
            if want_printed["weights0"] != want_mirror["weights0"]:
                probs_b.append(
                    "section 9.2 weights0 seed %d %r unreachable under "
                    "section 1.2 deal %r"
                    % (seed, want_printed["weights0"],
                       want_mirror["weights0"]))
            if probs_b:
                bad.extend(probs_b)
                continue
            reachable_seeds.append(seed)
            details.append("seed %d score %d depth %d budget %d order %s"
                           % (seed, want_printed["score"],
                              want_printed["depth"], want_printed["budget"],
                              " ".join(want_printed["order"])))
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = ("pins exact through page probe and mirror ("
                  + "; ".join(details) + ")")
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
                  "1..200 (weights0, weighings, depth, budget, score, "
                  "solved, order)")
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


def leg_play_1280_win(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 7)
            exp, _st = drive_mirror_weighings(page, None, False, 7)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("weighings never reached END")
            stf = snap(page)
            if stf["candidates"] != 1:
                raise RuntimeError("END candidates %r != 1"
                                   % stf["candidates"])
            if stf["used"] != exp["depth"]:
                raise RuntimeError("END used %r != depth %r"
                                   % (stf["used"], exp["depth"]))
            want_order = "Light to heavy: %s." % " ".join(exp["order"])
            txt = expect_text(page, "Order found.", "WIN heading")
            if want_order not in txt:
                raise RuntimeError("END %r absent" % want_order)
            want_used = "Weighings used: %d of %d." % (exp["depth"],
                                                       exp["budget"])
            if want_used not in txt:
                raise RuntimeError("END %r absent" % want_used)
            want_score = "Score: %d." % exp["score"]
            if want_score not in txt:
                raise RuntimeError("END %r absent" % want_score)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 7 mirror win by real taps at 1280x800 "
                    "(%d weighings, %s, %s, %s), 0 page errors"
                    % (exp["depth"], want_order, want_used, want_score))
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
            goto_seed(page, base_url, 7)
            if page.evaluate(JS_STATE) != "TITLE":
                raise RuntimeError("did not land on TITLE at 375x667")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("TITLE overflow %dpx" % px)
            chrome_check(page, "TITLE", need_stones=False)
            start = find_btn(page, "Start")
            if not start:
                raise RuntimeError("Start not found at TITLE")
            if min(start["w"], start["h"]) < 44:
                raise RuntimeError("Start %rx%r < 44px"
                                   % (start["w"], start["h"]))
            press_label(page, cdp, True, "Start")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("touch Start never entered RUN")
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("RUN overflow %dpx" % px)
            chrome = chrome_check(page, "RUN READY")
            exp, _st = drive_mirror_weighings(page, cdp, True, 7)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("weighings never reached END at 375")
            txt = expect_text(page, "Order found.", "WIN heading")
            want_score = "Score: %d." % exp["score"]
            if want_score not in txt:
                raise RuntimeError("END score %r absent" % want_score)
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            chrome_end = chrome_check(page, "END", need_stones=False)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 7 win by real CDP touch taps at 375x667 "
                    "(%s), 0px overflow at TITLE/RUN/END, chrome "
                    ">= 44px (%s; %s), 0 page errors"
                    % (want_score, chrome, chrome_end))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-375-win", body)


LOSE_LEFT = ("A",)
LOSE_RIGHT = ("B",)


def leg_play_320_lose(browser, base_url, deadline):
    def body():
        seed = 42
        weights = mirror_deal(seed)
        exp = mirror_expert(seed)
        budget = exp["budget"]
        seq = [(LOSE_LEFT, LOSE_RIGHT)] * budget
        _used, remaining, solved = play_weighing_sequence(weights, seq)
        if solved or remaining <= 1:
            raise RuntimeError("hard-coded lose sequence does not lose "
                               "incompletely (remaining=%r)" % remaining)
        want_score = lose_score(remaining)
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
            for i in range(budget):
                weigh_once(page, cdp, True, list(LOSE_LEFT),
                           list(LOSE_RIGHT))
                if i == 0 and snap(page)["candidates"] != 120:
                    # A vs B alone may already split; record only.
                    pass
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("sequence never reached END at 320")
            stf = snap(page)
            if stf["used"] != budget or stf["weighLeft"] != 0:
                raise RuntimeError("END used/weighLeft %r/%r != %d/0"
                                   % (stf["used"], stf["weighLeft"], budget))
            if stf["candidates"] != remaining:
                raise RuntimeError("END candidates %r != mirror %r"
                                   % (stf["candidates"], remaining))
            txt = expect_text(page, "Out of weighings.", "LOSE heading")
            want_rem = "Orders still possible: %d." % remaining
            if want_rem not in txt:
                raise RuntimeError("END %r absent" % want_rem)
            want_order = "Light to heavy: %s." % " ".join(exp["order"])
            if want_order not in txt:
                raise RuntimeError("END %r absent" % want_order)
            want_sc = "Score: %d." % want_score
            if want_sc not in txt:
                raise RuntimeError("END %r absent (mirror score %d)"
                                   % (want_sc, want_score))
            px, _d = overflow_px(page)
            if px != 0:
                raise RuntimeError("END overflow %dpx" % px)
            chrome = chrome_check(page, "END lose", need_stones=False)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("seed 42 repeated A vs B (%d weighings) by real "
                    "touch taps at 320x568 ends `Out of weighings.` "
                    "%s, %s mirror-equal, 0px overflow, chrome >= 44px "
                    "(%s), 0 page errors"
                    % (budget, want_rem, want_sc, chrome))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("play-320-lose", body)


def leg_illegal_weigh(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 42)
            before = snap(page)
            press_label(page, None, False, "WEIGH")
            time.sleep(0.3)
            after = snap(page)
            txt = body_text(page)
            if "Put stones on both pans first." not in txt:
                raise RuntimeError("illegal status `Put stones on both "
                                   "pans first.` absent")
            if after["weighLeft"] != before["weighLeft"] \
                    or after["used"] != before["used"] \
                    or after["history"] != before["history"] \
                    or after["candidates"] != before["candidates"]:
                raise RuntimeError("empty-pan WEIGH changed state")
            # one pan only: place A left, WEIGH stays free
            tap_stone(page, None, False, "A")
            if "A" not in snap(page)["groups"]["left"]:
                raise RuntimeError("stone A tap did not arm left pan")
            press_label(page, None, False, "WEIGH")
            time.sleep(0.3)
            after2 = snap(page)
            txt = body_text(page)
            if "Put stones on both pans first." not in txt:
                raise RuntimeError("one-pan status absent")
            if after2["weighLeft"] != before["weighLeft"] \
                    or after2["used"] != before["used"] \
                    or after2["history"]:
                raise RuntimeError("one-pan WEIGH changed counters")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("empty-pan and one-pan WEIGH free with exact status "
                    "`Put stones on both pans first.`, weighLeft/used/"
                    "history/candidates unchanged, 0 page errors")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("illegal-weigh", body)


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


def compose_by_keys(page, cdp, left_letters, right_letters):
    """Compose one weighing by keys only: 1-5 toggles + Q/W arming."""
    for ch in left_letters:
        key_press(page, cdp, str(LETTERS.index(ch) + 1))
    key_press(page, cdp, "w")  # arm right pan
    for ch in right_letters:
        key_press(page, cdp, str(LETTERS.index(ch) + 1))
    key_press(page, cdp, "q")  # re-arm left (state must not move stones)
    st = snap(page)
    if set(st["groups"]["left"]) != set(left_letters) \
            or set(st["groups"]["right"]) != set(right_letters):
        raise RuntimeError("key groups %r != L=%r R=%r"
                           % (st["groups"], left_letters, right_letters))


def leg_keyboard_parity(browser, base_url, deadline):
    def body():
        seed = 1371
        exp = mirror_expert(seed)
        weights = mirror_deal(seed)
        notes = []

        # A: full win by keys only (digits arm left by default; W arms
        # right; Enter weighs). CLEAR/Backspace covered in part C.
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
            st0 = snap(page)
            if list(st0["weights"]) != exp["weights0"]:
                raise RuntimeError("key-start deal %r != mirror %r"
                                   % (st0["weights"], exp["weights0"]))
            for wv in exp["weighings"]:
                left, right, o = wv[0], wv[1], int(wv[2])
                compose_by_keys(page, cdp, left, right)
                key_press(page, cdp, "Enter")
                time.sleep(0.25)
                st = snap(page)
                if st["candidates"] < 1:
                    raise RuntimeError("candidates < 1 after key weigh")
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("key win never reached END")
            stf = snap(page)
            if stf["used"] != exp["depth"] \
                    or stf["candidates"] != 1:
                raise RuntimeError("key END used/candidates %r/%r"
                                   % (stf["used"], stf["candidates"]))
            txt = expect_text(page, "Order found.", "key WIN")
            want_score = "Score: %d." % exp["score"]
            if want_score not in txt:
                raise RuntimeError("key END %r absent" % want_score)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("keys 1-5/W/Q/Enter alone win seed %d "
                         "(%d weighings, %s)"
                         % (seed, exp["depth"], want_score))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # B: tap path to the same END state (mirror weighings by taps)
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, seed)
            drive_mirror_weighings(page, None, False, seed)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("tap win never reached END")
            stf = snap(page)
            if stf["used"] != exp["depth"] or stf["candidates"] != 1:
                raise RuntimeError("tap END used/candidates wrong")
            txt = expect_text(page, "Order found.", "tap WIN")
            if ("Score: %d." % exp["score"]) not in txt:
                raise RuntimeError("tap END score absent")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            notes.append("tap path reaches the identical END state "
                         "(used %d, candidates 1, Score %d)"
                         % (exp["depth"], exp["score"]))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # C: Backspace CLEAR + U UNDO by keys, held-key repeat ignored
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, seed)
            exp0 = mirror_expert(seed)
            wv = exp0["weighings"][0]
            compose_by_keys(page, cdp, wv[0], wv[1])
            key_press(page, cdp, "Backspace")
            time.sleep(0.2)
            st = snap(page)
            if st["groups"]["left"] or st["groups"]["right"]:
                raise RuntimeError("Backspace did not clear pans")
            if "Pans cleared." not in body_text(page):
                raise RuntimeError("`Pans cleared.` absent")
            if st["weighLeft"] != exp0["budget"] or st["used"] != 0:
                raise RuntimeError("CLEAR changed counters")
            # weigh for real, then undo by U
            compose_by_keys(page, cdp, wv[0], wv[1])
            key_press(page, cdp, "Enter")
            time.sleep(0.25)
            mid = snap(page)
            if mid["used"] != 1:
                raise RuntimeError("key weigh did not commit")
            key_press(page, cdp, "u")
            time.sleep(0.25)
            after = snap(page)
            if after["used"] != 0 or after["weighLeft"] != exp0["budget"] \
                    or after["history"]:
                raise RuntimeError("key UNDO did not restore exactly")
            if "Weighing taken back." not in body_text(page):
                raise RuntimeError("`Weighing taken back.` absent")
            notes.append("Backspace clears free, U undoes exactly by keys")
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
        seed = 7
        exp = mirror_expert(seed)
        wv = exp["weighings"][0]

        # A: two rapid WEIGH taps inside ANIM_MS spend exactly once
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, seed)
            compose_weighing(page, cdp, False, wv[0], wv[1])
            b = find_btn(page, "WEIGH")
            if not b:
                raise RuntimeError("WEIGH not found")
            tap_at(page, cdp, b["x"], b["y"], False, fast=True)
            tap_at(page, cdp, b["x"], b["y"], False, fast=True)
            time.sleep(0.35)
            st = snap(page)
            if st["used"] != 1 or len(st["history"]) != 1:
                raise RuntimeError("double WEIGH tap gave used %r "
                                   "history %r, want 1"
                                   % (st["used"], len(st["history"])))
            notes.append("two rapid WEIGH taps inside ANIM_MS spend "
                         "exactly once (used 1, history 1)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # B: Space auto-repeat on Enter-as-weigh spends once (e.repeat).
        # Held Enter via CDP autoRepeat must collapse to one weighing.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, seed)
            compose_weighing(page, cdp, False, wv[0], wv[1])
            cdp.send("Input.dispatchKeyEvent",
                     {"type": "keyDown", "key": "Enter", "code": "Enter",
                      "windowsVirtualKeyCode": 13})
            time.sleep(0.03)
            for _ in range(3):
                cdp.send("Input.dispatchKeyEvent",
                         {"type": "keyDown", "key": "Enter",
                          "code": "Enter", "windowsVirtualKeyCode": 13,
                          "autoRepeat": True})
                time.sleep(0.03)
            cdp.send("Input.dispatchKeyEvent",
                     {"type": "keyUp", "key": "Enter", "code": "Enter",
                      "windowsVirtualKeyCode": 13})
            time.sleep(0.35)
            st = snap(page)
            if st["used"] != 1:
                raise RuntimeError("held Enter executed used %r, want 1"
                                   % st["used"])
            notes.append("held-key auto-repeat on Enter counts exactly "
                         "one weighing (used 1)")
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # C: focused-button Space fires once only (no double fire).
        # Focus WEIGH by keyboard Tab order is brittle; instead focus
        # the button element via a real tap-hold focus path: use
        # keyboard Tab until WEIGH focused, then Space.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            cdp = bctx.new_cdp_session(page)
            start_run(page, cdp, False, base_url, seed)
            compose_weighing(page, cdp, False, wv[0], wv[1])
            # Tab through focusables until the WEIGH button is focused.
            focused = False
            for _ in range(30):
                page.keyboard.press("Tab")
                time.sleep(0.05)
                ae = page.evaluate(
                    "(function () { var a = document.activeElement;"
                    " return a ? (a.id || a.tagName) : ''; })()")
                if ae == "weighBtn":
                    focused = True
                    break
            if not focused:
                raise RuntimeError("WEIGH button never focused by Tab")
            page.keyboard.press("Space")
            time.sleep(0.35)
            st = snap(page)
            if st["used"] != 1:
                raise RuntimeError("focused Space gave used %r, want 1 "
                                   "(double fire)" % st["used"])
            notes.append("Space on focused WEIGH fires exactly once "
                         "(used 1)")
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
        seed = 7
        exp = mirror_expert(seed)

        # A: fresh profile zero-score lose keeps no record.
        # Repeated uninformative weighings: A vs B budget times.
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 42)
            exp42 = mirror_expert(42)
            _u, remaining, _s = play_weighing_sequence(
                mirror_deal(42), [(LOSE_LEFT, LOSE_RIGHT)] * exp42["budget"])
            if lose_score(remaining) != 0 and remaining == TOTAL:
                raise RuntimeError("expected a zero-score fixture")
            # drive the lose; score may be >0 only if remaining < 120.
            # The fresh-record assertion needs END best line honest:
            # score 0 -> No best; score>0 -> Best score written.
            for _i in range(exp42["budget"]):
                weigh_once(page, None, False, list(LOSE_LEFT),
                           list(LOSE_RIGHT))
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("zero fixture never reached END")
            txt = body_text(page)
            best = snap(page)["best"]
            if lose_score(remaining) == 0:
                if "No best score yet." not in txt:
                    raise RuntimeError("fresh zero END lacks "
                                       "`No best score yet.`")
                if best != 0:
                    raise RuntimeError("zero run stored a record")
                notes.append("fresh profile + zero-scoring run: END "
                             "`No best score yet.`, best 0")
            else:
                # Fixture scores partial credit: a stored record is the
                # honest outcome; assert it equals the closing score.
                want = lose_score(remaining)
                if ("Best score: %d." % want) not in txt:
                    raise RuntimeError("fresh partial END lacks "
                                       "`Best score: %d.`" % want)
                if best != want:
                    raise RuntimeError("stored best %r != score %r"
                                       % (best, want))
                notes.append("fresh profile partial run: END "
                             "`Best score: %d.` equals closing score"
                             % want)
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        if time.time() > deadline:
            raise RuntimeError("wall budget exhausted mid-leg")

        # B: stored best below the closing score replaced at END only
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            page.goto(base_url + "/games/fulcrum.html?seed=7",
                      wait_until="load", timeout=20000)
            time.sleep(0.3)
            page.evaluate("(function () { try { localStorage.setItem("
                          "'%s', '100'); } catch (e) {} })" % BEST_KEY)
            page.reload(wait_until="load", timeout=20000)
            time.sleep(0.3)
            if snap(page)["best"] != 100:
                raise RuntimeError("stored 100 not read back")
            start_run(page, None, False, base_url, seed)
            wv = exp["weighings"][0]
            weigh_once(page, None, False, wv[0], wv[1],
                       want_outcome=int(wv[2]))
            if snap(page)["best"] != 100:
                raise RuntimeError("best changed mid-run (END-only rule)")
            for wv2 in exp["weighings"][1:]:
                weigh_once(page, None, False, wv2[0], wv2[1],
                           want_outcome=int(wv2[2]))
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("win never reached END")
            txt = body_text(page)
            want_best = "Best score: %d." % exp["score"]
            if want_best not in txt:
                raise RuntimeError("stored 100 not replaced (%r absent)"
                                   % want_best)
            if snap(page)["best"] != exp["score"]:
                raise RuntimeError("best after END wrong")
            notes.append("stored 100 kept mid-run, replaced at END only "
                         "(%s)" % want_best)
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
            page.goto(base_url + "/games/fulcrum.html?seed=7",
                      wait_until="load", timeout=20000)
            time.sleep(0.3)
            page.evaluate("(function () { try { localStorage.setItem("
                          "'%s', '999'); } catch (e) {} })" % BEST_KEY)
            page.reload(wait_until="load", timeout=20000)
            time.sleep(0.3)
            start_run(page, None, False, base_url, seed)
            drive_mirror_weighings(page, None, False, seed)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("win never reached END")
            txt = body_text(page)
            if "Best score: 999." not in txt:
                raise RuntimeError("stored 999 not kept")
            if snap(page)["best"] != 999:
                raise RuntimeError("best after END != 999")
            notes.append("stored 999 above closing score kept "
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
                page.goto(base_url + "/games/fulcrum.html?seed=7",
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
            goto_seed(page, base_url, seed)
            probe = page.evaluate(
                "(function () { try { void window.localStorage;"
                " return 'open'; } catch (e) { return 'blocked'; } })()")
            if probe != "blocked":
                raise RuntimeError("storage block not in force (probe=%r)"
                                   % probe)
            press_label(page, None, False, "Start")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("START never entered RUN")
            drive_mirror_weighings(page, None, False, seed)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("blocked-storage win never reached END")
            txt = body_text(page)
            if ("Score: %d." % exp["score"]) not in txt:
                raise RuntimeError("blocked END score absent")
            if ("Best score: %d." % exp["score"]) not in txt:
                raise RuntimeError("blocked END in-memory best absent")
            real_errs = [e for e in errs if "blocked" not in e.lower()]
            if real_errs:
                raise RuntimeError("page errors under blocked storage: "
                                   "%s" % real_errs[:3])
            if cons:
                raise RuntimeError("console errors under blocked "
                                   "storage: %s" % cons[:3])
            notes.append("blocked storage proven, full win completes "
                         "with in-memory `%s` and zero page/console "
                         "errors" % ("Best score: %d." % exp["score"]))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
        return "; ".join(notes)
    return _run_leg("persistence", body)


def leg_again_redeals(browser, base_url, deadline):
    def body():
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        try:
            page = bctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            start_run(page, None, False, base_url, 7)
            first = snap(page)
            drive_mirror_weighings(page, None, False, 7)
            if not wait_state(page, "END", 10.0):
                raise RuntimeError("replay never reached END")
            press_label(page, None, False, "Again")
            if not wait_state(page, "RUN", 10.0):
                raise RuntimeError("AGAIN never re-entered RUN")
            st2 = snap(page)
            if list(st2["weights"]) != list(first["weights"]):
                raise RuntimeError("re-deal weights %r != first %r"
                                   % (st2["weights"], first["weights"]))
            if st2["weighLeft"] != first["weighLeft"] \
                    or st2["used"] != 0 or st2["candidates"] != 120 \
                    or st2["history"]:
                raise RuntimeError("re-deal counters wrong: %r" % st2)
            # first-weighing outcome identical after re-deal
            exp = mirror_expert(7)
            wv = exp["weighings"][0]
            weigh_once(page, None, False, wv[0], wv[1],
                       want_outcome=int(wv[2]))
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("END -> AGAIN re-deals seed 7 identically (weights "
                    "%s, budget %d, first outcome %d), 0 page errors"
                    % (first["weights"], first["weighLeft"],
                       int(wv[2])))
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
            start_run(page, None, False, base_url, 7)
            pre = snap(page)
            exp = mirror_expert(7)
            wv = exp["weighings"][0]
            ag = compose_weighing(page, None, False, wv[0], wv[1])
            pre_groups = snap(page)["groups"]
            weigh_once(page, None, False, wv[0], wv[1],
                       want_outcome=int(wv[2])) if False else None
            # weigh_once composes again; stones already placed would
            # toggle off. Weigh by button only from the composed state:
            press_label(page, None, False, "WEIGH")
            time.sleep(0.25)
            mid = snap(page)
            if mid["used"] != 1:
                raise RuntimeError("control weigh did not commit")
            press_label(page, None, False, "UNDO")
            time.sleep(0.25)
            after = snap(page)
            if after["candidates"] != pre["candidates"] \
                    or after["weighLeft"] != pre["weighLeft"] \
                    or after["used"] != pre["used"] \
                    or after["history"] != pre["history"]:
                raise RuntimeError("undo did not restore counters")
            if after["groups"] != pre_groups:
                raise RuntimeError("undo groups %r != pre-weigh %r"
                                   % (after["groups"], pre_groups))
            if "Weighing taken back." not in body_text(page):
                raise RuntimeError("`Weighing taken back.` absent")
            press_label(page, None, False, "UNDO")
            time.sleep(0.25)
            final = snap(page)
            if final["used"] != 0 or final["history"] != pre["history"]:
                raise RuntimeError("second undo changed state")
            if "Nothing to take back." not in body_text(page):
                raise RuntimeError("`Nothing to take back.` absent "
                                   "after second UNDO")
            if errs:
                raise RuntimeError("page errors: %s" % errs[:3])
            return ("weigh -> UNDO restores budget %d/candidates %d/"
                    "history/groups exactly; second UNDO reads "
                    "`Nothing to take back.`, 0 page errors"
                    % (pre["weighLeft"], pre["candidates"]))
        finally:
            try:
                bctx.close()
            except Exception:
                pass
    return _run_leg("undo-leg", body)


def leg_network(browser, base_url, deadline):
    def body():
        notes = []
        exp = mirror_expert(7)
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
                drive_mirror_weighings(page, cdp, touch, 7)
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at " + label)
                txt = body_text(page)
                if ("Score: %d." % exp["score"]) not in txt:
                    raise RuntimeError("END score absent at " + label)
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
                             "with 0 post-load requests, 0 console/page "
                             "errors" % label)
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
                chrome_check(page, "TITLE " + label, need_stones=False)
                start_run(page, cdp, True, base_url, 7)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("RUN overflow %dpx at %s"
                                       % (px, label))
                chrome_check(page, "RUN " + label)
                exp = mirror_expert(7)
                wv = exp["weighings"][0]
                compose_weighing(page, cdp, True, wv[0], wv[1])
                px2, _d2 = overflow_px(page)
                if px2 != 0:
                    raise RuntimeError("RUN composed overflow %dpx at %s"
                                       % (px2, label))
                chrome_check(page, "RUN composed " + label)
                press_label(page, cdp, True, "CLEAR")
                if not wait_state(page, "RUN", 5.0):
                    raise RuntimeError("CLEAR left RUN at " + label)
                drive_mirror_weighings(page, cdp, True, 7)
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("win never reached END at " + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("END win overflow %dpx at %s"
                                       % (px, label))
                if "Order found." not in body_text(page):
                    raise RuntimeError("win heading absent at " + label)
                chrome_check(page, "END win " + label, need_stones=False)
                # lose path at the same viewport via AGAIN + repeats
                press_label(page, cdp, True, "Again")
                if not wait_state(page, "RUN", 10.0):
                    raise RuntimeError("AGAIN failed at " + label)
                # seed 7 budget is 6; repeated A vs B loses unless it
                # happens to solve (mirror decides the expectation).
                w7 = mirror_deal(7)
                exp7 = mirror_expert(7)
                _u, rem, solved = play_weighing_sequence(
                    w7, [(LOSE_LEFT, LOSE_RIGHT)] * exp7["budget"])
                for _i in range(exp7["budget"]):
                    weigh_once(page, cdp, True, list(LOSE_LEFT),
                               list(LOSE_RIGHT))
                    if snap(page)["state"] == "END":
                        break
                if not wait_state(page, "END", 10.0):
                    raise RuntimeError("lose never reached END at " + label)
                px, _d = overflow_px(page)
                if px != 0:
                    raise RuntimeError("END lose overflow %dpx" % px)
                chrome_check(page, "END lose " + label, need_stones=False)
                if errs:
                    raise RuntimeError("page errors: %s" % errs[:3])
                notes.append("%s: TITLE/RUN/RUN composed/END win/END "
                             "lose all 0px overflow, every control "
                             ">= 44px short axis unclipped (%s), "
                             "0 page errors" % (label, note))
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
    "illegal-weigh": leg_illegal_weigh,
    "keyboard-parity": leg_keyboard_parity,
    "commit-guard": leg_commit_guard,
    "persistence": leg_persistence,
    "again-redeals": leg_again_redeals,
    "undo-leg": leg_undo,
    "network": leg_network,
    "ergonomics-overflow": leg_ergonomics_overflow,
}


# --- leg: roster (grep gate over dev/*.py) ------------------------------
# Classified exceptions (named in writing): historical red-anchor bases
# (incl. the fulcrum anchor 11ac4bc findings text below with the base
# values 57/30/24/seventeen) and the FR-6 release-wave items
# (live-channel HUB_VERSION v0.76.0 + hero paragraph, discovery S7
# served-heading v0.76.0). Lines inside the red-anchor function are
# classified by their RED FINDING marker, never by position guessing.

ROSTER_FILES = ["hub-truth-proof.py", "site-smoke.py",
                "touch-parity-proof.py", "ergonomics-proof.py",
                "live-channel-proof.py", "discovery-proof.py",
                "sluice-proof.py", "stow-proof.py", "gavel-proof.py",
                "trivet-proof.py", "tint-proof.py",
                "empty-hands-proof.py", "fulcrum-proof.py"]


def _live_cache57_lines(text, fname=""):
    """Lines pinning the live cache to the retired value (expectation
    relation + cache word + the token), excluding classified
    red-anchor/history lines. This file's own gate code/docstring is
    classified (it names the retired value to hunt it), as are the
    historical red-anchor findings in every file."""
    out = []
    expect_re = re.compile(r"(==|!=|>=|<=|(?<![\w.])=(?!=)|want|expect|"
                           r"CACHE_VERSION)", re.I)
    if fname == "fulcrum-proof.py":
        return out  # own gate code names the retired value to hunt it
    for lineno, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if "cache" not in low:
            continue
        if not re.search(r"\b57\b", line):
            continue
        if not expect_re.search(line):
            continue
        if "RED FINDING" in line or "red-anchor" in low \
                or "red anchor" in low or "11ac4bc" in line:
            continue
        if "still" in low and ("57" in line):
            continue
        out.append(lineno)
    return out


def _live_17game_lines(text, fname):
    out = []
    if fname == "fulcrum-proof.py":
        return out  # own gate code names the retired count to hunt it
    for lineno, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if "RED FINDING" in line or "11ac4bc" in line:
            continue
        # live 17-game pins: expectation assignments/counts naming 17.
        if re.search(r"(GAMES_EXPECTED|EXPECTED_GAMES|EXPECTED_GAME_CARDS|"
                     r"GAME_PAGE_COUNT)\s*=\s*17\b", line):
            out.append(lineno)
            continue
        if re.search(r"!=\s*17\b", line) and ("card" in low
                                              or "game" in low):
            out.append(lineno)
            continue
        if re.search(r"\b17 games\b", low) and "seventeen" not in low \
                and "red" not in low:
            # prose counts like "all 17 games" in docstrings are live
            # roster claims only in the swept roster files.
            if fname in ROSTER_FILES and "story" not in low:
                out.append(lineno)
                continue
        if re.search(r"HERO.*[=:]?\s*.*Seventeen games", line) \
                and fname == "live-channel-proof.py":
            # FR-6 release-wave hero pin: classified, skip.
            continue
    return out


def leg_roster(devdir):
    fails = []
    scanned = 0
    cache_hits = []
    game17_hits = []
    for path in sorted(Path(devdir).glob("*.py")):
        scanned += 1
        try:
            text = path.read_text(errors="replace")
        except Exception as exc:
            fails.append("%s unreadable: %s" % (path.name, exc))
            continue
        for ln in _live_cache57_lines(text, path.name):
            cache_hits.append("%s:%d" % (path.name, ln))
        for ln in _live_17game_lines(text, path.name):
            game17_hits.append("%s:%d" % (path.name, ln))
    if cache_hits:
        fails.append("live cache-57 pins remain: %s"
                     % ", ".join(cache_hits[:12]))
    if game17_hits:
        fails.append("live 17-game pins remain: %s"
                     % ", ".join(game17_hits[:12]))
    if fails:
        record("roster", "FAIL", "; ".join(fails))
        say("CHECK roster: FAIL %s" % "; ".join(fails))
        return False
    record("roster", "PASS",
           "0 live cache-57 pins and 0 live 17-game pins across %d "
           "dev/*.py files (classified exceptions: historical "
           "red-anchor bases incl. 11ac4bc, FR-6 release-wave items)"
           % scanned)
    say("CHECK roster: PASS 0 live cache-57 / 0 live 17-game pins "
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
    if not exists("website/games/fulcrum.html"):
        findings.append(
            "RED FINDING 1/7: missing game file at base %s "
            "(website/games/fulcrum.html)" % base)
    hub = show("website/index.html")
    sluice_i = hub.find('<div class="game-name">SLUICE</div>')
    fulcrum_i = hub.find('<div class="game-name">FULCRUM</div>')
    if fulcrum_i < 0 or sluice_i < 0 or not sluice_i < fulcrum_i:
        findings.append(
            "RED FINDING 2/7: missing hub card for FULCRUM after "
            "SLUICE at base %s (no FULCRUM card in #games after SLUICE)"
            % base)
    if not exists("website/assets/game-fulcrum.png"):
        findings.append(
            "RED FINDING 3/7: missing capture at base %s "
            "(website/assets/game-fulcrum.png)" % base)
    if HERO_EIGHTEEN not in hub and HERO_SEVENTEEN in hub:
        findings.append(
            "RED FINDING 4/7: hero still seventeen at base %s (hero "
            "reads `Seventeen games, one arcade.`)" % base)
    sw = show("website/sw.js")
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw or "")
    bv = int(m.group(1)) if m else None
    if bv != 58:
        findings.append(
            "RED FINDING 5/7: CACHE_VERSION still %s at base %s (want "
            "58)" % (bv, base))
    pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw or "", re.S)
    entries = re.findall(r"'([^']+)'", pm.group(1)) if pm else []
    if not (len(entries) == 31 and "./games/fulcrum.html" in entries):
        findings.append(
            "RED FINDING 6/7: precache still %d with no "
            "'./games/fulcrum.html' entry at base %s (want 31 with "
            "fulcrum after sluice)" % (len(entries), base))
    smap = show("website/sitemap.xml")
    nlocs = len(re.findall(r"<loc>", smap or ""))
    if nlocs != 25:
        findings.append(
            "RED FINDING 7/7: sitemap still %d locs at base %s (want "
            "25)" % (nlocs, base))
    return findings


# --- main -----------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="FULCRUM proof harness "
                                 "(Story 261)")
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
                    help="balance seeds 1..2000 (default narrowed "
                         "1..500 only if needed; see module docstring)")
    args = ap.parse_args()

    t_start = time.time()
    deadline = t_start + RUN_BUDGET_S
    repo = repo_root()
    red_mode = args.red_anchor is not None
    port = args.port

    say("Story 261 FULCRUM proof harness [python: %s]" % sys.executable)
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
    else:
        selected = []

    if want_static:
        leg_static(webdir)
    if want_balance:
        seeds = range(1, 2001) if args.balance_full else range(1, 501)
        if args.leg is None and not args.balance_full:
            # full green run defaults to the full balance on this box
            # only when it fits; measured wall reported either way.
            seeds = range(1, 2001)
        leg_balance(seeds)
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
    if not wait_http(base_url + "/games/fulcrum.html"):
        say("FAIL: local server did not answer on /games/fulcrum.html")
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
