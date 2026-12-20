#!/usr/bin/env python3
"""EMPTY HANDS proof harness and balance gate (Story 144, Session 65).

Runs under: env -u PYTHONPATH /home/jake/.hermes/flambeee/.venv/bin/python dev/empty-hands-proof.py

What it does:
  1. Locates the repo root from its own path and requires
     website/games/empty-hands.html. Absent file -> RED anchor, exit 2.
  2. Parses the shipped CONFIG object and fails on any drift from the
     mirrored M.3 constants (names the drifted constant).
  3. Loads the committed seed manifest dev/empty-hands-seeds.json
     (SEED_BASE 3000, level L seeds 3000 + L*1000 + s, s 0..199).
  4. Mirrors the dealer (mulberry32 exactly per M.2), val_at shrink rule,
     and exact interval DP optimal spend / purse formula.
  5. Plays four policies per level shape (solver, fixed-greedy, random
     legal-end, never-give) and enforces gates 1-6.
  6. Drives the shipped page in real Chromium at 1280x800 and 375x667
     with real clicks and taps (gate 7) and a fresh-profile play-counter
     leg (gate 8).
  7. Session 87 (Stories 214/215): real touch contexts at 375x667 and
     320x568 prove the 44 px coin target, exact end-tap arbitration,
     one-gesture-one-gift, wrapped-row overflow, `.end` identity, the
     accepts RangeError guard and clamp, the 8-board page-versus-mirror
     cross check, and the structural waiting-token scan (fixture split
     proves a rename cannot evade it).

Exit codes: 0 every check green; 2 game file absent (RED anchor) or the
--red-anchor base reproduces the pre-fix red as designed; 1 any other
failure, with the failing check named; 3 a skip flag
(--sim-only/--viewport=/--port=) narrowed the run while every executed
check passed (FAIL dominates SKIP, so any CHECK FAIL still exits 1).
"""

import json
import random
import re
import statistics
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

# --------------------------------------------------------------------------
# Mirrored M.3 constants. The shipped CONFIG must match these exactly.
# --------------------------------------------------------------------------
EXPECTED = {
    "N_PER_LEVEL": [8, 9, 10, 11, 12, 12],
    "VMIN": 1,
    "VMAX": 9,
    "SLACK_PER_LEVEL": [3, 2, 1, 0, 0, 0],
    "LEVEL_CAP": 6,
    "SHRINK_STEP": 1,
    "SHRINK_FLOOR": 1,
    "BEST_KEY": "flambeee-empty-hands-best",
}

SEED_BASE = 3000
RUNS_PER_LEVEL = 200
GAME_REL = Path("website/games/empty-hands.html")
MANIFEST_NAME = "dev/empty-hands-seeds.json"
BROWSER_PORT = 8933

CHECKS = []  # (name, passed: bool, detail: str)


def record(name, passed, detail=""):
    CHECKS.append((name, bool(passed), detail))
    return passed


def repo_root():
    # dev/empty-hands-proof.py -> repo root is the parent of dev/.
    return Path(__file__).resolve().parent.parent


# --------------------------------------------------------------------------
# M.2 mirror: dealer, shrink rule, interval DP.
# --------------------------------------------------------------------------
def mulberry32(seed):
    state = seed & 0xFFFFFFFF

    def nxt():
        nonlocal state
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = state
        t = (t ^ (t >> 15)) * (t | 1) & 0xFFFFFFFF
        t ^= t + ((t ^ (t >> 7)) * (t | 61) & 0xFFFFFFFF) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return nxt


def deal(seed, n, vmax=9):
    r = mulberry32(seed)
    return [1 + int(r() * vmax) for _ in range(n)]


def val_at(v, turn):
    return max(1, v - (turn - 1))


def optimal_spend(coins):
    n = len(coins)
    dp = [[0] * n for _ in range(n)]
    for i in range(n):
        dp[i][i] = val_at(coins[i], n)
    for length in range(2, n + 1):
        t = n - length + 1
        for i in range(0, n - length + 1):
            j = i + length - 1
            left = val_at(coins[i], t) + dp[i + 1][j]
            right = val_at(coins[j], t) + dp[i][j - 1]
            dp[i][j] = left if left <= right else right
    return dp[0][n - 1]


def play(coins, purse, policy, rng=None, trace=None):
    """Play one board. Returns (win, spent, purses_after_each_gift).

    trace, when a list, receives the purse value after every gift so the
    caller can assert strict monotonic decrease.
    """
    row = list(coins)
    spent = 0
    turn = 0
    while row:
        turn += 1
        lv = val_at(row[0], turn)
        rv = val_at(row[-1], turn)
        if lv > purse and rv > purse:
            return False, spent, trace
        if policy == "solver":
            take = solver_take(row, turn)
        elif policy == "greedy":
            take = 0 if lv <= rv else 1
        elif policy == "worst":
            take = 0 if lv >= rv else 1
        elif policy == "random":
            choices = []
            if lv <= purse:
                choices.append(0)
            if rv <= purse:
                choices.append(1)
            take = rng.choice(choices)
        elif policy == "never":
            return False, spent, trace
        else:
            raise ValueError("unknown policy %r" % policy)
        cost = lv if take == 0 else rv
        if cost > purse:
            return False, spent, trace
        purse -= cost
        spent += cost
        if trace is not None:
            trace.append(purse)
        if take == 0:
            row.pop(0)
        else:
            row.pop()
    return True, spent, trace


def solver_take_live(cur):
    """Optimal end choice for CURRENT (already shrunk) row values.

    Used by the browser leg, where row() returns post-shrink values.
    Future gifts shrink survivors by 1 per turn, floor 1.
    """
    memo = {}

    def shrink(vals):
        return [v - 1 if v > 1 else 1 for v in vals]

    def solve(vals):
        key = tuple(vals)
        if key in memo:
            return memo[key]
        if len(vals) == 1:
            out = vals[0]
        else:
            out = min(
                vals[0] + solve(shrink(vals[1:])),
                vals[-1] + solve(shrink(vals[:-1])),
            )
        memo[key] = out
        return out

    if len(cur) == 1:
        return 0
    left = cur[0] + solve(shrink(cur[1:]))
    right = cur[-1] + solve(shrink(cur[:-1]))
    return 0 if left <= right else 1


def solver_take(row, turn):
    """Optimal end choice for the dealt row (unshrunk values) at 1-indexed turn.

    row holds dealt values; val_at maps them to the current turn, so the
    recursion advances the turn without touching the values.
    """
    memo = {}

    def solve(vals, t):
        key = (tuple(vals), t)
        if key in memo:
            return memo[key]
        if len(vals) == 1:
            out = val_at(vals[0], t)
        else:
            out = min(
                val_at(vals[0], t) + solve(vals[1:], t + 1),
                val_at(vals[-1], t) + solve(vals[:-1], t + 1),
            )
        memo[key] = out
        return out

    if len(row) == 1:
        return 0
    left = val_at(row[0], turn) + solve(row[1:], turn + 1)
    right = val_at(row[-1], turn) + solve(row[:-1], turn + 1)
    return 0 if left <= right else 1


# --------------------------------------------------------------------------
# Shipped file: CONFIG parse and drift check.
# --------------------------------------------------------------------------
def parse_shipped_config(text):
    m = re.search(r"CONFIG\s*=\s*\{", text)
    if not m:
        return None, "no CONFIG object found"
    depth = 0
    start = m.end() - 1
    end = None
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                end = i
                break
    if end is None:
        return None, "CONFIG object has unbalanced braces"
    body = text[start : end + 1]

    def get_int(key):
        mm = re.search(key + r"\s*:\s*(-?\d+)", body)
        return int(mm.group(1)) if mm else None

    def get_list(key):
        mm = re.search(key + r"\s*:\s*\[([^\]]*)\]", body)
        if not mm:
            return None
        return [int(x) for x in re.findall(r"-?\d+", mm.group(1))]

    def get_str(key):
        mm = re.search(key + r"""\s*:\s*['"]([^'"]+)['"]""", body)
        return mm.group(1) if mm else None

    return (
        {
            "N_PER_LEVEL": get_list("N_PER_LEVEL"),
            "VMIN": get_int("VMIN"),
            "VMAX": get_int("VMAX"),
            "SLACK_PER_LEVEL": get_list("SLACK_PER_LEVEL"),
            "LEVEL_CAP": get_int("LEVEL_CAP"),
            "SHRINK_STEP": get_int("SHRINK_STEP"),
            "SHRINK_FLOOR": get_int("SHRINK_FLOOR"),
            "BEST_KEY": get_str("BEST_KEY"),
        },
        "",
    )


def check_drift(shipped):
    drifts = []
    for key, want in EXPECTED.items():
        got = shipped.get(key)
        if got != want:
            drifts.append("%s: shipped %r != contract %r" % (key, got, want))
    return drifts


# --------------------------------------------------------------------------
# Gate 6 static scan: no waiting-action handler in the shipped file.
# --------------------------------------------------------------------------
WAITING_WORDS = ("pass", "hold", "skip", "undo")


def static_wait_scan(text):
    hits = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        code = line.split("//")[0]
        for word in WAITING_WORDS:
            for mm in re.finditer(r"\b%s\b" % word, code, re.IGNORECASE):
                ctx = code[max(0, mm.start() - 60) : mm.end() + 60]
                if re.search(
                    r"addEventListener|onclick|onkey|data-action|\bid\s*=|"
                    r"class\s*=|aria-label|button|key\s*[:=]|action|handler",
                    ctx,
                    re.IGNORECASE,
                ):
                    hits.append("line %d: %s" % (lineno, code.strip()[:120]))
    return hits


# --------------------------------------------------------------------------
# Sim band.
# --------------------------------------------------------------------------
def level_shapes():
    n_list = EXPECTED["N_PER_LEVEL"]
    s_list = EXPECTED["SLACK_PER_LEVEL"]
    return [
        (L, n_list[L - 1], s_list[L - 1]) for L in range(1, EXPECTED["LEVEL_CAP"] + 1)
    ]


def run_sim(manifest):
    per_level = {}
    for L, n, slack in level_shapes():
        seeds = manifest["levels"][str(L)]
        solver_w = greedy_w = 0
        rand_acc = 0.0
        nevers = 0
        spends = []
        solvable = 0
        mono_ok = 0
        for seed in seeds:
            coins = deal(seed, n, EXPECTED["VMAX"])
            opt = optimal_spend(coins)
            purse = opt + slack
            spends.append(opt)
            if opt <= purse:
                solvable += 1
            trace = []
            w, _, _ = play(coins, purse, "solver", trace=trace)
            solver_w += w
            # Every recorded gift must strictly drop the purse, however long
            # the run lasted (BUST traces are shorter but still monotone).
            mono_ok += all(b < a for a, b in zip([purse] + trace[:-1], trace))
            trace = []
            w, _, _ = play(coins, purse, "greedy", trace=trace)
            greedy_w += w
            rng = random.Random(seed ^ 0xE17)
            tot = 0
            for _ in range(3):
                w, _, _ = play(coins, purse, "random", rng=rng)
                tot += w
            rand_acc += tot / 3.0
            w, _, _ = play(coins, purse, "never")
            nevers += w
        per_level[L] = {
            "n": n,
            "slack": slack,
            "solvable": solvable,
            "solver": solver_w / len(seeds),
            "greedy": greedy_w / len(seeds),
            "random": rand_acc / len(seeds),
            "gap_pts": round((solver_w - greedy_w) / len(seeds) * 100, 1),
            "mean_opt": round(statistics.mean(spends), 2),
            "mono_solver": mono_ok,
            "never_wins": nevers,
        }
    return per_level


