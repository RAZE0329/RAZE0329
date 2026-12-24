# Typing line that works in Safari too: only CSS opacity animations, one <text> per character.
from xml.sax.saxutils import escape
lines = ['> Verifiable federated learning', '> Ledgers anyone can audit', '> Tools teachers want to open']
W, H, CW, FS = 640, 44, 13.2, 22
SLOT, SHOW, STEP = 4.0, 3.6, 0.045          # seconds per line, visible time, per-character delay
T = SLOT * len(lines)
end = SHOW / T * 100
css = [f"text{{font:400 {FS}px 'JetBrains Mono','SFMono-Regular',Menlo,Consolas,'Liberation Mono',monospace;fill:#bdbdbd}}",
       f".l{{opacity:0;animation:l {T}s infinite both}}",
       f"@keyframes l{{0%{{opacity:0}}0.1%{{opacity:1}}{end:.2f}%{{opacity:1}}{end+0.1:.2f}%,100%{{opacity:0}}}}",
       f".c{{opacity:0;animation:c {T}s infinite both}}",
       "@keyframes c{0%{opacity:0}0.1%{opacity:1}95%{opacity:1}95.1%,100%{opacity:0}}",
       f".k{{animation:k 1s steps(1) infinite}}@keyframes k{{50%{{opacity:0}}}}",
       "@media (prefers-reduced-motion:reduce){.l,.c{animation:none;opacity:0}.l0,.l0 .c{opacity:1}}"]
body = []
for L, s in enumerate(lines):
    x0 = (W - len(s) * CW) / 2
    chars = []
    for i, ch in enumerate(s):
        if ch == ' ': continue
        chars.append(f'<text class="c" x="{x0 + i*CW:.1f}" y="29" style="animation-delay:{L*SLOT + i*STEP:.3f}s">{escape(ch)}</text>')
    cur_d = L*SLOT + len(s)*STEP
    chars.append(f'<g class="c" style="animation-delay:{cur_d:.3f}s"><rect class="k" x="{x0 + len(s)*CW + 2:.1f}" y="11" width="2" height="22" fill="#7a7a7a"/></g>')
    body.append(f'<g class="l l{L}" style="animation-delay:{L*SLOT:.1f}s">{"".join(chars)}</g>')
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
       f'aria-label="{"; ".join(l[2:] for l in lines)}"><style>{"".join(css)}</style>{"".join(body)}</svg>')
open('assets/typing.svg', 'w').write(svg)
print(len(svg))
