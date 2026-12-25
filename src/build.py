"""Draws every static SVG in assets/. Run: python3 src/build.py"""
import math
import random
import re
from pathlib import Path
from pixel import *

OUT = Path(__file__).parent.parent / "assets"


# ---- banner: a name denoises while real gradient descent runs on a real surface ----
def loss(x, y):
    bumps = .55 * math.exp(-((x - .1) ** 2 + (y + .9) ** 2) * 3) + .5 * math.exp(-((x + .9) ** 2 + (y - .3) ** 2) * 3)
    return .16 * ((x - .75) ** 2 + (y - .6) ** 2) + bumps + .05 * math.sin(4 * x) * math.sin(4 * y) + .05


def descend(x, y, steps, lr=.42, beta=.72, e=1e-4):
    vx = vy = 0
    path = [(x, y)]
    for _ in range(steps):
        gx = (loss(x + e, y) - loss(x - e, y)) / (2 * e)
        gy = (loss(x, y + e) - loss(x, y - e)) / (2 * e)
        vx, vy = beta * vx - lr * gx, beta * vy - lr * gy
        x, y = x + vx, y + vy
        path.append((x, y))
    return path


def banner():
    W, H, S, N, A, B = 1280, 400, 11, 20, 14, 6
    A0, A1, OUTRO = 5, 38, 94
    rnd = random.Random(7)
    tl = Timeline(S, OUTRO)
    grid = [[loss(-1.6 + 3.2 * i / (N - 1), -1.6 + 3.2 * j / (N - 1)) for j in range(N)] for i in range(N)]
    lo, hi = min(map(min, grid)), max(map(max, grid))
    norm = lambda v: (v - lo) / (hi - lo)
    ox, oy = 966, 92
    top = lambda i, j: (ox + (i - j) * A, oy + (i + j) * B - round(norm(grid[i][j]) * 22) * 5 + 40)
    path = descend(-1.45, -.75, 24, lr=.3, beta=.8)
    snap = [tuple(max(0, min(N - 1, round((c + 1.6) / 3.2 * (N - 1)))) for c in p) for p in path]
    at = lambda k: A0 + (A1 - A0) * k / (len(path) - 1)
    end = snap[-1]

    out = [rect(0, 0, W, H, BG)]
    out += [rect(x, 0, 1, H, "#141a23") for x in range(0, W, 40)] + [rect(0, y, W, 1, "#141a23") for y in range(0, H, 40)]
    out += [rect(rnd.randrange(0, W, 4), rnd.randrange(0, H, 4), 4, 4, ramp(rnd.random()), f'class="s" style="animation-delay:-{rnd.random() * 6:.1f}s"') for _ in range(46)]
    first = {}
    for k, c in enumerate(snap):
        first.setdefault(c, k)
    for i, j in sorted(((i, j) for i in range(N) for j in range(N)), key=sum):
        x, y = top(i, j)
        t = norm(grid[i][j])
        base = oy + (i + j) * B + 50
        c = .12 + .8 * t
        d = round(math.dist((i, j), end) * .055, 2)
        g = (f'<path fill="{ramp(c)}" d="M{x:g} {y:g}l{A} {B}l-{A} {B}l-{A}-{B}z"/>'
             f'<path fill="{ramp(c, .62)}" d="M{x - A:g} {y + B:g}l{A} {B}V{base + B * 2:g}l-{A}-{B}z"/>'
             f'<path fill="{ramp(c, .42)}" d="M{x + A:g} {y + B:g}l-{A} {B}V{base + B * 2:g}l{A}-{B}z"/>')
        if (i, j) in first:
            g += f'<path fill="#fff" {tl.show(round(at(first[i, j]), 2))} d="M{x:g} {y + 2:g}l{A - 4} {B - 2}l-{A - 4} {B - 2}l-{A - 4}-{B - 2}z"/>'
        out.append(f'<g class="r" style="animation-delay:{d}s">{g}</g>')
    pts = [top(*c) for c in snap]
    kf = "".join(f"{at(k):.2f}%{{transform:translate({x:g}px,{y:g}px)}}" for k, (x, y) in enumerate(pts))
    ex, ey = pts[-1]
    sx, sy = pts[0]
    out.append(f'<g class="ball" style="transform:translate({ex:g}px,{ey:g}px)"><path class="halo" fill="{YOU}" opacity=".28" d="M0-24l22 14v18l-22 14l-22-14v-18z"/>'
               f'<path fill="#fffbd0" d="M0-15l12 6l-12 6l-12-6z"/><path fill="{YOU}" d="M-12-9l12 6v13l-12-6z"/><path fill="#c9a90c" d="M12-9l-12 6v13l12-6z"/></g>')
    for k, p in enumerate(path):
        vis = tl.show(round(at(k), 2) if k else 0.01, round(at(k + 1), 2) if k < len(path) - 1 else None)
        out.append(text(f"STEP {k:02d}  LOSS {loss(*p):.3f}", 64, 346, 3, YOU if k == len(path) - 1 else INK, "start", vis))

    out.append(text("// LLM + AGENT SYSTEMS", 64, 62, 3, AI))
    for row, word in enumerate(("MOHAMMAD", "JENEIDI")):
        for c, r in cells(word):
            x, y = 64 + c * 11, 104 + row * 96 + r * 11
            tx, ty = rnd.randrange(20, 640, 11) - x, rnd.randrange(20, 370, 11) - y
            out.append(rect(x, y, 11, 11, INK, f'class="d" style="--x:{tx}px;--y:{ty}px;--u:{rnd.randrange(-6, 7) * 11}px;--v:{rnd.randrange(-6, 7) * 11}px;--c:{ramp(.25 + .75 * rnd.random())}"'))
    out.append(rect(64 + 42 * 11, 200, 33, 77, YOU, 'class="cur"'))
    out.append(text("BUILD IT. THEN PROVE IT WORKS.", 64, 306, 3, DIM))
    css = (tl.css() + f"@keyframes d{{0%{{transform:translate(var(--x),var(--y));fill:var(--c);opacity:.75}}14%{{transform:translate(calc(var(--x)*.55 + var(--v)),calc(var(--y)*.55 + var(--u)));fill:var(--c);opacity:.85}}"
           f"26%{{transform:translate(var(--u),var(--v));fill:var(--c);opacity:1}}{A1}%,{OUTRO}%{{transform:none;fill:{INK};opacity:1}}100%{{transform:translate(var(--x),var(--y));fill:var(--c);opacity:.75}}}}"
           f".d{{animation:d {S}s infinite;animation-timing-function:steps(9)}}"
           f"@keyframes ball{{0%{{transform:translate({sx:g}px,{sy:g}px)}}{kf}{OUTRO}%{{transform:translate({ex:g}px,{ey:g}px)}}100%{{transform:translate({sx:g}px,{sy:g}px)}}}}.ball{{animation:ball {S}s infinite linear}}"
           f"@keyframes r{{0%,{A1}%{{transform:none}}{A1 + 1.6}%{{transform:translateY(-13px)}}{A1 + 4}%{{transform:translateY(3px)}}{A1 + 5.5}%,100%{{transform:none}}}}.r{{animation:r {S}s infinite ease-out}}"
           "@keyframes h{50%{opacity:.08}}.halo{animation:h 1.6s infinite}@keyframes c{50%{opacity:0}}.cur{animation:c 1.1s infinite steps(1)}@keyframes s{50%{opacity:.05}}.s{opacity:.45;animation:s 6s infinite steps(6)}")
    return svg(W, H, "".join(out), css, "Mohammad Jeneidi. LLM and agent systems. Build it, then prove it works.")


