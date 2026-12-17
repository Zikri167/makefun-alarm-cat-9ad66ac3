#!/usr/bin/env python3
"""A very determined alarm clock versus an absolutely unbothered orange cat.
Pure-stdlib deterministic rasterizer; writes a 1024x1024 PNG.
"""
import math, os, struct, sys, zlib

S = 2                 # supersampling factor
W = H = 1024
SW, SH = W * S, H * S
buf = bytearray(SW * SH * 3)

INK   = (38, 30, 46)
TEAL  = (18, 92, 102)
TEAL2 = (24, 116, 124)
CREAM = (255, 243, 214)
WOOD  = (176, 106, 62)
WOOD2 = (198, 128, 76)
RED   = (226, 48, 52)
RED_D = (178, 30, 42)
ORANGE= (245, 140, 40)
ORANGE_D=(214, 102, 26)
BELLY = (255, 226, 180)
PINK  = (244, 114, 160)
PURPLE= (124, 78, 196)
YELLOW= (255, 196, 40)
WHITE = (255, 255, 255)
BLUE  = (120, 210, 240)

def span(y, x0, x1, c):
    if y < 0 or y >= SH: return
    x0 = max(0, int(x0)); x1 = min(SW - 1, int(x1))
    if x1 < x0: return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)

def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S - 1, c)

def ellipse(cx, cy, rx, ry, c, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    R = max(rx, ry)
    y0, y1 = int((cy - R) * S), int((cy + R) * S)
    x0, x1 = int((cx - R) * S), int((cx + R) * S)
    for yy in range(max(0, y0), min(SH, y1 + 1)):
        dy = (yy / S - cy)
        run = None
        for xx in range(max(0, x0), min(SW, x1 + 1)):
            dx = (xx / S - cx)
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            inside = u * u + v * v <= 1.0
            if inside and run is None: run = xx
            if not inside and run is not None:
                span(yy, run, xx - 1, c); run = None
        if run is not None: span(yy, run, min(SW - 1, x1), c)

def circle(cx, cy, r, c): ellipse(cx, cy, r, r, c)

def poly(pts, c):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(max(0, int(min(ys))), min(SH, int(max(ys)) + 1)):
        xs = []
        n = len(p)
        for i in range(n):
            x1, y1 = p[i]; x2, y2 = p[(i + 1) % n]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i], xs[i + 1], c)

def capsule(x1, y1, x2, y2, w, c):
    r = w / 2
    x0, x3 = int((min(x1, x2) - r) * S), int((max(x1, x2) + r) * S)
    y0, y3 = int((min(y1, y2) - r) * S), int((max(y1, y2) + r) * S)
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy or 1
    for yy in range(max(0, y0), min(SH, y3 + 1)):
        py = yy / S; run = None
        for xx in range(max(0, x0), min(SW, x3 + 1)):
            px = xx / S
            t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / L2))
            ddx, ddy = px - (x1 + t * dx), py - (y1 + t * dy)
            inside = ddx * ddx + ddy * ddy <= r * r
            if inside and run is None: run = xx
            if not inside and run is not None:
                span(yy, run, xx - 1, c); run = None
        if run is not None: span(yy, run, min(SW - 1, x3), c)

def arc(cx, cy, r, a0, a1, w, c):
    # thick arc, angles in radians, drawn as many small capsules
    steps = max(8, int(abs(a1 - a0) * r / 4))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        pt = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev: capsule(prev[0], prev[1], pt[0], pt[1], w, c)
        prev = pt

def outlined_ellipse(cx, cy, rx, ry, c, rot=0.0, ow=9):
    ellipse(cx, cy, rx + ow, ry + ow, INK, rot)
    ellipse(cx, cy, rx, ry, c, rot)

def outlined_circle(cx, cy, r, c, ow=9):
    circle(cx, cy, r + ow, INK); circle(cx, cy, r, c)

def outlined_poly(pts, c, ow=9):
    # fat ink strokes along edges under the fill give a cartoon outline
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        capsule(a[0], a[1], b[0], b[1], ow * 2, INK)
    poly(pts, c)

