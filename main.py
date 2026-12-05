#!/usr/bin/env python3
"""Cutest Cat Photo Contest - entry program.

Draws a fluffy orange tabby kitten in a sunny window with pure Python
standard library (no Pillow, no numpy, no network) and writes the portrait
as a PNG to /output/entry.png (or the path given as argv[1]).

The picture is painted with a small software rasterizer: layered ellipses,
polygons, soft radial glows and hundreds of tiny fur strokes.
"""

import math
import os
import random
import struct
import sys
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- buffer ---
buf = bytearray(W * H * 3)


def blend_px(x, y, r, g, b, a):
    """Blend one pixel with alpha a (0..255)."""
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if a >= 255:
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
        elif a > 0:
            ia = 255 - a
            buf[i] = (buf[i] * ia + r * a) // 255
            buf[i + 1] = (buf[i + 1] * ia + g * a) // 255
            buf[i + 2] = (buf[i + 2] * ia + b * a) // 255


def fill_row(y, x0, x1, r, g, b, a=255):
    """Fill a horizontal span on row y (clipped)."""
    if y < 0 or y >= H or x1 < x0:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    n = x1 - x0 + 1
    base = (y * W + x0) * 3
    if a >= 255:
        buf[base:base + 3 * n] = bytes((r, g, b)) * n
    elif a > 0:
        ia = 255 - a
        for x in range(x0, x1 + 1):
            i = (y * W + x) * 3
            buf[i] = (buf[i] * ia + r * a) // 255
            buf[i + 1] = (buf[i + 1] * ia + g * a) // 255
            buf[i + 2] = (buf[i + 2] * ia + b * a) // 255


def lerp_color(c0, c1, t):
    return (int(c0[0] + (c1[0] - c0[0]) * t),
            int(c0[1] + (c1[1] - c0[1]) * t),
            int(c0[2] + (c1[2] - c0[2]) * t))


def fill_ellipse(cx, cy, rx, ry, color, alpha=255, top_color=None):
    """Filled ellipse, optionally with a vertical gradient top->bottom."""
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry) + 1)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        if dy <= -1.0 or dy >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        if top_color is not None:
            t = (y - (cy - ry)) / (2.0 * ry)
            r, g, b = lerp_color(top_color, color, t)
        else:
            r, g, b = color
        fill_row(y, int(cx - dx), int(cx + dx), r, g, b, alpha)


