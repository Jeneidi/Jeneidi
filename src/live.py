"""The live half of the profile: Connect 4 played through GitHub issues, plus daily stats.

Every open issue titled "c4: drop in column N" is one move. The engine answers, the board is
redrawn, the README is updated, and the issue is closed. Standard library only.
    python3 src/live.py          play waiting moves (add --stats to refresh the stats card)
    python3 src/live.py --test   check the engine
"""
import calendar
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from pixel import *

ROOT = Path(__file__).parent.parent
LIVE, README, STATE = ROOT / "live", ROOT / "README.md", ROOT / "live" / "state.json"
REPO = "Jeneidi/Jeneidi"
MOVE = re.compile(r"c4: drop in column ([1-7])")
DEMOS = ["https://toolproof.mjeneidi.com", "https://chunklab.mjeneidi.com", "https://driftwatch.mjeneidi.com", "https://trueodds.mjeneidi.com",
         "https://equipoise.mjeneidi.com", "https://balancing-authority.mjeneidi.com", "https://siliconloop.vercel.app",
         "https://jeneidi.github.io/promptarmor/", "https://jeneidi.github.io/modelroute/",
         "https://surfacesight.vercel.app", "https://recallradar-rosy.vercel.app", "https://regcite-desk.vercel.app", "https://hindsight-five-delta.vercel.app",
         "https://llm-course-syllabus-bot.vercel.app", "https://crash-narrative-auditor.mjeneidi.com"]

# ---- engine: bitboards (7 bits per column), alpha-beta, transposition table, iterative deepening ----
FULL = sum(0b111111 << c * 7 for c in range(7))
CENTER, WIN = (3, 2, 4, 1, 5, 0, 6), 10_000
LINES = [sum(1 << (c + dc * k) * 7 + r + dr * k for k in range(4)) for c in range(7) for r in range(6)
         for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)) if c + dc * 3 < 7 and 0 <= r + dr * 3 < 6]


def won(b):
    return any((m := b & b >> s) & m >> 2 * s for s in (1, 7, 6, 8))


def drop(taken, c):
    """The bit a disc lands on in column c, or 0 if the column is full."""
    return (taken + (1 << c * 7)) & (0b111111 << c * 7) & ~taken


def evaluate(me, foe):
    score = 0
    for line in LINES:
        a, b = (me & line).bit_count(), (foe & line).bit_count()
        if a and not b:
            score += a * a * a
        elif b and not a:
            score -= b * b * b
    return score


class Search:
    def __init__(self, seconds):
        self.stop, self.nodes, self.table = time.monotonic() + seconds, 0, {}

    def score(self, me, foe, depth, alpha, beta):
        """Value for `me`, who moves next. `foe` just moved."""
        self.nodes += 1
        if self.nodes % 512 == 0 and time.monotonic() > self.stop:
            raise TimeoutError
        if won(foe):
            return -WIN - depth
        if me | foe == FULL:
            return 0
        if depth == 0:
            return evaluate(me, foe)
        saved = self.table.get((me, foe))
        if saved and saved[0] == depth and (saved[2] == 0 or (saved[2] > 0 and saved[1] >= beta) or (saved[2] < 0 and saved[1] <= alpha)):
            return saved[1]
        best, a = -10 ** 9, alpha
        for c in CENTER:
            if bit := drop(me | foe, c):
                best = max(best, -self.score(foe, me | bit, depth - 1, -beta, -a))
                a = max(a, best)
                if a >= beta:
                    break
        self.table[me, foe] = depth, best, 1 if best >= beta else -1 if best <= alpha else 0
        return best


def think(me, foe, seconds=6.0, max_depth=42):
    search, done, legal = Search(seconds), None, [c for c in CENTER if drop(me | foe, c)]
    for depth in range(1, min(max_depth, 42 - (me | foe).bit_count()) + 1):
        try:
            scores = {c: -search.score(foe, me | drop(me | foe, c), depth - 1, -10 ** 9, 10 ** 9) for c in legal}
        except TimeoutError:
            break
        done = {"column": max(legal, key=scores.get), "depth": depth, "scores": [scores.get(c) for c in range(7)]}
        if max(scores.values()) >= WIN:
            break
    return done | {"nodes": search.nodes}


# ---- game state: a list of columns, visitor always moves first ----
def replay(moves):
    sides, where = [0, 0], []
    for i, c in enumerate(moves):
        bit = drop(sides[0] | sides[1], c)
        sides[i % 2] |= bit
        where.append((c, bit.bit_length() - 1 - c * 7))
    return sides, where


def outcome(moves):
    (you, ai), _ = replay(moves)
    return "humans" if won(you) else "engine" if won(ai) else "draws" if you | ai == FULL else None


