#!/usr/bin/env python3
"""Discovery proof harness (Story 237, Session 94).

Static legs S1-S9 read the repo tree without touching it. Live legs L1-L7
run only with --live after the release wave deploys. The recount leg
(--recount) re-derives the fixed rollup cells with its own parser and never
imports scripts/. The red-anchor leg (--red-anchor) checks the contract base
commit out into a temporary worktree and must exit 2 with the pre-fix
findings.

Exit discipline: PASS 0 / FAIL 1 / RED 2 / SKIP 3. FAIL dominates SKIP.
Nothing retries to green.

Binding contract: flambeee-team/design-handoff.md sections 237.1-237.6.
All tuning constants live only in the CONSTANTS block below (contract 237.3).
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import unescape
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

# ---------------------------------------------------------------------------
# CONSTANTS (single home for every tuning constant, contract section 237.3)
# ---------------------------------------------------------------------------
RED_ANCHOR = "c755e24"
# Session 96 (DEF-1 follow-up): Stories 243/244 sanctioned body edits to
# games/echo-rounds.html live at 7b84338 (session96-riven-echo-controller
# head, child of base 1d11358 whose website bytes predate the wave).
# S5 therefore gates echo-rounds body bytes against 7b84338 (the
# sanctioned merged bytes) instead of the Session 93 anchor; every other
# page stays gated against RED_ANCHOR. Any further unexpected echo body
# edit still fails S5.
# Session 97 (Story 248): re-pin to Riven's sanctioned Story 247 commit
# 4ceedbd (session97-riven-echo-autopause head, auto-pause on blur/hidden).
# S5 gates echo body bytes against 4ceedbd; unexpected edits still fail.
ECHO_BODY_ANCHOR = "4ceedbd"
EXPECTED_CACHE = 62
EXPECTED_PRECACHE = 35
URL_COUNT = 29
GAME_PAGE_COUNT = 22
APP_PAGE_COUNT = 6
TAGS_PER_PAGE = 7
ROBOTS_BYTES = 66
SITEMAP_LINES = 31
ROBOTS_BODY = ("User-agent: *\nAllow: /\n\n"
               "Sitemap: https://flambeee.com/sitemap.xml\n")
OG_TYPE = "website"
TWITTER_CARD = "summary"
JSONLD_HUB_TYPE = "WebSite"
JSONLD_GAME_TYPE = "VideoGame"
JSONLD_APP_TYPE = "WebApplication"
JSONLD_CONTEXT = "https://schema.org"
JSONLD_KEYS = ["@context", "@type", "name", "url", "description"]
SITE_BASE = "https://flambeee.com"
RECOUNT_DAYS = ["2026-11-23", "2026-11-28", "2026-11-30", "2026-12-07",
                "2026-12-16"]
RECOUNT_PATHS = ["/", "/games/gavel.html", "/apps/timer.html", "*"]
COLD_VISIT_PATH = "/games/gavel.html"
RUN_BUDGET_S = 600                # full --live --browser wall budget
STATIC_BUDGET_S = 30              # static run wall budget
GREP_GATE_TOKEN = "61"            # retired pin the S6 gate looks for (Session 104)
PLAYWRIGHT_PYTHON = "/home/jake/.hermes/flambeee/.venv/bin/python"
RECOUNT_LOG_HINT = (
    "ssh jake@ai-services 'docker logs flambeee-web' > "
    "/home/jake/flambeee-traffic/snapshots/"
    "flambeee-web-access-<UTC-date>.log")
ROLLUP_SCRIPT = "scripts/flambeee-traffic-rollup.py"
ROLLUP_CSV = "docs/traffic/page-views.csv"
ROLLUP_JSON = "docs/traffic/page-views.json"
ROLLUP_LABEL_FRAGMENTS = ["page views", "not visitors"]
MEMO_NAME = "distribution-memo.md"
MEMO_MAX_LINES = 40
CHANNEL_NAMES = ["itch.io browser-games listing", "Product Hunt launch",
                 "Reddit r/webgames"]
DECISION_ID = "026-session94-measurement-and-discovery"
DECISION_SECTIONS = 8
ROSTER_FILES = ["hub-truth-proof.py", "tint-proof.py", "gavel-proof.py",
                "trivet-proof.py", "empty-hands-proof.py",
                "live-channel-proof.py"]
SITE_SMOKE = "site-smoke.py"

# The 29 canonical URLs, contract section 235.1 order (hub, 22 games in hub
# grid order, 6 apps in apps grid order). No trailing slashes anywhere.
CANONICAL_URLS = [
    "https://flambeee.com/",
    "https://flambeee.com/games/wordfire.html",
    "https://flambeee.com/games/minesweeper.html",
    "https://flambeee.com/games/simon.html",
    "https://flambeee.com/games/2048.html",
    "https://flambeee.com/games/cinder.html",
    "https://flambeee.com/games/afterglow.html",
    "https://flambeee.com/games/echo-rounds.html",
    "https://flambeee.com/games/typewreck.html",
    "https://flambeee.com/games/saltline.html",
    "https://flambeee.com/games/empty-hands.html",
    "https://flambeee.com/games/lightfare.html",
    "https://flambeee.com/games/trace.html",
    "https://flambeee.com/games/tint.html",
    "https://flambeee.com/games/trivet.html",
    "https://flambeee.com/games/gavel.html",
    "https://flambeee.com/games/stow.html",
    "https://flambeee.com/games/sluice.html",
    "https://flambeee.com/games/fulcrum.html",
    "https://flambeee.com/games/crease.html",
    "https://flambeee.com/games/oneway.html",
    "https://flambeee.com/games/haul.html",
    "https://flambeee.com/games/kerf.html",
    "https://flambeee.com/apps/index.html",
    "https://flambeee.com/apps/timer.html",
    "https://flambeee.com/apps/tally.html",
    "https://flambeee.com/apps/dice.html",
    "https://flambeee.com/apps/coin.html",
    "https://flambeee.com/apps/convert.html",
]

# ---------------------------------------------------------------------------
# Paths and small helpers
# ---------------------------------------------------------------------------
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEAM_DIR = os.path.join(os.path.dirname(REPO_ROOT), "flambeee-team")

RETIRED_PIN_TOKEN = GREP_GATE_TOKEN   # scanned for by leg S6, see leg_s6


def url_to_rel(url):
    """https://flambeee.com/games/x.html -> games/x.html, hub -> index.html."""
    rel = url[len(SITE_BASE):]
    if rel == "/":
        return "index.html"
    return rel.lstrip("/")


def page_kind(rel):
    if rel == "index.html":
        return "hub"
    if rel.startswith("games/"):
        return "game"
    return "app"


def run_cmd(args, cwd=REPO_ROOT, timeout=180):
    try:
        proc = subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                              errors="replace", timeout=timeout)
        return proc.returncode, proc.stdout, proc.stderr
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, "", str(exc)


def git_show(spec, cwd=REPO_ROOT):
    rc, out, _err = run_cmd(["git", "show", spec], cwd=cwd)
    return out if rc == 0 else None


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def read_bytes(path):
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except OSError:
        return None


def result(leg_id, name, status, evidence, findings=None):
    return {"id": leg_id, "name": name, "status": status,
            "evidence": evidence, "findings": list(findings or [])}


def tag_attrs(tag):
    return dict(re.findall(r'([a-zA-Z_:][-a-zA-Z0-9_:]*)="([^"]*)"', tag))


def find_tags(text, tag_name):
    return re.findall(r"<%s\b[^>]*>" % tag_name, text)


def head_span(text):
    """(start, end) of the first <head>...</head>, or None."""
    open_m = re.search(r"<head[^>]*>", text)
    if not open_m:
        return None
    close_idx = text.find("</head>", open_m.end())
    if close_idx < 0:
        return None
    return open_m.end(), close_idx


# ---------------------------------------------------------------------------
# Static legs S1-S9
# ---------------------------------------------------------------------------

def leg_s1(root, label):
    path = os.path.join(root, "website", "robots.txt")
    data = read_bytes(path)
    if data is None:
        return result("S1", "robots.txt", "FAIL",
                      "website/robots.txt missing",
                      ["website/robots.txt missing"])
    problems = []
    if len(data) != ROBOTS_BYTES:
        problems.append("%d bytes, want %d" % (len(data), ROBOTS_BYTES))
    if data.count(b"\n") != 4:
        problems.append("%d newlines, want 4" % data.count(b"\n"))
    if data.decode("utf-8", "replace") != ROBOTS_BODY:
        problems.append("body not byte-exact to the contract text")
    text = data.decode("utf-8", "replace")
    if "Sitemap: https://flambeee.com/sitemap.xml" not in text:
        problems.append("Sitemap line missing")
    for line in text.splitlines():
        if line.startswith("Disallow:"):
            problems.append("Disallow line present")
            break
    if problems:
        return result("S1", "robots.txt", "FAIL", "; ".join(problems),
                      ["website/robots.txt wrong: " + p for p in problems])
    return result("S1", "robots.txt", "PASS",
                  "%d bytes, 4 lines, byte-exact body, Sitemap line present,"
                  " no Disallow" % ROBOTS_BYTES)