# --------------------------------------------------------------------------
# Browser leg (gate 7).
# --------------------------------------------------------------------------
def browser_leg(root, game_rel, port, only_vp=None):
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:  # noqa: BLE001
        return record("gate7-browser", False, "playwright import failed: %s" % exc)

    webdir = root / "website"
    srv = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--directory", str(webdir)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(
                    "http://127.0.0.1:%d/games/empty-hands.html" % port, timeout=1
                )
                break
            except Exception:  # noqa: BLE001
                if srv.poll() is not None:
                    return record("gate7-browser", False,
                                  "local server exited code %s (port %d busy?)" % (srv.returncode, port))
                time.sleep(0.2)
        else:
            return record("gate7-browser", False, "local server did not start")

        failures = []
        notes = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for vp, mobile in (
                ({"width": 1280, "height": 800}, False),
                ({"width": 375, "height": 667}, True),
            ):
                tag = "mobile" if mobile else "desktop"
                if only_vp and tag != only_vp:
                    continue
                ctx = browser.new_context(
                    viewport=vp, has_touch=mobile, is_mobile=mobile
                )
                page = ctx.new_page()
                console_errors = []
                page.on("console", lambda m: console_errors.append(m) if m.type == "error" else None)
                page_errors = []
                page.on("pageerror", lambda e: page_errors.append(str(e)))
                post_load_requests = []
                monitor = {"on": False}
                page.on(
                    "request",
                    lambda r: post_load_requests.append(r.url) if monitor["on"] else None,
                )
                try:
                    page.goto(
                        "http://127.0.0.1:%d/games/empty-hands.html" % port,
                        wait_until="load",
                        timeout=15000,
                    )
                    page.wait_for_timeout(800)
                    monitor["on"] = True

                    def surf(fn, *args):
                        return page.evaluate("window.__empty.%s(%s)" % (fn, ",".join(
                            json.dumps(a) for a in args)))

                    if page.evaluate("typeof window.__empty") == "undefined":
                        failures.append("%s: window.__empty missing" % tag)
                        ctx.close()
                        continue
                    if surf("state") != "TITLE":
                        failures.append("%s: first load state=%s, want TITLE" % (tag, surf("state")))
                    ow = page.evaluate("document.documentElement.scrollWidth")
                    if ow > vp["width"]:
                        failures.append("%s: TITLE overflow scrollWidth=%s > %s" % (tag, ow, vp["width"]))
                    notes.append("%s TITLE scrollWidth=%s vw=%s" % (tag, ow, vp["width"]))

                    # TITLE -> RUN with a real click on the start button.
                    start_btn = find_button(page, r"start|begin|play", 0)
                    if start_btn is None:
                        failures.append("%s: no start button found" % tag)
                        ctx.close()
                        continue
                    click_handle(page, start_btn, mobile)
                    wait_state(page, "RUN", 5000)
                    if surf("state") != "RUN":
                        failures.append("%s: TITLE->RUN failed, state=%s" % (tag, surf("state")))
                        ctx.close()
                        continue

                    # Full board clear via real end-coin inputs, solver order,
                    # key-press-first with a loud click fallback.
                    gifts = 0
                    stuck = 0
                    attempt = 0
                    while surf("state") == "RUN":
                        row = surf("row")
                        n0 = len(row)
                        purse = surf("purse")
                        take = solver_take_live(row)
                        cost = row[0] if take == 0 else row[-1]  # take is an end, not an index
                        attempt += 1
                        step = "%s L%s gift %s" % (tag, surf("level"), attempt)
                        ok = gift_by_key_first(page, surf, take, mobile, step)
                        if not ok:
                            failures.append("%s: coin click failed at rowLen=%s" % (tag, n0))
                            break
                        if not wait_for_change(page, surf, n0, purse, 2500):
                            # Click may have landed inside the gift animation
                            # lockout (inputs ignored, <=120ms). Retry.
                            stuck += 1
                            if stuck > 6:
                                failures.append("%s: board stopped advancing at rowLen=%s" % (tag, n0))
                                break
                            page.wait_for_timeout(400)
                            continue
                        stuck = 0
                        purse_after = surf("purse")
                        dbg("%s row=%s take=%d cost=%s purse %s->%s" % (
                            tag, row, take, cost, purse, purse_after))
                        if purse_after != purse - cost:
                            failures.append(
                                "%s: purse %s->%s, want -%s" % (tag, purse, purse_after, cost))
                            break
                        gifts += 1
                        if gifts > 40:
                            failures.append("%s: clear loop did not finish" % tag)
                            break
                    if surf("state") != "WIN":
                        failures.append("%s: full clear ended state=%s" % (tag, surf("state")))
                    else:
                        notes.append("%s clear gifts=%s score=%s" % (tag, gifts, surf("score")))
                        # Middle-coin no-op is checked on the next board; level advance first.
                        lvl = surf("level")
                        adv = find_button(page, r"next", 0)
                        if adv is None:
                            failures.append("%s: no WIN advance button" % tag)
                        else:
                            click_handle(page, adv, mobile)
                            wait_state(page, "RUN", 5000)
                            if surf("level") != lvl + 1:
                                failures.append("%s: advance level=%s want %s" % (tag, surf("level"), lvl + 1))
                            else:
                                notes.append("%s advance L%s->L%s" % (tag, lvl, lvl + 1))
                                # Middle tap no-op on the fresh board.
                                if surf("rowLen") >= 3:
                                    p0 = surf("purse")
                                    r0 = surf("rowLen")
                                    tap_middle(page, mobile)
                                    page.wait_for_timeout(400)
                                    if surf("purse") != p0 or surf("rowLen") != r0:
                                        failures.append("%s: middle tap changed state" % tag)
                                    else:
                                        notes.append("%s middle-tap no-op ok" % tag)

                    # Deliberate BUST by worst-end legal play.
                    bust = False
                    for _ in range(6):
                        if surf("state") == "BUST":
                            bust = True
                            break
                        if surf("state") == "WIN":
                            adv = find_button(page, r"next", 0)
                            if adv is None:
                                break
                            click_handle(page, adv, mobile)
                            wait_state(page, "RUN", 5000)
                        if surf("state") == "TITLE":
                            start_btn = find_button(page, r"start|begin|play", 0)
                            if start_btn is None:
                                break
                            click_handle(page, start_btn, mobile)
                            wait_state(page, "RUN", 5000)
                        if surf("state") != "RUN":
                            page.evaluate("window.__empty.reset()")
                            page.wait_for_timeout(300)
                            start_btn = find_button(page, r"start|begin|play", 0)
                            if start_btn is None:
                                break
                            click_handle(page, start_btn, mobile)
                            wait_state(page, "RUN", 5000)
                        steps = 0
                        while surf("state") == "RUN" and steps < 40:
                            row = surf("row")
                            n0 = len(row)
                            purse = surf("purse")
                            lv = row[0]
                            rv = row[-1]
                            afford = [i for i, c in ((0, lv), (1, rv)) if c <= purse]
                            if not afford:
                                # Neither end affordable: BUST evaluates now.
                                page.wait_for_timeout(800)
                                break
                            # Worst affordable end: burn the purse as fast as
                            # legally possible so the bust is deliberate.
                            take = max(afford, key=lambda i: lv if i == 0 else rv)
                            step = "%s L%s gift %s" % (tag, surf("level"), steps + 1)
                            if not click_end(page, take, mobile, n0, step):
                                break
                            wait_for_change(page, surf, n0, purse, 2500)
                            steps += 1
                        if surf("state") == "BUST":
                            bust = True
                            break
                        page.evaluate("window.__empty.reset()")
                        page.wait_for_timeout(300)
                    if not bust:
                        failures.append("%s: deliberate BUST never reached" % tag)
                    else:
                        notes.append("%s deliberate BUST ok" % tag)
                        best = surf("best")
                        score = surf("score")
                        if best < score or best <= 0:
                            failures.append("%s: best=%s score=%s" % (tag, best, score))
                        else:
                            # Reload is harness-induced traffic, not page traffic:
                            # pause monitoring across it and clear the buffer.
                            monitor["on"] = False
                            page.reload(wait_until="load", timeout=15000)
                            page.wait_for_timeout(800)
                            del post_load_requests[:]
                            monitor["on"] = True
                            if surf("best") != best:
                                failures.append(
                                    "%s: best persistence %s != %s" % (tag, surf("best"), best))
                            else:
                                notes.append("%s best=%s persists" % (tag, best))

                    ow = page.evaluate("document.documentElement.scrollWidth")
                    if ow > vp["width"]:
                        failures.append("%s: end overflow scrollWidth=%s" % (tag, ow))
                    if console_errors or page_errors:
                        failures.append(
                            "%s: console errors %s %s"
                            % (tag, [e.text for e in console_errors], page_errors))
                    else:
                        notes.append("%s console errors 0" % tag)
                    if post_load_requests:
                        failures.append("%s: post-load net %s" % (tag, post_load_requests[:5]))
                    else:
                        notes.append("%s post-load net 0" % tag)
                except Exception as exc:  # noqa: BLE001
                    failures.append("%s: exception %s" % (tag, exc))
                finally:
                    ctx.close()
            browser.close()
        detail = "; ".join(notes)
        if failures:
            return record("gate7-browser", False, " | ".join(failures) + " || " + detail)
        return record("gate7-browser", True, detail)
    finally:
        # Port-scoped cleanup only. Prefer fuser (matches the port, never a
        # cmdline) where present; otherwise pkill with a bracketed pattern so
        # the invoking shell cannot match itself. Never a broad kill.
        import shutil
        if shutil.which("fuser"):
            subprocess.run(["fuser", "-k", "%d/tcp" % port],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run(["pkill", "-f", "http[.]server %d" % port],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# --------------------------------------------------------------------------
# Browser leg gate 8: EMPTY HANDS play counter (Story 154, Session 69).
# Fresh profile, real clicks/keys, both viewports, in order: fresh boot 0,
# Start 1, reload keeps 1, WIN advance +0, BUST restart exactly +1,
# localStorage JSON number matching the probe, corrupt seeds boot to 0,
# blocked storage increments in memory silently. A pre-153 file (no #plays
# line, no plays() probe) FAILs here; that red is the mutation control,
# not a defect. Zero website bytes: this harness file is the only touch.
# --------------------------------------------------------------------------
COUNT_KEY = "flambeee-empty-hands-plays"
COUNT_CORRUPT_SEEDS = ["abc", "-1", "1.5", "null", "{bad json"]
BLOCKED_STORAGE_SCRIPT = (
    "(function () {"
    " function denied() { throw new Error('blocked-storage'); }"
    " try {"
    "  Object.defineProperty(window, 'localStorage', {"
    "   configurable: true, writable: true,"
    "   value: { getItem: denied, setItem: denied, removeItem: denied,"
    "            clear: denied, key: denied,"
    "            get length() { throw new Error('blocked-storage'); } }"
    "  });"
    " } catch (e) {}"
    "})();"
)


def gate8_surf(page):
    def surf(fn, *args):
        return page.evaluate("window.__empty.%s(%s)" % (fn, ",".join(
            json.dumps(a) for a in args)))
    return surf


def gate8_line(page):
    """HUD plays line text ('Plays on this browser: N'), or None."""
    try:
        el = page.query_selector("#plays")
    except Exception:  # noqa: BLE001
        return None
    if el is None:
        return None
    try:
        txt = el.evaluate(
            "e => e.parentElement ? e.parentElement.innerText : e.innerText")
    except Exception:  # noqa: BLE001
        return None
    if txt is None:
        return None
    return " ".join(str(txt).split())


def gate8_probe(page):
    """__empty.plays(), or None when the probe is absent/broken."""
    try:
        v = page.evaluate(
            "typeof window.__empty !== 'undefined'"
            " && typeof window.__empty.plays === 'function'"
            " ? window.__empty.plays() : 'MISSING'")
    except Exception:  # noqa: BLE001
        return None
    return None if v == "MISSING" else v


def gate8_click_start(page, mobile):
    btn = find_button(page, r"start|begin|play", 0)
    if btn is None:
        return False
    click_handle(page, btn, mobile)
    return wait_state(page, "RUN", 5000)


def gate8_gifts_until_end(page, surf, tag, mobile, failures, mode):
    """Drive RUN toward WIN (mode 'solver') or BUST (mode 'worst').

    Returns the state reached. Key-press-first with the same loud
    FALLBACK discipline as gate7.
    """
    steps = 0
    stuck = 0
    while surf("state") == "RUN" and steps < 40:
        row = surf("row")
        n0 = len(row)
        purse = surf("purse")
        if mode == "solver":
            take = solver_take_live(row)
        else:
            lv, rv = row[0], row[-1]
            afford = [i for i, c in ((0, lv), (1, rv)) if c <= purse]
            if not afford:
                # Neither end affordable: BUST evaluates now.
                page.wait_for_timeout(800)
                break
            take = max(afford, key=lambda i: lv if i == 0 else rv)
        step = "%s L%s gift %s" % (tag, surf("level"), steps + 1)
        if mode == "solver":
            ok = gift_by_key_first(page, surf, take, mobile, step)
        else:
            ok = click_end(page, take, mobile, n0, step)
        if not ok:
            failures.append("%s: counter %s stalled at rowLen=%s" % (tag, mode, n0))
            return surf("state")
        if not wait_for_change(page, surf, n0, purse, 2500):
            # Gift-animation input lockout (<=120ms). Retry.
            stuck += 1
            if stuck > 6:
                failures.append(
                    "%s: counter %s stopped advancing at rowLen=%s" % (tag, mode, n0))
                return surf("state")
            page.wait_for_timeout(400)
            continue
        stuck = 0
        steps += 1
    return surf("state")


def browser_leg_gate8(root, port, only_vp=None):
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:  # noqa: BLE001
        return record("gate8-plays-counter", False, "playwright import failed: %s" % exc)

    webdir = root / "website"
    srv = None
    started = False
    for _ in range(3):
        srv = subprocess.Popen(
            [sys.executable, "-m", "http.server", str(port), "--directory", str(webdir)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(50):
            try:
                urllib.request.urlopen(
                    "http://127.0.0.1:%d/games/empty-hands.html" % port, timeout=1
                )
                started = True
                break
            except Exception:  # noqa: BLE001
                if srv.poll() is not None:
                    break
                time.sleep(0.2)
        if started:
            break
        try:
            srv.wait(timeout=2)
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1)
    if not started:
        return record("gate8-plays-counter", False,
                      "local server did not start (port %d busy?)" % port)
    try:
        failures = []
        notes = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for vp, mobile in (
                ({"width": 1280, "height": 800}, False),
                ({"width": 375, "height": 667}, True),
            ):
                tag = "mobile" if mobile else "desktop"
                if only_vp and tag != only_vp:
                    continue
                url = "http://127.0.0.1:%d/games/empty-hands.html" % port
                try:
                    # --- fresh profile: boot 0, Start 1, reload keeps 1 ---
                    ctx = browser.new_context(
                        viewport=vp, has_touch=mobile, is_mobile=mobile
                    )
                    page = ctx.new_page()
                    cerr = []
                    perr = []
                    page.on("console",
                            lambda m: cerr.append(m) if m.type == "error" else None)
                    page.on("pageerror", lambda e: perr.append(str(e)))
                    surf = gate8_surf(page)
                    page.goto(url, wait_until="load", timeout=15000)
                    page.wait_for_timeout(800)
                    if page.evaluate("typeof window.__empty") == "undefined":
                        failures.append("%s: window.__empty missing" % tag)
                        ctx.close()
                        continue
                    if gate8_line(page) is None:
                        failures.append(
                            "%s: no #plays line on fresh boot (pre-153 file?)" % tag)
                        ctx.close()
                        continue
                    if gate8_line(page) != "Plays on this browser: 0":
                        failures.append(
                            "%s: fresh line %r, want 'Plays on this browser: 0'"
                            % (tag, gate8_line(page)))
                        ctx.close()
                        continue
                    if gate8_probe(page) is None:
                        failures.append("%s: __empty.plays() probe missing" % tag)
                        ctx.close()
                        continue
                    if gate8_probe(page) != 0:
                        failures.append(
                            "%s: fresh probe %r, want 0" % (tag, gate8_probe(page)))
                        ctx.close()
                        continue
                    notes.append("%s fresh 0 ok" % tag)
                    if not gate8_click_start(page, mobile) or surf("state") != "RUN":
                        failures.append("%s: Start click did not reach RUN" % tag)
                        ctx.close()
                        continue
                    if (gate8_line(page) != "Plays on this browser: 1"
                            or gate8_probe(page) != 1):
                        failures.append(
                            "%s: after Start line=%r probe=%r, want 1/1"
                            % (tag, gate8_line(page), gate8_probe(page)))
                        ctx.close()
                        continue
                    notes.append("%s start 1 ok" % tag)
                    page.reload(wait_until="load", timeout=15000)
                    page.wait_for_timeout(800)
                    if surf("state") != "TITLE":
                        failures.append(
                            "%s: post-reload state=%s, want TITLE" % (tag, surf("state")))
                    if (gate8_line(page) != "Plays on this browser: 1"
                            or gate8_probe(page) != 1):
                        failures.append(
                            "%s: after reload line=%r probe=%r, want 1/1"
                            % (tag, gate8_line(page), gate8_probe(page)))
                    else:
                        notes.append("%s reload keeps 1 ok" % tag)
                    if cerr or perr:
                        failures.append(
                            "%s: reload-flow console errors %s %s"
                            % (tag, [e.text for e in cerr], perr))
                    else:
                        notes.append("%s reload-flow console errors 0" % tag)
                    ctx.close()

                    # --- fresh profile: Start 1, WIN advance +0,
                    #     BUST restart exactly +1, storage matches probe ---
                    ctx = browser.new_context(
                        viewport=vp, has_touch=mobile, is_mobile=mobile
                    )
                    page = ctx.new_page()
                    cerr = []
                    perr = []
                    page.on("console",
                            lambda m: cerr.append(m) if m.type == "error" else None)
                    page.on("pageerror", lambda e: perr.append(str(e)))
                    surf = gate8_surf(page)
                    page.goto(url, wait_until="load", timeout=15000)
                    page.wait_for_timeout(800)
                    if (gate8_line(page) != "Plays on this browser: 0"
                            or gate8_probe(page) != 0):
                        failures.append("%s: win-flow fresh boot not 0/0" % tag)
                        ctx.close()
                        continue
                    if not gate8_click_start(page, mobile) or surf("state") != "RUN":
                        failures.append("%s: win-flow Start did not reach RUN" % tag)
                        ctx.close()
                        continue
                    if gate8_probe(page) != 1:
                        failures.append(
                            "%s: win-flow Start probe=%r, want 1" % (tag, gate8_probe(page)))
                        ctx.close()
                        continue
                    if gate8_gifts_until_end(
                            page, surf, tag, mobile, failures, "solver") != "WIN":
                        failures.append(
                            "%s: solver did not reach WIN (state=%s)"
                            % (tag, surf("state")))
                        ctx.close()
                        continue
                    before = gate8_probe(page)
                    adv = find_button(page, r"next", 0)
                    if adv is None:
                        failures.append("%s: no WIN advance button" % tag)
                        ctx.close()
                        continue
                    lvl = surf("level")
                    click_handle(page, adv, mobile)
                    wait_state(page, "RUN", 5000)
                    if surf("level") != lvl + 1:
                        failures.append(
                            "%s: advance level=%s want %s" % (tag, surf("level"), lvl + 1))
                        ctx.close()
                        continue
                    if gate8_probe(page) != before:
                        failures.append(
                            "%s: WIN advance moved probe %r->%r, want no change"
                            % (tag, before, gate8_probe(page)))
                        ctx.close()
                        continue
                    notes.append("%s win-advance no-op at %r ok" % (tag, before))
                    bust = surf("state") == "BUST"
                    for _ in range(6):
                        if bust:
                            break
                        st = surf("state")
                        if st == "WIN":
                            b = find_button(page, r"next", 0)
                            if b is None:
                                failures.append("%s: bust-flow no advance button" % tag)
                                break
                            prew = gate8_probe(page)
                            click_handle(page, b, mobile)
                            wait_state(page, "RUN", 5000)
                            if gate8_probe(page) != prew:
                                failures.append(
                                    "%s: bust-flow advance moved probe" % tag)
                                break
                        elif st == "RUN":
                            if gate8_gifts_until_end(
                                    page, surf, tag, mobile, failures, "worst") == "BUST":
                                bust = True
                                break
                        else:
                            failures.append(
                                "%s: bust-flow unexpected state %s" % (tag, st))
                            break
                    if not bust:
                        bust = surf("state") == "BUST"
                    if not bust:
                        failures.append("%s: deliberate BUST never reached" % tag)
                        ctx.close()
                        continue
                    notes.append("%s deliberate BUST ok" % tag)
                    preR = gate8_probe(page)
                    if preR != 1:
                        failures.append(
                            "%s: pre-restart probe=%r, want 1" % (tag, preR))
                        ctx.close()
                        continue
                    rst = find_button(page, r"new run", 0)
                    if rst is None:
                        failures.append("%s: no BUST restart button" % tag)
                        ctx.close()
                        continue
                    click_handle(page, rst, mobile)
                    wait_state(page, "RUN", 5000)
                    if surf("state") != "RUN":
                        failures.append("%s: restart did not reach RUN" % tag)
                        ctx.close()
                        continue
                    postR = gate8_probe(page)
                    if surf("level") != 1:
                        failures.append(
                            "%s: restart level=%s, want 1" % (tag, surf("level")))
                    if postR != 2:
                        failures.append(
                            "%s: restart moved probe %r->%r, want exactly +1 (2)"
                            % (tag, preR, postR))
                        ctx.close()
                        continue
                    notes.append("%s bust-restart +1 to 2 ok" % tag)
                    try:
                        raw = page.evaluate(
                            "localStorage.getItem(%s)" % json.dumps(COUNT_KEY))
                    except Exception as exc:  # noqa: BLE001
                        failures.append("%s: storage read threw: %s" % (tag, exc))
                        ctx.close()
                        continue
                    try:
                        sval = json.loads(raw) if raw is not None else None
                    except Exception:  # noqa: BLE001
                        sval = "BADJSON:%r" % (raw,)
                    if isinstance(sval, float) and sval.is_integer():
                        sval = int(sval)
                    if isinstance(sval, bool) or not isinstance(sval, int):
                        failures.append(
                            "%s: storage %r not a JSON number" % (tag, raw))
                        ctx.close()
                        continue
                    if sval != postR:
                        failures.append(
                            "%s: storage %r != probe %r" % (tag, sval, postR))
                    else:
                        notes.append("%s storage %r matches probe ok" % (tag, sval))
                    if cerr or perr:
                        failures.append(
                            "%s: win-flow console errors %s %s"
                            % (tag, [e.text for e in cerr], perr))
                    else:
                        notes.append("%s win-flow console errors 0" % tag)
                    ctx.close()

                    # --- corrupt seeds boot to 0 ---
                    ctx = browser.new_context(
                        viewport=vp, has_touch=mobile, is_mobile=mobile
                    )
                    page = ctx.new_page()
                    cerr = []
                    perr = []
                    page.on("console",
                            lambda m: cerr.append(m) if m.type == "error" else None)
                    page.on("pageerror", lambda e: perr.append(str(e)))
                    page.goto(url, wait_until="load", timeout=15000)
                    page.wait_for_timeout(800)
                    for seed in COUNT_CORRUPT_SEEDS:
                        page.evaluate(
                            "localStorage.setItem(%s, %s)"
                            % (json.dumps(COUNT_KEY), json.dumps(seed)))
                        page.reload(wait_until="load", timeout=15000)
                        page.wait_for_timeout(800)
                        ln = gate8_line(page)
                        pv = gate8_probe(page)
                        if ln != "Plays on this browser: 0" or pv != 0:
                            failures.append(
                                "%s: corrupt seed %r booted line=%r probe=%r, want 0/0"
                                % (tag, seed, ln, pv))
                        else:
                            notes.append("%s corrupt %r -> 0 ok" % (tag, seed))
                    if cerr or perr:
                        failures.append(
                            "%s: corrupt-flow console errors %s %s"
                            % (tag, [e.text for e in cerr], perr))
                    else:
                        notes.append("%s corrupt-flow console errors 0" % tag)
                    ctx.close()

                    # --- blocked storage: in-memory increment, silent ---
                    ctx = browser.new_context(
                        viewport=vp, has_touch=mobile, is_mobile=mobile
                    )
                    ctx.add_init_script(BLOCKED_STORAGE_SCRIPT)
                    page = ctx.new_page()
                    cerr = []
                    perr = []
                    page.on("console",
                            lambda m: cerr.append(m) if m.type == "error" else None)
                    page.on("pageerror", lambda e: perr.append(str(e)))
                    surf = gate8_surf(page)
                    try:
                        page.goto(url, wait_until="load", timeout=15000)
                        page.wait_for_timeout(800)
                    except Exception as exc:  # noqa: BLE001
                        failures.append(
                            "%s: blocked-storage load threw: %s" % (tag, exc))
                        ctx.close()
                        continue
                    try:
                        usable = page.evaluate(
                            "(function(){ try { localStorage.getItem('x');"
                            " return 'USABLE'; } catch (e) { return 'BLOCKED'; } })()")
                    except Exception:  # noqa: BLE001
                        usable = "BLOCKED"
                    if usable != "BLOCKED":
                        failures.append(
                            "%s: storage not blocked, degraded mode unproven" % tag)
                        ctx.close()
                        continue
                    if (gate8_line(page) != "Plays on this browser: 0"
                            or gate8_probe(page) != 0):
                        failures.append(
                            "%s: blocked-storage fresh boot not 0/0" % tag)
                        ctx.close()
                        continue
                    try:
                        started = gate8_click_start(page, mobile)
                    except Exception as exc:  # noqa: BLE001
                        failures.append(
                            "%s: blocked-storage Start threw: %s" % (tag, exc))
                        ctx.close()
                        continue
                    if not started or surf("state") != "RUN":
                        failures.append(
                            "%s: blocked-storage Start did not reach RUN" % tag)
                        ctx.close()
                        continue
                    if (gate8_line(page) != "Plays on this browser: 1"
                            or gate8_probe(page) != 1):
                        failures.append(
                            "%s: blocked-storage in-memory line=%r probe=%r, want 1/1"
                            % (tag, gate8_line(page), gate8_probe(page)))
                    else:
                        notes.append("%s blocked-storage in-memory 1 ok" % tag)
                    if cerr or perr:
                        failures.append(
                            "%s: blocked-storage console errors %s %s"
                            % (tag, [e.text for e in cerr], perr))
                    else:
                        notes.append("%s blocked-storage silent ok" % tag)
                    ctx.close()
                except Exception as exc:  # noqa: BLE001
                    failures.append("%s: exception %s" % (tag, exc))
            browser.close()
        detail = "; ".join(notes)
        if failures:
            return record("gate8-plays-counter", False, " | ".join(failures) + " || " + detail)
        return record("gate8-plays-counter", True, detail)
    finally:
        # Port-scoped cleanup only. Prefer fuser (matches the port, never a
        # cmdline) where present; otherwise pkill with a bracketed pattern so
        # the invoking shell cannot match itself. Never a broad kill.
        import shutil
        if shutil.which("fuser"):
            subprocess.run(["fuser", "-k", "%d/tcp" % port],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.run(["pkill", "-f", "http[.]server %d" % port],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wait_state(page, want, timeout_ms):
    end = time.time() + timeout_ms / 1000.0
    while time.time() < end:
        try:
            if page.evaluate("window.__empty.state()") == want:
                return True
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(100)
    return False


def wait_for_change(page, surf, n0, purse0, timeout_ms):
    end = time.time() + timeout_ms / 1000.0
    while time.time() < end:
        try:
            if surf("rowLen") != n0 or surf("purse") != purse0:
                return True
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(80)
    return False


COIN_SELECTORS = [
    "[data-coin]",
    "[data-idx]",
    "[data-index]",
    ".coin",
    "#row button",
    "#row > *",
    "#coins button",
    "#coins > *",
]

DEBUG = False


def dbg(msg):
    if DEBUG:
        print("DBG %s" % msg, flush=True)


def coin_handles(page, n0):
    for sel in COIN_SELECTORS:
        try:
            els = page.query_selector_all(sel)
        except Exception:  # noqa: BLE001
            continue
        vis = [e for e in els if e.is_visible()]
        if len(vis) == n0 and n0 > 0:
            return vis
    return []


def click_end(page, take, mobile, n0, step):
    els = coin_handles(page, n0)
    if not els:
        # Fallback: contracted keyboard input (still a real input path).
        print("FALLBACK click->key at %s" % step, flush=True)
        page.keyboard.press("ArrowLeft" if take == 0 else "ArrowRight")
        return True
    # Session 87: DOM order is coin identity (contract: DOM order is reading
    # order; visual row breaks do not remap ends). Never x-sort: wrapped
    # rows put a middle coin at max x, which the old sort mistook for an end.
    els = [e for e in els if e.is_visible()]
    if len(els) != n0:
        print("FALLBACK click->key at %s" % step, flush=True)
        page.keyboard.press("ArrowLeft" if take == 0 else "ArrowRight")
        return True
    el = els[0] if take == 0 else els[-1]
    dbg("click take=%d n=%s" % (take, n0))
    click_handle(page, el, mobile)
    return True


def gift_by_key_first(page, surf, take, mobile, step):
    """Key-press-first gameplay step; degrades loudly to a click.

    <step> is "<desktop|mobile> L<level> gift <n>" with n the 1-indexed
    gift attempt on the current board. Prints exactly one
    FALLBACK key->click line per degraded step, never debug-gated.
    """
    n0 = surf("rowLen")
    purse0 = surf("purse")
    # Let any gift-animation input lockout (<=120ms) clear so a healthy
    # key press is never swallowed and misreported as a degradation.
    page.wait_for_timeout(150)
    page.keyboard.press("ArrowLeft" if take == 0 else "ArrowRight")
    if wait_for_change(page, surf, n0, purse0, 1500):
        return True
    print("FALLBACK key->click at %s" % step, flush=True)
    return click_end(page, take, mobile, n0, step)


def tap_middle(page, mobile):
    try:
        n0 = page.evaluate("window.__empty.rowLen()")
    except Exception:  # noqa: BLE001
        return
    els = coin_handles(page, n0)
    if not els or len(els) < 3:
        return
    # Session 87: DOM order is coin identity; the x-middle of a wrapped
    # block can be a true end, so never x-sort here.
    vis = [e for e in els if e.is_visible()]
    if len(vis) < 3:
        return
    click_handle(page, vis[len(vis) // 2], mobile)


def find_button(page, pattern, index=0):
    try:
        btns = page.query_selector_all("button")
    except Exception:  # noqa: BLE001
        return None
    vis = [b for b in btns if b.is_visible()]
    if not vis:
        return None
    for b in vis:
        try:
            txt = (b.inner_text() or "").strip()
        except Exception:  # noqa: BLE001
            continue
        if re.search(pattern, txt, re.IGNORECASE):
            return b
    return vis[index] if len(vis) > index else None


def click_handle(page, handle, mobile):
    box = handle.bounding_box()
    if not box:
        handle.click()
        return
    x = box["x"] + box["width"] / 2
    y = box["y"] + box["height"] / 2
    if mobile:
        try:
            page.touchscreen.tap(x, y)
        except Exception:  # noqa: BLE001
            page.mouse.click(x, y)
    else:
        page.mouse.click(x, y)


# --------------------------------------------------------------------------
# Session 87 legs (Story 214 coin target + Story 215 instrument close-out).
# Appended without touching gates 1-5/7/8 or any frozen threshold.
# New CHECK names: coin-rect-*, end-tap-*, arbitration-*, double-fire-*,
# accepts-throws-*, accepts-lengths-*, crosscheck-*, overflow-pairs,
# end-counts, gate6-substring-advisory, fixture-split, cache-version.
# gate6-no-waiting is the combined verdict (never-give AND structural).
# Flag discipline (Story 152, unchanged): PASS 0 / FAIL 1 / RED 2 / SKIP 3,
# one loud SKIPPED line per narrowing flag, FAIL dominates SKIP.
# --------------------------------------------------------------------------
HIT_FLOOR = 44.0
TOUCH_VPS = (({"width": 375, "height": 667}, "375"),
             ({"width": 320, "height": 568}, "320"))
CROSSCHECK_PAIRS = ((4000, 1), (4001, 1), (5000, 2), (6000, 3),
                    (7000, 4), (8000, 5), (9000, 6), (9001, 6))
INVALID_LEVEL_JS = ("0", "-1", "1.5", "NaN", "'2'", "undefined")
INVALID_LEVEL_WANT = ("0", "-1", "1.5", "NaN", "2", "undefined")
EDGE_LEVEL_JS = ("0.5", "null", "Infinity", "-5")
EDGE_LEVEL_WANT = ("0.5", "null", "Infinity", "-5")
WAITING_STEMS = ("pass", "hold", "skip", "undo", "wait", "defer",
                 "stall", "pause")
FIXTURE_REL = "dev/fixtures/wait-rename-evasion.html"
SW_CACHE_EXPECTED = 56
SW_PRECACHE_EXPECTED = 29
RED_BASE_SHA = "d0756cb"
G6A_BOX = {"never_give_ok": False, "never_give_detail": ""}
STRUCT_BOX = {"hits": None}


def deal_seed_for(R, level):
    return ((R + level * 7919) % 4294967296 + 4294967296) % 4294967296


def mirror_accepts(R, level):
    n = EXPECTED["N_PER_LEVEL"][level - 1]
    seed = deal_seed_for(R, level)
    row = deal(seed, n, EXPECTED["VMAX"])
    opt = optimal_spend(row)
    return row, opt, opt + EXPECTED["SLACK_PER_LEVEL"][level - 1]


def check_cache_version(root):
    try:
        sw = (root / "website" / "sw.js").read_text()
    except Exception as exc:  # noqa: BLE001
        return record("cache-version", False, "sw.js unreadable: %s" % exc)
    m = re.search(r"CACHE_VERSION\s*=\s*(\d+)", sw)
    ver = int(m.group(1)) if m else None
    pm = re.search(r"PRECACHE_URLS\s*=\s*\[(.*?)\]", sw, re.S)
    entries = re.findall(r"""['"]([^'"]+)['"]""", pm.group(1)) if pm else []
    ok = (ver == SW_CACHE_EXPECTED and len(entries) == SW_PRECACHE_EXPECTED)
    return record(
        "cache-version", ok,
        "CACHE_VERSION=%s want 56, precache=%d want 29" % (ver, len(entries)))


def _tokens(s):
    return re.findall(r"[a-z0-9]+", (s or "").lower())


def parse_bound_surface(text):
    """Parse-side bound surface: listener event names, handler names,
    data-action values, inline on*/key attribute names."""
    toks = []
    for ev in re.findall(r"addEventListener\s*\(\s*['\"]([^'\"]+)['\"]", text):
        toks.extend(_tokens(ev))
    for nm in re.findall(
            r"addEventListener\s*\([^,]+,\s*function\s+([A-Za-z_$][\w$]*)", text):
        toks.extend(_tokens(nm))
    for nm in re.findall(
            r"addEventListener\s*\([^,]+,\s*([A-Za-z_$][\w$]*)\s*\)", text):
        if nm != "function":
            toks.extend(_tokens(nm))
    for dv in re.findall(r"data-action\s*=\s*[\"']([^\"']+)[\"']", text):
        toks.extend(_tokens(dv))
    for at in re.findall(r"\bon(click|key\w*)\s*=", text, re.IGNORECASE):
        toks.extend(_tokens(at))
    return toks


def runtime_bound_surface(page):
    snap = page.evaluate(
        "(function(){"
        " var btns = Array.from(document.querySelectorAll('button')).map(function(b){"
        "  return [b.innerText||'', b.id||'',"
        "   (typeof b.className==='string'?b.className:''),"
        "   b.getAttribute('aria-label')||'',"
        "   b.getAttribute('data-action')||''].join(' ');});"
        " var keys = (typeof window.__empty==='undefined')"
        "  ? [] : Object.keys(window.__empty);"
        " return {buttons: btns, emptyKeys: keys};})()")
    toks = []
    for b in snap.get("buttons", []):
        toks.extend(_tokens(b))
    for k in snap.get("emptyKeys", []):
        toks.extend(_tokens(k))
    return toks


def structural_hits(text, runtime_toks):
    cands = set(parse_bound_surface(text)) | set(runtime_toks or [])
    return sorted(t for t in cands if t in WAITING_STEMS)


def check_fixture_split(root):
    p = root / FIXTURE_REL
    if not p.exists():
        return record("fixture-split", False, "fixture absent: %s" % FIXTURE_REL)
    try:
        fx = p.read_text()
    except Exception as exc:  # noqa: BLE001
        return record("fixture-split", False, "fixture unreadable: %s" % exc)
    old = static_wait_scan(fx)
    new = structural_hits(fx, [])
    ok = (not old) and len(new) >= 1
    return record(
        "fixture-split", ok,
        "old substring %d hits (want 0, evasion proven); "
        "new structural %d hits %s (want >=1)" % (len(old), len(new), new))


def serve_proc(webdir, port):
    srv = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port),
         "--directory", str(webdir)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            urllib.request.urlopen(
                "http://127.0.0.1:%d/games/empty-hands.html" % port, timeout=1)
            return srv
        except Exception:  # noqa: BLE001
            if srv.poll() is not None:
                return None
            time.sleep(0.2)
    try:
        srv.terminate()
    except Exception:  # noqa: BLE001
        pass
    return None


def kill_port(port):
    import shutil
    if shutil.which("fuser"):
        subprocess.run(["fuser", "-k", "%d/tcp" % port],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.run(["pkill", "-f", "http[.]server %d" % port],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def tap_handle(page, handle, tag, what):
    try:
        box = handle.bounding_box()
    except Exception:  # noqa: BLE001
        box = None
    if not box:
        handle.click()
        print("FALLBACK tap->click (no box) at %s %s" % (tag, what), flush=True)
        return
    x = box["x"] + box["width"] / 2
    y = box["y"] + box["height"] / 2
    try:
        page.touchscreen.tap(x, y)
    except Exception:  # noqa: BLE001
        print("FALLBACK tap->mouse at %s %s" % (tag, what), flush=True)
        page.mouse.click(x, y)


def coin_els(page, n0):
    try:
        els = page.query_selector_all("#row .coin")
    except Exception:  # noqa: BLE001
        return []
    vis = [e for e in els if e.is_visible()]
    return vis if len(vis) == n0 and n0 > 0 else []


def shrunk(vals):
    """Post-gift survivor values: shrink by 1 per turn, floored at 1."""
    return [v - 1 if v > 1 else 1 for v in vals]


def settle(page, ms=400):
    """Let the <=120 ms gift input lockout clear before the next input."""
    page.wait_for_timeout(ms)


def solver_clear_board(page, surf, tag, failures):
    steps = 0
    while surf("state") == "RUN" and steps < 40:
        row = surf("row")
        n0 = len(row)
        purse = surf("purse")
        take = solver_take_live(row)
        if not gift_by_key_first(
                page, surf, take, True,
                "%s L%s gift %s" % (tag, surf("level"), steps + 1)):
            failures.append("%s: solver gift failed at rowLen=%s" % (tag, n0))
            return False
        if not wait_for_change(page, surf, n0, purse, 2500):
            page.wait_for_timeout(400)
            continue
        steps += 1
    if surf("state") != "WIN":
        failures.append("%s: solver clear ended state=%s" % (tag, surf("state")))
        return False
    return True


def climb_to_level(page, surf, tag, failures, want_level):
    guard = 0
    while not (surf("state") == "RUN" and surf("level") == want_level):
        guard += 1
        if guard > 10:
            failures.append("%s: climb to L%s stalled" % (tag, want_level))
            return False
        if surf("state") == "WIN":
            adv = find_button(page, r"next", 0)
            if adv is None:
                failures.append("%s: no WIN advance button" % tag)
                return False
            tap_handle(page, adv, tag, "advance")
            if not wait_state(page, "RUN", 5000):
                failures.append("%s: advance did not reach RUN" % tag)
                return False
        elif surf("state") == "RUN":
            if not solver_clear_board(page, surf, tag, failures):
                return False
        else:
            failures.append("%s: climb hit state %s" % (tag, surf("state")))
            return False
    return True


def accepts_probe(page, R, level_js):
    return page.evaluate(
        "try { var d = window.__empty.accepts(%s, %s);"
        " 'DEAL:' + JSON.stringify(d); }"
        " catch (e) { 'THROW:' + e.name + ':' + e.message; }" % (R, level_js))


def touch_viewport(browser, port, vp, tag, game_text, prefix, overflow, eclog,
                   bustlog):
    failures = []
    notes = []
    struct = None
    url = "http://127.0.0.1:%d/games/empty-hands.html" % port
    ctx = browser.new_context(viewport=dict(vp), has_touch=True, is_mobile=True)
    page = ctx.new_page()
    try:
        page.goto(url, wait_until="load", timeout=15000)
        page.wait_for_timeout(800)

        def surf(fn, *args):
            return page.evaluate("window.__empty.%s(%s)" % (
                fn, ",".join(json.dumps(a) for a in args)))

        mt = page.evaluate("navigator.maxTouchPoints")
        ht = page.evaluate("'ontouchstart' in window")
        print("TOUCH-CONTEXT %s: maxTouchPoints=%s has_touch=%s" % (tag, mt, ht),
              flush=True)
        if page.evaluate("typeof window.__empty") == "undefined":
            failures.append("%s: window.__empty missing" % tag)
            return False, None
        if not (ht and (mt or 0) > 0):
            failures.append("%s: touch context missing maxTouchPoints=%s" % (tag, mt))

        diff = page.evaluate(
            "document.documentElement.scrollWidth - window.innerWidth")
        overflow[("TITLE", tag)] = diff
        eclog.append(("TITLE", tag,
                      page.evaluate("document.querySelectorAll('#row .coin.end').length"),
                      0))

        start_btn = find_button(page, r"start|begin|play", 0)
        if start_btn is None:
            failures.append("%s: no start button" % tag)
            return False, None
        tap_handle(page, start_btn, tag, "start")
        if not wait_state(page, "RUN", 5000) or surf("state") != "RUN":
            failures.append("%s: TITLE->RUN failed" % tag)
            return False, None

        # --- end-tap leg on the fresh L1 board (n=8) ---
        row = surf("row")
        purse = surf("purse")
        n0 = len(row)
        ok_end = False
        if n0 != EXPECTED["N_PER_LEVEL"][0]:
            failures.append("%s: fresh L1 rowLen=%s want 8" % (tag, n0))
        elif not (row[0] <= purse and row[-1] <= purse):
            failures.append("%s: fresh L1 ends not affordable row=%s purse=%s"
                            % (tag, row, purse))
        else:
            taps_ok = 0
            # left end
            els = coin_els(page, n0)
            if len(els) != n0:
                failures.append("%s: end-tap coin handles %s != %s" % (tag, len(els), n0))
            else:
                tap_handle(page, els[0], tag, "left-end")
                if wait_for_change(page, surf, n0, purse, 2500):
                    r1 = surf("row")
                    p1 = surf("purse")
                    if (len(r1) == n0 - 1 and p1 == purse - row[0]
                            and r1 == shrunk(row[1:])):
                        taps_ok += 1
                        notes.append("%s left end gifted exactly" % tag)
                    else:
                        failures.append(
                            "%s: left tap wrong removal row=%s->%s purse=%s->%s"
                            % (tag, row, r1, purse, p1))
                    settle(page)
                else:
                    failures.append("%s: left tap changed nothing" % tag)
                # right end on the resulting board
                row = surf("row")
                purse = surf("purse")
                n1 = len(row)
                if row and row[-1] <= purse:
                    els = coin_els(page, n1)
                    if len(els) != n1:
                        failures.append("%s: end-tap handles %s != %s"
                                        % (tag, len(els), n1))
                    else:
                        tap_handle(page, els[-1], tag, "right-end")
                        if wait_for_change(page, surf, n1, purse, 2500):
                            r2 = surf("row")
                            p2 = surf("purse")
                            if (len(r2) == n1 - 1 and p2 == purse - row[-1]
                                    and r2 == shrunk(row[:-1])):
                                taps_ok += 1
                                notes.append("%s right end gifted exactly" % tag)
                            else:
                                failures.append(
                                    "%s: right tap wrong removal row=%s->%s purse=%s->%s"
                                    % (tag, row, r2, purse, p2))
                            settle(page)
                        else:
                            failures.append("%s: right tap changed nothing" % tag)
                else:
                    failures.append("%s: right end unaffordable row=%s purse=%s"
                                    % (tag, row, purse))
            ok_end = (taps_ok == 2)
        record(prefix + "end-tap-" + tag, ok_end,
               "2/2 end taps exact (left then right on fresh L1)" if ok_end
               else " | ".join(failures))
        if not ok_end:
            return False, None

        # --- fresh board for the climb: the end-tap leg spends
        # left-then-right (not solver order), which can overspend a purse.
        # Solver play from a pristine deal is guaranteed finishable, so
        # reload and start a new run before climbing to L5. ---
        page.reload(wait_until="load", timeout=15000)
        page.wait_for_timeout(800)
        if page.evaluate("typeof window.__empty") == "undefined":
            failures.append("%s: __empty missing after reload" % tag)
            detail = "reload failed: " + " | ".join(failures)
            record(prefix + "coin-rect-" + tag, False, detail)
            record(prefix + "arbitration-" + tag, False, detail)
            record(prefix + "double-fire-" + tag, False, detail)
            record(prefix + "accepts-throws-" + tag, False, detail)
            record(prefix + "accepts-lengths-" + tag, False, detail)
            record(prefix + "crosscheck-" + tag, False, detail)
            return False, None
        start_btn = find_button(page, r"start|begin|play", 0)
        if start_btn is None:
            failures.append("%s: no start button after reload" % tag)
            return False, None
        tap_handle(page, start_btn, tag, "restart")
        if not wait_state(page, "RUN", 5000) or surf("state") != "RUN":
            failures.append("%s: restart TITLE->RUN failed" % tag)
            return False, None

        # --- climb to a fresh L5 12-coin board ---
        if not climb_to_level(page, surf, tag, failures, 5):
            detail = "climb failed: " + " | ".join(failures)
            record(prefix + "coin-rect-" + tag, False, detail)
            record(prefix + "arbitration-" + tag, False, detail)
            record(prefix + "double-fire-" + tag, False, detail)
            record(prefix + "accepts-throws-" + tag, False, detail)
            record(prefix + "accepts-lengths-" + tag, False, detail)
            record(prefix + "crosscheck-" + tag, False, detail)
            return False, None
        row = surf("row")
        if len(row) != 12:
            failures.append("%s: fresh L5 rowLen=%s want 12" % (tag, len(row)))
            record(prefix + "coin-rect-" + tag, False, " | ".join(failures))
            return False, None
        overflow[("RUN", tag)] = page.evaluate(
            "document.documentElement.scrollWidth - window.innerWidth")
        eclog.append(("RUN-L5", tag,
                      page.evaluate("document.querySelectorAll('#row .coin.end').length"),
                      2))

        # --- coin rect leg: 12 rects, short axis >= 44 ---
        rects = page.evaluate(
            "Array.from(document.querySelectorAll('#row .coin')).map(function(e){"
            " var r=e.getBoundingClientRect(); return [r.width, r.height];})")
        shorts = [min(w, h) for w, h in rects] if rects else []
        ok_rect = (len(rects) == 12
                   and all(s >= HIT_FLOOR for s in shorts))
        rmin = min(shorts) if shorts else -1
        rmax = max(shorts) if shorts else -1
        print("COIN-RECT %s: n=%d min_short=%.1f max_short=%.1f %s"
              % (tag, len(rects), rmin, rmax, rects), flush=True)
        record(prefix + "coin-rect-" + tag, ok_rect,
               "%d/12 rects short>=44 min=%.1f max=%.1f" % (len(rects), rmin, rmax)
               if ok_rect else
               "want 12/12 short>=44; got n=%d min=%.1f rects=%s" % (len(rects), rmin, rects))
        if not ok_rect:
            failures.append("%s: coin rect short axis %.1f < 44" % (tag, rmin))

        # --- 215a accepts leg: throws + lengths ---
        throw_bad = []
        for js, want in list(zip(INVALID_LEVEL_JS, INVALID_LEVEL_WANT)) + list(
                zip(EDGE_LEVEL_JS, EDGE_LEVEL_WANT)):
            try:
                res = accepts_probe(page, 4000, js)
            except Exception as exc:  # noqa: BLE001
                throw_bad.append("accepts(%s) evaluate threw: %s" % (js, exc))
                continue
            good = "THROW:RangeError:level out of range: " + want
            if res != good:
                throw_bad.append("accepts(%s) -> %r want %r" % (js, res, good))
        ok_throw = not throw_bad
        record(prefix + "accepts-throws-" + tag, ok_throw,
               "10/10 RangeError level out of range" if ok_throw
               else " | ".join(throw_bad))
        if throw_bad:
            failures.append("%s: %s" % (tag, throw_bad[0]))

        len_bad = []
        for L in range(1, 7):
            try:
                res = accepts_probe(page, 4000, str(L))
            except Exception as exc:  # noqa: BLE001
                len_bad.append("accepts(4000,%d) evaluate threw: %s" % (L, exc))
                continue
            if not res.startswith("DEAL:"):
                len_bad.append("accepts(4000,%d) -> %r want DEAL" % (L, res))
                continue
            dj = json.loads(res[5:])
            want_n = EXPECTED["N_PER_LEVEL"][L - 1]
            mrow, mopt, mpurse = mirror_accepts(4000, L)
            if (sorted(dj.keys()) != ["optimal", "purse", "row"]
                    or len(dj["row"]) != want_n or dj["row"] != mrow
                    or dj["optimal"] != mopt or dj["purse"] != mpurse):
                len_bad.append("accepts(4000,%d) mismatch %r" % (L, res[:120]))
        for L in (7, 99):
            try:
                res = accepts_probe(page, 4000, str(L))
            except Exception as exc:  # noqa: BLE001
                len_bad.append("accepts(4000,%d) evaluate threw: %s" % (L, exc))
                continue
            if not res.startswith("DEAL:"):
                len_bad.append("accepts(4000,%d) -> %r want clamped DEAL" % (L, res))
                continue
            dj = json.loads(res[5:])
            if len(dj["row"]) != 12:
                len_bad.append("accepts(4000,%d) len %s want 12" % (L, len(dj["row"])))
        ok_len = not len_bad
        record(prefix + "accepts-lengths-" + tag, ok_len,
               "6/6 lengths 8,9,10,11,12,12 + 7/99 clamp 12" if ok_len
               else " | ".join(len_bad))
        if len_bad:
            failures.append("%s: %s" % (tag, len_bad[0]))

        # --- 215c cross check: 8 pinned boards x 4 fields ---
        cc_bad = []
        cc_fields = 0
        for R, L in CROSSCHECK_PAIRS:
            try:
                res = accepts_probe(page, R, str(L))
            except Exception as exc:  # noqa: BLE001
                cc_bad.append("R=%d L=%d evaluate threw: %s" % (R, L, exc))
                continue
            if not res.startswith("DEAL:"):
                cc_bad.append("R=%d L=%d -> %r want DEAL" % (R, L, res))
                continue
            dj = json.loads(res[5:])
            mrow, mopt, mpurse = mirror_accepts(R, L)
            checks = ((",".join(str(v) for v in dj["row"])
                       == ",".join(str(v) for v in mrow)),
                      dj["optimal"] == mopt, dj["purse"] == mpurse,
                      len(dj["row"]) == EXPECTED["N_PER_LEVEL"][L - 1])
            cc_fields += sum(checks)
            if not all(checks):
                cc_bad.append(
                    "R=%d L=%d page(row=%s opt=%s purse=%s) mirror(row=%s opt=%s purse=%s)"
                    % (R, L, dj["row"], dj["optimal"], dj["purse"],
                       mrow, mopt, mpurse))
        ok_cc = not cc_bad
        record(prefix + "crosscheck-" + tag, ok_cc,
               "8/8 boards x 4 fields = 64/64 match" if ok_cc
               else "%d/64 fields match; %s" % (cc_fields, " | ".join(cc_bad)))
        if cc_bad:
            failures.append("%s: %s" % (tag, cc_bad[0]))

        # --- 215b structural scan on the live RUN surface ---
        rt = runtime_bound_surface(page)
        struct = structural_hits(game_text, rt)
        notes.append("%s structural hits=%s" % (tag, struct))

        # --- arbitration leg: middles no-op, ends gift exactly ---
        row = surf("row")
        purse = surf("purse")
        arb_n = 0
        arb_ok = True
        if len(row) != 12:
            failures.append("%s: arbitration board rowLen=%s want 12" % (tag, len(row)))
            arb_ok = False
        else:
            for idx in range(1, 11):
                r0 = surf("row")
                p0 = surf("purse")
                els = coin_els(page, len(r0))
                if len(els) != len(r0):
                    failures.append("%s: arb handles %s != %s" % (tag, len(els), len(r0)))
                    arb_ok = False
                    break
                tap_handle(page, els[idx], tag, "mid-%d" % idx)
                page.wait_for_timeout(500)
                if surf("row") != r0 or surf("purse") != p0:
                    failures.append(
                        "%s: middle tap idx=%d moved board (steal)" % (tag, idx))
                    arb_ok = False
                    break
                arb_n += 1
            # Ends go in solver order (not left-then-right): on a slack-0
            # board any suboptimal gift can overspend the purse and bust the
            # later finish. Left/right coverage lives in the end-tap leg on
            # the slack-3 L1 board. Hit-testing property is unchanged: each
            # end tap gifts exactly the tapped end, 0 steals.
            for _ in range(2):
                if not arb_ok:
                    break
                r0 = surf("row")
                p0 = surf("purse")
                n = len(r0)
                if n < 2:
                    failures.append("%s: arb board shrank to %s" % (tag, n))
                    arb_ok = False
                    break
                side = solver_take_live(r0)
                idx = 0 if side == 0 else n - 1
                if r0[idx] > p0:
                    failures.append("%s: arb solver end unaffordable row=%s purse=%s"
                                    % (tag, r0, p0))
                    arb_ok = False
                    break
                cost = r0[idx]
                els = coin_els(page, n)
                if len(els) != n:
                    failures.append("%s: arb end handles %s != %s" % (tag, len(els), n))
                    arb_ok = False
                    break
                tap_handle(page, els[idx], tag, "end-%d" % idx)
                if not wait_for_change(page, surf, n, p0, 2500):
                    failures.append("%s: arb end tap idx=%d changed nothing" % (tag, idx))
                    arb_ok = False
                    break
                r1 = surf("row")
                p1 = surf("purse")
                want = shrunk(r0[1:]) if idx == 0 else shrunk(r0[:-1])
                if r1 != want or p1 != p0 - cost:
                    failures.append(
                        "%s: arb end tap idx=%d stole: row=%s->%s purse=%s->%s"
                        % (tag, idx, r0, r1, p0, p1))
                    arb_ok = False
                    break
                settle(page)
                arb_n += 1
        record(prefix + "arbitration-" + tag, arb_ok and arb_n == 12,
               "%d/12 taps exact, 0 steals (ends in solver order)" % arb_n
               if arb_ok and arb_n == 12
               else "%d/12 taps; %s" % (arb_n, " | ".join(failures)))
        if not (arb_ok and arb_n == 12):
            failures.append("%s: arbitration %d/12" % (tag, arb_n))

        # --- double-fire leg: one gesture = exactly 1 gift ---
        # Solver-order end (same slack-0 finishability reason as above).
        ok_df = False
        if surf("state") == "RUN" and arb_ok:
            r0 = surf("row")
            p0 = surf("purse")
            n = len(r0)
            side = solver_take_live(r0)
            idx = 0 if side == 0 else n - 1
            if r0[idx] > p0:
                failures.append("%s: double-fire ends unaffordable" % tag)
            else:
                els = coin_els(page, n)
                box = els[idx].bounding_box() if len(els) == n else None
                if not box:
                    failures.append("%s: double-fire no box" % tag)
                else:
                    x = box["x"] + box["width"] / 2
                    y = box["y"] + box["height"] / 2
                    page.mouse.move(x, y)
                    page.mouse.down()
                    page.mouse.up()
                    page.wait_for_timeout(600)
                    r1 = surf("row")
                    p1 = surf("purse")
                    want = shrunk(r0[1:]) if idx == 0 else shrunk(r0[:-1])
                    ok_df = (r1 == want and p1 == p0 - r0[idx])
                    if ok_df:
                        notes.append("%s one gesture one gift" % tag)
                    else:
                        failures.append(
                            "%s: double-fire row=%s->%s purse=%s->%s"
                            % (tag, r0, r1, p0, p1))
        else:
            failures.append("%s: double-fire skipped (no RUN board)" % tag)
        record(prefix + "double-fire-" + tag, ok_df,
               "1 gesture = exactly 1 gift" if ok_df else " | ".join(failures))

        eclog.append(("RUN-postDF", tag,
                      page.evaluate("document.querySelectorAll('#row .coin.end').length"),
                      2))
        # --- clear down to 1 coin, assert .end == 1, gift it via key ---
        while surf("state") == "RUN" and surf("rowLen") > 1:
            row = surf("row")
            n0 = len(row)
            purse = surf("purse")
            take = solver_take_live(row)
            if not gift_by_key_first(
                    page, surf, take, True,
                    "%s L%s gift %s" % (tag, surf("level"), n0)):
                failures.append("%s: clear-to-1 stalled at %s" % (tag, n0))
                break
            if not wait_for_change(page, surf, n0, purse, 2500):
                page.wait_for_timeout(400)
        if surf("state") == "RUN" and surf("rowLen") == 1:
            eclog.append(("ONE", tag,
                          page.evaluate("document.querySelectorAll('#row .coin.end').length"),
                          1))
            n0 = 1
            purse = surf("purse")
            settle(page)
            page.keyboard.press("ArrowLeft")
            if wait_for_change(page, surf, n0, purse, 2500) and surf("state") == "WIN":
                notes.append("%s last coin via key -> WIN" % tag)
            else:
                failures.append("%s: last-coin key gift failed" % tag)
        else:
            failures.append("%s: never reached 1-coin board (state=%s rowLen=%s)"
                            % (tag, surf("state"), surf("rowLen")))
        if surf("state") == "WIN":
            overflow[("WIN", tag)] = page.evaluate(
                "document.documentElement.scrollWidth - window.innerWidth")
            eclog.append(("WIN", tag,
                          page.evaluate("document.querySelectorAll('#row .coin.end').length"),
                          0))
        else:
            failures.append("%s: no WIN reached" % tag)
    except Exception as exc:  # noqa: BLE001
        failures.append("%s: exception %s" % (tag, exc))
    finally:
        ctx.close()

    # --- deliberate BUST in a fresh context ---
    try:
        ctx2 = browser.new_context(viewport=dict(vp), has_touch=True, is_mobile=True)
        page2 = ctx2.new_page()
        try:
            page2.goto(url, wait_until="load", timeout=15000)
            page2.wait_for_timeout(800)

            def surf2(fn, *args):
                return page2.evaluate("window.__empty.%s(%s)" % (
                    fn, ",".join(json.dumps(a) for a in args)))

            b2 = find_button(page2, r"start|begin|play", 0)
            if b2 is None:
                failures.append("%s: bust-flow no start button" % tag)
                bustlog.append("%s: no start button" % tag)
            else:
                tap_handle(page2, b2, tag, "bust-start")
                wait_state(page2, "RUN", 5000)
                bust = False
                for _ in range(6):
                    if surf2("state") == "BUST":
                        bust = True
                        break
                    if surf2("state") == "WIN":
                        adv = find_button(page2, r"next", 0)
                        if adv is None:
                            failures.append("%s: bust-flow no advance" % tag)
                            break
                        tap_handle(page2, adv, tag, "bust-advance")
                        wait_state(page2, "RUN", 5000)
                        continue
                    if surf2("state") != "RUN":
                        failures.append("%s: bust-flow state=%s"
                                        % (tag, surf2("state")))
                        break
                    steps = 0
                    while surf2("state") == "RUN" and steps < 40:
                        row = surf2("row")
                        n0 = len(row)
                        purse = surf2("purse")
                        afford = [i for i, c in ((0, row[0]), (1, row[-1])) if c <= purse]
                        if not afford:
                            page2.wait_for_timeout(800)
                            break
                        take = max(afford, key=lambda i: row[0] if i == 0 else row[-1])
                        click_end(page2, take, True, n0, "%s bust %d" % (tag, steps))
                        if wait_for_change(page2, surf2, n0, purse, 2500):
                            settle(page2, 200)
                        steps += 1
                    if surf2("state") == "BUST":
                        bust = True
                        break
                if not bust:
                    failures.append("%s: bust-flow ended state=%s"
                                    % (tag, surf2("state")))
                    bustlog.append("%s: ended %s" % (tag, surf2("state")))
                else:
                    overflow[("BUST", tag)] = page2.evaluate(
                        "document.documentElement.scrollWidth - window.innerWidth")
                    eclog.append(("BUST", tag,
                                  page2.evaluate("document.querySelectorAll("
                                                 "'#row .coin.end').length"),
                                  0))
                    title = page2.evaluate(
                        "document.getElementById('endTitle').innerText")
                    if title in ("OUT OF COINS", "PURSE SHORT"):
                        notes.append("%s BUST title %r" % (tag, title))
                    else:
                        failures.append("%s: BUST title %r" % (tag, title))
        except Exception as exc:  # noqa: BLE001
            failures.append("%s: bust-flow exception %s" % (tag, exc))
        finally:
            ctx2.close()
    except Exception as exc:  # noqa: BLE001
        failures.append("%s: bust context exception %s" % (tag, exc))

    ok = not failures
    record(prefix + "touch-flow-" + tag, ok,
           "; ".join(notes) if ok else " | ".join(failures))
    return ok, struct


def touch_session(webdir, port, only_vp, game_text, prefix=""):
    """Run the Session 87 touch legs and record CHECK rows.

    Returns (all_ok, structural_hits_or_None). With only_vp == 'desktop'
    the touch legs are out of scope (narrowed run covers the SKIP line).
    """
    if only_vp == "desktop":
        return True, None
    if only_vp is not None and only_vp != "mobile":
        return record(prefix + "touch-session", False,
                      "unknown viewport %r" % (only_vp,)), None
    try:
        from playwright.sync_api import sync_playwright
    except Exception as exc:  # noqa: BLE001
        return record(prefix + "touch-session", False,
                      "playwright import failed: %s" % exc), None
    srv = serve_proc(webdir, port)
    if srv is None:
        return record(prefix + "touch-session", False,
                      "local server did not start (port %d busy?)" % port), None
    ok_all = True
    struct_all = []
    overflow = {}
    eclog = []
    bustlog = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            for vp, tag in TOUCH_VPS:
                ok, struct = touch_viewport(browser, port, vp, tag, game_text,
                                            prefix, overflow, eclog, bustlog)
                ok_all = ok and ok_all
                if struct is not None:
                    struct_all = sorted(set(struct_all) | set(struct))
            browser.close()
    finally:
        kill_port(port)
    bad_ov = sorted("%s %s diff=%s" % (st, tg, px)
                    for (st, tg), px in overflow.items() if px > 0)
    ok_ov = (len(overflow) == 8 and not bad_ov)
    bust_note = "; ".join(sorted(set(bustlog))) if bustlog else ""
    record(prefix + "overflow-pairs", ok_ov,
           "8/8 state-viewport pairs 0px overflow" if ok_ov
           else "want 8 pairs at <=0; got %d pairs; over: %s%s"
           % (len(overflow), bad_ov, "; bust: " + bust_note if bust_note else ""))
    ok_all = ok_ov and ok_all
    # RUN assertions per the BDD: exactly 2 .end nodes on a RUN board with
    # n >= 2, exactly 1 at n == 1, 0 at WIN. TITLE and BUST render the
    # locked end styling by existing design (base behavior, not a Session
    # 87 byte); their counts are recorded as observations, never asserted
    # against the RUN rule.
    ec_assert = {"RUN-L5": 2, "RUN-postDF": 2, "ONE": 1, "WIN": 0}
    bad_ec = ["%s %s got %s want %s" % (label, tg, got, want)
              for label, tg, got, want in eclog
              if label in ec_assert and got != ec_assert[label]]
    ok_ec = (len(eclog) == 12 and not bad_ec)
    observed = sorted(set("%s=%s" % (label, got)
                          for label, tg, got, want in eclog
                          if label not in ec_assert))
    record(prefix + "end-counts", ok_ec,
           "12/12 readings; RUN 2/2, one-coin 1, WIN 0; "
           "locked-state observations %s" % ", ".join(observed)
           if ok_ec
           else "want 12 readings; got %d; bad: %s" % (len(eclog), bad_ec))
    ok_all = ok_ec and ok_all
    STRUCT_BOX["hits"] = struct_all
    if struct_all:
        record(prefix + "structural-scan", False,
               "bound-surface waiting tokens %s (want none)" % struct_all)
    else:
        record(prefix + "structural-scan", True,
               "bound-surface clean: 0 waiting tokens on controls, "
               "click/keydown handlers and __empty keys")
    return ok_all, struct_all


def run_red_anchor(root, port, anchor):
    """Decision 018: break the guard on purpose, show the red.

    Serves the pre-change page (base `anchor`, default RED_BASE_SHA) and
    runs the NEW legs against it. The anchor is valid only when the new
    legs catch the old page for the right reasons: coin-rect fails on the
    pre-fix 26 px width, accepts-throws fails because accepts(0) returns
    a deal, and every other new leg still passes. Exit 2 names the red;
    a silent anchor (or an anchor that fails for the wrong reason) exits 1.
    Session 91: the only harness delta this wave is the cache pin (51 to
    52), so the anchor first proves the pin bites the shipped base: base
    sw.js serves 51, the harness wants 52. That mismatch exits 2 naming
    cache 51 (want the live pin) before any gameplay leg runs.
    """
    import re as _re
    try:
        _sw = subprocess.run(
            ["git", "-C", str(root), "show",
             anchor + ":website/sw.js"],
            capture_output=True, text=True, timeout=60)
        _sw_text = _sw.stdout if _sw.returncode == 0 else ""
    except Exception:
        _sw_text = ""
    _m = _re.search(r"CACHE_VERSION\s*=\s*(\d+)", _sw_text or "")
    _base_ver = int(_m.group(1)) if _m else None
    if _base_ver != SW_CACHE_EXPECTED:
        print("RED: CACHE_VERSION %s at base %s (want %d)"
              % (_base_ver, anchor, SW_CACHE_EXPECTED))
        print("RED: pre-change sw.js serves cache %s, harness wants %d"
              % (_base_ver, SW_CACHE_EXPECTED))
        print("RESULT: RED (exit 2)")
        return 2
    import tempfile
    base_text = None
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "show",
             anchor + ":website/games/empty-hands.html"],
            capture_output=True, text=True, timeout=60)
        if out.returncode == 0 and out.stdout:
            base_text = out.stdout
    except Exception as exc:  # noqa: BLE001
        print("FAIL: red anchor cannot read base page: %s" % exc)
        print("RESULT: FAIL (exit 1)")
        return 1
    if not base_text:
        print("FAIL: red anchor base page empty")
        print("RESULT: FAIL (exit 1)")
        return 1
    base_harness = ""
    try:
        bh = subprocess.run(
            ["git", "-C", str(root), "show",
             anchor + ":dev/empty-hands-proof.py"],
            capture_output=True, text=True, timeout=60)
        if bh.returncode == 0:
            base_harness = bh.stdout
    except Exception:  # noqa: BLE001
        pass
    new_leg_names = ("coin-rect", "arbitration", "double-fire",
                     "accepts-throws", "fixture-split", "crosscheck")
    already = [n for n in new_leg_names if n in base_harness]
    tmp = tempfile.mkdtemp(prefix="eh-red-")
    (Path(tmp) / "games").mkdir(parents=True, exist_ok=True)
    (Path(tmp) / "games" / "empty-hands.html").write_text(base_text)
    touch_session(Path(tmp), port, None, base_text, prefix="red-")
    wanted_rect = False
    wanted_throw = False
    info = []
    wrong = []
    must_pass = ("red-end-tap-375", "red-end-tap-320",
                 "red-arbitration-375", "red-arbitration-320",
                 "red-double-fire-375", "red-double-fire-320",
                 "red-accepts-lengths-375", "red-accepts-lengths-320",
                 "red-crosscheck-375", "red-crosscheck-320")
    for name, passed, detail in CHECKS:
        if not name.startswith("red-"):
            continue
        print("CHECK %s: %s (exit %d)%s" % (
            name, "PASS" if passed else "FAIL", 0 if passed else 1,
            " " + detail if detail else ""))
        if name in ("red-coin-rect-375", "red-coin-rect-320"):
            if not passed and "26" in detail:
                wanted_rect = True
            elif not passed:
                wrong.append(name + ": failed without naming 26px")
            else:
                wrong.append(name + ": unexpectedly green on 26px coins")
        elif name == "red-accepts-throws-375" or name == "red-accepts-throws-320":
            if not passed and "accepts(0" in detail:
                wanted_throw = True
            elif not passed:
                wrong.append(name + ": failed for the wrong reason")
            else:
                wrong.append(name + ": unexpectedly green without the guard")
        elif name in must_pass:
            if not passed:
                wrong.append(name + ": gameplay leg must pass on base: " + detail)
        elif name in ("red-overflow-pairs", "red-end-counts"):
            info.append("%s: %s" % (name, "PASS" if passed else "FAIL " + detail))
        elif name in ("red-touch-flow-375", "red-touch-flow-320"):
            info.append("%s: %s" % (name, "PASS" if passed else "FAIL " + detail))
    import shutil as _shutil
    _shutil.rmtree(tmp, ignore_errors=True)
    if already:
        wrong.append("base harness already carries new leg names: %s" % already)
    if wanted_rect and wanted_throw and not wrong:
        print("RED: pre-change %s fails the new legs for the right reasons" % anchor)
        print("RED: coin width 26 px short axis (want >= 44) on the pre-fix tree")
        print("RED: accepts guard missing pre-change: accepts(NaN), accepts('2'),"
              " accepts(undefined), accepts(Infinity) return deals;"
              " accepts(0) throws TypeError, not RangeError")
        print("RED: pre-change harness lacks the new coin-rect, arbitration,"
              " double-fire, accepts-throws, fixture-split and crosscheck legs"
              " (the legs above are the anchor)")
        for line in info:
            print("RED-INFO pre-change %s" % line)
        print("RESULT: RED (exit 2)")
        return 2
    print("FAIL: red anchor broken (rect=%s throw=%s wrong=%s)"
          % (wanted_rect, wanted_throw, wrong))
    print("RESULT: FAIL (exit 1)")
    return 1


# --------------------------------------------------------------------------
# Main gate.
# --------------------------------------------------------------------------
def main():
    import os
    global DEBUG
    DEBUG = os.environ.get("KAI_DEBUG") == "1"
    sim_only = False
    red_anchor = False
    red_sha = RED_BASE_SHA
    port = BROWSER_PORT
    only_vp = None
    # Narrowing flags in argv order; each prints one SKIPPED line (Story 152).
    skip_flags = []  # list of (flag_literal, what)
    args = sys.argv[1:]
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--sim-only":
            sim_only = True
            skip_flags.append((arg, "browser leg"))
        elif arg == "--red-anchor":
            red_anchor = True
            if i + 1 < len(args) and not args[i + 1].startswith("--"):
                red_sha = args[i + 1]
                i += 1
        elif arg.startswith("--red-anchor="):
            red_anchor = True
            red_sha = arg.split("=", 1)[1] or RED_BASE_SHA
        elif arg.startswith("--port="):
            raw = arg.split("=", 1)[1]
            try:
                port = int(raw)
            except ValueError:
                print("FAIL: bad --port value %r: not an integer (reason: %s)" % (raw, arg))
                print("RESULT: FAIL (exit 1)")
                return 1
            skip_flags.append((arg, "default-port serve"))
        elif arg.startswith("--viewport="):
            only_vp = arg.split("=", 1)[1]
            skip_flags.append((arg, "all viewports except %s" % only_vp))
        i += 1
    root = repo_root()
    if red_anchor:
        return run_red_anchor(root, port, red_sha)
    game = root / GAME_REL
    manifest_path = root / MANIFEST_NAME

    if not game.exists():
        print("RED: game file absent: %s" % game)
        print("The gate has no target. Refusing to stay green.")
        print("RESULT: FAIL (exit 2)")
        return 2

    try:
        text = game.read_text()
    except Exception as exc:  # noqa: BLE001
        print("RED: cannot read game file: %s" % exc)
        print("RESULT: FAIL (exit 2)")
        return 2

    if not manifest_path.exists():
        print("FAIL: seed manifest absent: %s" % manifest_path)
        print("RESULT: FAIL (exit 1)")
        return 1
    try:
        manifest = json.loads(manifest_path.read_text())
    except Exception as exc:  # noqa: BLE001
        print("FAIL: seed manifest unreadable: %s" % exc)
        print("RESULT: FAIL (exit 1)")
        return 1

    # AC-2: manifest schedule.
    ok_manifest = (
        manifest.get("seed_base") == SEED_BASE
        and manifest.get("runs_per_level") == RUNS_PER_LEVEL
        and set(manifest.get("levels", {}).keys()) == {"1", "2", "3", "4", "5", "6"}
        and all(
            manifest["levels"][str(L)] == [SEED_BASE + L * 1000 + s for s in range(RUNS_PER_LEVEL)]
            for L in range(1, 7)
        )
    )
    record("manifest-schedule", ok_manifest,
           "SEED_BASE 3000, L*1000+s, 200/level" if ok_manifest else "manifest mismatch")
    if not ok_manifest:
        print("FAIL: manifest does not replay M.9 schedule")
        print("RESULT: FAIL (exit 1)")
        return 1

    # FR-2 drift check.
    shipped, err = parse_shipped_config(text)
    if shipped is None:
        record("config-drift", False, err)
        print("FAIL: config-drift: %s" % err)
        print("RESULT: FAIL (exit 1)")
        return 1
    drifts = check_drift(shipped)
    record("config-drift", not drifts, "; ".join(drifts) if drifts else "CONFIG matches M.3")
    if drifts:
        for d in drifts:
            print("FAIL: drift: %s" % d)
        print("RESULT: FAIL (exit 1)")
        return 1

    per_level = run_sim(manifest)

    # Gate 1: solvable 200/200 every level.
    g1 = all(v["solvable"] == RUNS_PER_LEVEL for v in per_level.values())
    record("gate1-solvable", g1,
           ",".join("L%d %d/200" % (L, v["solvable"]) for L, v in per_level.items()))

    # Gates 2-4 on the hardest level L6.
    l6 = per_level[6]
    g2 = 0.15 <= l6["greedy"] <= 0.60
    record("gate2-greedy-band", g2, "L6 greedy %.2f in [0.15,0.60]" % l6["greedy"])
    g3 = l6["gap_pts"] >= 25
    record("gate3-skill-gap", g3, "L6 solver-greedy gap %.1f pts" % l6["gap_pts"])
    g4 = l6["random"] <= 0.10
    record("gate4-random-cap", g4, "L6 random %.3f <= 0.10" % l6["random"])

    # Gate 5: purse strictly decreases on every gift (solver traces).
    g5 = all(v["mono_solver"] == RUNS_PER_LEVEL for v in per_level.values())
    record("gate5-monotone", g5,
           ",".join("L%d %d/200" % (L, v["mono_solver"]) for L, v in per_level.items()))

    # Gate 6: never-give 0/200 (hard half). The structural half runs in the
    # touch session below; the legacy substring scan is advisory only
    # (Session 87 Story 215b) and never decides PASS/FAIL by itself.
    g6a = all(v["never_wins"] == 0 for v in per_level.values())
    G6A_BOX["never_give_ok"] = g6a
    G6A_BOX["never_give_detail"] = ",".join(
        "L%d %d/200 never" % (L, v["never_wins"]) for L, v in per_level.items())
    advisory_hits = static_wait_scan(text)
    if advisory_hits:
        for h in advisory_hits:
            print("ADVISORY gate6-substring: %s" % h)
    else:
        print("ADVISORY gate6-substring: clean (0 hits, informational only)")
    record("gate6-substring-advisory", True,
           "informational; %d legacy hits, never PASS/FAIL alone"
           % len(advisory_hits))
    check_fixture_split(root)
    check_cache_version(root)

    if not sim_only:
        if only_vp is not None and only_vp not in ("desktop", "mobile"):
            record("gate7-browser", False,
                   "unknown viewport %r in --viewport=%s (want desktop|mobile)"
                   % (only_vp, only_vp))
        else:
            browser_leg(root, game, port, only_vp)
            browser_leg_gate8(root, port, only_vp)
            # Dedicated port: the earlier legs kill their own server with
            # fuser on `port`; a freshly bound server on the same port can
            # lose that race. The Session 87 touch session uses port + 1.
            touch_session(root / "website", port + 1, only_vp, text, prefix="")

    # Gate 6 combined verdict: never-give AND structural-clean.
    if STRUCT_BOX["hits"] is None:
        record("gate6-no-waiting", G6A_BOX["never_give_ok"],
               "%s; structural skipped (narrowed run)"
               % G6A_BOX["never_give_detail"])
    else:
        g6 = G6A_BOX["never_give_ok"] and not STRUCT_BOX["hits"]
        record("gate6-no-waiting", g6,
               "%s; structural hits=%s"
               % (G6A_BOX["never_give_detail"], STRUCT_BOX["hits"]))

    # ---- report ----
    for flag, what in skip_flags:
        print("SKIPPED: %s (reason: %s)" % (what, flag))
    print("EMPTY HANDS gate (Story 144)  interpreter: team venv python")
    print("seed set: SEED_BASE 3000, L*1000+s, 200 runs/level")
    print("")
    print(" L | n | slack | solver | greedy | random | gap_pts | mean_opt | solv/monotone")
    for L, v in per_level.items():
        print(" L%d | %2d | %3d | %.2f | %.2f | %.3f | %6.1f | %8.2f | %d/200 %d/200" % (
            L, v["n"], v["slack"], v["solver"], v["greedy"], v["random"],
            v["gap_pts"], v["mean_opt"], v["solvable"], v["mono_solver"]))
    print("")
    code = 0
    for name, passed, detail in CHECKS:
        print("CHECK %s: %s (exit %d)%s" % (name, "PASS" if passed else "FAIL",
                                            0 if passed else 1,
                                            " " + detail if detail else ""))
        if not passed:
            code = 1
    if code == 0 and skip_flags:
        code = 3
    print("RESULT: %s (exit %d)" % (
        "PASS" if code == 0 else ("SKIP" if code == 3 else "FAIL"), code))
    return code


if __name__ == "__main__":
    sys.exit(main())