# ---- small parts ----
def chip(label):
    w = width(label, 2) + 28
    return svg(w, 30, frame(0, 0, w, 30, AI, BG) + text(label, 14, 8, 2, AI), "", label)


def divider():
    n = 66   # blocks in the streak, 14 px each; the delay spreads one full wave across them
    x0 = (1280 - n * 14 + 4) / 2
    body = rect(0, 11, x0 - 16, 2, LINE) + rect(1280 - x0 + 16, 11, x0 - 16, 2, LINE)
    body += "".join(rect(x0 + i * 14, 7, 10, 10, ramp(.15 + .85 * i / (n - 1)), f'class="t" style="animation-delay:{i * 2.4 / n - 2.4:.2f}s"') for i in range(n))
    return svg(1280, 24, body, "@keyframes t{0%,40%,100%{transform:none}20%{transform:translateY(-6px)}}.t{animation:t 2.4s infinite steps(4)}")


# ---- project tiles: a measured result each, with its own tiny animation ----
def tile(name, metric, says, art, css, tone):
    W, H = 290, 214
    body = frame(0, 0, W, H) + f'<g transform="translate(20 20)">{art}</g>' + text(metric, 20, 92, 6, tone)
    body += text(says[0], 20, 150, 2, INK) + text(says[1], 20, 168, 2, INK) + text(name, 20, 191, 1.5, DIM)
    return svg(W, H, body, css, f"{name}: {metric} {' '.join(says).lower()}")


