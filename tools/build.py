"""Build the SVG images used by the profile README.

Edit PROFILE or PROJECTS below, then run:

    pip install pillow
    python tools/build.py

Everything lands in assets/, once per GitHub theme. README.md is not generated:
if a project is added, removed or renamed, update its link there too.

The portrait is a halftone made of vector dots, so it does not depend on the
fonts a visitor has. Dot size follows brightness in the dark theme and darkness
in the light theme, which keeps it a positive image in both.
"""

import os
from xml.sax.saxutils import escape

from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
PORTRAIT = os.path.join(ROOT, "tools", "portrait.png")  # background is transparent

NAME = "Sebastián Mayorga"
PROMPT = "seb@thinkpad"

# (label, value) rows; None is a gap.
PROFILE = [
    ("Host", "HPE Mexico, Hybrid Cloud"),
    ("Kernel", "Presales Solution Architect"),
    ("Shell", "Mechatronics Eng. → Data Science / ML"),
    ("Uptime", "27 years"),
    ("Locale", "Mérida, Mexico"),
    None,
    ("OS", "Arch (Omarchy + Hyprland), Windows 11"),
    ("IDE", "VSCode, Neovim, Claude Code"),
    ("Code", "Python, JavaScript, SQL, C/C++, Bash"),
    ("Speaks", "Spanish, English, Japanese (JLPT N5)"),
    None,
    ("Plays", "PC gaming, emulation, 3DS / PS Vita"),
    ("Tinkers", "Linux ricing, self-hosting, PC building"),
    ("Offline", "Guitar, film photography, D&D"),
]

# (file name, title, description lines, stack)
PROJECTS = [
    ("slam", "monocular-drone-slam",
     ["Undergraduate research on SLAM for autonomous", "drones: C++ scale estimation, EKF and PID."],
     ["C++", "ROS", "OpenCV"]),
    ("obstacles", "drone-obstacle-detection",
     ["Real-time detection of rectangular obstacles", "that feeds movement commands to a drone."],
     ["Python", "OpenCV", "ROS"]),
    ("house-prices", "house-price-predictor",
     ["Regression on the Ames Housing dataset, with", "model comparison and an interactive app."],
     ["Python", "XGBoost", "Streamlit"]),
    ("magic-gamma", "magic-gamma-classification",
     ["Gamma vs. hadron events from the MAGIC", "telescope. Five models compared, ~87% accuracy."],
     ["Python", "scikit-learn"]),
    ("finance", "finance-analytics-dashboard",
     ["Turns Excel P&L models into interactive cost,", "revenue and margin dashboards."],
     ["Python", "Streamlit", "Plotly"]),
    ("levitator", "pid-magnetic-levitator",
     ["Floats a magnet with a discrete PID loop, a", "Hall effect sensor and a custom PCB driver."],
     ["Arduino", "C++", "PCB"]),
]

THEMES = {
    "dark": dict(panel="#151b23", border="#30363d", text="#e6edf3",
                 muted="#9198a1", accent="#a371f7", prompt="#3fb950", title="#58a6ff",
                 dot_top="#d2a8ff", dot_bottom="#58a6ff"),
    "light": dict(panel="#f6f8fa", border="#d1d9e0", text="#1f2328",
                  muted="#59636e", accent="#8250df", prompt="#1a7f37", title="#0969da",
                  dot_top="#6639ba", dot_bottom="#0969da"),
}

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"

CROP = (75, 38, 395, 398)
COLUMNS = 80