# ---------------- scene pieces ----------------
def background():
    rect(0, 0, W, H, TEAL)
    # subtle wall panels
    for x in (300, 560, 820):
        rect(x, 0, 6, 760, TEAL2)
    # arched window, upper left (rounded arch sampled as a polygon)
    arch = [(64, 438), (64, 235)] + [(200 + 136 * math.cos(a), 235 + 150 * math.sin(a))
           for a in [math.pi + i * math.pi / 14 for i in range(15)]] + [(336, 438)]
    outlined_poly(arch, (255, 214, 120), 10)
    circle(200, 330, 96, (255, 150, 50))
    circle(200, 330, 72, YELLOW)
    rect(66, 402, 268, 36, (255, 150, 50))
    capsule(200, 92, 200, 438, 12, INK)
    capsule(66, 282, 334, 282, 12, INK)
    # small crescent moon + stars, top right (still half night for the cat)
    circle(918, 118, 36, YELLOW)
    circle(938, 104, 32, TEAL)
    for sx, sy in ((790, 90), (850, 180), (700, 150)):
        poly([(sx, sy - 18), (sx + 6, sy - 6), (sx + 18, sy), (sx + 6, sy + 6),
              (sx, sy + 18), (sx - 6, sy + 6), (sx - 18, sy), (sx - 6, sy - 6)], CREAM)
    # small framed paw-print picture on the wall
    outlined_circle(545, 178, 62, CREAM, 9)
    ellipse(545, 196, 24, 18, PINK)
    for dx, dy in ((-34, -16), (-12, -30), (12, -30), (34, -16)):
        ellipse(545 + dx, 178 + dy, 10, 14, PINK)
    # floor
    rect(0, 752, W, H - 752, WOOD)
    rect(0, 752, W, 12, INK)
    for i, y in enumerate((812, 878, 950)):
        rect(0, y, W, 7, WOOD2)
    for x in (140, 430, 720, 950):
        rect(x, 764, 7, 260, WOOD2)
    # oval rug
    outlined_ellipse(560, 905, 450, 92, (150, 52, 92), 0, 8)
    ellipse(560, 905, 392, 68, (196, 84, 120))

def sweat(x, y, s=1.0, flip=1):
    pts = [(x, y - 26 * s), (x + 17 * s * flip, y + 8 * s), (x + 8 * s * flip, y + 24 * s),
           (x - 12 * s * flip, y + 22 * s), (x - 18 * s * flip, y + 2 * s)]
    outlined_poly(pts, BLUE, 5)
    circle(x - 4 * s, y + 8 * s, 5 * s, WHITE)

def motion_arc(cx, cy, r, a0, a1, c=CREAM, w=10):
    arc(cx, cy, r, a0, a1, w, c)

