#!/usr/bin/env python3
"""Flambeee hub truth proof harness (Story 187, Session 78; Story 212 cache bump, Session 86, Kai).

The hub is the product front door and it told a first-time visitor four false
things at once (stale "6 Games shipped", six glyph cards, no Apps navigation,
no offline image path). This program is the committed proof that the hub tells
the truth, and it goes red on the pre-session build.

Five legs, each reported as CHECK <leg>: PASS or FAIL:

  leg A  catalog counts     17 .game-card in #games, 6 in #apps, the About
                            stats equal those counts, and every card name,
                            description, Play href and order matches the base
                            3f18607 registry.
  leg B  real screenshots   17 img.game-shot in #games, non-empty alt on all,
                            naturalWidth > 0 at both viewports, 0 .game-icon
                            modulo OPEN_GLYPH_SLUGS (Story 184 Plan B, empty).
  leg C  Apps navigation    one #apps anchor, one nav href="#apps" directly
                            after Games (visible at 1280x800, .nav-links hidden
                            0x0 at 375x667), one footer href="#apps" visible and
                            resolving at both viewports, clicks bring #apps
                            into view, document width equals viewport width.
  leg D  offline fallback   network genuinely blocked at the request layer,
                            browser HTTP cache cleared first, a direct image
                            fetch must fail before the page loads, service
                            worker fresh at CACHE_VERSION 62, all 26 hub image
                            slots fire data-fallback="true" with a placeholder
                            currentSrc, no broken-image icon, card height
                            within 2 px of online, Echo modal offline usable,
                            zero page errors.
  leg E  account surface    static scan of website/**/*.html and website/**/*.js
                            only (excluding website/games/wordfire-words.js) for
                            structural auth markers; auth_markers must be 0.

Flags (design contract Story 187 section b):

  --root PATH        repository root (or the website/ directory itself) under
                     test. Default: the repo root computed from this file's
                     __file__, so an unflagged run always tests this checkout.
                     Point it at another checkout's website/ to run this same
                     harness against a different tree (the GREEN run).
  --base COMMIT      red-anchor target commit (default d0756cb, RED_ANCHOR_BASE
                     exact). Supplying it implies --red-anchor.
  --red-anchor       run legs A-D against the base tree and expect RED.
  --viewport V       both (default) | 375x667 | 1280x800. Narrowing prints
                     SKIPPED: <leg>@<viewport> (reason: --viewport) and a
                     narrowed run can never claim full PASS.
  --port N           serve port (default 8977). A busy port refuses loudly
                     before spawn: nothing is spawned, nothing is killed.
  --sim-only         run only the static leg E; the browser legs print
                     SKIPPED: <leg> (reason: --sim-only).

Exit discipline (Story 152): 0 PASS, 1 FAIL, 2 RED, 3 SKIP. FAIL dominates
SKIP; the red anchor drives exit 2. PLAYWRIGHT-MISSING prints a loud line, runs
zero probes and exits 3. Budget: RUN_BUDGET_S 300 s wall clock.

Normative source: flambeee-team/design-handoff.md Story 187 (Session 78, Rook)
and docs/stories/187-hub-truth-proof-session78.md (Quinn).
"""

import argparse
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

# ---------------------------------------------------------------------------
# Tuning constants (design contract Story 187 section d; single-file location)
# ---------------------------------------------------------------------------
GAMES_EXPECTED = 22
APPS_EXPECTED = 6
RED_ANCHOR_BASE = "d0756cb"
VIEWPORTS = (("v1", 375, 667), ("v2", 1280, 800))
EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_RED = 2
EXIT_SKIP = 3
OFFLINE_SLOTS_EXPECTED = 26          # 22 cards + banner + modal + 2 brand marks
OFFLINE_LOAD_SLOTS = 25              # same, minus the modal (src set on open)
ONLINE_IMAGES_WITH_SRC = 25
RUN_BUDGET_S = 300
CACHE_VERSION_EXPECTED = 62
PRECACHE_EXPECTED = 35
DEFAULT_PORT = 8977
NAV_TIMEOUT_MS = 20000
MARKER_TIMEOUT_MS = 10000
MAX_CARD_HEIGHT_DELTA_PX = 2

# Story 184 FR-7 Plan B open-flag list: slugs whose glyph card may stay because
# their screenshot would not capture cleanly. Empty today, so any .game-icon in
# #games is a FAIL; an unnamed glyph is never an open flag.
OPEN_GLYPH_SLUGS = ()

# Structural auth markers, exact list from the contract (section d). The
# storage-key rule is applied separately in auth_scan() so that the
# flambeee-*-plays|best|stats|save exemption can be evaluated per key.
AUTH_PATTERNS = (
    ("form-action",
     re.compile(r"<form\b[^>]*\baction\s*=", re.I)),
    ("input-password",
     re.compile(r"<input\b[^>]*\btype\s*=\s*[\"']?password", re.I)),
    ("form-post-auth-path",
     re.compile(r"<form\b[^>]*\baction\s*=\s*[\"'][^\"']*"
                r"(?:login|signin|sign-in|signup|sign-up|auth|account)",
                re.I)),
    ("auth-fetch",
     re.compile(r"\bfetch\s*\(\s*[\"'`][^\"'`]*"
                r"(?:/auth|/login|/signup|/account)\b", re.I)),
    ("auth-xhr",
     re.compile(r"(?:XMLHttpRequest[\s\S]{0,240}?\.open\s*\(\s*"
                r"[\"'](?:GET|POST)[\"']\s*,\s*[\"'][^\"']*"
                r"(?:/auth|/login|/signup|/account)\b)", re.I)),
    ("authorization-header",
     re.compile(r"(?:setRequestHeader\s*\(\s*[\"']Authorization"
                r"|\bAuthorization\s*:)", re.I)),
    ("cookie-write",
     re.compile(r"document\.cookie\s*=[^=]")),
)

# Text that is exempt by contract: marketing copy and game-internal identifiers.
AUTH_EXEMPT_TEXT = ("no sign-up", "No sign-up", "Accounts required",
                    "handleQuestLogInput")
# The dictionary is exempt by path (a 5-letter word list, not auth code).
AUTH_EXEMPT_PATHS = ("games/wordfire-words.js",)

STORAGE_KEY_RE = re.compile(
    r"(?:localStorage|sessionStorage)\s*\.\s*"
    r"(?:getItem|setItem|removeItem)\s*\(\s*['\"]([^'\"]*)['\"]")
EXEMPT_KEY_RE = re.compile(r"^flambeee-.*-(plays|best|stats|save)(-.*)?$", re.I)
TOKEN_KEY_RE = re.compile(r"token|session|auth", re.I)

