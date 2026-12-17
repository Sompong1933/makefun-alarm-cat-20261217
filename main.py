#!/usr/bin/env python3
"""The Clock Gave Up First.

A caption-free visual gag, drawn with nothing but the standard library:
a tiny, utterly exhausted alarm clock blows a trumpet, tickles with a
feather and sweats buckets, while a huge orange cat sleeps blissfully
through all of it -- earplugs in, head pillowed on the clock's own bell.

Everything is rasterised by hand at 2x and box-downsampled to a square
1024x1024 PNG written to /output/entry.png (MAKEFUN_OUTPUT_DIR overrides
the directory for local runs). No text, letters or numbers anywhere:
the clock face carries plain tick dots only.
"""
import math
import os
import struct
import sys
import zlib

SS = 2                      # supersampling factor
SIZE = 1024
W = H = SIZE * SS


def rgb(hexstr):
    return tuple(int(hexstr[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


class Painter:
    """A tiny scanline painter over an RGB byte buffer."""

    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def _row_span(self, y, x0, x1, col, alpha):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(round(x0)))
        x1 = min(W - 1, int(round(x1)))
        if x1 < x0:
            return
        base = y * W * 3
        if alpha >= 1.0:
            self.buf[base + x0 * 3: base + (x1 + 1) * 3] = bytes(col) * (x1 - x0 + 1)
        else:
            keep = 1.0 - alpha
            for x in range(x0, x1 + 1):
                i = base + x * 3
                self.buf[i] = int(self.buf[i] * keep + col[0] * alpha)
                self.buf[i + 1] = int(self.buf[i + 1] * keep + col[1] * alpha)
                self.buf[i + 2] = int(self.buf[i + 2] * keep + col[2] * alpha)

    def fill_rect(self, x, y, w, h, col, alpha=1.0):
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._row_span(yy, x * SS, (x + w) * SS - 1, col, alpha)

    def gradient_down(self, x, y, w, h, top, bottom):
        steps = max(1, int(h * SS))
        for i in range(steps):
            col = mix(top, bottom, i / max(1, steps - 1))
            self._row_span(int(y * SS) + i, x * SS, (x + w) * SS - 1, col, 1.0)

    def disc(self, cx, cy, r, col, alpha=1.0):
        self.ellipse(cx, cy, r, r, col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=1.0):
        for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
            t = (yy / SS - cy) / ry
            if abs(t) > 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            self._row_span(yy, (cx - dx) * SS, (cx + dx) * SS, col, alpha)

    def polygon(self, pts, col, alpha=1.0):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            py = yy / SS
            nodes = []
            for i in range(len(pts)):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % len(pts)]
                if (y0 <= py < y1) or (y1 <= py < y0):
                    nodes.append(x0 + (py - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._row_span(yy, nodes[i] * SS, nodes[i + 1] * SS, col, alpha)

    def stroke(self, pts, width, col, alpha=1.0):
        """Thick polyline: stamp discs along every segment."""
        r = width / 2.0
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            dist = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, int(dist * SS / 2))
            for s in range(steps + 1):
                t = s / steps
                self.disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r, col, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col, alpha=1.0):
        pts = []
        steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.stroke(pts, width, col, alpha)

    def ring(self, cx, cy, r, width, col, alpha=1.0):
        self.arc(cx, cy, r, r, 0, math.tau, width, col, alpha)

    def bezier(self, p0, p1, p2, p3, width, col, alpha=1.0):
        pts = []
        for s in range(41):
            t = s / 40
            mt = 1 - t
            x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
            y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
            pts.append((x, y))
        self.stroke(pts, width, col, alpha)

    def teardrop(self, cx, cy, r, col, alpha=1.0):
        self.disc(cx, cy + r * 0.35, r * 0.72, col, alpha)
        self.polygon([(cx - r * 0.62, cy + r * 0.45), (cx + r * 0.62, cy + r * 0.45),
                      (cx, cy - r * 1.25)], col, alpha)


INK = rgb("3a2a33")
CREAM = rgb("fff6e3")
CAT = rgb("f59a3c")
CAT_DARK = rgb("d97a26")
CAT_LIGHT = rgb("ffc27d")
BELLY = rgb("ffe3c2")
PINK = rgb("f7a8b8")
RED = rgb("e4574d")
RED_DARK = rgb("b83a34")
GOLD = rgb("f2b63c")
GOLD_DARK = rgb("c98a1e")
TEAL = rgb("3e8e8a")
WATER = rgb("6fc3df")


def draw_room(p):
    # dawn wall, floor, skirting, round rug
    p.gradient_down(0, 0, SIZE, 760, rgb("ffe9c9"), rgb("ffd9a8"))
    p.fill_rect(0, 760, SIZE, SIZE - 760, rgb("b97e56"))
    p.fill_rect(0, 760, SIZE, 14, rgb("9c6640"))
    for i in range(5):
        p.fill_rect(0, 812 + i * 46, SIZE, 5, rgb("a06a45"), 0.55)
    p.ellipse(560, 872, 470, 118, rgb("7fb5ad"))
    p.ellipse(560, 872, 410, 96, rgb("93c6bd"))
    p.ellipse(560, 872, 330, 72, rgb("a8d4cb"))
    # window with a rising sun, top right: morning is definitely here
    p.fill_rect(742, 66, 216, 252, rgb("8a5a3b"))
    p.fill_rect(758, 82, 184, 220, rgb("bfe6f2"))
    p.disc(884, 238, 44, rgb("ffd94d"))
    p.disc(884, 238, 58, rgb("ffd94d"), 0.25)
    p.fill_rect(758, 252, 184, 50, rgb("8fd0a8"))
    p.fill_rect(844, 82, 12, 220, rgb("8a5a3b"))
    p.fill_rect(758, 184, 184, 12, rgb("8a5a3b"))
    # sun rays spilling in
    p.polygon([(758, 302), (942, 302), (760, 700), (520, 700)], rgb("fff3c4"), 0.20)
    # a small picture frame, crooked from all the ringing
    p.polygon([(96, 120), (268, 96), (282, 238), (110, 262)], rgb("8a5a3b"))
    p.polygon([(114, 134), (254, 114), (266, 224), (126, 244)], rgb("cfeaf2"))
    p.disc(196, 168, 26, rgb("ffd94d"))
    p.polygon([(126, 244), (190, 186), (240, 226), (266, 224)], rgb("8fd0a8"))


def draw_cat(p):
    # tail first (behind body), curling with a striped tip
    p.bezier((872, 812), (980, 800), (986, 668), (912, 640), 54, CAT)
    p.disc(928, 652, 30, CAT_DARK)
    p.disc(912, 640, 27, CAT)
    # huge sprawled body
    p.ellipse(640, 756, 292, 158, CAT)
    p.ellipse(628, 788, 196, 104, BELLY)
    # back stripes
    for x, y, ln in ((520, 632, 54), (612, 612, 62), (706, 620, 58), (792, 652, 50)):
        p.stroke([(x, y), (x + 10, y + ln)], 20, CAT_DARK, 0.75)
    # hind paw kicked out, toe beans up
    p.ellipse(884, 852, 74, 44, CAT)
    for dx, dy in ((-34, -16), (0, -26), (34, -16)):
        p.disc(884 + dx, 852 + dy, 13, PINK)
    p.ellipse(884, 866, 24, 16, PINK)
    # front leg draped over the belly, paw dangling
    p.bezier((470, 720), (420, 800), (452, 866), (520, 884), 58, CAT)
    p.ellipse(528, 884, 42, 30, CAT_LIGHT)
    for dx in (-18, 0, 18):
        p.stroke([(528 + dx, 866), (528 + dx, 884)], 5, CAT_DARK, 0.8)
    # head, resting sideways, blissful
    p.disc(450, 648, 128, CAT)
    # ears (one flopped flat over the earplug)
    p.polygon([(364, 576), (340, 462), (444, 524)], CAT)
    p.polygon([(374, 556), (360, 492), (420, 528)], PINK)
    p.polygon([(504, 540), (592, 470), (572, 596)], CAT)
    p.polygon([(514, 540), (568, 496), (556, 572)], PINK)
    # forehead stripes
    for dx in (-38, 0, 38):
        p.stroke([(450 + dx, 532), (450 + dx, 574)], 15, CAT_DARK, 0.8)
    # muzzle, nose, contented smile, whiskers
    p.ellipse(450, 706, 74, 48, BELLY)
    p.polygon([(434, 678), (466, 678), (450, 696)], rgb("e86a7d"))
    p.arc(434, 694, 20, 15, 0.15 * math.pi, 0.95 * math.pi, 6, INK)
    p.arc(466, 694, 20, 15, 0.05 * math.pi, 0.85 * math.pi, 6, INK)
    for side in (-1, 1):
        for dy, tilt in ((-8, -16), (8, 4), (24, 22)):
            p.stroke([(450 + side * 56, 692 + dy),
                      (450 + side * 168, 692 + dy + tilt)], 5, rgb("ffffff"), 0.9)
    # closed happy eyes (upward arcs) and rosy cheeks
    p.arc(388, 640, 30, 20, 1.08 * math.pi, 1.92 * math.pi, 9, INK)
    p.arc(512, 640, 30, 20, 1.08 * math.pi, 1.92 * math.pi, 9, INK)
    p.ellipse(360, 688, 30, 17, PINK, 0.65)
    p.ellipse(540, 688, 30, 17, PINK, 0.65)
    # earplugs with a dangling cord: the whole joke in one prop
    p.disc(344, 622, 21, rgb("ff5f8f"))
    p.disc(344, 622, 10, rgb("ffd1de"))
    p.disc(558, 606, 21, rgb("ff5f8f"))
    p.disc(558, 606, 10, rgb("ffd1de"))
    p.bezier((344, 640), (352, 734), (432, 764), (504, 724), 6, rgb("ff5f8f"))
    p.bezier((558, 624), (592, 700), (572, 760), (522, 780), 6, rgb("ff5f8f"))
    # dream bubble: a tiny fish, because of course
    p.disc(628, 420, 17, rgb("ffffff"), 0.9)
    p.disc(672, 372, 26, rgb("ffffff"), 0.9)
    p.ellipse(748, 300, 86, 62, rgb("ffffff"), 0.95)
    p.ellipse(732, 304, 44, 26, rgb("7fc8e8"))
    p.polygon([(772, 304), (814, 278), (814, 330)], rgb("5aa9d6"))
    p.disc(710, 296, 6, INK)
    p.arc(700, 312, 12, 9, 0.1 * math.pi, 0.9 * math.pi, 4, INK)


def draw_clock(p):
    cx, cy, r = 168, 646, 110
    # tangled cord around its feet, plug trailing off
    p.bezier((150, 806), (60, 850), (120, 916), (226, 896), 11, INK)
    p.bezier((226, 896), (320, 878), (300, 936), (392, 922), 11, INK)
    p.polygon([(392, 906), (428, 914), (424, 940), (388, 932)], INK)
    p.stroke([(424, 918), (448, 916)], 7, GOLD_DARK)
    p.stroke([(422, 932), (446, 934)], 7, GOLD_DARK)
    # spindly legs, knees buckling
    p.stroke([(152, 740), (128, 806), (112, 852)], 17, RED_DARK)
    p.stroke([(242, 740), (272, 800), (300, 838)], 17, RED_DARK)
    p.ellipse(104, 858, 34, 15, INK)
    p.ellipse(308, 844, 34, 15, INK)
    # the bell the cat is using as a pillow (drawn before the head rests on it
    # is impossible here, so it sits just left of the cat's cheek, squashed)
    p.ellipse(268, 516, 72, 42, GOLD)
    p.ellipse(268, 504, 72, 38, GOLD)
    p.stroke([(222, 490), (248, 520), (234, 544)], 6, GOLD_DARK)   # crack
    p.stroke([(248, 520), (278, 532)], 6, GOLD_DARK)
    p.disc(268, 466, 13, GOLD_DARK)
    # drooping far bell, hanging by a bent stalk
    p.stroke([(120, 548), (76, 512), (62, 560)], 13, GOLD_DARK)
    p.ellipse(64, 596, 46, 58, GOLD)
    p.ellipse(64, 640, 40, 16, GOLD_DARK)
    # body: red rim, cream face, tick dots only (no numerals)
    p.disc(cx, cy, r + 16, RED)
    p.arc(cx, cy, r + 16, r + 16, 0.15 * math.pi, 0.85 * math.pi, 10, RED_DARK, 0.55)
    p.disc(cx, cy, r, CREAM)
    for i in range(12):
        a = i * math.tau / 12
        big = i % 3 == 0
        p.disc(cx + (r - 20) * math.cos(a), cy + (r - 20) * math.sin(a),
               9 if big else 5.5, INK if big else rgb("9a8a92"))
    # hammer between the bells, bent and defeated
    p.stroke([(cx, cy - r - 14), (cx - 6, cy - r - 52)], 10, GOLD_DARK)
    p.disc(cx - 8, cy - r - 58, 14, GOLD)
    # hands drooping like a moustache of surrender
    p.stroke([(cx, cy), (cx - 52, cy + 40)], 13, INK)
    p.stroke([(cx, cy), (cx + 58, cy + 34)], 10, INK)
    p.disc(cx, cy, 12, RED)
    # exhausted face: half-mast eyelids, wavy mouth, tongue of effort
    p.arc(cx - 44, cy - 34, 24, 17, 1.05 * math.pi, 1.95 * math.pi, 8, INK)
    p.arc(cx + 44, cy - 34, 24, 17, 1.05 * math.pi, 1.95 * math.pi, 8, INK)
    p.stroke([(cx - 70, cy - 66), (cx - 24, cy - 54)], 8, INK)    # worried brows
    p.stroke([(cx + 70, cy - 66), (cx + 24, cy - 54)], 8, INK)
    wave = [(cx - 34 + i * 8.5, cy + 62 + (7 if i % 2 else -7)) for i in range(9)]
    p.stroke(wave, 7, INK)
    p.ellipse(cx + 6, cy + 86, 17, 22, PINK)
    p.stroke([(cx + 6, cy + 70), (cx + 6, cy + 100)], 4, rgb("e87f95"))
    p.ellipse(cx - 78, cy + 30, 22, 13, PINK, 0.7)
    p.ellipse(cx + 78, cy + 30, 22, 13, PINK, 0.7)
    # sweat flying everywhere
    for x, y, s in ((64, 452, 17), (330, 440, 15), (96, 392, 13),
                    (300, 386, 12), (196, 420, 14)):
        p.teardrop(x, y, s, WATER, 0.95)
    # dizzy stars orbiting its head
    for x, y in ((104, 430), (292, 424), (198, 386)):
        p.stroke([(x - 13, y), (x + 13, y)], 6, GOLD)
        p.stroke([(x, y - 13), (x, y + 13)], 6, GOLD)
    # left arm blowing a tiny trumpet straight at the cat's earplug;
    # the sound arcs bounce off it, which is the whole problem
    p.bezier((258, 690), (282, 672), (292, 660), (302, 652), 20, RED_DARK)
    p.disc(304, 650, 16, CREAM)
    p.polygon([(308, 638), (376, 604), (376, 678), (308, 662)], GOLD)
    p.ellipse(376, 641, 15, 39, GOLD_DARK)
    p.ellipse(376, 641, 9, 28, rgb("8a5f10"))
    for rr in (30, 56, 82):
        p.arc(390, 641, rr, rr * 0.94, math.pi - 0.66, math.pi + 0.66, 9, TEAL, 0.8)
    # right arm tickling the cat's dangling paw with a feather
    p.bezier((104, 690), (66, 762), (120, 828), (196, 842), 20, RED_DARK)
    p.disc(202, 842, 16, CREAM)
    p.stroke([(210, 838), (486, 876)], 6, rgb("ffffff"))
    for i in range(9):
        t = i / 8
        x = 244 + t * 226
        y = 844 + t * 30
        p.ellipse(x + 8, y - 15, 27 - t * 8, 13, rgb("bfe3f5"), 0.95)
        p.ellipse(x + 8, y + 14, 25 - t * 8, 12, rgb("9fd2ee"), 0.95)
    # tipped-over empty bucket: the water already failed too
    p.polygon([(58, 918), (150, 900), (164, 962), (70, 976)], TEAL)
    p.ellipse(104, 908, 48, 15, rgb("2f6f6b"))
    p.ellipse(196, 966, 62, 13, WATER, 0.65)
    p.ellipse(120, 982, 40, 9, WATER, 0.5)


def draw_scene():
    p = Painter()
    draw_room(p)
    # soft ground shadows
    p.ellipse(620, 902, 330, 40, rgb("000000"), 0.13)
    p.ellipse(200, 876, 150, 26, rgb("000000"), 0.13)
    draw_cat(p)
    draw_clock(p)
    return p.buf


def downsample(buf):
    """Box-average the 2x buffer down to 1024x1024."""
    out = bytearray(SIZE * SIZE * 3)
    stride = W * 3
    for y in range(SIZE):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
            o += 3
    return bytes(out)


def write_png(path, rgb_bytes):
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb_bytes[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    n = write_png(path, downsample(draw_scene()))
    print(f"wrote {path} {SIZE}x{SIZE} {n} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
