"""Generate PWA icon PNGs from the chatwire favicon spec.

Favicon design (from web/static/favicon.svg):
  - Rounded-rect background: #bd93f9 (Dracula purple)
  - Lowercase "c", bold, dark: #282a36
  - Corner radius = 7/32 of total size (matching SVG rx="7" on 32px viewBox)
  - Font: Lato-Bold (closest available to Inter/system-ui on this host)

Run: python3 scripts/gen_pwa_icons.py
"""

import os
from PIL import Image, ImageDraw, ImageFont

BG_COLOR   = (0xBD, 0x93, 0xF9, 0xFF)  # #bd93f9
TEXT_COLOR = (0x28, 0x2A, 0x36, 0xFF)  # #282a36
FONT_PATH  = "/usr/share/fonts/truetype/lato/Lato-Bold.ttf"
OUT_DIR    = os.path.join(os.path.dirname(__file__), "../web/frontend/public/icons")

SIZES = [192, 512]


def rounded_rect_mask(size: int, radius: int) -> Image.Image:
    """Return an 'L' image with a white rounded rectangle mask.

    Compatible with Pillow < 8.2 (which lacks rounded_rectangle).
    Technique: fill two overlapping rectangles + four corner ellipses.
    """
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    s = size - 1
    r = radius
    # Horizontal and vertical bands
    draw.rectangle([(r, 0), (s - r, s)], fill=255)
    draw.rectangle([(0, r), (s, s - r)], fill=255)
    # Four corner quarter-circles
    draw.ellipse([(0,       0),       (2 * r,     2 * r)],     fill=255)
    draw.ellipse([(s - 2*r, 0),       (s,         2 * r)],     fill=255)
    draw.ellipse([(0,       s - 2*r), (2 * r,     s)],         fill=255)
    draw.ellipse([(s - 2*r, s - 2*r), (s,         s)],         fill=255)
    return mask


def generate_icon(size: int) -> Image.Image:
    radius = round(7 / 32 * size)

    # Background layer (solid colour, will be composited through rounded mask)
    bg = Image.new("RGBA", (size, size), BG_COLOR)

    # Apply rounded corners via mask
    mask = rounded_rect_mask(size, radius)
    bg.putalpha(mask)

    # Draw text on a separate layer so we can composite cleanly
    overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Scale font so the "c" glyph fills ~68 % of the canvas height (matching
    # the SVG font-size=22 on a 32px canvas: 22/32 ≈ 0.6875).
    font_size = round(0.6875 * size)
    font = ImageFont.truetype(FONT_PATH, font_size)

    # Measure glyph and centre it (textsize is the Pillow ≤ 9 API)
    try:
        # Pillow ≥ 8.2
        bbox = draw.textbbox((0, 0), "c", font=font)
        glyph_w = bbox[2] - bbox[0]
        glyph_h = bbox[3] - bbox[1]
        x = (size - glyph_w) / 2 - bbox[0]
        y = (size - glyph_h) / 2 - bbox[1]
    except AttributeError:
        # Pillow < 8.2 fallback
        glyph_w, glyph_h = draw.textsize("c", font=font)
        x = (size - glyph_w) / 2
        # textsize height tends to sit high; nudge down by ~8 % to optically centre
        y = (size - glyph_h) / 2 + round(0.08 * size)

    draw.text((x, y), "c", font=font, fill=TEXT_COLOR)

    result = Image.alpha_composite(bg, overlay)
    return result


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for size in SIZES:
        icon = generate_icon(size)
        out_path = os.path.join(OUT_DIR, f"icon-{size}.png")
        icon.save(out_path, "PNG", optimize=True)
        print(f"  wrote {out_path}  ({size}×{size})")


if __name__ == "__main__":
    main()
