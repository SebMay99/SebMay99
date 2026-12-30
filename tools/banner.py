"""Draw assets/eye.gif, the dark-fantasy animation at the top of the README.

    pip install pillow numpy
    python tools/banner.py

Four flat colours, drawn at 840x315 and doubled with hard edges. A burning eye
over a dark tower sheds embers towards a lone wizard. All noise is made of
waves with a whole number of cycles per loop, and embers advance exactly one
gap per loop, so the GIF repeats without a jump.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "eye.gif")

# Geometry below is in units of a 560x210 canvas; ZOOM turns units into pixels.
ZOOM = 1.5
WIDTH, HEIGHT, SCALE = 840, 315, 2
FRAMES, FRAME_MS = 48, 60
PALETTE = ["#000000", "#8a1708", "#ff6a13", "#ffe49a"]  # black, blood, fire, light
BLACK, BLOOD, FIRE, LIGHT = range(4)

EYE, EYE_W, EYE_H = (238, 82), 86, 37
WIZARD = (470, 146)  # where the feet stand

BAYER = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26],
                  [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22],
                  [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
                  [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]])
rng = np.random.default_rng(3)

Y, X = np.mgrid[0:HEIGHT, 0:WIDTH]
Y, X = Y / ZOOM, X / ZOOM
THRESHOLD = (np.tile(BAYER, (HEIGHT // 8 + 1, WIDTH // 8 + 1))[:HEIGHT, :WIDTH] + 0.5) / 64


def dither(heat):
    """Map 0..1 heat onto the four colours, mixing neighbours with dots."""
    return np.floor(np.clip(heat, 0, 0.9999) * 3 + THRESHOLD).astype(np.uint8)


def flicker(a, b, f, seed):
    """Looping noise that travels towards larger b."""
    noise = np.random.default_rng(seed)
    total = 0
    for octave in range(5):
        k = 1.7 ** octave
        cycles = octave + 1
        pa, pb = noise.uniform(0, 2 * math.pi, 2)
        warp = 0.9 * np.sin(1.3 * k * b + pb + 2 * math.pi * f / FRAMES)
        total = total + np.sin(k * a + warp + pa) * np.cos(0.8 * k * b - 2 * math.pi * cycles * f / FRAMES + pb) / k ** 0.6
    return total / 2.2


def bezier(points, t):
    p0, p1, p2, p3 = (points[:, i, None, :] for i in range(4))
    t = t[..., None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


class Embers:
    """Embers sliding along many Bezier paths, cooling as they go."""

    def __init__(self, paths, copies, length, cooling=(0.22, 0.55)):
        count = len(paths)
        self.paths = np.asarray(paths, float)
        self.copies = copies
        self.phase = rng.random((count, 1))
        self.length = rng.uniform(*length, (count, copies))
        self.wobble = rng.random((count, 1))
        self.cooling = cooling

    def draw(self, d, f):
        t = ((np.arange(self.copies)[None, :] + self.phase + f / FRAMES) / self.copies) % 1
        here = bezier(self.paths, t)
        step = bezier(self.paths, np.minimum(t + 0.01, 1.0)) - here
        step /= np.maximum(np.hypot(step[..., 0], step[..., 1]), 1e-6)[..., None]
        here[..., 1] += 2.2 * np.sin(2 * math.pi * (f / FRAMES + self.wobble + 2 * t)) * t
        here *= ZOOM
        tail = here + step * self.length[..., None]
        age = t + 0.35 * (self.wobble - 0.5)
        color = np.where(age < self.cooling[0], LIGHT, np.where(age < self.cooling[1], FIRE, BLOOD))
        for i, j in np.ndindex(t.shape):
            d.line((*here[i, j], *tail[i, j]), fill=int(color[i, j]))


def eye(f):
    """Return the heat of the eye and the flames licking around it."""
    u, v = (X - EYE[0]) / EYE_W, (Y - EYE[1]) / EYE_H
    # Almond: two arcs meeting in sharp corners. 1 inside, falling to 0 at the lids.
    lid = np.clip(1 - np.abs(u), 0, 1) ** 0.62 * (1 + 0.25 * np.abs(u))
    inside = 1 - np.abs(v) / np.maximum(lid, 1e-3)
    angle = np.arctan2(v * 0.8, u)
    r = np.hypot(u * 2.1, v)
    fibres = flicker(9 * np.cos(angle) + 3 * u, 5 * r + 4 * np.abs(np.sin(angle)), f, 5)
    iris = 0.80 - 0.20 * r + 0.20 * fibres + 0.42 * np.exp(-((r - 0.42) / 0.20) ** 2)
    iris *= np.clip(inside * 5, 0, 1) ** 0.5
    # Slit pupil, narrowing and widening once per loop.
    width = 0.082 + 0.018 * math.sin(2 * math.pi * f / FRAMES)
    slit = np.abs(u) / width + np.abs(v / 0.86) ** 1.8
    iris = np.where(slit < 1, 0, np.where(slit < 1.35, 0.99, iris))

    # Flames: distance outside the lids, eaten by noise that rises and drifts out.
    gap = np.hypot(np.maximum(np.abs(u) - 0.96, 0) * 1.7, np.maximum(np.abs(v) - lid, 0))
    lift = np.where(v < 0, 1.0, 0.55)
    tongues = flicker(X / 9.0, (EYE[1] - Y) / 11.0, f, 8)
    flames = 0.86 - gap / lift * 0.95 + 0.42 * tongues * (0.35 + gap)
    flames = np.clip(flames, 0, 0.92) ** 1.4
    glow = 0.30 * np.exp(-(((X - EYE[0]) / 150) ** 2 + ((Y - EYE[1]) / 78) ** 2) * 1.2)
    glow *= 0.92 + 0.08 * math.sin(4 * math.pi * f / FRAMES)
    return np.where((inside > 0) & (np.abs(u) < 1), iris, np.maximum(flames, glow))


def scaled(points):
    return [(x * ZOOM, y * ZOOM) for x, y in points]


def tower_mask():
    """Tower with two horns that cradle the eye, and jagged hills below."""
    mask = Image.new("L", (WIDTH, HEIGHT))
    d = ImageDraw.Draw(mask)
    cx = EYE[0]
    for side in (-1, 1):
        def at(points):
            return scaled([(cx + side * x, y) for x, y in points])
        d.polygon(at([(0, 128), (14, 127), (30, 119), (46, 104), (57, 84), (62, 58), (68, 86), (64, 106), (51, 124), (34, 138), (22, 146), (0, 146)]), fill=255)
        d.polygon(at([(50, 104), (74, 97), (58, 114)]), fill=255)
        d.polygon(at([(36, 124), (54, 126), (32, 138)]), fill=255)
        d.polygon(at([(0, 138), (22, 142), (19, 156), (24, 158), (18, 164), (20, 184), (27, 187), (22, 194), (26, 212), (0, 212)]), fill=255)
        d.polygon(at([(18, 158), (31, 148), (26, 166), (19, 172)]), fill=255)
        d.polygon(at([(20, 188), (37, 174), (31, 196), (24, 204)]), fill=255)
    return np.asarray(mask) > 0


def hills_mask():
    mask = Image.new("L", (WIDTH, HEIGHT))
    d = ImageDraw.Draw(mask)
    ridge, x, up = [(-5, 215)], -5, True
    while x < 400:
        ridge.append((x, rng.uniform(172, 184) if up else rng.uniform(188, 199)))
        x, up = x + rng.uniform(7, 19), not up
    d.polygon(scaled(ridge + [(400, 215)]), fill=255)
    return np.asarray(mask) > 0


def rim(mask, dx, dy):
    """Pixels of the mask whose neighbour towards the light is empty."""
    return mask & ~np.roll(np.roll(mask, dy, 0), dx, 1)


def tower_windows(d, f):
    for i, (x, y) in enumerate([(-6, 158), (5, 166), (-3, 176), (8, 186), (-9, 192), (2, 200)]):
        color = LIGHT if math.sin(2 * math.pi * (f / FRAMES * 2 + i * 0.29)) > 0.2 else FIRE
        px, py = (EYE[0] + x) * ZOOM, y * ZOOM
        d.line((px, py, px, py + 3), fill=color)


CLIFF = [(408, 215), (416, 188), (411, 178), (424, 163), (421, 156), (436, 148), (452, 146), (490, 146), (512, 143),
         (524, 134), (533, 137), (542, 120), (552, 124), (566, 104), (566, 215)]


def draw_wizard(d, f):
    turn = 2 * math.pi * f / FRAMES
    d.polygon(scaled(CLIFF), fill=BLACK)
    d.line(scaled(CLIFF[:-1]), fill=BLOOD)
    for x0, y0, x1, y1 in [(430, 160, 440, 176), (440, 176, 436, 190), (458, 156, 463, 172), (424, 180, 430, 200), (478, 160, 474, 178)]:
        d.line(scaled([(x0, y0), (x1, y1)]), fill=BLOOD)

    x, y = WIZARD
    # Halo of the staff: rings of dots that breathe with the light.
    sx, sy = x - 14, y - 43
    for ring in range(1, 5):
        radius = ring * 7 + 1.5 * math.sin(turn * 2 - ring)
        dots = 10 + 6 * ring
        for k in range(dots):
            a = 2 * math.pi * (k + (f / FRAMES) * (1 if ring % 2 else -1)) / dots
            px, py = (sx + radius * math.cos(a)) * ZOOM, (sy + radius * math.sin(a)) * ZOOM
            d.point((px, py), fill=LIGHT if ring < 3 else FIRE)

    sway = 1.3 * math.sin(turn)
    # Cloak blown away from the eye, lit along its left edge.
    cloak = [(x - 3, y - 28), (x + 4, y - 28), (x + 8, y - 16), (x + 15 + sway, y - 6), (x + 23 + 2 * sway, y - 3 + sway),
             (x + 15 + sway, y + 1), (x - 8, y + 1), (x - 6, y - 14)]
    d.polygon(scaled(cloak), fill=BLOOD)
    d.line(scaled([cloak[0], cloak[7], cloak[6]]), fill=LIGHT, width=2)
    d.line(scaled([(x + 1, y - 24), (x + 2, y - 10), (x + 6 + sway / 2, y)]), fill=BLACK)
    d.line(scaled([(x + 4, y - 24), (x + 8, y - 11), (x + 16 + sway, y - 3)]), fill=FIRE)
    # Arm, staff and its light.
    d.line(scaled([(x - 1, y - 24), (x - 13, y - 25)]), fill=FIRE, width=3)
    d.line(scaled([(x - 14, y - 41), (x - 12, y + 1)]), fill=FIRE, width=2)
    size = 3.2 + 0.7 * math.sin(turn * 3)
    d.ellipse([c * ZOOM for c in (sx - size, sy - size, sx + size, sy + size)], fill=LIGHT)
    for a in range(4):
        reach = 7 + 2 * math.sin(turn * 2 + a)
        d.line(scaled([(sx, sy), (sx + reach * math.cos(a * math.pi / 2), sy + reach * math.sin(a * math.pi / 2))]), fill=LIGHT)
    # Head, beard and pointed hat.
    d.ellipse([c * ZOOM for c in (x - 4, y - 34, x + 3, y - 26)], fill=FIRE)
    d.polygon(scaled([(x - 4, y - 30), (x + 1, y - 29), (x - 3, y - 17)]), fill=LIGHT)
    d.polygon(scaled([(x - 4, y - 33), (x + 4, y - 34), (x + 8 + sway / 2, y - 46)]), fill=BLOOD)
    d.line(scaled([(x - 4, y - 33), (x + 8 + sway / 2, y - 46)]), fill=FIRE)
    d.line(scaled([(x - 9, y - 32), (x + 8, y - 34)]), fill=FIRE, width=2)


def smoke_embers():
    """Ribbons of fire torn off the eye and blown to the left edge."""
    ribbons, count = 8, 1500
    paths = []
    for index in range(count):
        ribbon = index * ribbons // count
        middle = (ribbon + 0.5) / ribbons
        offset = rng.normal(0, 1)
        angle = math.pi * (0.5 + 1.0 * (1 - middle) + 0.04 * offset)
        reach = rng.uniform(0.75, 1.1)
        sx = EYE[0] + EYE_W * reach * math.cos(angle)
        sy = EYE[1] - 0.9 * EYE_H * reach * math.sin(angle - math.pi) * -1
        paths.append([(sx, sy), (sx - 46, sy - 12 + 10 * middle + 3 * offset),
                      (84 + 10 * offset, -14 + 172 * middle + 4.6 * offset + 11 * math.sin(ribbon * 2.1)),
                      (-14, -56 + 250 * middle + 6.2 * offset)])
    return Embers(paths, 5, (0.5, 4.5))


def reaching_embers():
    """A tongue of embers reaches for the wizard and splits around the light."""
    tx, ty = WIZARD[0] - 14, WIZARD[1] - 43
    paths = []
    for index in range(620):
        spread = rng.normal(0, 1)
        side = -1 if index % 5 else 1
        sx, sy = EYE[0] + rng.uniform(62, 90), EYE[1] + rng.normal(4, 7)
        end = (WIDTH / ZOOM + 14, ty - 58 + 13 * spread) if side < 0 else (tx - 34 + 5 * spread, HEIGHT / ZOOM + 12)
        paths.append([(sx, sy), (sx + 62, sy + 44 + 6 * spread),
                      (tx - 52, ty + side * (16 + 9 * abs(spread)) + 6 * spread), end])
    return Embers(paths, 4, (0.5, 4.0), cooling=(0.12, 0.50))


def sparks():
    paths = []
    for _ in range(90):
        x = rng.uniform(20, 545)
        top = rng.uniform(-10, 90)
        drift = rng.normal(0, 16)
        paths.append([(x, 214), (x + drift, 170), (x - drift, 120), (x + drift, top)])
    return Embers(paths, 2, (0.2, 1.6), cooling=(0.05, 0.45))


def main():
    tower, hills = tower_mask(), hills_mask()
    smoke, reach, loose = smoke_embers(), reaching_embers(), sparks()
    lit = np.hypot(X - EYE[0], (Y - EYE[1]) * 1.1)
    edge = rim(tower, 1, 0) | rim(tower, -1, 0) | rim(tower, 0, 1)
    # Which parts of the stonework catch the fire: strong near the eye, faint below.
    stone = np.clip(0.62 - lit / 190, 0, 0.3) * (0.55 + 0.45 * np.sin(X * 0.9) * np.sin(Y * 0.55))

    flat = [channel for color in PALETTE for channel in bytes.fromhex(color[1:])]
    frames = []
    for f in range(FRAMES):
        image = Image.fromarray(dither(eye(f)))
        d = ImageDraw.Draw(image)
        smoke.draw(d, f)
        loose.draw(d, f)
        # The eye itself stays clear of embers; the tower stands in front of it.
        pixels = np.asarray(image).copy()
        u, v = (X - EYE[0]) / EYE_W, (Y - EYE[1]) / EYE_H
        core = np.abs(v) < np.clip(1 - np.abs(u), 0, 1) ** 0.62 * (1 + 0.25 * np.abs(u))
        pixels[core] = dither(eye(f))[core]
        pixels[hills] = BLACK
        pixels[rim(hills, 0, 1)] = BLOOD
        pixels[tower] = dither(stone)[tower]
        pixels[edge & (lit < 78)] = FIRE
        pixels[edge & (lit >= 78)] = BLOOD
        image = Image.fromarray(pixels)
        d = ImageDraw.Draw(image)
        tower_windows(d, f)
        reach.draw(d, f)
        draw_wizard(d, f)
        image = image.convert("P")
        image.putpalette(flat)
        frames.append(image.resize((WIDTH * SCALE, HEIGHT * SCALE), Image.NEAREST))
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, optimize=False)


if __name__ == "__main__":
    main()