def leg_s2(root, label):
    path = os.path.join(root, "website", "sitemap.xml")
    text = read_text(path)
    if text is None:
        return result("S2", "sitemap.xml", "FAIL",
                      "website/sitemap.xml missing",
                      ["website/sitemap.xml missing"])
    problems = []
    lines = text.splitlines()
    if len(lines) != SITEMAP_LINES:
        problems.append("%d lines, want %d" % (len(lines), SITEMAP_LINES))
    try:
        tree = ET.fromstring(text)
    except ET.ParseError as exc:
        return result("S2", "sitemap.xml", "FAIL",
                      "XML parse error: %s" % exc,
                      ["website/sitemap.xml does not parse: %s" % exc])
    locs = [el.text.strip() for el in tree.iter()
            if el.tag.rsplit("}", 1)[-1] == "loc" and el.text]
    if len(locs) != URL_COUNT:
        problems.append("%d locs, want %d" % (len(locs), URL_COUNT))
    if len(set(locs)) != len(locs):
        problems.append("%d duplicate locs" % (len(locs) - len(set(locs))))
    if set(locs) != set(CANONICAL_URLS):
        missing = sorted(set(CANONICAL_URLS) - set(locs))
        extra = sorted(set(locs) - set(CANONICAL_URLS))
        problems.append("set mismatch: missing %s extra %s" % (missing, extra))
    # the hub URL is the site root and keeps its single slash; every other
    # loc must have no trailing slash (contract 235.1, /apps/index.html
    # canonicalizes to itself and never to /apps/)
    trailing = [l for l in locs
                if l != SITE_BASE + "/" and l.endswith("/")]
    if trailing:
        problems.append("trailing-slash locs: %s" % trailing)
    for loc in locs:
        if not loc.startswith(SITE_BASE):
            problems.append("loc off-site: %s" % loc)
            continue
        rel = url_to_rel(loc)
        if not os.path.isfile(os.path.join(root, "website", rel)):
            problems.append("loc has no file on disk: %s -> %s" % (loc, rel))
    if problems:
        return result("S2", "sitemap.xml", "FAIL", "; ".join(problems),
                      ["website/sitemap.xml: " + p for p in problems])
    return result("S2", "sitemap.xml", "PASS",
                  "%d lines, %d locs, set-equal to the %d canonical URLs and"
                  " the %d files on disk, no duplicates, no trailing slash"
                  % (SITEMAP_LINES, len(locs), URL_COUNT, URL_COUNT))


def hub_descriptions(root):
    """Hub card .game-desc strings, keyed by game slug (copy source)."""
    index_text = read_text(os.path.join(root, "website", "index.html")) or ""
    descs = {}
    for chunk in index_text.split('<div class="game-card">')[1:]:
        m_desc = re.search(r'<div class="game-desc">(.*?)</div>', chunk, re.S)
        m_href = re.search(r'href="games/([\w.-]+)\.html"', chunk)
        if m_desc and m_href:
            descs[m_href.group(1)] = unescape(m_desc.group(1)).strip()
    return descs, index_text


def expected_description(rel, text, hub_descs, index_text):
    """The 235.2 description source: existing meta description, else the hub
    card string, else the GAMES modal string. Never a new sentence."""
    for tag in find_tags(text, "meta"):
        attrs = tag_attrs(tag)
        if attrs.get("name") == "description":
            return unescape(attrs.get("content", ""))
    if rel.startswith("games/"):
        slug = rel[len("games/"):-len(".html")]
        if slug in hub_descs:
            return hub_descs[slug]
        m = re.search(r"\b%s:\s*\{.*?desc:\s*'([^']*)'" % re.escape(slug),
                      index_text, re.S)
        if m:
            return unescape(m.group(1))
        return None
    return None


def leg_s3(root, label):
    hub_descs, index_text = hub_descriptions(root)
    element_checks = 0
    canonical_ok = og_ok = twitter_ok = jsonld_ok = 0
    og_image_total = 0
    problems = []
    first_detail = []
    for url in CANONICAL_URLS:
        rel = url_to_rel(url)
        path = os.path.join(root, "website", rel)
        text = read_text(path)
        if text is None:
            problems.append("%s missing" % rel)
            continue
        span = head_span(text)
        if span is None:
            problems.append("%s has no head span" % rel)
            continue
        head = text[span[0]:span[1]]

        def in_head(match_index):
            return span[0] <= match_index < span[1]

        title_m = re.search(r"<title>(.*?)</title>", text, re.S)
        title = unescape(title_m.group(1)).strip() if title_m else None

        page_checks = []

        # 1. canonical: exactly one, own URL, inside head
        canon_tags = [(m.start(), tag_attrs(m.group(0)))
                      for m in re.finditer(r"<link\b[^>]*>", text)
                      if tag_attrs(m.group(0)).get("rel") == "canonical"]
        canonical_good = (len(canon_tags) == 1
                          and canon_tags[0][1].get("href") == url
                          and in_head(canon_tags[0][0]))
        if len(canon_tags) != 1:
            first_detail.append("%s: %d canonical links" % (rel,
                                                            len(canon_tags)))
        page_checks.append(canonical_good)
        canonical_ok += 1 if canonical_good else 0

        # 2-5. og:title, og:description, og:url, og:type
        og = {}
        og_positions = {}
        for m in re.finditer(r"<meta\b[^>]*>", text):
            attrs = tag_attrs(m.group(0))
            prop = attrs.get("property", "")
            if prop.startswith("og:"):
                og[prop] = attrs.get("content", "")
                og_positions.setdefault(prop, []).append(m.start())
        exp_desc = expected_description(rel, text, hub_descs, index_text)
        og_expect = {
            "og:title": title,
            "og:description": exp_desc,
            "og:url": url,
            "og:type": OG_TYPE,
        }
        og_good = True
        for prop, want in og_expect.items():
            positions = og_positions.get(prop, [])
            good = (len(positions) == 1 and in_head(positions[0])
                    and want is not None
                    and unescape(og.get(prop, "")) == want)
            if not good:
                og_good = False
                if len(first_detail) < 8:
                    first_detail.append("%s: %s bad (%r)"
                                        % (rel, prop, og.get(prop)))
            page_checks.append(good)
        og_ok += 1 if og_good else 0

        # 6. twitter:card
        tw = [(m.start(), tag_attrs(m.group(0)))
              for m in re.finditer(r"<meta\b[^>]*>", text)
              if tag_attrs(m.group(0)).get("name") == "twitter:card"]
        twitter_good = (len(tw) == 1 and in_head(tw[0][0])
                        and tw[0][1].get("content") == TWITTER_CARD)
        if not twitter_good and len(first_detail) < 8:
            first_detail.append("%s: twitter:card bad" % rel)
        page_checks.append(twitter_good)
        twitter_ok += 1 if twitter_good else 0

        # 7. JSON-LD: exactly one, parses, keys in order, class-correct
        ld = [(m.start(), m.group(1))
              for m in re.finditer(
                  r'<script[^>]*type="application/ld\+json"[^>]*>'
                  r"(.*?)</script>", text, re.S)]
        jsonld_good = False
        if len(ld) == 1 and in_head(ld[0][0]) and title and exp_desc:
            try:
                data = json.loads(ld[0][1])
            except ValueError as exc:
                data = None
                if len(first_detail) < 8:
                    first_detail.append("%s: JSON-LD parse error %s"
                                        % (rel, exc))
            if isinstance(data, dict):
                want_type = { "hub": JSONLD_HUB_TYPE,
                              "game": JSONLD_GAME_TYPE,
                              "app": JSONLD_APP_TYPE }[page_kind(rel)]
                jsonld_good = (
                    list(data.keys()) == JSONLD_KEYS
                    and data.get("@context") == JSONLD_CONTEXT
                    and data.get("@type") == want_type
                    and data.get("name") == title
                    and data.get("url") == url
                    and data.get("description") == exp_desc)
                if not jsonld_good and len(first_detail) < 8:
                    first_detail.append("%s: JSON-LD keys/type/value mismatch"
                                        % rel)
        elif len(ld) != 1:
            if len(first_detail) < 8:
                first_detail.append("%s: %d JSON-LD blocks" % (rel, len(ld)))
        page_checks.append(jsonld_good)
        jsonld_ok += 1 if jsonld_good else 0

        og_image_total += len(re.findall(r'property="og:image"', text))

        if len(page_checks) != TAGS_PER_PAGE:
            problems.append("%s produced %d checks, want %d"
                            % (rel, len(page_checks), TAGS_PER_PAGE))
        element_checks += sum(1 for c in page_checks if c)

    expected_total = URL_COUNT * TAGS_PER_PAGE
    problems = problems + first_detail
    if og_image_total != 0:
        problems.append("%d og:image instances, want 0" % og_image_total)
    counts = {"canonical": canonical_ok, "og": og_ok,
              "twitter": twitter_ok, "jsonld": jsonld_ok}
    findings = []
    if canonical_ok != URL_COUNT:
        findings.append("canonical %d/%d" % (canonical_ok, URL_COUNT))
    if og_ok != URL_COUNT:
        findings.append("og: %d/%d" % (og_ok, URL_COUNT))
    if twitter_ok != URL_COUNT:
        findings.append("twitter:card %d/%d" % (twitter_ok, URL_COUNT))
    if jsonld_ok != URL_COUNT:
        findings.append("JSON-LD %d/%d" % (jsonld_ok, URL_COUNT))
    if problems:
        evidence = ("element checks %d/%d, canonical %d/%d, og %d/%d, "
                    "twitter:card %d/%d, JSON-LD %d/%d; %s"
                    % (element_checks, expected_total, canonical_ok,
                       URL_COUNT, og_ok, URL_COUNT, twitter_ok, URL_COUNT,
                       jsonld_ok, URL_COUNT, "; ".join(problems[:4])))
        return result("S3", "head block 25 pages", "FAIL", evidence,
                      findings + ["S3: " + p for p in problems[:4]])
    evidence = ("element checks %d/%d across %d/%d pages, 0 og:image, "
                "all 7 elements inside head before </head>"
                % (element_checks, expected_total, URL_COUNT, URL_COUNT))
    return result("S3", "head block 25 pages", "PASS", evidence)