def play(state, column, user, seconds=6.0):
    """One visitor move and the engine's answer. Returns the comment for the issue."""
    if outcome(state["moves"]):
        state["moves"] = []
    you, ai = replay(state["moves"])[0]
    if not drop(you | ai, column):
        return f"Column {column + 1} is full. Pick another one."
    state["moves"].append(column)
    state["last"] = user
    said = f"You dropped in column {column + 1}."
    if not outcome(state["moves"]):
        you, ai = replay(state["moves"])[0]
        state["think"] = t = think(ai, you, seconds)
        state["moves"].append(t["column"])
        said += f" The engine searched {t['nodes']:,} positions, {t['depth']} moves deep, and answered in column {t['column'] + 1}."
    if result := outcome(state["moves"]):
        state["score"][result] += 1
        said += {"humans": " **You beat it.**", "engine": " **Engine wins.**", "draws": " **Draw.**"}[result] + " The next move starts a new game."
    return said


# ---- drawing ----
BOARD, RIM = "#1d2a3f", "#3a4d6b"


def disc(cx, cy, fill, hollow):
    d = "".join(rect(cx - w, cy - 36 + i * 8, 2 * w, 8, fill) for i, w in enumerate((16, 24, 32, 32, 32, 32, 32, 24, 16)))
    return d + (rect(cx - 12, cy - 12, 24, 24, BOARD) if hollow else "")


def column_svg(c, moves):
    (you, ai), where = replay(moves)
    over, H = outcome(moves), 640
    winning = 0
    if over in ("humans", "engine"):
        side = you if over == "humans" else ai
        winning = sum(1 << i for i in range(49) if any(line >> i & 1 and side & line == line for line in LINES))
    edge = (rect(0, 74, 4, H - 74, RIM) if c == 0 else "") + (rect(96, 74, 4, H - 74, RIM) if c == 6 else "")
    body = rect(0, 0, 100, H, BG) + rect(0, 74, 100, H - 74, BOARD) + rect(0, 74, 100, 4, RIM) + rect(0, H - 4, 100, 4, RIM) + edge
    open_ = over or drop(you | ai, c)
    tone = YOU if open_ else LINE
    arrow = "".join(rect(50 - w, 40 + i * 6, 2 * w, 6, tone) for i, w in enumerate((18, 12, 6)))
    body += text(str(c + 1), 50, 6, 4, tone, "middle") + (f'<g class="a" style="animation-delay:{c * .12:.2f}s">{arrow}</g>' if open_ else arrow)
    for r in range(6):
        body += disc(50, 588 - r * 92, BG, False)
    css = "@keyframes a{50%{transform:translateY(8px)}}.a{animation:a 1.4s infinite steps(4)}"
    for i, (col, r) in enumerate(where):
        if col != c:
            continue
        cls, age = "", len(where) - 1 - i
        if age < 2:
            css += f"@keyframes f{i}{{from{{transform:translateY({-(6 - r) * 92}px)}}70%{{transform:none}}85%{{transform:translateY(-12px)}}}}.f{i}{{animation:f{i} .7s {.4 if i % 2 == 0 else 1.3}s ease-in backwards}}"
            cls = f"f{i}"
        if winning >> c * 7 + r & 1:
            css += "@keyframes w{50%{opacity:.25}}.w{animation:w .9s 2.2s infinite steps(1)}"
            cls += " w"
        # a falling disc and a blinking disc need separate groups, one animation each
        mark = disc(50, 588 - r * 92, (YOU, AI)[i % 2], i % 2)
        for one in cls.split():
            mark = f'<g class="{one}">{mark}</g>'
        body += mark
    return svg(100, H, body, css, f"Column {c + 1}")


def panel_svg(state):
    over, t, s = outcome(state["moves"]), state.get("think"), state["score"]
    head = {None: "YOUR MOVE", "humans": "HUMANS WIN", "engine": "ENGINE WINS", "draws": "DRAW"}[over]
    W, H = 700, 132
    o = [frame(0, 0, W, H), rect(18, 20, 18, 18, AI if over == "engine" else YOU, 'class="b"'), text(head, 48, 18, 3, INK),
         text(f"HUMANS {s['humans']}  ENGINE {s['engine']}", 18, 62, 2, DIM)]
    if state.get("last"):
        o.append(text(f"LAST: @{state['last'][:20]}", 18, 94, 2, AI))
    if not t:
        o.append(text("ENGINE READY", 18, 94, 2, AI))
    else:
        o.append(text("ENGINE'S READ", 682, 18, 2, DIM, "end"))
        o.append(text(f"{t['nodes']:,} POSITIONS", 682, 62, 2, INK, "end") + text(f"{t['depth']} MOVES DEEP", 682, 94, 2, INK, "end"))
        clip = [v if v is None else max(-150, min(150, v)) for v in t["scores"]]   # forced wins score 10,000
        known = [v for v in clip if v is not None]
        lo, hi = min(known), max(known)
        for c, v in enumerate(clip):
            h = 0 if v is None else 8 + 62 * (v - lo) / (hi - lo or 1)
            best = c == t["column"]
            o.append(rect(352 + c * 17, 92 - h, 12, h, AI if best else LINE, f'class="g" style="animation-delay:{c * .08:.2f}s"') + text(str(c + 1), 353 + c * 17, 104, 2, AI if best else DIM))
    return svg(W, H, "".join(o), "@keyframes b{50%{opacity:.2}}.b{animation:b 1.2s infinite steps(1)}@keyframes g{from{transform:translateY(20px);opacity:0}}.g{animation:g .5s backwards steps(5)}", f"Connect 4. {head.capitalize()}.")


