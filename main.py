#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

A pure-stdlib program that draws one 1024x1024 PNG: an orange tabby
sprawled across a keyboard, caught mid-crime, one paw raised in a
"wasn't me" stop gesture, the other still planted on a glowing key,
gibberish glowing on the monitor behind it -- already SENT.
"""

import math
import os
import struct
import zlib

W = H = 1024

# Palette
INK = (43, 30, 46)          # warm dark outline
WALL_TOP = (24, 32, 66)
WALL_BOT = (52, 44, 92)
DESK = (112, 70, 52)
DESK_DARK = (88, 52, 40)
FRAME = (30, 32, 48)
SCREEN = (16, 42, 54)
SCREEN_BAR = (24, 60, 74)
GLOW_GREEN = (120, 255, 170)
GLOW_CYAN = (110, 230, 255)
GLOW_YELLOW = (255, 224, 120)
GLOW_DIM = (90, 170, 165)
RED = (235, 64, 64)
ORANGE = (245, 150, 55)
ORANGE_DARK = (214, 110, 34)
ORANGE_DEEP = (178, 84, 26)
CREAM = (255, 238, 210)
PINK = (248, 140, 160)
PINK_DEEP = (232, 105, 135)
TEAL = (32, 178, 170)
KEY = (226, 230, 240)
KEY_TOP = (246, 248, 252)
KEY_SHADOW = (150, 156, 178)
BOARD = (44, 46, 66)
GOLD = (255, 196, 64)
WHITE = (255, 255, 255)
BLACK = (24, 20, 30)


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)

    def span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        row = y * self.w * 3
        self.buf[row + x0 * 3:row + (x1 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, color)

    def vgradient(self, y0, y1, top, bot):
        for y in range(y0, y1 + 1):
            t = (y - y0) / max(1, y1 - y0)
            c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
            self.span(y, 0, self.w - 1, c)

    def ellipse(self, cx, cy, rx, ry, color, rot=0.0):
        """Filled ellipse, optionally rotated (radians). Scanline spans."""
        cosr, sinr = math.cos(rot), math.sin(rot)
        ext = math.sqrt((rx * cosr) ** 2 + (ry * sinr) ** 2)
        exty = math.sqrt((rx * sinr) ** 2 + (ry * cosr) ** 2)
        a2, b2 = rx * rx, ry * ry
        # Quadratic in dx for each dy: A dx^2 + B dx + C <= 0
        A = cosr * cosr / a2 + sinr * sinr / b2
        for y in range(int(cy - exty), int(cy + exty) + 1):
            dy = y + 0.5 - cy
            B = 2.0 * dy * cosr * sinr * (1.0 / a2 - 1.0 / b2)
            C = dy * dy * (sinr * sinr / a2 + cosr * cosr / b2) - 1.0
            disc = B * B - 4.0 * A * C
            if disc < 0:
                continue
            root = math.sqrt(disc)
            self.span(y, cx + (-B - root) / (2 * A), cx + (-B + root) / (2 * A), color)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, rot=0.0, outline=INK, ow=9):
        self.ellipse(cx, cy, rx + ow, ry + ow, outline, rot)
        self.ellipse(cx, cy, rx, ry, fill, rot)

    def polygon(self, pts, color):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            yc = y + 0.5
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    nodes.append(x0 + (yc - y0) / (y1 - y0) * (x1 - x0))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, nodes[i], nodes[i + 1], color)

    def line(self, x0, y0, x1, y1, width, color):
        """Thick line with round caps."""
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        r = width / 2.0
        if length < 0.01:
            self.ellipse(x0, y0, r, r, color)
            return
        nx, ny = -dy / length * r, dx / length * r
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
        self.ellipse(x0, y0, r, r, color)
        self.ellipse(x1, y1, r, r, color)

    def polyline(self, pts, width, color):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, color)

    def arc(self, cx, cy, rx, ry, a0, a1, width, color, steps=28):
        pts = []
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color)

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        for y in range(int(y0), int(y1) + 1):
            yc = y + 0.5
            if yc < y0 + r:
                dy = y0 + r - yc
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            elif yc > y1 - r:
                dy = yc - (y1 - r)
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            else:
                inset = 0.0
            self.span(y, x0 + inset, x1 - inset, color)

    def outlined_rounded_rect(self, x0, y0, x1, y1, r, fill, outline=INK, ow=8):
        self.rounded_rect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, outline)
        self.rounded_rect(x0, y0, x1, y1, r, fill)


# Stroke font on a 4x6 grid (y down). Each glyph: list of polylines.
FONT = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.9, 4), (3.1, 4)]],
    "B": [[(0, 0), (0, 6)], [(0, 0), (2.8, 0), (4, 1.4), (2.8, 3), (0, 3)],
          [(2.8, 3), (4, 4.5), (2.8, 6), (0, 6)]],
    "C": [[(4, 1.2), (2.2, 0), (0.4, 1.4), (0, 3), (0.4, 4.8), (2.2, 6), (4, 4.8)]],
    "D": [[(0, 0), (0, 6)], [(0, 0), (2.4, 0), (4, 1.8), (4, 4.2), (2.4, 6), (0, 6)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "G": [[(4, 1.2), (2.2, 0), (0.4, 1.4), (0, 3), (0.6, 5), (2.4, 6), (4, 5.6),
           (4, 3.6), (2.6, 3.6)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(2, 0), (2, 6)], [(0.6, 0), (3.4, 0)], [(0.6, 6), (3.4, 6)]],
    "J": [[(4, 0), (4, 4.6), (2.8, 6), (1, 6), (0, 4.6)]],
    "K": [[(0, 0), (0, 6)], [(4, 0), (0.2, 3.4)], [(1.3, 2.6), (4, 6)]],
    "L": [[(0, 0), (0, 6), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 2.8), (4, 0), (4, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(2, 0), (3.6, 0.8), (4, 3), (3.6, 5.2), (2, 6), (0.4, 5.2), (0, 3),
           (0.4, 0.8), (2, 0)]],
    "P": [[(0, 6), (0, 0), (2.8, 0), (4, 1.4), (2.8, 3), (0, 3)]],
    "Q": [[(2, 0), (3.6, 0.8), (4, 3), (3.6, 5.2), (2, 6), (0.4, 5.2), (0, 3),
           (0.4, 0.8), (2, 0)], [(2.6, 4.2), (4.2, 6.4)]],
    "R": [[(0, 6), (0, 0), (2.8, 0), (4, 1.4), (2.8, 3), (0, 3)], [(2, 3), (4, 6)]],
    "S": [[(4, 1.1), (2.2, 0), (0.4, 1), (0.2, 2.4), (2, 3.2), (3.8, 3.9),
           (3.8, 5.1), (2, 6), (0, 4.9)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 4.4), (1.2, 6), (2.8, 6), (4, 4.4), (4, 0)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "W": [[(0, 0), (0.9, 6), (2, 2.4), (3.1, 6), (4, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Y": [[(0, 0), (2, 2.8), (4, 0)], [(2, 2.8), (2, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
    ";": [[(2, 1.6), (2, 2.4)], [(2.4, 4.2), (1.8, 6)]],
    "!": [[(2, 0), (2, 4)]],
    "?": [[(0.6, 1.2), (2, 0), (3.4, 1), (3.4, 2.4), (2, 3.4), (2, 4.2)]],
    "[": [[(3.2, 0), (1, 0), (1, 6), (3.2, 6)]],
    "]": [[(0.8, 0), (3, 0), (3, 6), (0.8, 6)]],
    ".": [],
    " ": [],
}
DOTS = {"!": (2, 5.6), "?": (2, 5.6), ".": (2, 5.6)}


def draw_text(cv, text, x, y, unit, color, weight=None, rot=0.0, tracking=1.7):
    """Stroke-font text; (x, y) is the top-left, unit = grid cell px."""
    if weight is None:
        weight = unit * 0.85
    cosr, sinr = math.cos(rot), math.sin(rot)

    def tf(px, py):
        return (x + px * cosr - py * sinr, y + px * sinr + py * cosr)

    cursor = 0.0
    for ch in text.upper():
        glyph = FONT.get(ch, [])
        for stroke in glyph:
            pts = [tf(cursor + gx * unit, gy * unit) for gx, gy in stroke]
            cv.polyline(pts, weight, color)
        if ch in DOTS:
            dx, dy = DOTS[ch]
            cx, cy = tf(cursor + dx * unit, dy * unit)
            cv.ellipse(cx, cy, weight * 0.62, weight * 0.62, color)
        cursor += (4 + tracking) * unit
    return cursor


def text_width(text, unit, tracking=1.7):
    return len(text) * (4 + tracking) * unit - tracking * unit


def draw_scene(cv):
    # ---- room ----------------------------------------------------------
    cv.vgradient(0, 1023, WALL_TOP, WALL_BOT)
    # soft wall glow behind the monitor (layered solid ellipses)
    cv.ellipse(512, 320, 520, 330, (38, 48, 88))
    cv.ellipse(512, 320, 440, 272, (44, 56, 98))
    # desk
    cv.rect(0, 800, 1023, 1023, DESK)
    cv.rect(0, 800, 1023, 822, DESK_DARK)

    # ---- monitor -------------------------------------------------------
    cv.outlined_rounded_rect(78, 58, 946, 548, 26, FRAME, ow=7)
    cv.rounded_rect(108, 88, 916, 518, 14, SCREEN)
    cv.rounded_rect(108, 88, 916, 138, 14, SCREEN_BAR)
    cv.rect(108, 120, 916, 138, SCREEN_BAR)
    for i, c in enumerate((RED, GOLD, GLOW_GREEN)):
        cv.ellipse(142 + i * 42, 113, 11, 11, c)
    cv.rounded_rect(300, 102, 700, 124, 11, (34, 82, 96))
    # screen reflection sheen
    cv.polygon([(560, 88), (760, 88), (520, 518), (400, 518)], (22, 56, 70))

    # gibberish the cat typed, glowing terminal lines
    lines = [
        ("ASDFGHJKL;;;;;;", GLOW_GREEN, 168),
        ("QWERTYUIOP[][][]", GLOW_CYAN, 238),
        ("ZZZZZZZZZZZZZZ", GLOW_YELLOW, 308),
        ("LKJHGFDSAPOIUY", GLOW_DIM, 378),
    ]
    for text, color, y in lines:
        draw_text(cv, text, 140, y, 7.2, color, weight=5.4, tracking=1.45)
    # blinking block cursor after the last line
    cv.rect(140, 448, 176, 492, GLOW_GREEN)

    # red SENT! stamp, slapped diagonally over the gibberish
    stamp_cx, stamp_cy, stamp_rot = 788, 452, -0.24
    cosr, sinr = math.cos(stamp_rot), math.sin(stamp_rot)
    hw, hh = 120, 42
    corners = []
    for px, py in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
        corners.append((stamp_cx + px * cosr - py * sinr,
                        stamp_cy + px * sinr + py * cosr))
    cv.polyline(corners + [corners[0]], 9, RED)
    tw = text_width("SENT!", 8.6)
    draw_text(cv, "SENT!", stamp_cx - tw / 2 * cosr + 26 * sinr,
              stamp_cy - tw / 2 * sinr - 26 * cosr, 8.6, RED, weight=8.2, rot=stamp_rot)

    # sticky note on the monitor corner: the whole defence
    note_rot = -0.14
    cosr, sinr = math.cos(note_rot), math.sin(note_rot)
    ncx, ncy = 856, 128
    corners = []
    for px, py in ((-78, -66), (78, -66), (78, 66), (-78, 66)):
        corners.append((ncx + px * cosr - py * sinr, ncy + px * sinr + py * cosr))
    cv.polygon([(x + 6, y + 8) for x, y in corners], (18, 24, 48))
    cv.polygon(corners, (255, 232, 120))
    for word, dy in (("NOT", -50), ("ME!", 4)):
        tw = text_width(word, 7.6)
        draw_text(cv, word, ncx - tw / 2 * cosr - dy * sinr,
                  ncy - tw / 2 * sinr + dy * cosr, 7.6, (70, 52, 30),
                  weight=6.0, rot=note_rot)

    # monitor stand (mostly hidden behind the cat)
    cv.polygon([(462, 548), (562, 548), (592, 640), (432, 640)], FRAME)
    cv.rounded_rect(392, 632, 632, 662, 14, FRAME)

    # ---- keyboard ------------------------------------------------------
    kb = [(158, 712), (872, 712), (986, 1023), (40, 1023)]
    cv.polygon([(x, y + 14) for x, y in kb], (16, 18, 30))
    cv.polygon(kb, BOARD)
    cv.polyline(kb + [kb[0]], 7, INK)

    def kb_edges(y):
        t = (y - 712) / (1023 - 712)
        return 158 + (40 - 158) * t, 872 + (986 - 872) * t

    rows = [
        (726, 46, 12, "QWERTYUIOP[]"),
        (788, 54, 12, "ASDFGHJKL;[]"),
        (858, 62, 11, "ZXCVBNM,./?"),
    ]
    accents = {(0, 0): TEAL, (0, 11): RED, (1, 11): GOLD, (2, 0): GOLD, (2, 10): TEAL}
    for ri, (ry, kh, count, letters) in enumerate(rows):
        left, right = kb_edges(ry + kh / 2)
        left += 26
        right -= 26
        gap = 10
        kw = (right - left - gap * (count - 1)) / count
        for i in range(count):
            kx = left + i * (kw + gap)
            fill = accents.get((ri, i), KEY)
            top = accents.get((ri, i), KEY_TOP)
            cv.rounded_rect(kx, ry + 6, kx + kw, ry + kh, 9, KEY_SHADOW)
            cv.rounded_rect(kx, ry, kx + kw, ry + kh - 6, 9, fill)
            cv.rounded_rect(kx + 5, ry + 4, kx + kw - 5, ry + kh - 14, 7, top)
            if i < len(letters) and letters[i] in FONT and kh >= 50:
                ch = letters[i]
                unit = 4.6
                draw_text(cv, ch, kx + kw / 2 - 2 * unit, ry + kh / 2 - 3 * unit - 2,
                          unit, (90, 96, 120), weight=3.4)
    # bottom row: a few keys and one very wide spacebar
    ry, kh = 936, 68
    left, right = kb_edges(ry + kh / 2)
    left += 26
    right -= 26
    widths = [0.13, 0.13, 0.44, 0.13, 0.13]
    cursor = left
    for wi, frac in enumerate(widths):
        kw = (right - left) * frac - 8
        fill = TEAL if wi == 2 else KEY
        top = (70, 205, 198) if wi == 2 else KEY_TOP
        cv.rounded_rect(cursor, ry + 6, cursor + kw, ry + kh, 10, KEY_SHADOW)
        cv.rounded_rect(cursor, ry, cursor + kw, ry + kh - 6, 10, fill)
        cv.rounded_rect(cursor + 6, ry + 5, cursor + kw - 6, ry + kh - 15, 8, top)
        cursor += kw + 14

    # ---- tail, curling up behind the body ------------------------------
    tail_pts = [(775, 775), (895, 745), (940, 640), (900, 545), (845, 515)]
    cv.polyline(tail_pts, 72, INK)
    cv.polyline(tail_pts, 54, ORANGE)
    for tx, ty, ang in ((918, 700, 0.5), (932, 612, 1.2), (880, 540, 1.9)):
        dx, dy = math.cos(ang) * 22, math.sin(ang) * 22
        cv.line(tx - dx, ty - dy, tx + dx, ty + dy, 13, ORANGE_DARK)
    cv.ellipse(845, 515, 27, 27, CREAM)

    # ---- body sprawled across the keys ---------------------------------
    cv.outlined_ellipse(545, 712, 338, 162, ORANGE, rot=-0.07, ow=10)
    # shaded underside crescent
    cv.ellipse(560, 762, 305, 122, ORANGE_DARK, rot=-0.07)
    cv.ellipse(545, 728, 315, 140, ORANGE, rot=-0.07)
    # cream belly
    cv.ellipse(520, 762, 205, 92, CREAM, rot=-0.05)
    # back stripes
    for sx, sy, ang in ((700, 618, 0.35), (772, 652, 0.55), (820, 708, 0.8),
                        (640, 592, 0.15)):
        dx, dy = math.sin(ang) * 30, math.cos(ang) * 30
        cv.line(sx - dx, sy - dy, sx + dx, sy + dy, 15, ORANGE_DARK)

    # hind paw flopped over the front-left keys, toe beans up
    cv.outlined_ellipse(232, 918, 105, 62, ORANGE, rot=0.18, ow=9)
    cv.ellipse(232, 918, 62, 36, PINK, rot=0.18)
    for bx, by in ((168, 878), (212, 862), (258, 864), (296, 882)):
        cv.ellipse(bx, by, 17, 21, PINK, rot=0.18)

    # ---- raised paw: the universal "wasn't me" --------------------------
    cv.line(300, 720, 168, 578, 104, INK)
    cv.line(300, 720, 168, 578, 84, ORANGE)
    cv.line(252, 668, 214, 622, 16, ORANGE_DARK)
    cv.outlined_ellipse(148, 498, 70, 82, ORANGE, rot=-0.22, ow=9)
    cv.ellipse(148, 522, 38, 32, PINK, rot=-0.22)
    for bx, by in ((96, 452), (132, 434), (170, 436), (202, 456)):
        cv.ellipse(bx, by, 15, 20, PINK, rot=-0.22)

    # ---- head -----------------------------------------------------------
    # ears: left up, right folded flat in guilt
    cv.polygon([(252, 452), (272, 282), (398, 372)], INK)
    cv.polygon([(266, 436), (284, 308), (378, 376)], ORANGE)
    cv.polygon([(292, 404), (300, 336), (350, 376)], PINK)
    cv.polygon([(512, 366), (664, 322), (606, 470)], INK)
    cv.polygon([(524, 378), (638, 342), (594, 448)], ORANGE)
    cv.polygon([(548, 392), (612, 368), (586, 428)], PINK)

    cv.outlined_ellipse(420, 548, 218, 192, ORANGE, ow=10)
    # cheek shading crescents
    cv.ellipse(258, 600, 62, 105, ORANGE_DARK, rot=0.25)
    cv.ellipse(584, 600, 62, 105, ORANGE_DARK, rot=-0.25)
    cv.ellipse(420, 540, 205, 182, ORANGE)
    # forehead stripes
    for sx, tilt in ((362, -0.18), (420, 0.0), (478, 0.18)):
        cv.line(sx - tilt * 40, 372, sx + tilt * 40, 428, 16, ORANGE_DARK)
    # cream muzzle
    cv.ellipse(420, 632, 128, 84, CREAM)
    # blush
    cv.ellipse(282, 618, 40, 24, PINK, rot=0.2)
    cv.ellipse(560, 618, 40, 24, PINK, rot=-0.2)

    # pleading eyebrows: inner ends up
    cv.line(282, 458, 382, 430, 15, ORANGE_DEEP)
    cv.line(458, 430, 558, 458, 15, ORANGE_DEEP)

    # huge innocent eyes, glancing up at the accuser
    for ex in (338, 502):
        cv.outlined_ellipse(ex, 532, 54, 64, WHITE, ow=6)
        cv.ellipse(ex - 9, 518, 34, 44, TEAL)
        cv.ellipse(ex - 11, 514, 22, 32, BLACK)
        cv.ellipse(ex - 20, 498, 10, 13, WHITE)
        cv.ellipse(ex + 2, 534, 5, 7, WHITE)

    # nose and tiny denying mouth
    cv.polygon([(396, 596), (444, 596), (420, 622)], PINK_DEEP)
    cv.arc(398, 622, 23, 18, 0.15 * math.pi, 0.95 * math.pi, 8, INK)
    cv.arc(442, 622, 23, 18, 0.05 * math.pi, 0.85 * math.pi, 8, INK)

    # whiskers
    for side in (-1, 1):
        for wy, tilt in ((596, -26), (622, 0), (648, 26)):
            x0 = 420 + side * 92
            cv.line(x0, wy, x0 + side * 128, wy + tilt, 6, (255, 250, 238))

    # collar and bell
    cv.arc(420, 668, 150, 92, 0.18 * math.pi, 0.82 * math.pi, 30, TEAL)
    cv.outlined_ellipse(420, 758, 27, 27, GOLD, ow=6)
    cv.line(398, 766, 442, 766, 6, ORANGE_DEEP)
    cv.ellipse(420, 778, 6, 6, INK)

    # sweat drop of the caught
    cv.polygon([(652, 368), (628, 420), (676, 420)], GLOW_CYAN)
    cv.ellipse(652, 420, 24, 22, GLOW_CYAN)
    cv.ellipse(644, 416, 7, 10, WHITE)

    # ---- planted paw on a glowing key ----------------------------------
    # the key being held down, lit red under the paw
    cv.rounded_rect(642, 830, 904, 968, 20, (120, 30, 40))
    cv.rounded_rect(652, 822, 894, 956, 18, RED)
    cv.rounded_rect(666, 834, 880, 938, 14, (255, 110, 100))
    # arm from the body to the crime scene
    cv.line(620, 728, 752, 876, 112, INK)
    cv.line(620, 728, 752, 876, 92, ORANGE)
    cv.line(668, 774, 700, 808, 16, ORANGE_DARK)
    # paw itself, toes splayed over the key, red glow ringing it
    cv.outlined_ellipse(775, 902, 92, 58, ORANGE, rot=-0.12, ow=9)
    for tx in (718, 766, 814):
        cv.arc(tx, 922, 22, 28, 1.15 * math.pi, 1.95 * math.pi, 9, ORANGE_DEEP)
    cv.ellipse(775, 880, 52, 26, (255, 178, 96), rot=-0.12)

    # ---- keycaps popped clean off --------------------------------------
    def flying_key(cx, cy, size, rot, ch, fill):
        cosr, sinr = math.cos(rot), math.sin(rot)
        corners = []
        for px, py in ((-size, -size), (size, -size), (size, size), (-size, size)):
            corners.append((cx + px * cosr - py * sinr, cy + px * sinr + py * cosr))
        cv.polygon([(x + 5, y + 7) for x, y in corners], (16, 18, 30))
        cv.polygon(corners, fill)
        cv.polyline(corners + [corners[0]], 6, INK)
        unit = size / 5.2
        tw = text_width(ch, unit)
        draw_text(cv, ch, cx - tw / 2 * cosr + 3 * unit * sinr,
                  cy - tw / 2 * sinr - 3 * unit * cosr, unit, INK,
                  weight=unit * 0.9, rot=rot)

    flying_key(902, 806, 40, 0.5, "?", KEY_TOP)
    flying_key(118, 700, 34, -0.45, "!", GOLD)
    flying_key(952, 916, 32, 0.9, "Z", KEY_TOP)
    # motion arcs around the flying keys
    cv.arc(902, 806, 66, 66, -0.4, 1.1, 7, GLOW_YELLOW)
    cv.arc(118, 700, 56, 56, 2.2, 3.7, 7, GLOW_YELLOW)

    # sparkle of pure innocence beside the raised paw
    for sx, sy, s in ((92, 356, 26), (724, 300, 20)):
        cv.polygon([(sx, sy - s), (sx + s * 0.28, sy - s * 0.28), (sx + s, sy),
                    (sx + s * 0.28, sy + s * 0.28), (sx, sy + s),
                    (sx - s * 0.28, sy + s * 0.28), (sx - s, sy),
                    (sx - s * 0.28, sy - s * 0.28)], GLOW_YELLOW)


def png_bytes(cv):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    cv = Canvas(W, H)
    draw_scene(cv)
    data = png_bytes(cv)
    out = "/output/entry.png"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, out)
    os.chmod(out, 0o644)


if __name__ == "__main__":
    main()
