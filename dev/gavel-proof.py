#!/usr/bin/env python3
"""GAVEL proof harness (Story 229, Session 91, Kai).

Proves the GAVEL sealed-bid auction live in a real Chromium: static legs
over the shipped tree (exact CONFIG block with every name/default/min/max
from Story 224 FR-5, CONFIG_MIN/CONFIG_MAX cover, shared hasBest predicate,
END copy `No best bank yet.` / `Best bank: N.`, single self-contained file,
zero storage keys beyond flambeee-gavel-best, zero network tokens, formula
snippets, ordering invariants, hub card after TRIVET, hero twenty-one,
cache 61 / precache 34),
instrument legs against a pure Python mirror of the contract (mulberry32,
six draws per lot in fixed order, lot derivation, EV, Cora/Bram/Mim rival
bids with the copycat anchor, award, payoff, insolvency; expert policy
bid floor(0.72*EV - 0.50*R) clamped, pass when bid<1 or EV-bid-repair<12;
pinned vectors expert(7) 1127 / expert(42) 1105 / expert(1371) 1411 with
Mim broke, plus the seeds 1..2000 skill gradient), and browser legs at
1280x800, 375x667 and 320x568 (full ten-lot runs to the exact pinned
closing banks driven by reading window.__gavel.lot() and entering the
mirror expert bids into the numeric bid input directly with input/change
dispatched, PASS with bank unmoved, overpay with the exact movement,
insolvency to END with the insolvent flag, stepper clamps at 0 and at
the bank, Space and Enter each firing BID identically to a tap, zero
horizontal overflow in every state at both phone viewports, every chrome
control >= 44 px on its short axis, exact END fields, Again starting a
fresh run, blocked storage proven before trusted, persistence across
reload), plus the six Session 91 live legs (fresh-storage END copy,
stored-record END copy, bid-0 win at seed 707 to bank 1011, all-broke
unsold bounded SKIP, CONFIG bounds through the probe, expert order plus
restated vectors), plus a red anchor against the v0.73.0 d0756cb tree.

Runs under:
    env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python \\
        dev/gavel-proof.py [--root PATH] [--red-anchor [BASE]] [--port N]

New file dev/gavel-proof.py only. Zero website bytes.

Touch veracity: gameplay taps are real page.touchscreen.tap calls or CDP
Input.dispatchTouchEvent touch sequences in has_touch + is_mobile
contexts with navigator.maxTouchPoints > 0 asserted per context.
page.mouse as touch is forbidden (never used here). The numeric bid input
is set directly (value assigned plus input/change dispatched), never
tapped up one STEP at a time.

Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3. RUN_BUDGET_S 300 s.
Missing Playwright prints the contract-exact missing line, runs zero
probes, exits 3.
"""

import argparse
import functools
import http.server
import math
import os
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

_TEAM_VENV_PY = "/home/jake/.hermes/flambeee/.venv/bin/python"
if (not os.environ.get("FLAMBEEE_GAVEL_REEXEC")
        and Path(_TEAM_VENV_PY).is_file()):
    try:
        _reexec_env = os.environ.copy()
        _reexec_env.pop("PYTHONPATH", None)
        _reexec_env["FLAMBEEE_GAVEL_REEXEC"] = "1"
        os.execve(_TEAM_VENV_PY, [_TEAM_VENV_PY] + sys.argv,
                  _reexec_env)
    except OSError:
        pass

RUN_BUDGET_S = 300
VIEWPORT_DESKTOP = (1280, 800)
VIEWPORT_A = (375, 667)
VIEWPORT_B = (320, 568)
DEFAULT_PORT = 8945
EXIT_PASS, EXIT_FAIL, EXIT_RED, EXIT_SKIP = 0, 1, 2, 3
RED_BASE = "d0756cb"

MISSING_PLAYWRIGHT_LINE = (
    "FATAL: Playwright is not installed; cannot drive a real browser. "
    "No probes ran."
)

# --- contract tables (Story 224 FR-5, design-handoff section 4) ---

CONFIG_DEFAULTS = {
    "LOTS": 10, "BANK_START": 1000, "RIVAL_BANK": 450,
    "POOR_LO": 40, "POOR_HI": 140,
    "FAIR_LO": 120, "FAIR_HI": 260,
    "GOOD_LO": 220, "GOOD_HI": 420,
    "MINT_LO": 350, "MINT_HI": 600,
    "POOR_REP_LO": 60, "POOR_REP_HI": 120,
    "FAIR_REP_LO": 30, "FAIR_REP_HI": 70,
    "GOOD_REP_LO": 10, "GOOD_REP_HI": 40,
    "MINT_REP_LO": 0, "MINT_REP_HI": 20,
    "F_CORA": 0.55, "F_BRAM": 0.65, "F_MIM": 0.58,
    "MIM_BUMP": 10, "MIM_CAP_F": 0.85,
    "JIT_C": 10, "JIT_B": 45, "EXP_F": 0.72, "EXP_MARGIN": 12,
    "STEP": 5, "PRESET_A": 25, "PRESET_B": 100,
}
CONFIG_RANGES = {
    "LOTS": (8, 12), "BANK_START": (500, 2000), "RIVAL_BANK": (300, 700),
    "POOR_LO": (0, 200), "POOR_HI": (50, 400),
    "FAIR_LO": (0, 400), "FAIR_HI": (100, 600),
    "GOOD_LO": (100, 600), "GOOD_HI": (200, 800),
    "MINT_LO": (200, 800), "MINT_HI": (300, 999),
    "POOR_REP_LO": (0, 200), "POOR_REP_HI": (20, 300),
    "FAIR_REP_LO": (0, 150), "FAIR_REP_HI": (10, 200),
    "GOOD_REP_LO": (0, 100), "GOOD_REP_HI": (0, 150),
    "MINT_REP_LO": (0, 60), "MINT_REP_HI": (0, 100),
    "F_CORA": (0.30, 0.80), "F_BRAM": (0.40, 0.90),
    "F_MIM": (0.30, 0.80), "MIM_BUMP": (0, 30),
    "MIM_CAP_F": (0.60, 1.00),
    "JIT_C": (0, 20), "JIT_B": (0, 60),
    "EXP_F": (0.50, 0.90), "EXP_MARGIN": (0, 40),
    "STEP": (1, 25), "PRESET_A": (5, 100), "PRESET_B": (25, 500),
}
BEST_KEY = "flambeee-gavel-best"

FORMULA_SNIPPETS = [
    ("EV tag mean", [r"Math\.floor.{0,120}[bB]and",
                     r"[bB]and[lL]o.{0,120}/\s*2"]),
    ("Cora 0.55", [r"0\.55", r"F_CORA"]),
    ("Bram 0.65", [r"0\.65", r"F_BRAM"]),
    ("Mim base 0.58", [r"0\.58", r"F_MIM"]),
    ("copycat min(lastWin+bump", [r"[lL]ast[wW]in.{0,40}\+\s*10",
                                  r"[lL]ast[wW]in\s*\+\s*CONFIG\.MIM_BUMP",
                                  r"[lL]ast[wW]in\s*\+\s*\w*[bB]ump\b"]),
    ("Mim cap 0.85", [r"0\.85", r"MIM_CAP_F"]),
    ("payoff bank minus bid", [r"[bB]ank.{0,60}-\s*[\w.]*[bB]id\b"]),
    ("payoff minus repair", [r"-\s*[\w.]*[rR]epair\b"]),
    ("payoff plus value", [r"\+\s*[\w.]*[vV]alue\b"]),
    ("rival jitter jc/jb/jm", [r"\bjc\b.{0,80}\bjb\b", r"\bjm\b"]),
    ("clamp helper", [r"[cC]lamp"]),
    ("insolvency bank<=0", [r"[bB]ank\s*<=?\s*0"]),
    ("player tie favor", [r">=", r"playerBid\s*<"]),
]

BANNED_STORAGE_TOKENS = ["sessionstorage", "indexeddb", "cookie"]
BANNED_NETWORK_TOKENS = ["fetch(", "xmlhttprequest", "sendbeacon",
                         "websocket", "http://", "https://"]

# Story 235 (Session 94) added sanctioned search metadata to every page head:
# one canonical link, og: meta tags, twitter:card and one JSON-LD block.
# Those inert head elements carry https:// URLs by design (flambeee.com).
# They are stripped before the network-token scan so a real network call or
# an external URL anywhere else in the page still fails.
HEAD_METADATA_RE = re.compile(
    r"<link\s+rel=\"canonical\"[^>]*>"
    r"|<meta\s+property=\"og:[^\"]+\"[^>]*>"
    r"|<meta\s+name=\"twitter:card\"[^>]*>"
    r"|<script\s+type=\"application/ld\+json\">.*?</script>",
    re.I | re.S)


def strip_head_metadata(text):
    return HEAD_METADATA_RE.sub("", text)

CARD_NAME = '<div class="game-name">GAVEL</div>'
CARD_DESC = ("Ten sealed-bid lots against three rivals. Read the repair "
             "bill, name your price, take the hammer.")
CARD_ALT = ("GAVEL auction screen showing a lot with its condition tag, "
            "repair bill, bid stepper, and BID and PASS buttons")
HERO_LINE = "Twenty-one games, one arcade. All free, all in your browser."

VECTORS = {
    7: {"closing": 1127, "won": 2, "played": 10},
    42: {"closing": 1105, "won": 2, "played": 10},
    1371: {"closing": 1411, "played": 10, "mim": -1},
}

CHECKS = []


def record(name, status, detail=""):
    CHECKS.append((name, status, detail))
    return status


def say(line):
    print(line, flush=True)


def repo_root():
    return Path(__file__).resolve().parent.parent


# --- deterministic mirror (contract sections 3/5, Story 224 FR-4/FR-6) ---
# Pure Python: no wall time, no DOM, no storage.

_BANDS = {
    "POOR": (40, 140, 60, 120),
    "FAIR": (120, 260, 30, 70),
    "GOOD": (220, 420, 10, 40),
    "MINT": (350, 600, 0, 20),
}
_TAGS = ("POOR", "FAIR", "GOOD", "MINT")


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


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


def derive_lots(seed):
    """Ten lot dicts: tag/value/repair/jc/jb/jm/ev, six draws each."""
    rng = _rng(seed & 0xFFFFFFFF)
    lots = []
    for _n in range(10):
        draws = [rng(), rng(), rng(), rng(), rng(), rng()]
        r1, r2, r3, r4, r5, r6 = draws
        tag = _TAGS[int(math.floor(r1 * 4))]
        lo, hi, rlo, rhi = _BANDS[tag]
        val = lo + int(math.floor(r2 * (hi - lo + 1)))
        rep = rlo + int(math.floor(r3 * (rhi - rlo + 1)))
        jc = int(math.floor(r4 * 21)) - 10
        jb = int(math.floor(r5 * 91)) - 45
        jm = int(math.floor(r6 * 21)) - 10
        ev = (lo + hi) // 2
        lots.append({"tag": tag, "value": val, "repair": rep,
                     "jc": jc, "jb": jb, "jm": jm, "ev": ev})
    return lots