def draw_cat(cx, cy, scale=1.0, earmuff=True):
    """Giant blissful orange tabby, curled asleep. Head at left of body."""
    s = scale
    # body
    outlined_ellipse(cx + 95 * s, cy + 40 * s, 265 * s, 185 * s, ORANGE, -0.06, 10 * s)
    # belly
    ellipse(cx + 120 * s, cy + 105 * s, 165 * s, 105 * s, BELLY, -0.05)
    # back stripes
    for i, dx in enumerate((0, 80, 160, 235)):
        capsule(cx + dx * s, cy - 128 * s + abs(i - 1.5) * 16 * s,
                cx + (dx - 18) * s, cy - 62 * s + abs(i - 1.5) * 16 * s, 17 * s, ORANGE_D)
    # hind paw with toe beans
    outlined_ellipse(cx + 275 * s, cy + 178 * s, 72 * s, 44 * s, ORANGE, 0.25, 8 * s)
    for dx in (-30, 0, 30):
        ellipse(cx + (275 + dx) * s, cy + 168 * s, 13 * s, 17 * s, PINK)
    ellipse(cx + 275 * s, cy + 198 * s, 24 * s, 15 * s, PINK)
    # tail curling around the front of the belly, tip tucked by the paw
    arc(cx + 150 * s, cy + 95 * s, 150 * s, 0.15, 2.35, 54 * s, INK)
    arc(cx + 150 * s, cy + 95 * s, 150 * s, 0.15, 2.35, 38 * s, ORANGE)
    for a in (0.55, 1.15, 1.75):
        x = cx + 150 * s + 150 * s * math.cos(a); y = cy + 95 * s + 150 * s * math.sin(a)
        capsule(x, y - 16 * s, x + 8 * s, y + 16 * s, 13 * s, ORANGE_D)
    # ears
    outlined_poly([(cx - 215 * s, cy - 95 * s), (cx - 245 * s, cy - 215 * s), (cx - 120 * s, cy - 160 * s)], ORANGE, 8 * s)
    outlined_poly([(cx - 60 * s, cy - 160 * s), (cx - 35 * s, cy - 255 * s), (cx + 45 * s, cy - 150 * s)], ORANGE, 8 * s)
    poly([(cx - 205 * s, cy - 125 * s), (cx - 218 * s, cy - 185 * s), (cx - 150 * s, cy - 150 * s)], PINK)
    poly([(cx - 45 * s, cy - 170 * s), (cx - 35 * s, cy - 220 * s), (cx + 15 * s, cy - 160 * s)], PINK)
    # head
    outlined_circle(cx - 115 * s, cy - 55 * s, 148 * s, ORANGE, 10 * s)
    # forehead stripes
    for dx in (-55, 0, 55):
        capsule(cx + (-115 + dx) * s, cy - 195 * s, cx + (-115 + dx) * s, cy - 150 * s, 14 * s, ORANGE_D)
    # cheeks
    ellipse(cx - 185 * s, cy + 5 * s, 42 * s, 28 * s, (255, 170, 130))
    ellipse(cx - 45 * s, cy + 5 * s, 42 * s, 28 * s, (255, 170, 130))
    # closed happy eyes (downward arcs)
    arc(cx - 175 * s, cy - 78 * s, 34 * s, 0.25, math.pi - 0.25, 11 * s, INK)
    arc(cx - 58 * s, cy - 78 * s, 34 * s, 0.25, math.pi - 0.25, 11 * s, INK)
    # nose + smug little smile
    outlined_poly([(cx - 132 * s, cy - 28 * s), (cx - 100 * s, cy - 28 * s), (cx - 116 * s, cy - 8 * s)], PINK, 4 * s)
    arc(cx - 140 * s, cy - 22 * s, 26 * s, 0.3, 2.2, 9 * s, INK)
    arc(cx - 92 * s, cy - 22 * s, 26 * s, 0.95, 2.85, 9 * s, INK)
    # whiskers
    for dy, tilt in ((-18, -14), (2, 0), (22, 14)):
        capsule(cx - 205 * s, cy + dy * s, cx - 272 * s, cy + (dy + tilt) * s, 7 * s, CREAM)
        capsule(cx - 28 * s, cy + dy * s, cx + 62 * s, cy + (dy + tilt) * s, 7 * s, CREAM)
    # front paw tucked under chin
    outlined_ellipse(cx - 150 * s, cy + 105 * s, 78 * s, 42 * s, ORANGE, -0.2, 8 * s)
    for dx in (-28, 2, 32):
        capsule(cx + (-150 + dx) * s, cy + 82 * s, cx + (-150 + dx) * s, cy + 112 * s, 8 * s, ORANGE_D)
    if earmuff:
        # big fluffy earmuff over the ear facing the clock + headband
        arc(cx - 115 * s, cy - 60 * s, 158 * s, math.pi * 0.95, math.pi * 1.75, 26 * s, INK)
        arc(cx - 115 * s, cy - 60 * s, 158 * s, math.pi * 0.95, math.pi * 1.75, 16 * s, PURPLE)
        for i in range(10):  # fluffy scalloped rim
            a = i * math.pi / 5
            circle(cx - 262 * s + 56 * s * math.cos(a), cy - 105 * s + 56 * s * math.sin(a), 20 * s, INK)
        for i in range(10):
            a = i * math.pi / 5
            circle(cx - 262 * s + 56 * s * math.cos(a), cy - 105 * s + 56 * s * math.sin(a), 15 * s, PURPLE)
        outlined_circle(cx - 262 * s, cy - 105 * s, 58 * s, PURPLE, 9 * s)
        circle(cx - 262 * s, cy - 105 * s, 36 * s, PINK)
        circle(cx - 262 * s, cy - 105 * s, 16 * s, CREAM)
    # drool bubble (no letters, ever)
    outlined_circle(cx - 215 * s, cy + 48 * s, 21 * s, (190, 230, 250), 5 * s)
    circle(cx - 222 * s, cy + 40 * s, 6 * s, WHITE)