def portrait(theme, x, y, width):
    """Return the portrait as one path of round dots, plus its height."""
    image = Image.open(PORTRAIT).convert("RGBA").crop(CROP)
    rows = round(COLUMNS * image.height / image.width)
    alpha = image.getchannel("A").resize((COLUMNS, rows), Image.LANCZOS)
    grey = ImageOps.autocontrast(image.convert("L"), cutoff=(1, 3), mask=image.getchannel("A").point(lambda a: 255 * (a > 128)))
    grey = grey.resize((COLUMNS, rows), Image.LANCZOS)

    step = width / COLUMNS
    parts = []
    for row in range(rows):
        # Shrink the last rows so the shirt fades out instead of being cut.
        fade = min(1, (rows - row) / 14)
        for col in range(COLUMNS):
            cover = alpha.getpixel((col, row)) / 255
            if cover < 0.35:
                continue
            light = grey.getpixel((col, row)) / 255
            tone = light ** 0.85 if theme == "dark" else (1 - light) ** 0.9
            radius = step * (0.13 + 0.43 * tone) * cover * fade
            if radius < 0.25:
                continue
            cx, cy = x + (col + 0.5) * step, y + (row + 0.5) * step
            parts.append("M%.1f %.1fa%.2f %.2f 0 1 0 %.2f 0a%.2f %.2f 0 1 0-%.2f 0"
                         % (cx - radius, cy, radius, radius, 2 * radius, radius, radius, 2 * radius))
    return '<path fill="url(#dots)" d="%s"/>' % "".join(parts), rows * step


def text(x, y, value, fill, size, family=MONO, weight=400):
    return ('<text x="%g" y="%g" fill="%s" font-size="%g" font-weight="%d" font-family="%s">%s</text>'
            % (x, y, fill, size, weight, family, escape(value)))


def svg(width, height, label, body, colors):
    return """<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">
<defs><linearGradient id="dots" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>
<rect x="0.5" y="0.5" width="{rw}" height="{rh}" rx="10" fill="{panel}" stroke="{border}"/>
{body}
</svg>
""".format(w=width, h=height, rw=width - 1, rh=height - 1, label=escape(label, {'"': "&quot;"}),
           a=colors["dot_top"], b=colors["dot_bottom"], panel=colors["panel"],
           border=colors["border"], body="\n".join(body))


# The portrait and the info are separate images on purpose. Side by side they
# fill the README column, and on a phone they wrap. A max-width media query on
# <source> does not work for this: GitHub rewrites the prefers-color-scheme
# sources and drops the width condition, so desktops get the phone layout.
def portrait_card(theme):
    width, height, art_width = 330, 400, 306
    _, art_height = portrait(theme, 0, 0, art_width)
    art, _ = portrait(theme, (width - art_width) / 2, (height - art_height) / 2, art_width)
    return svg(width, height, "Portrait of " + NAME, [art], THEMES[theme])


def info_card(theme):
    c = THEMES[theme]
    x, size, column, line = 28, 15, 92, 23
    body = [text(x, 48, NAME, c["text"], 25, SANS, 600),
            text(x, 73, PROMPT, c["prompt"], size)]
    y = 106
    for row in PROFILE:
        if row is None:
            y += line / 2
            continue
        body.append(text(x, y, row[0], c["accent"], size))
        body.append(text(x + column, y, row[1], c["text"], size))
        y += line
    return svg(506, 400, NAME + ", Presales Solution Architect at HPE Mexico", body, c)


def card(theme, title, lines, stack):
    c = THEMES[theme]
    body = [text(20, 34, title, c["title"], 16, MONO, 600)]
    for index, value in enumerate(lines):
        body.append(text(20, 62 + 20 * index, value, c["text"], 14, SANS))
    body.append(text(20, 116, "  ·  ".join(stack).replace("  ", "\u00a0"), c["muted"], 12.5))
    return svg(418, 136, title + ": " + " ".join(lines), body, c)


def main():
    os.makedirs(OUT, exist_ok=True)
    for theme in THEMES:
        files = {"portrait": portrait_card(theme), "info": info_card(theme)}
        for name, title, lines, stack in PROJECTS:
            files[name] = card(theme, title, lines, stack)
        for name, content in files.items():
            with open(os.path.join(OUT, "%s-%s.svg" % (name, theme)), "w", encoding="utf-8", newline="\n") as handle:
                handle.write(content)


if __name__ == "__main__":
    main()