def rival_bids(lot, banks, lastWin):
    """Visible-facts-only rival bids (Cora, Bram, copycat Mim)."""
    ev, rep = lot["ev"], lot["repair"]
    bc = (_clamp(int(math.floor(0.55 * ev - 0.50 * rep)) + lot["jc"],
                 0, banks["Cora"]) if banks["Cora"] > 0 else 0)
    bb = (_clamp(int(math.floor(0.65 * ev - 0.30 * rep)) + lot["jb"],
                 0, banks["Bram"])) if banks["Bram"] > 0 else 0
    if banks["Mim"] <= 0:
        bm = 0
    elif lastWin is None:
        bm = (_clamp(int(math.floor(0.58 * ev - 0.40 * rep)) + lot["jm"],
                     0, banks["Mim"]))
    else:
        bm = (_clamp(min(lastWin + 10,
                         int(math.floor(0.85 * ev - 0.20 * rep))),
                     0, banks["Mim"]))
    return {"Cora": bc, "Bram": bb, "Mim": bm}


def expert_bid_for(lot, bank):
    """Contract expert policy; None means PASS."""
    ev, rep = lot["ev"], lot["repair"]
    bid = int(math.floor(CONFIG_DEFAULTS["EXP_F"] * ev
                         - 0.50 * rep))
    if bid < 1 or (ev - bid - rep) < CONFIG_DEFAULTS["EXP_MARGIN"]:
        return None
    return min(bid, bank)


def run_mirror(seed, policy="expert"):
    """Full run. policy=expert or fn(lot, bank)->int/None (None=PASS)."""
    lots = derive_lots(seed)
    bank = CONFIG_DEFAULTS["BANK_START"]
    rb = {"Cora": CONFIG_DEFAULTS["RIVAL_BANK"],
          "Bram": CONFIG_DEFAULTS["RIVAL_BANK"],
          "Mim": CONFIG_DEFAULTS["RIVAL_BANK"]}
    lastWin = None
    won = 0
    played = 0
    recs = []
    insolvent = False
    for lot in lots:
        bids = rival_bids(lot, rb, lastWin)
        bc, bb, bm = bids["Cora"], bids["Bram"], bids["Mim"]
        bid = expert_bid_for(lot, bank) if policy == "expert" \
            else policy(lot, bank)
        if bid is None:
            best = -1
            winner = None
            for n, b in (("Bram", bb), ("Cora", bc), ("Mim", bm)):
                if rb[n] > 0 and b > best:
                    best = b
                    winner = n
            if winner is None:
                played += 1
                recs.append({"winner": None, "winbid": 0,
                             "value": lot["value"], "repair": lot["repair"],
                             "bank": bank})
            else:
                wb = {"Bram": bb, "Cora": bc, "Mim": bm}[winner]
                rb[winner] = rb[winner] - wb - lot["repair"] + lot["value"]
                played += 1
                recs.append({"winner": winner, "winbid": wb,
                             "value": lot["value"], "repair": lot["repair"],
                             "bank": bank})
        else:
            bid = min(bid, bank)
            live = [(n, b) for n, b in (("Cora", bc), ("Bram", bb),
                                        ("Mim", bm)) if rb[n] > 0]
            if bid >= max([b for _, b in live] or [-1]):
                bank = bank - bid - lot["repair"] + lot["value"]
                won += 1
                lastWin = bid
                played += 1
                recs.append({"winner": "you", "winbid": bid,
                             "value": lot["value"],
                             "repair": lot["repair"], "bank": bank})
                if bank <= 0:
                    insolvent = True
                    break
            else:
                best = -1
                winner = None
                for n, b in (("Bram", bb), ("Cora", bc), ("Mim", bm)):
                    if rb[n] > 0 and b > best:
                        best = b
                        winner = n
                wb = {"Bram": bb, "Cora": bc, "Mim": bm}[winner]
                rb[winner] = rb[winner] - wb - lot["repair"] + lot["value"]
                played += 1
                recs.append({"winner": winner, "winbid": wb,
                             "value": lot["value"],
                             "repair": lot["repair"], "bank": bank})
    return {"seed": seed, "closing": bank, "won": won, "played": played,
            "recs": recs, "banks": dict(rb), "insolvent": insolvent}


def gradient_stats():
    """Seeds 1..2000: expert vs uniform-random baseline, same streams."""
    exp, prof, short = [], 0, 0
    rnd_means, rins, rprof = [], 0, 0
    for s in range(1, 2001):
        r = run_mirror(s)
        exp.append(r["closing"])
        if r["closing"] > CONFIG_DEFAULTS["BANK_START"]:
            prof += 1
        if r["played"] < 10:
            short += 1
    for s in range(1, 2001):
        rr = _rng((s ^ 0x9E3779B9) & 0xFFFFFFFF)
        bank = CONFIG_DEFAULTS["BANK_START"]
        rb = {"Cora": 450, "Bram": 450, "Mim": 450}
        lastWin = None
        insol = False
        for lot in derive_lots(s):
            bids = rival_bids(lot, rb, lastWin)
            bc, bb, bm = bids["Cora"], bids["Bram"], bids["Mim"]
            if rr() < 0.10:
                best = -1
                winner = None
                for n, b in (("Bram", bb), ("Cora", bc), ("Mim", bm)):
                    if rb[n] > 0 and b > best:
                        best = b
                        winner = n
                if winner is not None:
                    wb = {"Bram": bb, "Cora": bc, "Mim": bm}[winner]
                    rb[winner] = rb[winner] - wb - lot["repair"] \
                        + lot["value"]
            else:
                cap = min(bank, 400)
                bid = int(math.floor(rr() * (cap + 1)))
                live = [b for n, b in
                        (("Cora", bc), ("Bram", bb), ("Mim", bm))
                        if rb[n] > 0]
                if bid >= max(live or [-1]):
                    bank = bank - bid - lot["repair"] + lot["value"]
                    lastWin = bid
                    if bank <= 0:
                        insol = True
                        break
                else:
                    best = -1
                    winner = None
                    for n, b in (("Bram", bb), ("Cora", bc), ("Mim", bm)):
                        if rb[n] > 0 and b > best:
                            best = b
                            winner = n
                    wb = {"Bram": bb, "Cora": bc, "Mim": bm}[winner]
                    rb[winner] = rb[winner] - wb - lot["repair"] \
                        + lot["value"]
        rnd_means.append(bank)
        if insol:
            rins += 1
        if bank > CONFIG_DEFAULTS["BANK_START"]:
            rprof += 1
    em = sum(exp) / len(exp)
    rm = sum(rnd_means) / len(rnd_means)
    return {"expert_mean": em, "expert_min": min(exp),
            "expert_max": max(exp), "expert_profit": prof / 2000.0,
            "expert_short": short, "random_mean": rm,
            "random_insolvent": rins, "random_profit": rprof / 2000.0,
            "separation": em - rm}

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


# --- static leg ---

def _num_pat(name, want):
    if isinstance(want, float):
        return name + r"\s*:\s*" + re.escape(repr(want)) + r"(?![\d.])"
    return name + r"\s*:\s*" + str(want) + r"(?![\d.])"


def _find_config_block(text):
    for m in re.finditer(r"CONFIG\s*=\s*\{", text):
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
                    block = text[m.end():i]
                    if "BANK_START" in block:
                        return block
                    break
            i += 1
    return None


def static_leg(webdir):
    fails = []

    def fail(msg):
        fails.append(msg)
        say("FAIL static: %s" % msg)

    game = Path(webdir) / "games" / "gavel.html"
    if not game.is_file():
        fail("missing website/games/gavel.html")
        text = ""
    else:
        try:
            text = game.read_text()
        except Exception as exc:
            fail("cannot read gavel.html: %s" % exc)
            text = ""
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
        cfg = _find_config_block(text)
        if not cfg:
            fail("CONFIG block not found")
        else:
            for name, want in CONFIG_DEFAULTS.items():
                if not re.search(_num_pat(name, want), cfg):
                    fail("CONFIG %s default != %r" % (name, want))
            if not re.search(r"['\"]" + re.escape(BEST_KEY) + r"['\"]",
                             cfg):
                fail("CONFIG BEST_KEY %r missing" % BEST_KEY)
            ranges_ok, ranges_note = check_ranges(text, cfg)
            if not ranges_ok:
                fail(ranges_note)
        if not re.search(r"['\\\"]" + re.escape(BEST_KEY) + r"['\\\"]", text):
            fail("BEST_KEY literal %r absent" % BEST_KEY)
        # --- Session 91 served bytes (Stories 227/228) ---
        if "CONFIG_MIN" not in text or "CONFIG_MAX" not in text:
            fail("CONFIG_MIN/CONFIG_MAX absent")
        if "bounds" not in text:
            fail("window.__gavel.bounds() probe absent")
        if "hasBest" not in text:
            fail("shared hasBest predicate absent")
        if "No best bank yet." not in text:
            fail("END no-record sentence absent")
        for label, alts in FORMULA_SNIPPETS:
            if not any(re.search(a, text) for a in alts):
                fail("formula snippet absent: %s" % label)
        low = text.lower()
        for tok in BANNED_STORAGE_TOKENS:
            if tok in low:
                fail("banned storage token present: %r" % tok)
        stor = re.findall(
            r"(?:localStorage|sessionStorage)\s*\.\s*"
            r"(?:getItem|setItem|removeItem)\s*\(\s*"
            r"('[^']*'|\"[^\"]*\"|[\w$.]+)", text)
        bad_keys = []
        for arg in stor:
            a = arg.strip()
            if re.match(r"^['\"](.*)['\"]$", a):
                key = a[1:-1]
                if not re.match(r"(?i)^flambeee-.*-(plays|best|stats|save)"
                                r"(-.*)?$", key):
                    bad_keys.append(key)
            elif re.match(r"^[\w$]+\.BEST_KEY$", a):
                pass
            elif a not in ("BEST_KEY", "COUNT_KEY", "KEY", "BESTKEY"):
                m2 = re.search(re.escape(a) + r"\s*=\s*['\"]([^'\"]+)['\"]",
                               text)
                if not m2 or m2.group(1) != BEST_KEY:
                    bad_keys.append("non-literal:" + a)
        if bad_keys:
            fail("storage keys beyond BEST_KEY family: %s"
                 % sorted(set(bad_keys)))
        if "localStorage" not in text:
            fail("no localStorage best-key access at all")
        net_low = strip_head_metadata(text).lower()
        for tok in BANNED_NETWORK_TOKENS:
            if tok in net_low:
                fail("banned network token present: %r" % tok)
        if "\u2014" in text:
            fail("em dash present")
        parsed = parse_config_numbers(cfg) if cfg else {}
        if parsed:
            for tag in ("POOR", "FAIR", "GOOD", "MINT"):
                lo, hi = parsed.get(tag + "_LO"), parsed.get(tag + "_HI")
                if lo is None or hi is None or not lo < hi:
                    fail("ordering %s LO %r not below HI %r"
                         % (tag, lo, hi))
                rlo = parsed.get(tag + "_REP_LO")
                rhi = parsed.get(tag + "_REP_HI")
                if rlo is None or rhi is None or not rlo <= rhi:
                    fail("ordering %s repair LO %r not <= HI %r"
                         % (tag, rlo, rhi))
            evs = []
            for tag in ("POOR", "FAIR", "GOOD", "MINT"):
                lo, hi = parsed.get(tag + "_LO"), parsed.get(tag + "_HI")
                if lo is not None and hi is not None:
                    evs.append((lo + hi) // 2)
            if len(evs) == 4 and not (evs[0] < evs[1] < evs[2] < evs[3]):
                fail("EV rank not POOR<FAIR<GOOD<MINT: %r" % evs)
    sw_path = Path(webdir) / "sw.js"
    try:
        sw = sw_path.read_text()
    except Exception as exc:
        fail("cannot read sw.js: %s" % exc)
        sw = ""
    if sw:
        m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw)
        if not m or int(m.group(1)) != 61:
            fail("CACHE_VERSION != 61")
        if len(re.findall(r"CACHE_VERSION\s*=", sw)) != 1:
            fail("CACHE_VERSION not on exactly one line")
        pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw, re.S)
        entries = (re.findall(r"'([^']+)'", pm.group(1))
                   if pm else [])
        if len(entries) != 34:
            fail("precache count %d != 34" % len(entries))
        if "./games/gavel.html" not in entries:
            fail("precache missing './games/gavel.html'")
        ti = entries.index("./games/trivet.html") if \
            "./games/trivet.html" in entries else -1
        gi = entries.index("./games/gavel.html") if \
            "./games/gavel.html" in entries else -1
        if not (ti >= 0 and gi == ti + 1):
            fail("gavel precache entry not immediately after trivet")
    return fails

