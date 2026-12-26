"""Builds the SVGs used in README.md, one light and one dark version of each.

    pip install fonttools pillow
    python scripts/build.py

Colours are GitHub's own. Text and structure stay neutral; each project owns one
hue, and only its drawing wears it. No boxes: spacing does the grouping. Text is outlined because GitHub blocks web fonts in images, and
"reduce motion" shows a finished still.
"""
import json, math, os, random, tempfile, urllib.request
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
FONT = os.path.join(tempfile.gettempdir(), "Geist.ttf")
if not os.path.exists(FONT):
    urllib.request.urlretrieve("https://github.com/google/fonts/raw/main/ofl/geist/Geist%5Bwght%5D.ttf", FONT)

THEMES = {
    "dark": dict(ink="#F0F6FC", muted="#9198A1", line="#3D444D", accent="#4493F8", bg="#0D1117", past="#484F58", gold="#FFC680",
                 violet="#A371F7", orange="#F0883E", green="#3FB950", pink="#F778BA", teal="#39C5CF", red="#F85149"),
    "light": dict(ink="#1F2328", muted="#59636E", line="#D1D9E0", accent="#0969DA", bg="#FFFFFF", past="#AFB8C1", gold="#E8A33D",
                  violet="#8250DF", orange="#E16F24", green="#1F883D", pink="#D6409F", teal="#1B7C83", red="#CF222E"),
}
_fonts = {}


def text(s, x, y, size, fill, w=400, anchor="start"):
    if w not in _fonts:
        f = instancer.instantiateVariableFont(TTFont(FONT), {"wght": w})
        _fonts[w] = f, f.getGlyphSet(), f.getBestCmap()
    f, gs, cmap = _fonts[w]
    k = size / f["head"].unitsPerEm
    track = -.012 * size
    names = [cmap[ord(c)] for c in s]
    total = sum(gs[n].width * k + track for n in names)
    x -= {"start": 0, "middle": total / 2, "end": total}[anchor]
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for n in names:
        gs[n].draw(TransformPen(pen, (k, 0, 0, -k, x, y)))
        x += gs[n].width * k + track
    return f'<path fill="{fill}" d="{pen.getCommands()}"/>'


def width(s, size, w=400):
    if w not in _fonts:
        text(s, 0, 0, size, "", w)   # loads the weight
    f, gs, cmap = _fonts[w]
    return sum(gs[cmap[ord(ch)]].width * size / f["head"].unitsPerEm - .012 * size for ch in s)


def tint(c, hue):
    return {**c, "accent": c.get(hue, c["accent"])}


def save(name, W, H, title, make, crop=None):
    x, y, w, h = crop or (0, 0, W, H)
    for theme, c in THEMES.items():
        css, body = make(c)
        css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}" role="img" '
               f'aria-label="{title}"><title>{title}</title><style>{css}</style>{body}</svg>')
        with open(os.path.join(OUT, f"{name}-{theme}.svg"), "w") as fh:
            fh.write(svg)
    print(f"{name:12}{len(svg) / 1024:5.0f} KB")


