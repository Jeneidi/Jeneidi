"""Redraws the stats card. The daily workflow runs this. Test: python3 src/stats.py --test"""
import calendar
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from pixel import *

OUT = Path(__file__).parent.parent / "assets" / "stats.svg"
DEMOS = ["https://toolproof.mjeneidi.com", "https://chunklab.mjeneidi.com", "https://driftwatch.mjeneidi.com", "https://trueodds.mjeneidi.com",
         "https://equipoise.mjeneidi.com", "https://balancing-authority.mjeneidi.com", "https://siliconloop.vercel.app",
         "https://jeneidi.github.io/promptarmor/", "https://jeneidi.github.io/modelroute/",
         "https://surfacesight.vercel.app", "https://recallradar-rosy.vercel.app", "https://regcite-desk.vercel.app", "https://hindsight-five-delta.vercel.app",
         "https://llm-course-syllabus-bot.vercel.app", "https://crash-narrative-auditor.mjeneidi.com"]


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
    me = json.loads(subprocess.run(["gh", "api", "graphql", "-f", f"query={q}"], check=True, capture_output=True, text=True).stdout)["data"]["user"]
    cal = me["contributionsCollection"]["contributionCalendar"]
    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
    born = [calendar.timegm(time.strptime(n["createdAt"], "%Y-%m-%dT%H:%M:%SZ")) for n in me["repositories"]["nodes"]]
    # only the Action's token sees what a visitor sees; the owner's own login also counts private work
    total = cal["totalContributions"] if os.environ.get("GITHUB_ACTIONS") else 0
    day = time.strftime("%b %d", time.gmtime()).upper()
    OUT.write_text(stats_svg(*headline(total, weekly, born, time.time()), sum(map(is_up, DEMOS)), len(DEMOS), day))


if __name__ == "__main__":
    if "--test" in sys.argv:
        assert headline(225, [1], [0, 9e9], 1e9)[::2] == (2, [1] * 53)
        assert headline(6000, [1], [], 0)[0] == 6000
        print("ok")
    else:
        refresh_stats()