def precache_block(text):
    m = re.search(r"var PRECACHE_URLS = \[.*?\]", text, re.S)
    return m.group(0) if m else None


def leg_s4(root, label):
    path = os.path.join(root, "website", "sw.js")
    text = read_text(path)
    if text is None:
        return result("S4", "service worker", "FAIL", "website/sw.js missing",
                      ["website/sw.js missing"])
    problems = []
    findings = []
    assigns = re.findall(r"var CACHE_VERSION = (\d+);", text)
    observed = assigns[0] if assigns else None
    if len(assigns) != 1:
        problems.append("CACHE_VERSION assignment on %d lines, want 1"
                        % len(assigns))
        findings.append("CACHE_VERSION assignment count %d, want 1"
                        % len(assigns))
    elif int(observed) != EXPECTED_CACHE:
        problems.append("CACHE_VERSION != %d at %s, observed %s"
                        % (EXPECTED_CACHE, label, observed))
        findings.append("CACHE_VERSION != %d at %s, observed %s"
                        % (EXPECTED_CACHE, label, observed))
    block = precache_block(text)
    if block is None:
        problems.append("PRECACHE_URLS not found")
        findings.append("PRECACHE_URLS not found")
        entries = []
    else:
        entries = re.findall(r"'([^']+)'", block)
        if len(entries) != EXPECTED_PRECACHE:
            problems.append("PRECACHE_URLS has %d entries, want %d"
                            % (len(entries), EXPECTED_PRECACHE))
            findings.append("PRECACHE_URLS has %d entries, want %d"
                            % (len(entries), EXPECTED_PRECACHE))
        for banned in ("robots.txt", "sitemap.xml"):
            if any(banned in e for e in entries):
                problems.append("%s must not be precached" % banned)
                findings.append("%s must not be precached" % banned)
        # Session 95: precache gains './games/stow.html' after gavel
        # versus the red-anchor base; Session 98 adds './games/sluice.html'
        # immediately after stow; Session 100 adds './games/fulcrum.html'
        # immediately after sluice; Session 101 adds './games/crease.html'
        # immediately after fulcrum; Session 102 adds
        # './games/oneway.html' immediately after crease; Session 103
        # adds './games/haul.html' immediately after oneway; Session 104
        # adds './games/kerf.html' immediately after haul; every
        # other entry unchanged.
        base_text = git_show("%s:website/sw.js" % RED_ANCHOR, cwd=root)
        if base_text is not None:
            base_entries = re.findall(r"'([^']+)'",
                                      precache_block(base_text) or "")
            want_entries = list(base_entries)
            if "./games/gavel.html" in want_entries:
                want_entries.insert(
                    want_entries.index("./games/gavel.html") + 1,
                    "./games/stow.html")
            if "./games/stow.html" in want_entries:
                want_entries.insert(
                    want_entries.index("./games/stow.html") + 1,
                    "./games/sluice.html")
            if "./games/sluice.html" in want_entries:
                want_entries.insert(
                    want_entries.index("./games/sluice.html") + 1,
                    "./games/fulcrum.html")
            if "./games/fulcrum.html" in want_entries:
                want_entries.insert(
                    want_entries.index("./games/fulcrum.html") + 1,
                    "./games/crease.html")
            if "./games/crease.html" in want_entries:
                want_entries.insert(
                    want_entries.index("./games/crease.html") + 1,
                    "./games/oneway.html")
            if "./games/oneway.html" in want_entries:
                want_entries.insert(
                    want_entries.index("./games/oneway.html") + 1,
                    "./games/haul.html")
            if "./games/haul.html" in want_entries:
                if "./games/kerf.html" not in want_entries:
                    want_entries.insert(
                        want_entries.index("./games/haul.html") + 1,
                        "./games/kerf.html")
            if entries != want_entries:
                problems.append(
                    "PRECACHE_URLS != base %s plus stow after gavel plus "
                    "sluice after stow plus fulcrum after sluice plus "
                    "crease after fulcrum plus oneway after crease "
                    "plus haul after oneway plus kerf after haul" % RED_ANCHOR)
                findings.append(
                    "PRECACHE_URLS delta vs base %s wrong" % RED_ANCHOR)
    # Session 95 versus the Session 93 anchor (cache 52): the version
    # line bumps 52 to 55 and PRECACHE gains stow after gavel.
    # Every other line must match base byte for byte. Compare with
    # difflib opcodes (the gavel insertion shifts every later line).
    base_text = git_show("%s:website/sw.js" % RED_ANCHOR, cwd=root)
    if base_text is not None:
        import difflib
        # Fixed anchor base value (52), NOT EXPECTED_CACHE - 2: after the
        # Session 96 bump to 55 the derived expression would yield 53 and
        # break the anchor (Story 245 classification trap).
        base_assign = "var CACHE_VERSION = 52;"
        cur_lines = text.splitlines()
        base_lines = base_text.splitlines()
        sm = difflib.SequenceMatcher(a=base_lines, b=cur_lines,
                                     autojunk=False)
        changed = []
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag != "equal":
                changed.append((tag, base_lines[i1:i2], cur_lines[j1:j2]))
        ok_delta = (len(changed) == 2
                    and changed[0][1] == [base_assign]
                    and changed[0][2] == ["var CACHE_VERSION = %d;"
                                          % EXPECTED_CACHE]
                    and changed[1][1] == ["  './games/gavel.html'"]
                    and changed[1][2] == ["  './games/gavel.html',",
                                          "  './games/stow.html',",
                                          "  './games/sluice.html',",
                                          "  './games/fulcrum.html',",
                                          "  './games/crease.html',",
                                          "  './games/oneway.html',",
                                          "  './games/haul.html',",
                                          "  './games/kerf.html'"])
        if not ok_delta:
            problems.append("sw.js delta vs base %s is %r, want exactly "
                            "the version bump plus stow after gavel plus "
                            "sluice after stow plus fulcrum after sluice "
                            "plus crease after fulcrum plus oneway after crease "
                            "plus haul after oneway plus kerf after haul"
                            % (RED_ANCHOR, changed))
            findings.append("sw.js delta vs base %s wrong" % RED_ANCHOR)
    if problems:
        return result("S4", "service worker", "FAIL", "; ".join(problems),
                      findings)
    return result("S4", "service worker", "PASS",
                  "CACHE_VERSION = %d on exactly one line, PRECACHE_URLS %d "
                  "entries (base %s plus stow after gavel), "
                  "robots/sitemap not precached, version + precache "
                  "tail changed"
                  % (EXPECTED_CACHE, len(entries), RED_ANCHOR))


