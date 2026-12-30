"""Draw assets/banner.gif, the pixel-art scene at the top of the profile README.

    pip install pillow
    python tools/banner.py

The scene is drawn at 320x112 and enlarged with hard edges. Every motion
completes a whole number of cycles in FRAMES, so the GIF loops without a jump.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "banner.gif")

WIDTH, HEIGHT, SCALE = 320, 112, 5
FRAMES, FRAME_MS = 80, 90
DESK = 87

# Terminal session on the monitor: (text, colour, typed by hand?)
SESSION = [
    ("$ whoami", "#7ee787", True),
    ("seb", "#e6edf3", False),
    ("$ python train.py", "#7ee787", True),
]
FONT = ImageFont.load_default_imagefont()

SKIN, SKIN_SHADE, STUBBLE = "#e0a583", "#c08468", "#a0705c"
HAIR, HAIR_LIGHT = "#1c1622", "#43344f"


def wave(frame, cycles=1, phase=0.0):
    return math.sin(2 * math.pi * (cycles * frame / FRAMES + phase))


def window(d, f):
    d.rectangle((8, 14, 78, 72), fill="#3b2f5c")
    bands = ["#141238", "#1d1a4d", "#2c2467", "#443081", "#6a3f96", "#96529d"]
    for i, color in enumerate(bands):
        d.rectangle((11, 17 + i * 9, 75, 26 + i * 9), fill=color)
    d.rectangle((11, 69, 75, 72), fill="#3b2f5c")
    for i, (x, y) in enumerate([(16, 21), (25, 30), (31, 20), (40, 26), (47, 19), (71, 40), (19, 41), (54, 36)]):
        level = wave(f, 1 + i % 3, i * 0.17)
        d.point((x, y), fill="#ffffff" if level > 0 else "#7f78c4")
        if level > 0.85:
            d.point([(x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)], fill="#a9a2e6")
    d.ellipse((59, 20, 70, 31), fill="#fdf0c4")
    d.ellipse((56, 18, 66, 28), fill="#1d1a4d")
    d.rectangle((56, 18, 66, 25), fill="#141238")
    d.rectangle((56, 26, 58, 28), fill="#1d1a4d")
    d.arc((59, 20, 70, 31), 300, 130, fill="#fdf0c4")
    for x, y, w in [(11, 58, 9), (20, 53, 8), (28, 60, 12), (40, 55, 7), (47, 61, 13), (60, 57, 15)]:
        d.rectangle((x, y, x + w, 68), fill="#1a1433")
        for wy in range(y + 2, 67, 4):
            for wx in range(x + 2, x + w - 1, 3):
                if (wx * 7 + wy * 5) % 4 == 0:
                    lit = not (wx % 5 == 0 and wave(f, 1, wy * 0.1) > 0.3)
                    d.point((wx, wy), fill="#ffc977" if lit else "#4b3a63")


def drone(d, f):
    x = 42 + round(17 * wave(f))
    y = 43 + round(4 * wave(f, 2))
    d.rectangle((x - 4, y, x + 4, y + 3), fill="#d7dcea")
    d.rectangle((x - 1, y + 4, x + 1, y + 5), fill="#58a6ff")
    d.line((x - 9, y, x + 9, y), fill="#8b93a7")
    for side in (-9, 9):
        d.line((x + side, y - 2, x + side, y), fill="#8b93a7")
        reach = 4 if f % 2 else 2
        d.line((x + side - reach, y - 3, x + side + reach, y - 3), fill="#f0f3ff")
    d.point((x - 4, y + 4), fill="#ff5a6e" if f % 10 < 5 else "#5c2a3f")
    d.point((x + 4, y + 4), fill="#4be38a" if f % 10 >= 5 else "#1f4a3a")


def frame_bars(d):
    d.line((43, 17, 43, 40), fill="#3b2f5c")
    d.line((43, 52, 43, 68), fill="#3b2f5c")
    d.rectangle((5, 70, 81, 73), fill="#54437d")


def string_lights(d, f):
    colors = ["#ff7b9c", "#ffc977", "#7ee787", "#58a6ff", "#d2a8ff"]
    previous = None
    for x in range(0, WIDTH + 1, 4):
        y = 4 + round(4 * math.sin(math.pi * (x % 64) / 64))
        if previous:
            d.line((previous, (x, y)), fill="#3a3158")
        previous = (x, y)
    for i, x in enumerate(range(8, WIDTH, 16)):
        y = 5 + round(4 * math.sin(math.pi * (x % 64) / 64))
        on = (i + f // 10) % 4 != 0
        d.rectangle((x, y, x + 1, y + 2), fill=colors[i % 5] if on else "#4a4068")


def guitar(d):
    d.rectangle((171, 14, 175, 20), fill="#3a2418")
    for y in (15, 18):
        d.point([(170, y), (176, y)], fill="#d7dcea")
    d.rectangle((172, 20, 174, 47), fill="#8a5a3b")
    for y in range(23, 46, 4):
        d.line((172, y, 174, y), fill="#d9b08c")
    d.ellipse((165, 43, 181, 57), fill="#c9743a")
    d.ellipse((162, 52, 184, 73), fill="#c9743a")
    d.ellipse((164, 54, 179, 70), fill="#e0924f")
    d.ellipse((170, 50, 176, 56), fill="#2a1a14")
    d.rectangle((169, 64, 177, 65), fill="#3a2418")
    d.line((173, 20, 173, 64), fill="#f3e3cf")


def monitor(d, f):
    d.rectangle((198, 17, 314, 79), fill="#0b0d14")
    d.rectangle((198, 17, 314, 79), outline="#3d3a55")
    d.rectangle((201, 20, 311, 76), fill="#0f1520")
    d.rectangle((250, 80, 262, 84), fill="#2a2740")
    d.rectangle((240, 85, 272, 86), fill="#3d3a55")

    clock, y, cursor = f, 20, None
    done = 0
    for value, color, typed in SESSION:
        if clock <= 0:
            break
        shown = value[: clock] if typed else value
        d.text((204, y), shown, fill=color, font=FONT)
        cursor = (204 + 6 * len(shown), y)
        clock -= len(value) + 3 if typed else 4
        y += 10
        done += 1

    # Training curve: falls while "train.py" runs, then holds until the loop.
    if done == len(SESSION) and clock > 0:
        d.line((206, 54, 206, 73), fill="#3d4a5f")
        d.line((206, 73, 306, 73), fill="#3d4a5f")
        points = min(33, clock + 1)
        curve = []
        for i in range(points):
            loss = 17 * math.exp(-i / 9) + 1.6 * math.sin(i * 1.9) * math.exp(-i / 16)
            curve.append((208 + 3 * i, 71 - round(loss)))
        if len(curve) > 1:
            d.line(curve, fill="#a371f7")
        cx, cy = curve[-1]
        d.rectangle((cx - 1, cy - 1, cx + 1, cy + 1), fill="#58a6ff")
    elif cursor and f % 8 < 5:
        d.rectangle((cursor[0], cursor[1] + 2, cursor[0] + 4, cursor[1] + 9), fill="#e6edf3")


def seb(d, f):
    bob = 1 if wave(f, 4) > 0.3 else 0
    y = bob
    # Hair behind the head, long and wavy, down to the shoulders.
    for x0, y0, x1, y1 in [(106, 22, 138, 50), (102, 34, 116, 56), (128, 34, 142, 56),
                           (99, 46, 114, 66), (130, 46, 145, 66), (103, 58, 116, 71), (128, 58, 141, 71),
                           (98, 40, 106, 48), (138, 40, 146, 48), (96, 56, 104, 64), (140, 56, 148, 64)]:
        d.ellipse((x0, y0 + y, x1, y1 + y), fill=HAIR)
    # Checked shirt.
    d.polygon([(112, 65 + y), (132, 65 + y), (149, 71 + y), (155, 88), (89, 88), (95, 71 + y)], fill="#3f5fc4")
    for x in range(91, 155, 5):
        d.line((x, 73 + y, x, 88), fill="#25357f")
    for sy in range(74, 88, 5):
        d.line((94, sy + y, 150, sy + y), fill="#25357f")
        for x in range(96, 150, 5):
            d.point((x, sy + y), fill="#1a2560")
    # Neck and collar.
    d.rectangle((117, 58 + y, 127, 67 + y), fill=SKIN_SHADE)
    d.polygon([(114, 65 + y), (122, 72 + y), (113, 72 + y)], fill="#6f8de6")
    d.polygon([(130, 65 + y), (122, 72 + y), (131, 72 + y)], fill="#6f8de6")
    # Face with stubble along the jaw.
    d.ellipse((111, 29 + y, 133, 62 + y), fill=SKIN)
    d.chord((111, 29 + y, 133, 62 + y), 20, 160, fill=STUBBLE)
    d.ellipse((113, 36 + y, 131, 57 + y), fill=SKIN)
    d.line((118, 52 + y, 126, 52 + y), fill=STUBBLE)
    d.rectangle((121, 56 + y, 123, 58 + y), fill=STUBBLE)
    d.line((119, 54 + y, 125, 54 + y), fill="#c9766f")
    d.line((122, 45 + y, 122, 49 + y), fill=SKIN_SHADE)
    d.line((121, 49 + y, 123, 49 + y), fill=SKIN_SHADE)
    # Hair over the forehead, parted in the middle, plus highlights.
    d.pieslice((108, 24 + y, 136, 48 + y), 180, 360, fill=HAIR)
    d.polygon([(122, 31 + y), (114, 38 + y), (130, 38 + y)], fill=SKIN)
    d.rectangle((114, 36 + y, 130, 38 + y), fill=SKIN)
    d.rectangle((108, 36 + y, 111, 56 + y), fill=HAIR)
    d.rectangle((133, 36 + y, 136, 56 + y), fill=HAIR)
    for points in ([(112, 28), (109, 34), (107, 42)], [(103, 50), (105, 56), (103, 62)],
                   [(131, 28), (135, 34), (137, 42)], [(141, 50), (138, 56), (141, 62)]):
        d.line([(px, py + y) for px, py in points], fill=HAIR_LIGHT)
    # Glasses reflect the laptop, and the eyes blink twice per loop.
    blink = f % 40 in (30, 31)
    for x in (113, 124):
        d.rectangle((x, 41 + y, x + 7, 46 + y), fill="#b9cdf5", outline="#0d0b12")
        if blink:
            d.line((x + 2, 44 + y, x + 5, 44 + y), fill="#4a3040")
        else:
            d.rectangle((x + 3, 43 + y, x + 4, 45 + y), fill="#2b1d24")
    d.line((120, 43 + y, 124, 43 + y), fill="#0d0b12")
    d.line((114, 39 + y, 119, 39 + y), fill=HAIR)
    d.line((125, 39 + y, 130, 39 + y), fill=HAIR)


def laptop(d, f):
    d.rectangle((98, 70, 146, 72), fill="#8fb4ff")
    d.rectangle((98, 71, 146, 91), fill="#23222d")
    d.line((98, 71, 146, 71), fill="#4b4a5c")
    d.rectangle((94, 92, 150, 94), fill="#34333f")
    # Lid mark with the red light of a ThinkPad.
    d.line((117, 82, 126, 82), fill="#8b8aa0")
    d.point((128, 82), fill="#ff4d5e" if wave(f, 2) > -0.2 else "#7a2a36")


def desk(d):
    d.rectangle((0, DESK, WIDTH, HEIGHT), fill="#4a2f4f")
    d.line((0, DESK, WIDTH, DESK), fill="#8a5a80")
    d.rectangle((0, 103, WIDTH, HEIGHT), fill="#321f3a")
    d.line((0, 103, WIDTH, 103), fill="#23152b")


def desk_items(d, f):
    # Magnetic levitator: coil on top, magnet floating below it.
    d.rectangle((14, 95, 36, 98), fill="#2a2740")
    d.rectangle((15, 76, 17, 95), fill="#6b6788")
    d.rectangle((15, 75, 29, 77), fill="#6b6788")
    d.rectangle((23, 77, 31, 81), fill="#d08a45")
    d.line((23, 79, 31, 79), fill="#8a5426")
    my = 86 + round(1.4 * wave(f, 3))
    d.rectangle((24, my, 26, my + 3), fill="#ff5a6e")
    d.rectangle((27, my, 30, my + 3), fill="#58a6ff")
    # Film camera.
    d.rectangle((50, 86, 70, 97), fill="#1d1b26")
    d.rectangle((50, 86, 70, 88), fill="#c5cad8")
    d.rectangle((57, 83, 64, 86), fill="#c5cad8")
    d.ellipse((55, 87, 65, 97), fill="#4d4a63")
    d.ellipse((58, 90, 62, 94), fill="#58a6ff")
    # D20.
    d.polygon([(82, 88), (88, 91), (88, 97), (82, 100), (76, 97), (76, 91)], fill="#8250df")
    d.polygon([(82, 91), (86, 97), (78, 97)], fill="#b58af5")
    d.line([(82, 88), (82, 91)], fill="#d2a8ff")
    # Coffee with steam.
    d.rectangle((160, 88, 170, 98), fill="#e6edf3")
    d.rectangle((171, 90, 173, 95), outline="#e6edf3")
    d.line((161, 89, 169, 89), fill="#6b3f2a")
    for i in range(3):
        rise = (f / 20 + i / 3) % 1
        x = 165 + round(2 * math.sin(rise * 6 + i))
        d.line((x, 86 - round(10 * rise), x, 85 - round(10 * rise)), fill="#a79fc4" if rise < 0.6 else "#5b5080")
    # Handheld console.
    d.rounded_rectangle((186, 90, 216, 101), 4, fill="#14131c", outline="#3d3a55")
    d.rectangle((192, 92, 210, 99), fill="#58a6ff" if f % 40 < 20 else "#a371f7")
    d.point([(189, 95), (188, 96), (190, 96), (189, 97)], fill="#c5cad8")
    d.point([(213, 94), (213, 97)], fill="#ff7b9c")
    # Keyboard in front of the monitor, keys lighting up as text is typed.
    d.rectangle((230, 92, 290, 100), fill="#1d1b26")
    for row in range(3):
        for col in range(19):
            lit = (col * 5 + row * 11 + f) % 23 == 0 and f < 44
            d.rectangle((232 + col * 3, 93 + row * 2, 233 + col * 3, 93 + row * 2),
                        fill="#d2a8ff" if lit else "#4d4a63")


def draw(f):
    image = Image.new("RGB", (WIDTH, HEIGHT), "#1b1733")
    d = ImageDraw.Draw(image)
    d.fontmode = "1"
    d.rectangle((0, 50, WIDTH, HEIGHT), fill="#211b3d")
    d.ellipse((186, 0, 330, 100), fill="#272148")  # glow around the monitor
    d.ellipse((80, 14, 164, 104), fill="#272148")  # and around the laptop
    window(d, f)
    drone(d, f)
    frame_bars(d)
    string_lights(d, f)
    guitar(d)
    monitor(d, f)
    seb(d, f)
    desk(d)
    laptop(d, f)
    desk_items(d, f)
    return image


def main():
    frames = [draw(f) for f in range(FRAMES)]
    # One palette for the whole loop, so colours never shimmer between frames.
    sheet = Image.new("RGB", (WIDTH, HEIGHT * FRAMES))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (0, i * HEIGHT))
    palette = sheet.quantize(255, method=Image.Quantize.MEDIANCUT)
    size = (WIDTH * SCALE, HEIGHT * SCALE)
    frames = [
        frame.quantize(palette=palette, dither=Image.Dither.NONE).resize(size, Image.NEAREST)
        for frame in frames
    ]
    frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, optimize=False)


if __name__ == "__main__":
    main()