def tiles():
    c = [ramp(t) for t in (.35, .5, .62, .75, .88, 1)]
    wave = "".join(f"h16v{-28 if i % 2 else 28}" for i in range(36))
    yield "siliconloop", "73→98%", ("AI-WRITTEN CHIP CODE", "PASSING HARD TESTS"), (f'<svg width="250" height="56"><path class="m" d="M0 6{wave}" fill="none" stroke="{c[3]}" stroke-width="4"/>'
        f'<path class="n" d="M0 44{"h40v8h24v-8" * 9}" fill="none" stroke="{c[1]}" stroke-width="4"/></svg>'), "@keyframes m{to{transform:translateX(-64px)}}.m{animation:m 2s infinite linear}.n{animation:m 4s infinite linear}", c[5]
    bars = "".join(rect(0, i * 13, w, 9, c[5 - i], f'class="b{i}"') for i, w in enumerate((240, 180, 136, 84)))
    yield "lodestone", "96.3%", ("RIGHT SOURCE FOUND", "IN THE TOP 5"), bars, ("@keyframes u{0%,20%{transform:translateY(39px)}45%,90%{transform:none}100%{transform:translateY(39px)}}@keyframes w{0%,20%{transform:translateY(-13px)}45%,90%{transform:none}100%{transform:translateY(-13px)}}"
        ".b0{animation:u 4s infinite steps(9)}.b1,.b2,.b3{animation:w 4s infinite steps(3)}"), c[4]
    lanes = rect(0, 20, 250, 2, LINE) + rect(0, 50, 250, 2, LINE) + rect(0, 4, 26, 12, c[5], 'class="v1"') + rect(0, 34, 26, 12, c[1], 'class="v2"')
    yield "surfacesight", "5.4X", ("FASTER VISION MODEL,", "SAME F1 SCORE"), lanes, "@keyframes v{to{transform:translateX(224px)}}.v1{animation:v 1s infinite linear}.v2{animation:v 5.4s infinite linear}", c[5]
    hot = {(4, 1), (9, 3), (13, 0), (17, 4)}
    scan = "".join(rect(x * 12, y * 12, 8, 8, BAD if (x, y) in hot else LINE, f'class="q" style="animation-delay:{x * .15:.2f}s"' if (x, y) in hot else "") for x in range(21) for y in range(5))
    yield "mcp-sentinel", "26/26", ("MALICIOUS TOOL CASES", "CAUGHT"), scan + rect(0, -4, 4, 62, c[5], 'class="z"'), "@keyframes z{to{transform:translateX(250px)}}.z{animation:z 3.15s infinite linear}@keyframes q{0%{opacity:1}100%{opacity:.35}}.q{animation:q 3.15s infinite}", c[4]
    diff = "".join(rect(0, i * 11, 6, 7, c[2] if i != 3 else BAD) + rect(12, i * 11, w, 7, c[1] if i != 3 else BAD, 'class="f"' if i == 3 else "") for i, w in enumerate((170, 226, 130, 190, 100)))
    yield "sidetrack", "41/41", ("CODING-AGENT DIFFS", "JUDGED CORRECTLY"), diff, "@keyframes f{0%,40%{transform:none}50%,90%{transform:translateX(34px)}}.f{animation:f 3s infinite steps(4)}", c[3]
    ticks = "".join(rect(x * 18, y * 15, 12, 10, c[2 + y], f'class="o" style="animation-delay:{(y * 14 + x) * .04:.2f}s"') for y in range(4) for x in range(14))
    yield "crash-narrative-auditor", "99.9%", ("OF AI QUOTES MATCH", "THE SOURCE EXACTLY"), ticks, "@keyframes o{0%{opacity:.15}8%,85%{opacity:1}100%{opacity:.15}}.o{animation:o 5s infinite}", c[5]


