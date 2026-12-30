"""Draw assets/particles.gif, the particle portrait at the top of the README.

    pip install pillow numpy
    python tools/banner.py

One-bit art, drawn at 840x315 and doubled with hard edges. The portrait is
dithered from tools/portrait.png; hair and shoulders break up into particles
that stream away, and one stream carries a drone. Particles sit in evenly
spaced groups on each path and advance exactly one gap per loop, so the GIF
repeats without a jump.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTRAIT = os.path.join(ROOT, "tools", "portrait.png")  # background is transparent
OUT = os.path.join(ROOT, "assets", "particles.gif")

# Geometry below is in units of a 560x210 canvas; ZOOM turns units into pixels.
ZOOM = 1.5
WIDTH, HEIGHT, SCALE = 840, 315, 2
FRAMES, FRAME_MS = 36, 60
INK = (236, 238, 242)

PHOTO_SCALE = 0.60
PHOTO_X, PHOTO_Y = 128, -22  # where the photo's corner lands on the canvas
DRONE = (468, 84)

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
rng = np.random.default_rng(99)


def load_portrait():
    """Return brightness and coverage of the portrait, both canvas-sized."""
    image = Image.open(PORTRAIT).convert("RGBA")
    solid = image.getchannel("A").point(lambda a: 255 * (a > 128))
    grey = ImageOps.autocontrast(image.convert("L"), cutoff=(1, 2), mask=solid)
    # Lift local contrast, so eyes and glasses survive the dithering.
    grey = grey.filter(ImageFilter.UnsharpMask(radius=14, percent=70, threshold=0))
    grey = grey.filter(ImageFilter.UnsharpMask(radius=2, percent=130, threshold=0))
    size = tuple(round(n * PHOTO_SCALE * ZOOM) for n in image.size)
    corner = (round(PHOTO_X * ZOOM), round(PHOTO_Y * ZOOM))
    light, cover = Image.new("L", (WIDTH, HEIGHT)), Image.new("L", (WIDTH, HEIGHT))
    light.paste(grey.resize(size, Image.LANCZOS), corner)
    cover.paste(image.getchannel("A").resize(size, Image.LANCZOS), corner)
    return np.asarray(light) / 255.0, np.asarray(cover) / 255.0


def still_portrait(light, cover):
    """Dither the portrait, dissolving it towards the shirt and the left hair."""
    threshold = (np.tile(BAYER, (HEIGHT // 4 + 1, WIDTH // 4 + 1))[:HEIGHT, :WIDTH] + 0.5) / 16
    tone = np.clip((light - 0.12) * 1.02, 0, 0.97) ** 1.15
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH]
    keep = np.clip((196 - y / ZOOM) / 42.0, 0, 1)
    return (tone > threshold) & (cover > 0.5) & (rng.random(light.shape) < keep)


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
        self.wobble = rng.random((count, 1))

    def draw(self, d, f):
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
            d.line((tuple(here[i, j]), tuple(tail[i, j])), fill=1)


def hair_points(light, cover, count, x_max):
    y, x = np.nonzero((light < 0.22) & (cover > 0.6))
    ok = (y < 168 * ZOOM) & (x < x_max * ZOOM)
    pick = rng.integers(0, ok.sum(), count)
    return np.stack([x[ok][pick], y[ok][pick]], 1) / ZOOM


def hair_stream(light, cover):
    """Ribbons of hair blown to the left edge, with dark gaps between them."""
    ribbons = 9
    starts = hair_points(light, cover, 2100, 330)
    # Higher roots feed higher ribbons, so the ribbons do not cross.
    order = np.argsort(starts[:, 1] - 0.25 * starts[:, 0] + rng.normal(0, 9, len(starts)))
    paths = []
    for rank, index in enumerate(order):
        sx, sy = starts[index]
        ribbon = rank * ribbons // len(starts)
        middle = (ribbon + 0.5) / ribbons
        offset = rng.normal(0, 1)
        end = (-14, -48 + 262 * middle + 6.2 * offset)
        near = (sx - 45, sy - 14 + 14 * middle + 2 * offset)
        far = (92 + 10 * offset, -8 + 188 * middle + 4.6 * offset + 12 * math.sin(ribbon * 2.1))
        paths.append([(sx, sy), near, far, end])
    return Stream(paths, 5, (0.5, 4.5), fade_in=0.42)


def shoulder_stream():
    """The left shoulder dissolves into a low, wide drift."""
    paths = []
    for _ in range(560):
        spread = rng.normal(0, 1)
        sx, sy = rng.uniform(165, 270), rng.uniform(166, 206)
        paths.append([(sx, sy), (sx - 40, sy + 4), (80, 188 + 9 * spread), (-14, 196 + 12 * spread)])
    return Stream(paths, 4, (0.5, 4.2))


def arm_stream():
    """The right shoulder reaches out and narrows into a palm under the drone."""
    dx, dy = DRONE
    paths = []
    for _ in range(760):
        spread = rng.normal(0, 1)
        sx, sy = rng.uniform(275, 372), rng.uniform(164, 208)
        paths.append([(sx, sy), (sx + 45, sy + 8 + 3 * spread),
                      (dx - 62, dy + 62 + 9 * spread), (dx + rng.normal(2, 15), dy + 33 + 2.2 * spread)])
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
    d.point((x + 1, y + 9), fill=1)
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
        d.line((px, py, px + 1, py), fill=1)


def main():
    light, cover = load_portrait()
    still = still_portrait(light, cover)
    # Streams pass behind the face: this is where they must not be drawn.
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH]
    face = Image.fromarray(((light > 0.30) & (cover > 0.6) & (y < 172 * ZOOM)).astype(np.uint8) * 255)
    face = np.asarray(face.resize((WIDTH // 4, HEIGHT // 4), Image.BOX).resize((WIDTH, HEIGHT), Image.BILINEAR)) > 110

    streams = [hair_stream(light, cover), shoulder_stream(), arm_stream(), rain_stream()]
    dust = [(rng.uniform(450, WIDTH), rng.uniform(0, HEIGHT), rng.integers(0, FRAMES)) for _ in range(26)]

    frames = []
    for f in range(FRAMES):
        layer = Image.new("1", (WIDTH, HEIGHT))
        d = ImageDraw.Draw(layer)
        for stream in streams:
            stream.draw(d, f)
        for dx, dy, start in dust:
            if (f - start) % FRAMES < 9:
                d.point((dx + ((f - start) % FRAMES) * 0.4, dy), fill=1)
        pixels = (np.asarray(layer) & ~face) | still
        front = Image.fromarray(pixels.astype(np.uint8))
        draw_drone(ImageDraw.Draw(front), f)
        front = front.convert("P")
        front.putpalette([0, 0, 0, *INK])
        frames.append(front.resize((WIDTH * SCALE, HEIGHT * SCALE), Image.NEAREST))
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, optimize=False)


if __name__ == "__main__":
    main()
