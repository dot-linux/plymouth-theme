#!/usr/bin/env python3
"""Draws the images of the Dot boot splash (dot-logo) with the standard library only.

    tools/make-assets.py DOT-ICON-WHITE.SVG [OUT_DIR]     # OUT_DIR defaults to dot-logo/

DOT-ICON-WHITE.SVG is the white icon variant of the Dot logo (`branding/logo/dot-icon-white.svg`
in the `dot` repository): seven rings of big dots, which stay clean at the size of a splash. The
full halftone ring has dots too small for that and turns into noise when it is scaled down.

The logo and the progress bar are drawn at every size the splash may show them at, so the script
picks one and never scales them (scaling is what blurred the first version):

  logo-N.png           N x N        the logo, for N in SIZES
  track-N.png          the empty progress bar that goes with logo-N.png
  fill-N.png           its filled part (the only image the script stretches, horizontally)
The disk password prompt is drawn at twice its size and scaled down by the script:

  box.png              580 x 156  the panel of the disk password prompt
  entry.png            400 x 60   the field inside it
  bullet.png           14 x 14    one typed character
  lock.png             88 x 88    the padlock beside the field
"""
import math
import os
import re
import struct
import sys
import zlib

SS = 4  # samples per pixel along each axis

# Logo sizes in pixels; the script holds the same list.
SIZES = (96, 112, 128, 144, 160, 176, 192, 224, 256, 288, 320, 384)


def bar_size(logo_size):
    """The progress bar under a logo of that size: as wide as the logo and a tenth, a few pixels high."""
    return round(logo_size * 1.1), max(4, round(logo_size / 32))


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [[0.0, 0.0, 0.0, 0.0] for _ in range(w * h)]  # straight RGBA, 0..1

    def paint(self, coverage, rgb, alpha=1.0, box=None):
        """Composites the colour over the canvas where coverage(x, y) (0..1 for a sample point) says."""
        x0, y0, x1, y1 = box or (0, 0, self.w, self.h)
        for py in range(max(0, int(y0) - 1), min(self.h, int(y1) + 2)):
            for px in range(max(0, int(x0) - 1), min(self.w, int(x1) + 2)):
                hit = 0.0
                for sy in range(SS):
                    for sx in range(SS):
                        hit += coverage(px + (sx + 0.5) / SS, py + (sy + 0.5) / SS)
                a = alpha * hit / (SS * SS)
                if a <= 0:
                    continue
                d = self.px[py * self.w + px]
                out = a + d[3] * (1 - a)
                for i in range(3):
                    d[i] = (rgb[i] * a + d[i] * d[3] * (1 - a)) / out
                d[3] = out

    def clear(self, coverage, box):
        """Cuts a hole: removes alpha where coverage says."""
        x0, y0, x1, y1 = box
        for py in range(max(0, int(y0) - 1), min(self.h, int(y1) + 2)):
            for px in range(max(0, int(x0) - 1), min(self.w, int(x1) + 2)):
                hit = sum(coverage(px + (sx + 0.5) / SS, py + (sy + 0.5) / SS) for sy in range(SS) for sx in range(SS))
                self.px[py * self.w + px][3] *= 1 - hit / (SS * SS)

    def save(self, path):
        rows = bytearray()
        for y in range(self.h):
            rows.append(0)
            for x in range(self.w):
                r, g, b, a = self.px[y * self.w + x]
                rows += bytes((round(r * 255), round(g * 255), round(b * 255), round(a * 255)))

        def chunk(kind, data):
            c = struct.pack(">I", len(data)) + kind + data
            return c + struct.pack(">I", zlib.crc32(kind + data))

        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b""))


def rounded_rect(x0, y0, x1, y1, r):
    def inside(x, y):
        cx = min(max(x, x0 + r), x1 - r)
        cy = min(max(y, y0 + r), y1 - r)
        return 1.0 if x0 <= x <= x1 and y0 <= y <= y1 and (x - cx) ** 2 + (y - cy) ** 2 <= r * r else 0.0
    return inside


def circle(cx, cy, r):
    return lambda x, y: 1.0 if (x - cx) ** 2 + (y - cy) ** 2 <= r * r else 0.0


def ring_top(cx, cy, r_out, r_in):
    """The upper half of a ring, for the shackle of the padlock."""
    return lambda x, y: 1.0 if y <= cy and r_in * r_in <= (x - cx) ** 2 + (y - cy) ** 2 <= r_out * r_out else 0.0


def union(*shapes):
    return lambda x, y: 1.0 if any(s(x, y) for s in shapes) else 0.0


WHITE = (1.0, 1.0, 1.0)


def logo(svg, path, size=512):
    text = open(svg).read()
    circles = [(float(x), float(y), float(r)) for x, y, r in
               re.findall(r'cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"', text)]
    if not circles:
        sys.exit(f"{svg}: no circles; is it the halftone ring of the Dot logo?")
    s = size / 512
    c = Canvas(size, size)
    for cx, cy, r in circles:
        cx, cy, r = cx * s, cy * s, r * s
        c.paint(circle(cx, cy, r), WHITE, 1.0, (cx - r, cy - r, cx + r, cy + r))
    c.save(path)


def bar(path, alpha, w=400, h=8):
    c = Canvas(w, h)
    c.paint(rounded_rect(0, 0, w, h, h / 2), WHITE, alpha)
    c.save(path)


def box(path, w=580, h=156):
    c = Canvas(w, h)
    c.paint(rounded_rect(0, 0, w, h, 28), WHITE, 0.10)                     # a hairline edge
    c.paint(rounded_rect(2, 2, w - 2, h - 2, 26), (0.086, 0.086, 0.106), 0.96)  # the panel
    c.save(path)


def entry(path, w=400, h=60):
    c = Canvas(w, h)
    c.paint(rounded_rect(0, 0, w, h, 16), WHITE, 0.12)
    c.save(path)


def bullet(path, d=14):
    c = Canvas(d, d)
    c.paint(circle(d / 2, d / 2, d / 2 - 0.5), WHITE, 0.95)
    c.save(path)


def lock(path, s=88):
    c = Canvas(s, s)
    body = rounded_rect(16, 40, 72, 80, 9)
    shackle = union(ring_top(44, 40, 21, 13), rounded_rect(23, 38, 31, 46, 0), rounded_rect(57, 38, 65, 46, 0))
    c.paint(union(body, shackle), WHITE, 0.9)
    c.clear(union(circle(44, 56, 5.5), rounded_rect(41.5, 56, 46.5, 68, 2.5)), (36, 48, 52, 70))  # keyhole
    c.save(path)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dot-logo")
    for old in ("logo.png", "progress-track.png", "progress-fill.png"):
        if os.path.exists(os.path.join(out, old)):
            os.remove(os.path.join(out, old))
    for size in SIZES:
        logo(sys.argv[1], os.path.join(out, f"logo-{size}.png"), size)
        w, h = bar_size(size)
        bar(os.path.join(out, f"track-{size}.png"), 0.22, w, h)
        bar(os.path.join(out, f"fill-{size}.png"), 0.95, w, h)
    box(os.path.join(out, "box.png"))
    entry(os.path.join(out, "entry.png"))
    bullet(os.path.join(out, "bullet.png"))
    lock(os.path.join(out, "lock.png"))
    total = 0
    for name in sorted(os.listdir(out)):
        if name.endswith(".png"):
            total += os.path.getsize(os.path.join(out, name))
    print(f"{len([n for n in os.listdir(out) if n.endswith('.png')])} images, {total} bytes")


if __name__ == "__main__":
    main()