# ---- the board that links to docs/index.html: the engine (teal) beating a weaker copy of itself ----
GAME = [3, 3, 3, 3, 2, 4, 1, 0, 1, 4, 4, 4, 2, 2, 2, 4, 2, 3, 3, 2, 4, 5, 0, 5, 5, 5, 0, 0, 0, 0, 1, 1]


def disc(cx, cy, fill, hollow=False):
    d = "".join(rect(cx - w, cy - 18 + i * 4, 2 * w, 4, fill) for i, w in enumerate((8, 12, 16, 16, 16, 16, 16, 12, 8)))
    return d + (rect(cx - 6, cy - 6, 12, 12, "#1d2a3f") if hollow else "")


def game():
    W, H, S = 900, 312, 20
    x0, y0, step = 24, 18, 46
    o = [frame(0, 0, W, H), frame(x0, y0, 7 * step + 6, 6 * step, "#3a4d6b", "#1d2a3f")]
    o += [disc(x0 + 26 + c * step, y0 + 23 + r * step, BG) for c in range(7) for r in range(6)]
    height, taken, css = [0] * 7, {}, ""
    for i, c in enumerate(GAME):
        r, height[c] = height[c], height[c] + 1
        taken[c, r] = i % 2
        a = 3 + i * 2.4
        css += (f"@keyframes g{i}{{0%,{a:.2f}%{{opacity:0;transform:translateY({-(6 - r) * step}px)}}{a + .01:.2f}%{{opacity:1;transform:translateY({-(5 - r) * step}px)}}"
                f"{a + 1.6:.2f}%,97%{{opacity:1;transform:none}}98%,100%{{opacity:0}}}}.g{i}{{animation:g{i} {S}s infinite ease-in}}")
        o.append(f'<g class="g{i}">{disc(x0 + 26 + c * step, y0 + 23 + (5 - r) * step, (YOU, AI)[i % 2], i % 2)}</g>')
    win = next(cells for c in range(7) for r in range(6) for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1))
               for cells in [[(c + dc * k, r + dr * k) for k in range(4)]] if all(taken.get(p) == 1 for p in cells))
    o += [f'<g class="w">{disc(x0 + 26 + c * step, y0 + 23 + (5 - r) * step, INK, True)}</g>' for c, r in win]
    o.append(text("BEAT MY", 400, 40, 8, INK) + text("ENGINE", 400, 112, 8, AI))
    o.append(text("MILLIONS OF POSITIONS", 402, 188, 2, DIM) + text("SEARCHED PER MOVE", 402, 208, 2, DIM))
    o.append(f'<g class="p">{frame(400, 240, 236, 48, YOU, YOU)}{text("PLAY NOW", 518, 254, 3, BG, "middle")}</g>')
    return svg(W, H, "".join(o), css + f"@keyframes w{{0%,82%,86%,90%,94%,100%{{opacity:0}}84%,88%,92%,96%{{opacity:1}}}}.w{{opacity:0;animation:w {S}s infinite steps(1)}}"
               "@keyframes p{50%{transform:translateY(-4px)}}.p{animation:p 1.6s infinite steps(3)}", "Beat my engine: play Connect 4")


