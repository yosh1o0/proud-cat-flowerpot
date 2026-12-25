#!/usr/bin/env python3
"""Original stdlib-only illustration: proud cat, obvious crime scene.

Bright morning in a sunlit room. A large orange tabby sits tall and
serene on a round rug, chin raised, eyelids lowered in regal contempt,
one paw lifted mid-groom as if nothing in the world has happened. Beside
it lies the evidence: a big terracotta flowerpot on its side, soil
spilled in a wide fan, the plant sprawled across the floorboards, and a
trail of muddy paw prints leading straight back to the cat, which wears
a leaf on its head and soil on its cheek. No lettering anywhere.
Rendered procedurally at 2x supersampling to a 1024x1024 PNG.

Revision note: the first render's paw-print trail was too small to read
and the tail kinked at the corner. The prints were enlarged and pulled
onto the rug, the tail curve smoothed, hind paws added at the haunches,
the pot's base band softened, and the leaf on the cat's head enlarged.
"""
import math, os, struct, zlib

S = 2
W = H = 1024
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)
_TABLES = {}

def C(h):
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

INK = C("3a2a1c"); WHITE = C("ffffff"); CREAM = C("fff6e8")

def blend(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))

def span(x0, x1, y, col, alpha=1.0):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    o = (y * SW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 1.0:
        buf[o:o + n * 3] = bytes(col) * n
    else:
        seg = bytes(buf[o:o + n * 3])
        out = bytearray(n * 3)
        key = (col, alpha)
        tables = _TABLES.get(key)
        if tables is None:
            tables = [bytes(int(v * (1 - alpha) + col[ch] * alpha)
                            for v in range(256)) for ch in range(3)]
            _TABLES[key] = tables
        for ch in range(3):
            out[ch::3] = seg[ch::3].translate(tables[ch])
        buf[o:o + n * 3] = out

def rect(x, y, w, h, col, alpha=1.0):
    for yy in range(int(y * S), int((y + h) * S)):
        span(x * S, (x + w) * S - 1, yy, col, alpha)

def rrect(x, y, w, h, r, col, alpha=1.0):
    rect(x + r, y, w - 2 * r, h, col, alpha)
    rect(x, y + r, w, h - 2 * r, col, alpha)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)]:
        ellipse(cx, cy, r, r, col, alpha)

def grad(y0, y1, top, bot):
    for y in range(int(y0), int(y1)):
        rect(0, y, W, 1, blend(top, bot, (y - y0) / max(1, y1 - y0)))

def ellipse(cx, cy, rx, ry, col, alpha=1.0):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        dy = (yy / S - cy) / ry
        if abs(dy) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1 - dy * dy))
        span((cx - dx) * S, (cx + dx) * S, yy, col, alpha)

def rellipse(cx, cy, rx, ry, deg, col, alpha=1.0):
    a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
    R = max(rx, ry)
    A = (ca / rx) ** 2 + (sa / ry) ** 2
    for yy in range(int((cy - R) * S), int((cy + R) * S) + 1):
        py = yy / S - cy
        B = 2 * py * ca * sa * (1 / rx**2 - 1 / ry**2)
        Cc = (py * sa / rx) ** 2 + (py * ca / ry) ** 2 - 1
        disc = B * B - 4 * A * Cc
        if disc < 0:
            continue
        root = math.sqrt(disc)
        span((cx + (-B - root) / (2 * A)) * S,
             (cx + (-B + root) / (2 * A)) * S, yy, col, alpha)

def poly(pts, col, alpha=1.0):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S; xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(xs[i] * S, xs[i + 1] * S, yy, col, alpha)

def line(x1, y1, x2, y2, w, col, alpha=1.0):
    d = math.hypot(x2 - x1, y2 - y1) or 1.0
    nx, ny = -(y2 - y1) / d * w / 2, (x2 - x1) / d * w / 2
    poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
          (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, alpha)
    ellipse(x1, y1, w / 2, w / 2, col, alpha)
    ellipse(x2, y2, w / 2, w / 2, col, alpha)

def curve(pts, w, col, alpha=1.0):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], w, col, alpha)

def arc(cx, cy, r, a0, a1, w, col, alpha=1.0):
    steps = max(8, int(abs(a1 - a0) * r / 4))
    pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
            cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps)))
           for i in range(steps + 1)]
    curve(pts, w, col, alpha)