def draw_clock(cx, cy, scale=1.0, lean=0.0, megaphone=True, exhausted=False):
    s = scale
    # running legs
    if not exhausted:
        capsule(cx - 55 * s, cy + 150 * s, cx - 115 * s, cy + 225 * s, 26 * s, INK)
        capsule(cx + 45 * s, cy + 155 * s, cx + 95 * s, cy + 210 * s, 26 * s, INK)
        outlined_ellipse(cx - 140 * s, cy + 232 * s, 44 * s, 20 * s, RED_D, -0.3, 7 * s)
        outlined_ellipse(cx + 122 * s, cy + 205 * s, 44 * s, 20 * s, RED_D, 0.5, 7 * s)
        motion_arc(cx - 185 * s, cy + 215 * s, 42 * s, 2.6, 4.4, CREAM, 9 * s)
        motion_arc(cx + 150 * s, cy + 250 * s, 42 * s, 3.4, 5.2, CREAM, 9 * s)
    # bells
    for side in (-1, 1):
        bx, by = cx + side * 118 * s, cy - 168 * s
        capsule(cx + side * 62 * s, cy - 118 * s, bx, by + 18 * s, 20 * s, INK)
        outlined_ellipse(bx, by, 72 * s, 46 * s, YELLOW, side * 0.55, 9 * s)
        ellipse(bx - side * 18 * s, by - 14 * s, 30 * s, 15 * s, (255, 226, 130), side * 0.55)
        if not exhausted:
            motion_arc(bx + side * 62 * s, by - 30 * s, 40 * s, -0.6 if side > 0 else 2.2,
                       0.9 if side > 0 else 3.7, CREAM, 10 * s)
            motion_arc(bx + side * 62 * s, by - 30 * s, 58 * s, -0.5 if side > 0 else 2.3,
                       0.8 if side > 0 else 3.6, CREAM, 9 * s)
    # hammer between bells
    capsule(cx, cy - 140 * s, cx + (34 if not exhausted else 6) * s, cy - 205 * s, 15 * s, INK)
    outlined_circle(cx + (40 if not exhausted else 8) * s, cy - 212 * s, 22 * s, RED, 7 * s)
    # body + face
    outlined_circle(cx, cy, 162 * s, RED, 11 * s)
    circle(cx, cy, 132 * s, CREAM)
    # dot markers only -- no numerals
    for i in range(12):
        a = i * math.pi / 6
        big = i % 3 == 0
        circle(cx + 108 * s * math.cos(a), cy + 108 * s * math.sin(a),
               (11 if big else 6) * s, INK if big else RED_D)
    # hands pointing up-ish (wake-up time), trembling offset lines
    capsule(cx, cy, cx + 8 * s, cy - 88 * s, 15 * s, INK)
    capsule(cx, cy, cx + 66 * s, cy + 34 * s, 15 * s, INK)
    circle(cx, cy, 13 * s, RED)
    # panicked eyes glancing toward the cat (right)
    for dx in (-52, 52):
        outlined_ellipse(cx + dx * s, cy - 52 * s, 30 * s, 38 * s, WHITE, 0, 7 * s)
        circle(cx + (dx + 15) * s, cy - 46 * s, 13 * s, INK)
        circle(cx + (dx + 19) * s, cy - 52 * s, 4.5 * s, WHITE)
    # worried brows, raised toward the middle (panic, not anger)
    capsule(cx - 88 * s, cy - 102 * s, cx - 30 * s, cy - 126 * s, 13 * s, INK)
    capsule(cx + 88 * s, cy - 102 * s, cx + 30 * s, cy - 126 * s, 13 * s, INK)
    # screaming mouth
    if exhausted:
        arc(cx, cy + 88 * s, 34 * s, math.pi + 0.4, 2 * math.pi - 0.4, 11 * s, INK)
        capsule(cx + 58 * s, cy + 70 * s, cx + 96 * s, cy + 92 * s, 14 * s, PINK)  # tongue out
    else:
        outlined_ellipse(cx + 6 * s, cy + 66 * s, 42 * s, 52 * s, (120, 24, 40), 0.1, 8 * s)
        ellipse(cx + 8 * s, cy + 92 * s, 26 * s, 20 * s, PINK)
        rect(cx - 26 * s, cy + 22 * s, 62 * s, 16 * s, WHITE)
    # arms
    if megaphone and not exhausted:
        # right arm thrusting a short megaphone at the cat's earmuff,
        # stopping clear of the cat's face
        capsule(cx + 130 * s, cy + 20 * s, cx + 162 * s, cy - 45 * s, 26 * s, INK)
        outlined_poly([(cx + 152 * s, cy - 78 * s), (cx + 240 * s, cy - 140 * s),
                       (cx + 240 * s, cy - 8 * s), (cx + 152 * s, cy - 28 * s)], YELLOW, 8 * s)
        outlined_ellipse(cx + 242 * s, cy - 74 * s, 19 * s, 68 * s, RED, 0, 7 * s)
        ellipse(cx + 242 * s, cy - 74 * s, 10 * s, 48 * s, RED_D)
        capsule(cx + 164 * s, cy - 26 * s, cx + 164 * s, cy + 18 * s, 16 * s, INK)
        circle(cx + 162 * s, cy - 48 * s, 17 * s, INK)  # gripping hand
        # left arm flailing overhead, kept inside the frame
        capsule(cx - 130 * s, cy + 5 * s, cx - 168 * s, cy - 78 * s, 26 * s, INK)
        circle(cx - 172 * s, cy - 92 * s, 23 * s, INK)
        motion_arc(cx - 172 * s, cy - 92 * s, 42 * s, 2.7, 4.5, CREAM, 9 * s)
    # flying sweat
    if not exhausted:
        sweat(cx - 178 * s, cy - 215 * s, 0.95 * s, -1)
        sweat(cx + 198 * s, cy - 215 * s, 0.85 * s, 1)
        sweat(cx - 192 * s, cy + 30 * s, 0.75 * s, -1)