# ---- stack: an inventory window after github.com/ZakiNazal; logos from devicon, skill-icons and lobe-icons (MIT) and simple-icons (CC0) ----
STACK = [("AI", "#e0a93b", [("claudecode", "Claude Code"), ("codex", "Codex"), ("antigravity", "Antigravity"), ("claude", "Claude API"), ("openai", "OpenAI API"), ("mcp", "MCP")]),
         ("ML", "#4fa8ff", [("huggingface", "Hugging Face"), ("ollama", "Ollama"), ("pytorch", "PyTorch"), ("sklearn", "scikit-learn")]),
         ("CODE", "#3fb950", [("py", "Python"), ("cpp", "C++"), ("fastapi", "FastAPI")]),
         ("BACKEND", "#ff7a59", [("supabase", "Supabase"), ("stripe", "Stripe"), ("vercel", "Vercel"), ("cloudflare", "Cloudflare"), ("azure", "Azure")]),
         ("TOOLS", "#b8a9f5", [("git", "Git"), ("github", "GitHub"), ("vscode", "VS Code"), ("n8n", "n8n")])]
TILE = {"stripe": "#635bff", "sklearn": "#ffffff"}   # logos that need their brand tile behind them


def logo(key, x, y, size):
    raw = (Path(__file__).parent / "icons" / f"{key}.svg").read_text().strip()
    raw = re.sub(r'\bid="', f'id="{key}-', re.sub(r"url\(#", f"url(#{key}-", raw)).replace("xlink:href", "href").replace('href="#', f'href="#{key}-')
    raw = re.sub(r"<title>.*?</title>", "", raw[raw.index("<svg"):])
    box, inner = re.search(r'viewBox="([^"]+)"', raw)[1], raw[raw.index(">") + 1:raw.rindex("</svg>")]
    back, pad = "", 0
    if key in TILE:
        back, pad = f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="9" fill="{TILE[key]}"/>', 9 if key == "stripe" else 3
    return f'{back}<svg x="{x + pad}" y="{y + pad}" width="{size - 2 * pad}" height="{size - 2 * pad}" viewBox="{box}" fill="#fff" color="#fff">{inner}</svg>'


def slot(x, y, w, h, line, fill):
    ring = lambda i, c: f'<path d="M{x + 4} {y + i}h{w - 8}v{4 - i}h{4 - i}v{h - 8}h-{4 - i}v{4 - i}h-{w - 8}v-{4 - i}h-{4 - i}v-{h - 8}h{4 - i}z" fill="{c}"/>'
    return ring(0, line) + ring(2, fill)


EDGE = "#2a2a38"
SANS = 'font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"'


def window(W, H, title):
    bar = slot(0, 0, W, H, EDGE, "#11111a") + rect(2, 4, W - 4, 30, "#16161f") + rect(2, 34, W - 4, 2, EDGE)
    return bar + "".join(rect(16 + i * 16, 15, 8, 8, c) for i, c in enumerate(("#e5484d", "#e0a93b", "#3fb950"))) + text(title, 76, 12, 2, "#8a8597")


def stack():
    W, H = 880, 56 + len(STACK) * 112
    out = [window(W, H, "INVENTORY"), text(f"{sum(len(icons) for *_, icons in STACK)} ITEMS", 862, 12, 2, "#8a8597", "end")]
    spots = []
    for row, (group, tone, icons) in enumerate(STACK):
        y = 58 + row * 112
        out.append(rect(20, y, 4, 64, tone) + text(group, 36, y + 21, 3, tone))
        if row:
            out.append(rect(20, y - 13, 840, 1, EDGE, 'shape-rendering="auto"'))
        for i, (key, label) in enumerate(icons):
            x = 188 + i * 113
            out.append(f'<g class="s" style="animation-delay:{len(spots) * .05:.2f}s">{slot(x, y, 64, 64, "#3a3a4d", "#1b1b27")}<g shape-rendering="auto">{logo(key, x + 11, y + 11, 42)}</g>'
                       f'<text x="{x + 32}" y="{y + 82}" text-anchor="middle" {SANS} font-size="13" fill="#c9c4d2">{label}</text></g>')
            spots.append((x, y))
    out.append('<g class="c" fill="#ffd166"><path d="M-4 -4h12v4h-8v8h-4zM68 -4h-12v4h8v8h4zM-4 68h12v-4h-8v-8h-4zM68 68h-12v-4h8v-8h4z"/></g>')
    n = len(spots)
    hop = "".join(f"{i / n:.4%}{{transform:translate({x}px,{y}px)}}" for i, (x, y) in enumerate(spots))
    css = ("@keyframes s{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}.s{animation:s .3s both steps(4)}"
           f"@keyframes c{{{hop}}}.c{{animation:c {n * .7:.1f}s infinite steps(1)}}@media (prefers-reduced-motion:reduce){{.c{{display:none}}}}")
    names = ". ".join(f"{g}: {', '.join(label for _, label in icons)}" for g, _, icons in STACK)
    return svg(W, H, "".join(out), css, f"Stack. {names}")


