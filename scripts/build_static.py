import math, random, re, sys
from pathlib import Path
OUT = Path(__file__).resolve().parent.parent / 'assets'
SI = Path('node_modules/simple-icons/icons')  # npm i simple-icons
BLACK, S1, S2, S3, GREY, LIGHT, WHITE = '#111111', '#1a1a1a', '#222222', '#2b2b2b', '#7a7a7a', '#bdbdbd', '#ededed'
MONO = "'JetBrains Mono','SFMono-Regular',Menlo,Consolas,'Liberation Mono',monospace"

# ---------- banner
def banner():
    cx, cy, r = 640, 214, 150
    # orbit ellipse, tilted
    rx, ry, tilt = 250, 58, -14
    def pt(t):
        x, y = rx*math.cos(t), ry*math.sin(t)
        a = math.radians(tilt)
        return cx + x*math.cos(a) - y*math.sin(a), cy + x*math.sin(a) + y*math.cos(a)
    nodes = [pt(2*math.pi*i/9 + 0.3) for i in range(9)]
    back = [(x, y) for (x, y), i in zip(nodes, range(9)) if math.sin(2*math.pi*i/9 + 0.3) < 0]
    front = [(x, y) for (x, y), i in zip(nodes, range(9)) if math.sin(2*math.pi*i/9 + 0.3) >= 0]
    sq = lambda x, y, s, f: f'<rect x="{x-s/2:.1f}" y="{y-s/2:.1f}" width="{s}" height="{s}" rx="2" fill="{f}"/>'
    # back half of orbit = upper arc (sin<0)
    arc = lambda a0, a1: 'M' + ' L'.join(f'{pt(a0+(a1-a0)*k/60)[0]:.1f} {pt(a0+(a1-a0)*k/60)[1]:.1f}' for k in range(61))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 400" width="1280" height="400" role="img" aria-label="Anshul Sharma">
<defs><clipPath id="f"><rect width="1280" height="400" rx="12"/></clipPath><clipPath id="s"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>
<style>.n{{font:500 40px {MONO};letter-spacing:14px;fill:{LIGHT}}}
.o{{animation:o 6s ease-in-out infinite}}@keyframes o{{50%{{opacity:.35}}}}
@media (prefers-reduced-motion:reduce){{.o{{animation:none}}}}</style>
<g clip-path="url(#f)">
<rect width="1280" height="400" fill="{BLACK}"/>
<g fill="{S2}">{"".join(f'<circle cx="{random.Random(i).randint(20,1260)}" cy="{random.Random(i+99).randint(14,386)}" r="1.2"/>' for i in range(40))}</g>
<path d="{arc(math.pi, 2*math.pi)}" fill="none" stroke="{S3}" stroke-width="1.5"/>
{"".join(sq(x, y, 9, S3) for x, y in back)}
<circle cx="{cx}" cy="{cy}" r="{r}" fill="{S1}"/>
<g clip-path="url(#s)">
  <circle cx="{cx-38}" cy="{cy-42}" r="{r-24}" fill="{S2}"/>
  <circle cx="{cx-62}" cy="{cy-68}" r="{r-66}" fill="{S3}"/>
  <circle cx="{cx-78}" cy="{cy-86}" r="{r-112}" fill="#353535"/>
  <path d="M{cx-r} {cy+60} L{cx+r} {cy-150}" stroke="{WHITE}" stroke-opacity=".08" stroke-width="22"/>
</g>
<path d="M300 352 L980 40" stroke="{WHITE}" stroke-width="1" stroke-opacity=".55"/>
<path d="{arc(0, math.pi)}" fill="none" stroke="{GREY}" stroke-width="1.5"/>
{"".join(sq(x, y, 11, WHITE if k % 2 == 0 else GREY) for k, (x, y) in enumerate(front))}
<circle class="o" cx="{cx}" cy="{cy}" r="{r+14}" fill="none" stroke="{S2}"/>
<text class="n" x="300" y="226" text-anchor="middle">ANSHUL</text>
<text class="n" x="980" y="226" text-anchor="middle">SHARMA</text>
</g></svg>'''
    (OUT/'banner.svg').write_text(svg)

# ---------- typing line
def typing():
    lines = ['> Verifiable federated learning', '> Ledgers anyone can audit', '> Tools teachers want to open']
    W, H, cw, fs = 640, 44, 13.25, 22
    T = 4.0 * len(lines)
    parts = []
    for i, s in enumerate(lines):
        w = len(s) * cw; x0 = (W - w) / 2
        a, t1, t2, t3 = i*4.0, i*4.0+1.6, i*4.0+3.2, i*4.0+3.8
        kt = [0, a/T, t1/T, t2/T, t3/T, 1]
        vals = [0, 0, w, w, 0, 0]
        kts = ';'.join(f'{k:.4f}' for k in kt)
        parts.append(f'''<clipPath id="c{i}"><rect x="{x0:.1f}" y="0" height="{H}" width="0">