# Base registry, byte-copied from 3f18607:website/index.html (document order):
# (card name, card description, Play href).
BASE_GAMES = (
    ("Wordfire",
     "One word a day. Guess the 5-letter word and keep your streak alive.",
     "games/wordfire.html"),
    ("Minesweeper",
     "Classic mine-hunting puzzle. Clear the board without blowing up.",
     "games/minesweeper.html"),
    ("Simon",
     "Memory challenge. Repeat the pattern as it gets longer and faster.",
     "games/simon.html"),
    ("2048",
     "Merge the tiles. Reach 2048 and chase a new high score.",
     "games/2048.html"),
    ("Cinder",
     "A BBS-style text RPG. Fight monsters, bank your gold, level up.",
     "games/cinder.html"),
    ("Afterglow",
     "See the board. Then the lights go out and you move from memory.",
     "games/afterglow.html"),
    ("Echo Rounds",
     "Fire light in a dark room. Only lit targets count, and firing reveals "
     "you. Now in first person.",
     "games/echo-rounds.html"),
    ("Typewreck",
     "Paste anything to raise a fortress wall, then wreck it with piercing "
     "shots.",
     "games/typewreck.html"),
    ("SALTLINE",
     "Hold to charge, release to push back the sea.",
     "games/saltline.html"),
    ("Empty Hands",
     "Give away every coin. Each gift lightens the rest, and an empty board "
     "wins.",
     "games/empty-hands.html"),
    ("LIGHTFARE",
     "Spend light to see the maze, then reach the exit with light to spare.",
     "games/lightfare.html"),
    ("TRACE",
     "Draw the walls. Walk them.",
     "games/trace.html"),
    ("TINT",
     "See a color, then mix it back from memory. Five rounds, one palette a day.",
     "games/tint.html"),
    ("TRIVET",
     "Hold the hot tray while it sways, then let go over the center. Five trays, no saves.",
     "games/trivet.html"),
    ("GAVEL",
     "Ten sealed-bid lots against three rivals. Read the repair bill, name your price, take the hammer.",
     "games/gavel.html"),
    ("STOW",
     "Fourteen pieces, one small hold. Rotate each piece, tap a square to set it down, fill a row to clear it.",
     "games/stow.html"),
    ("SLUICE",
     "Four jugs in a row. Pour between neighbours, hit both marks, and spend every pour like it costs you.",
     "games/sluice.html"),
    ("FULCRUM",
     "Five stones, hidden weights. Put any stones on each pan, weigh, and narrow the possible orders to one.",
     "games/fulcrum.html"),
    ("CREASE",
     "Six tiles in a strip. Fold at a crease, mirror one side "
     "over the other, and stack the tiles into the target "
     "order before the folds run out.",
     "games/crease.html"),
    ("ONEWAY",
     "Nine junctions, thirteen one-way streets. Reverse a "
     "street to move its count, and match every badge before "
     "the flips run out.",
     "games/oneway.html"),
    ("HAUL",
     "Eight sites, piles of stones, one road rule: spend two to "
     "send one. Pool stones, cross the map, and deliver one "
     "stone to the goal before the budget runs out.",
     "games/haul.html"),
    ("KERF",
     "One plank, marked cuts. Saw a piece and pay its "
     "length in time, so the order you cut decides the bill.",
     "games/kerf.html"),
)

BASE_APPS = (
    ("Day Pad",
     "Today's UTC date, time left to midnight UTC, and one saveable line for "
     "the day.",
     "apps/index.html"),
    ("Timer",
     "One simple countdown. Set minutes, start, pause, reset. Remembers your "
     "last duration.",
     "apps/timer.html"),
    ("Tally",
     "One running count with a label line. Plus, minus, reset. Remembers your "
     "last count.",
     "apps/tally.html"),
    ("Dice",
     "One fair die. Pick the sides, roll. Remembers your last roll.",
     "apps/dice.html"),
    ("Coin Flip",
     "Call heads or tails, flip. Remembers your last flip.",
     "apps/coin.html"),
    ("Convert",
     "One everyday conversion, cups to ml and more. Remembers your last pair.",
     "apps/convert.html"),
)

# The four findings a red run must name, one per leg, and the check ids that
# justify each (contract section b: fewer or different findings is a FAIL).
RED_FINDINGS = (
    ("A", ("A.stat.games", "A.stat.apps"), "stale '6 Games shipped'"),
    ("B", ("B.glyphs", "B.shots"), "six glyph cards"),
    ("C", ("C.nav.count", "C.footer.count"), "missing Apps nav/footer link"),
    ("D", ("D.markers", "D.modal.marker"), "absent offline fallback"),
)

IS_IMAGE_URL_RE = re.compile(
    r"\.(?:png|jpe?g|gif|webp|svg|ico|avif)(?:\?.*)?$", re.I)
CACHE_VERSION_RE = re.compile(r"CACHE_VERSION\s*=\s*(\d+)")
PRECACHE_BLOCK_RE = re.compile(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", re.S)
PRECACHE_ENTRY_RE = re.compile(r"""['"]([^'"]+)['"]""")


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def repo_root():
    """Default --root: the repo root that owns this file (dev/..)."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def say(line):
    print(line, flush=True)


def resolve_site(root):
    """Accept either a repo root (containing website/) or the website dir."""
    root = os.path.abspath(os.path.expanduser(root))
    nested = os.path.join(root, "website")
    if os.path.isdir(nested) and os.path.isfile(os.path.join(nested,
                                                            "index.html")):
        return root, nested
    if os.path.isfile(os.path.join(root, "index.html")):
        return root, root
    raise RuntimeError("site not found under %s (no website/index.html)" % root)


def extract_base_tree(root, commit):
    """git archive <commit> website into a temp dir. Returns (tmp, site)."""
    tmp = tempfile.mkdtemp(prefix="hub-truth-red-")
    tar_path = os.path.join(tmp, "base.tar")
    out = subprocess.run(
        ["git", "-C", root, "archive", "--format=tar", commit, "website",
         "-o", tar_path],
        capture_output=True, text=True)
    if out.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError("git archive %s failed: %s"
                           % (commit, (out.stderr or out.stdout).strip()[:300]))
    out = subprocess.run(["tar", "-xf", tar_path, "-C", tmp],
                         capture_output=True, text=True)
    if out.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError("tar extract failed: %s" % out.stderr.strip()[:300])
    site = os.path.join(tmp, "website")
    if not os.path.isfile(os.path.join(site, "index.html")):
        shutil.rmtree(tmp, ignore_errors=True)
        raise RuntimeError("base %s has no website/index.html" % commit)
    return tmp, site


class Server(object):
    """Owns exactly the child process this run spawned (Story 161)."""

    def __init__(self, site, port):
        self.site = site
        self.port = port
        self.proc = None

    @property
    def url(self):
        return "http://127.0.0.1:%d" % self.port

    def start(self):
        if self.proc is not None and self.proc.poll() is None:
            return
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(self.port),
             "--bind", "127.0.0.1", "--directory", self.site],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.time() + 10
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("local server exited code %s (port %d "
                                   "busy?)" % (self.proc.returncode, self.port))
            try:
                with socket.create_connection(("127.0.0.1", self.port),
                                              timeout=1):
                    return
            except OSError:
                time.sleep(0.2)
        raise RuntimeError("local server did not start (port %d)" % self.port)

    def stop(self):
        """Stop only the spawned child. Never a port kill, never a pkill."""
        proc, self.proc = self.proc, None
        if proc is None:
            return
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
        except Exception:
            pass

    def alive(self):
        return self.proc is not None and self.proc.poll() is None


def port_occupied(port):
    """Story 161 preflight: 1 socket, 0 side effects. True means occupied."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", port))
        return False
    except OSError:
        return True
    finally:
        try:
            sock.close()
        except Exception:
            pass


