"""5x7 pixel font and SVG helpers. Text becomes one <path>, so no fonts are needed."""
BG, PANEL, LINE, INK, DIM = "#0d1117", "#11161f", "#2a313c", "#f0efe6", "#8b949e"
YOU, AI, OK, BAD = "#fde725", "#2bb8a3", "#4ac16d", "#f0625d"
STOPS = ["440154", "482878", "3e4989", "31688e", "26828e", "1f9e89", "35b779", "6ece58", "b5de2b", "fde725"]
_F = """  0000000000|!00005F0000|%2313086462|'0005030000|(001C224100|)0041221C00|+08083E0808|,0050300000|-0808080808
.0060600000|/2010080402|03E5149453E|100427F4000|24261514946|32141454B31|41814127F10|52745454539|63C4A494930|70171090503
83649494936|9064949291E|:0036360000|=1414141414|>0041221408|<0814224100|?0201510906|@324979413E|A7E1111117E|B7F49494936
C3E41414122|D7F4141221C|E7F49494941|F7F09090901|G3E4149497A|H7F0808087F|I00417F4100|J2040413F01|K7F08142241|L7F40404040
M7F020C027F|N7F0408107F|O3E4141413E|P7F09090906|Q3E4151215E|R7F09192946|S4649494931|T01017F0101|U3F4040403F|V1F2040201F
W3F4038403F|X6314081463|Y0708700807|Z6151494543|→08082A1C08|·0000080000|_4040404040"""
FONT = {g[0]: [int(g[i:i + 2], 16) for i in range(1, 11, 2)] for g in _F.lstrip().replace("0000000000|!", " 0000000000|!", 1).replace("\n", "|").split("|")}


def cells(s):
    return [(i * 6 + c, r) for i, ch in enumerate(s.upper()) for c, col in enumerate(FONT[ch]) for r in range(7) if col >> r & 1]


def width(s, px):
    return (len(s) * 6 - 1) * px


def text(s, x, y, px, fill=INK, anchor="start", extra=""):
    x -= {"start": 0, "middle": width(s, px) / 2, "end": width(s, px)}[anchor]
    d = "".join(f"M{x + c * px:g} {y + r * px:g}h{px}v{px}h-{px}z" for c, r in cells(s))
    return f'<path fill="{fill}" d="{d}" {extra}/>'


def rect(x, y, w, h, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{fill}" {extra}/>'


def frame(x, y, w, h, stroke=LINE, fill=PANEL, t=2):
    """Pixel-cornered box."""
    return (rect(x + t, y, w - 2 * t, h, stroke) + rect(x, y + t, w, h - 2 * t, stroke) + rect(x + t, y + t, w - 2 * t, h - 2 * t, fill))


def ramp(t, shade=1.0):
    t = max(0, min(1, t)) * (len(STOPS) - 1)
    i = min(int(t), len(STOPS) - 2)
    a, b = (([int(STOPS[j][k:k + 2], 16) for k in (0, 2, 4)]) for j in (i, i + 1))
    return "#" + "".join(f"{int((p + (q - p) * (t - i)) * shade):02x}" for p, q in zip(a, b))


def svg(w, h, body, css="", label=""):
    still = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" shape-rendering="crispEdges" role="img">'
            f"<title>{label}</title><style>{css}{still}</style>{body}</svg>\n")


class Timeline:
    """Show/hide things on one shared loop. Without animation you see the final state."""
    def __init__(self, seconds, end=97):
        self.s, self.end, self.seen = seconds, end, {}

    def show(self, a, b=None):
        b = b or self.end
        return f'class="{self.seen.setdefault((a, b), f"k{len(self.seen)}")}"'

    def css(self):
        out = ""
        for (a, b), k in self.seen.items():
            out += (f"@keyframes {k}{{0%,{max(a - .01, 0):.2f}%{{opacity:0}}{a:.2f}%,{b - .01:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}}}"
                    f".{k}{{opacity:{int(b >= self.end)};animation:{k} {self.s}s infinite}}")
        return out