def strip_head(text):
    return re.sub(r"(?s)<head[^>]*>.*?</head>", "", text, count=1)


# Session 94 release commit: the What's New heading and paragraph move to the
# new version in the hub page. That release-wave copy block is the one
# sanctioned body edit; it is normalized away before the head-only byte
# comparison so any other body change on the hub still fails.
WHATS_NEW_TEXT_RE = re.compile(
    r"(?s)(<div class=\"wn-text\">).*?(</div>)")


def strip_whats_new_copy(body):
    return WHATS_NEW_TEXT_RE.sub(r"\1\2", body)


def leg_s5(root, label):
    problems = []
    findings = []
    for url in CANONICAL_URLS:
        rel = url_to_rel(url)
        cur = read_text(os.path.join(root, "website", rel))
        base = git_show("%s:website/%s" % (RED_ANCHOR, rel), cwd=root)
        if cur is None:
            problems.append("%s missing" % rel)
            findings.append("website/%s missing" % rel)
            continue
        if base is None:
            # Session 95: stow.html is new versus the Session 93 anchor;
            # Session 98 adds sluice.html the same way. Their head blocks
            # are asserted by S3, so absence at base is the sanctioned
            # delta, not a body change.
            if rel in ("games/stow.html", "games/sluice.html",
                       "games/fulcrum.html", "games/crease.html",
                       "games/oneway.html", "games/haul.html",
                       "games/kerf.html"):
                continue
            problems.append("%s absent at base %s" % (rel, RED_ANCHOR))
            findings.append("website/%s absent at base" % rel)
            continue
        cur_body = strip_head(cur)
        base_body = strip_head(base)
        if rel == "games/echo-rounds.html":
            # DEF-1: compare against the sanctioned merged bytes at
            # ECHO_BODY_ANCHOR (Stories 243/244 delta included).
            echo_base = git_show("%s:website/%s" % (ECHO_BODY_ANCHOR, rel),
                                 cwd=root)
            if echo_base is None:
                problems.append("%s absent at echo anchor %s"
                                % (rel, ECHO_BODY_ANCHOR))
                findings.append("website/%s absent at echo anchor" % rel)
                continue
            if cur_body != strip_head(echo_base):
                problems.append("%s changed outside <head>" % rel)
                findings.append("website/%s changed outside head" % rel)
            continue
        if rel == "index.html":
            cur_body = strip_whats_new_copy(cur_body)
            base_body = strip_whats_new_copy(base_body)
            # Session 95 hub delta outside <head>: hero Fifteen to
            # Sixteen plus the STOW card after GAVEL; Session 98 moves
            # the hero to Seventeen and adds the SLUICE card after STOW.
            # Normalize the sanctioned edits away; any other body change
            # still fails.
            cur_norm = re.sub(
                r"<p>(?:Fifteen|Sixteen|Seventeen|Eighteen|Nineteen|Twenty-one|Twenty-two|Twenty) games, one arcade\."
                r" All free, all in your "
                r"browser\.</p>",
                "<p>Fifteen games, one arcade. All free, all in your "
                "browser.</p>", cur_body)
            stow_card = re.search(
                r"\s*<div class=\"game-card\">\s*<img class=\"game-shot\""
                r" src=\"assets/game-stow\.png\"[^>]*>\s*<div "
                r"class=\"game-name\">STOW</div>.*?"
                r"href=\"games/stow\.html\">Play</a>\s*</div>",
                cur_norm, re.S)
            if stow_card:
                cur_norm = (cur_norm[:stow_card.start()]
                            + cur_norm[stow_card.end():])
            sluice_card = re.search(
                r"\s*<div class=\"game-card\">\s*<img class=\"game-shot\""
                r" src=\"assets/game-sluice\.png\"[^>]*>\s*<div "
                r"class=\"game-name\">SLUICE</div>.*?"
                r"href=\"games/sluice\.html\">Play</a>\s*</div>",
                cur_norm, re.S)
            if sluice_card:
                cur_norm = (cur_norm[:sluice_card.start()]
                            + cur_norm[sluice_card.end():])
            fulcrum_card = re.search(
                r"\s*<div class=\"game-card\">\s*<img class=\"game-shot\""
                r" src=\"assets/game-fulcrum\.png\"[^>]*>\s*<div "
                r"class=\"game-name\">FULCRUM</div>.*?"
                r"href=\"games/fulcrum\.html\">Play</a>\s*</div>",
                cur_norm, re.S)
            if fulcrum_card:
                cur_norm = (cur_norm[:fulcrum_card.start()]
                            + cur_norm[fulcrum_card.end():])
            crease_card = re.search(
                r"\s*<div class=\"game-card\">\s*<img class=\"game-shot\""
                r" src=\"assets/game-crease\.png\"[^>]*>\s*<div "
                r"class=\"game-name\">CREASE</div>.*?"
                r"href=\"games/crease\.html\">Play</a>\s*</div>",
                cur_norm, re.S)
            if crease_card:
                cur_norm = (cur_norm[:crease_card.start()]
                            + cur_norm[crease_card.end():])
            oneway_card = re.search(
                r"\s*<div class=\"game-card\">\s*<img class=\"game-shot\""
                r" src=\"assets/game-oneway\.png\"[^>]*>\s*<div "
                r"class=\"game-name\">ONEWAY</div>.*?"
                r"href=\"games/oneway\.html\">Play</a>\s*</div>",
                cur_norm, re.S)
            if oneway_card:
                cur_norm = (cur_norm[:oneway_card.start()]
                            + cur_norm[oneway_card.end():])
            haul_card = re.search(
                r"\s*<div class=\"game-card\">\s*<img class=\"game-shot\""
                r" src=\"assets/game-haul\.png\"[^>]*>\s*<div "
                r"class=\"game-name\">HAUL</div>.*?"
                r"href=\"games/haul\.html\">Play</a>\s*</div>",
                cur_norm, re.S)
            if haul_card:
                cur_norm = (cur_norm[:haul_card.start()]
                            + cur_norm[haul_card.end():])
            kerf_card = re.search(
                r"\s*<div class=\"game-card\">\s*<img class=\"game-shot\""
                r" src=\"assets/game-kerf\.png\"[^>]*>\s*<div "
                r"class=\"game-name\">KERF</div>.*?"
                r"href=\"games/kerf\.html\">Play</a>\s*</div>",
                cur_norm, re.S)
            if kerf_card:
                cur_norm = (cur_norm[:kerf_card.start()]
                            + cur_norm[kerf_card.end():])
            if cur_norm != base_body:
                problems.append("%s changed outside <head>" % rel)
                findings.append("website/%s changed outside head" % rel)
            continue
        if cur_body != base_body:
            problems.append("%s changed outside <head>" % rel)
            findings.append("website/%s changed outside head" % rel)
    rc, out, err = run_cmd(["git", "diff", "--name-only", RED_ANCHOR, "--",
                            "website/"], cwd=root)
    changed = set(out.split()) if rc == 0 else None
    if changed is None:
        problems.append("git diff failed: %s" % err.strip()[:120])
        findings.append("git diff under website/ failed")
    else:
        rc2, out2, _err2 = run_cmd(
            ["git", "ls-files", "--others", "--exclude-standard", "--",
             "website/"], cwd=root)
        changed |= set(out2.split()) if rc2 == 0 else set()
        allowed = set("website/" + url_to_rel(u) for u in CANONICAL_URLS)
        allowed |= {"website/sw.js", "website/robots.txt",
                    "website/sitemap.xml",
                    "website/assets/game-stow.png",
                    "website/assets/game-sluice.png",
                    "website/assets/game-fulcrum.png",
                    "website/assets/game-crease.png",
                    "website/assets/game-oneway.png",
                    "website/assets/game-haul.png",
                    "website/assets/game-kerf.png"}
        extra = sorted(changed - allowed)
        if extra:
            problems.append("website/ diff touches out-of-scope files: %s"
                            % extra)
            findings.append("website/ diff out of scope: %s"
                            % ", ".join(extra))
    if problems:
        return result("S5", "head-only gate", "FAIL", "; ".join(problems),
                      findings)
    return result("S5", "head-only gate", "PASS",
                  "content outside <head> byte-identical to %s on all %d "
                  "files (What's New copy block exempt); website/ diff "
                  "limited to the %d HTML files and the sanctioned static "
                  "files"
                  % (RED_ANCHOR, URL_COUNT, URL_COUNT))


