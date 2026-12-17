#!/usr/bin/env python3
"""First-party access-log page-view rollup (Story 236, Session 94).

Reads the nginx access log of the flambeee-web container, by default with
`docker logs flambeee-web` (run on ai-services as jake) or from a snapshot
file with `--source file --log <path>`, and writes daily per-path 2xx GET
page-request counts to docs/traffic/page-views.csv and
docs/traffic/page-views.json.

The figure is a page-view count, never visitors. The container-local
healthcheck (remote_addr 127.0.0.1) is excluded by address, never by luck,
and its line total is reported in the run summary only. Bot lines are kept in
page_views and additionally counted via BOT_TOKENS so that
page_views_non_bot + page_views_bot == page_views on every row.

Exit codes: 0 outputs written, 1 FAIL, 2 RED (self-check fixture), 3 SKIP.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

# ---------------------------------------------------------------------------
# CONSTANTS (single home for every tuning constant, contract section 236.3)
# ---------------------------------------------------------------------------
SOURCE_DEFAULT = "docker"                    # docker or file
DOCKER_LOG_CMD = "docker logs flambeee-web"
HEALTHCHECK_ADDR = "127.0.0.1"
METHOD = "GET"
STATUS_MIN = 200
STATUS_MAX = 299
PAGE_SUFFIX = ".html"
HUB_PATH = "/"
INDEX_ALIAS = "/index.html"                 # maps to HUB_PATH
BACKFILL_START = "2026-11-23"
MIN_BACKFILL_DATES = 24
BOT_TOKENS = [
    "360spider", "fresh-domain-watch", "facebookexternalhit",
    "googlebot", "bingbot", "slurp", "duckduckbot", "baiduspider", "yandexbot",
    "applebot",
    "petalbot", "ahrefsbot", "semrushbot", "dotbot", "mj12bot", "seokicks",
    "screaming frog",
    "bytespider", "gptbot", "ccbot", "claudebot", "anthropic-ai",
    "perplexitybot", "amazonbot",
    "ia_archiver", "archive.org_bot", "twitterbot", "linkedinbot", "slackbot",
    "discordbot",
    "telegrambot", "whatsapp", "pinterest", "redditbot", "embedly",
    "feedfetcher",
    "w3c_validator", "curl", "wget", "python-requests", "go-http-client",
    "libwww-perl",
    "scrapy", "headlesschrome", "chrome-lighthouse", "pingdom",
    "uptimerobot", "statuscake",
    "site24x7", "flambeee-site-smoke/", "flambeee-story", "lightsword-nightly/",
]
BOT_TOKENS_VERSION = 1
OUT_CSV = "docs/traffic/page-views.csv"
OUT_JSON = "docs/traffic/page-views.json"
LABEL = "page views (2xx GET page requests), not visitors"
HEALTHCHECK_RULE = "remote_addr 127.0.0.1 excluded"
# Ops procedure from contract 236.1, printed on SKIP. Snapshots stay on
# ai-services and are never committed.
SNAPSHOT_CMD = ("ssh jake@ai-services 'docker logs flambeee-web' > "
                "/home/jake/flambeee-traffic/snapshots/"
                "flambeee-web-access-<UTC-date>.log")
# Order-of-magnitude sanity references from the Wave 1 probe. Not equality
# gates: the equality gate is the independent recount in contract 236.6.
SANITY_REFERENCES = {"2026-11-23": 265, "2026-11-28": 1423, "2026-12-16": 510}
# Container runtime output that shares the container stdout stream with the
# access log. Not access-log lines: excluded before parsing and reported in
# the run summary. Anything else that fails the combined format is
# unparseable (log format drift is loud, never averaged away).
RUNTIME_NOISE_PREFIXES = ("/docker-entrypoint.sh:",)
RUNTIME_NOISE_RE = re.compile(
    r"^(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2} \[\w+\] "      # nginx error log
    r"|\d+-[a-z0-9.-]+\.sh: )"                              # entrypoint.d script
)

# Combined nginx log format: remote_addr ident user [time] "request"
# status bytes "referer" "user-agent". The ident/user fields are not
# always "-" (observed: `172.22.0.1 - tomcat [...]`), and the request
# field can be "-" for a malformed request line.
LINE_RE = re.compile(
    r'^(?P<addr>\S+) (?P<ident>\S+) (?P<user>\S+) \[(?P<ts>[^\]]+)\] '
    r'"(?P<req>[^"]*)" (?P<status>\d{3}) (?P<size>\S+) '
    r'"(?P<ref>[^"]*)" "(?P<ua>[^"]*)"$'
)
REQ_RE = re.compile(r"^(?P<method>\S+) (?P<target>\S+) (?P<proto>\S+)$")
TS_RE = re.compile(
    r"^(?P<day>\d{2})/(?P<mon>[A-Z][a-z]{2})/(?P<year>\d{4}):"
    r"(?P<h>\d{2}):(?P<m>\d{2}):(?P<s>\d{2}) (?P<off>[+-]\d{4})$"
)
MONTHS = {"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
          "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12}
DOT_QUAD_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def parse_timestamp(ts):
    """utc_date from the bracketed timestamp, applying its own offset."""
    m = TS_RE.match(ts)
    if not m or m.group("mon") not in MONTHS:
        return None
    try:
        hour, minute, second = int(m.group("h")), int(m.group("m")), int(m.group("s"))
        off = m.group("off")
        sign = 1 if off[0] == "+" else -1
        off_minutes = sign * (int(off[1:3]) * 60 + int(off[3:5]))
        local = datetime(int(m.group("year")), MONTHS[m.group("mon")],
                         int(m.group("day")), hour, minute, second)
        aware = local.replace(
            tzinfo=timezone(timedelta(minutes=off_minutes)))
        return aware.astimezone(timezone.utc).date().isoformat()
    except ValueError:
        return None


def normalize_path(target):
    """Strip query and fragment, then fold /index.html to /. Byte-exact else."""
    path = target.split("?", 1)[0].split("#", 1)[0]
    if path == INDEX_ALIAS:
        return HUB_PATH
    return path


def is_page_path(path):
    return path == HUB_PATH or path.endswith(PAGE_SUFFIX)


def is_bot(ua):
    low = ua.lower()
    for token in BOT_TOKENS:
        if token in low:
            return True
    return False


def is_runtime_noise(line):
    if line.startswith(RUNTIME_NOISE_PREFIXES):
        return True
    return bool(RUNTIME_NOISE_RE.match(line))


class Aggregator(object):
    """Collects per (date, path) and per date counts from parsed lines."""

    def __init__(self):
        self.page = {}          # (date, path) -> [total, bot]
        self.all_path = {}      # date -> [total, bot]
        self.healthcheck = 0
        self.unparseable = 0
        self.first_bad_line = None
        self.parsed_lines = 0
        self.total_lines = 0
        self.runtime_lines = 0

    def add_line(self, line):
        self.total_lines += 1
        if is_runtime_noise(line):
            self.runtime_lines += 1
            return
        m = LINE_RE.match(line)
        if not m:
            self.unparseable += 1
            if self.first_bad_line is None:
                self.first_bad_line = line
            return
        req = REQ_RE.match(m.group("req"))
        if not req:
            self.unparseable += 1
            if self.first_bad_line is None:
                self.first_bad_line = line
            return
        date = parse_timestamp(m.group("ts"))
        if date is None:
            self.unparseable += 1
            if self.first_bad_line is None:
                self.first_bad_line = line
            return
        self.parsed_lines += 1
        if m.group("addr") == HEALTHCHECK_ADDR:
            self.healthcheck += 1
            return
        if req.group("method") != METHOD:
            return
        try:
            status = int(m.group("status"))
        except ValueError:
            self.unparseable += 1
            if self.first_bad_line is None:
                self.first_bad_line = line
            return
        if not (STATUS_MIN <= status <= STATUS_MAX):
            return
        bot = 1 if is_bot(m.group("ua")) else 0
        # all-path total: every GET 2xx request, page path or not
        cell = self.all_path.setdefault(date, [0, 0])
        cell[0] += 1
        cell[1] += bot
        path = normalize_path(req.group("target"))
        if is_page_path(path):
            pcell = self.page.setdefault((date, path), [0, 0])
            pcell[0] += 1
            pcell[1] += bot

    def dates(self):
        return sorted(d for d, v in self.all_path.items() if v[0] >= 1)


def read_source(source, log_path):
    """Return (lines, error_message). error_message None means success."""
    if source == "file":
        if not log_path:
            return None, ("--source file needs --log <path>; no snapshot "
                          "given, no source read")
        try:
            with open(log_path, "r", encoding="utf-8", errors="replace") as fh:
                return fh.read().splitlines(), None
        except OSError as exc:
            return None, "unreadable source %s: %s" % (log_path, exc)
    # docker source
    try:
        proc = subprocess.run(DOCKER_LOG_CMD.split(), capture_output=True,
                              text=True, errors="replace", timeout=600)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, "docker source unavailable: %s" % exc
    if proc.returncode != 0:
        return None, "docker source unavailable (%s): %s" % (
            proc.returncode, (proc.stderr or "").strip().splitlines()[-1:]
            or "no error text")
    return proc.stdout.splitlines(), None


# ---------------------------------------------------------------------------
# Output builders
# ---------------------------------------------------------------------------

def build_csv(agg):
    rows = []
    for date in agg.dates():
        total, bot = agg.all_path[date]
        rows.append((date, "*", total, total - bot))
        for (d, path), (t, b) in agg.page.items():
            if d == date and t >= 1:
                rows.append((date, path, t, t - b))
    rows.sort(key=lambda r: (r[0], r[1]))   # plain ASCII byte order
    out = ["date,path,page_views,page_views_non_bot"]
    for r in rows:
        out.append("%s,%s,%d,%d" % r)
    return "\n".join(out) + "\n"


def build_json(agg, source_label, generated_utc):
    days = []
    for date in agg.dates():
        total, bot = agg.all_path[date]
        paths = {}
        for (d, path), (t, b) in agg.page.items():
            if d == date and t >= 1:
                paths[path] = {"page_views": t, "page_views_non_bot": t - b}
        ordered = {p: paths[p] for p in sorted(paths)}
        day_page = sum(v["page_views"] for v in ordered.values())
        # bot split per day from the page cells
        bot_sum = 0
        for (d, path), (t, b) in agg.page.items():
            if d == date and t >= 1:
                bot_sum += b
        days.append({
            "date": date,
            "page_views": day_page,
            "page_views_non_bot": day_page - bot_sum,
            "page_views_bot": bot_sum,
            "all_get_2xx": total,
            "paths": ordered,
        })
    doc = {
        "generated_utc": generated_utc,
        "source": source_label,
        "label": LABEL,
        "healthcheck_rule": HEALTHCHECK_RULE,
        "bot_tokens_version": BOT_TOKENS_VERSION,
        "backfill_from": BACKFILL_START,
        "backfill_to": agg.dates()[-1] if agg.dates() else BACKFILL_START,
        "distinct_dates": len(agg.dates()),
        "healthcheck_lines_excluded": agg.healthcheck,
        "unparseable_lines": agg.unparseable,
        "bot_tokens": list(BOT_TOKENS),
        "days": days,
    }
    return doc


def json_text(doc):
    return json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=False) + "\n"


# ---------------------------------------------------------------------------
# Self-check (fixture; exit 2 RED on wrong counts)
# ---------------------------------------------------------------------------

FIXTURE_LINES = [
    # container runtime noise on the stdout stream: not access-log lines
    "/docker-entrypoint.sh: Configuration complete; ready for start up",
    # healthcheck, excluded by address (2 lines)
    '127.0.0.1 - - [23/Nov/2026:01:00:00 +0000] "GET /index.html HTTP/1.1" '
    '200 60409 "-" "Wget"',
    '127.0.0.1 - - [23/Nov/2026:01:00:30 +0000] "GET /index.html HTTP/1.1" '
    '200 60409 "-" "Wget"',
    # hub via /index.html and via / : one folded / row (2 non-bot)
    '172.22.0.1 - - [23/Nov/2026:02:00:00 +0000] "GET /index.html HTTP/1.1" '
    '200 100 "-" "Mozilla/5.0 (Macintosh)"',
    '172.22.0.1 - - [23/Nov/2026:02:10:00 +0000] "GET / HTTP/1.1" '
    '200 100 "-" "Mozilla/5.0 (iPhone)"',
    # query strip, non-bot
    '172.22.0.1 - - [23/Nov/2026:03:00:00 +0000] "GET /games/gavel.html?x=1 '
    'HTTP/1.1" 200 100 "-" "Mozilla/5.0 (Windows NT 10.0)"',
    # bot line on an app page
    '172.22.0.1 - - [23/Nov/2026:04:00:00 +0000] "GET /apps/timer.html '
    'HTTP/1.1" 200 100 "-" "Mozilla/5.0 (compatible; Googlebot/2.1)"',
    # non-page path: all-path total only
    '172.22.0.1 - - [23/Nov/2026:05:00:00 +0000] "GET /favicon.ico HTTP/1.1" '
    '200 100 "-" "Mozilla/5.0 (Macintosh)"',
    # non-2xx: excluded everywhere
    '172.22.0.1 - - [23/Nov/2026:06:00:00 +0000] "GET /games/gavel.html '
    'HTTP/1.1" 404 60409 "-" "Mozilla/5.0 (Macintosh)"',
    # non-GET: excluded everywhere
    '172.22.0.1 - - [23/Nov/2026:07:00:00 +0000] "HEAD / HTTP/1.1" '
    '200 0 "-" "Mozilla/5.0 (Macintosh)"',
    # second date, bot token curl, 206 is still 2xx
    '100.76.243.24 - - [24/Nov/2026:09:00:00 +0000] "GET /games/gavel.html '
    'HTTP/1.1" 206 100 "-" "curl/8.4.0"',
    # non-ascii ident field shape from the real log: parses, not a page hit
    '172.22.0.1 - tomcat [24/Nov/2026:10:00:00 +0000] "GET /manager/html '
    'HTTP/1.1" 404 60409 "-" "nettelemetry-pentest/1.0"',
]

FIXTURE_EXPECTED_CSV = (
    "date,path,page_views,page_views_non_bot\n"
    "2026-11-23,*,5,4\n"
    "2026-11-23,/,2,2\n"
    "2026-11-23,/apps/timer.html,1,0\n"
    "2026-11-23,/games/gavel.html,1,1\n"
    "2026-11-24,*,1,0\n"
    "2026-11-24,/games/gavel.html,1,0\n"
)


def run_self_check():
    agg = Aggregator()
    for line in FIXTURE_LINES:
        agg.add_line(line)
    problems = []
    if agg.total_lines != len(FIXTURE_LINES):
        problems.append("total_lines %d want %d" % (agg.total_lines,
                                                    len(FIXTURE_LINES)))
    if agg.healthcheck != 2:
        problems.append("healthcheck %d want 2" % agg.healthcheck)
    if agg.runtime_lines != 1:
        problems.append("runtime_lines %d want 1" % agg.runtime_lines)
    if agg.unparseable != 0:
        problems.append("unparseable %d want 0" % agg.unparseable)
    if agg.parsed_lines != len(FIXTURE_LINES) - 1:
        problems.append("parsed_lines %d want %d" % (
            agg.parsed_lines, len(FIXTURE_LINES) - 1))
    csv_text = build_csv(agg)
    if csv_text != FIXTURE_EXPECTED_CSV:
        problems.append("csv mismatch:\n--- got ---\n%s--- want ---\n%s"
                        % (csv_text, FIXTURE_EXPECTED_CSV))
    doc = build_json(agg, "self-check fixture", "1970-01-01T00:00:00Z")
    if doc["distinct_dates"] != 2:
        problems.append("distinct_dates %d want 2" % doc["distinct_dates"])
    if doc["healthcheck_lines_excluded"] != 2:
        problems.append("healthcheck_lines_excluded %d want 2"
                        % doc["healthcheck_lines_excluded"])
    if doc["backfill_to"] != "2026-11-24":
        problems.append("backfill_to %s want 2026-11-24" % doc["backfill_to"])
    day1 = doc["days"][0]
    if (day1["page_views"], day1["page_views_non_bot"],
            day1["page_views_bot"], day1["all_get_2xx"]) != (4, 3, 1, 5):
        problems.append("day1 counts %s want (4, 3, 1, 5)" % (
            (day1["page_views"], day1["page_views_non_bot"],
             day1["page_views_bot"], day1["all_get_2xx"]),))
    if day1["paths"].get("/") != {"page_views": 2, "page_views_non_bot": 2}:
        problems.append("hub fold wrong: %r" % (day1["paths"].get("/"),))
    if "/index.html" in day1["paths"]:
        problems.append("/index.html row present, must fold into /")
    # bot split arithmetic on every row
    for day in doc["days"]:
        if day["page_views_non_bot"] + day["page_views_bot"] != day["page_views"]:
            problems.append("bot split broken on %s" % day["date"])
        for p, v in day["paths"].items():
            if v["page_views_non_bot"] > v["page_views"]:
                problems.append("non_bot > page_views on %s %s"
                                % (day["date"], p))
    # PII: no dot-quad address anywhere in the emitted text. The one
    # exception is the contract-mandated healthcheck_rule string, which names
    # the excluded address by definition and carries no client data.
    scanned_json = json_text(doc).replace(
        '"healthcheck_rule": "%s"' % HEALTHCHECK_RULE, "")
    for name, text in (("csv", csv_text), ("json", scanned_json)):
        m = DOT_QUAD_RE.search(text)
        if m:
            problems.append("%s contains a dot-quad address: %s" % (name,
                                                                   m.group(0)))
    # bot token list shape
    if len(BOT_TOKENS) != 52:
        problems.append("BOT_TOKENS has %d tokens, want 52" % len(BOT_TOKENS))
    if len(set(BOT_TOKENS)) != len(BOT_TOKENS):
        problems.append("BOT_TOKENS has duplicates")
    for bad in ("bot", "monitor", "chrome"):
        if bad in BOT_TOKENS:
            problems.append("forbidden bare token %r in BOT_TOKENS" % bad)

    if problems:
        print("SELF-CHECK RED: %d problem(s)" % len(problems))
        for p in problems:
            print("  - " + p)
        return 2
    print("SELF-CHECK PASS: fixture counts exact, bot split exact, "
          "healthcheck 2 excluded, /index.html folded into /, "
          "no dot-quad address in output, %d bot tokens" % len(BOT_TOKENS))
    return 0


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(
        description="First-party page-view rollup from the flambeee-web "
                    "access log (Story 236).")
    ap.add_argument("--source", choices=["docker", "file"],
                    default=SOURCE_DEFAULT)
    ap.add_argument("--log", help="snapshot path for --source file")
    ap.add_argument("--out-csv", default=OUT_CSV)
    ap.add_argument("--out-json", default=OUT_JSON)
    ap.add_argument("--stdout", action="store_true",
                    help="also print the CSV to stdout")
    ap.add_argument("--self-check", action="store_true",
                    help="run the IP-free fixture and exit 0 or 2")
    args = ap.parse_args(argv)

    if args.self_check:
        return run_self_check()

    lines, err = read_source(args.source, args.log)
    if err is not None:
        # docker unavailable with no snapshot is an honest SKIP, not a count
        if args.source == "docker" and not args.log:
            print("SKIP: %s" % err)
            print("no counts claimed; take a snapshot first:")
            print("  " + SNAPSHOT_CMD)
            return 3
        print("FAIL: %s" % err)
        return 1

    source_label = (DOCKER_LOG_CMD if args.source == "docker"
                    else "file %s" % (args.log or ""))
    if args.source == "docker" and args.log:
        source_label = "%s (fallback to file %s)" % (DOCKER_LOG_CMD, args.log)

    agg = Aggregator()
    for line in lines:
        agg.add_line(line)

    if agg.parsed_lines == 0:
        print("FAIL: zero parsed lines from %s (%d lines read)"
              % (source_label, agg.total_lines))
        return 1
    if agg.unparseable > 0:
        print("FAIL: %d unparseable line(s) from %s (log format drift is "
              "never averaged away)" % (agg.unparseable, source_label))
        print("first offending line: %s" % agg.first_bad_line)
        return 1

    dates = agg.dates()
    if len(dates) < MIN_BACKFILL_DATES:
        print("FAIL: distinct_dates %d < MIN_BACKFILL_DATES %d (range %s..%s)"
              % (len(dates), MIN_BACKFILL_DATES,
                 dates[0] if dates else "none", dates[-1] if dates else "none"))
        return 1

    generated_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    csv_text = build_csv(agg)
    doc = build_json(agg, source_label, generated_utc)

    # AC-9 privacy: no client address may leak into any output line
    scanned = json_text(doc).replace(
        '"healthcheck_rule": "%s"' % HEALTHCHECK_RULE, "")
    leak = DOT_QUAD_RE.search(csv_text) or DOT_QUAD_RE.search(scanned)
    if leak:
        print("FAIL: output would contain a dot-quad address: %s"
              % leak.group(0))
        return 1

    for path in (args.out_csv, args.out_json):
        parent = os.path.dirname(path)
        if parent:
            os.makedirs(parent, exist_ok=True)
    with open(args.out_csv, "w", encoding="utf-8", newline="") as fh:
        fh.write(csv_text)
    with open(args.out_json, "w", encoding="utf-8", newline="") as fh:
        fh.write(json_text(doc))

    if args.stdout:
        sys.stdout.write(csv_text)

    row_count = sum(1 for line in csv_text.splitlines()[1:] if line)
    print("rollup summary")
    print("  source: %s" % source_label)
    print("  label: %s" % LABEL)
    print("  lines read: %d (parsed access lines %d, container runtime "
          "output %d, healthcheck %d, unparseable %d)"
          % (agg.total_lines, agg.parsed_lines, agg.runtime_lines,
             agg.healthcheck, agg.unparseable))
    print("  healthcheck_rule: %s (excluded by address, reported here only,"
          " 0 in every output row)" % HEALTHCHECK_RULE)
    print("  dates: %s..%s (distinct_dates %d, MIN_BACKFILL_DATES %d)"
          % (dates[0], dates[-1], len(dates), MIN_BACKFILL_DATES))
    print("  csv rows: %d (sparse, page_views >= 1, path * = all-path total)"
          % row_count)
    print("  bot handling: BOT_TOKENS v%d, %d tokens, substring match on the"
          " lowercased user-agent; non_bot + bot == page_views on every row"
          % (BOT_TOKENS_VERSION, len(BOT_TOKENS)))
    print("  outputs: %s, %s" % (args.out_csv, args.out_json))
    print("  sanity references (not equality gates):")
    by_date = {d: doc_day for d, doc_day in
               ((dd["date"], dd) for dd in doc["days"])}
    for ref_date, ref_value in sorted(SANITY_REFERENCES.items()):
        got = by_date.get(ref_date, {}).get("page_views", 0)
        print("    %s page_views %d (reference %d)" % (ref_date, got,
                                                      ref_value))
    return 0


if __name__ == "__main__":
    sys.exit(main())