<animate attributeName="width" values="{';'.join(f'{v:.1f}' for v in vals)}" keyTimes="{kts}" dur="{T}s" repeatCount="indefinite"/></rect></clipPath>
<text x="{x0:.1f}" y="29" clip-path="url(#c{i})">{s.replace('>', '&gt;')}</text>
<rect y="10" width="2" height="24" fill="{GREY}" x="{x0:.1f}" opacity="0">
<animate attributeName="x" values="{';'.join(f'{x0+v:.1f}' for v in vals)}" keyTimes="{kts}" dur="{T}s" repeatCount="indefinite"/>
<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;{a/T:.4f};{(t3+.15)/T:.4f};{(t3+.2)/T:.4f};1" calcMode="discrete" dur="{T}s" repeatCount="indefinite"/></rect>''')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{'; '.join(l[2:] for l in lines)}">
<style>text{{font:400 {fs}px {MONO};fill:{LIGHT};letter-spacing:0}}</style>{''.join(parts)}</svg>'''
    (OUT/'typing.svg').write_text(svg)

# ---------- pixel-art portrait (dithered orb + orbit)
def pixel():
    N, P = 48, 5
    bayer = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    pal = [BLACK, S3, '#4a4a4a', GREY, LIGHT, WHITE]
    g = [[0]*N for _ in range(N)]
    cx, cy, r = 24, 25, 15.5
    lx, ly, lz = -0.55, -0.6, 0.58
    for y in range(N):
        for x in range(N):
            dx, dy = (x+.5-cx)/r, (y+.5-cy)/r
            d = dx*dx + dy*dy
            if d <= 1:
                dz = math.sqrt(1-d)
                l = max(0, dx*lx + dy*ly + dz*lz) * 0.9 + 0.08
                v = l * 4 + bayer[y % 4][x % 4]/16 - 0.5
                g[y][x] = max(1, min(4, int(round(v))))
    rx, ry, a = 22, 6, math.radians(-16)
    for k in range(720):
        t = 2*math.pi*k/720
        ex, ey = rx*math.cos(t), ry*math.sin(t)
        x = int(round(cx + ex*math.cos(a) - ey*math.sin(a) - .5)); y = int(round(cy + ex*math.sin(a) + ey*math.cos(a) - .5))
        dx, dy = (x+.5-cx)/r, (y+.5-cy)/r
        behind = math.sin(t) < 0 and dx*dx+dy*dy <= 1
        if 0 <= x < N and 0 <= y < N and not behind:
            g[y][x] = 5 if math.sin(t) > 0 else 2
    rnd = random.Random(3)
    for _ in range(26):
        x, y = rnd.randrange(N), rnd.randrange(N)
        if g[y][x] == 0: g[y][x] = rnd.choice([2, 3])
    rects = []
    for y in range(N):
        x = 0
        while x < N:
            c = g[y][x]; x1 = x
            while x1 < N and g[y][x1] == c: x1 += 1
            if c: rects.append(f'<rect x="{x*P}" y="{y*P}" width="{(x1-x)*P}" height="{P}" fill="{pal[c]}"/>')
            x = x1
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {N*P} {N*P}" width="{N*P}" height="{N*P}" role="img" aria-label="Pixel-art orb with an orbit of nodes" shape-rendering="crispEdges">
<rect width="{N*P}" height="{N*P}" rx="10" fill="{BLACK}"/>{''.join(rects)}</svg>'''
    (OUT/'pixel.svg').write_text(svg)
    old = OUT/'orbit.svg'
    if old.exists(): old.unlink()

def icon_path(slug):
    return re.search(r'<path d="([^"]+)"', (SI/f'{slug}.svg').read_text()).group(1)