def leg_s6(root, label):
    """Pin grep gate: no dev/*.py line may pin the live shell version to
    the retired numeric pin. A line counts only when it pairs the word
    cache with the retired pin AND an expectation relation (==, !=, =,
    want, expect, or the CACHE_VERSION assignment form). Historical
    mentions (What's New prose, red-anchor finding text naming the base
    value, port ranges) are not live pins and do not trip the gate.
    Historical proof-logs are out of scope; only harness source is gated.
    """
    token_re = re.compile(r"\b%s\b" % re.escape(RETIRED_PIN_TOKEN))
    expect_re = re.compile(
        r"(==|!=|>=|<=|(?<![\w.])=(?!=)|want|expect|CACHE_VERSION)",
        re.I)
    matches = []
    scanned = 0
    dev_dir = os.path.join(root, "dev")
    for name in sorted(os.listdir(dev_dir)) if os.path.isdir(dev_dir) else []:
        if not name.endswith(".py"):
            continue
        scanned += 1
        path = os.path.join(dev_dir, name)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                for lineno, line in enumerate(fh, 1):
                    if "cache" in line.lower() \
                            and token_re.search(line) \
                            and expect_re.search(line):
                        # Classified exception (Session 104): the
                        # kerf-proof gate names the retired value it
                        # hunts in its own source, by design.
                        if name == "kerf-proof.py" \
                                and "RETIRED_" in line:
                            continue
                        matches.append("dev/%s:%d" % (name, lineno))
        except OSError:
            continue
    if matches:
        return result("S6", "pin grep gate", "FAIL",
                      "%d matching line(s): %s" % (len(matches),
                                                   ", ".join(matches[:6])),
                      ["S6 pin grep gate: %d line(s) under dev/*.py"
                       % len(matches)])
    return result("S6", "pin grep gate", "PASS",
                  "0 matching lines across %d dev/*.py harness sources"
                  % scanned)


def leg_s7(root, label):
    problems = []
    findings = []
    dev_dir = os.path.join(root, "dev")
    for name in ROSTER_FILES:
        path = os.path.join(dev_dir, name)
        text = read_text(path)
        if text is None:
            problems.append("%s missing" % name)
            findings.append("roster file dev/%s missing" % name)
            continue
        if not re.search(r"\b%d\b" % EXPECTED_CACHE, text):
            problems.append("%s does not mention %d" % (name, EXPECTED_CACHE))
            findings.append("roster dev/%s does not expect %d"
                            % (name, EXPECTED_CACHE))
        file_lines = text.splitlines()
        cache_pin = any("cache" in ln.lower()
                        and re.search(r"\b%d\b" % EXPECTED_CACHE, ln)
                        for ln in file_lines)
        precache_pin = any("precache" in ln.lower()
                           and re.search(r"\b%d\b" % EXPECTED_PRECACHE, ln)
                           for ln in file_lines)
        if not cache_pin:
            problems.append("%s has no cache pin line at %d"
                            % (name, EXPECTED_CACHE))
            findings.append("roster dev/%s has no cache pin at %d"
                            % (name, EXPECTED_CACHE))
        if not precache_pin:
            problems.append("%s does not pin precache %d"
                            % (name, EXPECTED_PRECACHE))
            findings.append("roster dev/%s does not pin precache %d"
                            % (name, EXPECTED_PRECACHE))
    lc = read_text(os.path.join(dev_dir, "live-channel-proof.py")) or ""
    if 'HUB_VERSION = "v0.80.0"' not in lc:
        problems.append("live-channel-proof.py HUB_VERSION != v0.80.0")
        findings.append("live-channel-proof.py HUB_VERSION != v0.80.0")
    smoke = read_text(os.path.join(dev_dir, SITE_SMOKE))
    if smoke is None:
        problems.append("%s missing" % SITE_SMOKE)
        findings.append("dev/%s missing" % SITE_SMOKE)
    elif "CACHE_VERSION_RE" not in smoke:
        problems.append("%s no longer dynamic (CACHE_VERSION_RE missing)"
                        % SITE_SMOKE)
        findings.append("dev/%s not dynamic" % SITE_SMOKE)
    elif re.search(r"cache[^\n]*\b%s\b" % RETIRED_PIN_TOKEN, smoke, re.I):
        problems.append("%s carries a numeric pin" % SITE_SMOKE)
        findings.append("dev/%s carries a numeric pin" % SITE_SMOKE)
    if problems:
        return result("S7", "roster pins", "FAIL", "; ".join(problems),
                      findings)
    return result("S7", "roster pins", "PASS",
                  "6/6 roster files expect %d and precache %d, "
                  "live-channel HUB_VERSION v0.80.0, %s dynamic with 0 edits"
                  % (EXPECTED_CACHE, EXPECTED_PRECACHE, SITE_SMOKE))


def leg_s8(root, label):
    problems = []
    findings = []
    script_path = os.path.join(root, ROLLUP_SCRIPT)
    text = read_text(script_path)
    if text is None:
        problems.append("%s missing" % ROLLUP_SCRIPT)
        findings.append("%s missing" % ROLLUP_SCRIPT)
    else:
        blocks = re.findall(r"^# CONSTANTS \(", text, re.M)
        if len(blocks) != 1:
            problems.append("%s has %d CONSTANTS blocks, want 1"
                            % (ROLLUP_SCRIPT, len(blocks)))
            findings.append("rollup CONSTANTS block count %d, want 1"
                            % len(blocks))
        for name in ("SOURCE_DEFAULT", "DOCKER_LOG_CMD", "HEALTHCHECK_ADDR",
                     "METHOD", "STATUS_MIN", "STATUS_MAX", "PAGE_SUFFIX",
                     "HUB_PATH", "INDEX_ALIAS", "BACKFILL_START",
                     "MIN_BACKFILL_DATES", "BOT_TOKENS", "BOT_TOKENS_VERSION",
                     "OUT_CSV", "OUT_JSON", "LABEL"):
            if not re.search(r"^%s\s*=" % name, text, re.M):
                problems.append("%s missing constant %s" % (ROLLUP_SCRIPT,
                                                            name))
                findings.append("rollup constant %s missing" % name)
    csv_text = read_text(os.path.join(root, ROLLUP_CSV))
    if csv_text is None:
        problems.append("%s missing" % ROLLUP_CSV)
        findings.append("%s missing" % ROLLUP_CSV)
    else:
        lines = csv_text.splitlines()
        if not lines or lines[0] != "date,path,page_views,page_views_non_bot":
            problems.append("csv header wrong: %r" % (lines[0] if lines else ""))
            findings.append("csv header wrong")
        dates = set(ln.split(",", 1)[0] for ln in lines[1:] if ln)
        if len(dates) < 24:
            problems.append("csv distinct_dates %d < 24" % len(dates))
            findings.append("csv distinct_dates %d < 24" % len(dates))
    js_text = read_text(os.path.join(root, ROLLUP_JSON))
    if js_text is None:
        problems.append("%s missing" % ROLLUP_JSON)
        findings.append("%s missing" % ROLLUP_JSON)
    else:
        try:
            doc = json.loads(js_text)
        except ValueError as exc:
            doc = None
            problems.append("page-views.json does not parse: %s" % exc)
            findings.append("page-views.json does not parse")
        if isinstance(doc, dict):
            label_value = str(doc.get("label", ""))
            for frag in ROLLUP_LABEL_FRAGMENTS:
                if frag not in label_value:
                    problems.append("label missing %r: %r" % (frag,
                                                              label_value))
                    findings.append("page-views.json label missing %r" % frag)
    if problems:
        return result("S8", "rollup presence", "FAIL", "; ".join(problems),
                      findings)
    return result("S8", "rollup presence", "PASS",
                  "%s with 1 CONSTANTS block, %s header exact, "
                  "distinct_dates >= 24, label reads page views not visitors"
                  % (ROLLUP_SCRIPT, ROLLUP_CSV))