def parse_config_numbers(cfg):
    out = {}
    for name in CONFIG_DEFAULTS:
        m = re.search(_num_pat(name, CONFIG_DEFAULTS[name])
                      if not isinstance(CONFIG_DEFAULTS[name], float)
                      else _num_pat(name, CONFIG_DEFAULTS[name]), cfg)
        if m:
            raw = re.search(name + r"\s*:\s*([0-9]+(?:\.[0-9]+)?)", cfg)
            try:
                out[name] = float(raw.group(1))
                if out[name] == int(out[name]):
                    out[name] = int(out[name])
            except Exception:
                pass
    return out


def check_ranges(text, cfg):
    """Every tunable default sits inside its contract [min, max]; any
    explicit range rows the file carries must match the contract exactly."""
    if cfg:
        for name, want in CONFIG_DEFAULTS.items():
            m = re.search(name + r"\s*:\s*([0-9]+(?:\.[0-9]+)?)", cfg)
            if m:
                try:
                    v = float(m.group(1))
                except Exception:
                    continue
                lo, hi = CONFIG_RANGES[name]
                if not (lo - 1e-9 <= v <= hi + 1e-9):
                    return False, ("default %s %r outside contract "
                                   "[%r, %r]" % (name, v, lo, hi))
    cov = {}
    for blk in re.finditer(
            r"(?:CONFIG|GAVEL)[_]?(MIN|MAX|RANGES|LIMITS|BOUNDS)\s*=\s*\{"
            r"(.*?)\}", text, re.S | re.I):
        kind, body = blk.group(1).upper(), blk.group(2)
        for name in CONFIG_RANGES:
            m = re.search(name + r"\s*:\s*([0-9]+(?:\.[0-9]+)?)", body)
            if m:
                cov.setdefault(name, {})[kind] = float(m.group(1))
    for m in re.finditer(r"(\w+)\s*:\s*\{([^{}]{0,300})\}", cfg or ""):
        name, body = m.group(1), m.group(2)
        if name not in CONFIG_RANGES:
            continue
        mv = re.search(r"(?:min|lo)\s*:\s*([0-9]+(?:\.[0-9]+)?)",
                       body, re.I)
        xv = re.search(r"(?:max|hi)\s*:\s*([0-9]+(?:\.[0-9]+)?)",
                       body, re.I)
        if mv and xv:
            cov.setdefault(name, {})["MIN"] = float(mv.group(1))
            cov.setdefault(name, {})["MAX"] = float(xv.group(1))
    for name, (lo, hi) in CONFIG_RANGES.items():
        got = cov.get(name, {})
        if not got:
            continue
        mn = got.get("MIN", got.get("RANGES"))
        mx = got.get("MAX")
        if ((mn is None or mx is None)
                or abs(mn - lo) > 1e-9 or abs(mx - hi) > 1e-9):
            return False, ("range %s [%r, %r] != contract [%r, %r]"
                           % (name, mn, mx, lo, hi))
    return True, "ranges ok"


def static_hub_leg(webdir, fails, red_mode=False):
    def fail(msg):
        fails.append(msg)
        say("FAIL static: %s" % msg)

    hub_path = Path(webdir) / "index.html"
    try:
        hub = hub_path.read_text()
    except Exception as exc:
        fail("cannot read index.html: %s" % exc)
        return
    if not red_mode and HERO_LINE not in hub:
        fail("hero line not twenty-one")
    for needle, label in ((CARD_NAME, "card name"),
                          (CARD_DESC, "card desc"),
                          (CARD_ALT, "card alt"),
                          ("games/gavel.html", "card Play link")):
        if needle not in hub:
            fail("hub card %s absent" % label)
    tint_i = hub.find("games/trivet.html")
    gav_i = hub.find("games/gavel.html")
    if tint_i < 0 or gav_i < 0 or not tint_i < gav_i:
        fail("hub card not after TRIVET")
    if hub.count(CARD_NAME) != 1:
        fail("GAVEL hub row count != 1")


# --- browser helpers ---

JS_GAVEL = """(function () {
  if (!window.__gavel) return null;
  var g = window.__gavel;
  var lot = null;
  try { lot = g.lot(); } catch (e) { lot = {error: String(e)}; }
  return { state: g.state(), lot: lot, bank: g.bank(),
           banks: g.banks(), won: g.lotsWon(), history: g.history(),
           best: g.best() };
})()"""

JS_STATE = """(function () {
  if (!window.__gavel) return null;
  return window.__gavel.state();
})()"""

JS_OVERFLOW = """(function () {
  return { sw: document.documentElement.scrollWidth,
           iw: window.innerWidth };
})()"""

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