def fill_poly(points, color, alpha=255):
    """Scanline polygon fill (points = list of (x, y))."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)) + 1)
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, y0p = points[i]
            x1, y1p = points[(i + 1) % n]
            if (y0p <= y < y1p) or (y1p <= y < y0p):
                t = (y - y0p) / (y1p - y0p)
                xs.append(x0 + t * (x1 - x0))
        if len(xs) < 2:
            continue
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            fill_row(y, int(xs[k]), int(xs[k + 1]), color[0], color[1],
                     color[2], alpha)


def soft_circle(cx, cy, r, color, alpha):
    """Circle with a soft radial falloff (alpha at centre, 0 at edge)."""
    x0 = max(0, int(cx - r))
    x1 = min(W - 1, int(cx + r) + 1)
    y0 = max(0, int(cy - r))
    y1 = min(H - 1, int(cy + r) + 1)
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            d = math.hypot(x - cx, y - cy) / r
            if d >= 1.0:
                continue
            a = int(alpha * (1.0 - d * d))
            blend_px(x, y, color[0], color[1], color[2], a)


def draw_line(x0, y0, x1, y1, color, alpha=255, width=1):
    """Thin anti-aliased-ish line via DDA with a small round brush."""
    dx = x1 - x0
    dy = y1 - y0
    steps = int(max(abs(dx), abs(dy))) + 1
    rad = max(1, width // 2)
    for s in range(steps + 1):
        t = s / steps
        x = x0 + dx * t
        y = y0 + dy * t
        for oy in range(-rad, rad + 1):
            for ox in range(-rad, rad + 1):
                if ox * ox + oy * oy <= rad * rad + 1:
                    blend_px(int(round(x)) + ox, int(round(y)) + oy,
                             color[0], color[1], color[2], alpha)


def fur_strokes(rng, cx, cy, rx, ry, shades, count, length=14, alpha=110):
    """Short curved strokes hugging an ellipse edge, for fur texture."""
    for _ in range(count):
        ang = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.86, 1.0)
        x = cx + math.cos(ang) * rx * rr
        y = cy + math.sin(ang) * ry * rr
        # stroke direction: tangent-ish, slightly outward
        tang = ang + math.pi / 2 + rng.uniform(-0.4, 0.4)
        ln = rng.uniform(length * 0.5, length)
        x2 = x + math.cos(tang) * ln
        y2 = y + math.sin(tang) * ln * 0.7
        c = shades[rng.randrange(len(shades))]
        draw_line(x, y, x2, y2, c, alpha, width=2)


# ---------------------------------------------------------------- palette --
CREAM_TOP = (255, 247, 233)
CREAM_BOT = (247, 228, 198)
SKY_TOP = (198, 226, 240)
SKY_BOT = (255, 240, 210)
WOOD = (206, 172, 128)
WOOD_DARK = (178, 142, 98)
FUR = (232, 150, 62)        # main orange
FUR_LIGHT = (246, 190, 110)
FUR_DARK = (198, 112, 38)
FUR_PALE = (252, 214, 160)
STRIPE = (176, 96, 28)
CREAM_FUR = (250, 228, 190)
PINK = (240, 150, 160)
PINK_DARK = (224, 110, 126)
EYE_AMBER = (224, 154, 43)
EYE_DEEP = (160, 96, 18)
YARN = (214, 58, 62)
YARN_DARK = (168, 32, 40)


# ---------------------------------------------------------------- scene ----
def paint_background():
    # Warm cream wall gradient.
    for y in range(H):
        t = y / (H - 1)
        r, g, b = lerp_color(CREAM_TOP, CREAM_BOT, t)
        buf[y * W * 3:(y + 1) * W * 3] = bytes((r, g, b)) * W

    # Window opening: sky seen through the panes.
    wx0, wy0, wx1, wy1 = 70, 46, 954, 872
    for y in range(wy0, wy1 + 1):
        t = (y - wy0) / (wy1 - wy0)
        r, g, b = lerp_color(SKY_TOP, SKY_BOT, t)
        fill_row(y, wx0, wx1, r, g, b)
    # Sun glow, upper left inside the window.
    soft_circle(240, 190, 260, (255, 244, 200), 150)
    soft_circle(240, 190, 150, (255, 250, 220), 170)
    # A few soft clouds.
    for (cx, cy, rx, ry) in [(700, 170, 110, 30), (820, 235, 84, 24),
                             (300, 300, 95, 26), (620, 330, 66, 20)]:
        fill_ellipse(cx, cy, rx, ry, (255, 255, 255), alpha=60)
        fill_ellipse(cx - 28, cy + 8, rx * 0.6, ry * 0.85,
                     (255, 255, 255), alpha=55)
    # Distant soft rooftops / garden blur at the bottom of the window.
    fill_ellipse(200, 880, 260, 60, (190, 205, 150), alpha=110)
    fill_ellipse(820, 890, 280, 70, (176, 196, 140), alpha=110)
    fill_ellipse(512, 900, 320, 55, (205, 190, 140), alpha=90)

    # Window frame: outer border + mullions.
    fw = 26
    fill_row(wy0, wx0, wx1, *WOOD)  # top bar handled by rects below
    for y in range(wy0, wy1 + 1):
        fill_row(y, wx0, wx0 + fw - 1, *WOOD)
        fill_row(y, wx1 - fw + 1, wx1, *WOOD)
    for y in range(wy0, wy0 + fw):
        fill_row(y, wx0, wx1, *WOOD)
    for y in range(wy1 - fw + 1, wy1 + 1):
        fill_row(y, wx0, wx1, *WOOD)
    # Mullions (cross bars).
    for y in range(430, 462):
        fill_row(y, wx0, wx1, *WOOD)
    for x in range(498, 526):
        for y in range(wy0, wy1 + 1):
            blend_px(x, y, *WOOD, 255)
    # Frame inner shadow line.
    for y in range(wy0 + fw, wy1 - fw + 1):
        blend_px(wx0 + fw, y, 120, 92, 60, 60)
        blend_px(wx1 - fw, y, 120, 92, 60, 60)

    # Windowsill.
    for y in range(872, 928):
        t = (y - 872) / 56.0
        r, g, b = lerp_color((222, 190, 146), (196, 160, 114), t)
        fill_row(y, 40, 984, r, g, b)
    for y in range(928, 936):
        fill_row(y, 40, 984, *WOOD_DARK)
    # Soft shadow under the sill on the wall.
    for y in range(936, 980):
        a = int(46 * (1 - (y - 936) / 44.0))
        fill_row(y, 40, 984, 150, 110, 70, a)


def paint_cat(rng):
    # --- tail curled around the right side -------------------------------
    fill_ellipse(812, 786, 148, 52, FUR, top_color=FUR_LIGHT)
    fill_ellipse(886, 726, 66, 58, FUR, top_color=FUR_LIGHT)
    fill_ellipse(872, 700, 34, 16, STRIPE, alpha=70)
    fill_ellipse(900, 740, 30, 14, STRIPE, alpha=60)
    fur_strokes(rng, 812, 786, 148, 52,
                [FUR, FUR_DARK, FUR_LIGHT], 90, length=12, alpha=90)

    # --- body: sitting loaf ----------------------------------------------
    fill_ellipse(512, 726, 252, 208, FUR, top_color=FUR_LIGHT)
    # Belly patch, lighter and creamier.
    fill_ellipse(512, 780, 168, 138, CREAM_FUR, alpha=235)
    fill_ellipse(512, 800, 120, 100, (252, 240, 210), alpha=200)
    # Body stripes on the sides: soft curved bands.
    for (sx, sy, dx) in [(306, 690, 26), (300, 758, 20), (718, 690, -26),
                         (724, 758, -20)]:
        draw_line(sx, sy - 8, sx + dx, sy + 2, STRIPE, 70, width=9)
        draw_line(sx, sy + 2, sx + dx, sy + 12, STRIPE, 60, width=8)
    fur_strokes(rng, 512, 726, 252, 208,
                [FUR, FUR_DARK, FUR_LIGHT, FUR_PALE], 260, length=16)

    # --- front paws -------------------------------------------------------
    for px in (428, 596):
        fill_ellipse(px, 872, 74, 52, FUR, top_color=FUR_LIGHT)
        fill_ellipse(px, 884, 52, 34, CREAM_FUR, alpha=220)
        # toe lines (short, curved)
        for dx in (-18, 0, 18):
            draw_line(px + dx, 872, px + dx, 890, FUR_DARK, 100, width=2)
        # pink toe beans
        for dx in (-20, 0, 20):
            fill_ellipse(px + dx, 898, 8, 6, PINK, alpha=235)
    fur_strokes(rng, 428, 872, 74, 52, [FUR_LIGHT, FUR_PALE], 40, length=10)
    fur_strokes(rng, 596, 872, 74, 52, [FUR_LIGHT, FUR_PALE], 40, length=10)

    # --- head -------------------------------------------------------------
    # Fluffy outline: a ring of soft tufts around the head circle.
    for i in range(40):
        ang = i / 40.0 * 2 * math.pi
        tx = 512 + math.cos(ang) * 206
        ty = 448 + math.sin(ang) * 198
        rr = 20 + rng.uniform(-3, 6)
        fill_ellipse(tx, ty, rr, rr * 0.9, FUR, alpha=210)
    # Head base.
    fill_ellipse(512, 448, 212, 204, FUR, top_color=FUR_LIGHT)
    # Cheek fluff.
    fill_ellipse(330, 520, 74, 58, FUR_LIGHT, alpha=220)
    fill_ellipse(694, 520, 74, 58, FUR_LIGHT, alpha=220)
    # Muzzle / chin patch.
    fill_ellipse(512, 556, 96, 66, CREAM_FUR, alpha=235)
    fill_ellipse(512, 580, 60, 40, (252, 242, 214), alpha=210)
    # Forehead stripes: three soft curved bands.
    for (sx, sy, dx) in [(458, 292, -8), (512, 282, 0), (566, 292, 8)]:
        draw_line(sx, sy - 20, sx + dx, sy + 4, STRIPE, 80, width=8)
    fill_ellipse(402, 306, 24, 9, STRIPE, alpha=60)
    fill_ellipse(622, 306, 24, 9, STRIPE, alpha=60)
    fur_strokes(rng, 512, 448, 212, 204,
                [FUR, FUR_DARK, FUR_LIGHT, FUR_PALE], 320, length=15)

    # --- ears (slightly asymmetric: head tilted a touch to the left) -----
    # Left ear (higher, tilted), blunt rounded tip.
    fill_poly([(352, 302), (316, 178), (332, 168), (448, 238)], FUR)
    fill_poly([(366, 284), (344, 200), (420, 246)], PINK)
    fill_ellipse(348, 206, 12, 10, PINK)
    fill_poly([(372, 270), (354, 218), (400, 248)], PINK_DARK, alpha=140)
    # Right ear (a little lower), blunt rounded tip.
    fill_poly([(672, 308), (692, 172), (708, 182), (576, 244)], FUR)
    fill_poly([(658, 290), (680, 208), (604, 252)], PINK)
    fill_ellipse(676, 212, 12, 10, PINK)
    fill_poly([(652, 276), (670, 224), (624, 254)], PINK_DARK, alpha=140)
    # Ear fur tufts.
    fur_strokes(rng, 380, 240, 60, 60, [FUR_LIGHT, FUR_PALE], 26, length=10)
    fur_strokes(rng, 644, 246, 60, 60, [FUR_LIGHT, FUR_PALE], 26, length=10)

    # --- eyes: huge, round, amber ---------------------------------------
    for (ex, ey) in ((424, 428), (600, 424)):
        # eye white rim / outline
        fill_ellipse(ex, ey, 62, 64, (255, 252, 246))
        fill_ellipse(ex, ey, 58, 60, (84, 52, 26))
        # iris: concentric amber rings
        fill_ellipse(ex, ey, 52, 54, EYE_DEEP)
        fill_ellipse(ex, ey, 46, 48, EYE_AMBER)
        fill_ellipse(ex, ey, 38, 40, (238, 176, 66))
        fill_ellipse(ex, ey, 28, 30, (246, 198, 96))
        # pupil: tall dark oval
        fill_ellipse(ex, ey, 15, 30, (24, 14, 8))
        # highlights: big sparkle + small dot
        fill_ellipse(ex - 18, ey - 20, 13, 14, (255, 255, 255))
        fill_ellipse(ex + 16, ey + 16, 6, 6, (255, 255, 255), alpha=220)
        # upper lid arc, soft
        draw_line(ex - 46, ey - 38, ex - 20, ey - 56, FUR_DARK, 80, width=2)
        draw_line(ex - 20, ey - 56, ex + 12, ey - 58, FUR_DARK, 80, width=2)
        draw_line(ex + 12, ey - 58, ex + 44, ey - 40, FUR_DARK, 80, width=2)
        # lower lid line, soft
        draw_line(ex - 44, ey + 44, ex + 44, ey + 44, FUR_DARK, 70, width=2)

    # --- nose, mouth, blush, whiskers -----------------------------------
    # Tiny pink nose (rounded triangle).
    fill_poly([(496, 528), (528, 528), (512, 550)], PINK)
    fill_ellipse(512, 530, 17, 9, PINK)
    fill_ellipse(512, 534, 11, 6, (248, 176, 184))
    # Mouth: small "w" curve under the nose.
    draw_line(512, 550, 500, 566, FUR_DARK, 150, width=2)
    draw_line(500, 566, 484, 560, FUR_DARK, 150, width=2)
    draw_line(512, 550, 524, 566, FUR_DARK, 150, width=2)
    draw_line(524, 566, 540, 560, FUR_DARK, 150, width=2)
    # Tiny pink tongue peeking out, just below the mouth.
    fill_ellipse(512, 584, 11, 9, (238, 130, 146), alpha=230)
    # Blush.
    soft_circle(392, 512, 34, (244, 150, 140), 70)
    soft_circle(632, 508, 34, (244, 150, 140), 70)
    # Whiskers: short, pale cream, gently fanning out from the muzzle.
    for (sx, sy, mx, my, ex, ey) in [
            (456, 546, 400, 532, 344, 522), (456, 558, 398, 558, 342, 560),
            (456, 570, 402, 584, 350, 598),
            (568, 542, 624, 528, 680, 518), (568, 554, 626, 554, 682, 556),
            (568, 566, 622, 580, 674, 594)]:
        draw_line(sx, sy, mx, my, (255, 246, 228), 175, width=2)
        draw_line(mx, my, ex, ey, (255, 246, 228), 175, width=2)


def paint_yarn(rng):
    # Red yarn ball beside the right paw, with a loose strand.
    bx, by, br = 806, 838, 74
    fill_ellipse(bx, by, br, br, YARN, top_color=(232, 96, 92))
    # Curved yarn strands: arcs drawn as short chord segments.
    for k in range(9):
        y0 = by - br + 10 + k * 16
        span = math.sqrt(max(1.0, br * br - (y0 - by) ** 2))
        x0 = bx - span + 6
        x1 = bx + span - 6
        steps = 14
        for s in range(steps):
            t0 = s / steps
            t1 = (s + 1) / steps
            xa = x0 + (x1 - x0) * t0
            xb = x0 + (x1 - x0) * t1
            ya = y0 + math.sin(t0 * math.pi * 2 + k) * 7
            yb = y0 + math.sin(t1 * math.pi * 2 + k) * 7
            draw_line(xa, ya, xb, yb,
                      YARN_DARK if k % 2 else (150, 28, 36), 150, width=3)
    # Highlight on the ball.
    fill_ellipse(bx - 24, by - 26, 22, 16, (255, 150, 148), alpha=120)
    soft_circle(bx - 26, by - 28, 26, (255, 180, 170), 90)
    # Loose strand curling smoothly from the ball toward the paw.
    prev = None
    for s in range(25):
        t = s / 24.0
        x = 742 - t * 130
        y = 872 + math.sin(t * math.pi * 1.4) * 12 + t * 16
        if prev is not None:
            draw_line(prev[0], prev[1], x, y, YARN_DARK, 210, width=4)
        prev = (x, y)
    # Tiny yarn fuzz.
    fur_strokes(rng, bx, by, br, br, [YARN, (240, 120, 118)], 40, length=9,
                alpha=80)


def paint_light_and_finish(rng):
    # Warm morning light wash from the upper left.
    soft_circle(180, 120, 420, (255, 240, 190), 60)
    soft_circle(512, 300, 700, (255, 246, 220), 26)
    # Dust motes drifting in the light.
    for _ in range(26):
        x = rng.uniform(120, 900)
        y = rng.uniform(120, 700)
        r = rng.uniform(1.5, 4.0)
        soft_circle(x, y, r, (255, 252, 230), rng.randint(60, 130))
    # Gentle vignette: darken the corners a touch.
    cx, cy = W / 2, H / 2
    maxd = math.hypot(cx, cy)
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - cx, y - cy) / maxd
            if d > 0.62:
                a = int(58 * ((d - 0.62) / 0.38) ** 2)
                i = (y * W + x) * 3
                buf[i] = buf[i] * (255 - a) // 255
                buf[i + 1] = buf[i + 1] * (255 - a) // 255
                buf[i + 2] = buf[i + 2] * (255 - a) // 255


# ------------------------------------------------------------------- png ---
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, w, h, pixels):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += pixels[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)
    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", comp)
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    rng = random.Random(20261206)
    paint_background()
    paint_cat(rng)
    paint_yarn(rng)
    paint_light_and_finish(rng)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    size = write_png(out, W, H, buf)
    print(f"wrote {out}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
