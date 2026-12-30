"""Draw assets/tower.gif, the dark-fantasy animation at the top of the README.

    pip install pillow numpy
    python tools/banner.py

Six flat colours, drawn at 840x384 and doubled with hard edges. A burning eye
over a needle-like tower turns its gaze on a lone wizard, under a slow storm.

Every layer loops: flames scroll whole tiles, embers advance exactly one gap,
and the storm fades between two copies of itself one loop apart.
"""

import math
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "tower.gif")

# Geometry below is in units of a 560x256 canvas; ZOOM turns units into pixels.
ZOOM = 1.5
WIDTH, HEIGHT, SCALE = 840, 384, 2
FRAMES, FRAME_MS = 40, 70
CORNER = 10  # rounded corners, in pixels, to match the cards below the banner

PALETTE = ["#050305", "#2b0a10", "#7d1609", "#e0480f", "#ff9f2e", "#fff1bd"]
NIGHT, MAROON, BLOOD, FIRE, AMBER, LIGHT = range(6)
CLEAR = 6

EYE, EYE_W, EYE_H = (280, 56), 50, 23
WIZARD = (489, 176)  # where the feet stand
STAFF = (WIZARD[0] - 19, WIZARD[1] - 58)

BAYER = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26],
                  [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22],
                  [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
                  [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]])
rng = np.random.default_rng(11)