def paw_print(x, y, s, col, alpha=1.0, deg=0):
    rellipse(x, y, 17 * s, 14 * s, deg, col, alpha)
    for dx, dy in [(-18, -12), (-6, -19), (6, -19), (18, -12)]:
        a = math.radians(deg)
        px = x + (dx * math.cos(a) - dy * math.sin(a)) * s
        py = y + (dx * math.sin(a) + dy * math.cos(a)) * s
        ellipse(px, py, 7 * s, 9 * s, col, alpha)

def leaf(x, y, s, deg, col=C("3f9e4d")):
    rellipse(x, y, 42 * s, 19 * s, deg, INK)
    rellipse(x, y, 37 * s, 15 * s, deg, col)
    a = math.radians(deg)
    line(x - 34 * s * math.cos(a), y - 34 * s * math.sin(a),
         x + 34 * s * math.cos(a), y + 34 * s * math.sin(a),
         4 * s, C("2e7d3a"), 0.8)

def draw():
    # sunlit cream wall, warm floorboards
    grad(0, 720, C("fdf0d5"), C("f9e2b8"))
    grad(720, 1024, C("d9a05f"), C("bd813f"))
    for y in (790, 865, 945):
        rect(0, y, W, 5, C("a9713f"), 0.55)
    for x in (240, 560, 860):
        rect(x, 720, 5, 304, C("a9713f"), 0.35)
    # arched window top-left with sun and hills, light spilling in
    poly([(420, 470), (760, 720), (980, 720), (560, 400)], C("ffe9a8"), 0.35)
    rrect(70, 70, 300, 400, 60, INK)
    rrect(84, 84, 272, 372, 50, C("bfe8f7"))
    ellipse(290, 165, 44, 44, C("ffd94d"))
    ellipse(290, 165, 58, 58, C("ffd94d"), 0.3)
    poly([(84, 456), (84, 360), (180, 300), (270, 380), (356, 330),
          (356, 456)], C("7ed491"))
    poly([(84, 456), (160, 380), (250, 430), (356, 390), (356, 456)],
         C("57c166"))
    rect(212, 84, 14, 372, INK); rect(84, 262, 272, 14, INK)
    # one surviving plant on a wall shelf, top-right, untouched (for now)
    rect(742, 330, 230, 16, INK); rect(742, 330, 230, 10, C("a9713f"))
    poly([(800, 330), (822, 252), (892, 252), (914, 330)], INK)
    poly([(808, 324), (828, 260), (886, 260), (906, 324)], C("4da3e5"))
    curve([(857, 255), (830, 200), (790, 190)], 9, C("2e7d3a"))
    curve([(857, 255), (885, 195), (925, 185)], 9, C("2e7d3a"))
    curve([(857, 255), (857, 185), (845, 150)], 9, C("2e7d3a"))
    leaf(782, 188, 0.95, -25); leaf(932, 182, 0.95, 25, C("57c166"))
    leaf(843, 142, 1.0, -80)
    # round rug under the cat
    ellipse(420, 888, 400, 128, C("4da3e5"))
    ellipse(420, 888, 352, 106, C("7ab8e8"))
    ellipse(420, 888, 272, 78, C("4da3e5"), 0.65)

    soil = C("4a3220"); soil2 = C("65452a")
    # soil fan spilling right from the pot, clumps and stray pebbles
    ellipse(790, 878, 245, 66, soil)
    ellipse(700, 842, 150, 44, soil)
    ellipse(885, 905, 150, 46, soil2)
    ellipse(775, 862, 160, 36, soil2, 0.85)
    for x, y, r in [(585, 905, 13), (975, 838, 12), (920, 792, 10),
                    (640, 788, 9), (815, 942, 13), (990, 920, 9),
                    (555, 845, 8), (730, 962, 10)]:
        ellipse(x, y, r, r * 0.55, soil)
    # sprawled plant: stems and big leaves across the spill
    curve([(845, 790), (905, 735), (965, 745)], 11, C("2e7d3a"))
    curve([(830, 825), (895, 815), (950, 850)], 10, C("2e7d3a"))
    curve([(800, 770), (825, 705), (880, 680)], 10, C("2e7d3a"))
    leaf(975, 748, 1.15, -15); leaf(958, 858, 1.05, 20, C("57c166"))
    leaf(888, 672, 1.1, -35); leaf(700, 900, 0.95, 35)
    leaf(905, 930, 0.9, -45, C("57c166")); leaf(640, 830, 0.8, 60)
    # terracotta shards
    for pts in [[(600, 925), (655, 908), (662, 940), (612, 948)],
                [(905, 955), (958, 942), (965, 972), (918, 978)]]:
        poly(pts, INK)
        cx = sum(p[0] for p in pts) / 4; cy = sum(p[1] for p in pts) / 4
        poly([(cx + (p[0]-cx)*0.8, cy + (p[1]-cy)*0.8) for p in pts],
             C("d1704a"))
    # muddy paw-print trail from the pot straight back to the cat
    paw_print(660, 928, 1.25, soil2, 0.95, -70)
    paw_print(568, 962, 1.25, soil2, 0.92, -95)
    paw_print(482, 938, 1.15, soil, 0.9, -70)
    paw_print(742, 884, 1.1, soil2, 0.95, -55)

    # ---- overturned flowerpot, big and unmistakable ----
    pot = C("d1704a"); pot_d = C("a94f2e"); pot_l = C("e8936b")
    rellipse(760, 742, 138, 104, 16, INK)
    rellipse(760, 742, 128, 95, 16, pot)
    rellipse(728, 705, 96, 52, 16, pot_l)
    rellipse(676, 714, 20, 72, 16, pot_d)              # base band
    rellipse(690, 700, 14, 58, 16, pot_l, 0.55)
    rellipse(866, 782, 44, 88, 16, INK)                # open rim
    rellipse(866, 782, 36, 79, 16, C("f2c49b"))
    rellipse(872, 788, 27, 66, 16, soil)               # soil still inside
    ellipse(880, 752, 12, 10, soil2); ellipse(862, 822, 10, 9, soil2)
    arc(760, 742, 92, 200, 320, 9, pot_d, 0.7)         # pot banding
    curve([(700, 790), (735, 825), (728, 862)], 6, pot_d, 0.8)  # crack

    # ---- the tabby: tall, serene, above it all ----
    fur = C("f09a3e"); fur_d = C("d17a24"); stripe = C("b85f16")
    cream = C("fff1dd")
    # tail curled neatly around the front paws, striped tip
    tail = [(300, 862), (228, 892), (198, 932), (232, 966), (320, 978),
            (410, 970), (462, 952)]
    curve(tail, 56, INK)
    curve(tail, 44, fur)
    for x, y in [(228, 938), (285, 962), (355, 968)]:
        ellipse(x, y, 15, 24, stripe)
    ellipse(462, 952, 30, 24, cream)
    # haunches and upright body, chest out
    ellipse(288, 822, 122, 102, INK); ellipse(288, 822, 112, 93, fur)
    ellipse(552, 822, 118, 100, INK); ellipse(552, 822, 108, 91, fur)
    rellipse(420, 672, 152, 222, 0, INK)
    rellipse(420, 672, 142, 212, 0, fur)
    rellipse(420, 718, 90, 158, 0, cream)              # cream chest
    for y in (580, 640, 700):                          # flank stripes
        arc(306, y, 40, -55, 55, 13, stripe)
        arc(534, y, 40, 125, 235, 13, stripe)
    # left front leg planted; right paw lifted mid-groom, soil on it
    line(372, 790, 368, 912, 60, INK); line(372, 790, 368, 912, 48, fur)
    ellipse(366, 924, 42, 24, INK); ellipse(366, 922, 36, 19, cream)
    for x in (354, 378):
        line(x, 910, x, 932, 5, INK)
    ellipse(238, 902, 48, 24, INK); ellipse(238, 900, 42, 19, cream)  # hind paws
    ellipse(606, 902, 48, 24, INK); ellipse(606, 900, 42, 19, cream)
    for x in (226, 250, 594, 618):
        line(x, 888, x, 910, 5, INK)
    line(486, 720, 552, 628, 58, INK); line(486, 720, 552, 628, 46, fur)
    ellipse(560, 612, 42, 38, INK); ellipse(560, 612, 35, 31, cream)
    for dx, dy in [(-22, -26), (0, -34), (22, -26)]:
        ellipse(560 + dx, 612 + dy, 12, 15, INK)
        ellipse(560 + dx, 612 + dy, 9, 12, C("ffb3c1"))
    ellipse(560, 622, 17, 13, C("ffb3c1"))             # paw pad
    ellipse(582, 596, 15, 12, soil)                    # soil on the raised paw
    ellipse(540, 640, 10, 8, soil2)
    # ears, tall and alert
    poly([(318, 392), (288, 208), (346, 188), (440, 300)], INK)
    poly([(328, 374), (306, 228), (348, 210), (422, 300)], fur)
    poly([(338, 340), (328, 258), (352, 246), (398, 300)], C("ffb3c1"))
    poly([(522, 392), (552, 208), (494, 188), (400, 300)], INK)
    poly([(512, 374), (534, 228), (492, 210), (418, 300)], fur)
    poly([(502, 340), (512, 258), (488, 246), (442, 300)], C("ffb3c1"))
    # head held high, chin up
    ellipse(420, 424, 154, 144, INK)
    ellipse(420, 424, 144, 134, fur)
    for dx in (-48, 0, 48):                            # forehead stripes
        line(420 + dx, 300, 420 + dx, 344, 13, stripe)
    ellipse(420, 492, 88, 58, cream)                   # muzzle
    ellipse(314, 478, 34, 23, C("ffb3c1"), 0.65)
    ellipse(526, 478, 34, 23, C("ffb3c1"), 0.65)
    ellipse(522, 452, 18, 13, soil, 0.85)              # soil smudge on cheek
    ellipse(538, 466, 10, 8, soil2, 0.85)
    # half-lidded eyes looking down its nose at the viewer
    for ex in (352, 488):
        ellipse(ex, 420, 36, 30, INK)
        ellipse(ex, 422, 30, 24, C("7ac74f"))          # green iris
        ellipse(ex, 426, 9, 17, INK)                   # slit pupil, low
        ellipse(ex - 9, 412, 6, 6, WHITE)
        poly([(ex - 38, 398), (ex + 38, 398), (ex + 34, 424),
              (ex - 34, 424)], fur)                    # lowered eyelid
        line(ex - 36, 420, ex + 36, 420, 8, INK)       # lid line
        arc(ex, 384, 34, 215, 325, 8, stripe)          # raised brow stripe
    poly([(403, 472), (437, 472), (420, 492)], C("e56b8c"))   # nose
    arc(402, 494, 18, 15, 160, 6, INK)                 # tiny smug mouth
    arc(438, 494, 18, 20, 165, 6, INK)
    ellipse(420, 524, 24, 11, C("ffb3c1"))             # tongue tip, mid-groom
    for sx in (-1, 1):
        for dy, tilt in [(-8, -16), (6, 0), (20, 16)]:
            line(420 + sx * 70, 480 + dy, 420 + sx * 172, 480 + dy + tilt,
                 5, WHITE, 0.9)
    # teal collar with a blank fish-shaped tag
    arc(420, 528, 112, 28, 152, 30, INK)
    arc(420, 528, 112, 28, 152, 20, C("2e9e8f"))
    ellipse(420, 648, 30, 20, INK); ellipse(420, 648, 24, 15, C("ffd94d"))
    poly([(446, 648), (468, 634), (468, 662)], INK)
    poly([(444, 648), (462, 638), (462, 658)], C("ffd94d"))
    ellipse(410, 644, 4, 4, INK)
    # the leaf it does not know is on its head
    leaf(458, 264, 1.05, -32, C("57c166"))

def save(path):
    raw = bytearray()
    stride = SW * 3
    for y in range(H):
        raw.append(0)
        r0 = (y * S) * stride
        row0 = bytes(buf[r0:r0 + stride])
        row1 = bytes(buf[r0 + stride:r0 + 2 * stride])
        out = bytearray(W * 3)
        for ch in range(3):
            a = row0[ch::6]; b = row0[ch+3::6]
            c = row1[ch::6]; d = row1[ch+3::6]
            out[ch::3] = bytes((p + q + r + s) >> 2
                               for p, q, r, s in zip(a, b, c, d))
        raw += out
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    print(f"Wrote {path} {W}x{H} {len(png)} bytes")

def main():
    draw()
    out = os.environ.get("ENTRY_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    save(os.path.join(out, "entry.png"))

if __name__ == "__main__":
    main()