# ------------------------------------------------ header: a day in dots
# The name breaks up into five drawings: write it, break it, fix it, ship it, go play.
def scenes(W, H):
    """Each scene is a drawing (one flat colour per part) plus how a dot at (x, y) moves during it."""
    def sheet(paint, turn=0, about=None):
        im = Image.new("P", (W, H), 0)
        paint(ImageDraw.Draw(im))
        return im.rotate(turn, center=about) if turn else im

    INK, BLUE, VIOLET, PINK, GREEN, ORANGE, GOLD, RED, DIM = range(1, 10)
    code = [(0, ((90, PINK), (150, BLUE))), (1, ((120, VIOLET), (70, ORANGE), (110, INK))), (2, ((80, BLUE), (190, GREEN))),
            (2, ((150, INK), (90, VIOLET))), (1, ((70, PINK), (130, BLUE))), (0, ((60, PINK),))]

    def laptop(d):
        d.rounded_rectangle((322, 6, 878, 316), 24, outline=INK, width=15)
        d.polygon([(290, 334), (910, 334), (960, 378), (240, 378)], fill=INK)
        for i, (tab, parts) in enumerate(code):
            x = 368 + tab * 40
            for w, col in parts:
                d.rounded_rectangle((x, 42 + i * 42, x + w, 64 + i * 42), 6, fill=col)
                x += w + 18

    def typing(x, y, col):
        if not (345 < x < 855 and 30 < y < 300):
            return (0, 0), (0, 0), (0, 0)
        i = min(5, max(0, int((y - 33) // 42)))
        back = (368 + code[i][0] * 40 - x, 0)
        return back, (0, 0) if i < 3 else back, (0, 0)

    def bug(d):
        for sx, lean in ((500, -60), (590, 0), (680, 60)):
            for s in (-1, 1):
                d.line([(sx, 195 + s * 80), (sx + lean * .6, 195 + s * 130), (sx + lean * 1.3 + 20, 195 + s * 180)], fill=INK, width=17, joint="curve")
        for s in (-1, 1):
            d.line([(790, 195 + s * 25), (840, 195 + s * 75), (885, 195 + s * 85)], fill=INK, width=14, joint="curve")
        d.ellipse((725, 135, 835, 255), fill=INK)
        d.ellipse((410, 88, 765, 302), fill=RED)
        d.line([(410, 195), (765, 195)], fill=0, width=13)
        for x, y, q in ((495, 145, 20), (590, 130, 23), (675, 150, 18)):
            for yy in (y, 390 - y):
                d.ellipse((x - q, yy - q, x + q, yy + q), fill=INK)

    def crawl(x, y, col):
        reach = (abs(y - 195) - 80) / 100
        near = min(range(3), key=lambda k: abs((500, 590, 680)[k] + ((-60, 0, 60)[k] * 1.3 + 20) * reach - x))
        leg = 0 if col != INK or (x > 727 and abs(y - 195) < 95) or ((x - 587) / 178) ** 2 + ((y - 195) / 107) ** 2 < 1 else (18 if (near + (y > 195)) % 2 else -18)
        return (-130, 0), (-45 + leg, 0), (45 - leg, 0)

    def tick(d):
        d.ellipse((415, 10, 785, 380), outline=GREEN, width=30)
        d.line([(510, 200), (577, 265), (700, 135)], fill=GREEN, width=46, joint="curve")

    def pop(x, y, col):
        if col == DIM:
            return (0, 0), (0, 0), (0, 0)
        return (0, 0), ((x - 600) * .06, (y - 195) * .03), (0, 0)

    def rocket(d):
        d.polygon([(455, 130), (370, 35), (500, 35), (600, 125)], fill=VIOLET)
        d.polygon([(455, 260), (370, 355), (500, 355), (600, 265)], fill=VIOLET)
        d.ellipse((400, 110, 940, 280), fill=INK)
        d.rectangle((395, 100, 450, 290), fill=0)
        for x in range(785, 941):    # nose cone, a thin seam behind it
            h = 85 * math.sqrt(max(0, 1 - ((x - 670) / 270) ** 2))
            d.line([(x, 195 - h), (x, 195 + h)], fill=0 if x < 798 else VIOLET)
        d.ellipse((620, 150, 710, 240), fill=BLUE)
        d.polygon([(440, 140), (440, 250), (215, 195)], fill=ORANGE)
        d.polygon([(440, 168), (440, 222), (320, 195)], fill=GOLD)

    def fly(x, y, col):
        if col == DIM:      # stars stream past
            return (90, 0), (0, 0), (-90, 0)
        if col in (ORANGE, GOLD):
            k = (440 - x) * .35
            return (-60 + k, 0), (-k, 0), (50 + k * .6, 0)
        return (-60, 0), (0, 0), (50, 0)

    def badminton(d):
        for q in range(-3, 4):    # strings, frame, handle
            d.line([(330 + q * 34, 20), (330 + q * 34, 250)], fill=BLUE, width=9)
            d.line([(215, 135 + q * 34), (445, 135 + q * 34)], fill=BLUE, width=9)
        d.ellipse((168, -28, 492, 298), outline=0, width=46)
        d.ellipse((208, 8, 452, 262), outline=INK, width=19)
        d.line([(330, 262), (330, 330)], fill=INK, width=17)
        d.line([(330, 320), (330, 386)], fill=ORANGE, width=30)
        for q in range(-3, 4):    # shuttlecock: feathers fan out behind the cork
            d.line([(900, 170 + q * 9), (735, 170 + q * 31)], fill=INK, width=13)
        d.line([(845, 118), (845, 222)], fill=GREEN, width=14)
        d.line([(785, 92), (785, 248)], fill=GREEN, width=14)
        d.pieslice((860, 125, 970, 215), -90, 90, fill=GOLD)
        d.rectangle((895, 125, 916, 215), fill=RED)

    def smash(x, y, col):
        if x < 640 or col == DIM:
            return (0, 0), (0, 0), (0, 0)
        return (-215, 25), (0, -8), (130, 45)

    return [(sheet(laptop), typing), (sheet(bug), crawl), (sheet(tick), pop), (sheet(rocket), fly), (sheet(badminton), smash)]


def header():
    W, H, T, pitch, rows = 1200, 390, 40, 11, 14
    f = ImageFont.truetype(FONT, 403)
    f.set_variation_by_axes([700])
    im = Image.new("L", (W, H))
    l, t, r, b = f.getbbox("yuvraj")
    ImageDraw.Draw(im).text((-l, (H - b - t) / 2), "yuvraj", fill=255, font=f)

    def grid(im, pitch, on):
        out, j = [], 0
        while (y := pitch / 2 + j * pitch * .866) < H:
            for i in range(int(W / pitch)):
                x = i * pitch + (pitch / 2 if j % 2 else 0)
                if on(im.getpixel((int(x), int(y)))):
                    out.append((x, y, im.getpixel((int(x), int(y)))))
            j += 1
        return out

    order = lambda pts: [p for c in range(0, len(pts), rows) for p in sorted(sorted(pts)[c:c + rows], key=lambda p: p[1])]
    name = order(grid(im, pitch, lambda v: v > 127))
    N, cols = len(name), math.ceil(len(name) / rows)

    drawn = []
    for move_id, (sheet, move) in enumerate(scenes(W, H)):
        q = 8.8
        while len(pts := grid(sheet, q, bool)) > N:
            q += .1
        # spare dots become a faint, even scatter around the drawing
        spare, k = N - len(pts), 0
        while spare:
            k += 1
            x, y = 8 + (k * .7548776662 % 1) * (W - 16), 8 + (k * .5698402910 % 1) * (H - 16)
            if move_id == 0 and 322 < x < 878 and y < 330:    # keep the laptop screen clean
                continue
            if not any(sheet.getpixel((min(W - 1, max(0, int(x + dx))), min(H - 1, max(0, int(y + dy))))) for dx in (-22, 0, 22) for dy in (-22, 0, 22)) or k > 60000:
                pts.append((x, y, 9))
                spare -= 1
        drawn.append([(x, y, col, move(x, y, col)) for x, y, col in order(pts)])

    def wave(col, row, ph):
        x = 12 + (W - 24) * col / (cols - 1)
        a = x / W * math.tau
        return x, H / 2 + (row - rows / 2 + .5) * (16 + 6 * math.sin(a * .9 + ph)) + 40 * math.sin(a * 1.4 + ph + row * .16)

    dots = []
    for n, (x, y, _) in enumerate(name):
        v = "".join(f"--{k}:translate({wx - x:.0f}px,{wy - y:.0f}px);" for k, (wx, wy) in zip("abc", (wave(n // rows, n % rows, p) for p in (-.9, 0, .9))))
        for i, scene in enumerate(drawn):
            sx, sy, col, offs = scene[n]
            for k, (dx, dy) in enumerate(offs):
                if k and offs[k] == offs[k - 1]:
                    v += f"--{'pqrst'[i]}{k}:var(--{'pqrst'[i]}{k - 1});"
                else:
                    v += f"--{'pqrst'[i]}{k}:translate({sx + dx - x:.0f}px,{sy + dy - y:.0f}px);"
            v += f"--k{i}:var(--h{col});"
        ring = int(math.hypot(x - W / 2, (y - H / 2) * 1.6) / 45)
        dots.append(f'<circle class="x{int(x / W * 24)} r{ring}" cx="{x:.0f}" cy="{y:.0f}" r="3.7" style="{v}--o:{.25 + .55 * (n % rows) / rows:.2f}"/>')

    def make(c):
        hues = (c["ink"], c["accent"], c["violet"], c["pink"], c["green"], c["orange"], c["gold"], c["red"], c["line"])
        L, E = "animation-timing-function:linear", "animation-timing-function:cubic-bezier(.6,0,.2,1)"
        ink = f"fill:{c['ink']}"
        fr = (f"0%{{transform:var(--b);opacity:var(--o);{ink};{L}}}4%{{transform:var(--c);opacity:var(--o);{ink};{E}}}10%{{transform:none;opacity:1;{ink}}}"
              f"13%{{fill:{c['accent']}}}15%{{fill:{c['violet']}}}17%{{fill:{c['pink']}}}20%{{{ink}}}23%{{transform:none;opacity:1;{ink};{E}}}")
        for i, k in enumerate("pqrst"):
            t = 23 + i * 13.4
            col = f"opacity:1;fill:var(--k{i})"
            fr += (f"{t + 3.6:.1f}%{{transform:var(--{k}0);{col};animation-timing-function:ease-in-out}}{t + 7:.1f}%{{transform:var(--{k}1);{col};animation-timing-function:ease-in-out}}"
                   f"{t + 10.4:.1f}%{{transform:var(--{k}2);{col}}}{t + 13.4:.1f}%{{transform:var(--{k}2);{col};{E}}}")
        fr += f"95%{{transform:var(--a);opacity:var(--o);{ink};{L}}}100%{{transform:var(--b);opacity:var(--o);{ink}}}"
        css = ("svg{" + "".join(f"--h{i + 1}:{h};" for i, h in enumerate(hues)) + "}"
               f"circle{{fill:{c['ink']};animation:day {T}s infinite both,ripple 3.2s ease-in-out infinite;animation-delay:calc(var(--x)*30ms - 1.8s),calc(var(--r)*170ms - 9s)}}"
               f"@keyframes day{{{fr}}}@keyframes ripple{{0%,100%{{r:3.9px}}50%{{r:2.9px}}}}")
        css += "".join(f".x{i}{{--x:{i}}}" for i in range(24)) + "".join(f".r{i}{{--r:{i}}}" for i in range(17))
        return css, "".join(dots)
    save("header", W, H, "yuvraj. The dots turn into code on a laptop, a bug, a green tick, a rocket and a badminton racket.", make)


# ------------------------------------------------ isometric pieces, shared with live.py
def shade(col, k):
    return "#" + "".join(f"{round(int(col[i:i + 2], 16) * k):02X}" for i in (1, 3, 5))


def prism(x, y, a, h, col, cls="", style=""):
    """Isometric box. (x, y) is the top corner of its footprint. Sides are skewed
    rects so they can grow with scaleY while the lid rides up with translateY."""
    s = f' style="{style}--h:{h:.1f}px"'
    k = f' class="{cls} side"' if cls else ""
    t = f' class="{cls} lid"' if cls else ""
    b = a / 2
    return (f'<g{s}><g transform="translate({x - a:.1f} {y + b:.1f}) skewY(26.565)"><rect{k} y="{-h:.1f}" width="{a:.1f}" height="{h:.1f}" fill="{shade(col, .78)}"/></g>'
            f'<g transform="translate({x:.1f} {y + a:.1f}) skewY(-26.565)"><rect{k} y="{-h:.1f}" width="{a:.1f}" height="{h:.1f}" fill="{shade(col, .58)}"/></g>'
            f'<path{t} d="M{x:.1f} {y - h:.1f}l{a:.1f} {b:.1f}l{-a:.1f} {b:.1f}l{-a:.1f} {-b:.1f}Z" fill="{col}"/></g>')


def tile(x, y, a, g=.88):
    p, q = a * g, a * g / 2
    return f"M{x:.1f} {y + a / 2 - q:.1f}l{p:.1f} {q:.1f}l{-p:.1f} {q:.1f}l{-p:.1f} {-q:.1f}Z"


# ------------------------------------------------ work: one question dropped into a space of memories
# (who, colour, question, memories in the order vector search finds them, the one the judge picks, answer). Made-up examples.
ASKS = [("Claude", "orange", "When is my next match?", ["Booked court 3 last week", "Likes early matches", "Final is Saturday at 6", "Racket restrung in May"], 2, "Saturday at 6."),
        ("ChatGPT", "green", "Which database did we pick?", ["Compared it with MongoDB", "Backups run every night", "Redis is only the cache", "Picked Postgres for the app"], 3, "Postgres, for the app."),
        ("Cursor", "violet", "How do I like my tests?", ["CI runs on every push", "Write tests first, no mocks", "Prefers short functions", "Tests live next to the code"], 1, "Tests first, no mocks.")]


def system(phone):
    P = 12   # seconds per question
    W, H = (440, 700) if phone else (860, 590)
    cx, cy, rx, ry = (214, 262, 262, 142) if phone else (262, 288, 325, 180)
    lx, ly, lead = (8, 480, 36) if phone else (572, 222, 44)          # the shortlist
    ax, ay = (1, 88) if phone else (565, 54)                           # the answer
    gate = (cx, 126 if phone else 104)
    fs = 19 if phone else 20
    rnd = random.Random(7)
    rnd2 = random.Random(3)

    # memories: five topics as clusters in 3D, plus loose ones around them
    turn = math.tau / 3
    hubs = [(math.pi / 2 - i * turn + .25, (-.1, .15, 0)[i], .62) for i in range(3)] + [(.35, .5, .6), (3.4, -.5, .55)]

    def place(p, a):
        """Turn a point by a, then look at it from slightly above. Returns x, y, nearness 0 to 1."""
        x, y, z = p
        x, z = x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)
        k = 1 / (1.35 - .35 * z)
        return cx + rx * x * k, cy + ry * (y * .8 + z * .5) * k, (z + 1) / 2

    pts = []
    for i in range(200 if phone else 300):
        v, a = 1 - 2 * (i + .5) / (200 if phone else 300), i * 2.39996
        q, r = math.sqrt(max(0, 1 - v * v)), .72 + .28 * rnd.random()
        pts.append(((q * math.cos(a) * r, v * r, q * math.sin(a) * r), None))
    for h, (a, y, r) in enumerate(hubs):
        for _ in range(50 if phone else 72):
            g = [rnd.gauss(0, .13) for _ in range(3)]
            pts.append(((r * math.cos(a) + g[0], y + g[1] * 1.3, r * math.sin(a) + g[2]), h))
    near = [[(.16, -.26, .05), (-.2, -.16, .02), (.2, .2, 0), (-.13, .27, .03)] for _ in ASKS]

    def make(c):
        css, b, count = "", "", 0

        def anim(i, frames, ease="linear"):
            """Keyframes for question i, given as (percent of its 12 seconds, declarations)."""
            nonlocal css, count
            count += 1
            at = [(max(0, (i + u / 100) / 3 * 100), d) for u, d in frames]
            css += (f".a{count}{{animation:a{count} {3 * P}s {ease} infinite both}}@keyframes a{count}{{0%{{{at[0][1]}}}" + "".join(f"{t:.2f}%{{{d}}}" for t, d in at) + f"100%{{{at[-1][1]}}}}}")
            return f"a{count}"

        def fade(i, a, z=96, dim=1):
            return anim(i, [(a, "opacity:0"), (a + 3, f"opacity:{dim}"), (z, f"opacity:{dim}"), (z + 3, "opacity:0")])

        G = "animation-timing-function:cubic-bezier(.5,0,.2,1)"
        still = lambda i: f'opacity="{int(i == 0)}"'
        hue = (c["orange"], c["green"], c["violet"], c["accent"], c["pink"])

        # the space of memories: turns a third of the way round for each question, then holds
        fr = ""
        for q in range(3):
            fr += (f"{q * 33.333 + 5.5:.2f}%,{q * 33.333 + 30:.2f}%{{transform:var(--p{2 * q});opacity:var(--o{2 * q});animation-timing-function:cubic-bezier(.5,0,.8,.6)}}"
                   f"{q * 33.333 + 34.4:.2f}%{{transform:var(--p{2 * q + 1});opacity:var(--o{2 * q + 1});animation-timing-function:cubic-bezier(.2,.4,.5,1)}}" if q < 2 else
                   f"72.17%,96.67%{{transform:var(--p4);opacity:var(--o4);animation-timing-function:cubic-bezier(.5,0,.8,.6)}}100%{{transform:var(--p5);opacity:var(--o5)}}")
        css += f".m{{animation:m {3 * P}s infinite both}}@keyframes m{{0%{{transform:var(--p5);opacity:var(--o5);animation-timing-function:cubic-bezier(.2,.4,.5,1)}}{fr}}}"
        for tilt in (-24, 18):   # two faint orbits hold the cloud together
            b += f'<ellipse cx="{cx}" cy="{cy}" rx="{rx * .78:.0f}" ry="{ry * .42:.0f}" fill="none" stroke="{c["line"]}" stroke-opacity=".6" transform="rotate({tilt} {cx} {cy})"/>'
        for p, h in pts:
            spots = [place(p, k * turn / 2) for k in range(6)]
            v = "".join(f"--p{k}:translate({x - spots[0][0]:.0f}px,{y - spots[0][1]:.0f}px);--o{k}:{(.16 if h is None else .3) + (.34 if h is None else .7) * n ** 1.5:.2f};" for k, (x, y, n) in enumerate(spots) if k)
            x, y, n = spots[0]
            o = (.16 if h is None else .3) + (.34 if h is None else .7) * n ** 1.5
            v += f"--p0:none;--o0:{o:.2f}"
            b += f'<circle class="m" cx="{x:.0f}" cy="{y:.0f}" r="{(1.9 if h is None else 1.7 + rnd2.random() * 2.3) * (.85 if phone else 1):.1f}" fill="{c["muted"] if h is None else hue[h]}" opacity="{o:.2f}" style="{v}"/>'

        # new memories keep arriving
        sx, sy, ex, ey = (6, 384, 78, 318) if phone else (4, 456, 92, 372)
        css += f".n{{animation:n 4.5s linear infinite both}}@keyframes n{{0%{{transform:none;opacity:0}}15%,75%{{opacity:1}}100%{{transform:translate({ex - sx}px,{ey - sy}px);opacity:0}}}}"
        for q, col in enumerate((c["accent"], c["pink"], c["gold"])):
            b += f'<circle class="n" style="animation-delay:{-q * 1.5}s" cx="{sx}" cy="{sy}" r="3.5" fill="{col}"/>'
        b += text("New memories", 0, sy + 26, 16 if phone else 17, c["muted"])
        my = cy + (158 if phone else 186)
        b += text("Memory", cx + (34 if phone else 30), my, fs, c["ink"], 600, "middle")
        b += text("PostgreSQL, Redis, ChromaDB, Neo4j", cx + (34 if phone else 30), my + 23, 15 if phone else 16, c["muted"], anchor="middle")

        # the MCP server is the way in
        gx, gy = gate
        ring = lambda col, extra="": f'<ellipse cx="{gx}" cy="{gy}" rx="34" ry="10" fill="none" stroke="{col}" stroke-width="3" {extra}/>'
        b += ring(c["past"]) + text("MCP server", gx + 46, gy + 6, fs - 2, c["ink"], 500)

        for k in range(4):
            b += f'<circle cx="{lx}" cy="{ly + k * lead}" r="5" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="2"/>'
        for i, (who, tone, ask, notes, best, answer) in enumerate(ASKS):
            col = c[tone]
            # the question, word by word
            b += f'<g class="{fade(i, 1)}" {still(i)}><circle cx="7" cy="14" r="6" fill="{col}"/>{text(who, 22, 20, fs - 2, c["muted"])}</g>'
            x, size = 0, 25 if phone else 28
            words = ask.split(" ")
            for q, w in enumerate(words):
                b += f'<g class="{fade(i, 3 + q * 2.2)}" {still(i)}>{text(w, x, 54, size, c["ink"], 600)}</g>'
                x += width(w + " ", size, 600)
            # it falls through the gate and lands among the memories
            a, y, r = hubs[i]
            hub = (r * math.cos(a), y, r * math.sin(a))
            qx, qy, _ = place(hub, i * turn)
            spots = [(qx + dx * rx * .72, qy + dy * ry * .85) for dx, dy, _ in near[i]]
            b += f'<g class="{anim(i, [(18, "opacity:0"), (20, "opacity:1"), (25, "opacity:1"), (30, "opacity:0")])}" opacity="0">{ring(col)}</g>'
            for q, (rad, o) in enumerate(((4, .25), (5.5, .5), (8, 1))):
                lag = (2 - q) * .7
                mv = anim(i, [(15 + lag, f"transform:translate({40 - qx:.0f}px,{66 - qy:.0f}px);opacity:0;{G}"), (20.5 + lag, f"transform:translate({gx - qx:.0f}px,{gy - qy:.0f}px);opacity:1;{G}"),
                              (27 + lag, "transform:none;opacity:1"), (30, f"opacity:{int(q == 2)};transform:none"), (52, f"opacity:{int(q == 2)};transform:none"), (56, "opacity:0;transform:none")])
                b += f'<circle class="{mv}" opacity="{o if i == 0 and q == 2 else 0}" cx="{qx:.0f}" cy="{qy:.0f}" r="{rad}" fill="{col}"/>'
            # the search spreads out and reaches the closest ones
            for q in range(2):
                b += (f'<g style="transform-origin:{qx:.0f}px {qy:.0f}px" class="{anim(i, [(27 + q * 4, "transform:scale(.05);opacity:0"), (28 + q * 4, "transform:scale(.1);opacity:1"), (39 + q * 4, "transform:none;opacity:.55"), (50, "transform:none;opacity:0")], "ease-out")}" opacity="{.5 if i == 0 and q == 0 else 0}">'
                      f'<ellipse cx="{qx:.0f}" cy="{qy:.0f}" rx="{rx * .3:.0f}" ry="{ry * .38:.0f}" fill="{col}" fill-opacity=".08" stroke="{col}" stroke-width="1.5"/></g>')
            order = [best] + [k for k in range(4) if k != best]
            for k, (hx, hy) in enumerate(spots):
                t = 32 + k * 1.6
                b += f'<g class="{anim(i, [(t, "opacity:0"), (t + 2, "opacity:1"), (50, "opacity:1"), (54, "opacity:0")])}" {still(i)}><path d="M{qx:.0f} {qy:.0f}L{hx:.0f} {hy:.0f}" stroke="{col}" stroke-width="1.5"/><circle cx="{hx:.0f}" cy="{hy:.0f}" r="5" fill="{col}"/></g>'
                # each one flies out as a note, then the judge re-sorts them
                y0, y1 = ly + k * lead, ly + order.index(k) * lead
                f0 = 41 + k * 1.8
                top = k == best
                fly = anim(i, [(f0, f"transform:translate({hx - lx:.0f}px,{hy - y1:.0f}px);opacity:0"), (f0 + .5, f"transform:translate({hx - lx:.0f}px,{hy - y1:.0f}px);opacity:1;{G}"),
                               (f0 + 7, f"transform:translate(0px,{y0 - y1}px);opacity:1"), (59, f"transform:translate(0px,{y0 - y1}px);opacity:1;{G}"), (66, "transform:none;opacity:1"),
                               (70, f"transform:none;opacity:{1 if top else .4}"), (96, f"transform:none;opacity:{1 if top else .4}"), (99, "transform:none;opacity:0")])
                b += f'<g class="{fly}" opacity="{(1 if top else .4) if i == 0 else 0}"><circle cx="{lx}" cy="{y1}" r="6" fill="{col}"/><g class="{fade(i, f0 + 6)}">{text(notes[k], lx + 20, y1 + 6, fs, c["ink"])}'
                if top:
                    b += f'<g class="{fade(i, 65)}">{text(notes[k], lx + 20, y1 + 6, fs, col)}</g>'
                b += "</g></g>"
            # and the best one goes back as the answer
            ty = ly
            up = anim(i, [(71, f"transform:translate({lx - ax - 7}px,{ty - ay + 6}px);opacity:0"), (71.5, f"transform:translate({lx - ax - 7}px,{ty - ay + 6}px);opacity:1;{G}"), (78, "transform:none;opacity:1"), (96, "transform:none;opacity:1"), (99, "transform:none;opacity:0")])
            b += f'<circle class="{up}" {still(i)} cx="{ax + 7}" cy="{ay - 6}" r="6" fill="{col}"/>'
            x = ax + 27
            for q, w in enumerate(answer.split(" ")):
                b += f'<g class="{fade(i, 77 + q * 1.6)}" {still(i)}>{text(w, x, ay, 22 if phone else 24, c["ink"], 600)}</g>'
                x += width(w + " ", 22 if phone else 24, 600)

        # the story, one line per step
        steps = [(0, 17, None), (17, 28, "The MCP server checks who's asking"), (28, 54, "Retrieval pulls the memories that look close"),
                 (54, 71, "A judge reads them and puts the best first"), (71, 100, "The right memory goes back as the answer")]
        gap, size = 8, 19 if phone else 23
        sw = (W - 4 - gap * 4) / 5
        rounds = lambda name, frames: f".{name}{{animation:{name} {P}s linear infinite both}}@keyframes {name}{{{frames}}}"
        for i, (t0, t1, s) in enumerate(steps):
            x = 2 + i * (sw + gap)
            b += f'<rect x="{x:.1f}" y="{H - 10}" width="{sw:.1f}" height="4" rx="2" fill="{c["line"]}"/>'
            css += rounds(f"f{i}", f"0%{{transform:scaleX(0)}}{max(t0, .01)}%{{transform:scaleX(0)}}{t1 - .1}%,99.9%{{transform:none}}100%{{transform:scaleX(0)}}") + f".f{i}{{transform-origin:{x:.1f}px 0}}"
            b += f'<rect class="f{i}" x="{x:.1f}" y="{H - 10}" width="{sw:.1f}" height="4" rx="2" fill="{c["accent"]}"/>'
            if s:
                css += rounds(f"g{i}", f"0%,{t0}%{{opacity:0}}{t0 + 1.5}%,{t1 - 1.5}%{{opacity:1}}{t1}%,100%{{opacity:0}}")
                b += f'<g class="g{i}" opacity="{int(i == 4)}">{text(s, 2, H - 28, size, c["ink"], 500)}</g>'
            else:
                for q, (who, *_) in enumerate(ASKS):
                    b += f'<g class="{anim(q, [(.5, "opacity:0"), (2, "opacity:1"), (15.5, "opacity:1"), (17, "opacity:0")])}" opacity="0">{text(f"{who} asks a question", 2, H - 28, size, c["ink"], 500)}</g>'
        return css, b
    save("system-phone" if phone else "system", W, H,
         "A question from Claude, ChatGPT or Cursor goes through an MCP server and lands in a 3D space of memories kept in PostgreSQL, Redis, ChromaDB and Neo4j. "
         "The closest memories fly out, an LLM judge puts the best one first, and it goes back as the answer.", make)


# ------------------------------------------------ before and after, as columns
def metrics(phone):
    W, H, a, tall, T = (440, 384, 21, 150, 16) if phone else (860, 372, 30, 170, 16)
    data = [("Follow-up accuracy", 13, 96, "{:.0f}%", 1), ("Right memory found", 45, 53, "{:.0f}%", 1), ("Ranking, nDCG@5", 57, 64, "{:.2f}", .01)]

    def column(x, y, h, col, cls=""):
        """Isometric column standing on (x, y), the front corner of its base."""
        dark = lambda k: "#" + "".join(f"{round(int(col[i:i + 2], 16) * k):02X}" for i in (1, 3, 5))
        s, l = (f' class="m {cls}s"', f' class="m {cls}l"') if cls else ("", "")
        return (f'<g transform="translate({x - a} {y - a / 2}) skewY(26.565)"><rect{s} y="{-h:.1f}" width="{a}" height="{h:.1f}" fill="{dark(.78)}"/></g>'
                f'<g transform="translate({x} {y}) skewY(-26.565)"><rect{s} y="{-h:.1f}" width="{a}" height="{h:.1f}" fill="{dark(.58)}"/></g>'
                f'<path{l} d="M{x} {y - h:.1f}l{a} {-a / 2}l{-a} {-a / 2}l{-a} {a / 2}Z" fill="{col}"/>')

    def make(c):
        css, b = f".m{{animation:{T}s infinite both}}", ""
        b += text("Before and after my retrieval rebuild", 0, 28, 21 if phone else 24, c["ink"], 600)
        base, gw = H - (124 if phone else 90), W / 3
        for i, (s, lo, hi, fmt, k) in enumerate(data):
            hue = c[("accent", "violet", "green")[i]]
            x0 = gw * (i + .5) - a - (7 if phone else 13)
            x1 = x0 + a * 2 + (14 if phone else 26)
            hl, hh = tall * lo / 100, tall * hi / 100
            t0, t1 = 2 + i * 2, 14 + i * 2
            E = "animation-timing-function:cubic-bezier(.5,0,.15,1)"
            css += (f".v{i}s{{animation-name:v{i}s}}@keyframes v{i}s{{0%,{t0}%{{transform:scaleY({lo / hi:.3f});{E}}}{t1}%,96%{{transform:none;{E}}}100%{{transform:scaleY({lo / hi:.3f})}}}}"
                    f".v{i}l{{animation-name:v{i}l}}@keyframes v{i}l{{0%,{t0}%{{transform:translateY({hh - hl:.1f}px);{E}}}{t1}%,96%{{transform:none;{E}}}100%{{transform:translateY({hh - hl:.1f}px)}}}}")
            b += column(x0, base, hl, c["past"]) + column(x1, base, hh, hue, f"v{i}")
            b += text(fmt.format(lo * k), x0, base - hl - a - 10, 20, c["muted"], 500, "middle")
            shown, frames = None, []
            for q in range(17):
                label = fmt.format((lo + (hi - lo) * (1 - (1 - q / 16) ** 3)) * k)
                if label != shown:
                    frames.append((t0 + 2 + (t1 - t0 - 4) * q / 16, label))
                    shown = label
            b += f'<g class="m v{i}l">'
            for q, (t, label) in enumerate(frames):
                last, n = q + 1 == len(frames), f"n{i}_{q}"
                end = 97 if last else frames[q + 1][0]
                fr = (f"0%{{opacity:1}}{end:.1f}%{{opacity:0}}97%,100%{{opacity:1}}" if q == 0 else f"0%{{opacity:0}}{t:.1f}%{{opacity:1}}{end:.1f}%,100%{{opacity:0}}")
                css += f".{n}{{opacity:{int(last)};animation-name:{n};animation-timing-function:step-end}}@keyframes {n}{{{fr}}}"
                b += f'<g class="m {n}">{text(label, x1, base - hh - a - 10, 26 if phone else 30, c["ink"], 600, "middle")}</g>'
            b += "</g>"
            words = s.split(" ") if phone else [s]
            if phone:
                words = [" ".join(words[:-1]), words[-1]]
            for q, ln in enumerate(words):
                b += text(ln, (x0 + x1) / 2, base + 52 + q * 22, 18 if phone else 21, c["ink"], 400, "middle")
            gain = f"+{hi - lo} pts" if k == 1 else f"+{(hi - lo) * k:.2f}"
            b += text(gain, (x0 + x1) / 2, base + (100 if phone else 80), 19 if phone else 22, hue, 600, "middle")
            if i == 0:
                b += text("before", x0, base + 24, 17, c["muted"], anchor="middle") + text("after", x1, base + 24, 17, c["muted"], anchor="middle")
        return css, b
    save("metrics-phone" if phone else "metrics", W, H,
         "Before and after my retrieval rebuild. Follow-up accuracy: 13% to 96%. Right memory found: 45% to 53%. nDCG@5: 0.57 to 0.64.", make)


# ------------------------------------------------ logos, badges and the stack
# scripts/icons.json holds the paths, from simpleicons.org (CC0).
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons.json")) as fh:
    ICONS = json.load(fh)
ICON_FOR = {"Next.js": "nextdotjs", "Node.js": "nodedotjs", "scikit-learn": "scikitlearn", "MCP": "modelcontextprotocol", "Tailwind": "tailwindcss"}


def logo(name, x, y, size, extra=""):
    """Tech logo in a size x size box whose top left is (x, y)."""
    if name == "SQL":   # a language, not a product, so a plain database
        return (f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})"><g {extra}><path d="M12 1C6 1 2 2.8 2 5v14c0 2.200 4 4 10 4s10-1.800 10-4V5c0-2.200-4-4-10-4Zm0 2.200c5 0 7.800 1.300 7.800 1.800S17 6.800 12 6.800 4.200 5.500 4.200 5 7 3.200 12 3.200Z"/></g></g>')
    back = {"JavaScript": "#1F2328", "TypeScript": "#FFFFFF"}.get(name)   # the letters are cut out of the tile
    back = f'<path fill="{back}" d="M1 1H23V23H1Z"/>' if back else ""
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})"><g {extra}>{back}<path d="{ICONS[ICON_FOR.get(name, name.lower())]}"/></g></g>'


BRAND = {"Python": "#3776AB", "TypeScript": "#3178C6", "JavaScript": "#F7DF1E", "Dart": "#0175C2", "PostgreSQL": "#4169E1", "Redis": "#FF4438", "Neo4j": "#4581C3",
         "MongoDB": "#47A248", "Supabase": "#3FCF8E", "SQLite": "#0F80CC", "React": "#61DAFB", "Node.js": "#5FA04E", "Flutter": "#02569B", "Tailwind": "#06B6D4",
         "Docker": "#2496ED", "Git": "#F03C2E", "PyTorch": "#EE4C2C", "scikit-learn": "#F7931E", "pandas": "#E70488", "NumPy": "#4DABCF", "Razorpay": "#3395FF", "WhatsApp": "#25D366"}


def brand(name, c):
    """Brand colour, nudged until it reads on this theme. Black logos use the text colour."""
    def lum(col):
        v = [int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    if name == "JavaScript":   # yellow tile, dark letters, on either theme
        return BRAND[name]
    col, bg = BRAND.get(name, c["ink"]), lum(c["bg"])
    goal = 255 if bg < .5 else 0
    for _ in range(20):
        hi, lo = max(lum(col), bg), min(lum(col), bg)
        if (hi + .05) / (lo + .05) >= 3:
            break
        col = "#" + "".join(f"{round(int(col[i:i + 2], 16) * .9 + goal * .1):02X}" for i in (1, 3, 5))
    return col


def tech(names, x, y, size, c, right=False):
    """A row of logos, tops at y. With right=True, x is the right edge. """
    gap = size * .7
    x = x - len(names) * size - (len(names) - 1) * gap if right else x
    return "".join(logo(n, x + i * (size + gap), y, size, f'fill="{brand(n, c)}"') for i, n in enumerate(names))


def badges(phone):
    items = [("trophy", "Runner-up, Smart India Hackathon 2024"), ("cap", "CS (AI/ML), class of 2028"), ("code", "Google Big Code qualifier")]
    art = {"trophy": '<path d="M-5 -8H5V-2A5 5 0 0 1 -5 -2ZM-5 -6H-9V-4A4 4 0 0 0 -4.600 -.5M5 -6H9V-4A4 4 0 0 1 4.600 -.5M0 3V7M-4 8H4"/>',
           "cap": '<path d="M0 -7L11 -2L0 3L-11 -2ZM-6 .5V5C-3 8 3 8 6 5V.5M11 -2V4"/>', "code": '<path d="M-5 -6L-11 0L-5 6M5 -6L11 0L5 6M2 -8L-2 8"/>'}
    size, h, W = (18, 30, 440) if phone else (17, 30, 860)
    spots, x, y = [], 0, 3
    for k, s in items:
        w = 32 + width(s, size)
        if x + w > W:
            x, y = 0, y + h + 4
        spots.append((k, s, x, y, w))
        x += w + 28
    H = y + h + 5

    def make(c):
        css, b = "", ""
        for i, (k, s, x, y, w) in enumerate(spots):
            css += f".b{i}{{stroke-dasharray:1;animation:b 9s {i * .5}s infinite both}}"
            col = c[("gold", "violet", "green")[i]] if c["bg"] != "#FFFFFF" else c[("orange", "violet", "green")[i]]
            b += (f'<g transform="translate({x + 11:.1f} {y + h / 2}) scale(.88)" fill="none" stroke="{col}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
                  + art[k].replace("<path", f'<path class="b{i}" pathLength="1"') + "</g>" + text(s, x + 30, y + h / 2 + size * .34, size, c["ink"]))
        return css + "@keyframes b{0%{stroke-dashoffset:1}18%,100%{stroke-dashoffset:0}}", b
    save("badges-phone" if phone else "badges", W, math.ceil(H), ". ".join(s for _, s in items) + ".", make)


STACK = [("Languages", ["Python", "TypeScript", "JavaScript", "Dart", "SQL"]), ("AI and ML", ["PyTorch", "scikit-learn", "MCP", "pandas", "NumPy"]),
         ("Data", ["PostgreSQL", "Redis", "Neo4j", "MongoDB", "Supabase"]), ("Apps", ["Next.js", "React", "Node.js", "Express", "Flutter"]),
         ("Shipping", ["Docker", "Git", "Vercel", "Render", "Tailwind"])]


def stack(phone):
    """Just the logos. Every so often a small ripple runs across them."""
    names = [n for _, group in STACK for n in group]
    per, size = (5, 40) if phone else (13, 36)
    W, lead = (440, 72) if phone else (860, 68)
    pad = 4    # room for the ripple
    step = (W - size - 2 * pad) / (per - 1)
    H = math.ceil(len(names) / per) * lead - lead + size + 18

    def make(c):
        css = ".s{transform-box:fill-box;transform-origin:center;animation:s 9s ease-in-out infinite both}@keyframes s{0%,8%,100%{transform:none}4%{transform:translateY(-4px) scale(1.12)}}"
        b = "".join(logo(n, pad + k % per * step, 10 + k // per * lead, size, f'class="s" style="animation-delay:{(k % per + k // per) * .11:.2f}s" fill="{brand(n, c)}"')
                    for k, n in enumerate(names))
        return css, b
    save("stack-phone" if phone else "stack", W, H, "Stack. " + " ".join(f"{l}: {', '.join(n)}." for l, n in STACK), make)


# ------------------------------------------------ wide project panels: the drawing is the data
ABOUT = {
    "dop-collect": "Syncs every account from the agent portal, shows who's due and packs collections into lists. In a free pilot with agents in Maharashtra.",
    "snackbag": "Browse snacks, drinks and noodles, fill a cart and pay with Razorpay. Past orders stay in your history.",
    "otpservice": "Sends codes straight through Meta's API, so no SMS gateway and no monthly fee. Five wrong tries kill a code.",
    "openbox": "Upload a project, share it with your team and edit it in the browser. Every commit keeps a diff of what changed.",
    "brobalance": "Add your friends, log who paid and see who owes what. On the web and as a Flutter app.",
}


def wrap(s, size, room):
    lines = [""]
    for w in s.split(" "):
        if lines[-1] and width(lines[-1] + " " + w, size) > room:
            lines.append("")
        lines[-1] = (lines[-1] + " " + w).strip()
    return lines


def panel(name, hue, title, line, stack, stats, art, phone):
    size, lead = (16.5, 24) if phone else (18, 26)
    about = wrap(ABOUT[name], size, 384 if phone else 660)
    dy = len(about) * lead + (8 if phone else 6)
    W, H = (440, 560 + dy) if phone else (860, 400 + dy)

    def make(c):
        c = tint(c, hue)
        css, a = art(c, phone)
        b = text(title, 28, 54, 28, c["ink"], 700) + text(line, 28, 86, 18.5 if phone else 21, c["ink"])
        b += "".join(text(l, 28, 116 + i * lead, size, c["muted"]) for i, l in enumerate(about))
        b += tech(stack.split(", "), 28, 102 + dy, 24, c) if phone else tech(stack.split(", "), W - 28, 28, 28, c, True)
        b += f'<g transform="translate(0 {dy})">{a}</g>'
        for i, (v, s) in enumerate(stats):
            x, y = (28 + i % 2 * 200, 448 + dy + i // 2 * 66) if phone else (28 + i * 208, H - 54)
            b += text(v, x, y, 26 if phone else 30, c["ink"], 600) + text(s, x, y + 25, 17, c["muted"])
        return css, b
    save(name + ("-phone" if phone else ""), W, H, f"{title}. {line}. {ABOUT[name]} " + ", ".join(f"{v} {s}" for v, s in stats) + f". {stack}.", make, (28, 24, W - 56, H - 12))


def dop(c, phone):
    """47 portal pages get read one by one, on a clock that ends at 90 seconds."""
    n, T, SYNC = 47, 14, 8.0
    x0, y0, dx, pw, ph = (30, 262, 7.1, 40, 78) if phone else (32, 250, 15.8, 74, 92)
    skew = 20
    css = (f".pg{{animation:pg {T}s cubic-bezier(.3,0,.3,1) infinite both}}@keyframes pg{{0%{{transform:none}}3%{{transform:translateY(-26px)}}7%,100%{{transform:none}}}}"
           f".ct{{animation:{T}s step-end infinite both}}")
    b = ""
    for i in range(n):
        x, d = x0 + i * dx, .4 + SYNC * i / n
        t = d / T * 100
        css += f".d{i}{{animation:d{i} {T}s linear infinite both}}@keyframes d{i}{{0%,{t:.2f}%{{opacity:0}}{t + 2:.2f}%,90%{{opacity:1}}93%,100%{{opacity:0}}}}"
        rows = "".join(f'<path d="M7 {14 + r * 13}H{pw - (10 if r % 2 else 18)}" stroke="{{0}}" stroke-width="3"/>' for r in range(5))
        page = lambda fill, edge, ink: f'<rect width="{pw}" height="{ph}" rx="4" fill="{fill}" stroke="{edge}" stroke-width="1.5"/>' + rows.format(ink)
        if i == 0:
            b += f'<defs><g id="p">{page(c["bg"], c["muted"], c["line"])}</g><g id="q">{page(c["accent"], c["bg"], c["bg"])}</g></defs>'
        b += (f'<g transform="translate({x:.1f} {y0 - ph}) skewY({-skew}) scale(.8 1)"><g class="pg" style="animation-delay:{d:.2f}s"><use href="#p"/>'
              f'<g class="d{i}"><use href="#q"/></g></g></g>')
    # counter
    marks = [(0, 0, 0)] + [((.4 + SYNC * (k + 1) / n) / T * 100, k + 1, round(90 * (k + 1) / n)) for k in range(n)]
    ty = y0 + (40 if phone else 44)
    for q, (t, page_, sec) in enumerate(marks):
        last = q == n
        end = 90 if last else marks[q + 1][0]
        first = "0%{opacity:1}" if q == 0 else f"0%{{opacity:0}}{t:.2f}%{{opacity:1}}"
        tail = "90%,100%{opacity:1}" if q == 0 else "100%{opacity:0}"
        css += f".q{q}{{opacity:{int(last)};animation-name:q{q}}}@keyframes q{q}{{{first}{end:.2f}%{{opacity:0}}{tail}}}"
        b += f'<g class="ct q{q}">{text(f"Portal page {page_} of {n}", 28, ty, 18, c["ink"], 500)}{text(f"{sec} s", 412 if phone else 832, ty, 18, c["accent"], 600, "end")}</g>'
    if phone:   # the list those collections get packed into
        b += text("Then it packs lists up to the ₹20,000 cap", 28, 340, 17, c["muted"])
        x, y, k, h = 28, 354, 19.2, 40
        for i, p in enumerate((5, 3, 3, 5, 4)):
            w = p * k
            css += f".b{i}{{animation:b{i} {T}s cubic-bezier(.5,0,.2,1) infinite both}}@keyframes b{i}{{0%,{60 + i * 4}%{{transform:translateY(-14px);opacity:0}}{64 + i * 4}%,97%{{transform:none;opacity:1}}100%{{opacity:0}}}}"
            b += f'<g class="b{i}"><rect x="{x + 1:.1f}" y="{y}" width="{w - 3:.1f}" height="{h}" rx="4" fill="{c["accent"] if i == 4 else "none"}" stroke="{c["accent"] if i == 4 else c["muted"]}" stroke-width="1.5"/>{text(f"{p},000", x + w / 2, y + 26, 16, c["bg"] if i == 4 else c["ink"], 500, "middle")}</g>'
            x += w
    return css, b


def snack(c, phone):
    """450 dots for 4,500 events, ten coins for the first ₹10,000."""
    T = 16
    cols, rows, gx, gy, g = (30, 15, 34, 156, 12.8) if phone else (50, 9, 34, 128, 12.1)
    gold = c["gold"]
    css = ".tw{animation:tw 5s ease-in-out infinite}@keyframes tw{50%{opacity:.5}}"
    b = ""
    for i in range(cols):
        dots = "".join(f'<circle cx="{gx + i * g:.1f}" cy="{gy + j * g:.1f}" r="{g * .33:.1f}"/>' for j in range(rows))
        t = 1 + 28 * i / cols
        css += f".e{i}{{animation:e{i} {T}s infinite both}}@keyframes e{i}{{0%,{t:.2f}%{{transform:translateX(-46px);opacity:0}}{t + 4:.2f}%,94%{{transform:none;opacity:1}}97%,100%{{transform:none;opacity:0}}}}"
        b += f'<g class="e{i}" fill="{c["accent"]}"><g class="tw" style="animation-delay:{-i * .1:.1f}s">{dots}</g></g>'
    bottom = gy + rows * g + 14
    b += text("Every dot is 10 events", 28, bottom + (6 if phone else 28), 17, c["muted"])
    # coins
    cx, base, rx, h = (366, 414, 34, 3.4) if phone else (764, 236, 46, 9)
    for k in range(10):
        y = base - k * (h + 1.5)
        t = 3 + k * 2.8
        css += (f".c{k}{{animation:c{k} {T}s infinite both}}@keyframes c{k}{{0%,{t:.1f}%{{transform:translateY(-40px);opacity:0;animation-timing-function:cubic-bezier(.5,0,.9,.6)}}{t + 3:.1f}%{{transform:none;opacity:1}}"
                f"{t + 4:.1f}%{{transform:translateY(-4px)}}{t + 5:.1f}%,94%{{transform:none;opacity:1}}97%,100%{{transform:none;opacity:0}}}}")
        b += (f'<g class="c{k}"><path d="M{cx - rx} {y:.1f}v{-h}h{2 * rx}v{h}a{rx} {rx / 2} 0 0 1 {-2 * rx} 0Z" fill="{shade(gold, .66)}"/>'
              f'<ellipse cx="{cx}" cy="{y - h:.1f}" rx="{rx}" ry="{rx / 2}" fill="{gold}"/><ellipse cx="{cx}" cy="{y - h:.1f}" rx="{rx * .72:.1f}" ry="{rx * .36:.1f}" fill="none" stroke="{shade(gold, .66)}" stroke-width="1.5"/></g>')
    if phone:
        b += text("Every coin is ₹1,000", 28, bottom + 32, 17, c["muted"])
    else:
        b += text("Every coin is ₹1,000", 832, bottom + 28, 17, c["muted"], anchor="end")
    return css, b


# ------------------------------------------------ smaller projects, as full-width strips
def strip(name, hue, title, line, stack, art, phone):
    size, lead = (16.5, 24) if phone else (18, 26)
    about = wrap(ABOUT[name], size, 384 if phone else 480)
    dy = len(about) * lead + 8
    W, H = (440, 334 + dy) if phone else (860, 186 + dy)

    def make(c):
        c = tint(c, hue)
        css, a = art(c, *((150, 178 + dy) if phone else (560, round(H / 2 - 64))))
        y = 54
        b = text(title, 28, y, 28, c["ink"], 700) + text(line, 28, y + 32, 18.5 if phone else 21, c["ink"]) + tech(stack.split(", "), 28, y + 48 + dy, 24, c)
        b += "".join(text(l, 28, y + 62 + i * lead, size, c["muted"]) for i, l in enumerate(about))
        return css, b + a
    save(name + ("-phone" if phone else ""), W, H, f"{title}. {line}. {ABOUT[name]} {stack}.", make, (28, 18, W - 56, H - 36))


def otp(c, ox, oy):
    """The code arrives as a message, drops into the boxes, and works exactly once."""
    T, code, bw, step = 10, "482913", 38, 44
    ox -= 0 if ox < 300 else -12
    y0, y1 = oy - 12, oy + 50
    E = "animation-timing-function:cubic-bezier(.5,0,.3,1)"
    css = (f".bb{{animation:bb {T}s infinite both}}@keyframes bb{{0%,3%{{transform:translateY(-10px);opacity:0;{E}}}9%,90%{{transform:none;opacity:1}}96%,100%{{transform:none;opacity:0}}}}"
           f".ok{{animation:ok {T}s infinite both}}@keyframes ok{{0%,47%{{opacity:0}}51%,90%{{opacity:1}}95%,100%{{opacity:0}}}}")
    wide = step * 5 + bw
    b = f'<g class="bb"><path d="M{ox + 12} {y0}h{wide - 24}a12 12 0 0 1 12 12v16a12 12 0 0 1 -12 12h{-(wide - 24)}l-16 8l4 -14v-22a12 12 0 0 1 12 -12Z" fill="{c["accent"]}" fill-opacity=".2"/>'
    b += "".join(text(d, ox + i * step + bw / 2, y0 + 28, 22, c["ink"], 600, "middle") for i, d in enumerate(code)) + "</g>"
    for i, d in enumerate(code):
        x, t = ox + i * step, 16 + i * 4
        css += f".d{i}{{animation:d{i} {T}s infinite both}}@keyframes d{i}{{0%,{t}%{{transform:translateY({y0 - y1 - 5}px);opacity:0}}{t + .5}%{{transform:translateY({y0 - y1 - 5}px);opacity:1;{E}}}{t + 6}%,90%{{transform:none;opacity:1}}95%,100%{{transform:none;opacity:0}}}}"
        b += f'<rect x="{x}" y="{y1}" width="{bw}" height="46" rx="8" fill="none" stroke="{c["line"]}" stroke-width="2"/>'
        b += f'<g class="d{i}">{text(d, x + bw / 2, y1 + 33, 25, c["ink"], 600, "middle")}</g>'
        b += f'<g class="ok" style="animation-delay:{i * .06:.2f}s"><rect x="{x - 1}" y="{y1 - 1}" width="{bw + 2}" height="48" rx="9" fill="{c["accent"]}"/>{text(d, x + bw / 2, y1 + 33, 25, c["bg"], 600, "middle")}</g>'
    b += f'<g class="ok" style="animation-delay:.45s">{text("verified, and it only works once", ox + wide / 2, y1 + 72, 16, c["muted"], anchor="middle")}</g>'
    return css, b


def openbox(c, ox, oy):
    """Edits slide down and become commits in the history."""
    T, a, n = 9, 17, 8
    ox -= 46 if ox < 300 else 18
    P = lambda i, lane: (ox + i * 24 + lane * 50, oy + i * 12 - lane * 25)
    css = f".f{{animation:f {T}s infinite both}}@keyframes f{{0%{{opacity:0}}5%,93%{{opacity:1}}98%,100%{{opacity:0}}}}"
    b = "".join(f'<path d="M{P(-.6, l)[0]:.0f} {P(-.6, l)[1] + a:.0f}L{P(e, l)[0]:.0f} {P(e, l)[1] + a:.0f}" stroke="{c["line"]}" stroke-width="2"/>' for l, e in ((0, n - .2), (1, n - .2)))
    for i in range(n):
        x, y = P(i, 0)
        if i in (3, 4, 5):
            t = 24 + (i - 3) * 9
            E = "animation-timing-function:cubic-bezier(.6,0,.2,1)"
            css += (f".m{i}{{animation:m{i} {T}s infinite both}}@keyframes m{i}{{0%,{t}%{{transform:translate(50px,-25px);{E}}}{t + 11}%,100%{{transform:none}}}}")
            b += f'<g class="f"><g class="m{i}">{prism(x, y, a, 15, c["accent"])}</g></g>'
        else:
            b += prism(x, y, a, 15, c["past"])
    x, y = P(n, 0)
    b += text("commits", x + 2, y + 18, 16, c["muted"])
    x, y = P(n, 1)
    return css, b + text("edits", x + 2, y + 18, 16, c["muted"])


def bro(c, ox, oy):
    """Whoever is owed more, the two columns end up level."""
    T, a, level, off = 14, 30, 58, 34
    base = oy + 78
    css, b = "", ""
    E = "animation-timing-function:cubic-bezier(.6,0,.2,1)"
    for k, (who, sign) in enumerate((("you", 1), ("bro", -1))):
        def frames(f):
            return f"0%,8%{{{f(sign)};{E}}}20%,46%{{{f(0)};{E}}}56%,62%{{{f(-sign)};{E}}}74%,96%{{{f(0)};{E}}}100%{{{f(sign)}}}"
        css += (f".b{k}.side{{animation:s{k} {T}s infinite both}}@keyframes s{k}{{{frames(lambda s: f'transform:scaleY({1 + s * off / level:.3f})')}}}"
                f".b{k}.lid{{animation:l{k} {T}s infinite both}}@keyframes l{k}{{{frames(lambda s: f'transform:translateY({-s * off}px)')}}}")
        x = ox + 40 + k * 96
        b += prism(x, base - a / 2, a, level, c["accent"] if k == 0 else c["muted"], f"b{k}")
        b += text(who, x, base + a / 2 + 22, 16, c["muted"], anchor="middle")
    css += f".z{{animation:z {T}s infinite both}}@keyframes z{{0%,18%{{opacity:0}}22%,45%{{opacity:1}}48%,72%{{opacity:0}}76%,95%{{opacity:1}}98%,100%{{opacity:0}}}}"
    top = base - level
    b += f'<g class="z"><path d="M{ox + 2} {top}H{ox + 176}" stroke="{c["ink"]}" stroke-width="1.5" stroke-dasharray="4 4"/>{text("settled", ox + 186, top + 6, 17, c["ink"], 500)}</g>'
    return css, b


# ------------------------------------------------ type: intro, section headings, social buttons
def intro(phone):
    W, H = (440, 152) if phone else (860, 150)
    lines = (["Software engineering intern at Maximem.ai.", "After work I ship my own products, like", "DOP Collect for India Post agents."] if phone else
             ["Software engineering intern at Maximem.ai. After work I ship my own", "products, like DOP Collect for India Post agents."])

    def make(c):
        size, lead, y = (37, 20.5, 40) if phone else (56, 25, 52)
        b = text("I build memory for LLMs.", 0, y, size, c["ink"], 700)
        y += 42 if phone else 50
        for i, s in enumerate(lines):
            b += text(s, 1, y + i * lead * 1.42, lead, c["ink"])
        return "", b
    save("intro-phone" if phone else "intro", W, H, "I build memory for LLMs. " + " ".join(lines), make)


def heading(name, title, note, phone):
    W, H = (440, 74 if note else 46) if phone else (860, 50)

    def make(c):
        b = text(title, 0, 34, 34, c["ink"], 700)
        if not note:
            return "", b
        return "", b + (text(note, 1, 64, 18, c["muted"]) if phone else text(note, 860, 33, 20, c["muted"], anchor="end"))
    save(f"h-{name}-phone" if phone else f"h-{name}", W, H, title, make)


def social(name, label, handle, order):
    """An icon in its own colour and a word."""
    W, H, T = 128, 40, 10

    def make(c):
        a = c[{"portfolio": "accent", "linkedin": "accent", "email": "orange", "instagram": "pink"}[name]]
        css = f".i{{stroke:{a};fill:none;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}}"
        art = {
            "portfolio": '<circle r="11"/><path d="M-11 0H11"/><ellipse class="s" rx="4.5" ry="11"/>',
            "linkedin": '<rect x="-11" y="-11" width="22" height="22" rx="5"/><path d="M-5 -1V5.5M-5 -5.4V-5.3M0 5.5V-1M0 2C0 -2 5.5 -2 5.5 2V5.5"/>',
            "email": '<rect x="-12" y="-9" width="24" height="18" rx="4"/><path class="s" d="M-11 -6L0 2L11 -6"/>',
            "instagram": '<rect x="-11" y="-11" width="22" height="22" rx="6.5"/><circle class="s" r="5"/><path d="M6 -6V-5.9"/>'}[name]
        motion = {"portfolio": "0%,4%{rx:4.5px}10%{rx:0px}16%{rx:11px}24%,100%{rx:4.5px}", "email": "0%,4%{transform:none}10%{transform:scaleY(-.6)}20%,100%{transform:none}",
                  "instagram": "0%,4%{transform:none}8%{transform:scale(.55)}14%,100%{transform:none}"}.get(name)
        if motion:
            css += f".s{{animation:s {T}s {order * .35}s infinite both}}@keyframes s{{{motion}}}"
        return css, f'<g class="i" transform="translate(13 20)">{art}</g>' + text(label, 34, 26, 17, c["ink"], 500)
    save("link-" + name, W, H, f"{label}: {handle}", make)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    header()
    for i, (n, label, handle) in enumerate((("portfolio", "Portfolio", "naamyuvraj.in"), ("linkedin", "LinkedIn", "in/naamyuvraj"),
                                            ("email", "Email", "naam.yuvraj"), ("instagram", "Instagram", "naam.yuvraj"))):
        social(n, label, handle, i)
    for phone in (False, True):
        intro(phone)
        badges(phone)
        stack(phone)
        heading("stack", "Stack", "", phone)
        heading("work", "Work", "", phone)
        heading("projects", "Projects", "", phone)
        heading("year", "My year", "Live from GitHub. Click to explore each day", phone)
        heading("more", "More", "", phone)
        system(phone)
        metrics(phone)
        panel("dop-collect", "violet", "DOP Collect", "Runs an India Post agent's whole month", "Flutter, SQLite, Next.js, Supabase",
              [("₹20,000", "cap on every list"), ("585 tests", "in the app"), ("Offline-first", "works with no signal")], dop, phone)
        panel("snackbag", "orange", "SnackBag", "Hyperlocal snacks, ordered and paid online", "React, Supabase, Razorpay",
              [("4,500+", "events tracked"), ("400+", "daily users"), ("₹10,000+", "in 10 days"), ("0", "failed payments")], snack, phone)
        strip("otpservice", "teal", "otpservice-sdk", "Open-source login codes on WhatsApp", "WhatsApp, Supabase, Deno, TypeScript", otp, phone)
        strip("openbox", "green", "OpenBox", "Version control in the browser", "Next.js, Express, MongoDB, TypeScript", openbox, phone)
        strip("brobalance", "pink", "BroBalance", "Keeps score of money between friends", "React, Express, MongoDB, Flutter", bro, phone)