Y, X = np.mgrid[0:HEIGHT, 0:WIDTH]
Y, X = Y / ZOOM, X / ZOOM
THRESHOLD = (np.tile(BAYER, (HEIGHT // 8 + 1, WIDTH // 8 + 1))[:HEIGHT, :WIDTH] + 0.5) / 64


def dither(heat):
    """Map 0..1 heat onto the palette, mixing neighbouring colours with dots."""
    return np.floor(np.clip(heat, 0, 0.9999) * (len(PALETTE) - 1) + THRESHOLD).astype(np.uint8)


def px(points):
    return [(x * ZOOM, y * ZOOM) for x, y in points]


def pulse(f, cycles=1, phase=0.0):
    return math.sin(2 * math.pi * (cycles * f / FRAMES + phase))


# --- Noise -----------------------------------------------------------------

def tile_noise(cells_y, cells_x, octaves=5, size=512):
    """Cloud-like noise in 0..1 that tiles in both directions."""
    total = np.zeros((size, size))
    for octave in range(octaves):
        cy, cx = cells_y * 2 ** octave, cells_x * 2 ** octave
        grid = rng.random((cy, cx))
        y, x = np.arange(size) * cy / size, np.arange(size) * cx / size
        y0, x0 = y.astype(int), x.astype(int)
        fy, fx = y - y0, x - x0
        fy, fx = (fy * fy * (3 - 2 * fy))[:, None], (fx * fx * (3 - 2 * fx))[None, :]
        y1, x1 = (y0 + 1) % cy, (x0 + 1) % cx
        top = grid[np.ix_(y0, x0)] * (1 - fx) + grid[np.ix_(y0, x1)] * fx
        low = grid[np.ix_(y1, x0)] * (1 - fx) + grid[np.ix_(y1, x1)] * fx
        total += (top * (1 - fy) + low * fy) * 0.55 ** octave
    return (total - total.min()) / (total.max() - total.min())


def sample(noise, v, u):
    """Read tiling noise at (v, u), where one tile is one unit."""
    size = noise.shape[0]
    return noise[(v * size).astype(int) % size, (u * size).astype(int) % size]


CLOUDS, FLAMES, WARP, FIBRES, ROCK = (
    tile_noise(4, 5), tile_noise(4, 4), tile_noise(3, 3, 3), tile_noise(3, 48, 3), tile_noise(6, 6))


# --- Sky -------------------------------------------------------------------

BOLT_FRAMES = {22: 1.0, 23: 0.45, 25: 0.8, 26: 0.3}


def make_bolt(x, y, until):
    """A jagged stroke with side branches, as a list of segments."""
    segments = []
    while y < until:
        nx, ny = x + rng.normal(-1.5, 6), y + rng.uniform(4, 9)
        segments.append(((x, y), (nx, ny), 2))
        if rng.random() < 0.35:
            bx, by = nx, ny
            for _ in range(rng.integers(2, 5)):
                cx, cy = bx + rng.uniform(2, 9), by + rng.uniform(2, 7)
                segments.append(((bx, by), (cx, cy), 1))
                bx, by = cx, cy
        x, y = nx, ny
    return segments


BOLT = make_bolt(428, -4, 112)


def storm(f):
    """Clouds turning slowly around the eye, lit from the middle."""
    dx, dy = (X - EYE[0]) / 1.5, (Y - EYE[1])
    r = np.hypot(dx, dy) + 1e-3
    turn = np.arctan2(dy, dx) / (2 * math.pi)
    depth = np.log(r + 14) * 0.42

    def layer(t):
        u = turn + 0.62 * depth - 0.055 * t
        return sample(CLOUDS, depth * 1.7 + 0.03 * np.sin(2 * math.pi * turn), u)

    t = f / FRAMES
    a, b = layer(t), layer(t - 1)
    clouds = a * (1 - t) + b * t
    # Undo the contrast lost while the two copies overlap.
    clouds = 0.5 + (clouds - 0.5) / math.sqrt((1 - t) ** 2 + t ** 2)
    billow = np.clip((clouds - 0.36) * 2.1, 0, 1)
    near = np.exp(-(r / 92) ** 1.5)
    sky = billow * (0.13 + 0.42 * near) + 0.15 * near ** 1.5
    horizon = np.exp(-((Y - 196) / 30) ** 2) * 0.17
    sky = sky + horizon * (0.5 + 0.5 * billow)
    flash = BOLT_FRAMES.get(f, 0)
    if flash:
        sky = sky + flash * 0.42 * billow * np.exp(-(((X - 428) / 62) ** 2 + ((Y - 40) / 48) ** 2))
    return sky


# --- Eye -------------------------------------------------------------------

def lid_height(u):
    return np.clip(1 - np.abs(u) ** 1.9, 0, 1) ** 0.95


def eye(f, sky):
    t = f / FRAMES
    u, v = (X - EYE[0]) / EYE_W, (Y - EYE[1]) / EYE_H
    lid = lid_height(u)
    inside = (np.abs(v) < lid) & (np.abs(u) < 1)
    ax, ay = X - EYE[0], Y - EYE[1]
    r = np.hypot(ax, ay) / EYE_H
    turn = np.arctan2(ay, ax) / (2 * math.pi)

    # Eyeball: molten surface with fibres that crawl outwards from the pupil.
    fibre = sample(FIBRES, r * 0.28 - t, turn)
    molten = sample(FLAMES, Y / 70 + t, X / 95 + 0.12 * fibre)
    ball = 0.60 - 0.16 * r + 0.34 * (molten - 0.5)
    iris = 0.62 + 0.62 * (fibre - 0.42) + 0.40 * np.exp(-((r - 0.42) / 0.26) ** 2)
    iris -= 0.42 * np.exp(-((r - 0.97) / 0.09) ** 2)  # dark ring around the iris
    heat = np.where(r < 1.0, iris, ball)
    # Shadow under the lids and a hot, wet edge.
    room = (lid - np.abs(v)) * EYE_H
    heat *= np.clip(0.35 + room / 7, 0, 1)
    heat = np.where(room < 1.5, 0.93, heat)
    # Slit pupil with a burning outline. It narrows as the gaze intensifies.
    width = 4.3 + 1.0 * pulse(f)
    slit = (np.abs(ax) / width) + (np.abs(ay) / (EYE_H * 0.90)) ** 1.7
    slit += 0.20 * (sample(FLAMES, Y / 40 + t, X / 60) - 0.5)
    heat = np.where(slit < 1.38, 1.0, heat)
    heat = np.where(slit < 1.0, 0.10 * np.clip(slit, 0, 1) ** 4, heat)

    # Flames around the lids: distance from the lid, eaten away by rising noise.
    above = np.where(v < 0, 1.0, 0.42)
    warp = sample(WARP, Y / 90 + t, X / 120) - 0.5
    lick = sample(FLAMES, Y / 88 + t * 1 + 0.10 * warp, X / 74 + 0.30 * warp)
    fine = sample(FLAMES, Y / 46 + t * 2, X / 40 + 0.35 * warp)
    side = np.maximum(np.abs(u) - 0.90, 0) * EYE_W
    gap = np.hypot(side * 1.25, np.maximum(np.abs(v) - lid, 0) * EYE_H / above)
    reach = 7 + 40 * np.clip(lick - 0.22, 0, 1) ** 1.25 + 7 * fine
    fire = np.clip(1.10 - gap / reach, 0, 1)
    fire = fire ** 1.15 * (0.62 + 0.55 * fine)
    return np.where(inside, np.clip(heat, 0, 1), np.maximum(sky, fire)), inside


def gaze(f):
    """A cone of light from the pupil to the wizard, broken by the staff."""
    tx, ty = STAFF
    dx, dy = tx - EYE[0], ty - EYE[1]
    length = math.hypot(dx, dy)
    along = ((X - EYE[0]) * dx + (Y - EYE[1]) * dy) / length
    across = np.abs((Y - EYE[1]) * dx - (X - EYE[0]) * dy) / length
    spread = 7 + 0.135 * along
    beam = np.clip(1 - across / spread, 0, 1) ** 0.7
    beam *= (along > 0) & (np.hypot(X - tx, Y - ty) > 30) & (along < length)
    dust = sample(WARP, across / 60, along / 260 - f / FRAMES)
    return beam * (0.13 + 0.20 * dust) * (0.90 + 0.10 * pulse(f, 2))


# --- Land ------------------------------------------------------------------

def polygon_mask(points):
    mask = Image.new("L", (WIDTH, HEIGHT))
    ImageDraw.Draw(mask).polygon(px(points), fill=255)
    return np.asarray(mask) > 0


def ridge(points, rough, steps=5):
    """Roughen a coarse skyline by moving midpoints."""
    for _ in range(steps):
        out = [points[0]]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            out += [((x0 + x1) / 2, (y0 + y1) / 2 + rng.normal(0, rough)), (x1, y1)]
        points, rough = out, rough * 0.52
    return points


def land(points):
    return polygon_mask(points + [(points[-1][0], 260), (points[0][0], 260)])


def slope_light(mask, light_x):
    """Shade rock from its own relief, brighter on slopes that face the eye."""
    rock = sample(ROCK, Y / 120 + X / 400, X / 120)
    relief = np.roll(rock, 3, 1) - np.roll(rock, -3, 1)
    facing = np.where(X < light_x, relief, -relief)
    return np.where(mask, np.clip(facing * 7, 0, 1), 0)


VOLCANO = [(-10, 214), (20, 190), (44, 164), (62, 138), (72, 128), (88, 129), (98, 141), (118, 168), (146, 192), (178, 212)]
LAVA = [
    [(79, 129), (77, 140), (83, 152), (78, 165), (69, 178), (72, 192), (62, 208)],
    [(83, 130), (90, 144), (96, 157), (108, 172), (112, 186), (126, 202)],
    [(83, 152), (90, 166), (88, 180), (95, 196)],
]


def draw_lava(d, f):
    for index, path in enumerate(LAVA):
        d.line(px(path), fill=FIRE, width=3 if index < 2 else 2)
        # Bright clots slide down the stream, one gap per loop.
        fine = []
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            fine += [(x0 + (x1 - x0) * k / 6, y0 + (y1 - y0) * k / 6) for k in range(6)]
        for i, point in enumerate(fine):
            if (i - 6 * f / FRAMES) % 6 < 2.4:
                x, y = px([point])[0]
                d.line((x, y, x, y + 2), fill=LIGHT if index < 2 and i < 14 else AMBER)
    d.line(px([(72, 129), (88, 130)]), fill=LIGHT, width=2)


# --- Fortress --------------------------------------------------------------

def half_width(y):
    """Profile of the tower: a needle that flares into its roots."""
    t = max(0.0, (y - 98) / 164)
    return 10.5 + 11 * t + 38 * t ** 3.2


def curve(p0, p1, p2, p3, steps=22):
    points = bezier(np.array([[p0, p1, p2, p3]], float), np.linspace(0, 1, steps)[None, :])[0]
    return [tuple(point) for point in points]


class Stone:
    """Collects mirrored tower pieces, back to front, onto one canvas."""

    def __init__(self):
        self.image = Image.new("L", (WIDTH, HEIGHT), 255)
        self.d = ImageDraw.Draw(self.image)

    def piece(self, points, edge=BLOOD, fill=NIGHT):
        if points[0][0] == 0:  # touches the axis: draw both halves as one shape
            shapes = [points + [(-x, y) for x, y in reversed(points)]]
        else:
            shapes = [points, [(-x, y) for x, y in points]]
        for shape in shapes:
            self.d.polygon(px([(EYE[0] + x, y) for x, y in shape]), fill=fill, outline=edge)

    def line(self, points, color, width=1):
        for side in (1, -1):
            self.d.line(px([(EYE[0] + side * x, y) for x, y in points]), fill=color, width=width)

    def fin(self, tip, shoulder, spread, thick, edge, shade):
        """A buttress: a blade that leaves the wall in a needle at the top and
        follows the flare of the tower down to the ground."""
        levels = np.linspace(shoulder, 262, 12)
        outer = [(half_width(y) * spread + thick * 0.5, y) for y in levels]
        inner = [(half_width(y) * spread - thick * (0.5 + 0.9 * (y - shoulder) / 160), y) for y in levels]
        x = outer[0][0]
        needle = [(x - thick * 0.95, shoulder - (shoulder - tip) * 0.30), (x - thick * 0.10, tip),
                  (x - thick * 0.05, shoulder - (shoulder - tip) * 0.42), (x + thick * 0.55, shoulder - (shoulder - tip) * 0.12)]
        self.piece(needle + outer + inner[::-1], edge)
        # Lit face, fold and notches down the blade.
        self.line([(px_ - thick * 0.38, y) for px_, y in outer], shade)
        self.line([(x - thick * 0.12, tip + 5), (x - thick * 0.38, shoulder)], shade)
        for i, (nx, y) in enumerate(outer[1:-1]):
            if i % 2 == 0:  # thorns that point up and out
                self.piece([(nx - 0.6, y - 1), (nx + 2.6, y - 7), (nx + 0.8, y + 4)], edge)


def fortress():
    s = Stone()
    # Broken outer ring: low, leaning shards around the roots.
    for x, top, lean, wide in [(150, 232, 5, 5), (138, 218, 4, 5), (127, 226, 4, 5), (114, 206, 4, 6), (101, 219, 3, 6), (91, 194, 3, 6), (80, 208, 2, 6)]:
        s.piece([(x + lean, top), (x + wide * 0.8, top + 20), (x + wide * 1.5, 262), (x - wide * 1.5, 262), (x - wide * 0.5, top + 22)], BLOOD)
        s.line([(x + lean, top + 4), (x + wide * 0.1, top + 24), (x - 1, 262)], MAROON)
    # Buttresses, outermost first, so each taller one stands in front.
    for tip, shoulder, spread, thick, edge, shade in [
        (190, 220, 1.42, 7.0, BLOOD, MAROON),
        (172, 206, 1.26, 6.5, BLOOD, MAROON),
        (150, 188, 1.12, 6.0, FIRE, BLOOD),
        (134, 168, 1.00, 5.4, BLOOD, MAROON),
        (116, 150, 0.90, 5.0, FIRE, BLOOD),
        (126, 158, 0.70, 4.4, BLOOD, MAROON),
        (104, 134, 0.72, 4.2, FIRE, BLOOD),
    ]:
        s.fin(tip, shoulder, spread, thick, edge, shade)
    # Core: a faceted blade with a sharp ridge down the middle.
    levels = np.linspace(100, 262, 14)
    s.piece([(0, 100)] + [(half_width(y) * 0.52, y) for y in levels] + [(0, 262)], FIRE)
    for share, color in [(0.36, MAROON), (0.20, BLOOD)]:
        s.line([(half_width(y) * share, y) for y in levels], color)
    # Ledges: thorned collars that break the climb at uneven heights.
    for y, grow, edge in [(222, 1.02, BLOOD), (187, 0.98, FIRE), (158, 0.98, BLOOD)]:
        w = half_width(y) * grow
        s.piece([(0, y + 5), (w * 0.5, y + 2), (w * 0.72, y - 4), (w * 0.82, y), (w * 1.02, y - 2), (w * 1.40, y - 11),
                 (w * 1.16, y + 3), (w * 0.8, y + 6), (w * 0.42, y + 8), (0, y + 13)], edge)
        s.line([(w * 0.1, y + 8), (w * 0.55, y + 4.5), (w * 1.12, y - 1)], BLOOD if edge == FIRE else MAROON)
    # Crown: the buttresses run on past the roof as separate blades. The two
    # longest close around the eye; the rest stop just below it.
    def blade(base, thick, bend, belly, tip, edge, shade):
        outer = curve((base + thick, 132), bend, belly, tip)
        inner = curve(tip, (belly[0] - thick * 1.5, belly[1] + 2), (bend[0] - thick * 1.7, bend[1] + 3), (base - thick, 134))
        s.piece(outer + inner[1:], edge)
        s.line([((ox + ix) / 2 + thick * 0.12, (oy + iy) / 2) for (ox, oy), (ix, iy) in zip(outer[2:-2], inner[::-1][2:-2])], shade)
        return outer, inner

    outer, inner = blade(11, 7.5, (27, 100), (92, 78), (42, 2), FIRE, BLOOD)
    for i, size in [(6, 9), (9, 12), (12, 12), (15, 9)]:  # thorns outside
        (x0, y0), (x1, y1) = outer[i - 1], outer[i + 1]
        s.piece([(x0, y0), (outer[i][0] + size * 0.55, outer[i][1] - size * 1.35), (x1, y1)], FIRE)
    for i in range(5, 20, 2):  # plates across the horn
        (ox, oy), (ix, iy) = outer[i], inner[21 - i]
        s.line([(ix + (ox - ix) * 0.5, iy + (oy - iy) * 0.5), (ox, oy)], BLOOD)
    blade(10, 3.6, (17, 104), (38, 98), (41, 77), FIRE, BLOOD)
    blade(7, 3.2, (12, 106), (24, 98), (25, 82), BLOOD, MAROON)
    blade(4, 2.8, (7, 108), (12, 98), (11, 84), FIRE, BLOOD)
    s.piece([(0, 90), (2.6, 106), (5, 134), (0, 134)], FIRE)
    # A last collar ties the blades to the shaft.
    s.piece([(0, 124), (9, 119), (14, 121), (25, 109), (19, 126), (9, 131), (0, 138)], FIRE)
    s.line([(1, 131), (10, 125), (19, 119)], BLOOD)
    return np.asarray(s.image)


def make_windows():
    """Many tiny slits, scattered up the tower like embers in coal."""
    picks = np.random.default_rng(4)
    windows = []
    for y in np.arange(123, 246, 5.5):
        w = half_width(y)
        for share in (0.28, 0.62, 0.86, 1.06):
            if picks.random() < 0.42 and share * w > 3.5:
                windows.append((picks.choice([-1, 1]) * w * share, y + picks.uniform(-1.5, 1.5), 2.0 + 1.4 * (y > 170)))
    return windows


WINDOWS = make_windows()


def draw_fortress_lights(d, f):
    for i, (x, y, tall) in enumerate(WINDOWS):
        level = pulse(f, 1 + i % 3, i * 0.37)
        color = LIGHT if level > 0.6 else AMBER if level > -0.4 else FIRE
        cx, cy = px([(EYE[0] + x, y)])[0]
        cx = round(cx)
        d.line((cx, cy, cx, cy + tall * ZOOM), fill=color)
    # The gate: a tall, narrow wound of fire between the central blades.
    x = EYE[0]
    glow = 2 * pulse(f, 2)
    d.polygon(px([(x - 8, 262), (x - 6, 236), (x, 206), (x + 6, 236), (x + 8, 262)]), fill=FIRE, outline=AMBER)
    d.polygon(px([(x - 5, 262), (x - 3, 240 - glow), (x, 220 - glow), (x + 3, 240 - glow), (x + 5, 262)]), fill=LIGHT)
    for y in (230, 238, 246, 254):
        d.line(px([(x - 8, y + 2), (x, y - 2), (x + 8, y + 2)]), fill=NIGHT)
    d.line(px([(x, 208), (x, 262)]), fill=NIGHT)


def draw_army(d, f):
    """Spears and torches marching along the bottom edge, two gaps per loop."""
    for row, (y, gap, color) in enumerate([(247, 9, BLOOD), (253, 12, FIRE)]):
        shift = 2 * gap * f / FRAMES * (1 if row else -1)
        for k in range(-3, 560 // gap + 4):
            x = k * gap + shift
            if 206 < x < 354 or x > 415:
                continue
            step = 0.8 * math.sin(2 * math.pi * (f / FRAMES * 2 + (k % 2) / 2))
            h = y + step
            d.ellipse([c * ZOOM for c in (x - 2, h - 3, x + 2, h + 1)], fill=NIGHT, outline=color)
            d.polygon(px([(x - 3.4, h + 1), (x + 3.4, h + 1), (x + 4, 262), (x - 4, 262)]), fill=NIGHT, outline=color)
            d.line(px([(x + 4, h - 13), (x + 4, 262)]), fill=color)
            d.polygon(px([(x + 2.8, h - 12), (x + 4, h - 17), (x + 5.2, h - 12)]), fill=color)


def draw_torches(d, f):
    for i, x in enumerate([14, 47, 88, 121, 163, 190, 366, 385, 404]):
        sway = pulse(f, 2 + i % 2, i * 0.21)
        y = 236 + (i * 5) % 7
        d.line(px([(x, y), (x, 262)]), fill=BLOOD)
        d.polygon(px([(x - 2, y), (x - 1.6, y - 4), (x + sway, y - 9 - sway), (x + 1.8, y - 4), (x + 2, y)]), fill=AMBER)
        d.polygon(px([(x - 1, y), (x + sway * 0.5, y - 5), (x + 1, y)]), fill=LIGHT)


# --- Beasts, wizard, embers --------------------------------------------------

def draw_beast(d, f, x, y, size, flip, phase):
    """A winged beast in flight, seen from the side. Wings beat twice per loop."""
    beat = pulse(f, 2, phase)
    x, y = x + 5 * pulse(f, 1, phase), y + 3 * pulse(f, 1, phase + 0.25) - 2 * beat

    def at(points):
        return px([(x + flip * a * size, y + b * size) for a, b in points])

    def wing(root, lean, reach, fill, edge):
        # Shoulder, wrist, three finger tips with scallops between them, hip.
        lift = -(8 + 17 * beat) * reach
        wrist = (root + lean * 0.35 + 3, lift * 0.75 - 4)
        tips = [(root + lean, lift * 1.15), (root + lean * 0.95 - 5, lift * 0.45 + 5), (root + lean * 0.5 - 7, lift * 0.12 + 8)]
        dips = [(root + lean * 0.72, lift * 0.72 + 1), (root + lean * 0.55 - 3, lift * 0.30 + 4)]
        d.polygon(at([(root + 3, -1), wrist, tips[0], dips[0], tips[1], dips[1], tips[2], (root - 6, 3)]), fill=fill, outline=edge)
        for tip in tips[1:]:
            d.line(at([wrist, tip]), fill=edge)
        d.line(at([(root + 3, -1), wrist, tips[0]]), fill=edge, width=2)

    wing(4, -14, 0.85, MAROON, BLOOD)
    d.line(at([(-6, 1), (-15, 4), (-23, 2), (-31, 6)]), fill=FIRE, width=2)
    d.polygon(at([(-30, 3), (-36, 8), (-29, 8)]), fill=FIRE)
    # Body, long neck and horned head.
    d.polygon(at([(-8, 0), (0, -3), (8, -3), (14, -8), (19, -11), (21, -14), (22, -11), (31, -8), (24, -7), (19, -6), (14, -1), (8, 4), (-1, 5)]), fill=NIGHT, outline=FIRE)
    d.point(at([(23, -9)]), fill=LIGHT)
    d.line(at([(3, 5), (0, 9), (3, 11)]), fill=FIRE)
    # Hooded rider.
    d.polygon(at([(0, -3), (1, -10), (4, -14), (7, -10), (7, -3)]), fill=NIGHT, outline=AMBER)
    wing(2, -30, 1.0, BLOOD, FIRE)


CLIFF = [(398, 262), (407, 246), (404, 236), (414, 222), (411, 212), (424, 200), (428, 188), (441, 181), (456, 179),
         (474, 177), (500, 176), (514, 177), (523, 168), (530, 170), (537, 152), (543, 155), (551, 136), (557, 139), (566, 122), (566, 262)]


def draw_tree(d):
    """A dead tree clawing out of the rock behind the wizard."""
    for path, width in [([(530, 172), (528, 158), (532, 146), (528, 132), (533, 118)], 3), ([(531, 147), (541, 136), (543, 124), (550, 117)], 2),
                        ([(528, 134), (519, 125), (517, 115), (510, 110)], 2), ([(519, 125), (511, 125), (506, 121)], 1),
                        ([(542, 130), (552, 129), (557, 123)], 1), ([(531, 124), (525, 113), (526, 105)], 1), ([(533, 118), (538, 109), (537, 101)], 1)]:
        d.line(px([(x - 0.7, y) for x, y in path]), fill=FIRE, width=width)
        d.line(px(path), fill=NIGHT if width > 2 else BLOOD, width=max(1, width - 1))


def draw_shield(d, f):
    """Rings of light around the staff, open on the wizard's side."""
    sx, sy = STAFF
    for ring, (radius, color) in enumerate([(12, LIGHT), (19, AMBER), (29, LIGHT), (32, AMBER)]):
        radius += 0.8 * pulse(f, 2, ring * 0.2)
        dots = [22, 30, 78, 54][ring]
        for k in range(dots):
            a = 2 * math.pi * (k + f / FRAMES * (1 if ring % 2 else -1)) / dots
            if ring > 1 and math.cos(a - math.radians(192)) < 0.30:
                continue
            x, y = px([(sx + radius * math.cos(a), sy + radius * math.sin(a))])[0]
            d.rectangle((x, y, x + (ring == 2), y + (ring == 2)), fill=color)


def draw_wizard(d, f):
    x, y = WIZARD
    sx, sy = STAFF
    s = 1.6 * pulse(f)
    q = 1.2 * pulse(f, 2, 0.3)
    # Cloak streaming away from the eye, in three folds.
    back = [(x - 2, y - 41), (x + 7, y - 38), (x + 13, y - 27), (x + 22 + s, y - 17 + q), (x + 36 + 2 * s, y - 13 + 2 * q),
            (x + 29 + 2 * s, y - 7 + q), (x + 35 + 2 * s, y - 1 + q), (x + 22 + s, y - 1), (x + 12, y + 1), (x, y + 1)]
    d.polygon(px(back), fill=BLOOD, outline=FIRE)
    d.line(px([(x + 6, y - 34), (x + 14 + s / 2, y - 16), (x + 27 + 2 * s, y - 9 + q)]), fill=NIGHT, width=2)
    d.line(px([(x + 5, y - 30), (x + 11, y - 12), (x + 20 + s, y - 3)]), fill=NIGHT, width=2)
    d.line(px([(x + 9, y - 33), (x + 18 + s, y - 17 + q), (x + 31 + 2 * s, y - 12 + 2 * q)]), fill=AMBER)
    # Robe, lit by the staff from the front.
    robe = [(x - 7, y - 38), (x + 3, y - 40), (x + 8, y - 30), (x + 9, y - 14), (x + 14, y + 1), (x - 12, y + 1), (x - 9, y - 12), (x - 9, y - 26)]
    d.polygon(px(robe), fill=FIRE)
    d.polygon(px([(x + 2, y - 38), (x + 8, y - 30), (x + 9, y - 14), (x + 14, y + 1), (x + 3, y + 1), (x + 3, y - 18)]), fill=BLOOD)
    d.line(px([(x - 7, y - 37), (x - 9, y - 26), (x - 9, y - 12), (x - 12, y)]), fill=LIGHT, width=2)
    for x0, x1 in [(-5, -7), (-1, -1), (6, 9)]:
        d.line(px([(x + x0, y - 18), (x + x1, y)]), fill=NIGHT)
    d.line(px([(x - 9, y - 20), (x + 8, y - 18)]), fill=NIGHT, width=2)
    d.line(px([(x + 1, y - 19), (x + 2, y - 9)]), fill=NIGHT)
    # Sleeve, hand and gnarled staff.
    d.line(px([(sx, sy + 4), (sx + 1, y - 34), (sx - 1, y - 18), (sx + 1, y + 1)]), fill=NIGHT, width=5)
    d.line(px([(sx, sy + 4), (sx + 1, y - 34), (sx - 1, y - 18), (sx + 1, y + 1)]), fill=AMBER, width=2)
    d.polygon(px([(x - 5, y - 37), (x - 17, y - 36), (x - 18, y - 31), (x - 13, y - 24), (x - 7, y - 28)]), fill=FIRE, outline=NIGHT)
    d.line(px([(x - 6, y - 37), (x - 17, y - 36)]), fill=LIGHT, width=2)
    d.ellipse([c * ZOOM for c in (sx - 2, y - 36, sx + 3, y - 31)], fill=LIGHT)
    d.line(px([(sx, sy + 5), (sx - 4, sy + 1), (sx - 4, sy - 4)]), fill=AMBER, width=2)
    d.line(px([(sx, sy + 5), (sx + 4, sy + 1), (sx + 4, sy - 4)]), fill=AMBER, width=2)
    size = 3.4 + 0.5 * pulse(f, 3)
    d.ellipse([c * ZOOM for c in (sx - size, sy - size, sx + size, sy + size)], fill=LIGHT)
    for k in range(8):
        a = math.pi * k / 4
        reach = (9.5 if k % 2 == 0 else 6) + 1.5 * pulse(f, 2, k * 0.13)
        d.line(px([(sx, sy), (sx + reach * math.cos(a), sy + reach * math.sin(a))]), fill=LIGHT)
    # Head, long beard blown back, and a bent, wide-brimmed hat.
    d.ellipse([c * ZOOM for c in (x - 7, y - 49, x + 2, y - 38)], fill=AMBER)
    d.polygon(px([(x - 7, y - 43), (x - 9, y - 43), (x - 7, y - 41)]), fill=AMBER)
    d.polygon(px([(x - 7, y - 41), (x + 1, y - 42), (x + 2, y - 34), (x + 4 + s, y - 25 + q), (x - 3, y - 27), (x - 7, y - 33)]), fill=LIGHT)
    d.line(px([(x - 3, y - 38), (x - 1, y - 30)]), fill=AMBER)
    d.line(px([(x, y - 39), (x + 2 + s / 2, y - 29)]), fill=AMBER)
    d.point(px([(x - 5, y - 44.5)]), fill=NIGHT)
    hat = [(x - 8, y - 47), (x - 5, y - 57), (x + 1, y - 66), (x + 10 + s, y - 69 + q), (x + 5, y - 61), (x + 5, y - 48)]
    d.polygon(px(hat), fill=BLOOD, outline=NIGHT)
    d.line(px([hat[0], hat[1], hat[2], hat[3]]), fill=AMBER)
    d.line(px([(x - 7, y - 50), (x + 5, y - 51)]), fill=NIGHT, width=2)
    d.polygon(px([(x - 15, y - 45), (x - 6, y - 49), (x + 5, y - 50), (x + 13, y - 47), (x + 4, y - 46), (x - 6, y - 45)]), fill=FIRE, outline=NIGHT)
    d.line(px([(x - 15, y - 45), (x - 6, y - 49), (x + 4, y - 50)]), fill=LIGHT)


def bezier(points, t):
    p0, p1, p2, p3 = (points[:, i, None, :] for i in range(4))
    t = t[..., None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


class Embers:
    """Embers sliding along Bezier paths, cooling as they go."""

    def __init__(self, paths, copies, length, cooling):
        self.paths = np.asarray(paths, float)
        self.copies = copies
        self.phase = rng.random((len(paths), 1))
        self.length = rng.uniform(*length, (len(paths), copies))
        self.wobble = rng.random((len(paths), 1))
        self.cooling = cooling

    def draw(self, d, f):
        t = ((np.arange(self.copies)[None, :] + self.phase + f / FRAMES) / self.copies) % 1
        here = bezier(self.paths, t)
        step = bezier(self.paths, np.minimum(t + 0.01, 1.0)) - here
        step /= np.maximum(np.hypot(step[..., 0], step[..., 1]), 1e-6)[..., None]
        here[..., 1] += 2.2 * np.sin(2 * math.pi * (f / FRAMES + self.wobble + 2 * t)) * t
        here = here * ZOOM
        tail = here + step * self.length[..., None]
        age = t + 0.3 * (self.wobble - 0.5)
        color = np.select([age < c for c in self.cooling], [LIGHT, AMBER, FIRE], BLOOD)
        for i, j in np.ndindex(t.shape):
            d.line((*here[i, j], *tail[i, j]), fill=int(color[i, j]))


def eye_embers():
    """Two wings of embers sweep out from the corners of the eye."""
    paths = []
    for index in range(560):
        side = -1 if index % 2 else 1
        o = rng.normal(0, 1)
        band = index // 2 % 4
        sx, sy = EYE[0] + side * rng.uniform(0.95, 1.2) * EYE_W, EYE[1] + rng.normal(0, 5)
        rise = [-84, -52, -24, 4][band]
        paths.append([(sx, sy), (sx + side * 44, sy + 10 + 5 * o), (sx + side * 118, sy + rise * 0.45 + 7 * o),
                      (sx + side * (215 + 10 * o), sy + rise + 9 * o)])
    return Embers(paths, 3, (0.5, 4.5), (0.10, 0.26, 0.52))


def eruption():
    paths = []
    for _ in range(150):
        o = rng.normal(0, 1)
        x = 80 + rng.uniform(-6, 6)
        top = rng.uniform(52, 108)
        paths.append([(x, 130), (x + 4 * o, top - 10), (x + 15 * o, top - 22), (x + 34 * o, 142 + rng.uniform(0, 30))])
    return Embers(paths, 2, (0.5, 3), (0.22, 0.45, 0.75))


def loose_sparks():
    paths = []
    for _ in range(110):
        x, drift = rng.uniform(0, 560), rng.normal(0, 18)
        paths.append([(x, 258), (x + drift, 200), (x - drift, 140), (x + drift, rng.uniform(0, 120))])
    return Embers(paths, 2, (0.2, 1.8), (0.06, 0.25, 0.6))


# --- Scene -----------------------------------------------------------------

def rounded_corners():
    y, x = np.mgrid[0:HEIGHT * SCALE, 0:WIDTH * SCALE]
    r = CORNER * SCALE
    dx = np.maximum(np.maximum(r - x - 0.5, x + 0.5 - (WIDTH * SCALE - r)), 0)
    dy = np.maximum(np.maximum(r - y - 0.5, y + 0.5 - (HEIGHT * SCALE - r)), 0)
    return np.hypot(dx, dy) > r


def main():
    far = land(ridge([(-5, 186), (60, 176), (130, 190), (190, 172), (230, 186), (330, 184), (372, 168), (420, 186), (480, 170), (565, 180)], 7))
    volcano = land(ridge(VOLCANO, 1.6, 4))
    near = land(ridge([(-5, 222), (40, 208), (95, 224), (150, 210), (215, 228), (345, 228), (400, 212), (450, 224), (565, 220)], 6))
    cliff = polygon_mask(CLIFF)
    far_light, volcano_light = slope_light(far, EYE[0]), slope_light(volcano, EYE[0])
    near_light, cliff_light = slope_light(near, EYE[0]), slope_light(cliff, EYE[0])
    lava_glow = np.exp(-(((X - 84) / 34) ** 2 + ((Y - 150) / 40) ** 2))
    cliff_fade = np.exp(-np.hypot(X - 455, Y - 178) / 48)
    stone = fortress()
    wings, lava_sparks, sparks = eye_embers(), eruption(), loose_sparks()
    corners = rounded_corners()

    flat = [channel for color in PALETTE + ["#000000"] for channel in bytes.fromhex(color[1:])]
    frames = []
    for f in range(FRAMES):
        heat, inside = eye(f, storm(f))
        crater = np.exp(-(((X - 80) / 26) ** 2 + ((Y - 122) / 26) ** 2)) * (0.42 + 0.06 * pulse(f, 2))
        heat = np.where(inside, heat, np.maximum(heat, crater))
        ball = dither(heat)

        image = Image.fromarray(ball)
        d = ImageDraw.Draw(image)
        if BOLT_FRAMES.get(f, 0) > 0.4:
            for a, b, width in BOLT:
                d.line(px([a, b]), fill=LIGHT if width > 1 else AMBER, width=width)
        draw_beast(d, f, 158, 46, 1.05, 1, 0.0)
        draw_beast(d, f, 402, 36, 0.8, -1, 0.4)

        pixels = np.asarray(image).copy()
        pixels[far] = dither(0.13 + 0.15 * far_light)[far]
        image = Image.fromarray(pixels)
        lava_sparks.draw(ImageDraw.Draw(image), f)
        pixels = np.asarray(image).copy()
        pixels[volcano] = dither(0.04 + 0.26 * volcano_light + 0.22 * lava_glow)[volcano]
        image = Image.fromarray(pixels)
        draw_lava(ImageDraw.Draw(image), f)
        pixels = np.asarray(image).copy()
        pixels[near] = dither(0.02 + 0.20 * near_light)[near]

        image = Image.fromarray(pixels)
        wings.draw(ImageDraw.Draw(image), f)
        pixels = np.asarray(image).copy()
        pixels[inside] = ball[inside]
        pixels = np.where(stone < 255, stone, pixels).astype(np.uint8)

        # The gaze brightens whatever it crosses by a dithered step.
        beam = np.where(inside | (stone < 255), 0, gaze(f))
        lift = np.floor(beam * 5 + THRESHOLD).astype(np.uint8)
        pixels = np.minimum(pixels + lift, LIGHT).astype(np.uint8)

        image = Image.fromarray(pixels)
        d = ImageDraw.Draw(image)
        draw_fortress_lights(d, f)
        draw_army(d, f)
        draw_torches(d, f)
        draw_tree(d)
        pixels = np.asarray(image).copy()
        pixels[cliff] = dither(0.02 + (0.16 + 0.42 * cliff_fade) * cliff_light)[cliff]
        image = Image.fromarray(pixels)
        d = ImageDraw.Draw(image)
        d.line(px(CLIFF[:-1]), fill=FIRE)
        d.line(px(CLIFF[6:12]), fill=AMBER, width=2)
        draw_shield(d, f)
        draw_wizard(d, f)
        sparks.draw(d, f)

        big = np.asarray(image).repeat(SCALE, 0).repeat(SCALE, 1).copy()
        big[corners] = CLEAR
        frame = Image.fromarray(big).convert("P")
        frame.putpalette(flat)
        frames.append(frame)
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0,
                   transparency=CLEAR, disposal=1, optimize=False)


if __name__ == "__main__":
    main()