def leg_s9(root, label):
    problems = []
    findings = []
    memo_path = os.path.join(TEAM_DIR, MEMO_NAME)
    memo = read_text(memo_path)
    if memo is None:
        problems.append("flambeee-team/%s missing" % MEMO_NAME)
        findings.append("flambeee-team/%s missing" % MEMO_NAME)
    else:
        memo_lines = memo.splitlines()
        if len(memo_lines) > MEMO_MAX_LINES:
            problems.append("memo %d lines > %d" % (len(memo_lines),
                                                    MEMO_MAX_LINES))
            findings.append("memo %d lines > %d" % (len(memo_lines),
                                                    MEMO_MAX_LINES))
        rows = re.findall(r"^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|", memo, re.M)
        names = [r[1] for r in rows]
        channels_ok = (len(names) == len(CHANNEL_NAMES) and
                       all(n.startswith(want)
                           for n, want in zip(names, CHANNEL_NAMES)))
        if not channels_ok:
            problems.append("memo channels %s want %s" % (names,
                                                          CHANNEL_NAMES))
            findings.append("memo channel list wrong: %s" % names)
    decision_path = os.path.join(root, "docs", "design-decisions",
                                 "%s.md" % DECISION_ID)
    decision = read_text(decision_path)
    if decision is None:
        problems.append("docs/design-decisions/%s.md missing" % DECISION_ID)
        findings.append("decision %s missing" % DECISION_ID)
    else:
        sections = re.findall(r"^## ", decision, re.M)
        if len(sections) != DECISION_SECTIONS:
            problems.append("decision has %d sections, want %d"
                            % (len(sections), DECISION_SECTIONS))
            findings.append("decision sections %d, want %d"
                            % (len(sections), DECISION_SECTIONS))
    if problems:
        return result("S9", "docs presence", "FAIL", "; ".join(problems),
                      findings)
    return result("S9", "docs presence", "PASS",
                  "flambeee-team/%s %d lines <= %d with 3 channels in fixed "
                  "order; decision %s has %d sections"
                  % (MEMO_NAME, len(memo.splitlines()), MEMO_MAX_LINES,
                     DECISION_ID, DECISION_SECTIONS))


STATIC_LEGS = [leg_s1, leg_s2, leg_s3, leg_s4, leg_s5, leg_s6, leg_s7,
               leg_s8, leg_s9]


def run_static(root, label):
    results = []
    for leg in STATIC_LEGS:
        try:
            results.append(leg(root, label))
        except Exception as exc:  # a crashing leg is a FAIL, never a pass
            results.append(result(leg.__name__, "crashed", "FAIL",
                                  "%s: %s" % (type(exc).__name__, exc),
                                  ["%s crashed: %s" % (leg.__name__, exc)]))
    return results


# ---------------------------------------------------------------------------
# Live legs L1-L7 (only with --live, release wave)
# ---------------------------------------------------------------------------

