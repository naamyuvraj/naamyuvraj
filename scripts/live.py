"""Builds the parts of the profile that change: the year in 3D and the visitor blocks.

    GITHUB_TOKEN=... python scripts/live.py          # fetch and draw
    python scripts/live.py --data response.json      # draw from a saved response

Run by .github/workflows/live.yml.
"""
import collections, datetime, json, os, re, sys, time, urllib.request, zlib
from build import OUT, prism, save, text, tile

LOGIN = "naamyuvraj"
ROOT = os.path.dirname(OUT)
VISITORS = os.path.join(ROOT, "data", "visitors.json")
QUERY = """query($l:String!){user(login:$l){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}
 repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""

# Quiet to busy. Keyed by theme accent. The warm end only ever means "a lot".
RAMP = {"#4493F8": ["#1F4A8A", "#3B82E6", "#A78BFA", "#F78FBF", "#FFC680"],
        "#0969DA": ["#A5D3FB", "#4A97F2", "#8250DF", "#D6409F", "#E8590C"]}


# GitHub's own language colours
LANG = {"TypeScript": "#3178C6", "Dart": "#00B4AB", "JavaScript": "#F1E05A", "Python": "#3572A5", "HTML": "#E34C26", "CSS": "#663399"}


# ------------------------------------------------ the year, replaying itself
def year(user, phone):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    days = [(w, d) for w, ds in enumerate(weeks) for d in ds]
    total, best = cal["totalContributions"], max(days, key=lambda p: p[1]["contributionCount"])
    top = max(best[1]["contributionCount"], 1)
    months = collections.Counter()
    for _, d in days:
        months[d["date"][:7]] += d["contributionCount"]
    busiest = max(months, key=months.get)
    counts = sorted(d["contributionCount"] for _, d in days if d["contributionCount"])
    cuts = [counts[int(len(counts) * q)] for q in (.35, .62, .82, .95)] if counts else []
    level = lambda n: 4 if n == top else sum(n > q for q in cuts)
    active = sum(d["contributionCount"] > 0 for _, d in days)
    busy = datetime.date.fromisoformat(busiest + "-01").strftime("%B")
    langs = collections.Counter()
    for r in user["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
    W, H, a, ox, oy, tall = (440, 560, 6.2, 72, 216, 74) if phone else (860, 580, 12.4, 112, 178, 150)
    T, SWEEP = 18, 7.0
    P = lambda w, d: (ox + (w - d) * a, oy + (w + d) * a / 2)
    at = lambda w: 1 + SWEEP * w / len(weeks)
    fmt = lambda iso, f: datetime.date.fromisoformat(iso).strftime(f)

    def make(c):
        ramp = RAMP[c["accent"]]
        css = (f".t{{animation:{T}s cubic-bezier(.3,0,.2,1) var(--d,0s) infinite both}}.side{{animation-name:side}}.lid{{animation-name:lid}}"
               "@keyframes side{0%{transform:none}3%,5%{transform:scaleY(.35)}10%{transform:scaleY(1.1)}13%,100%{transform:none}}"
               "@keyframes lid{0%{transform:none}3%,5%{transform:translateY(calc(var(--h)*.65))}10%{transform:translateY(calc(var(--h)*-.1))}13%,100%{transform:none}}"
               f".f{{opacity:0;animation:f {T}s linear var(--d,0s) infinite both}}@keyframes f{{0%{{opacity:0}}3%{{opacity:.45}}12%,100%{{opacity:0}}}}"
               f".v{{animation:v {T}s ease-out var(--d) infinite both}}@keyframes v{{0%{{opacity:0;transform:translateY(8px)}}2%,7%{{opacity:1;transform:none}}10%,100%{{opacity:0;transform:none}}}}"
               f".c{{opacity:0;animation:{T}s step-end infinite both}}"
               ".live{transform-box:fill-box;transform-origin:center;animation:live 2s ease-out infinite}@keyframes live{from{transform:scale(.6);opacity:1}to{transform:scale(3);opacity:0}}")
        b = f'<path d="{"".join(tile(*P(w, d["weekday"]), a) for w, d in days)}" fill="{c["line"]}" fill-opacity=".45"/>'
        # the sweep: one bright column of the floor per week
        for w in range(len(weeks)):
            b += f'<path class="f" style="--d:{at(w):.2f}s" d="{"".join(tile(*P(w, d["weekday"]), a) for d in weeks[w])}" fill="{c["accent"]}"/>'
        size, seen = (15 if phone else 17), None
        for w, ds in enumerate(weeks):
            m = ds[0]["date"][:7]
            if m != seen and seen is not None and not (phone and int(m[5:]) % 2 == 0):
                x, y = P(w, 7)
                b += text(fmt(ds[0]["date"], "%b"), x - 8, y + 12, size, c["muted"], anchor="end")
            seen = m
        # data-d and data-n feed the hover labels in index.html
        for w, d in sorted(days, key=lambda p: p[0] + p[1]["weekday"]):
            n = d["contributionCount"]
            b += f'<g data-d="{d["date"]}" data-n="{n}">'
            if not n:
                b += f'<path fill="{c["ink"]}" fill-opacity="0" d="{tile(*P(w, d["weekday"]), a)}"/>'
            if n:
                x, y = P(w, d["weekday"])
                b += prism(x, y + a * .06, a * .88, 3 + tall * n / top, ramp[level(n)], "t", f"--d:{at(w):.2f}s;")
            b += "</g>"
        # as the sweep passes, busy days show their number, biggest first and never on top of each other
        spots = [(P(best[0], best[1]["weekday"])[0], P(best[0], best[1]["weekday"])[1] - 3 - tall - 36)]
        for w, d in sorted(days, key=lambda p: -p[1]["contributionCount"]):
            n = d["contributionCount"]
            x, y = P(w, d["weekday"])
            y -= 3 + tall * n / top + 7
            if level(n) >= (4 if phone else 2) and all(abs(x - u) > size * 1.4 or abs(y - v) > size * 1.2 for u, v in spots) and (w, d) != best:
                spots.append((x, y))
                b += f'<g class="v" opacity="0" pointer-events="none" style="--d:{at(w) + 1.4:.2f}s">{text(str(n), x, y, size, c["ink"], 600, "middle")}</g>'
        # best day
        w, d = best
        x, y = P(w, d["weekday"])
        y -= 3 + tall
        b += f'<path d="M{x:.1f} {y - 4:.1f}V{y - 26:.1f}" stroke="{c["muted"]}" stroke-width="1.5"/>'
        b += text(f"{top} on {int(d['date'][8:])} {fmt(d['date'], '%b')}", x, y - 34, size + 1, c["ink"], 500, "middle")
        # today
        w, d = days[-1]
        x, y = P(w, d["weekday"])
        y += a / 2
        b += f'<circle class="live" cx="{x:.1f}" cy="{y:.1f}" r="6" fill="none" stroke="{c["accent"]}" stroke-width="2"/><circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{c["accent"]}"/>'
        b += text("today", x + 24, y + 6, size, c["muted"])
        # the total counts up with the sweep and lands on the real number
        cx, cy, big = (2, 52, 60) if phone else (W - 2, 78, 92)
        anchor = "start" if phone else "end"
        run, marks = 0, []
        for w, ds in enumerate(weeks):
            run += sum(x["contributionCount"] for x in ds)
            line = (run, f"contributions by {fmt(ds[-1]['date'], '%B')}")
            if w and line != marks[-1][1] or not w:
                marks.append(((at(w) + .5) / T * 100, line))
        done = marks[-1][0] + 4
        css += f".cz{{opacity:1;animation-name:cz}}@keyframes cz{{0%{{opacity:1}}{marks[0][0]:.2f}%{{opacity:0}}{done:.2f}%,100%{{opacity:1}}}}"
        number = lambda n: text(str(n), cx, cy, big, c["ink"], 600, anchor)
        b += f'<g class="c cz">{number(total)}{text("contributions in the last year", cx, cy + 32, 20, c["ink"], anchor=anchor)}{text(f"{active} active days, busiest in {busy}", cx, cy + 59, 20, c["muted"], anchor=anchor)}</g>'
        for i, (t, line) in enumerate(marks):
            end = marks[i + 1][0] if i + 1 < len(marks) else done
            css += f".c{i}{{animation-name:c{i}}}@keyframes c{i}{{0%{{opacity:0}}{t:.2f}%{{opacity:1}}{end:.2f}%,100%{{opacity:0}}}}"
            b += f'<g class="c c{i}">{number(line[0])}{text(line[1], cx, cy + 32, 20, c["ink"], anchor=anchor)}</g>'
        # colour key
        kx, ky = (2, H - 104) if phone else (2, H - 126)
        b += text("Fewer", kx, ky, 16, c["muted"])
        for i, col in enumerate(ramp):
            b += f'<rect x="{kx + 54 + i * 22}" y="{ky - 13}" width="16" height="16" rx="3" fill="{col}"/>'
        b += text("More", kx + 170, ky, 16, c["muted"])
        # languages
        tot = sum(langs.values()) or 1
        mix = langs.most_common(3)
        mix.append(("Other", tot - sum(v for _, v in mix)))
        ly, lw, x = H - 62, 260, 2
        b += text("Public code by language", 2, ly, 16, c["muted"]) + f'<clipPath id="l"><rect x="2" y="{ly + 12}" width="{lw}" height="12" rx="3"/></clipPath><g clip-path="url(#l)">'
        lab, lx = "", 2
        for (name, v), o in zip(mix, (1, .62, .36, .18)):
            w = lw * v / tot
            col, o = (LANG[name], 1) if name in LANG else (c["ink"], o)
            b += f'<rect x="{x:.1f}" y="{ly + 12}" width="{w - 2:.1f}" height="12" fill="{col}" fill-opacity="{o}"/>'
            x += w
            if name != "Other":
                lab += f'<circle cx="{lx + 5}" cy="{ly + 44}" r="5" fill="{col}" fill-opacity="{o}"/>' + text(f"{name} {v / tot:.0%}", lx + 16, ly + 50, 16, c["ink"])
                lx += 30 + len(f"{name} {v / tot:.0%}") * 8.6
        b += "</g>" + lab
        return css, b
    save("year-phone" if phone else "year", W, H, f"{total} GitHub contributions in the last year over {active} active days, as a 3D calendar. "
         f"Best day: {top}. Languages: " + ", ".join(n for n, _ in langs.most_common(3)) + ".", make)


# ------------------------------------------------ visitor blocks
def blocks(names, phone):
    W, H, a, ox, oy = (440, 340, 22, 170, 160) if phone else (860, 230, 24, 470, 62)
    cols, rows = 8, 4
    shown = names[-(cols * rows * 2 - 1):]   # two layers, with room for the next one
    P = lambda i, j: (ox + (i - j) * a, oy + (i + j) * a / 2)
    cell = lambda n: (n // rows % cols, n % rows, n // (rows * cols))
    h = a * .8

    def make(c):
        ramp = RAMP[c["accent"]]
        css = (".n{animation:n 6s infinite both}@keyframes n{0%,8%{transform:translateY(-44px);opacity:0;animation-timing-function:cubic-bezier(.5,0,.8,.5)}18%{transform:none;opacity:1}22%{transform:translateY(-7px)}26%,94%{transform:none;opacity:1}100%{transform:none;opacity:0}}"
               ".g{animation:g 2.4s ease-in-out infinite}@keyframes g{0%,100%{transform:translateY(-3px)}50%{transform:translateY(-12px)}}")
        b = f'<path d="{"".join(tile(*P(i, j), a, .92) for i in range(cols) for j in range(rows))}" fill="{c["line"]}" fill-opacity=".45"/>'
        for n in sorted(range(len(shown)), key=lambda n: (cell(n)[2], sum(cell(n)[:2]))):
            i, j, z = cell(n)
            x, y = P(i, j)
            col = ramp[1 + zlib.crc32(shown[n].encode()) % 4]    # a visitor keeps their colour
            box = prism(x, y + a * .04 - z * h, a * .92, h, col)
            b += f'<g class="n">{box}</g>' if n == len(shown) - 1 else box
        i, j, z = cell(len(shown))
        x, y = P(i, j)
        y += a * .04 - z * h
        q = a * .92
        b += (f'<g class="g"><path d="M{x:.1f} {y - h:.1f}l{q:.1f} {q / 2:.1f}v{h:.1f}l{-q:.1f} {q / 2:.1f}l{-q:.1f} {-q / 2:.1f}v{-h:.1f}ZM{x - q:.1f} {y - h + q / 2:.1f}l{q:.1f} {q / 2:.1f}l{q:.1f} {-q / 2:.1f}M{x:.1f} {y - h + q:.1f}v{h:.1f}" '
              f'fill="{c["accent"]}" fill-opacity=".18" stroke="{c["accent"]}" stroke-width="2" stroke-linejoin="round"/></g>')
        k = len(names)
        b += text("Leave a block", 0, 34, 34, c["ink"], 700) + text(f"{k} here so far" if k > 1 else "I put the first one down", 2, 66, 20, c["muted"])
        b += f'<rect x="2" y="86" width="190" height="44" rx="6" fill="{c["accent"]}"/>' + text("Add your block", 97, 115, 20, c["bg"], 600, "middle")
        top = 34
        if k > 1:
            b += text("Latest", W - 2, top, 16, c["muted"], anchor="end")
        for q_, nm in enumerate(reversed(names[-3:] if k > 1 else [])):
            nm = nm if len(nm) <= 18 else nm[:17] + "-"
            b += text("@" + nm, W - 2, top + 28 + q_ * 27, 18 if phone else 20, c["ink"] if q_ == 0 else c["muted"], anchor="end")
        return css, b
    save("blocks-phone" if phone else "blocks", W, H, f"Visitor blocks: {len(names)} so far. Click to add yours.", make)


def add_visitor(login):
    """Only a well-formed GitHub login is ever stored. Issue text is never read."""
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})", login or ""):
        sys.exit("not a valid login")
    with open(VISITORS) as fh:
        names = json.load(fh)
    if login not in names:
        names.append(login)
        with open(VISITORS, "w") as fh:
            json.dump(names, fh, indent=0)


def fetch():
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": QUERY, "variables": {"l": LOGIN}}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "profile-readme"})
    for wait in (2, 6, None):
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return json.load(r)
        except OSError:    # timeouts and API errors
            if wait is None:
                raise
            time.sleep(wait)


if __name__ == "__main__":
    if os.environ.get("VISITOR"):
        add_visitor(os.environ["VISITOR"])
    if "--data" in sys.argv:
        with open(sys.argv[sys.argv.index("--data") + 1]) as fh:
            res = json.load(fh)
    else:
        res = fetch()
    if res.get("errors") or not res.get("data", {}).get("user"):
        sys.exit(f"GitHub API error: {res.get('errors')}")   # keep the last good images
    with open(VISITORS) as fh:
        visitors = json.load(fh)
    for phone in (False, True):
        year(res["data"]["user"], phone)
        blocks(visitors, phone)
