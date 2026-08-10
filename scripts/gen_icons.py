"""One-off script to generate app icons for the Add-to-Home-Screen PWA experience."""
import os

from PIL import Image, ImageDraw, ImageFont

OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "static", "icons")
os.makedirs(OUT_DIR, exist_ok=True)

BG = (11, 15, 20)       # matches --bg
ACCENT = (88, 166, 255)  # matches --blue

FONT_CANDIDATES = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/HelveticaNeue.ttc",
    "/System/Library/Fonts/SFNSDisplay.ttf",
]


def load_font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size, index=1)
            except Exception:
                try:
                    return ImageFont.truetype(path, size)
                except Exception:
                    continue
    return ImageFont.load_default()


def make_icon(size, path):
    img = Image.new("RGB", (size, size), BG)
    draw = ImageDraw.Draw(img)

    # rounded-square accent panel
    pad = int(size * 0.14)
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=int(size * 0.18),
        outline=ACCENT,
        width=max(2, size // 40),
    )

    font = load_font(int(size * 0.42))
    text = "H"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(
        ((size - tw) / 2 - bbox[0], (size - th) / 2 - bbox[1]),
        text,
        font=font,
        fill=ACCENT,
    )

    img.save(path)


for size, name in [(180, "apple-touch-icon.png"), (192, "icon-192.png"), (512, "icon-512.png")]:
    make_icon(size, os.path.join(OUT_DIR, name))

print("Icons written to", OUT_DIR)