def publish_board(state):
    """New file name whenever a picture changes, so no cache can show an old board."""
    old = README.read_text()
    pics = {f"c{c + 1}": column_svg(c, state["moves"]) for c in range(7)} | {"panel": panel_svg(state)}
    names = {}
    for key, pic in pics.items():
        names[key] = f"{key}-{hashlib.sha256(pic.encode()).hexdigest()[:10]}.svg"
        (LIVE / names[key]).write_text(pic)
    you, ai = replay(state["moves"])[0]
    cols = ""
    for c in range(7):
        img = f'<img src="live/{names[f"c{c + 1}"]}" alt="Drop in column {c + 1}" width="7%">'
        url = f"https://github.com/{REPO}/issues/new?title=c4%3A+drop+in+column+{c + 1}&body=Press+Create.+The+engine+answers+in+under+a+minute."
        cols += f'<a href="{url}">{img}</a>' if outcome(state["moves"]) or drop(you | ai, c) else img
    block = f'<!--c4-->\n<p align="center">{cols}</p>\n<p align="center"><img src="live/{names["panel"]}" alt="Score, last player and what the engine searched" width="49%"></p>\n<!--/c4-->'
    new = re.sub(r"<!--c4-->.*<!--/c4-->", lambda _: block, old, flags=re.S)
    README.write_text(new)
    for f in LIVE.glob("*-??????????.svg"):
        if f.name not in new and f.name not in old:   # pages loaded a moment ago still need the previous set
            f.unlink()


# ---- stats ----
def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def is_up(url):
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (uptime check)"}), timeout=20) as r:
                return r.status == 200
        except OSError:
            time.sleep(2)
    return False


def stats_svg(total, label, weeks, up, demos, day):
    W, H, top = 900, 150, max(weeks) or 1
    o = [frame(0, 0, W, H), text(f"{total:,}", 24, 24, 7, YOU), text(label.upper(), 24, 92, 2, INK), text(f"UPDATED {day}", 24, 118, 2, DIM)]
    for i, n in enumerate(weeks):
        h = 4 + 92 * (n / top) ** .5
        o.append(rect(404 + i * 5.2, 126 - h, 4, h, ramp(.25 + .75 * (n / top) ** .5), f'class="g" style="animation-delay:{i * .03:.2f}s"'))
    o.append(rect(700, 24, 2, 102, LINE))
    o.append(text(str(up), 726, 24, 7, OK if up == demos else YOU) + text("AI + ML APPS", 726, 92, 2, INK) + rect(726, 118, 14, 14, OK if up == demos else YOU, 'class="b"') + text("LIVE NOW", 750, 118, 2, DIM))
    return svg(W, H, "".join(o), "@keyframes g{from{transform:translateY(24px);opacity:0}}.g{animation:g .5s backwards steps(6)}@keyframes b{50%{opacity:.2}}.b{animation:b 1.4s infinite steps(1)}",
               f"{total:,} {label}. {up} AI and ML apps live now.")


def headline(total, weekly, born, now):
    """Contributions once they are publicly visible in the thousands, otherwise public projects and their growth."""
    if total >= 1000:
        return total, "contributions, last 12 months", weekly[-53:]
    return len(born), "original public repos", [sum(b <= now - w * 604800 for b in born) for w in range(52, -1, -1)]


def refresh_stats():
    q = """{user(login:"Jeneidi"){
      contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount}}}}
      repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{createdAt}}}}"""
    me = json.loads(gh("api", "graphql", "-f", f"query={q}"))["data"]["user"]
    cal = me["contributionsCollection"]["contributionCalendar"]
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
    born = [calendar.timegm(time.strptime(n["createdAt"], "%Y-%m-%dT%H:%M:%SZ")) for n in me["repositories"]["nodes"]]
    # only the Action's token sees what a visitor sees; the owner's own login also counts private work
    total = cal["totalContributions"] if os.environ.get("GITHUB_ACTIONS") else 0
    day = time.strftime("%b %d", time.gmtime()).upper()
    (LIVE / "stats.svg").write_text(stats_svg(*headline(total, weekly, born, time.time()), sum(map(is_up, DEMOS)), len(DEMOS), day))