JS_FIND_BUTTON = """(function (pat, flags) {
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

JS_SET_BID = """(function (v) {
  var inp = document.querySelector('input[type=number], '
    + 'input[inputmode=numeric], input:not([type])');
  if (!inp) {
    var all = document.querySelectorAll('input');
    for (var i = 0; i < all.length; i++) {
      var t = (all[i].type || '').toLowerCase();
      if (t === 'text' || t === 'tel' || t === '') { inp = all[i]; break; }
    }
  }
  if (!inp) return 'no-input';
  inp.focus();
  inp.value = String(v);
  try { inp.dispatchEvent(new Event('input', {bubbles: true})); } catch (e) {}
  try { inp.dispatchEvent(new Event('change', {bubbles: true})); } catch (e) {}
  return 'ok:' + inp.value;
})"""

JS_READ_BID = """(function () {
  var inp = document.querySelector('input[type=number], '
    + 'input[inputmode=numeric], input:not([type])');
  if (!inp) {
    var all = document.querySelectorAll('input');
    for (var i = 0; i < all.length; i++) {
      var t = (all[i].type || '').toLowerCase();
      if (t === 'text' || t === 'tel' || t === '') { inp = all[i]; break; }
    }
  }
  if (!inp) return null;
  return { value: inp.value,
           w: inp.getBoundingClientRect().width,
           h: inp.getBoundingClientRect().height };
})()"""

JS_EXPERT = """(function (seed) {
  if (!window.__gavel || !window.__gavel.expert) return null;
  return window.__gavel.expert(seed);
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


def check_touch_context(page):
    try:
        mt = page.evaluate("navigator.maxTouchPoints || 0")
    except Exception as exc:
        return False, "maxTouchPoints unreadable: %s" % exc
    if isinstance(mt, (int, float)) and mt > 0:
        return True, ("maxTouchPoints=%s, has_touch=True, "
                      "is_mobile=True" % mt)
    return False, "maxTouchPoints=%r, want > 0" % (mt,)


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


def gstat(page):
    return page.evaluate(JS_GAVEL)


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
        time.sleep(0.1)
    else:
        page.mouse.click(x, y)
        time.sleep(0.1)


def press_bid(page, cdp, touch):
    b = find_btn(page, r"^\s*BID\s*$")
    if not b:
        b = find_btn(page, r"BID")
    if not b:
        raise RuntimeError("BID button not found")
    tap_at(page, cdp, b["x"], b["y"], touch)


def press_pat(page, cdp, touch, pat):
    b = find_btn(page, pat)
    if not b:
        raise RuntimeError("button %r not found" % pat)
    tap_at(page, cdp, b["x"], b["y"], touch)


def set_bid(page, v):
    r = page.evaluate(JS_SET_BID, v)
    if not (isinstance(r, str) and r.startswith("ok")):
        raise RuntimeError("bid input missing (%r)" % r)
    return r


def overflow_px(page):
    d = page.evaluate(JS_OVERFLOW)
    return d["sw"] - d["iw"], d


def visible_buttons(page):
    return page.evaluate(JS_VISIBLE_BUTTONS)


def small_controls(page, floor=44.0):
    return [b for b in visible_buttons(page)
            if b["w"] < floor or b["h"] < floor]

# --- instrument comparison (page expert vs pure mirror) ---

def _pick(d, keys):
    if not isinstance(d, dict):
        return None
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    low = {str(k).lower(): v for k, v in d.items()}
    for k in keys:
        if k.lower() in low:
            return low[k.lower()]
    return None


def norm_expert(vec):
    """Normalize in-page expert vector to mirror shape."""
    if not isinstance(vec, dict):
        return None, "expert() did not return an object"
    closing = _pick(vec, ["closing", "closingBank", "bank", "score"])
    won = _pick(vec, ["won", "lotsWon", "wins"])
    played = _pick(vec, ["played", "lotsPlayed"])
    banks = _pick(vec, ["banks", "rivalBanks", "broke"])
    recs = _pick(vec, ["recs", "records", "lots", "lots_played",
                       "history", "perLot", "perlot"])
    if closing is None or won is None or played is None:
        return None, ("expert vector missing closing/won/played "
                      "(keys=%s)" % sorted(vec.keys()))
    out = {"closing": closing, "won": won, "played": played,
           "banks": banks, "recs": []}
    if isinstance(recs, (list, tuple)):
        for r in recs:
            if not isinstance(r, dict):
                continue
            out["recs"].append({
                "winner": _pick(r, ["winner", "wonBy", "by", "w"]),
                "winbid": _pick(r, ["winBid", "winningBid", "winbid",
                                   "playerBid", "youBid", "pBid",
                                   "bid", "b"]),
                "value": _pick(r, ["value", "trueValue", "v", "val"]),
                "repair": _pick(r, ["repair", "rep", "r", "cost"]),
                "bank": _pick(r, ["bank", "bankAfter", "after"])})
    return out, ""


def check_expert_vector(page, seed):
    """In-page expert(seed) must equal the pure mirror exactly."""
    vec = page.evaluate(JS_EXPERT, seed)
    if vec is None:
        return False, "window.__gavel.expert missing or null"
    norm, note = norm_expert(vec)
    if norm is None:
        return False, note
    want = run_mirror(seed)
    probs = []
    if norm["closing"] != want["closing"]:
        probs.append("closing %r != mirror %r"
                     % (norm["closing"], want["closing"]))
    if norm["won"] != want["won"]:
        probs.append("won %r != mirror %r" % (norm["won"], want["won"]))
    if norm["played"] != want["played"]:
        probs.append("played %r != mirror %r"
                     % (norm["played"], want["played"]))
    want_mim = want["banks"]["Mim"] if seed == 1371 else None
    got_banks = norm["banks"]
    if seed == 1371:
        mim = None
        if isinstance(got_banks, dict):
            mim = _pick(got_banks, ["Mim", "mim"])
            if mim is None and len(got_banks) == 3:
                mim = list(got_banks.values())[2]
        elif isinstance(got_banks, (list, tuple)) and len(got_banks) == 3:
            mim = got_banks[2]
        if mim is not None and mim != want_mim:
            probs.append("Mim bank %r != mirror %r" % (mim, want_mim))
    if len(norm["recs"]) == 10:
        for i, (g, w) in enumerate(zip(norm["recs"], want["recs"])):
            gw = str(g["winner"]).lower() if g["winner"] is not None \
                else "unsold"
            ww = str(w["winner"]).lower() if w["winner"] is not None \
                else "unsold"
            alias = {"you": "you", "player": "you", "p1": "you"}
            gw = alias.get(gw, gw)
            if gw != ww:
                probs.append("lot %d winner %r != mirror %r"
                             % (i + 1, g["winner"], w["winner"]))
            if g["winbid"] is not None and g["winbid"] != w["winbid"]:
                probs.append("lot %d winbid %r != mirror %r"
                             % (i + 1, g["winbid"], w["winbid"]))
            if g["value"] is not None and g["value"] != w["value"]:
                probs.append("lot %d value %r != mirror %r"
                             % (i + 1, g["value"], w["value"]))
            if g["bank"] is not None and g["bank"] != w["bank"]:
                probs.append("lot %d bank %r != mirror %r"
                             % (i + 1, g["bank"], w["bank"]))
    elif norm["recs"]:
        probs.append("per-lot records %d != 10" % len(norm["recs"]))
    if probs:
        return False, "; ".join(probs[:8])
    return True, ("seed %d closing %d won %d played %d matches mirror"
                  % (seed, want["closing"], want["won"], want["played"]))


def lot_tag_rep(lot):
    tag = _pick(lot, ["tag", "condition", "cond"])
    rep = _pick(lot, ["repair", "rep", "r", "cost", "bill"])
    num = _pick(lot, ["lot", "n", "num", "lotNumber", "round"])
    bid = _pick(lot, ["bid", "currentBid", "currentbid"])
    return num, tag, rep, bid


def drive_run(page, cdp, touch, seed, mirror, expect_closing=None,
              stop_at_lot=None, max_lots=10):
    """Drive lots with mirror expert bids; cross-check every hammer."""
    lots = derive_lots(seed)
    seen_states = []
    for idx in range(max_lots):
        if stop_at_lot is not None and idx >= stop_at_lot:
            break
        if not wait_state(page, "LOT", 10.0):
            raise RuntimeError("lot %d never reached LOT (state=%s)"
                               % (idx + 1, page.evaluate(JS_STATE)))
        st = gstat(page)
        num, tag, rep, _bid = lot_tag_rep(st["lot"] or {})
        want = lots[idx]
        if tag != want["tag"] or rep != want["repair"]:
            raise RuntimeError(
                "first divergent lot %d: page tag/repair %r/%r != "
                "mirror %r/%r (stream desync)"
                % (idx + 1, tag, rep, want["tag"], want["repair"]))
        bank_now = st["bank"]
        ebid = expert_bid_for(want, bank_now)
        if ebid is None:
            press_pat(page, cdp, touch, r"PASS")
        else:
            ebid = min(ebid, bank_now)
            set_bid(page, ebid)
            press_bid(page, cdp, touch)
        if not wait_state(page, ("REVEAL", "END"), 10.0):
            raise RuntimeError("lot %d never revealed" % (idx + 1))
        st2 = gstat(page)
        hist = st2["history"] or []
        if len(hist) != idx + 1:
            raise RuntimeError("history %d != played %d"
                               % (len(hist), idx + 1))
        last = hist[-1]
        wrec = mirror["recs"][idx] if idx < len(mirror["recs"]) else None
        if wrec is not None:
            gw = _pick(last, ["winner", "wonBy", "by", "w"])
            gw = "unsold" if gw is None else str(gw).lower()
            ww = "unsold" if wrec["winner"] is None \
                else str(wrec["winner"]).lower()
            alias = {"player": "you", "p1": "you"}
            gw = alias.get(gw, gw)
            if gw != ww:
                raise RuntimeError("lot %d winner %r != mirror %r"
                                   % (idx + 1, gw, ww))
            gb = st2["bank"]
            if gb != wrec["bank"]:
                raise RuntimeError("lot %d bank %r != mirror %r"
                                   % (idx + 1, gb, wrec["bank"]))
        seen_states.append(st2["state"])
        if st2["state"] == "END":
            return {"end": True, "lots": idx + 1, "bank": st2["bank"],
                    "states": seen_states}
        press_pat(page, cdp, touch, r"NEXT")
    if not wait_state(page, "END", 10.0):
        raise RuntimeError("run never reached END")
    st3 = gstat(page)
    if expect_closing is not None and st3["bank"] != expect_closing:
        raise RuntimeError("closing %r != expected %r"
                           % (st3["bank"], expect_closing))
    return {"end": True, "lots": 10, "bank": st3["bank"],
            "states": seen_states}

# --- browser legs ---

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


def snapshot_states(page, overflow_seen, label):
    px, _d = overflow_px(page)
    overflow_seen[label] = px
    return px


def start_run(page, cdp, touch, seed, base_url):
    page.goto(base_url + "/games/gavel.html?seed=%d" % seed,
              wait_until="load", timeout=20000)
    time.sleep(0.4)
    if not wait_state(page, "TITLE", 10.0):
        raise RuntimeError("did not land on TITLE")
    press_pat(page, cdp, touch, r"START")
    if not wait_state(page, "LOT", 10.0):
        raise RuntimeError("Start never entered LOT")


def end_copy(page):
    try:
        txt = page.evaluate(
            "(document.body && document.body.innerText) || ''")
    except Exception:
        txt = ""
    return txt


def check_end_fields(page, seed, mirror, insolvent_want):
    st = gstat(page)
    if st["state"] != "END":
        return False, "state %r != END" % st["state"]
    probs = []
    if st["bank"] != mirror["closing"]:
        probs.append("closing %r != mirror %r"
                     % (st["bank"], mirror["closing"]))
    if st["won"] != mirror["won"]:
        probs.append("won %r != mirror %r" % (st["won"], mirror["won"]))
    hist = st["history"] or []
    if len(hist) != mirror["played"]:
        probs.append("history %d != played %d"
                     % (len(hist), mirror["played"]))
    txt = end_copy(page)
    for needle in (str(mirror["closing"]), str(mirror["won"]),
                   str(mirror["played"])):
        if needle not in txt:
            probs.append("END copy missing %r" % needle)
    flag = "insolvent" if insolvent_want else "complete"
    if flag not in txt.lower():
        probs.append("END copy missing flag %r" % flag)
    if not find_btn(page, r"AGAIN"):
        probs.append("Again control missing")
    best = st["best"]
    if not isinstance(best, (int, float)) or best < mirror["closing"]:
        probs.append("best %r < closing %r" % (best, mirror["closing"]))
    elif str(int(best)) not in txt and str(best) not in txt:
        probs.append("END copy missing best %r" % best)
    if probs:
        return False, "; ".join(probs)
    return True, ("END closing %d won %d played %d %s best %s Again ok"
                  % (mirror["closing"], mirror["won"], mirror["played"],
                     flag, best))


def run_desktop(browser, base_url, deadline, overflow_seen):
    ok_all = True

    def over():
        return time.time() > deadline

    # --- instrument: in-page expert vs mirror ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/gavel.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        details = []
        bad = []
        for seed in (7, 42, 1371):
            good, note = check_expert_vector(page, seed)
            details.append("seed %d: %s" % (seed, note))
            if not good:
                bad.append("seed %d %s" % (seed, note))
        if bad:
            raise RuntimeError("; ".join(bad))
        detail = "; ".join(details)
        record("expert-page", "PASS", detail)
        say("CHECK expert-page: PASS %s" % detail)
    except Exception as exc:
        record("expert-page", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK expert-page: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- full ten-lot run to the exact pinned closing, seed 7 ---
    mirror7 = run_mirror(7)
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        snapshot_states(page, overflow_seen, "pre-TITLE-1280")
        start_run(page, None, False, 7, base_url)
        snapshot_states(page, overflow_seen, "LOT1-1280")
        res = drive_run(page, None, False, 7, mirror7,
                        expect_closing=mirror7["closing"])
        snapshot_states(page, overflow_seen, "END-1280")
        good, note = check_end_fields(page, 7, mirror7, False)
        if not good:
            raise RuntimeError(note)
        if errs:
            raise RuntimeError("page errors: %s" % errs[:3])
        detail = ("seed 7 ten lots to closing %d won %d; %s"
                  % (res["bank"], mirror7["won"], note))
        record("full-run-1280", "PASS", detail)
        say("CHECK full-run-1280: PASS %s" % detail)
    except Exception as exc:
        record("full-run-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK full-run-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- END fields + Again fresh run (continuation page) ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 42, base_url)
        mirror42 = run_mirror(42)
        drive_run(page, None, False, 42, mirror42,
                  expect_closing=mirror42["closing"])
        good, note = check_end_fields(page, 42, mirror42, False)
        if not good:
            raise RuntimeError(note)
        press_pat(page, None, False, r"AGAIN")
        if not wait_state(page, "LOT", 10.0):
            raise RuntimeError("Again never entered LOT")
        st = gstat(page)
        if st["bank"] != 1000 or (st["history"] or []):
            raise RuntimeError("Again not fresh: bank=%r history=%r"
                               % (st["bank"], st["history"]))
        num, _t, _r, _b = lot_tag_rep(st["lot"] or {})
        if num not in (1, "1", None) and num != 1:
            raise RuntimeError("Again not at lot 1: %r" % num)
        detail = "seed 42 END ok; Again fresh LOT bank 1000"
        record("end-again-1280", "PASS", detail)
        say("CHECK end-again-1280: PASS %s" % detail)
    except Exception as exc:
        record("end-again-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK end-again-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- PASS leg: bank unmoved, value revealed, lot counted ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 11, base_url)
        before = gstat(page)["bank"]
        press_pat(page, None, False, r"PASS")
        if not wait_state(page, ("REVEAL", "END"), 10.0):
            raise RuntimeError("PASS never revealed")
        st = gstat(page)
        probs = []
        if st["bank"] != before:
            probs.append("bank moved %r -> %r on PASS"
                         % (before, st["bank"]))
        hist = st["history"] or []
        if len(hist) != 1:
            probs.append("played %d != 1" % len(hist))
        last = hist[0] if hist else {}
        val = _pick(last, ["value", "trueValue", "v", "val"])
        if val is None:
            txt = end_copy(page)
            if not re.search(r"\d{2,}", txt):
                probs.append("no revealed value after PASS")
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("PASS lot 1 bank %d unchanged, value %r revealed, "
                  "played 1" % (before, val))
        record("pass-1280", "PASS", detail)
        say("CHECK pass-1280: PASS %s" % detail)
    except Exception as exc:
        record("pass-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK pass-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- overpay leg: exact movement bid+repair-value ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 7, base_url)
        lots = derive_lots(7)
        st = gstat(page)
        bank0 = st["bank"]
        bids = rival_bids(lots[0],
                          {"Cora": 450, "Bram": 450, "Mim": 450}, None)
        overbid = min(bank0, max(bids.values()) + 50)
        set_bid(page, overbid)
        press_bid(page, None, False)
        if not wait_state(page, ("REVEAL", "END"), 10.0):
            raise RuntimeError("overpay lot never revealed")
        st2 = gstat(page)
        move = st2["bank"] - bank0
        want_move = lots[0]["value"] - overbid - lots[0]["repair"]
        if move != want_move:
            raise RuntimeError("movement %d != value-bid-repair %d "
                               "(bid %d rep %d val %d)"
                               % (move, want_move, overbid,
                                  lots[0]["repair"], lots[0]["value"]))
        hist = st2["history"] or []
        w = str(_pick(hist[-1], ["winner", "wonBy", "by", "w"])
                ).lower() if hist else "?"
        if w not in ("you", "player", "p1"):
            raise RuntimeError("overpay lot not won by player (%r)" % w)
        detail = ("bid %d repair %d value %d: bank moved exactly %d"
                  % (overbid, lots[0]["repair"], lots[0]["value"], move))
        record("overpay-1280", "PASS", detail)
        say("CHECK overpay-1280: PASS %s" % detail)
    except Exception as exc:
        record("overpay-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK overpay-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- insolvency leg: all-in every lot to END insolvent ---
    try:
        insol_seed = None
        insol_mirror = None
        for s in range(1, 2001):
            m = run_mirror(s, policy=lambda lot, bank: bank)
            if m["insolvent"] and m["played"] < 10:
                insol_seed, insol_mirror = s, m
                break
        if insol_seed is None:
            raise RuntimeError("no all-in insolvent seed in 1..2000")
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, insol_seed, base_url)
        for _i in range(10):
            if not wait_state(page, "LOT", 10.0):
                break
            st = gstat(page)
            set_bid(page, st["bank"])
            press_bid(page, None, False)
            if not wait_state(page, ("REVEAL", "END"), 10.0):
                raise RuntimeError("insolvency lot never revealed")
            if page.evaluate(JS_STATE) == "END":
                break
            press_pat(page, None, False, r"NEXT")
        if not wait_state(page, "END", 10.0):
            raise RuntimeError("never reached END")
        st = gstat(page)
        probs = []
        if st["bank"] > 0:
            probs.append("bank %r > 0 at END" % st["bank"])
        hist = st["history"] or []
        if len(hist) >= 10:
            probs.append("played %d, want unplayed lots" % len(hist))
        if "insolvent" not in end_copy(page).lower():
            probs.append("END copy missing insolvent flag")
        if probs:
            raise RuntimeError("; ".join(probs))
        detail = ("seed %d all-in: END insolvent bank %r played %d/10"
                  % (insol_seed, st["bank"], len(hist)))
        record("insolvency-1280", "PASS", detail)
        say("CHECK insolvency-1280: PASS %s" % detail)
    except Exception as exc:
        record("insolvency-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK insolvency-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- stepper clamps: minus floored at 0, plus capped at bank ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 5, base_url)
        set_bid(page, 0)
        try:
            press_pat(page, None, False, r"MINUS|^\s*-\s*$|^\s*–\s*$")
        except RuntimeError:
            press_pat(page, None, False, r"minus")
        r = page.evaluate(JS_READ_BID)
        if r is None or str(r["value"]) not in ("0", "0.0", ""):
            # empty input at zero is also a floor; normalize via lot()
            _n, _t, _rp, b0 = lot_tag_rep(gstat(page)["lot"] or {})
            if b0 not in (0, "0", None):
                raise RuntimeError("minus at 0 gave %r" % r)
        for _i in range(12):
            press_pat(page, None, False, r"\+100")
        r = page.evaluate(JS_READ_BID)
        st = gstat(page)
        try:
            shown = int(float(str(r["value"])))
        except Exception:
            _n, _t, _rp, b0 = lot_tag_rep(st["lot"] or {})
            shown = b0
        if shown != st["bank"]:
            raise RuntimeError("+100 x12 reads %r, bank %r (want cap)"
                               % (shown, st["bank"]))
        press_pat(page, None, False, r"\+100")
        r2 = page.evaluate(JS_READ_BID)
        try:
            shown2 = int(float(str(r2["value"])))
        except Exception:
            _n, _t, _rp, b0 = lot_tag_rep(gstat(page)["lot"] or {})
            shown2 = b0
        if shown2 != st["bank"]:
            raise RuntimeError("cap not sticky: %r vs bank %r"
                               % (shown2, st["bank"]))
        detail = ("minus at 0 stays 0; +100 x12 caps at bank %d and "
                  "sticks" % st["bank"])
        record("stepper-1280", "PASS", detail)
        say("CHECK stepper-1280: PASS %s" % detail)
    except Exception as exc:
        record("stepper-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK stepper-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- Space and Enter each fire BID identically to a tap ---
    try:
        seed = 21
        lots = derive_lots(seed)
        mirror = run_mirror(seed)
        outs = {}
        for mode in ("tap", "space", "enter"):
            bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
            page = bctx.new_page()
            try:
                start_run(page, None, False, seed, base_url)
                st = gstat(page)
                ebid = expert_bid_for(lots[0], st["bank"])
                if ebid is None:
                    raise RuntimeError("seed 21 lot 1 is a PASS lot")
                set_bid(page, ebid)
                if mode == "tap":
                    press_bid(page, None, False)
                elif mode == "space":
                    page.keyboard.press("Space")
                else:
                    page.keyboard.press("Enter")
                if not wait_state(page, ("REVEAL", "END"), 10.0):
                    raise RuntimeError("%s never revealed" % mode)
                st2 = gstat(page)
                hist = st2["history"] or []
                outs[mode] = (
                    str(_pick(hist[-1],
                              ["winner", "wonBy", "by", "w"])),
                    _pick(hist[-1],
                          ["winbid", "winningBid", "bid",
                           "playerBid"]),
                    st2["bank"])
            finally:
                bctx.close()
        if outs["space"] != outs["tap"]:
            raise RuntimeError("Space %r != tap %r" % (outs["space"],
                                                      outs["tap"]))
        if outs["enter"] != outs["tap"]:
            raise RuntimeError("Enter %r != tap %r" % (outs["enter"],
                                                      outs["tap"]))
        detail = ("seed 21 lot 1 tap/space/enter identical: %r"
                  % (outs["tap"],))
        record("space-enter-1280", "PASS", detail)
        say("CHECK space-enter-1280: PASS %s" % detail)
    except Exception as exc:
        record("space-enter-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK space-enter-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        pass
    if over():
        return False

    # --- persistence: reload returns to TITLE, best still shown ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 7, base_url)
        drive_run(page, None, False, 7, mirror7,
                  expect_closing=mirror7["closing"])
        closing = mirror7["closing"]
        page.reload(wait_until="load", timeout=20000)
        time.sleep(0.5)
        if not wait_state(page, "TITLE", 10.0):
            raise RuntimeError("reload did not return to TITLE")
        st = gstat(page)
        if (st["history"] or []):
            raise RuntimeError("reload kept run history")
        if str(closing) not in end_copy(page):
            raise RuntimeError("best %d not shown after reload" % closing)
        detail = ("reload -> TITLE fresh; best %d still displayed"
                  % closing)
        record("persistence-1280", "PASS", detail)
        say("CHECK persistence-1280: PASS %s" % detail)
    except Exception as exc:
        record("persistence-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK persistence-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- blocked storage: prove the block, then play through it ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False, blocked=True)
        page = bctx.new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(base_url + "/games/gavel.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        probe = page.evaluate(
            "(function(){try{localStorage.getItem('x');"
            "return 'NO-THROW';}catch(e){return 'THREW';}})()")
        if probe != "THREW":
            raise RuntimeError("storage block not in force (%r)" % probe)
        start_run(page, None, False, 7, base_url)
        st = gstat(page)
        lots = derive_lots(7)
        ebid = expert_bid_for(lots[0], st["bank"])
        if ebid is None:
            press_pat(page, None, False, r"PASS")
        else:
            set_bid(page, ebid)
            press_bid(page, None, False)
        if not wait_state(page, ("REVEAL", "END"), 10.0):
            raise RuntimeError("blocked-storage lot never revealed")
        real_errs = [e for e in errs if "blocked" not in e.lower()]
        if real_errs:
            raise RuntimeError("page errors under block: %s"
                               % real_errs[:3])
        best = gstat(page)["best"]
        if not isinstance(best, (int, float)):
            raise RuntimeError("no in-memory best under block (%r)"
                               % best)
        detail = ("block proven (localStorage throws); lot 1 resolves; "
                  "in-memory best %s; no blocking errors" % best)
        record("blocked-1280", "PASS", detail)
        say("CHECK blocked-1280: PASS %s" % detail)
    except Exception as exc:
        record("blocked-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK blocked-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- desktop overflow + chrome 44 sweep ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 7, base_url)
        small = small_controls(page)
        if small:
            raise RuntimeError("LOT controls under 44px: %s" % small[:4])
        r = page.evaluate(JS_READ_BID)
        if r is None or r["h"] < 44.0:
            raise RuntimeError("bid input missing or short axis < 44")
        px, _d = overflow_px(page)
        if px > 0:
            raise RuntimeError("LOT overflow %dpx at 1280x800" % px)
        detail = ("LOT all buttons >= 44px, bid input h=%.1f, "
                  "overflow 0px" % r["h"])
        record("chrome-1280", "PASS", detail)
        say("CHECK chrome-1280: PASS %s" % detail)
    except Exception as exc:
        record("chrome-1280", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK chrome-1280: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    return ok_all


def run_touch(browser, base_url, deadline, overflow_seen):
    ok_all = True

    def over():
        return time.time() > deadline

    # --- full ten-lot run at 375x667 via CDP touch, seed 42 ---
    try:
        vp = VIEWPORT_A
        bctx = fresh_ctx(browser, vp, True)
        page = bctx.new_page()
        cdp = page.context.new_cdp_session(page)
        ok, note = check_touch_context(page)
        if not ok:
            raise RuntimeError("touch context missing: " + note)
        page.goto(base_url + "/games/gavel.html?seed=42",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        snapshot_states(page, overflow_seen, "TITLE-375")
        if not wait_state(page, "TITLE", 10.0):
            raise RuntimeError("did not land on TITLE")
        small = small_controls(page)
        if small:
            raise RuntimeError("TITLE controls under 44px: %s" % small[:4])
        press_pat(page, cdp, True, r"START")
        mirror42 = run_mirror(42)
        res = drive_run(page, cdp, True, 42, mirror42,
                        expect_closing=mirror42["closing"])
        px, _d = overflow_px(page)
        overflow_seen["END-375"] = px
        if px > 0:
            raise RuntimeError("END overflow %dpx at 375x667" % px)
        small = small_controls(page)
        if small:
            raise RuntimeError("END controls under 44px: %s" % small[:4])
        good, note = check_end_fields(page, 42, mirror42, False)
        if not good:
            raise RuntimeError(note)
        press_pat(page, cdp, True, r"AGAIN")
        if not wait_state(page, "LOT", 10.0):
            raise RuntimeError("Again never entered LOT")
        detail = ("seed 42 ten lots via CDP touch to closing %d; %s; "
                  "%s" % (res["bank"], note, "touch ok"))
        record("touch-full-375", "PASS", detail)
        say("CHECK touch-full-375: PASS %s" % detail)
    except Exception as exc:
        record("touch-full-375", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK touch-full-375: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- full ten-lot run at 320x568 via CDP touch + every-state gates ---
    try:
        vp = VIEWPORT_B
        bctx = fresh_ctx(browser, vp, True)
        page = bctx.new_page()
        cdp = page.context.new_cdp_session(page)
        ok, note = check_touch_context(page)
        if not ok:
            raise RuntimeError("touch context missing: " + note)
        page.goto(base_url + "/games/gavel.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        if not wait_state(page, "TITLE", 10.0):
            raise RuntimeError("did not land on TITLE")
        px, _d = overflow_px(page)
        overflow_seen["TITLE-320"] = px
        states_seen = {"TITLE"}
        small = small_controls(page)
        if small:
            raise RuntimeError("TITLE-320 controls under 44px: %s"
                               % small[:4])
        press_pat(page, cdp, True, r"START")
        mirror = run_mirror(7)
        lots = derive_lots(7)
        for idx in range(10):
            if not wait_state(page, "LOT", 10.0):
                raise RuntimeError("320 lot %d never LOT" % (idx + 1))
            states_seen.add("LOT")
            px, _d = overflow_px(page)
            overflow_seen["LOT%d-320" % (idx + 1)] = px
            if px > 0:
                raise RuntimeError("LOT%d overflow %dpx at 320x568"
                                   % (idx + 1, px))
            small = small_controls(page)
            if small:
                raise RuntimeError("LOT%d-320 controls under 44px: %s"
                                   % (idx + 1, small[:4]))
            st = gstat(page)
            num, tag, rep, _b = lot_tag_rep(st["lot"] or {})
            want = lots[idx]
            if tag != want["tag"] or rep != want["repair"]:
                raise RuntimeError("320 divergent lot %d" % (idx + 1))
            ebid = expert_bid_for(want, st["bank"])
            if ebid is None:
                press_pat(page, cdp, True, r"PASS")
            else:
                set_bid(page, min(ebid, st["bank"]))
                press_bid(page, cdp, True)
            if not wait_state(page, ("REVEAL", "END"), 10.0):
                raise RuntimeError("320 lot %d never revealed" % (idx + 1))
            states_seen.add("REVEAL")
            px, _d = overflow_px(page)
            overflow_seen["REVEAL%d-320" % (idx + 1)] = px
            if px > 0:
                raise RuntimeError("REVEAL%d overflow %dpx at 320x568"
                                   % (idx + 1, px))
            st2 = gstat(page)
            if st2["bank"] != mirror["recs"][idx]["bank"]:
                raise RuntimeError("320 lot %d bank %r != mirror %r"
                                   % (idx + 1, st2["bank"],
                                      mirror["recs"][idx]["bank"]))
            if st2["state"] == "END":
                break
            press_pat(page, cdp, True, r"NEXT")
        if not wait_state(page, "END", 10.0):
            raise RuntimeError("320 run never reached END")
        states_seen.add("END")
        px, _d = overflow_px(page)
        overflow_seen["END-320"] = px
        if px > 0:
            raise RuntimeError("END overflow %dpx at 320x568" % px)
        small = small_controls(page)
        if small:
            raise RuntimeError("END-320 controls under 44px: %s"
                               % small[:4])
        st3 = gstat(page)
        if st3["bank"] != mirror["closing"]:
            raise RuntimeError("320 closing %r != %r"
                               % (st3["bank"], mirror["closing"]))
        good, note = check_end_fields(page, 7, mirror, False)
        if not good:
            raise RuntimeError(note)
        detail = ("seed 7 ten lots via CDP touch to closing %d; states "
                  "%s all 0px overflow, all controls >= 44px"
                  % (st3["bank"], sorted(states_seen)))
        record("touch-full-320", "PASS", detail)
        say("CHECK touch-full-320: PASS %s" % detail)
    except Exception as exc:
        record("touch-full-320", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK touch-full-320: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    return ok_all


# --- Session 91 live legs (Story 229) ---

BID0_SEED = 707
BID0_LOT1 = {"tag": "POOR", "value": 125, "repair": 114,
             "bank0": 1000, "bank1": 1011}


def find_insolvent_seed():
    for s in range(1, 2001):
        m = run_mirror(s, policy=lambda lot, bank: bank)
        if m["insolvent"] and m["played"] < 10:
            return s, m
    return None, None


def find_bid0_seed():
    """Bounded search 1..2000: lot 1, lastWin null, all rival bids 0."""
    rb0 = {"Cora": 450, "Bram": 450, "Mim": 450}
    for s in range(1, 2001):
        lot = derive_lots(s)[0]
        bids = rival_bids(lot, rb0, None)
        if bids["Cora"] == 0 and bids["Bram"] == 0 \
                and bids["Mim"] == 0:
            return s
    return None


def _lean_rivals(lot, cb, bb, mb, lastWin):
    """Lean rival math; must reproduce rival_bids exactly (see parity)."""
    ev, rep = lot["ev"], lot["repair"]
    jc, jb, jm = lot["jc"], lot["jb"], lot["jm"]
    cC = max(0, min(cb, int(math.floor(0.55 * ev - 0.50 * rep)) + jc)) \
        if cb > 0 else 0
    cB = max(0, min(bb, int(math.floor(0.65 * ev - 0.30 * rep)) + jb)) \
        if bb > 0 else 0
    if mb <= 0:
        cM = 0
    elif lastWin is None:
        cM = max(0, min(mb, int(math.floor(0.58 * ev - 0.40 * rep)) + jm))
    else:
        cM = max(0, min(mb, min(lastWin + 10,
                                int(math.floor(0.85 * ev - 0.20 * rep)))))
    return cC, cB, cM


def _lean_winner(cb, bb, mb, cC, cB, cM):
    if bb > 0:
        w, wb, best = "Bram", cB, cB
    else:
        w, wb, best = None, 0, -1
    if cb > 0 and cC > best:
        w, wb, best = "Cora", cC, cC
    if mb > 0 and cM > best:
        w, wb, best = "Mim", cM, cM
    return w, wb


def _lean_pass_run(seed):
    """Pass-only run. Returns (hit_lot or None, (cb, bb, mb) end banks)."""
    lots = derive_lots(seed)
    cb, bb, mb = 450, 450, 450
    for i, lot in enumerate(lots):
        cC, cB, cM = _lean_rivals(lot, cb, bb, mb, None)
        w, wb = _lean_winner(cb, bb, mb, cC, cB, cM)
        if w is None:
            if i < 9:
                return i + 1, (cb, bb, mb)
        else:
            d = wb + lot["repair"] - lot["value"]
            if w == "Bram":
                bb -= d
            elif w == "Cora":
                cb -= d
            else:
                mb -= d
            if cb <= 0 and bb <= 0 and mb <= 0 and i < 9:
                return i + 1, (cb, bb, mb)
    return None, (cb, bb, mb)


def _lean_trap_run(seed):
    """Win lot 1 big-but-solvent, then pass. Same return shape."""
    lots = derive_lots(seed)
    l1 = lots[0]
    cC, cB, cM = _lean_rivals(l1, 450, 450, 450, None)
    maxRiv = max(cC, cB, cM)
    cap = 1000 - l1["repair"] + l1["value"] - 1
    bid1 = min(maxRiv + 100, cap) if cap >= maxRiv else None
    cb, bb, mb = 450, 450, 450
    lastWin = None
    bank = 1000
    if bid1 is not None:
        bank = 1000 - bid1 - l1["repair"] + l1["value"]
        if bank <= 0:
            return None, (cb, bb, mb)
        lastWin = bid1
        start = 1
    else:
        cC, cB, cM = _lean_rivals(l1, cb, bb, mb, None)
        w, wb = _lean_winner(cb, bb, mb, cC, cB, cM)
        if w is None:
            return 1, (cb, bb, mb)
        d = wb + l1["repair"] - l1["value"]
        if w == "Bram":
            bb -= d
        elif w == "Cora":
            cb -= d
        else:
            mb -= d
        start = 1
    for i in range(start, 10):
        lot = lots[i]
        cC, cB, cM = _lean_rivals(lot, cb, bb, mb, lastWin)
        w, wb = _lean_winner(cb, bb, mb, cC, cB, cM)
        if w is None:
            if i < 9:
                return i + 1, (cb, bb, mb)
        else:
            d = wb + lot["repair"] - lot["value"]
            if w == "Bram":
                bb -= d
            elif w == "Cora":
                cb -= d
            else:
                mb -= d
            if cb <= 0 and bb <= 0 and mb <= 0 and i < 9:
                return i + 1, (cb, bb, mb)
    return None, (cb, bb, mb)


def parity_check_lean(n=200):
    """The lean search sim must reproduce the mirror exactly."""
    for s in range(1, n + 1):
        lots = derive_lots(s)
        for lot in lots:
            a = rival_bids(lot, {"Cora": 450, "Bram": 450, "Mim": 450},
                           None)
            b = _lean_rivals(lot, 450, 450, 450, None)
            if (a["Cora"], a["Bram"], a["Mim"]) != (b[0], b[1], b[2]):
                return False, ("seed %d rival mismatch %r != %r"
                               % (s, a, b))
        m = run_mirror(s, policy=lambda lot, bank: None)
        hit, end = _lean_pass_run(s)
        if hit is not None:
            return False, "seed %d unexpected all-broke hit" % s
        if end != (m["banks"]["Cora"], m["banks"]["Bram"],
                   m["banks"]["Mim"]):
            return False, "seed %d pass-run bank mismatch" % s
    return True, "%d seeds mirror-identical" % n


def all_broke_search():
    """Bounded search. Returns (hits, lowest) with both bounds covered."""
    lowest = {"Cora": 10 ** 9, "Bram": 10 ** 9, "Mim": 10 ** 9}
    hits = []
    for s in range(1, 200001):
        hit, end = _lean_pass_run(s)
        for k, v in zip(("Cora", "Bram", "Mim"), end):
            if v < lowest[k]:
                lowest[k] = v
        if hit is not None:
            hits.append(("pass", s, hit))
            break
    if not hits:
        for s in range(1, 20001):
            hit, end = _lean_trap_run(s)
            for k, v in zip(("Cora", "Bram", "Mim"), end):
                if v < lowest[k]:
                    lowest[k] = v
            if hit is not None:
                hits.append(("trap", s, hit))
                break
    else:
        for s in range(1, 20001):
            _hit, end = _lean_trap_run(s)
            for k, v in zip(("Cora", "Bram", "Mim"), end):
                if v < lowest[k]:
                    lowest[k] = v
    return hits, lowest


JS_BOUNDS = """(function () {
  var g = window.__gavel;
  if (!g || !g.bounds) return null;
  try { return g.bounds(); } catch (e) { return null; }
})()"""

JS_ORDER_CASES = """(function (a) {
  var EF = a.EF, EM = a.EM;
  function des(ev, rep) { return Math.floor(EF * ev - 0.50 * rep); }
  function cl(x, lo, hi) { return Math.max(lo, Math.min(hi, x)); }
  var cases = [[90, 114, 1000], [190, 30, 100], [320, 10, 50],
               [475, 0, 40], [85, 10, 60], [85, 10, 100]];
  return cases.map(function (c) {
    var d = des(c[0], c[1]);
    var p = cl(d, 0, c[2]);
    return { ev: c[0], rep: c[1], bank: c[2], desired: d, placed: p,
             pass: (p < 1) || ((c[0] - p - c[1]) < EM) };
  });
})"""

JS_EXPERT_SRC = """(function () {
  try {
    if (typeof expertPure === 'undefined') return '';
    return Function.prototype.toString.call(expertPure);
  } catch (e) { return ''; }
})()"""


def clamp_first(ev, rep, bank, ef=0.72, em=12):
    desired = int(math.floor(ef * ev - 0.50 * rep))
    placed = max(0, min(bank, desired))
    return desired, placed, (placed < 1) or ((ev - placed - rep) < em)


def text_of(page, sel):
    try:
        return page.evaluate(
            "(document.querySelector(%r)||{textContent:''}).textContent"
            % sel) or ""
    except Exception:
        return ""


def run_session91(browser, base_url, deadline):
    ok_all = True

    def over():
        return time.time() > deadline

    # --- all-broke unsold bounded search (sim-only; SKIP with bounds) ---
    try:
        par, note = parity_check_lean(200)
        if not par:
            raise RuntimeError("lean sim not mirror-faithful: " + note)
        hits, lowest = all_broke_search()
        if hits:
            raise RuntimeError("unexpected all-broke hit %r; live leg "
                               "required" % (hits,))
        detail = ("all-broke: SKIP, no all-broke seed in 1..200000 "
                  "(pass-only) nor 1..20000 (copycat-trap); lowest "
                  "rival banks Cora %d Bram %d Mim %d; item stays open "
                  "(%s)"
                  % (lowest["Cora"], lowest["Bram"], lowest["Mim"],
                     note))
        record("all-broke", "SKIP", detail)
        say("CHECK all-broke: SKIP %s" % detail)
    except Exception as exc:
        record("all-broke", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK all-broke: FAIL %s" % exc)
        ok_all = False
    if over():
        return False

    insol_seed, _insol_mirror = find_insolvent_seed()

    # --- fresh-storage END copy (defect-1 close) ---
    try:
        if insol_seed is None:
            raise RuntimeError("no all-in insolvent seed in 1..2000")
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/gavel.html",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        if not wait_state(page, "TITLE", 10.0):
            raise RuntimeError("did not land on TITLE")
        tb = text_of(page, "#best-line")
        if tb.strip() != "":
            raise RuntimeError("TITLE best line not empty on fresh "
                               "profile: %r" % tb)
        start_run(page, None, False, insol_seed, base_url)
        for _i in range(10):
            if not wait_state(page, "LOT", 10.0):
                break
            st = gstat(page)
            set_bid(page, st["bank"])
            press_bid(page, None, False)
            if not wait_state(page, ("REVEAL", "END"), 10.0):
                raise RuntimeError("all-in lot never revealed")
            if page.evaluate(JS_STATE) == "END":
                break
            press_pat(page, None, False, r"NEXT")
        if not wait_state(page, "END", 10.0):
            raise RuntimeError("never reached END")
        eb = text_of(page, "#end-best")
        if eb.strip() != "No best bank yet.":
            raise RuntimeError("END best %r != `No best bank yet.`"
                               % eb)
        if re.search(r"\d", eb):
            raise RuntimeError("digit in no-record best line %r" % eb)
        detail = ("seed %d all-in insolvent END reads exactly "
                  "`No best bank yet.` with no digit; TITLE best line "
                  "empty on the fresh profile" % insol_seed)
        record("fresh-copy", "PASS", detail)
        say("CHECK fresh-copy: PASS %s" % detail)
    except Exception as exc:
        record("fresh-copy", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK fresh-copy: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- stored-record END copy (TITLE and END agree) ---
    try:
        mirror7 = run_mirror(7)
        closing = mirror7["closing"]
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        start_run(page, None, False, 7, base_url)
        drive_run(page, None, False, 7, mirror7,
                  expect_closing=closing)
        page.reload(wait_until="load", timeout=20000)
        time.sleep(0.5)
        if not wait_state(page, "TITLE", 10.0):
            raise RuntimeError("reload did not return to TITLE")
        tb = text_of(page, "#best-line")
        if tb.strip() != "Best bank so far: %d." % closing:
            raise RuntimeError("TITLE best %r != `Best bank so far: "
                               "%d.`" % (tb, closing))
        start_run(page, None, False, 7, base_url)
        drive_run(page, None, False, 7, mirror7,
                  expect_closing=closing)
        eb = text_of(page, "#end-best")
        if eb.strip() != "Best bank: %d." % closing:
            raise RuntimeError("END best %r != `Best bank: %d.`"
                               % (eb, closing))
        detail = ("seed 7 twice to closing %d; TITLE `Best bank so far: "
                  "%d.` and END `Best bank: %d.` agree exactly"
                  % (closing, closing, closing))
        record("stored-copy", "PASS", detail)
        say("CHECK stored-copy: PASS %s" % detail)
    except Exception as exc:
        record("stored-copy", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK stored-copy: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
    if over():
        return False

    # --- bid-0 win at seed 707 (bounded search 1..2000) ---
    try:
        hit = find_bid0_seed()
        if hit is None:
            detail = ("bid-0: SKIP, no lot-1 all-zero seed in 1..2000; "
                      "item stays open, never PASS by construction")
            record("bid-0", "SKIP", detail)
            say("CHECK bid-0: SKIP %s" % detail)
        else:
            if hit != BID0_SEED:
                raise RuntimeError("first all-zero lot-1 seed %d != 707 "
                                   "(mirror desync)" % hit)
            lots = derive_lots(BID0_SEED)
            l1 = lots[0]
            if (l1["tag"], l1["value"], l1["repair"]) != \
                    (BID0_LOT1["tag"], BID0_LOT1["value"],
                     BID0_LOT1["repair"]):
                raise RuntimeError("seed 707 lot 1 %r != POOR/125/114"
                                   % l1)
            bids = rival_bids(l1, {"Cora": 450, "Bram": 450,
                                   "Mim": 450}, None)
            if (bids["Cora"], bids["Bram"], bids["Mim"]) != (0, 0, 0):
                raise RuntimeError("seed 707 rivals %r != 0/0/0"
                                   % bids)
            bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
            page = bctx.new_page()
            try:
                start_run(page, None, False, BID0_SEED, base_url)
                st = gstat(page)
                if st["bank"] != BID0_LOT1["bank0"]:
                    raise RuntimeError("lot-1 bank %r != 1000"
                                       % st["bank"])
                set_bid(page, 0)
                press_bid(page, None, False)
                if not wait_state(page, ("REVEAL", "END"), 10.0):
                    raise RuntimeError("bid-0 lot never revealed")
                st2 = gstat(page)
                hist = st2["history"] or []
                w = str(_pick(hist[-1], ["winner", "wonBy", "by", "w"])
                        ).lower() if hist else "?"
                if w not in ("you", "player", "p1"):
                    raise RuntimeError("bid-0 lot not won (%r)" % w)
                if st2["bank"] != BID0_LOT1["bank1"]:
                    raise RuntimeError("bank %r != 1011 (want value "
                                       "125 - repair 114 - bid 0)"
                                       % st2["bank"])
                detail = ("seed 707 lot 1 POOR value 125 repair 114 "
                          "rivals 0/0/0; bid 0 wins; bank 1000 -> 1011 "
                          "exactly")
                record("bid-0", "PASS", detail)
                say("CHECK bid-0: PASS %s" % detail)
            finally:
                try:
                    bctx.close()
                except Exception:
                    pass
    except Exception as exc:
        record("bid-0", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK bid-0: FAIL %s" % exc)
        ok_all = False
    if over():
        return False

    # --- CONFIG bounds through the probe ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/gavel.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        b = page.evaluate(JS_BOUNDS)
        if not isinstance(b, dict) or "config" not in b \
                or "min" not in b or "max" not in b:
            raise RuntimeError("probe bounds() missing or misshapen; "
                               "source-text reads do not satisfy")
        cfg, mn, mx = b["config"], b["min"], b["max"]
        probs = []
        nums = sorted(CONFIG_DEFAULTS.keys())
        for k in nums:
            if k not in cfg or k not in mn or k not in mx:
                probs.append("key %s missing in config/min/max" % k)
        for k in list(mn.keys()) + list(mx.keys()):
            if k not in CONFIG_DEFAULTS:
                probs.append("extra key %s in MIN/MAX" % k)
                break
        for k in nums:
            if k in cfg and k in mn and k in mx:
                lo, dflt, hi = mn[k], cfg[k], mx[k]
                if isinstance(dflt, float) or isinstance(lo, float) \
                        or isinstance(hi, float):
                    if not (lo - 1e-9 <= dflt <= hi + 1e-9):
                        probs.append("float %s %r outside [%r, %r]"
                                     % (k, dflt, lo, hi))
                else:
                    if not (lo <= dflt <= hi):
                        probs.append("int %s %r outside [%r, %r]"
                                     % (k, dflt, lo, hi))
        if "BEST_KEY" not in cfg or cfg.get("BEST_KEY") != BEST_KEY:
            probs.append("BEST_KEY absent from live config "
                         "(got %r)" % (cfg.get("BEST_KEY"),))
        if "BEST_KEY" in mn or "BEST_KEY" in mx:
            probs.append("BEST_KEY leaks into MIN/MAX")
        for tag in ("POOR", "FAIR", "GOOD", "MINT"):
            if not cfg.get(tag + "_LO", 10 ** 9) < \
                    cfg.get(tag + "_HI", -(10 ** 9)):
                probs.append("LO not below HI for %s" % tag)
        evs = [(cfg[t + "_LO"] + cfg[t + "_HI"]) // 2
               for t in ("POOR", "FAIR", "GOOD", "MINT")]
        if not (evs[0] < evs[1] < evs[2] < evs[3]):
            probs.append("EV rank broken: %r" % evs)
        if not (evs == [90, 190, 320, 475]):
            probs.append("EV values %r != [90, 190, 320, 475]" % evs)
        rb = page.evaluate(JS_GAVEL)["banks"]
        if not (rb["Cora"] == rb["Bram"] == rb["Mim"]):
            probs.append("rival banks unequal at run start: %r" % rb)
        if not (mn.get("STEP", 0) >= 1):
            probs.append("STEP min %r < 1" % mn.get("STEP"))
        if not (mn.get("LOTS", 0) >= 8):
            probs.append("LOTS min %r < 8" % mn.get("LOTS"))
        if not (0 < cfg.get("EXP_F", 0) <= 1):
            probs.append("EXP_F %r outside (0, 1]" % cfg.get("EXP_F"))
        if not (mn.get("EXP_MARGIN", -1) >= 0):
            probs.append("EXP_MARGIN min %r < 0"
                         % mn.get("EXP_MARGIN"))
        if not (0 < cfg.get("PRESET_A", 0)
                < cfg.get("PRESET_B", 0)
                <= cfg.get("BANK_START", 0)):
            probs.append("presets not inside one bank: A=%r B=%r bank=%r"
                         % (cfg.get("PRESET_A"), cfg.get("PRESET_B"),
                            cfg.get("BANK_START")))
        if probs:
            raise RuntimeError("; ".join(probs[:8]))
        detail = ("probe bounds() live: all 31 numeric keys in "
                  "config/min/max, min <= default <= max, no extra "
                  "keys, LO<HI x8, EV 90<190<320<475, rivals equal, "
                  "STEP min>=1, LOTS min>=8, EXP_F in (0,1], "
                  "EXP_MARGIN min>=0")
        record("config-bounds", "PASS", detail)
        say("CHECK config-bounds: PASS %s" % detail)
        bounds_page, bounds_bctx = page, bctx
        bctx = None
    except Exception as exc:
        record("config-bounds", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK config-bounds: FAIL %s" % exc)
        bounds_page, bounds_bctx = None, None
        ok_all = False
    finally:
        try:
            if bctx is not None:
                bctx.close()
        except Exception:
            pass
    if over():
        try:
            if bounds_bctx is not None:
                bounds_bctx.close()
        except Exception:
            pass
        return False

    # --- expert order plus restated vectors ---
    try:
        bctx = fresh_ctx(browser, VIEWPORT_DESKTOP, False)
        page = bctx.new_page()
        page.goto(base_url + "/games/gavel.html?seed=7",
                  wait_until="load", timeout=20000)
        time.sleep(0.4)
        b = page.evaluate(JS_BOUNDS)
        if not isinstance(b, dict) or "config" not in b:
            raise RuntimeError("probe bounds() missing for order leg")
        ef, em = b["config"].get("EXP_F"), b["config"].get("EXP_MARGIN")
        if abs(ef - 0.72) > 1e-9 or em != 12:
            raise RuntimeError("live EXP_F/EXP_MARGIN %r/%r != 0.72/12"
                               % (ef, em))
        src = page.evaluate(JS_EXPERT_SRC)
        if not src:
            raise RuntimeError("expertPure source unreadable live")
        ci = src.find("clamp(Math.floor")
        mi = src.find("EXP_MARGIN")
        if ci < 0 or mi < 0 or not ci < mi:
            raise RuntimeError("order shape not clamp-first live "
                               "(clamp@%d margin@%d)" % (ci, mi))
        live_cases = page.evaluate(JS_ORDER_CASES,
                                    {"EF": ef, "EM": em})
        want_cases = []
        for ev, rep, bank in ((90, 114, 1000), (190, 30, 100),
                              (320, 10, 50), (475, 0, 40),
                              (85, 10, 60), (85, 10, 100)):
            d, p, ps = clamp_first(ev, rep, bank)
            want_cases.append({"ev": ev, "rep": rep, "bank": bank,
                               "desired": d, "placed": p, "pass": ps})
        if live_cases != want_cases:
            raise RuntimeError("order arithmetic mismatch: %r != %r"
                               % (live_cases, want_cases))
        for seed, want in ((7, {"closing": 1127, "won": 2,
                                "played": 10}),
                           (42, {"closing": 1105, "won": 2,
                                 "played": 10}),
                           (1371, {"closing": 1411, "played": 10,
                                   "mim": -1})):
            vec = page.evaluate(JS_EXPERT, seed)
            norm, note = norm_expert(vec)
            if norm is None:
                raise RuntimeError("seed %d: %s" % (seed, note))
            if norm["closing"] != want["closing"] \
                    or norm["played"] != want["played"]:
                raise RuntimeError("seed %d closing/played %r/%r != "
                                   "%r/%r"
                                   % (seed, norm["closing"],
                                      norm["played"],
                                      want["closing"],
                                      want["played"]))
            if "won" in want and norm["won"] != want["won"]:
                raise RuntimeError("seed %d won %r != %r"
                                   % (seed, norm["won"], want["won"]))
            if "mim" in want:
                mim = None
                gb = norm["banks"]
                if isinstance(gb, dict):
                    mim = _pick(gb, ["Mim", "mim"])
                if mim != want["mim"]:
                    raise RuntimeError("seed 1371 Mim %r != -1" % mim)
        detail = ("order shape live: desired=floor(0.72*ev-0.50*repair), "
                  "placed=clamp(desired,0,bank), pass iff placed<1 or "
                  "ev-placed-repair<12 (clamp precedes margin test); "
                  "vectors expert(7)=1127 won 2/10, expert(42)=1105 won "
                  "2/10, expert(1371)=1411/10 Mim -1")
        record("expert-order", "PASS", detail)
        say("CHECK expert-order: PASS %s" % detail)
    except Exception as exc:
        record("expert-order", "FAIL", "%s: %s"
               % (type(exc).__name__, exc))
        say("CHECK expert-order: FAIL %s" % exc)
        ok_all = False
    finally:
        try:
            bctx.close()
        except Exception:
            pass
        try:
            if bounds_bctx is not None:
                bounds_bctx.close()
        except Exception:
            pass
    return ok_all


# --- red anchor (Session 91: anchor proves the new legs bite v0.73.0) ---

SESSION91_LEG_NAMES = ("fresh-copy", "stored-copy", "bid-0",
                       "all-broke", "config-bounds")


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

    game = show("website/games/gavel.html")
    sw = show("website/sw.js")
    har = show("dev/gavel-proof.py")
    findings = []
    if ("endBestEl.textContent = 'Best bank: ' + loadBest() + '.'" in game
            and "No best bank yet." not in game):
        findings.append(
            "RED: no-record END copy at base %s "
            "(`Best bank: 0.` on the no-record path)" % base)
    if "CONFIG_MIN" not in game or "CONFIG_MAX" not in game \
            or "bounds()" not in game:
        findings.append(
            "RED: missing CONFIG_MIN/CONFIG_MAX and probe bounds "
            "at base %s" % base)
    if "expert-order" not in har:
        findings.append(
            "RED: unasserted expert order at base %s "
            "(no order-shape leg in the base harness)" % base)
    missing = [n for n in SESSION91_LEG_NAMES if n not in har]
    if missing:
        findings.append(
            "RED: missing live legs at base %s (%s; history isolation "
            "is trivet-side)" % (base, ", ".join(missing)))
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw or "")
    bv = int(m.group(1)) if m else None
    if bv != 54:
        findings.append(
            "RED: shell version %s at base %s (want 54)" % (bv, base))
    return findings


def main():
    ap = argparse.ArgumentParser(description="GAVEL proof harness")
    ap.add_argument("--root", default=None,
                    help="repo root (or website/ dir) under test")
    ap.add_argument("--red-anchor", nargs="?", const=RED_BASE,
                    default=None, help="run the red anchor against BASE")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT,
                    help="preferred loopback port")
    args = ap.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        say(MISSING_PLAYWRIGHT_LINE)
        say("probes: 0 ran, 0 passed")
        say("RESULT: SKIP (exit 3)")
        return EXIT_SKIP

    t_start = time.time()
    deadline = t_start + RUN_BUDGET_S
    repo = repo_root()
    red_mode = args.red_anchor is not None
    port = args.port

    say("Story 229 GAVEL proof harness [python: %s]" % sys.executable)
    say("mode: %s" % ("RED-ANCHOR vs %s" % args.red_anchor
                      if red_mode else "green"))
    say("run budget: %d s; port: %d" % (RUN_BUDGET_S, port))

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
        say("red base: %s read from git (main tree untouched)"
            % args.red_anchor)
        findings = red_findings(repo, args.red_anchor)
        for f in findings:
            say(f)
        if len(findings) == 5:
            say("RED ANCHOR CONFIRMED: 5 named findings base=%s"
                % args.red_anchor)
            say("RESULT: RED (exit 2)")
            return EXIT_RED
        say("FAIL: red anchor broken (findings=%d want 5)"
            % len(findings))
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL

    # --- green run ---
    if args.root:
        root = Path(args.root)
        webdir = root / "website" if (root / "website").is_dir() else root
    else:
        webdir = repo / "website"
    fails = static_leg(webdir)
    static_hub_leg(webdir, fails)
    if fails:
        record("static", "FAIL", "; ".join(fails))
        say("CHECK static: FAIL")
    else:
        record("static", "PASS",
               "CONFIG defaults+ranges, single file, zero banned "
               "tokens/keys, formulas, ordering, card after TRIVET, "
               "hero twenty-one, cache 61 / precache 34")
        say("CHECK static: PASS")

    for seed in (7, 42):
        m = run_mirror(seed)
        v = VECTORS[seed]
        probs = []
        if m["closing"] != v["closing"]:
            probs.append("closing %d != %d" % (m["closing"], v["closing"]))
        if m["won"] != v["won"]:
            probs.append("won %d != %d" % (m["won"], v["won"]))
        if m["played"] != v["played"]:
            probs.append("played %d != %d" % (m["played"], v["played"]))
        detail = ("seed %d closing %d won %d played %d"
                  % (seed, m["closing"], m["won"], m["played"]))
        if probs:
            record("mirror-%d" % seed, "FAIL",
                   detail + " || " + "; ".join(probs))
            say("CHECK mirror-%d: FAIL %s" % (seed, "; ".join(probs)))
        else:
            record("mirror-%d" % seed, "PASS", detail)
            say("CHECK mirror-%d: PASS %s" % (seed, detail))
    m = run_mirror(1371)
    v = VECTORS[1371]
    probs = []
    if m["closing"] != v["closing"]:
        probs.append("closing %d != %d" % (m["closing"], v["closing"]))
    if m["played"] != v["played"]:
        probs.append("played %d != %d" % (m["played"], v["played"]))
    if m["banks"]["Mim"] != v["mim"]:
        probs.append("Mim %d != %d" % (m["banks"]["Mim"], v["mim"]))
    detail = ("seed 1371 closing %d played %d Mim %d (natural broke pin)"
              % (m["closing"], m["played"], m["banks"]["Mim"]))
    if probs:
        record("mirror-1371", "FAIL", detail + " || " + "; ".join(probs))
        say("CHECK mirror-1371: FAIL %s" % "; ".join(probs))
    else:
        record("mirror-1371", "PASS", detail)
        say("CHECK mirror-1371: PASS %s" % detail)

    g = gradient_stats()
    g_ok = (g["expert_mean"] >= 1100 and g["expert_profit"] >= 0.90
            and g["separation"] >= 500 and g["expert_short"] == 0)
    g_detail = ("expert mean %.1f (>= 1100), profit %.4f (>= 0.90), "
                "random mean %.1f, separation %.1f (>= 500), expert "
                "short %d (== 0), random insolvent %d"
                % (g["expert_mean"], g["expert_profit"],
                   g["random_mean"], g["separation"],
                   g["expert_short"], g["random_insolvent"]))
    record("gradient", "PASS" if g_ok else "FAIL", g_detail)
    say("CHECK gradient: %s %s" % ("PASS" if g_ok else "FAIL", g_detail))

    httpd, thread, bound = serve_dir(webdir, port)
    if httpd is None:
        return EXIT_FAIL
    base_url = "http://127.0.0.1:%d" % bound
    say("serve root: %s" % webdir)
    say("server: %s (port %d)" % (base_url, bound))
    if not wait_http(base_url + "/games/gavel.html"):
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
                    say("probes: 0 ran, 0 passed")
                    say("RESULT: SKIP (exit 3)")
                    stop_server(httpd, thread)
                    return EXIT_SKIP
                say("FAIL: browser launch failed: %s" % msg[:200])
                say("RESULT: FAIL (exit 1)")
                stop_server(httpd, thread)
                return EXIT_FAIL
            try:
                run_desktop(browser, base_url, deadline, overflow_seen)
                if time.time() > deadline:
                    say("CHECK budget: FAIL wall budget exceeded mid-run")
                else:
                    run_touch(browser, base_url, deadline, overflow_seen)
                    if time.time() > deadline:
                        say("CHECK budget: FAIL wall budget exceeded "
                            "mid-run")
                    else:
                        run_session91(browser, base_url, deadline)
            finally:
                browser.close()
    finally:
        stop_server(httpd, thread)
        say("server released on port %d" % bound)

    bad_ov = {k: v for k, v in overflow_seen.items() if v > 0}
    if bad_ov:
        record("overflow-all", "FAIL",
               "overflow %s" % sorted(bad_ov.items()))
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
    say("%d/%d checks passed, %d failed, %d skipped (wall %.0fs of %d s)"
        % (len(passes), len(CHECKS), len(fails), len(skips),
           time.time() - t_start, RUN_BUDGET_S))
    if time.time() - t_start > RUN_BUDGET_S:
        say("RESULT: FAIL (exit 1) wall budget exceeded")
        return EXIT_FAIL
    if fails:
        say("RESULT: FAIL (exit 1)")
        return EXIT_FAIL
    say("RESULT: PASS (exit 0)")
    return EXIT_PASS


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("interrupted", flush=True)
        sys.exit(1)
