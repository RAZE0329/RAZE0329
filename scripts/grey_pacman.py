#!/usr/bin/env python3
"""Turn the ghost sprites inside assets/pacman.svg grey, keeping their shape and eyes.

The ghosts are small PNGs embedded as base64; colour hex codes are handled by sed
in the workflow. Needs Pillow.
"""
import base64, io, re, sys
from PIL import Image

path = sys.argv[1] if len(sys.argv) > 1 else "assets/pacman.svg"
svg = open(path).read()

def grey(m):
    im = Image.open(io.BytesIO(base64.b64decode(m.group(1)))).convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if min(r, g, b) > 200:            # eyes stay white
                px[x, y] = (255, 255, 255, a)
            elif lum < 40:                    # pupils stay dark
                px[x, y] = (17, 17, 17, a)
            else:                             # body: mid grey
                v = int(110 + lum * 0.25)
                px[x, y] = (v, v, v, a)
    buf = io.BytesIO(); im.save(buf, "PNG")
    return 'href="data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode() + '"'

svg, n = re.subn(r'href="data:image/png;base64,([A-Za-z0-9+/=]+)"', grey, svg)
open(path, "w").write(svg)
print(f"recoloured {n} sprites")