# ---- main ----
def new_state():
    return {"moves": [], "score": {"humans": 0, "engine": 0, "draws": 0}, "last": None, "think": None, "last_issue": 0}


def push(message):
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, check=True)
    git("add", "README.md", "live")
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode:
        git("commit", "-q", "-m", message)
        git("pull", "-q", "--rebase")
        git("push", "-q")


def take_turns(state, waiting, budget=10, seconds=6.0):
    """Play waiting issues, oldest first. One move per person and `budget` searches per run,
    so a flood of issues can never use up the job before the result is saved."""
    replies, seen = [], set()
    for issue in sorted(waiting, key=lambda i: i["number"]):
        if not (m := MOVE.fullmatch(issue["title"].strip())):
            continue
        said = "Played already."
        if issue["number"] > state["last_issue"]:
            user = re.sub(r"[^A-Za-z0-9-]", "", issue["author"]["login"])
            if user in seen:
                said = "One move at a time. Check the board, then go again."
            elif len(seen) == budget:
                break   # still open, so the next run takes it
            else:
                seen.add(user)
                said = play(state, int(m[1]) - 1, user, seconds)
            state["last_issue"] = issue["number"]
        replies.append((issue["number"], said))
    return replies


def main():
    state = json.loads(STATE.read_text()) if STATE.exists() else new_state()
    replies = []
    if os.environ.get("GITHUB_ACTIONS"):
        waiting = json.loads(gh("issue", "list", "-R", REPO, "--state", "open", "--limit", "100", "--json", "number,title,author"))
        replies = take_turns(state, waiting)
    if "--stats" in sys.argv:
        refresh_stats()
    STATE.write_text(json.dumps(state, indent=1) + "\n")
    publish_board(state)
    if os.environ.get("GITHUB_ACTIONS"):
        push("Connect 4 move" if replies else "Refresh live stats")
        for number, said in replies:   # after the push, so the board is already live when the visitor returns
            gh("issue", "close", str(number), "-R", REPO, "-c", f"{said}\n\n[Back to the board](https://github.com/Jeneidi)")


def test():
    bits = lambda s: replay([int(c) - 1 for c in s])[0]
    assert won(bits("1212121")[0]) and won(bits("1122334")[0]) and not won(bits("112233")[0])
    you, ai = bits("1727374"[:6])                       # visitor holds 1 2 3, column 4 is open
    assert think(you, ai, 2)["column"] == 3, "takes the win"
    assert think(ai, you, 2)["column"] in (3, 6), "blocks, or wins first"
    you, ai = bits("11223")
    assert think(ai, you, 2)["column"] == 3, "blocks three in a row"
    full = new_state() | {"moves": [0] * 6}
    assert "full" in play(full, 0, "x", .1) and len(full["moves"]) == 6
    assert [bool(MOVE.fullmatch(t)) for t in ("c4: drop in column 3", "c4: drop in column 8", "c4: drop in column 3; ls", "hi")] == [1, 0, 0, 0]
    flood = [{"number": n, "title": "c4: drop in column 1", "author": {"login": "spam"}} for n in range(1, 101)]
    crowd = [{"number": n, "title": "c4: drop in column 4", "author": {"login": f"u{n}"}} for n in range(1, 101)]
    one, many = new_state(), new_state()
    assert len(take_turns(one, flood, seconds=.01)) == 100 and len(one["moves"]) == 2 and one["last_issue"] == 100
    assert len(take_turns(many, crowd, seconds=.01)) == 10 and many["last_issue"] == 10
    assert headline(225, [1], [0, 9e9], 1e9)[0] == 2 and headline(225, [1], [0, 9e9], 1e9)[2][-1] == 1 and headline(6000, [1], [], 0)[0] == 6000
    rnd, tally = random.Random(1), new_state()
    for _ in range(20):
        while True:
            (a, b) = replay(tally["moves"])[0]
            before = sum(tally["score"].values())
            play(tally, rnd.choice([c for c in range(7) if outcome(tally["moves"]) or drop(a | b, c)]), "random", .05)
            if sum(tally["score"].values()) > before:
                break
    assert tally["score"] == {"humans": 0, "engine": 20, "draws": 0}, tally["score"]
    print("ok: tactics, input checks, flood limits, 20/20 against random play")


if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