def http_get(url, timeout=20):
    req = Request(url, headers={"User-Agent": "flambeee-discovery-proof/1.0"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except HTTPError as exc:
        return exc.code, b""
    except (URLError, OSError) as exc:
        return 0, str(exc).encode("utf-8", "replace")


def leg_l1(root, label):
    status, body = http_get(SITE_BASE + "/robots.txt")
    if status != 200:
        return result("L1", "live robots.txt", "FAIL",
                      "GET /robots.txt -> %s" % status,
                      ["live robots.txt status %s" % status])
    if len(body) != ROBOTS_BYTES or body.decode("utf-8", "replace") != ROBOTS_BODY:
        return result("L1", "live robots.txt", "FAIL",
                      "%d bytes, want byte-exact %d" % (len(body),
                                                        ROBOTS_BYTES),
                      ["live robots.txt body mismatch"])
    return result("L1", "live robots.txt", "PASS",
                  "GET /robots.txt -> 200, %d byte-exact body" % ROBOTS_BYTES)


def leg_l2(root, label):
    status, body = http_get(SITE_BASE + "/sitemap.xml")
    if status != 200:
        return result("L2", "live sitemap.xml", "FAIL",
                      "GET /sitemap.xml -> %s" % status,
                      ["live sitemap status %s" % status])
    try:
        tree = ET.fromstring(body.decode("utf-8", "replace"))
    except ET.ParseError as exc:
        return result("L2", "live sitemap.xml", "FAIL",
                      "XML parse error: %s" % exc,
                      ["live sitemap does not parse"])
    locs = [el.text.strip() for el in tree.iter()
            if el.tag.rsplit("}", 1)[-1] == "loc" and el.text]
    if set(locs) != set(CANONICAL_URLS) or len(locs) != URL_COUNT:
        return result("L2", "live sitemap.xml", "FAIL",
                      "%d locs, set mismatch" % len(locs),
                      ["live sitemap loc set mismatch"])
    return result("L2", "live sitemap.xml", "PASS",
                  "GET /sitemap.xml -> 200, %d locs" % len(locs))


def leg_l3(root, label):
    bad = []
    served_ok = 0
    for url in CANONICAL_URLS:
        rel = url_to_rel(url)
        status, body = http_get(url)
        if status != 200:
            bad.append("%s -> %s" % (url, status))
            continue
        served = body.decode("utf-8", "replace")
        repo = read_text(os.path.join(root, "website", rel)) or ""
        s_span, r_span = head_span(served), head_span(repo)
        if s_span is None or r_span is None:
            bad.append("%s missing head" % url)
            continue
        if served[s_span[0]:s_span[1]] != repo[r_span[0]:r_span[1]]:
            bad.append("%s served head != repo head" % url)
            continue
        served_ok += 1
    if bad:
        return result("L3", "live 24 page heads", "FAIL",
                      "%d/%d served heads match repo; first: %s"
                      % (served_ok, URL_COUNT, bad[0]),
                      ["live served head != repo: %s" % b for b in bad[:3]])
    return result("L3", "live 24 page heads", "PASS",
                  "%d/%d pages served with head == repo head"
                  % (served_ok, URL_COUNT))


def leg_l4(root, label):
    status, body = http_get(SITE_BASE + "/sw.js")
    if status != 200:
        return result("L4", "live sw.js", "FAIL", "GET /sw.js -> %s" % status,
                      ["live sw.js status %s" % status])
    text = body.decode("utf-8", "replace")
    assigns = re.findall(r"var CACHE_VERSION = (\d+);", text)
    block = precache_block(text)
    entries = re.findall(r"'([^']+)'", block) if block else []
    if len(assigns) != 1 or int(assigns[0]) != EXPECTED_CACHE:
        return result("L4", "live sw.js", "FAIL",
                      "served CACHE_VERSION %s, want %d"
                      % (assigns, EXPECTED_CACHE),
                      ["served CACHE_VERSION != %d" % EXPECTED_CACHE])
    if len(entries) != EXPECTED_PRECACHE:
        return result("L4", "live sw.js", "FAIL",
                      "served precache %d, want %d" % (len(entries),
                                                       EXPECTED_PRECACHE),
                      ["served precache != %d" % EXPECTED_PRECACHE])
    return result("L4", "live sw.js", "PASS",
                  "served CACHE_VERSION = %d, %d precache entries"
                  % (EXPECTED_CACHE, len(entries)))


def leg_l5(root, label):
    """Delegates to the adopted dev/live-channel-proof.py cold-load leg."""
    py = PLAYWRIGHT_PYTHON if os.path.isfile(PLAYWRIGHT_PYTHON) else sys.executable
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    try:
        proc = subprocess.run([py, os.path.join(root, "dev",
                                                "live-channel-proof.py")],
                              cwd=root, capture_output=True, text=True,
                              errors="replace", timeout=RUN_BUDGET_S,
                              env=env)
    except (OSError, subprocess.SubprocessError) as exc:
        return result("L5", "cold-load leg", "FAIL",
                      "delegation failed: %s" % exc,
                      ["L5 delegation failed: %s" % exc])
    tail = (proc.stdout or "").strip().splitlines()[-1:] or [""]
    if proc.returncode == 0:
        return result("L5", "cold-load leg", "PASS",
                      "live-channel-proof.py exit 0 (27 leaf pages, hub, "
                      "What's New %s): %s" % ("v0.80.0", tail[0][:80]))
    if proc.returncode == 3:
        return result("L5", "cold-load leg", "SKIP",
                      "live-channel-proof.py SKIP: %s" % tail[0][:160])
    return result("L5", "cold-load leg", "FAIL",
                  "live-channel-proof.py exit %d: %s"
                  % (proc.returncode, tail[0][:160]),
                  ["L5 live-channel-proof.py exit %d" % proc.returncode])


def csv_cell(csv_text, date, path):
    for line in csv_text.splitlines()[1:]:
        parts = line.split(",")
        if len(parts) == 4 and parts[0] == date and parts[1] == path:
            return int(parts[2]), int(parts[3])
    return 0, 0


def take_log_snapshot(dest):
    """Pull the live container access log to dest (the 236.1 snapshot
    command). Returns (ok, message)."""
    try:
        with open(dest, "w", encoding="utf-8", errors="replace") as fh:
            proc = subprocess.run(
                ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15",
                 "jake@ai-services", "docker logs flambeee-web"],
                stdout=fh, stderr=subprocess.PIPE, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)
    if proc.returncode != 0:
        return False, proc.stderr.decode("utf-8", "replace")[:160]
    return True, ""


def rollup_cell(root, log_path, tmpdir, tag):
    """Run the rollup over log_path into scratch outputs and return
    ((page_views, page_views_non_bot), error) for today's COLD_VISIT_PATH."""
    csv_out = os.path.join(tmpdir, "cell-%s.csv" % tag)
    json_out = os.path.join(tmpdir, "cell-%s.json" % tag)
    rc, _out, err = run_cmd(
        [sys.executable, os.path.join(root, ROLLUP_SCRIPT),
         "--source", "file", "--log", log_path,
         "--out-csv", csv_out, "--out-json", json_out],
        cwd=root, timeout=600)
    if rc != 0:
        return None, "rollup exit %d: %s" % (rc, err.strip()[:80])
    text = read_text(csv_out)
    if text is None:
        return None, "rollup wrote no csv"
    today = datetime.now(timezone.utc).date().isoformat()
    return csv_cell(text, today, COLD_VISIT_PATH), ""


def leg_l7(root, label, args):
    """One cold visit to COLD_VISIT_PATH: rollup delta exactly 1, matching
    nginx line, empty document.cookie, zero non-site requests.

    The before and after counts are both measured from the live container
    access log itself (fresh snapshot before the visit, fresh snapshot
    after), so earlier live legs (L3 page heads, L5 cold loads) and any
    other traffic cannot pollute the delta and the committed rollup outputs
    stay untouched."""
    tmpdir = tempfile.mkdtemp(prefix="discovery-l7-")
    pre_log = os.path.join(tmpdir, "pre.log")
    post_log = args.log or os.path.join(tmpdir, "post.log")
    ok, msg = take_log_snapshot(pre_log)
    if not ok:
        return result("L7", "cold-visit leg", "SKIP",
                      "snapshot unavailable: %s" % msg,
                      ["L7 snapshot unavailable: %s" % msg])
    before_cell, msg = rollup_cell(root, pre_log, tmpdir, "pre")
    if before_cell is None:
        return result("L7", "cold-visit leg", "FAIL",
                      "pre-visit rollup: %s" % msg,
                      ["L7 pre-visit rollup failed: %s" % msg])
    before = before_cell[0]

    code = (
        "import json, sys\n"
        "from playwright.sync_api import sync_playwright\n"
        "hosts = set()\n"
        "errors = []\n"
        "with sync_playwright() as p:\n"
        "    b = p.chromium.launch()\n"
        "    ctx = b.new_context()\n"
        "    page = ctx.new_page()\n"
        "    page.on('console', lambda m: errors.append(m.text) if m.type =="
        " 'error' else None)\n"
        "    page.on('request', lambda r: hosts.add(r.url.split('/')[2]))\n"
        "    resp = page.goto(sys.argv[1], wait_until='load')\n"
        "    page.wait_for_timeout(1500)\n"
        "    cookies = ctx.cookies()\n"
        "    status = resp.status if resp else 0\n"
        "    b.close()\n"
        "site = sys.argv[1].split('/')[2]\n"
        "print(json.dumps({'status': status, 'cookies': len(cookies),"
        " 'non_site': sorted(h for h in hosts if h != site),"
        " 'console_errors': errors}))\n")
    py = PLAYWRIGHT_PYTHON if os.path.isfile(PLAYWRIGHT_PYTHON) else sys.executable
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    try:
        proc = subprocess.run(
            [py, "-c", code, SITE_BASE + COLD_VISIT_PATH],
            capture_output=True, text=True, errors="replace", timeout=120,
            env=env)
    except (OSError, subprocess.SubprocessError) as exc:
        return result("L7", "cold-visit leg", "SKIP",
                      "Playwright unavailable: %s" % exc,
                      ["L7 Playwright unavailable: %s" % exc])
    if proc.returncode != 0:
        return result("L7", "cold-visit leg", "FAIL",
                      "browser leg failed: %s"
                      % (proc.stderr or "").strip()[:160],
                      ["L7 browser leg failed"])
    try:
        info = json.loads(proc.stdout.strip().splitlines()[-1])
    except ValueError:
        return result("L7", "cold-visit leg", "FAIL",
                      "no JSON from browser leg: %r" % proc.stdout[:120],
                      ["L7 browser leg produced no JSON"])
    problems = []
    if info.get("status") != 200:
        problems.append("status %s" % info.get("status"))
    if info.get("cookies"):
        problems.append("%d cookie(s) set" % len(info["cookies"]))
    if info.get("non_site"):
        problems.append("non-site requests: %s" % info["non_site"])
    if info.get("console_errors"):
        problems.append("console errors: %s" % info["console_errors"][:2])

    # fresh snapshot after the visit, then measure the delta
    if not args.log:
        ok, msg = take_log_snapshot(post_log)
        if not ok:
            return result("L7", "cold-visit leg", "FAIL",
                          "post snapshot unavailable: %s" % msg,
                          ["L7 post snapshot unavailable: %s" % msg])
    after_cell, msg = rollup_cell(root, post_log, tmpdir, "after")
    if after_cell is None:
        problems.append("post-visit rollup: %s" % msg)
    else:
        after = after_cell[0]
        delta = after - before
        if delta != 1:
            problems.append("rollup delta %d, want exactly 1" % delta)

    log_text = read_text(post_log) or ""
    needle = '"GET %s HTTP/' % COLD_VISIT_PATH
    line_present = any(
        needle in ln and " 200 " in ln and not ln.startswith("127.0.0.1")
        for ln in log_text.splitlines())
    if not line_present:
        problems.append("no matching non-healthcheck 200 line for %s in "
                        "the post-visit snapshot" % COLD_VISIT_PATH)
    if problems:
        return result("L7", "cold-visit leg", "FAIL", "; ".join(problems),
                      ["L7: " + p for p in problems])
    return result("L7", "cold-visit leg", "PASS",
                  "one cold load of %s: status 200, 0 cookies, 0 non-site "
                  "requests, 0 console errors, rollup delta exactly 1"
                  % COLD_VISIT_PATH)


def run_live(root, label, args, results):
    for leg in (leg_l1, leg_l2, leg_l3, leg_l4):
        try:
            results.append(leg(root, label))
        except Exception as exc:
            results.append(result(leg.__name__, "live", "FAIL",
                                  "%s: %s" % (type(exc).__name__, exc),
                                  ["%s crashed: %s" % (leg.__name__, exc)]))
    if args.browser:
        results.append(leg_l5(root, label))
        results.append(leg_l7(root, label, args))
    return results


# ---------------------------------------------------------------------------
# Recount leg L6: independent parser, never imports scripts/
# ---------------------------------------------------------------------------

def recount_parse(log_path, days, paths):
    """Own parser and own date handling: manual splitting, no shared code
    with scripts/flambeee-traffic-rollup.py."""
    months = {"Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04", "May": "05",
              "Jun": "06", "Jul": "07", "Aug": "08", "Sep": "09", "Oct": "10",
              "Nov": "11", "Dec": "12"}
    page = {}
    allpath = {}
    health = 0
    total = 0
    with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            total += 1
            if line.startswith("/docker-entrypoint.sh:"):
                continue
            if re.match(r"^\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2} \[\w+\] ",
                        line):
                continue
            if re.match(r"^\d+-[a-z0-9.-]+\.sh: ", line):
                continue
            try:
                addr = line.split(" ", 1)[0]
                open_br = line.index(" [")
                close_br = line.index("]", open_br)
                ts = line[open_br + 2:close_br]
                q1 = line.index('"', close_br)
                q2 = line.index('"', q1 + 1)
                request = line[q1 + 1:q2]
                rest = line[q2 + 1:].split()
                status = int(rest[0])
                ua = line.rsplit('"', 2)[-2]
            except (ValueError, IndexError):
                raise ValueError("unparseable line: %s" % line[:160])
            day_part, mon_part, tail = ts.split("/", 2)
            year, hour, minute, rest2 = tail.split(":")
            second, offset = rest2.split(" ")
            if mon_part not in months:
                raise ValueError("bad month: %s" % line[:160])
            if offset != "+0000":
                # apply the line's own offset, never the host clock
                sign = 1 if offset[0] == "+" else -1
                delta = sign * (int(offset[1:3]) * 60 + int(offset[3:5]))
                from datetime import timedelta, timezone as tzmod
                stamp = datetime(int(year), int(months[mon_part]),
                                 int(day_part), int(hour), int(minute),
                                 int(second.split(".")[0]))
                stamp = stamp.replace(tzinfo=tzmod(
                    timedelta(minutes=delta))).astimezone(timezone.utc)
                date = stamp.date().isoformat()
            else:
                date = "%s-%s-%s" % (year, months[mon_part], day_part)
            if addr == "127.0.0.1":
                health += 1
                continue
            fields = request.split()
            if len(fields) < 2 or fields[0] != "GET":
                continue
            if not (200 <= status <= 299):
                continue
            target = fields[1].split("?")[0].split("#")[0]
            if target == "/index.html":
                target = "/"
            is_page = target == "/" or target.endswith(".html")
            bot = any(tok in ua.lower() for tok in BOT_TOKENS_RECOUNT)
            cell = allpath.setdefault(date, [0, 0])
            cell[0] += 1
            cell[1] += 1 if bot else 0
            if is_page:
                pcell = page.setdefault((date, target), [0, 0])
                pcell[0] += 1
                pcell[1] += 1 if bot else 0
    return page, allpath, health, total


# Independent token list for the recount leg: same 52 tokens, re-derived
# here rather than imported, so a token bug in scripts/ shows as a mismatch.
BOT_TOKENS_RECOUNT = [
    "360spider", "fresh-domain-watch", "facebookexternalhit", "googlebot",
    "bingbot", "slurp", "duckduckbot", "baiduspider", "yandexbot", "applebot",
    "petalbot", "ahrefsbot", "semrushbot", "dotbot", "mj12bot", "seokicks",
    "screaming frog", "bytespider", "gptbot", "ccbot", "claudebot",
    "anthropic-ai", "perplexitybot", "amazonbot", "ia_archiver",
    "archive.org_bot", "twitterbot", "linkedinbot", "slackbot", "discordbot",
    "telegrambot", "whatsapp", "pinterest", "redditbot", "embedly",
    "feedfetcher", "w3c_validator", "curl", "wget", "python-requests",
    "go-http-client", "libwww-perl", "scrapy", "headlesschrome",
    "chrome-lighthouse", "pingdom", "uptimerobot", "statuscake", "site24x7",
    "flambeee-site-smoke/", "flambeee-story", "lightsword-nightly/",
]


def leg_recount(args):
    if not args.log:
        print("SKIP: --recount needs a snapshot log; take one first:")
        print("  " + RECOUNT_LOG_HINT)
        return 3
    if not os.path.isfile(args.log):
        print("SKIP: snapshot not found: %s; take one first:" % args.log)
        print("  " + RECOUNT_LOG_HINT)
        return 3
    csv_path = args.csv
    if not os.path.isfile(csv_path):
        print("FAIL: %s missing; run the rollup first" % csv_path)
        return 1
    csv_text = read_text(csv_path)
    try:
        page, allpath, health, total = recount_parse(args.log, RECOUNT_DAYS,
                                                     RECOUNT_PATHS)
    except ValueError as exc:
        print("FAIL: recount parser: %s" % exc)
        return 1

    cells = 0
    mismatches = []
    for day in RECOUNT_DAYS:
        for path in RECOUNT_PATHS:
            if path == "*":
                got = allpath.get(day, [0, 0])
            else:
                got = page.get((day, path), [0, 0])
            want_pv, want_nb = csv_cell(csv_text, day, path)
            cells += 1
            if (want_pv, want_nb) != (got[0], got[0] - got[1]):
                mismatches.append("%s %s: csv (%d, %d) recount (%d, %d)"
                                  % (day, path, want_pv, want_nb, got[0],
                                     got[0] - got[1]))
    # negative cell 1: /index.html must not appear as its own row
    if any(line.split(",")[1] == "/index.html"
           for line in csv_text.splitlines()[1:] if line):
        cells += 1
        mismatches.append("/index.html row present, must be folded into /")
    else:
        cells += 1
    # negative cell 2: healthcheck contributes 0 to every fixed cell
    health_cells = 0
    for day in RECOUNT_DAYS:
        for path in RECOUNT_PATHS:
            got = (allpath.get(day, [0, 0]) if path == "*"
                   else page.get((day, path), [0, 0]))
            want_pv, _want_nb = csv_cell(csv_text, day, path)
            if want_pv != got[0]:
                health_cells += 1
    cells += 1
    if health_cells:
        mismatches.append("%d fixed cell(s) include a 127.0.0.1-derived "
                          "count" % health_cells)

    if mismatches:
        print("CHECK L6 recount FAIL: %d/%d cells exact" % (cells - len(
            mismatches), cells))
        for m in mismatches:
            print("  - " + m)
        return 1
    print("CHECK L6 recount PASS: %d/%d cells exact (5 days x 4 paths + 2 "
          "negative), tolerance 0, healthcheck lines %d of %d excluded, "
          "healthcheck-derived contribution 0"
          % (cells, cells, health, total))
    return 0


# ---------------------------------------------------------------------------
# Red anchor: base checkout, static legs must be RED
# ---------------------------------------------------------------------------

REQUIRED_ANCHOR_FINDINGS = [
    "robots.txt missing",
    "sitemap.xml missing",
    "canonical 0/24",
    "og: 0/24",
    "twitter:card 0/24",
    "JSON-LD 0/24",
]


def leg_red_anchor(sha):
    tmp = tempfile.mkdtemp(prefix="discovery-red-%s-" % sha)
    rc, _out, err = run_cmd(["git", "worktree", "add", "--detach", tmp, sha])
    if rc != 0:
        print("FAIL: could not check out %s into a temp worktree: %s"
              % (sha, err.strip()[:200]))
        try:
            os.rmdir(tmp)
        except OSError:
            pass
        return 1
    try:
        results = run_static(tmp, sha)
        findings = []
        for res in results:
            print("CHECK %s %s %s: %s" % (res["id"], res["name"],
                                          res["status"], res["evidence"]))
            if res["status"] == "FAIL":
                findings.extend(res["findings"])
        cache_finding = any(
            ("CACHE_VERSION != %d" % EXPECTED_CACHE) in f for f in findings)
        missing = [f for f in REQUIRED_ANCHOR_FINDINGS
                   if not any(f in x for x in findings)]
        print("RED ANCHOR %s: %d finding(s), required named findings "
              "missing: %s" % (sha, len(findings),
                               ", ".join(missing) if missing else "none"))
        for f in findings:
            print("  - " + f)
        if not missing and cache_finding and len(findings) >= 7:
            print("RED: anchor is red at %s with %d findings (>= 7), "
                  "including the cache expectation mismatch with the "
                  "observed value printed above" % (sha, len(findings)))
            return 2
        print("FAIL: anchor at %s did not produce the required red state"
              % sha)
        return 1
    finally:
        run_cmd(["git", "worktree", "remove", "--force", tmp])
        run_cmd(["git", "worktree", "prune"])


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def print_results(results, mode):
    for res in results:
        print("CHECK %s %s %s: %s" % (res["id"], res["name"], res["status"],
                                      res["evidence"]))
    fails = sum(1 for r in results if r["status"] == "FAIL")
    skips = sum(1 for r in results if r["status"] == "SKIP")
    passes = sum(1 for r in results if r["status"] == "PASS")
    print("SUMMARY %s: %d legs, PASS %d, FAIL %d, SKIP %d"
          % (mode, len(results), passes, fails, skips))
    if fails:
        return 1
    if skips:
        return 3
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Discovery proof harness (Story 237): static legs S1-S9, "
                    "live legs L1-L7, recount leg, red anchor.")
    ap.add_argument("--live", action="store_true",
                    help="add the live HTTP legs (release wave, post-deploy)")
    ap.add_argument("--browser", action="store_true",
                    help="with --live: add the cold-load and cold-visit legs")
    ap.add_argument("--recount", action="store_true",
                    help="recount mode: re-derive the fixed cells from --log "
                         "and compare against --csv")
    ap.add_argument("--log", default=None, help="snapshot log for --recount")
    ap.add_argument("--csv", default=ROLLUP_CSV,
                    help="rollup CSV for --recount and --cold visit deltas")
    ap.add_argument("--red-anchor", nargs="?", const=RED_ANCHOR,
                    default=None, metavar="SHA",
                    help="check SHA out into a temp worktree and require RED "
                         "(default %s)" % RED_ANCHOR)
    args = ap.parse_args(argv)

    if args.red_anchor:
        return leg_red_anchor(args.red_anchor)

    if args.recount:
        return leg_recount(args)

    started = time.time()
    label = "candidate tree"
    results = run_static(REPO_ROOT, label)
    if args.live:
        results = run_live(REPO_ROOT, label, args, results)
    code = print_results(results, "live" if args.live else "static")
    elapsed = time.time() - started
    if not args.live and elapsed > STATIC_BUDGET_S:
        print("FAIL: static run took %.1fs, budget %ds"
              % (elapsed, STATIC_BUDGET_S))
        code = 1
    if args.live and elapsed > RUN_BUDGET_S:
        print("FAIL: live run took %.1fs, budget %ds"
              % (elapsed, RUN_BUDGET_S))
        code = 1
    return code


if __name__ == "__main__":
    sys.exit(main())