# ---- whoami: a player card after github.com/ZakiNazal, with its own character and helper bot ----
INKS = {"K": "#0a0a0f", "H": "#2a1c16", "B": "#2a1c16", "h": "#4a3329", "S": "#e2ac90", "s": "#cf967b", "F": "#626a78", "L": "#ebbfa8", "w": "#ffffff", "E": "#2a1a14", "b": "#bd8b72", "m": "#6b4938", "p": "#c4695f",
        "T": "#1b1e26", "t": "#3a4150", "J": "#3f4a68", "W": "#f4ecd8", "P": "#eef2f8", "Q": "#a7b3c8", "D": "#5b6880", "V": "#0b1020", "C": "#38e1ff", "c": "#1b8fb0"}
# left half only, mirrored: big curls, thin metal glasses, moustache, light beard, black collared shirt
PLAYER = """
..........HH.HHH
.......HHHHHHHHH
.....HHHHHHHHHHH
....HHHHHHHHHHHH
..HHHHHHHHHHHHHH
.HHHHHHHHHHHHHHH
.HHHHHHHHHHHHHHH
HHHHHHHHHHHHHHHH
HHHHHHHHHHHHHHHH
.HHHHHHHHHHHHHHH
HHHHHHHHHHHHHHHH
HHHHHHHHSHHHSSHH
.HHHHHHSSHHSSSSH
..HHHHSSSSSSSSSS
..HHHSSBBBBBBSSS
...HSSBBSSSSSSSS
...HSFFFFFFFFSSS
...SFLLLLLLLLFFF
..SSFLLLwEEwLFSS
..SSFLLLwEEwLFSS
..sSFLLLLLLLLFSS
...sSFLLLLLLFSSS
....SSFFFFFFSSSS
....bSSSSSSSSSss
....bbSSSSSmmmmS
.....bSSSSmmmmmm
.....bbSSSmpSSSS
.....bbbSSSSpppp
......bbbSSSSSSS
.......bbbSSSbbb
........bbbbbbbb
..........bbbbbb
...........sssss
........TttsSSSS
......TTTTttsSSS
....TTTTTTTttsSS
...TTTTTTTTTTttt
...TTTTTTTTTTTTt
...TTKTTTTTTTTTT
...TTKTTTTTTTTTt
...SSKJJJJJJJJJJ
......JJJJJJJJJK
......JJJJJJJK..
......WWWWWWWK.."""
BOT = """
......C
......D
...PPPP
.PPPPPP
PPVVVVV
PVVVVVV
PVVVVVV
PVVVVVV
PVVVVVV
PPVVVVV
.QPPPPP
...QQQQ
.....DD"""
FACTS = [("LEVEL", "#4fa8ff", "Honors CS and Math at Florida State, class of 2028"),
         ("AI", "#3fb950", "Agents, retrieval and tests that keep them honest"),
         ("AGENTS", "#b8a9f5", "Teams that plan, build and check each other's work"),
         ("QUEST", "#e0a93b", "Build it, then prove it works")]


def grid(art, odd=0):
    """Mirror each half row (odd=1 shares the middle column) and draw a dark outline around the shape."""
    rows = [f".{h}{h[::-1][odd:]}." for h in art.strip("\n").split("\n")]
    blank = "." * len(rows[0])
    g = [list(r) for r in (blank, *rows, blank)]
    edge = [(r, c) for r in range(len(g)) for c in range(len(blank)) if g[r][c] == "." and any(
        0 <= y < len(g) and 0 <= x < len(blank) and g[y][x] != "." for y, x in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)))]
    for r, c in edge:
        g[r][c] = "K"
    return g