# ---------- connect badges
def badges():
    LINKEDIN = 'M20.45 20.45h-3.55v-5.57c0-1.33-.03-3.04-1.85-3.04-1.86 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.46v6.28zM5.34 7.43a2.06 2.06 0 110-4.12 2.06 2.06 0 010 4.12zM7.12 20.45H3.56V9h3.56v11.45z'
    items = [('linkedin', 'LINKEDIN', LINKEDIN, '#1c1c1c', '#ffffff'),
             ('leetcode', 'LEETCODE', icon_path('leetcode'), '#1c1c1c', '#ffffff'),
             ('github', 'GITHUB', icon_path('github'), '#1c1c1c', '#ffffff'),
             ('email', 'GMAIL', icon_path('gmail'), '#1c1c1c', '#ffffff')]
    for slug, label, d, bg, fg in items:
        w = 40 + len(label) * 9.2 + 12
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="28" viewBox="0 0 {w:.0f} 28" role="img" aria-label="{label.title()}">
<rect width="{w:.0f}" height="28" rx="6" fill="{bg}"/><path transform="translate(11 7) scale(.5833)" d="{d}" fill="{fg}"/>
<text x="34" y="18.5" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" font-size="10" font-weight="700" letter-spacing="1.6" fill="{fg}">{label}</text></svg>'''
        (OUT/'connect'/f'{slug}.svg').write_text(svg)

# ---------- stack strip
import json
_DATA = None
def brand(slug):
    global _DATA
    if _DATA is None:
        f = SI.parent / 'data' / 'simple-icons.json'
        if not f.exists(): f = SI.parent / '_data' / 'simple-icons.json'
        raw = json.loads(f.read_text()); raw = raw['icons'] if isinstance(raw, dict) else raw
        _DATA = {}
        for i in raw:
            sl = i.get('slug') or re.sub(r'[^a-z0-9]', '', i['title'].lower().replace('.', 'dot').replace('+', 'plus'))
            _DATA[sl] = '#' + i['hex']
    h = _DATA.get(slug, '#ffffff'); r, g, b = (int(h[k:k+2], 16) for k in (1, 3, 5))
    return '#ffffff' if 0.2126*r + 0.7152*g + 0.0722*b < 70 else h

def stack():
    rows = [['python', 'go', 'javascript', 'solidity', 'html5', 'react', 'nodedotjs'],
            ['pytorch', 'scikitlearn', 'numpy', 'pandas', 'langchain', 'fastapi'],
            ['ethereum', 'ipfs', 'docker', 'apachecouchdb', 'git', 'githubactions', 'linux']]
    T, G = 56, 14
    W = max(len(r) for r in rows) * (T + G) - G
    H = len(rows) * (T + G) - G
    out = []
    for j, row in enumerate(rows):
        x0 = (W - (len(row)*(T+G)-G)) / 2
        for i, s in enumerate(row):
            x, y = x0 + i*(T+G), j*(T+G)
            title = re.search(r'<title>(.*?)</title>', (SI/f'{s}.svg').read_text()).group(1)
            out.append(f'<g class="t" style="animation-delay:{(j*7+i)*60}ms"><title>{title}</title><rect x="{x:.0f}" y="{y}" width="{T}" height="{T}" rx="12" fill="#1c1c1c"/>'
                       f'<path transform="translate({x+14:.0f} {y+14}) scale(1.1667)" d="{icon_path(s)}" fill="#ffffff"/></g>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Tech stack">
<style>.t{{opacity:0;animation:in .5s ease-out forwards}}@keyframes in{{to{{opacity:1}}}}@media (prefers-reduced-motion:reduce){{.t{{opacity:1;animation:none}}}}</style>{''.join(out)}</svg>'''
    (OUT/'stack.svg').write_text(svg)

# ---------- placeholder for the snake (the workflow overwrites it)
def snake_placeholder():
    rnd = random.Random(11); cols = ['#161616', '#2b2b2b', '#4a4a4a', '#7a7a7a', '#bdbdbd']
    C, G = 11, 3; W, H = 53*(C+G), 7*(C+G)
    cells = ''.join(f'<rect x="{x*(C+G)}" y="{y*(C+G)}" width="{C}" height="{C}" rx="2" fill="{cols[0 if rnd.random()<.45 else rnd.randint(1,4)]}"/>' for x in range(53) for y in range(7))
    pac = f'<path d="M{20*(C+G)+5.5} {3*(C+G)+5.5} L{20*(C+G)+12} {3*(C+G)+1} A7 7 0 1 0 {20*(C+G)+12} {3*(C+G)+10}Z" fill="#e6e6e6"/>'
    (OUT/'pacman.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{cells}{pac}</svg>')

typing(); badges(); stack(); snake_placeholder(); print("ok")