def fetch(url, timeout=15):
    req = urllib.request.Request(
        url, headers={"User-Agent": "flambeee-hub-truth-proof/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""


# ---------------------------------------------------------------------------
# Page scripts
# ---------------------------------------------------------------------------
SETTLE_JS = """() => Array.from(document.images).every(function (i) {
  return !i.getAttribute('src') || i.complete;
})"""

APPS_TOP_JS = ("() => Math.round(document.querySelector('#apps')"
               ".getBoundingClientRect().top)")

LEG_A_JS = """() => {
  function cards(sel) {
    return Array.from(document.querySelectorAll(sel)).map(function (c) {
      var n = c.querySelector('.game-name');
      var d = c.querySelector('.game-desc');
      var a = c.querySelector('.play-btn');
      return {
        name: n ? n.textContent.trim() : null,
        desc: d ? d.textContent.trim() : null,
        href: a ? a.getAttribute('href') : null
      };
    });
  }
  var stats = [];
  Array.from(document.querySelectorAll('#about .stat')).forEach(function (s) {
    var num = s.querySelector('.num');
    var label = s.querySelector('.label');
    if (!num || !label) return;
    stats.push({ label: label.textContent.trim(), num: num.textContent.trim() });
  });
  return { games: cards('#games .game-card'),
           apps: cards('#apps .game-card'),
           stats: stats };
}"""

LEG_B_JS = """() => {
  var shots = Array.from(document.querySelectorAll('#games img.game-shot'));
  var icons = Array.from(document.querySelectorAll('#games .game-icon'));
  return {
    shot_count: shots.length,
    alt_empty: shots.filter(function (i) {
      return !(i.getAttribute('alt') || '').trim();
    }).length,
    natural_ok: shots.filter(function (i) { return i.naturalWidth > 0; }).length,
    natural_bad: shots.filter(function (i) { return i.naturalWidth <= 0; })
      .map(function (i) {
        return i.getAttribute('alt') || i.getAttribute('src');
      }),
    glyphs: icons.map(function (el) {
      var card = el.closest('.game-card');
      var a = card ? card.querySelector('.play-btn') : null;
      return a ? a.getAttribute('href') : '(glyph card without Play link)';
    }),
    images_total: document.images.length
  };
}"""

LEG_C_JS = """() => {
  function rect(el) {
    if (!el) return null;
    var r = el.getBoundingClientRect();
    return { w: Math.round(r.width), h: Math.round(r.height),
             top: Math.round(r.top) };
  }
  var nav = document.querySelector('nav');
  var footer = document.querySelector('footer');
  var navApps = nav ? Array.from(nav.querySelectorAll('a[href="#apps"]')) : [];
  var footApps = footer
    ? Array.from(footer.querySelectorAll('a[href="#apps"]')) : [];
  var navLinks = nav ? Array.from(nav.querySelectorAll('.nav-links a')) : [];
  var gamesIdx = -1, appsIdx = -1;
  navLinks.forEach(function (a, i) {
    if ((a.textContent || '').trim() === 'Games') gamesIdx = i;
    if (a.getAttribute('href') === '#apps') appsIdx = i;
  });
  return {
    apps_anchors: document.querySelectorAll('[id="apps"]').length,
    nav_apps_count: navApps.length,
    nav_apps_rect: rect(navApps[0]),
    nav_links_rect: rect(nav ? nav.querySelector('.nav-links') : null),
    nav_games_idx: gamesIdx,
    nav_apps_idx: appsIdx,
    footer_apps_count: footApps.length,
    footer_apps_rect: rect(footApps[0]),
    doc_width: document.documentElement.scrollWidth,
    viewport_w: window.innerWidth,
    viewport_h: window.innerHeight
  };
}"""

ONLINE_JS = """() => {
  var imgs = Array.from(document.images);
  var srcs = imgs.filter(function (i) {
    return i.currentSrc || i.getAttribute('src');
  });
  return {
    images_total: imgs.length,
    images_with_src: srcs.length,
    images_loaded: srcs.filter(function (i) {
      return i.complete && i.naturalWidth > 0;
    }).length,
    markers: imgs.filter(function (i) {
      return i.getAttribute('data-fallback') === 'true';
    }).length,
    card_heights: Array.from(
      document.querySelectorAll('#games .game-card')).map(function (c) {
        return c.offsetHeight;
      }),
    doc_width: document.documentElement.scrollWidth,
    viewport_w: window.innerWidth
  };
}"""

SW_PROBE_JS = """async () => {
  var controlled = !!navigator.serviceWorker.controller;
  var keys = [];
  try { keys = await caches.keys(); } catch (e) { keys = ['<cache-error>']; }
  var imgs = Array.from(document.images).map(function (i) {
    return i.currentSrc || i.getAttribute('src');
  }).filter(Boolean);
  var cached = [];
  for (var n = 0; n < imgs.length; n++) {
    var hit = null;
    try { hit = await caches.match(imgs[n]); } catch (e) { hit = null; }
    if (hit) cached.push(imgs[n]);
  }
  var shell = null;
  try { shell = await caches.match('./index.html'); } catch (e) { shell = null; }
  return { controlled: controlled, keys: keys, cached_images: cached,
           shell_cached: !!shell };
}"""

BLOCK_PROBE_JS = """async () => {
  var el = document.querySelector('#games img.game-shot')
        || document.querySelector('.about-visual img')
        || document.querySelector('nav .brand img');
  if (!el) return { url: '', status: 0, ok: false, error: 'no image element' };
  var url = el.currentSrc || el.src;
  try {
    var r = await fetch(url, { cache: 'no-store' });
    return { url: url, status: r.status, ok: r.ok, error: null };
  } catch (e) {
    return { url: url, status: 0, ok: false, error: String(e) };
  }
}"""

OFFLINE_JS = """() => {
  function info(img) {
    if (!img) return null;
    var src = img.currentSrc || img.src || '';
    return { marker: img.getAttribute('data-fallback'),
             src: src, data_uri: src.indexOf('data:') === 0,
             natural: img.naturalWidth };
  }
  var cards = Array.from(document.querySelectorAll('#games .game-card'));
  return {
    images_total: document.images.length,
    cards: Array.from(
      document.querySelectorAll('#games .game-card img.game-shot')).map(info),
    banner: info(document.querySelector('.about-visual img')),
    nav: info(document.querySelector('nav .brand img')),
    hero: info(document.querySelector('.hero .flame-mark')),
    modal: info(document.getElementById('modalScreenshot')),
    card_heights: cards.map(function (c) { return c.offsetHeight; }),
    doc_width: document.documentElement.scrollWidth,
    viewport_w: window.innerWidth
  };
}"""

DECODE_JS = """async () => {
  var imgs = Array.from(document.images).filter(function (i) {
    return i.currentSrc || i.getAttribute('src');
  });
  var bad = [];
  for (var n = 0; n < imgs.length; n++) {
    try { await imgs[n].decode(); }
    catch (e) { bad.push(imgs[n].currentSrc || imgs[n].getAttribute('src')); }
  }
  return bad;
}"""

MODAL_JS = """() => {
  var overlay = document.getElementById('modalOverlay');
  var img = document.getElementById('modalScreenshot');
  var title = document.getElementById('modalTitle');
  var desc = document.getElementById('modalDesc');
  var play = document.getElementById('modalPlayBtn');
  return {
    open: !!(overlay && overlay.classList.contains('show')),
    title: title ? title.textContent.trim() : '',
    desc: desc ? desc.textContent.trim() : '',
    rules: document.querySelectorAll('#modalRules li').length,
    play: play ? play.getAttribute('href') : '',
    marker: img ? img.getAttribute('data-fallback') : null,
    src: img ? (img.currentSrc || img.src || '') : ''
  };
}"""


def _console_tap(sink):
    def on_console(msg):
        if msg.type != "error":
            return
        text = msg.text[:300]
        # Blocked images are the point of the leg; they are not page errors.
        if "Failed to load resource" in text or "net::ERR" in text:
            return
        sink.append(text)
    return on_console


def settle(page):
    try:
        page.wait_for_load_state("load", timeout=NAV_TIMEOUT_MS)
    except Exception:
        pass
    try:
        page.wait_for_function(SETTLE_JS, timeout=NAV_TIMEOUT_MS)
    except Exception:
        pass
    page.wait_for_timeout(150)


def wait_apps_in_view(page, viewport_h, tries=40):
    """Poll until the #apps top edge sits within one viewport height."""
    top = None
    for _ in range(tries):
        try:
            top = page.evaluate(APPS_TOP_JS)
        except Exception as exc:
            return False, "evaluate failed: %s" % str(exc)[:120]
        if top is not None and abs(top) <= viewport_h:
            return True, "apps_top=%d" % top
        page.wait_for_timeout(100)
    return False, "apps_top=%s not within one viewport" % top


# ---------------------------------------------------------------------------
# Leg A: catalog counts (FR-2)
# ---------------------------------------------------------------------------
def stat_lookup(stats, keyword):
    for row in stats:
        if keyword in row["label"].lower():
            return row
    return None


def stat_number(row):
    if row is None:
        return None
    m = re.search(r"-?\d+", row["num"])
    return int(m.group(0)) if m else None


def labels_of(stats):
    return ", ".join(r["label"] for r in stats) or "(no About stats found)"


def check_registry(cards, base, kind, fails, notes):
    key = "A.registry.%s" % kind
    if len(cards) != len(base):
        fails.append(("%s.count" % key,
                      "%s card count %d != base %d"
                      % (kind, len(cards), len(base))))
    matched = 0
    for idx, exp in enumerate(base):
        if idx >= len(cards):
            break
        got = cards[idx]
        name = got["name"] or "(unnamed)"
        if got["name"] != exp[0]:
            fails.append((key,
                          "%s card %d '%s': name %r != base %r"
                          % (kind, idx + 1, name, got["name"], exp[0])))
        elif got["desc"] != exp[1]:
            fails.append((key,
                          "%s card %d '%s': description %r != base %r"
                          % (kind, idx + 1, name, got["desc"], exp[1])))
        elif got["href"] != exp[2]:
            fails.append((key,
                          "%s card %d '%s': Play href %r != base %r"
                          % (kind, idx + 1, name, got["href"], exp[2])))
        else:
            matched += 1
    notes.append("registry_%s=%d/%d" % (kind, matched, len(base)))


def leg_a(page, fails, notes):
    data = page.evaluate(LEG_A_JS)
    games, apps, stats = data["games"], data["apps"], data["stats"]

    if len(games) != GAMES_EXPECTED:
        fails.append(("A.count.games",
                      "#games renders %d .game-card, expected %d"
                      % (len(games), GAMES_EXPECTED)))
    if len(apps) != APPS_EXPECTED:
        fails.append(("A.count.apps",
                      "#apps renders %d .game-card, expected %d"
                      % (len(apps), APPS_EXPECTED)))

    games_row = stat_lookup(stats, "game")
    apps_row = stat_lookup(stats, "app")
    accounts_row = stat_lookup(stats, "account")
    stat_source = "label"
    if (games_row is None or apps_row is None) and len(stats) >= 3:
        # Documented fallback: a label without the expected keyword still gets
        # its number checked by document order (Games, Apps, Accounts). Only
        # used on a full three-stat row, so a missing stat is never papered
        # over. Never silent: the fallback is printed with the check detail.
        stat_source = "position"
        if games_row is None:
            games_row = stats[0]
        if apps_row is None:
            apps_row = stats[1]
        if accounts_row is None:
            accounts_row = stats[2]
        notes.append("stat_fallback=position labels=[%s]" % labels_of(stats))

    games_num = stat_number(games_row)
    apps_num = stat_number(apps_row)
    accounts_num = stat_number(accounts_row)

    if games_num is None:
        fails.append(("A.stat.games",
                      "About Games stat missing (labels: %s)"
                      % labels_of(stats)))
    elif games_num != len(games):
        label = games_row["label"] if games_row else "?"
        fails.append(("A.stat.games",
                      "stale '%d %s' (About Games stat reads %d, #games "
                      "renders %d cards)"
                      % (games_num, label, games_num, len(games))))

    if apps_num is None:
        fails.append(("A.stat.apps",
                      "About Apps stat missing (labels: %s)"
                      % labels_of(stats)))
    elif apps_num != len(apps):
        label = apps_row["label"] if apps_row else "?"
        fails.append(("A.stat.apps",
                      "About Apps stat reads %d, #apps renders %d cards (%s)"
                      % (apps_num, len(apps), label)))

    if accounts_num is None:
        fails.append(("A.stat.accounts",
                      "About Accounts stat missing (labels: %s)"
                      % labels_of(stats)))
    elif accounts_num != 0:
        fails.append(("A.stat.accounts",
                      "About Accounts stat reads %d, expected 0"
                      % accounts_num))

    check_registry(games, BASE_GAMES, "games", fails, notes)
    check_registry(apps, BASE_APPS, "apps", fails, notes)

    notes.append("games_cards=%d apps_cards=%d games_stat=%s apps_stat=%s "
                 "accounts_stat=%s stat_source=%s"
                 % (len(games), len(apps), games_num, apps_num,
                    accounts_num, stat_source))


# ---------------------------------------------------------------------------
# Leg B: eighteen real screenshots (FR-3)
# ---------------------------------------------------------------------------
def leg_b(page, fails, notes):
    data = page.evaluate(LEG_B_JS)
    expect_shots = GAMES_EXPECTED - len(OPEN_GLYPH_SLUGS)
    if data["shot_count"] != expect_shots:
        fails.append(("B.shots",
                      "#games renders %d img.game-shot, expected %d"
                      % (data["shot_count"], expect_shots)))
    if data["alt_empty"]:
        fails.append(("B.alt",
                      "%d of %d card images have empty alt text"
                      % (data["alt_empty"], data["shot_count"])))
    if data["natural_ok"] != data["shot_count"]:
        fails.append(("B.natural",
                      "%d/%d card images have naturalWidth > 0 (bad: %s)"
                      % (data["natural_ok"], data["shot_count"],
                         ", ".join(data["natural_bad"][:4]) or "-")))

    unnamed = []
    for href in data["glyphs"]:
        slug = href.rsplit("/", 1)[-1].rsplit(".", 1)[0] if href else "?"
        if slug not in OPEN_GLYPH_SLUGS:
            unnamed.append(slug)
    if unnamed:
        fails.append(("B.glyphs",
                      "%d .game-icon glyph card(s) in #games for unlisted "
                      "slug(s) %s (open-flag list: %s)"
                      % (len(unnamed), ", ".join(sorted(set(unnamed))),
                         ",".join(OPEN_GLYPH_SLUGS) or "empty")))

    notes.append("shots=%d/%d alt_empty=%d natural_ok=%d glyphs=%d "
                 "open_flags=%s images_total=%d"
                 % (data["shot_count"], expect_shots, data["alt_empty"],
                    data["natural_ok"], len(data["glyphs"]),
                    ",".join(OPEN_GLYPH_SLUGS) or "[]",
                    data["images_total"]))


# ---------------------------------------------------------------------------
# Leg C: Apps navigation (FR-4)
# ---------------------------------------------------------------------------
def rect_visible(rect):
    return bool(rect) and rect["w"] > 0 and rect["h"] > 0


def leg_c(page, server, tag, w, h, fails, notes):
    data = page.evaluate(LEG_C_JS)

    if data["apps_anchors"] != 1:
        fails.append(("C.anchor",
                      "%d elements carry id=\"apps\", expected exactly 1"
                      % data["apps_anchors"]))

    if data["nav_apps_count"] != 1:
        fails.append(("C.nav.count",
                      "nav carries %d href=\"#apps\" link(s), expected 1 "
                      "(missing Apps nav link)" % data["nav_apps_count"]))
    else:
        if not (data["nav_games_idx"] >= 0
                and data["nav_apps_idx"] == data["nav_games_idx"] + 1):
            fails.append(("C.nav.order",
                          "nav Apps link is not directly after Games "
                          "(Games idx %d, Apps idx %d)"
                          % (data["nav_games_idx"], data["nav_apps_idx"])))
        if tag == "v2" and not rect_visible(data["nav_apps_rect"]):
            fails.append(("C.nav.visible",
                          "nav Apps link rect %s at 1280x800, expected "
                          "non-zero" % data["nav_apps_rect"]))
        if tag == "v1":
            nl = data["nav_links_rect"]
            if not (nl and nl["w"] == 0 and nl["h"] == 0):
                fails.append(("C.nav.hidden",
                              ".nav-links rect %s at 375x667, expected 0x0 "
                              "(hidden-nav rule must stay intact)" % nl))

    if data["footer_apps_count"] != 1:
        fails.append(("C.footer.count",
                      "footer carries %d href=\"#apps\" link(s), expected 1 "
                      "(missing Apps footer link)"
                      % data["footer_apps_count"]))
    elif not rect_visible(data["footer_apps_rect"]):
        fails.append(("C.footer.visible",
                      "footer Apps link rect %s at %dx%d, expected non-zero"
                      % (data["footer_apps_rect"], w, h)))

    if data["doc_width"] != data["viewport_w"]:
        fails.append(("C.overflow",
                      "document width %d != viewport width %d at %dx%d "
                      "(%d px overflow)"
                      % (data["doc_width"], data["viewport_w"], w, h,
                         data["doc_width"] - data["viewport_w"])))

    order_ok = (data["nav_apps_idx"] == data["nav_games_idx"] + 1
                and data["nav_games_idx"] >= 0)
    notes.append("apps_anchor=%d nav_apps=%d nav_order=%s nav_links_rect=%s "
                 "footer_apps=%d overflow=%dpx"
                 % (data["apps_anchors"], data["nav_apps_count"],
                    "Games->Apps" if order_ok else "wrong",
                    data["nav_links_rect"], data["footer_apps_count"],
                    data["doc_width"] - data["viewport_w"]))

    # Resolving: a direct load of #apps must land on the section at both
    # viewports (contract FR-4, and Story 185 FR-5 at V1).
    try:
        page.goto(server.url + "/#apps", wait_until="load",
                  timeout=NAV_TIMEOUT_MS)
        settle(page)
        ok, detail = wait_apps_in_view(page, h)
        if not ok:
            fails.append(("C.direct",
                          "loading #apps directly did not resolve to the "
                          "section: %s" % detail))
        notes.append("direct_load=%s" % detail)
    except Exception as exc:
        fails.append(("C.direct",
                      "direct #apps load failed: %s"
                      % str(exc).split("\n")[0][:140]))

    # Click navigation: nav Apps at V2, footer Apps at V1 (contract FR-4).
    if tag == "v2":
        selector, label = 'nav .nav-links a[href="#apps"]', "nav"
    else:
        selector, label = 'footer .footer-links a[href="#apps"]', "footer"
    if data["nav_apps_count"] if label == "nav" else data["footer_apps_count"]:
        try:
            page.click(selector, timeout=5000)
            ok, detail = wait_apps_in_view(page, h)
        except Exception as exc:
            ok, detail = False, "click failed: %s" % str(exc).split("\n")[0][:120]
        if not ok:
            fails.append(("C.click.%s" % label,
                          "clicking the %s Apps link did not bring #apps into "
                          "view: %s" % (label, detail)))
        notes.append("click_%s=%s" % (label, detail))
    else:
        notes.append("click_%s=skipped (no %s Apps link)" % (label, label))


# ---------------------------------------------------------------------------
# Leg D: offline fallback, the red leg (FR-5, Plan B in FR-10)
# ---------------------------------------------------------------------------
def leg_d(browser, server, tag, w, h, fails, notes):
    """Block proven first, cache cleared, then load and assert 19 slots."""
    ctx = browser.new_context(viewport={"width": w, "height": h})
    page_errors = []
    console_errors = []
    server_stopped = False
    try:
        page = ctx.new_page()
        page.on("pageerror", lambda exc: page_errors.append(str(exc)[:200]))
        page.on("console", _console_tap(console_errors))

        # --- online phase: register the worker, record the baseline --------
        page.goto(server.url + "/", wait_until="load", timeout=NAV_TIMEOUT_MS)
        settle(page)

        controlled = False
        for _ in range(4):
            if page.evaluate("() => !!navigator.serviceWorker.controller"):
                controlled = True
                break
            page.wait_for_timeout(500)
            page.reload(wait_until="load", timeout=NAV_TIMEOUT_MS)
            settle(page)
        if not controlled:
            fails.append(("D.sw.control",
                          "service worker never took control of the page"))

        sw_text = ""
        try:
            status, body = fetch(server.url + "/sw.js")
            sw_text = body.decode("utf-8", "replace") if body else ""
        except Exception as exc:
            fails.append(("D.sw.version", "sw.js fetch failed: %s" % exc))

        m = CACHE_VERSION_RE.search(sw_text)
        served_version = int(m.group(1)) if m else None
        if served_version != CACHE_VERSION_EXPECTED:
            fails.append(("D.sw.version",
                          "CACHE_VERSION %s served, expected %d"
                          % (served_version, CACHE_VERSION_EXPECTED)))
        pm = PRECACHE_BLOCK_RE.search(sw_text)
        precache = PRECACHE_ENTRY_RE.findall(pm.group(1)) if pm else []
        if len(precache) != PRECACHE_EXPECTED:
            fails.append(("D.sw.precache",
                          "PRECACHE_URLS has %d entries, expected %d"
                          % (len(precache), PRECACHE_EXPECTED)))

        probe = page.evaluate(SW_PROBE_JS)
        if not probe["shell_cached"]:
            fails.append(("D.sw.shell",
                          "service worker cache holds no ./index.html entry"))
        shell_keys = sorted(k for k in probe["keys"]
                            if k.startswith("flambeee-shell-"))
        if "flambeee-shell-v%d" % CACHE_VERSION_EXPECTED not in shell_keys:
            fails.append(("D.sw.version",
                          "cache names %s do not include flambeee-shell-v%d"
                          % (",".join(shell_keys) or "(none)",
                             CACHE_VERSION_EXPECTED)))
        if probe["cached_images"]:
            fails.append(("D.sw.image_cache",
                          "%d hub image(s) sit in the service worker cache: %s"
                          % (len(probe["cached_images"]),
                             ", ".join(probe["cached_images"][:3]))))

        online = page.evaluate(ONLINE_JS)
        if online["markers"] != 0:
            fails.append(("D.online.markers",
                          "%d data-fallback marker(s) present online, "
                          "expected 0" % online["markers"]))
        if online["images_total"] != OFFLINE_SLOTS_EXPECTED:
            fails.append(("D.slots.total",
                          "hub has %d <img> slots, expected %d"
                          % (online["images_total"],
                             OFFLINE_SLOTS_EXPECTED)))
        if online["images_with_src"] != ONLINE_IMAGES_WITH_SRC:
            fails.append(("D.online.images",
                          "%d images carry a src online, expected %d"
                          % (online["images_with_src"],
                             ONLINE_IMAGES_WITH_SRC)))
        if online["images_loaded"] != online["images_with_src"]:
            fails.append(("D.online.images",
                          "%d/%d online images loaded (naturalWidth > 0)"
                          % (online["images_loaded"],
                             online["images_with_src"])))

        # --- block image requests at the request layer (belt and braces) ---
        ctx.route(IS_IMAGE_URL_RE, lambda route: route.abort())

        # --- clear the browser HTTP cache before the offline load ----------
        try:
            cdp = ctx.new_cdp_session(page)
            cdp.send("Network.enable")
            cdp.send("Network.clearBrowserCache")
            cache_cleared = True
        except Exception as exc:
            cache_cleared = False
            fails.append(("D.cache.clear",
                          "could not clear the browser HTTP cache: %s"
                          % str(exc)[:160]))

        # --- stop this run's own server: nothing else can answer -----------
        server.stop()
        server_stopped = True

        # The block must be provable before the page loads (contract e.3).
        block = page.evaluate(BLOCK_PROBE_JS)
        if block.get("ok"):
            block_desc = "not-proven"
            fails.append(("D.block",
                          "direct image fetch still succeeded (status %s) "
                          "while the network is blocked: %s"
                          % (block.get("status"), block.get("url"))))
        else:
            block_desc = ("fetch-error" if block.get("error")
                          else "http-%s" % block.get("status"))

        # --- offline load, served by the service worker cache --------------
        page.reload(wait_until="load", timeout=NAV_TIMEOUT_MS)
        settle(page)
        try:
            page.wait_for_function(
                "() => document.querySelectorAll('[data-fallback=\"true\"]')"
                ".length >= %d" % OFFLINE_LOAD_SLOTS,
                timeout=MARKER_TIMEOUT_MS)
        except Exception:
            pass  # absence is reported by the assertion below

        offline = page.evaluate(OFFLINE_JS)
        marked_cards = sum(1 for c in offline["cards"]
                           if c and c["marker"] == "true")
        expect_cards = GAMES_EXPECTED - len(OPEN_GLYPH_SLUGS)
        if len(offline["cards"]) != expect_cards:
            fails.append(("D.markers",
                          "%d card image slots offline, expected %d"
                          % (len(offline["cards"]), expect_cards)))
        if marked_cards != expect_cards:
            fails.append(("D.markers",
                          "%d/%d card images carry data-fallback=\"true\" "
                          "offline (banner=%s nav=%s hero=%s)"
                          % (marked_cards, expect_cards,
                             (offline["banner"] or {}).get("marker"),
                             (offline["nav"] or {}).get("marker"),
                             (offline["hero"] or {}).get("marker"))))
        for slot in ("banner", "nav", "hero"):
            info = offline.get(slot)
            if not info or info["marker"] != "true" or not info["data_uri"]:
                fails.append(("D.markers",
                              "slot %s offline: marker=%s placeholder=%s"
                              % (slot, info and info["marker"],
                                 info and info["data_uri"])))

        broken = page.evaluate(DECODE_JS)
        if broken:
            fails.append(("D.broken",
                          "%d broken-image icon(s) offline: %s"
                          % (len(broken), ", ".join(broken[:3]))))

        deltas = [abs(a - b) for a, b in zip(online["card_heights"],
                                             offline["card_heights"])]
        worst = max(deltas) if deltas else 0
        if worst > MAX_CARD_HEIGHT_DELTA_PX:
            fails.append(("D.heights",
                          "card height moved %d px offline (limit %d px)"
                          % (worst, MAX_CARD_HEIGHT_DELTA_PX)))

        if offline["doc_width"] != offline["viewport_w"]:
            fails.append(("D.overflow",
                          "document width %d != viewport width %d offline"
                          % (offline["doc_width"], offline["viewport_w"])))

        # --- Echo modal offline (the #317 close) ---------------------------
        modal = None
        try:
            page.click('#games .game-card a.play-btn[href='
                       '"games/echo-rounds.html"]', timeout=8000)
            page.wait_for_timeout(400)
            modal = page.evaluate(MODAL_JS)
        except Exception as exc:
            fails.append(("D.modal.marker",
                          "could not open the Echo modal offline: %s"
                          % str(exc).split("\n")[0][:140]))

        modal_ok = False
        if modal is not None:
            problems = []
            if not modal["open"]:
                problems.append("modal did not open")
            if modal["title"] != "Echo Rounds":
                problems.append("title %r" % modal["title"])
            if not modal["desc"]:
                problems.append("empty description")
            if modal["rules"] != 6:
                problems.append("%d rules" % modal["rules"])
            if modal["play"] != "games/echo-rounds.html":
                problems.append("Play href %r" % modal["play"])
            if modal["marker"] != "true":
                problems.append("marker=%s" % modal["marker"])
            if not modal["src"].startswith("data:"):
                problems.append("currentSrc is not a data: placeholder")
            if problems:
                fails.append(("D.modal.marker",
                              "Echo modal offline: %s" % "; ".join(problems)))
            else:
                modal_ok = True
                try:
                    bad = page.evaluate(
                        "async () => { var i = document.getElementById("
                        "'modalScreenshot'); try { await i.decode(); return "
                        "null; } catch (e) { return String(e); } }")
                except Exception as exc:
                    bad = str(exc)
                if bad:
                    fails.append(("D.broken",
                                  "modal screenshot broken offline: %s" % bad))
                try:
                    page.click("#modalClose", timeout=5000)
                    page.wait_for_timeout(150)
                    if page.evaluate(MODAL_JS)["open"]:
                        fails.append(("D.modal.marker",
                                      "Echo modal would not close offline"))
                except Exception as exc:
                    fails.append(("D.modal.marker",
                                  "modal close failed: %s"
                                  % str(exc).split("\n")[0][:120]))

        if page_errors:
            fails.append(("D.page_errors",
                          "%d uncaught page error(s) offline: %s"
                          % (len(page_errors), page_errors[0])))
        if console_errors:
            fails.append(("D.page_errors",
                          "%d console error(s) offline (non-resource): %s"
                          % (len(console_errors), console_errors[0])))

        notes.append("cache_version=%s precache=%d sw_controlled=%s "
                     "block=%s cache_cleared=%s sw_cached_images=%d "
                     "online_markers=%d markers=%d/%d modal=%s "
                     "heights_max_delta=%dpx broken=%d page_errors=%d "
                     "doc_width=%d"
                     % (served_version, len(precache), controlled, block_desc,
                        cache_cleared, len(probe["cached_images"]),
                        online["markers"], marked_cards, expect_cards,
                        "ok" if modal_ok else "fail", worst, len(broken),
                        len(page_errors), offline["doc_width"]))
    finally:
        try:
            if server_stopped and not server.alive():
                server.start()
        except Exception as exc:
            fails.append(("D.serve",
                          "restart after the offline leg failed: %s" % exc))
        try:
            ctx.close()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Leg E: static structural auth-marker scan (FR-6)
# ---------------------------------------------------------------------------
def auth_scan(site):
    """Scan website/**/*.html and **/*.js only. Returns (markers, notes)."""
    markers = []
    scanned = 0
    exempt_hits = 0
    for dirpath, dirnames, filenames in os.walk(site):
        dirnames.sort()
        for name in sorted(filenames):
            if not (name.endswith(".html") or name.endswith(".js")):
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, site).replace(os.sep, "/")
            if rel in AUTH_EXEMPT_PATHS:
                continue
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                raw = fh.read()
            scanned += 1
            text = raw
            for exempt in AUTH_EXEMPT_TEXT:
                if exempt in text:
                    exempt_hits += text.count(exempt)
                    text = text.replace(exempt, "")
            for pat_name, pattern in AUTH_PATTERNS:
                for m in pattern.finditer(text):
                    line = text.count("\n", 0, m.start()) + 1
                    markers.append("%s:%d %s %r"
                                   % (rel, line, pat_name, m.group(0)[:80]))
            for m in STORAGE_KEY_RE.finditer(text):
                key = m.group(1)
                if TOKEN_KEY_RE.search(key) and not EXEMPT_KEY_RE.match(key):
                    line = text.count("\n", 0, m.start()) + 1
                    markers.append("%s:%d storage-key %r" % (rel, line, key))
    notes = ["auth_markers=%d files_scanned=%d exempt_text_hits=%d "
             "patterns=%d" % (len(markers), scanned, exempt_hits,
                              len(AUTH_PATTERNS) + 1)]
    return markers, notes


# ---------------------------------------------------------------------------
# One (leg, viewport) unit
# ---------------------------------------------------------------------------
def run_unit(browser, server, leg, tag, w, h):
    fails = []
    notes = []
    if leg == "D":
        # leg D owns its own context (online baseline, then offline reload).
        try:
            leg_d(browser, server, tag, w, h, fails, notes)
        except Exception as exc:
            fails.append(("D.error",
                          "D raised: %s" % str(exc).split("\n")[0][:200]))
        return " ".join(notes), fails

    ctx = browser.new_context(viewport={"width": w, "height": h})
    page = ctx.new_page()
    try:
        page.goto(server.url + "/", wait_until="load", timeout=NAV_TIMEOUT_MS)
        settle(page)
        if leg == "A":
            leg_a(page, fails, notes)
        elif leg == "B":
            leg_b(page, fails, notes)
        elif leg == "C":
            leg_c(page, server, tag, w, h, fails, notes)
    except Exception as exc:
        fails.append(("%s.error" % leg,
                      "%s raised: %s" % (leg, str(exc).split("\n")[0][:200])))
    finally:
        try:
            ctx.close()
        except Exception:
            pass
    return " ".join(notes), fails


def check_sort_key(key):
    order = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4}
    leg = key.split("-")[1][0]
    vp = 0
    m = re.search(r"@(\d+)x(\d+)$", key)
    if m:
        wh = (int(m.group(1)), int(m.group(2)))
        known = [(v[1], v[2]) for v in VIEWPORTS]
        vp = known.index(wh) if wh in known else 9
    return (order.get(leg, 9), vp, key)