def curls(g):
    """Little arcs scattered over the hair, never touching each other."""
    rnd, used = random.Random(7), set()
    for _ in range(900):
        r, c = rnd.randrange(1, 16), rnd.randrange(1, 31)
        arc = rnd.choice((((1, 0), (0, 1), (0, 2), (1, 3)), ((0, 0), (1, 1), (1, 2)), ((0, 1), (1, 0), (2, 0))))
        spots = [(r + y, c + x) for y, x in arc]
        near = {(y + i, x + j) for y, x in spots for i in (-1, 0, 1) for j in (-1, 0, 1)}
        if all(x < len(g[0]) and g[y][x] == "H" for y, x in spots) and not near & used:
            used |= set(spots)
            for y, x in spots:
                g[y][x] = "h"
    return g


def sprite(g, x, y, px=4):
    return "".join(rect(x + m.start() * px, y + r * px, len(m[0]) * px, px, INKS[m[1]]) for r, row in enumerate(g) for m in re.finditer(r"([^.])\1*", "".join(row)))


def whoami():
    bx, by = 168, 66   # helper bot
    eyes = "".join(rect(bx + c * 4, by + 24, 8, 8, INKS["C"]) for c in (4, 9))
    jet = rect(bx + 20, by + 62, 20, 4, INKS["C"]) + rect(bx + 24, by + 66, 12, 4, INKS["c"])
    out = [window(880, 292, "PLAYER 1: MOHAMMAD JENEIDI"), rect(24, 58, 208, 210, "#26324a"), rect(24, 84, 208, 160, "#2b3954"), rect(24, 116, 208, 128, "#304061"), rect(24, 244, 208, 24, "#1b2336"),
           f'<g class="b">{sprite(curls(grid(PLAYER)), 29, 70)}</g><g class="b" style="animation-delay:-.7s">{sprite(grid(BOT, 1), bx, by)}<g class="e">{eyes}</g><g class="j">{jet}</g></g>']
    for i, (name, tone, fact) in enumerate(FACTS):
        y = 74 + i * 54
        out.append(f'<g class="r" style="animation-delay:{.15 + i * .15:.2f}s">{text(name, 254, y, 3, tone)}<text x="384" y="{y + 19}" {SANS} font-size="21" fill="#f4ecd8">{fact}</text></g>')
        if i:
            out.append(rect(254, y - 17, 602, 1, EDGE, 'shape-rendering="auto"'))
    css = ("@keyframes b{0%,49.9%{transform:none}50%,100%{transform:translateY(-3px)}}.b{animation:b 1.4s infinite steps(1)}@keyframes r{from{opacity:0;transform:translateX(-8px)}to{opacity:1;transform:none}}.r{animation:r .4s both steps(5)}"
           "@keyframes e{0%,40%{transform:none}42%,60%{transform:translateX(-4px)}62%,80%{transform:translateX(4px)}82%,90%,96%,100%{transform:none;opacity:1}91%,95%{opacity:0}}.e{animation:e 5s infinite steps(1)}"
           "@keyframes j{50%{opacity:.35}}.j{animation:j .4s infinite steps(1)}")
    return svg(880, 292, "".join(out), css, "Mohammad Jeneidi. " + ". ".join(f for *_, f in FACTS))


# ---- the agent loop: a real recorded run from github.com/Jeneidi/siliconloop (site/data/results.json) ----
RUN = "..+++..+..++.+++++.....+....+...++.................x........"   # . passed first try, + fixed by feedback, x never passed
THIRD = {4}                                                          # Prob155 needed two rounds of feedback


