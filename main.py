# Night Shift Operator -- a retro-futuristic mission patch.
#
# Draft notes (the choices behind this patch, kept with the code):
# 1. One emblem only: a round robot operator in a cream dome helmet,
#    big enough to read as a sleeve patch at thumbnail size.
# 2. The visor is near-black so the two cyan eyes carry the whole
#    "awake while everyone sleeps" idea without any extra props.
# 3. Palette is mid-century screen print: deep navy field, cream,
#    signal orange, amber and teal. Nothing gradients, all flat.
# 4. Sunburst rays sit behind the head like a rising-sun agency
#    emblem, but in dark teal so they never fight the silhouette.
# 5. A crescent moon top-left and a ringed planet top-right say
#    "night" and "orbit" in two shapes a child could name.
# 6. One amber orbit swoosh loops the operator, tilted, passing
#    behind the helmet and in front of the shoulders for depth.
# 7. Lettering lives in the navy band of the patch itself, the way
#    real mission patches carry the crew name: NIGHT SHIFT above,
#    OPERATOR below, both in chunky cream block letters.
# 8. Letters stand radial to the band, tops out on top and tops
#    in at the bottom, so the words hug the circle like thread.
# 9. A small plate under the shoulders reads 03:00, the hour this
#    operator is proudest of, and the chest tag carries UNIT 07.
# 10. Stitch dashes run around the orange rim, because a patch
#     should look sewn on, not printed on a poster.
# 11. Ear caps, antenna ball and collar repeat the orange so the
#     eye travels in a triangle and lands back on the visor.
# 12. Stars are four-point sparkles, not dots alone; dots fill the
#     gaps at two sizes so the sky has a near and a far layer.
# 13. Everything is drawn on a raw pixel buffer with scanline
#     fills; no image library, no asset files, no network.
# 14. The PNG container is assembled by hand at the bottom:
#     signature, IHDR, one zlib IDAT, IEND. Flat colour keeps
#     the file far under the one-mebibyte gate limit.
import math
import os
import struct
import zlib

# Canvas: the gate wants exactly 1024 by 1024 pixels.
W = H = 1024
px = bytearray(W * H * 3)

# Palette, named by the job each colour does on the patch.
BG = (9, 13, 32)            # space behind the patch
BAND = (16, 28, 66)         # navy lettering band
FIELD = (23, 42, 92)        # inner sky, one step lighter
RAY = (19, 62, 86)          # dark teal sunburst
CREAM = (246, 233, 199)     # helmet, letters, stitching
ORANGE = (242, 118, 46)     # signal orange accents
AMBER = (255, 176, 58)      # moon, orbit, warm highlights
TEAL = (32, 168, 152)       # uniform shoulders
TEAL_D = (18, 110, 102)     # uniform shadow side
CYAN = (140, 243, 255)      # glowing eyes
INK = (10, 14, 28)          # visor and outlines
RED = (230, 69, 51)         # one small warning light


def hspan(y, x0, x1, c):
    # Fill one horizontal run, clipped to the canvas.
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def disc(cx, cy, r, c):
    # Filled circle, one scanline span per row.
    for dy in range(-r, r + 1):
        half = int(math.sqrt(max(0, r * r - dy * dy)))
        hspan(cy + dy, cx - half, cx + half, c)


def annulus(cx, cy, r, wdt, c):
    # Ring stroke of width wdt centred on radius r.
    ro = r + wdt // 2
    ri = r - wdt // 2
    for dy in range(-ro, ro + 1):
        ho = int(math.sqrt(max(0, ro * ro - dy * dy)))
        if abs(dy) < ri:
            hi = int(math.sqrt(max(0, ri * ri - dy * dy)))
            hspan(cy + dy, cx - ho, cx - hi, c)
            hspan(cy + dy, cx + hi, cx + ho, c)
        else:
            hspan(cy + dy, cx - ho, cx + ho, c)