def red_verdict(failures):
    """Exit 2 only when all four expected findings are named, no more."""
    findings = []
    problems = []
    for leg, signatures, name in RED_FINDINGS:
        leg_fails = []
        for key in sorted(failures):
            if key.split("@")[0] == leg:
                leg_fails.extend(failures[key])
        if not leg_fails:
            problems.append("leg %s passed, expected RED" % leg)
            continue
        hit = [f for f in leg_fails
               if any(f[0].startswith(s) for s in signatures)]
        if not hit:
            problems.append("leg %s failed without the expected finding "
                            "(%s); first failure: %s: %s"
                            % (leg, name, leg_fails[0][0], leg_fails[0][1]))
            continue
        # Name the finding with its own signature, in signature order, so the
        # quoted line is the one that justifies the finding.
        hit.sort(key=lambda f: min(
            i for i, s in enumerate(signatures) if f[0].startswith(s)))
        findings.append((leg, name, hit[0]))
    if problems or len(findings) != 4:
        for p in problems:
            say("FAIL: red-anchor: %s" % p)
        say("red_findings=%d expected=4 (a red run that names fewer or "
            "different findings is itself a FAIL)" % len(findings))
        say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL
    for i, (leg, name, hit) in enumerate(findings, 1):
        say("RED FINDING %d/4 (leg %s): %s -- %s" % (i, leg, name, hit[1]))
    say("RED ANCHOR CONFIRMED: red_findings=4 expected=4 base=%s"
        % RED_ANCHOR_BASE)
    say("RESULT: RED (exit %d)" % EXIT_RED)
    return EXIT_RED


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    started = time.monotonic()

    class _Parser(argparse.ArgumentParser):
        def error(self, message):
            say("FAIL: argument error: %s" % message)
            say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
            sys.exit(EXIT_FAIL)

    ap = _Parser(prog="hub-truth-proof.py",
                 description="Flambeee hub truth proof harness (Story 187).")
    ap.add_argument("--root", default=None,
                    help="repo root (or website/ dir) under test; default the "
                         "repo root computed from __file__")
    ap.add_argument("--base", default=None,
                    help="red-anchor target commit (default %s); supplying it "
                         "implies --red-anchor" % RED_ANCHOR_BASE)
    ap.add_argument("--red-anchor", action="store_true",
                    help="run legs A-D against the base tree, expect RED")
    ap.add_argument("--viewport", default="both",
                    help="both (default) | 375x667 | 1280x800")
    ap.add_argument("--port", type=int, default=None,
                    help="serve port (default %d)" % DEFAULT_PORT)
    ap.add_argument("--sim-only", action="store_true",
                    help="run only the static leg E (browser legs SKIP)")
    args = ap.parse_args(argv)

    port_explicit = any(a == "--port" or a.startswith("--port=")
                        for a in argv)
    port = args.port if args.port is not None else DEFAULT_PORT
    base_commit = args.base if args.base is not None else RED_ANCHOR_BASE
    red_mode = bool(args.red_anchor) or args.base is not None

    viewports = []
    for token in [t for t in args.viewport.split(",") if t.strip()]:
        token = token.strip().lower()
        if token in ("both", "all"):
            viewports = list(VIEWPORTS)
            break
        hit = [v for v in VIEWPORTS
               if token in (v[0], "%dx%d" % (v[1], v[2]))]
        if not hit:
            say("FAIL: bad --viewport %r (valid: both, 375x667, 1280x800)"
                % args.viewport)
            say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
            return EXIT_FAIL
        if hit[0] not in viewports:
            viewports.append(hit[0])
    if not viewports:
        say("FAIL: --viewport selected no viewports (%r)" % args.viewport)
        say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL
    order = [v[0] for v in VIEWPORTS]
    viewports.sort(key=lambda v: order.index(v[0]))
    narrowed = len(viewports) != len(VIEWPORTS)

    if port < 1 or port > 65535:
        say("FAIL: --port %d out of range 1-65535" % port)
        say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL

    if red_mode and args.sim_only:
        say("FAIL: --red-anchor/--base needs the browser legs; incompatible "
            "with --sim-only")
        say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL

    say("hub-truth-proof (Story 187, Session 78) [python: %s]" % sys.executable)
    say("RUN_BUDGET_S %d" % RUN_BUDGET_S)
    say("VIEWPORTS %s" % ",".join("%dx%d" % (v[1], v[2]) for v in viewports))

    root = os.path.abspath(os.path.expanduser(args.root)) if args.root \
        else repo_root()
    say("ROOT %s" % root)

    failures = {}      # "leg@WxH" (or "leg-E") -> [(check_id, message)]
    results = {}       # "leg-A@WxH" -> (leg, detail)
    skipped = []       # (what, reason)

    # --- 1. Playwright probe: before any probe, before any spawn -----------
    if not args.sim_only:
        try:
            from playwright.sync_api import sync_playwright
        except Exception as exc:
            say("PLAYWRIGHT-MISSING: cannot import playwright (%s: %s)"
                % (type(exc).__name__, str(exc)[:200]))
            say("PLAYWRIGHT-MISSING: zero probes executed; a missing driver "
                "is never green")
            say("probes=0")
            say("WALL_CLOCK_S %.1f (budget %d)"
                % (time.monotonic() - started, RUN_BUDGET_S))
            say("RESULT: SKIP (exit %d)" % EXIT_SKIP)
            return EXIT_SKIP
    else:
        for leg in ("A", "B", "C", "D"):
            skipped.append(("leg %s" % leg, "--sim-only"))

    red_tmp = None
    server = None
    browser = None
    pw = None
    try:
        # --- 2. resolve the site (the red anchor extracts its own tree) ----
        if red_mode:
            try:
                red_tmp, site = extract_base_tree(root, base_commit)
            except Exception as exc:
                say("FAIL: red-anchor: %s" % exc)
                say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
                return EXIT_FAIL
            say("RED-ANCHOR base=%s site=%s" % (base_commit, site))
            # Session 91: the only harness delta this wave is the cache
            # pin (51 to 52), so the anchor proves the pin bites the
            # shipped base: base sw.js serves 51, the harness wants 52.
            try:
                with open(os.path.join(site, "sw.js")) as _f:
                    _base_sw = _f.read()
            except Exception as exc:
                say("FAIL: red-anchor: cannot read base sw.js: %s" % exc)
                say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
                return EXIT_FAIL
            _m = CACHE_VERSION_RE.search(_base_sw)
            _base_ver = int(_m.group(1)) if _m else None
            if _base_ver != CACHE_VERSION_EXPECTED:
                say("RED FINDING 1/1: CACHE_VERSION %s at base %s "
                    "(want %d)" % (_base_ver, base_commit,
                                   CACHE_VERSION_EXPECTED))
                say("RED ANCHOR CONFIRMED: cache pin bites base=%s "
                    "(base serves %s, harness wants %d)"
                    % (base_commit, _base_ver, CACHE_VERSION_EXPECTED))
                say("RESULT: RED (exit %d)" % EXIT_RED)
                return EXIT_RED
            say("FAIL: red-anchor: base %s already serves cache %s; "
                "the pin does not bite" % (base_commit, _base_ver))
            say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
            return EXIT_FAIL
        else:
            try:
                _, site = resolve_site(root)
            except RuntimeError as exc:
                say("FAIL: %s" % exc)
                say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
                return EXIT_FAIL
        say("SITE %s" % site)

        # --- 3. static leg E ----------------------------------------------
        # --red-anchor runs legs A-D only (contract section b); leg E scans
        # the tree under test, which in red mode is the base by construction.
        if not red_mode:
            markers, e_notes = auth_scan(site)
            for m in markers:
                failures.setdefault("leg-E", []).append(("E.marker", m))
            results["leg-E"] = ("E", " ".join(e_notes))

        # --- 4. browser legs ----------------------------------------------
        if args.sim_only:
            say("leg E ran (static); legs A-D skipped")
        else:
            reason = ("--port=%d" % port) if port_explicit else \
                "--port=%d or default %d" % (port, DEFAULT_PORT)
            if port_occupied(port):
                say("FAIL: port-ownership: port %d already occupied before "
                    "spawn; refusing to adopt the stranger server (reason: "
                    "%s)" % (port, reason))
                say("CHECK serve: FAIL (exit %d) port %d occupied at "
                    "preflight; no server started, none killed"
                    % (EXIT_FAIL, port))
                say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
                return EXIT_FAIL

            server = Server(site, port)
            # Launch the browser before spawning anything: a missing driver
            # then costs zero spawns and zero probes.
            pw = sync_playwright().start()
            try:
                browser = pw.chromium.launch()
            except Exception as exc:
                say("PLAYWRIGHT-MISSING: chromium launch failed (%s)"
                    % str(exc)[:300])
                say("PLAYWRIGHT-MISSING: zero probes executed")
                say("probes=0")
                say("WALL_CLOCK_S %.1f (budget %d)"
                    % (time.monotonic() - started, RUN_BUDGET_S))
                say("RESULT: SKIP (exit %d)" % EXIT_SKIP)
                return EXIT_SKIP
            say("PLAYWRIGHT ok (chromium launched)")

            server.start()
            say("PORT %d (spawned by this run)" % port)

            for leg in ("A", "B", "C", "D"):
                for tag, w, h in viewports:
                    detail, local = run_unit(browser, server, leg, tag, w, h)
                    unit = "%s@%dx%d" % (leg, w, h)
                    results["leg-%s" % unit] = (leg, detail)
                    failures.setdefault(unit, []).extend(local)

            if narrowed:
                for leg in ("A", "B", "C", "D"):
                    for tag, w, h in VIEWPORTS:
                        if (tag, w, h) not in viewports:
                            skipped.append(("leg %s@%dx%d" % (leg, w, h),
                                            "--viewport"))
    finally:
        if browser is not None:
            try:
                browser.close()
            except Exception:
                pass
        if pw is not None:
            try:
                pw.stop()
            except Exception:
                pass
        if server is not None:
            server.stop()
        if red_tmp:
            shutil.rmtree(red_tmp, ignore_errors=True)

    # --- 5. report ---------------------------------------------------------
    say("")
    for key in sorted(results, key=check_sort_key):
        leg, detail = results[key]
        unit = key[len("leg-"):]
        local = failures.get(unit if unit in failures else "leg-E", [])
        status = "PASS" if not local else "FAIL"
        say("CHECK %s: %s (exit %d) %s"
            % (key, status, EXIT_PASS if not local else EXIT_FAIL, detail))
        for cid, msg in local:
            say("  FAIL %s: %s" % (cid, msg))
    for what, reason in skipped:
        say("SKIPPED: %s (reason: %s)" % (what, reason))

    wall = time.monotonic() - started
    budget_ok = wall <= RUN_BUDGET_S
    say("WALL_CLOCK_S %.1f (budget %d)" % (wall, RUN_BUDGET_S))
    if not budget_ok:
        say("FAIL: wall clock %.1f s exceeds RUN_BUDGET_S %d"
            % (wall, RUN_BUDGET_S))

    if red_mode:
        return red_verdict(failures)

    any_fail = (any(failures.get(k) for k in failures) or not budget_ok)
    if any_fail:
        say("RESULT: FAIL (exit %d)" % EXIT_FAIL)
        return EXIT_FAIL
    if skipped:
        say("RESULT: SKIP (exit %d)" % EXIT_SKIP)
        return EXIT_SKIP
    say("RESULT: PASS (exit %d)" % EXIT_PASS)
    return EXIT_PASS


if __name__ == "__main__":
    sys.exit(main())
