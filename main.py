#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam -- make.fun entry.

Draws one square PNG (1024x1024) of the cutest tiny robot buddy holding a
cup of coffee, using ONLY the Python standard library (zlib + struct for a
hand-written PNG encoder). No Pillow, no third-party code: the grader image
may not include it.

The program writes the picture to /output/entry.png (see resolve_png_path)
and a short description to entry.txt beside it.
"""

import math
import os
import struct
import zlib

SIZE = 1024

# ---------------------------------------------------------------- PNG encoder

def _png_chunk(kind, data):
    chunk = kind + data
    return struct.pack(">I", len(data)) + chunk + struct.pack(
        ">I", zlib.crc32(chunk) & 0xFFFFFFFF
    )


def encode_png_rgb(width, height, rgb_rows):
    """Encode rows of bytes (3 bytes per pixel, filter 0) as a PNG."""
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = bytearray()
    for row in rgb_rows:
        raw.append(0)  # filter: None
        raw += row
    idat = zlib.compress(bytes(raw), 9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


# ---------------------------------------------------------------- canvas

class Canvas:
    """A tiny RGB raster canvas with simple shape primitives."""

    def __init__(self, size):
        self.size = size
        self.px = bytearray(size * size * 3)

    def _idx(self, x, y):
        return (y * self.size + x) * 3

    def set(self, x, y, color):
        if 0 <= x < self.size and 0 <= y < self.size:
            i = self._idx(x, y)
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def blend(self, x, y, color, alpha):
        """Blend color over the pixel at (x, y) with opacity alpha 0..1."""
        if 0 <= x < self.size and 0 <= y < self.size and 0.0 < alpha <= 1.0:
            i = self._idx(x, y)
            inv = 1.0 - alpha
            self.px[i] = int(color[0] * alpha + self.px[i] * inv)
            self.px[i + 1] = int(color[1] * alpha + self.px[i + 1] * inv)
            self.px[i + 2] = int(color[2] * alpha + self.px[i + 2] * inv)

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.size, x1)
        y1 = min(self.size, y1)
        for y in range(y0, y1):
            base = (y * self.size + x0) * 3
            for x in range(x0, x1):
                i = base + (x - x0) * 3
                self.px[i] = color[0]
                self.px[i + 1] = color[1]
                self.px[i + 2] = color[2]

    def fill_circle(self, cx, cy, r, color, alpha=1.0):
        r2 = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r2 - dy * dy)))
            for x in range(cx - dx, cx + dx + 1):
                if alpha >= 1.0:
                    self.set(x, y, color)
                else:
                    self.blend(x, y, color, alpha)

    def fill_ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / float(ry)
            if abs(dy) > 1.0:
                continue
            dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
            for x in range(cx - dx, cx + dx + 1):
                if alpha >= 1.0:
                    self.set(x, y, color)
                else:
                    self.blend(x, y, color, alpha)

    def fill_poly(self, points, color, alpha=1.0):
        """Scanline polygon fill for a simple (convex or concave) polygon."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(self.size, max(ys) + 1)):
            nodes = []
            n = len(points)
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(int(x1 + (y - y1) * (x2 - x1) / float(y2 - y1)))
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                for x in range(nodes[k], nodes[k + 1] + 1):
                    if alpha >= 1.0:
                        self.set(x, y, color)
                    else:
                        self.blend(x, y, color, alpha)

    def rounded_rect(self, x0, y0, x1, y1, rad, color, alpha=1.0):
        self.fill_rect(x0 + rad, y0, x1 - rad, y1, color)
        self.fill_rect(x0, y0 + rad, x1, y1 - rad, color)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.fill_circle(cx, cy, rad, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
        r = max(1, width // 2)
        for s in range(steps + 1):
            t = s / float(steps)
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            self.fill_circle(x, y, r, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = max(8, int(abs(a1 - a0) * r / 6))
        prev = None
        for s in range(steps + 1):
            a = a0 + (a1 - a0) * s / float(steps)
            x = int(cx + r * math.cos(a))
            y = int(cy + r * math.sin(a))
            if prev is not None:
                self.thick_line(prev[0], prev[1], x, y, width, color)
            prev = (x, y)

    def rows(self):
        w3 = self.size * 3
        return [bytes(self.px[y * w3:(y + 1) * w3]) for y in range(self.size)]


# ---------------------------------------------------------------- palette

CREAM_TOP = (255, 238, 205)
CREAM_MID = (251, 209, 148)
PEACH_BOT = (243, 176, 116)
SUN = (255, 216, 138)
WOOD = (178, 122, 74)
WOOD_DARK = (150, 98, 56)
WOOD_LIGHT = (203, 144, 90)
ROBOT_WHITE = (255, 250, 238)
ROBOT_TEAL = (62, 142, 126)
ROBOT_TEAL_DK = (44, 110, 96)
SLATE = (56, 72, 82)
ORANGE = (226, 122, 64)
ORANGE_DK = (198, 96, 44)
BLUSH = (246, 152, 130)
COFFEE = (76, 46, 28)
LEAF = (96, 158, 92)
HEART = (232, 96, 110)

# ---------------------------------------------------------------- scene


def draw_background(cv):
    """Warm vertical gradient, soft sun, gentle bokeh dots."""
    for y in range(SIZE):
        t = y / float(SIZE - 1)
        if t < 0.55:
            f = t / 0.55
            c = tuple(int(CREAM_TOP[i] + (CREAM_MID[i] - CREAM_TOP[i]) * f)
                      for i in range(3))
        else:
            f = (t - 0.55) / 0.45
            c = tuple(int(CREAM_MID[i] + (PEACH_BOT[i] - CREAM_MID[i]) * f)
                      for i in range(3))
        cv.fill_rect(0, y, SIZE, y + 1, c)
    cv.fill_circle(838, 168, 132, SUN, 0.55)
    cv.fill_circle(838, 168, 96, SUN, 0.65)
    for (bx, by, br, al) in ((150, 130, 26, 0.30), (930, 420, 34, 0.22),
                            (96, 470, 20, 0.28), (880, 620, 24, 0.20),
                            (210, 640, 16, 0.25)):
        cv.fill_circle(bx, by, br, (255, 244, 214), al)


def draw_table(cv):
    cv.fill_rect(0, 782, SIZE, SIZE, WOOD)
    cv.fill_rect(0, 782, SIZE, 792, WOOD_LIGHT)
    for py in (852, 924, 988):
        cv.fill_rect(0, py, SIZE, py + 5, WOOD_DARK)
    # soft shadow under the robot
    cv.fill_ellipse(512, 806, 250, 30, (120, 70, 36), 0.30)


def draw_heart(cv, cx, cy, s, color):
    cv.fill_circle(cx - s // 2, cy - s // 4, s // 2, color)
    cv.fill_circle(cx + s // 2, cy - s // 4, s // 2, color)
    cv.fill_poly([(cx - s, cy - s // 4), (cx + s, cy - s // 4),
                  (cx, cy + s)], color)


def draw_steam(cv, x0):
    """Two lazy S-curves of steam rising from the cup."""
    for phase, amp in ((0.0, 16), (1.6, 12)):
        prev = None
        for step in range(61):
            t = step / 60.0
            y = int(596 - t * 82)  # stays below the chin (y 488), never crosses the face
            x = int(x0 + math.sin(t * 5.2 + phase) * amp * (0.5 + t))
            if prev is not None:
                cv.thick_line(prev[0], prev[1], x, y, 9,
                              (255, 255, 255), 0.55)
            prev = (x, y)


def draw_robot(cv):
    # ---- feet
    cv.rounded_rect(408, 724, 488, 776, 18, ROBOT_TEAL_DK)
    cv.rounded_rect(536, 724, 616, 776, 18, ROBOT_TEAL_DK)
    # ---- body (teal rim, warm-white front)
    cv.rounded_rect(366, 462, 658, 762, 62, ROBOT_TEAL)
    cv.rounded_rect(378, 474, 646, 750, 54, ROBOT_WHITE)
    # chest heart emblem
    draw_heart(cv, 512, 706, 26, HEART)
    # ---- head ears
    cv.fill_circle(380, 372, 24, ROBOT_TEAL)
    cv.fill_circle(644, 372, 24, ROBOT_TEAL)
    # ---- antenna + bulb
    cv.thick_line(512, 256, 512, 196, 10, ROBOT_TEAL_DK)
    cv.fill_circle(512, 182, 26, ORANGE, 0.35)
    cv.fill_circle(512, 182, 17, ORANGE)
    cv.fill_circle(506, 176, 6, (255, 236, 200))
    # ---- head (teal rim, warm-white face)
    cv.rounded_rect(386, 246, 638, 500, 92, ROBOT_TEAL)
    cv.rounded_rect(398, 258, 626, 488, 82, ROBOT_WHITE)
    # ---- eyes: big, bright, looking up at the coffee with joy
    for ex in (462, 562):
        cv.fill_ellipse(ex, 372, 36, 48, (255, 255, 255))
        cv.fill_circle(ex, 380, 17, SLATE)
        cv.fill_circle(ex - 6, 372, 6, (255, 255, 255))
    # ---- blush cheeks
    cv.fill_ellipse(424, 442, 28, 16, BLUSH, 0.85)
    cv.fill_ellipse(600, 442, 28, 16, BLUSH, 0.85)
    # ---- happy open smile
    cv.arc(512, 428, 42, math.radians(25), math.radians(155), 9, SLATE)
    cv.fill_ellipse(512, 462, 20, 10, (150, 70, 70))
    # ---- arms reaching to the cup
    cv.thick_line(392, 592, 452, 636, 28, ROBOT_TEAL_DK)
    cv.thick_line(632, 592, 572, 636, 28, ROBOT_TEAL_DK)
    cv.fill_circle(452, 640, 18, ROBOT_TEAL_DK)
    cv.fill_circle(572, 640, 18, ROBOT_TEAL_DK)
    # ---- coffee cup (terracotta, cream band, dark coffee, saucer)
    cv.fill_ellipse(512, 716, 96, 18, (255, 246, 226))
    cv.fill_poly([(446, 600), (578, 600), (562, 706), (462, 706)], ORANGE)
    cv.fill_poly([(448, 628), (576, 628), (572, 664), (452, 664)],
                 (255, 246, 226))
    cv.fill_ellipse(512, 602, 62, 13, COFFEE)
    cv.fill_ellipse(512, 600, 46, 9, (110, 70, 44))
    # handle
    cv.arc(584, 652, 26, math.radians(-70), math.radians(70), 12, ORANGE_DK)
    # cup shine
    cv.thick_line(468, 612, 472, 690, 7, (255, 214, 170), 0.7)
    # ---- steam
    draw_steam(cv, 492)
    draw_steam(cv, 534)


def draw_props(cv):
    """Floating hearts, coffee beans, a tiny plant: cozy, never crowded."""
    draw_heart(cv, 292, 296, 30, HEART)
    draw_heart(cv, 736, 330, 24, (244, 130, 130))
    draw_heart(cv, 726, 540, 20, HEART)
    # tiny spare mug on the table, left side
    cv.fill_ellipse(196, 872, 52, 10, (255, 246, 226))
    cv.fill_poly([(168, 816), (224, 816), (218, 866), (174, 866)], ROBOT_TEAL)
    cv.fill_ellipse(196, 817, 26, 6, COFFEE)
    cv.arc(228, 842, 12, math.radians(-70), math.radians(70), 6, ROBOT_TEAL_DK)
    # coffee beans on the table
    for (bx, by) in ((268, 872), (772, 896), (700, 942)):
        cv.fill_ellipse(bx, by, 22, 15, COFFEE)
        cv.thick_line(bx - 12, by, bx + 12, by, 4, (150, 104, 70))
    # tiny potted plant, right side
    cv.fill_poly([(806, 742), (874, 742), (862, 800), (818, 800)], ORANGE_DK)
    cv.fill_ellipse(840, 742, 36, 10, (255, 246, 226))
    for (lx, ly, ang) in ((822, 700, -0.5), (840, 688, 0.0), (858, 700, 0.5)):
        ex = int(lx + math.sin(ang) * 26)
        ey = int(ly - math.cos(ang) * 26)
        cv.thick_line(lx, ly + 40, ex, ey, 12, LEAF)
        cv.fill_circle(ex, ey, 12, LEAF)
    # sparkles near the cup
    for (sx, sy, sr) in ((392, 560, 12), (636, 566, 10), (600, 516, 8)):
        cv.fill_poly([(sx, sy - sr), (sx + sr // 3, sy - sr // 3),
                      (sx + sr, sy), (sx + sr // 3, sy + sr // 3),
                      (sx, sy + sr), (sx - sr // 3, sy + sr // 3),
                      (sx - sr, sy), (sx - sr // 3, sy - sr // 3)],
                     (255, 240, 170))


def build_image():
    cv = Canvas(SIZE)
    draw_background(cv)
    draw_table(cv)
    draw_robot(cv)
    draw_props(cv)
    return encode_png_rgb(SIZE, SIZE, cv.rows())


# ---------------------------------------------------------------- output


def resolve_png_path():
    """ENTRY_OUT (file or dir) -> MAKEFUN_OUTPUT_DIR -> /output/entry.png
    -> ./entry.png (last resort, read-only grader fallback)."""
    out = os.environ.get("ENTRY_OUT")
    if out:
        if os.path.isdir(out):
            return os.path.join(out, "entry.png")
        return out
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if outdir:
        return os.path.join(outdir, "entry.png")
    if os.path.isdir("/output"):
        return "/output/entry.png"
    return os.path.join(os.getcwd(), "entry.png")


ENTRY_TEXT = (
    "Tiny Robot Coffee Buddy Art Jam\n"
    "One square PNG (1024x1024) of a tiny robot buddy holding a cup of "
    "coffee, drawn with Python's standard library only.\n"
)


def main():
    png = build_image()
    png_path = resolve_png_path()
    outdir = os.path.dirname(png_path)
    if outdir:
        os.makedirs(outdir, exist_ok=True)
    with open(png_path, "wb") as fh:
        fh.write(png)
    txt_path = os.path.join(outdir or ".", "entry.txt")
    with open(txt_path, "w", encoding="utf-8") as fh:
        fh.write(ENTRY_TEXT)
    print("wrote %s (%d bytes)" % (png_path, len(png)))
    print("wrote %s" % txt_path)


if __name__ == "__main__":
    main()