def ellipse(cx, cy, rx, ry, c):
    # Filled axis-aligned ellipse via the circle equation.
    for dy in range(-ry, ry + 1):
        half = int(rx * math.sqrt(max(0.0, 1.0 - (dy / ry) ** 2)))
        hspan(cy + dy, cx - half, cx + half, c)


def rect(x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        hspan(y, x0, x1, c)


def rrect(x0, y0, x1, y1, r, c):
    # Rounded rectangle: centre cross plus four corner discs.
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        disc(cx, cy, r, c)


def poly(points, c):
    # Even-odd polygon fill, scanline by scanline.
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            hspan(y, nodes[i], nodes[i + 1], c)


def line(x0, y0, x1, y1, wdt, c):
    # Thick segment: stamp small discs along its length.
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(steps + 1):
        t = i / steps
        disc(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t),
             max(1, wdt // 2), c)


def arc_pts(cx, cy, rx, ry, a0, a1, rot=0.0, n=140):
    # Parametric points on a possibly rotated ellipse arc.
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    return pts


def stroke_pts(pts, wdt, c):
    for (x, y) in pts:
        disc(int(x), int(y), max(1, wdt // 2), c)


def sparkle(cx, cy, r, c):
    # Four-point star: long vertical and horizontal points.
    poly([(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
          (cx + r // 4, cy + r // 4), (cx, cy + r),
          (cx - r // 4, cy + r // 4), (cx - r, cy),
          (cx - r // 4, cy - r // 4)], c)


def star5(cx, cy, r, c):
    # Classic five-point star for the chest badge.
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(pts, c)


# Tiny 5x7 block font, only the glyphs this patch actually sets.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    " ": ["....."] * 7,
}


def glyph(cx, cy, ch, scale, c):
    # One letter centred on (cx, cy); each font pixel is a block.
    rows = FONT[ch]
    x0 = cx - 5 * scale // 2
    y0 = cy - 7 * scale // 2
    for r, row in enumerate(rows):
        for col, bit in enumerate(row):
            if bit == "#":
                rect(x0 + col * scale, y0 + r * scale,
                     x0 + (col + 1) * scale - 1,
                     y0 + (r + 1) * scale - 1, c)


def text(cx, cy, s, scale, c):
    # Straight centred line of block letters.
    step = 6 * scale
    x = cx - step * (len(s) - 1) // 2
    for ch in s:
        glyph(x, cy, ch, scale, c)
        x += step


def glyph_rot(cx, cy, ch, scale, c, rot):
    # One letter rotated by rot radians, stamped pixel by pixel
    # with small discs so the strokes stay chunky at any angle.
    rows = FONT[ch]
    cr, sr = math.cos(rot), math.sin(rot)
    for r, row in enumerate(rows):
        for col, bit in enumerate(row):
            if bit != "#":
                continue
            dx = (col - 2) * scale
            dy = (r - 3) * scale
            x = cx + dx * cr - dy * sr
            y = cy + dx * sr + dy * cr
            disc(int(x), int(y), max(2, int(scale * 0.80)), c)


def arc_text(s, radius, centre_deg, scale, c, shadow, flip=False):
    # Patch-band lettering: each letter stands radial to the
    # circle, tops pointing out on the top arc and toward the
    # centre on the bottom arc, the way sewn patches read.
    # flip walks the bottom arc right-to-left in angle so the
    # word still reads left-to-right on the sleeve.
    step_deg = math.degrees(6.4 * scale / radius)
    sign = -1 if flip else 1
    start = centre_deg - sign * step_deg * (len(s) - 1) / 2
    for i, ch in enumerate(s):
        a = math.radians(start + sign * i * step_deg)
        x = 512 + radius * math.cos(a)
        y = 512 + radius * math.sin(a)
        rot = a - math.pi / 2 if flip else a + math.pi / 2
        glyph_rot(int(x) + 3, int(y) + 4, ch, scale, shadow, rot)
        glyph_rot(int(x), int(y), ch, scale, c, rot)


# ------------------------------------------------------------------
# Scene. Order matters: sky, rays, orbit back, operator, orbit
# front, then the patch band and lettering on top of everything.
# ------------------------------------------------------------------
rect(0, 0, W - 1, H - 1, BG)
# Faint far stars outside the patch so the corners are not dead.
for (x, y, r) in ((70, 90, 3), (150, 40, 2), (930, 70, 3),
                  (960, 180, 2), (60, 900, 3), (120, 970, 2),
                  (940, 930, 3), (880, 980, 2), (40, 480, 2),
                  (985, 520, 2)):
    disc(x, y, r, (70, 90, 140))

# Patch body: cream rim, navy lettering band, orange keyline.
disc(512, 512, 480, CREAM)
disc(512, 512, 466, BAND)
disc(512, 512, 384, ORANGE)
disc(512, 512, 372, FIELD)

# Sunburst rays inside the field, clipped by redrawing the
# keyline and band edge over their outer ends afterwards.
for k in range(24):
    if k % 2:
        continue
    a0 = k * math.pi / 12
    a1 = a0 + math.pi / 12
    poly([(512, 560),
          (512 + 430 * math.cos(a0), 560 + 430 * math.sin(a0)),
          (512 + 430 * math.cos(a1), 560 + 430 * math.sin(a1))], RAY)
annulus(512, 512, 425, 82, BAND)             # band over ray ends
annulus(512, 512, 378, 12, ORANGE)
annulus(512, 512, 473, 14, CREAM)

# Sky furniture: crescent moon, ringed planet, sparkles, dots.
moon = []
for i in range(41):                          # outer arc, via the left
    a = -1.12 - (2 * math.pi - 2.24) * i / 40
    moon.append((300 + 54 * math.cos(a), 298 + 54 * math.sin(a)))
for i in range(41):                          # bite arc, bulging left
    t = i / 40
    moon.append((322 - 38 * math.sin(math.pi * t), 344 - 92 * t))
poly(moon, AMBER)
disc(724, 306, 36, ORANGE)
disc(712, 294, 10, AMBER)                    # planet highlight
stroke_pts(arc_pts(724, 306, 66, 18, math.pi, 2 * math.pi,
                   rot=-0.32), 9, AMBER)     # ring, far side
disc(724, 306, 34, ORANGE)
disc(712, 294, 10, AMBER)
stroke_pts(arc_pts(724, 306, 66, 18, 0, math.pi, rot=-0.32),
           9, AMBER)                         # ring, near side
for (x, y, r, c) in ((408, 250, 20, CREAM), (612, 228, 16, CYAN),
                     (196, 470, 18, CREAM), (832, 470, 20, CREAM),
                     (250, 640, 14, CYAN), (786, 648, 15, CREAM),
                     (512, 196, 13, AMBER)):
    sparkle(x, y, r, c)
for (x, y) in ((350, 360), (660, 380), (220, 560), (810, 560),
               (450, 205), (580, 300), (300, 730), (730, 740),
               (180, 380), (850, 380)):
    disc(x, y, 5, CREAM)

# Orbit swoosh, back half first so the helmet overlaps it.
orbit_rot = -0.30
stroke_pts(arc_pts(512, 545, 338, 112, math.pi, 2 * math.pi,
                   rot=orbit_rot), 11, AMBER)
disc(196, 640, 13, CYAN)                     # little satellite bead

# Operator: shoulders first, then neck, helmet and face.
poly([(338, 788), (686, 788), (628, 618), (396, 618)], TEAL)
poly([(512, 788), (686, 788), (628, 618), (512, 618)], TEAL_D)
poly([(452, 618), (572, 618), (512, 706)], CREAM)   # collar V
poly([(476, 618), (548, 618), (512, 676)], ORANGE)
line(404, 640, 362, 782, 9, TEAL_D)         # sleeve seams
line(620, 640, 662, 782, 9, INK)
line(512, 706, 512, 788, 7, TEAL_D)          # centre placket
rect(478, 576, 546, 632, (214, 196, 160))    # neck ring shadow
rrect(462, 596, 562, 630, 14, ORANGE)        # collar ring
# Chest panel with three status lights and a star badge.
rrect(392, 712, 500, 776, 12, INK)
for i, c in enumerate((CYAN, AMBER, RED)):
    disc(420 + i * 34, 736, 11, c)
rect(408, 756, 484, 764, TEAL)
star5(596, 764, 21, AMBER)
rrect(548, 700, 644, 736, 10, CREAM)         # name tag
text(596, 718, "07", 4, INK)

# Helmet dome and ear caps.
disc(356, 486, 44, ORANGE)
disc(668, 486, 44, ORANGE)
disc(356, 486, 22, TEAL)
disc(668, 486, 22, TEAL)
disc(512, 468, 158, CREAM)
annulus(512, 468, 158, 10, INK)
# Dome shading: a soft teal crescent low on the right side.
stroke_pts(arc_pts(512, 468, 138, 138, 0.15, 1.25), 16, TEAL)
# Antenna with its orange beacon.
line(512, 330, 512, 262, 13, INK)
disc(512, 244, 27, ORANGE)
annulus(512, 244, 27, 6, INK)
disc(502, 234, 8, CREAM)
sparkle(566, 226, 16, AMBER)

# Visor: near-black oval, cyan eyes, calm smile, cheek lights.
ellipse(512, 486, 122, 98, INK)
ellipse(512, 470, 122, 92, (16, 24, 48))
disc(462, 478, 17, CYAN)
disc(562, 478, 17, CYAN)
disc(467, 472, 6, CREAM)
disc(567, 472, 6, CREAM)
stroke_pts(arc_pts(512, 508, 44, 30, 0.25, math.pi - 0.25), 9, CYAN)
disc(420, 522, 12, ORANGE)
disc(604, 522, 12, ORANGE)
# Visor glass shine, one diagonal slash top-left.
line(428, 438, 478, 404, 13, (90, 130, 170))

# Orbit swoosh, front half over the shoulders.
stroke_pts(arc_pts(512, 545, 338, 112, 0, math.pi, rot=orbit_rot),
           11, AMBER)
disc(838, 448, 13, ORANGE)                   # bead on the front arc

# Hour plate under the shoulders: the proudest hour of the shift.
rrect(402, 800, 622, 856, 26, INK)
rect(436, 802, 588, 808, ORANGE)
text(512, 832, "03:00", 6, CREAM)

# Lettering in the band, plus side stars between the two arcs.
arc_text("NIGHT SHIFT", 425, -90, 8, CREAM, INK)
arc_text("OPERATOR", 425, 90, 8, CREAM, INK, flip=True)
star5(88, 512, 26, ORANGE)
star5(936, 512, 26, ORANGE)

# Stitch dashes around the orange keyline, sewn-patch style.
for k in range(72):
    a = k * 2 * math.pi / 72
    x0 = 512 + 394 * math.cos(a)
    y0 = 512 + 394 * math.sin(a)
    x1 = 512 + 394 * math.cos(a + 0.045)
    y1 = 512 + 394 * math.sin(a + 0.045)
    line(int(x0), int(y0), int(x1), int(y1), 6, CREAM)

# ------------------------------------------------------------------
# PNG encoding by hand: signature, IHDR, one IDAT, IEND.
# Each scanline carries filter byte 0; zlib does the squeezing.
# ------------------------------------------------------------------
def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


raw = bytearray()
for y in range(H):
    raw.append(0)
    raw += px[y * W * 3:(y + 1) * W * 3]
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
       + chunk(b"IEND", b""))

# The gate reads /output/entry.png; fall back to ./entry.png
# when that folder is not writable, as on a local test run.
try:
    os.makedirs("/output", exist_ok=True)
    out = "/output/entry.png"
    with open(out, "wb") as f:
        f.write(png)
except OSError:
    out = "entry.png"
    with open(out, "wb") as f:
        f.write(png)
print(out, len(png), "bytes", W, "x", H)