def variant_a():
    background()
    # pillow
    outlined_ellipse(685, 805, 325, 100, PURPLE, 0, 9)
    ellipse(685, 788, 295, 74, (156, 110, 222))
    for x in (465, 555, 825, 905):
        circle(x, 805, 12, PINK)
    draw_cat(698, 600, 0.90, earmuff=True)
    draw_clock(212, 600, 0.90, megaphone=True)
    # the megaphone is pressed to the earmuff; its sound just bounces off,
    # veering up and down while the cat feels nothing
    arc(448, 438, 40, -2.2, -0.9, 11, BLUE)
    arc(448, 582, 40, 0.9, 2.2, 11, BLUE)

def variant_b():
    background()
    # clock squashed at bottom, cat sprawled over its bells like a hammock
    draw_clock(500, 720, 1.05, megaphone=False)
    outlined_ellipse(500, 905, 330, 70, PURPLE, 0, 9)
    draw_cat(560, 430, 1.02, earmuff=False)
    sweat(300, 640, 1.1, -1); sweat(720, 630, 1.0, 1)

def variant_c():
    background()
    outlined_ellipse(640, 815, 340, 100, PURPLE, 0, 9)
    ellipse(640, 798, 308, 74, (156, 110, 222))
    # exhausted clock slumped as the cat's pillow, sweat puddle
    ellipse(300, 880, 190, 42, BLUE)
    ellipse(300, 872, 150, 30, (170, 228, 248))
    draw_clock(310, 690, 0.95, megaphone=False, exhausted=True)
    # dropped megaphone on the floor
    outlined_poly([(120, 880), (225, 835), (225, 925), (120, 905)], YELLOW, 8)
    outlined_ellipse(228, 880, 16, 46, RED, 0, 7)
    draw_cat(690, 575, 1.0, earmuff=True)

VARIANTS = {"a": variant_a, "b": variant_b, "c": variant_c}

def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                i = ((y * S + dy) * SW + x * S) * 3
                for dx in range(S):
                    j = i + dx * 3
                    r += buf[j]; g += buf[j + 1]; b += buf[j + 2]
            o = (y * W + x) * 3
            n = S * S
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return bytes(out)

def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    d = os.path.dirname(path)
    if d: os.makedirs(d, exist_ok=True)
    with open(path, "wb") as f: f.write(png)

def main():
    variant = os.environ.get("ALARM_CAT_VARIANT", "a").lower()
    VARIANTS.get(variant, variant_a)()
    out = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("ALARM_CAT_OUT", "/output/entry.png")
    write_png(out, downsample())

if __name__ == "__main__":
    main()
