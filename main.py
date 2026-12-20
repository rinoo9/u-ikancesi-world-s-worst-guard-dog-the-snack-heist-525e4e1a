import math
import os
import struct
import zlib

W = 1024
H = 1024
DARK = (43, 32, 28)
WALL = (250, 231, 188)
WALL_LOW = (244, 205, 150)
FLOOR = (111, 168, 152)
FLOOR_DARK = (86, 140, 126)
NIGHT = (35, 52, 96)
MOON = (255, 224, 130)
WOOD = (166, 106, 62)
WOOD_DARK = (128, 76, 42)
CABINET = (62, 128, 128)
CABINET_DARK = (44, 99, 103)
GOLD = (232, 164, 76)
GOLD_DARK = (196, 122, 48)
CREAM = (255, 240, 205)
BROWN = (146, 90, 52)
PINK = (244, 138, 150)
RED = (205, 64, 62)
GREY = (128, 134, 144)
GREY_DARK = (84, 90, 102)
GREY_LIGHT = (196, 200, 206)
GLASS = (190, 226, 232)
COOKIE = (205, 142, 78)
CHIP = (92, 52, 32)
WHITE = (255, 252, 244)

pixels = bytearray(W * H * 3)


def put(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        pixels[i] = color[0]
        pixels[i + 1] = color[1]
        pixels[i + 2] = color[2]


def span(y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    row = bytes(color) * (x1 - x0 + 1)
    i = (y * W + x0) * 3
    pixels[i:i + len(row)] = row


def rect(x0, y0, x1, y1, color):
    for y in range(y0, y1 + 1):
        span(y, x0, x1, color)


def ellipse(cx, cy, rx, ry, color, rot=0.0, outline=0):
    if outline:
        ellipse(cx, cy, rx + outline, ry + outline, DARK, rot, 0)
    c = math.cos(rot)
    s = math.sin(rot)
    reach = int(math.hypot(rx, ry)) + 2
    for y in range(cy - reach, cy + reach + 1):
        lo = None
        hi = None
        for x in range(cx - reach, cx + reach + 1):
            dx = x - cx
            dy = y - cy
            u = (dx * c + dy * s) / rx
            v = (-dx * s + dy * c) / ry
            if u * u + v * v <= 1.0:
                if lo is None:
                    lo = x
                hi = x
        if lo is not None:
            span(y, lo, hi, color)


def polygon(points, color, outline=0):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(y, int(math.ceil(nodes[i])), int(nodes[i + 1]), color)
    if outline:
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            capsule(x1, y1, x2, y2, outline, DARK)


def capsule(x1, y1, x2, y2, width, color, outline=0):
    if outline:
        capsule(x1, y1, x2, y2, width + outline * 2, DARK, 0)
    r = width / 2.0
    minx = int(min(x1, x2) - r - 2)
    maxx = int(max(x1, x2) + r + 2)
    miny = int(min(y1, y2) - r - 2)
    maxy = int(max(y1, y2) + r + 2)
    dx = x2 - x1
    dy = y2 - y1
    length2 = dx * dx + dy * dy or 1
    for y in range(miny, maxy + 1):
        lo = None
        hi = None
        for x in range(minx, maxx + 1):
            t = ((x - x1) * dx + (y - y1) * dy) / length2
            t = max(0.0, min(1.0, t))
            px = x1 + t * dx
            py = y1 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                if lo is None:
                    lo = x
                hi = x
        if lo is not None:
            span(y, lo, hi, color)


def arc(cx, cy, rx, ry, start, end, width, color):
    reach = int(max(rx, ry) + width + 2)
    for y in range(cy - reach, cy + reach + 1):
        for x in range(cx - reach, cx + reach + 1):
            dx = (x - cx) / rx
            dy = (y - cy) / ry
            dist = math.hypot(dx, dy)
            ang = math.degrees(math.atan2(-dy, dx)) % 360
            inside = start <= ang <= end if start <= end else ang >= start or ang <= end
            if inside and abs(dist - 1.0) * min(rx, ry) <= width / 2.0:
                put(x, y, color)


def cookie(cx, cy, r, rot=0.0):
    ellipse(cx, cy, r, int(r * 0.92), COOKIE, rot, 6)
    chips = [(-0.45, -0.25), (0.1, -0.5), (0.48, -0.05),
             (-0.15, 0.15), (0.3, 0.42), (-0.5, 0.38)]
    c = math.cos(rot)
    s = math.sin(rot)
    for fx, fy in chips:
        x = int(cx + (fx * c - fy * s) * r)
        y = int(cy + (fx * s + fy * c) * r)
        ellipse(x, y, max(4, r // 7), max(4, r // 8), CHIP)


def sparkle(cx, cy, r, color):
    polygon([(cx, cy - r), (cx + r // 4, cy - r // 4), (cx + r, cy),
             (cx + r // 4, cy + r // 4), (cx, cy + r),
             (cx - r // 4, cy + r // 4), (cx - r, cy),
             (cx - r // 4, cy - r // 4)], color)


def heart(cx, cy, r):
    ellipse(cx - r // 2, cy - r // 4, r // 2 + 4, r // 2 + 4, RED, 0, 5)
    ellipse(cx + r // 2, cy - r // 4, r // 2 + 4, r // 2 + 4, RED, 0, 5)
    polygon([(cx - r, cy - r // 5), (cx + r, cy - r // 5), (cx, cy + r)], RED, 5)
    ellipse(cx - r // 2, cy - r // 4, r // 2, r // 2, RED)
    ellipse(cx + r // 2, cy - r // 4, r // 2, r // 2, RED)
    polygon([(cx - r + 6, cy - r // 5), (cx + r - 6, cy - r // 5), (cx, cy + r - 6)], RED)


def background():
    rect(0, 0, W - 1, 760, WALL)
    rect(0, 700, W - 1, 765, WALL_LOW)
    rect(0, 765, W - 1, H - 1, FLOOR)
    for x in range(-200, W, 170):
        capsule(x, 1024, x + 130, 765, 5, FLOOR_DARK)
    rect(0, 758, W - 1, 770, WOOD_DARK)
    # night window, top left
    rect(52, 58, 292, 330, WOOD_DARK)
    rect(68, 74, 276, 314, NIGHT)
    ellipse(218, 138, 42, 42, MOON)
    ellipse(240, 124, 38, 38, NIGHT)
    for sx, sy in [(105, 110), (150, 180), (95, 245), (190, 265), (250, 220)]:
        sparkle(sx, sy, 13, WHITE)
    rect(160, 74, 176, 314, WOOD_DARK)
    rect(68, 186, 276, 200, WOOD_DARK)
    rect(38, 330, 306, 352, WOOD)
    # rug
    ellipse(380, 958, 330, 62, (226, 120, 104), 0, 6)
    ellipse(380, 958, 258, 42, (244, 170, 128))


def counter():
    rect(548, 668, W - 1, 1023, CABINET)
    rect(530, 628, W - 1, 672, WOOD)
    rect(530, 628, W - 1, 642, (196, 138, 84))
    capsule(530, 672, 1023, 672, 8, DARK)
    for x in (700, 862):
        capsule(x, 690, x, 1000, 7, CABINET_DARK)
    for x, y in [(668, 735), (732, 735), (830, 735), (894, 735), (962, 735)]:
        ellipse(x, y, 13, 13, MOON, 0, 4)
    rect(575, 700, 675, 800, CABINET_DARK)
    rect(587, 712, 663, 788, CABINET)


def jar():
    # straight-sided cookie jar: glass first, loot inside, rim on top
    rect(712, 448, 898, 600, GLASS)
    ellipse(805, 600, 93, 34, GLASS)
    cookie(762, 562, 42, 0.4)
    cookie(848, 568, 44, -0.3)
    cookie(805, 505, 40, 0.9)
    capsule(712, 448, 712, 600, 9, DARK)
    capsule(898, 448, 898, 600, 9, DARK)
    arc(805, 600, 93, 34, 180, 360, 9, DARK)
    capsule(738, 478, 732, 572, 13, WHITE)
    ellipse(805, 440, 100, 29, (224, 244, 246), 0, 7)
    ellipse(805, 440, 76, 18, (120, 82, 52))


def dog_tail_and_body():
    # wagging tail behind the body, with motion arcs
    capsule(205, 820, 105, 745, 62, GOLD, 8)
    capsule(105, 745, 82, 655, 54, GOLD, 8)
    ellipse(82, 640, 34, 44, CREAM, 0.4, 7)
    arc(120, 700, 105, 105, 95, 165, 9, GOLD_DARK)
    arc(120, 700, 140, 140, 100, 160, 9, GOLD_DARK)
    # feet
    ellipse(268, 962, 96, 42, GOLD, -0.08, 8)
    ellipse(492, 962, 96, 42, GOLD, 0.08, 8)
    for fx in (228, 272, 452, 496):
        capsule(fx, 938, fx, 968, 7, GOLD_DARK)
    # proud chest-out body
    ellipse(385, 725, 205, 252, GOLD, 0, 9)
    ellipse(400, 770, 128, 178, CREAM)
    # resting front leg
    capsule(262, 700, 238, 905, 74, GOLD, 8)
    ellipse(238, 918, 54, 36, GOLD, 0, 8)
    for fx in (212, 240, 268):
        capsule(fx, 900, fx, 930, 6, GOLD_DARK)


def dog_head():
    # floppy ears
    ellipse(232, 390, 62, 138, BROWN, 0.35, 8)
    ellipse(565, 385, 60, 132, BROWN, -0.35, 8)
    ellipse(245, 420, 34, 92, (176, 116, 70), 0.35)
    ellipse(552, 415, 32, 88, (176, 116, 70), -0.35)
    # head
    ellipse(400, 385, 192, 172, GOLD, 0, 9)
    ellipse(400, 292, 118, 62, (242, 190, 104))
    # collar and tag
    polygon([(292, 520), (512, 520), (492, 572), (312, 572)], RED, 7)
    ellipse(402, 582, 27, 27, MOON, 0, 6)
    sparkle(402, 582, 13, WOOD_DARK)
    # muzzle, nose, grin, tongue
    ellipse(438, 462, 118, 80, CREAM, 0, 7)
    ellipse(486, 424, 46, 34, DARK, -0.15)
    ellipse(472, 412, 14, 9, WHITE, -0.4)
    arc(452, 452, 74, 58, 195, 330, 9, DARK)
    ellipse(488, 532, 38, 58, PINK, 0.12, 7)
    capsule(488, 492, 492, 560, 6, (214, 96, 112))
    rect(420, 486, 462, 512, WHITE)
    capsule(420, 512, 462, 512, 6, DARK)
    capsule(441, 486, 441, 512, 5, DARK)
    # blissfully closed eyes, raised brows, blush
    arc(322, 372, 42, 34, 15, 165, 11, DARK)
    arc(478, 362, 42, 34, 15, 165, 11, DARK)
    capsule(282, 306, 348, 288, 13, BROWN)
    capsule(442, 288, 508, 300, 13, BROWN)
    ellipse(282, 448, 36, 22, PINK)
    ellipse(545, 438, 32, 20, PINK)
    for fx, fy in [(398, 452), (420, 466), (392, 474)]:
        ellipse(fx, fy, 5, 5, BROWN)


def dog_helping_paw():
    # the betrayal: one paw holds the jar lid open, held high and proud
    capsule(535, 655, 672, 540, 76, GOLD, 8)
    ellipse(690, 522, 52, 44, GOLD, -0.5, 8)
    ellipse(712, 478, 86, 34, CABINET, -0.55, 8)
    ellipse(712, 478, 62, 22, (92, 160, 160), -0.55)
    ellipse(742, 448, 20, 20, MOON, 0, 6)
    for fx, fy in [(662, 500), (686, 486), (708, 500)]:
        capsule(fx, fy, fx + 8, fy + 26, 6, GOLD_DARK)


def raccoon():
    # striped tail curling off the dog's head
    capsule(330, 215, 215, 250, 66, GREY, 8)
    capsule(215, 250, 168, 160, 60, GREY, 8)
    ellipse(168, 148, 40, 48, GREY_DARK, 0.3, 7)
    capsule(262, 202, 252, 272, 24, GREY_DARK)
    capsule(205, 232, 232, 168, 22, GREY_DARK)
    capsule(150, 190, 196, 150, 20, GREY_DARK)
    # body perched on the dog's head, leaning toward the jar
    ellipse(428, 218, 104, 92, GREY, 0.35, 8)
    ellipse(452, 242, 62, 58, GREY_LIGHT, 0.35)
    # little feet gripping the dog's fur
    ellipse(372, 302, 40, 24, GREY_DARK, 0.3, 6)
    ellipse(478, 300, 40, 24, GREY_DARK, -0.2, 6)
    # ears
    polygon([(392, 108), (408, 52), (448, 92)], GREY, 7)
    polygon([(492, 92), (532, 48), (540, 112)], GREY, 7)
    polygon([(406, 96), (414, 68), (434, 90)], PINK)
    polygon([(506, 88), (526, 64), (530, 100)], PINK)
    # head with bandit mask
    ellipse(468, 142, 88, 76, GREY, 0.12, 8)
    ellipse(478, 168, 58, 44, GREY_LIGHT, 0.1)
    polygon([(392, 118), (548, 104), (556, 152), (400, 168)], GREY_DARK, 6)
    ellipse(442, 134, 17, 20, WHITE)
    ellipse(512, 128, 17, 20, WHITE)
    ellipse(448, 138, 9, 11, DARK)
    ellipse(518, 132, 9, 11, DARK)
    ellipse(451, 133, 3, 4, WHITE)
    ellipse(521, 127, 3, 4, WHITE)
    ellipse(492, 176, 20, 14, DARK)
    arc(488, 178, 42, 32, 200, 335, 8, DARK)
    rect(478, 198, 504, 220, WHITE)
    capsule(478, 220, 504, 220, 5, DARK)
    ellipse(420, 182, 22, 13, PINK)
    # one arm stretched impossibly far into the jar
    capsule(520, 225, 700, 380, 44, GREY, 7)
    capsule(700, 380, 788, 438, 40, GREY, 7)
    ellipse(792, 442, 30, 24, GREY_DARK, 0.5, 6)
    # the other arm hoists the loot
    capsule(400, 205, 322, 118, 44, GREY, 7)
    ellipse(315, 110, 28, 26, GREY_DARK, 0, 6)
    cookie(292, 72, 52, 0.35)


def loot_and_crumbs():
    cookie(640, 640, 34, 0.7)
    cookie(950, 612, 36, -0.4)
    cookie(880, 700, 30, 1.1)
    for cx, cy, r in [(610, 700, 9), (668, 735, 7), (905, 770, 8),
                      (700, 820, 7), (560, 860, 8), (640, 905, 6),
                      (760, 660, 6), (930, 660, 7)]:
        ellipse(cx, cy, r, r - 2, COOKIE, 0, 3)
    sparkle(640, 300, 26, MOON)
    sparkle(150, 470, 22, MOON)
    sparkle(930, 300, 24, MOON)
    sparkle(880, 150, 18, WHITE)
    heart(618, 168, 34)


def draw():
    background()
    counter()
    dog_tail_and_body()
    dog_head()
    raccoon()
    jar()
    dog_helping_paw()
    loot_and_crumbs()


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
