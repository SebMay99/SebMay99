"""Draw assets/planet.gif, the particle animation at the top of the README.

    pip install pillow numpy
    python tools/banner.py

Three flat colours, drawn at 840x315 and doubled with hard edges. A dithered
planet breaks up into particles that stream away, and one stream carries a
drone. Particles sit in evenly spaced groups on each path and advance exactly
one gap per loop, and the planet's surface repeats every FOLDS-th of a turn, so
the GIF repeats without a jump.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "planet.gif")

# Geometry below is in units of a 560x210 canvas; ZOOM turns units into pixels.
ZOOM = 1.5
WIDTH, HEIGHT, SCALE = 840, 315, 2
FRAMES, FRAME_MS = 48, 60
PALETTE = ["#000000", "#eceef2", "#a371f7"]  # background, ink, accent

PLANET, RADIUS = (262, 98), 68
FOLDS = 7
RING_TILT, RING_FLATTEN = math.radians(-17), 0.24
DRONE = (468, 84)

BAYER = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26],
                  [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22],
                  [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
                  [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]])
rng = np.random.default_rng(7)


def bezier(points, t):
    p0, p1, p2, p3 = (points[:, i, None, :] for i in range(4))
    t = t[..., None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


class Stream:
    """Particles sliding along many Bezier paths."""

    def __init__(self, paths, copies, length, fade_in=0.0):
        count = len(paths)
        self.paths = np.asarray(paths, float)
        self.copies = copies
        self.phase = rng.random((count, 1))
        self.length = rng.uniform(*length, (count, copies))
        self.fade_in = fade_in
        self.tint = rng.random(count)
        self.wobble = rng.random((count, 1))

    def draw(self, d, f, accent=0.0):
        slots = np.arange(self.copies)[None, :]
        t = ((slots + self.phase + f / FRAMES) / self.copies) % 1
        here = bezier(self.paths, t)
        ahead = bezier(self.paths, np.minimum(t + 0.01, 1.0))
        step = ahead - here
        step /= np.maximum(np.hypot(step[..., 0], step[..., 1]), 1e-6)[..., None]
        sway = 1.6 * np.sin(2 * math.pi * (f / FRAMES + self.wobble + 2 * t))
        here[..., 1] += sway * t
        here *= ZOOM
        tail = here + step * self.length[..., None]
        for i, j in np.argwhere(t >= self.fade_in * self.wobble ** 0.6):
            d.line((tuple(here[i, j]), tuple(tail[i, j])), fill=2 if self.tint[i] < accent else 1)


class Planet:
    """A lit, slowly turning sphere whose dark side crumbles away."""

    def __init__(self):
        y, x = np.mgrid[0:HEIGHT, 0:WIDTH]
        u = (x / ZOOM - PLANET[0]) / RADIUS
        v = (y / ZOOM - PLANET[1]) / RADIUS
        self.disc = u ** 2 + v ** 2 < 1
        w = np.sqrt(np.clip(1 - u ** 2 - v ** 2, 0, 1))
        self.lat = np.arcsin(np.clip(v * 0.95 + u * 0.3, -1, 1))
        self.lon = np.arctan2(u * 0.95 - v * 0.3, w + 1e-6)
        self.light = np.clip(0.74 * u - 0.36 * v + 0.57 * w, 0, 1)
        self.threshold = (np.tile(BAYER, (HEIGHT // 8 + 1, WIDTH // 8 + 1))[:HEIGHT, :WIDTH] + 0.5) / 64
        # Each pixel survives only up to its own distance into the dark side.
        self.whole = rng.random(u.shape) < np.clip((u + 0.72) / 0.5, 0, 1)

    def pixels(self, f):
        lon = FOLDS * (self.lon - 2 * math.pi * f / FRAMES / FOLDS)
        lat = self.lat
        # Cloud bands, bent by waves that travel with the surface.
        bend = 0.13 * np.sin(lon + 3 * lat) + 0.07 * np.sin(2 * lon - 7 * lat + 1)
        bands = np.sin(11 * (lat + bend)) + 0.5 * np.sin(23 * (lat + 0.6 * bend) + 2)
        storm = np.exp(-((np.sin((lon - 1) / 2) / 0.42) ** 2 + ((lat - 0.38) / 0.13) ** 2))
        tone = self.light ** 0.9 * (0.80 + 0.24 * bands) * (1 - 0.8 * storm)
        return self.disc & self.whole & (np.clip(tone, 0, 0.97) > self.threshold)


def draw_ring(d, f, front):
    for start, radius, size, accent in RING:
        for j in range(12):
            angle = start + 2 * math.pi * (j + f / FRAMES) / 12
            if (math.sin(angle) > 0) != front:
                continue
            x, y = radius * math.cos(angle), radius * RING_FLATTEN * math.sin(angle)
            px = (PLANET[0] + x * math.cos(RING_TILT) - y * math.sin(RING_TILT)) * ZOOM
            py = (PLANET[1] + x * math.sin(RING_TILT) + y * math.cos(RING_TILT)) * ZOOM
            d.line((px, py, px + size, py - 0.3 * size), fill=2 if accent else 1)


# Two bands of ring particles with a gap between them.
RING = [(rng.uniform(0, 2 * math.pi), radius, rng.uniform(0, 2.5), rng.random() < 0.85)
        for radius in np.concatenate([rng.uniform(84, 97, 95), rng.uniform(102, 111, 60)])]


def dissolve_stream():
    """Ribbons torn off the dark side, with gaps between them."""
    ribbons, count = 9, 2100
    paths = []
    for index in range(count):
        ribbon = index * ribbons // count
        middle = (ribbon + 0.5) / ribbons
        offset = rng.normal(0, 1)
        v = np.clip(2 * middle - 1 + 0.08 * offset, -0.98, 0.98)
        edge = math.sqrt(1 - v * v)
        u = rng.uniform(-edge, -edge + 0.55)
        sx, sy = PLANET[0] + RADIUS * u, PLANET[1] + RADIUS * v
        paths.append([(sx, sy), (sx - 48, sy - 8 + 16 * middle + 2 * offset),
                      (92 + 10 * offset, -4 + 190 * middle + 4.6 * offset + 12 * math.sin(ribbon * 2.1)),
                      (-14, -48 + 290 * middle + 6.2 * offset)])
    return Stream(paths, 5, (0.5, 4.5))


def arm_stream():
    """A stream leaves the underside and narrows into a palm under the drone."""
    dx, dy = DRONE
    paths = []
    for _ in range(760):
        spread = rng.normal(0, 1)
        angle = rng.uniform(0.25, 0.8) * math.pi
        depth = rng.uniform(0.86, 1.0)
        sx, sy = PLANET[0] + RADIUS * depth * math.cos(angle), PLANET[1] + RADIUS * depth * math.sin(angle)
        paths.append([(sx, sy), (sx + 50, sy + 34 + 6 * spread),
                      (dx - 66, dy + 72 + 9 * spread), (dx + rng.normal(2, 15), dy + 33 + 2.2 * spread)])
    return Stream(paths, 4, (0.5, 4.0))


def rain_stream():
    dx, dy = DRONE
    paths = []
    for _ in range(26):
        x = dx + rng.normal(2, 13)
        top = dy + 37
        paths.append([(x, top), (x, top + 30), (x, top + 65), (x, 222)])
    return Stream(paths, 2, (4, 13))


def draw_drone(d, f):
    turn = 2 * math.pi * f / FRAMES
    x, y = round(DRONE[0] * ZOOM), round(DRONE[1] * ZOOM + 3.5 * math.sin(turn))
    # Body with a visor line and a camera underneath.
    d.polygon([(x - 13, y - 5), (x + 13, y - 5), (x + 20, y + 2), (x + 12, y + 8), (x - 12, y + 8), (x - 20, y + 2)], fill=1)
    d.line((x - 13, y + 3, x + 13, y + 3), fill=0)
    d.ellipse((x - 5, y + 5, x + 5, y + 15), fill=1)
    d.ellipse((x - 2, y + 8, x + 2, y + 12), fill=0)
    d.point((x + 1, y + 9), fill=2)
    for side in (-1, 1):
        hub = x + side * 41
        d.line((x + side * 14, y - 1, hub, y - 9), fill=1, width=3)
        d.rectangle((hub - 2, y - 15, hub + 2, y - 6), fill=1)
        reach = (23, 15, 5, 15)[f % 4]
        d.line((hub - reach, y - 17, hub + reach, y - 17), fill=1)
        for k in range(-24, 25, 3):  # blur disc
            if (k // 3 + f) % 3 == 0:
                d.point((hub + k, y - 19 + 4 * (abs(k) < 15)), fill=1)
        d.line((x + side * 12, y + 8, x + side * 18, y + 20), fill=1)
        d.line((x + side * 13, y + 20, x + side * 24, y + 20), fill=1)
    # A ring of sparks. It has 24 dots and turns by one gap per loop.
    for k in range(24):
        angle = 2 * math.pi * (k + f / FRAMES) / 24
        px, py = x + 76 * math.cos(angle), y - 2 + 18 * math.sin(angle)
        d.line((px, py, px + 1, py), fill=2)


def main():
    planet = Planet()
    dissolve, arm, rain = dissolve_stream(), arm_stream(), rain_stream()
    stars = [(rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT), rng.integers(0, FRAMES)) for _ in range(60)]
    solid = planet.disc & planet.whole

    flat = [channel for color in PALETTE for channel in bytes.fromhex(color[1:])]
    frames = []
    for f in range(FRAMES):
        back = Image.new("L", (WIDTH, HEIGHT))
        d = ImageDraw.Draw(back)
        for sx, sy, start in stars:
            if (f - start) % FRAMES < FRAMES * 0.6 and sx > 1.5 * PLANET[0]:
                d.point((sx, sy), fill=1)
        draw_ring(d, f, front=False)
        dissolve.draw(d, f, accent=0.10)
        pixels = np.where(solid, 0, np.asarray(back))
        pixels = np.where(planet.pixels(f), 1, pixels)

        image = Image.fromarray(pixels.astype(np.uint8))
        d = ImageDraw.Draw(image)
        arm.draw(d, f, accent=0.10)
        rain.draw(d, f, accent=0.3)
        draw_ring(d, f, front=True)
        draw_drone(d, f)
        image = image.convert("P")
        image.putpalette(flat)
        frames.append(image.resize((WIDTH * SCALE, HEIGHT * SCALE), Image.NEAREST))
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, optimize=False)


if __name__ == "__main__":
    main()