def loop(third):
    W, H = 900, 412
    tl = Timeline(15)
    mono = 'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="13"'
    t = lambda s, x, y, fill, cls="": f'<text x="{x}" y="{y}" fill="{fill}" xml:space="preserve" {mono} {cls}>{s.replace("&", "&amp;").replace("<", "&lt;")}</text>'
    dot = lambda x, y, col: rect(x, y, 10, 10, col, 'class="bl"')
    o = [frame(0, 0, 440, H), rect(2, 38, 436, 2, LINE), dot(16, 15, YOU), text("AGENT", 36, 13, 2), text("CLAUDE HAIKU 5.5", 424, 13, 2, DIM, "end")]
    o += [frame(456, 0, 444, 190), rect(458, 38, 440, 2, LINE), dot(472, 15, AI), text("TESTBENCH", 492, 13, 2), text("ICARUS VERILOG", 884, 13, 2, DIM, "end")]
    o += [frame(456, 206, 444, 206), rect(458, 244, 440, 2, LINE), dot(472, 221, OK), text("60 HARD PROBLEMS", 492, 219, 2)]
    a = ["case (state)", "  S:     next_state = data ? S1 : S;", "  S1:    next_state = data ? S11 : S;", "  S11:   next_state = data ? S11 : S110;", "  S110:  next_state = data ? B0 : S;"]
    b = ["case (state)", "  S:     if (data) next_state = S1;", "  S1:    if (data) next_state = S11; else ...", "  S11:   if (!data) next_state = S110;", "  S110:  if (data) next_state = B0; else ..."]
    o.append(text("ATTEMPT 1", 18, 58, 2, DIM, extra=tl.show(3)))
    for i, s in enumerate(a):
        o.append(t(s, 18, 98 + i * 22, INK, tl.show(5 + i * 3)))
        if i:
            o.append(rect(10, 85 + i * 22, 420, 18, BAD, f'fill-opacity=".2" {tl.show(30)}'))
    o.append(text("ATTEMPT 2", 18, 226, 2, DIM, extra=tl.show(42)))
    for i, s in enumerate(b):
        o.append(t(s, 18, 266 + i * 22, INK, tl.show(44 + i * 3)))
        if i:
            o.append(rect(10, 253 + i * 22, 420, 18, OK, f'fill-opacity=".18" {tl.show(62)}'))
    o.append(rect(18, 384, 10, 14, YOU, 'class="bl"'))
    for i, (s, f, at) in enumerate([("$ iverilog candidate.sv test.sv", DIM, 22), (":26: error: requires an explicit cast.", BAD, 25), ("6 error(s) during elaboration.", BAD, 28),
                                    ("> error sent back to the agent", YOU, 36), ("Mismatches: 0 in 5069 samples", OK, 60)]):
        o.append(t(s, 472, 64 + i * 22, f, tl.show(at)))
    o.append(text("PASS", 884, 160, 3, OK, "end", tl.show(62)))
    phases = [(28, 66, 44, "1 TRY"), (66, 78, 58, "2 TRIES"), (78, None, 59, "3 TRIES")]
    for p, q, n, lab in phases:
        o.append(text(f"{n / 60:.1%}", 884, 216, 3, OK, "end", tl.show(p, q)))
        o.append(text(f"{n}/60 AFTER {lab}", 472, 386, 2, INK, extra=tl.show(p, q)))
    for i, ch in enumerate(RUN):
        x, y = 472 + i % 15 * 27.6, 260 + i // 15 * 29
        o.append(rect(x, y, 22, 22, LINE))
        fixed = {".": 28, "+": 78 if i in third else 66, "x": None}[ch]
        if fixed != 28:
            o.append(rect(x, y, 22, 22, BAD, tl.show(28, fixed)))
        if fixed:
            o.append(rect(x, y, 22, 22, OK, tl.show(fixed)))
    return svg(W, H, "".join(o), tl.css() + "@keyframes bl{50%{opacity:.25}}.bl{animation:bl 1.2s infinite steps(1)}",
               "Recorded siliconloop run: attempt 1 fails with 6 compile errors, the errors go back to the agent, attempt 2 passes with 0 mismatches in 5069 samples. Across 60 problems: 44, then 58, then 59 pass.")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    files = {"banner": banner(), "divider": divider(), "loop": loop(THIRD), "stack": stack(), "whoami": whoami(), "game": game()}
    files |= {f"chip-{n}": chip(n.upper()) for n in ("website", "linkedin")}
    files |= {f"tile-{n}": tile(n.upper(), *rest) for n, *rest in tiles()}
    for n, s in files.items():
        (OUT / f"{n}.svg").write_text(s)
        print(n, len(s))
