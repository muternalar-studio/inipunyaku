"""Generate cartoon 2D hand-prop PNGs for Jam Pasir Cio and register in props_manifest.json."""

from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

PROJECT_ROOT = Path(__file__).resolve().parent.parent
COMMON_DIR = PROJECT_ROOT / "assets" / "characters" / "chibi_pack" / "rig" / "parts" / "common"
MANIFEST_PATH = COMMON_DIR / "props_manifest.json"
OUTLINE = (22, 22, 30, 255)


def make_hourglass(glowing: bool = True) -> Image.Image:
    w, h = 128, 176
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if glowing:
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.ellipse((14, 24, 114, 152), fill=(64, 215, 255, 165))
        glow = glow.filter(ImageFilter.GaussianBlur(radius=12))
        img = Image.alpha_composite(img, glow)

    d = ImageDraw.Draw(img)
    # Glass bulbs (upper and lower)
    glass_fill = (190, 244, 255, 235) if glowing else (175, 185, 195, 220)
    sand_fill = (40, 210, 255, 255) if glowing else (130, 140, 150, 255)
    sand_hi = (175, 248, 255, 255) if glowing else (165, 175, 185, 255)
    wood_fill = (165, 108, 52, 255)
    wood_hi = (205, 148, 82, 255)

    # Outer hourglass polygon
    poly_top = [(30, 28), (98, 28), (72, 86), (56, 86)]
    poly_bot = [(56, 90), (72, 90), (98, 148), (30, 148)]
    d.polygon(poly_top, fill=glass_fill, outline=OUTLINE, width=5)
    d.polygon(poly_bot, fill=glass_fill, outline=OUTLINE, width=5)

    # Sand inside top & bottom
    d.polygon([(40, 48), (88, 48), (70, 84), (58, 84)], fill=sand_fill)
    d.polygon([(52, 118), (76, 118), (90, 144), (38, 144)], fill=sand_fill)
    if glowing:
        # Falling glowing sand stream + sparkle
        d.line([(64, 82), (64, 122)], fill=sand_hi, width=5)
        d.ellipse((55, 112, 73, 128), fill=sand_hi)
    # Re-stroke glass outline cleanly
    d.line(poly_top + [poly_top[0]], fill=OUTLINE, width=5, joint="curve")
    d.line(poly_bot + [poly_bot[0]], fill=OUTLINE, width=5, joint="curve")

    # Side brass/wood pillars
    for px in (24, 96):
        d.rounded_rectangle((px, 26, px + 8, 150), radius=3, fill=wood_fill, outline=OUTLINE, width=4)

    # Top & bottom wooden caps
    d.rounded_rectangle((16, 14, 112, 32), radius=7, fill=wood_fill, outline=OUTLINE, width=5)
    d.rounded_rectangle((22, 18, 106, 24), radius=3, fill=wood_hi)
    d.rounded_rectangle((16, 144, 112, 162), radius=7, fill=wood_fill, outline=OUTLINE, width=5)
    d.rounded_rectangle((22, 148, 106, 154), radius=3, fill=wood_hi)
    return img


def make_pentungan() -> Image.Image:
    w, h = 110, 320
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Tapered wooden club (thick top, narrow handle bottom)
    club_poly = [(34, 24), (76, 24), (66, 286), (44, 286)]
    d.polygon(club_poly, fill=(142, 86, 42, 255))
    # Rounded top & bottom
    d.ellipse((34, 12, 76, 44), fill=(142, 86, 42, 255))
    d.ellipse((42, 274, 68, 298), fill=(108, 62, 30, 255))
    # Highlight stripe & wood grain
    d.polygon([(44, 30), (54, 30), (52, 260), (46, 260)], fill=(176, 114, 62, 255))
    # Grip wrap near bottom
    d.rounded_rectangle((40, 224, 70, 272), radius=4, fill=(64, 52, 46, 255), outline=OUTLINE, width=5)
    # Thick outline
    d.arc((34, 12, 76, 44), start=180, end=360, fill=OUTLINE, width=6)
    d.line([(34, 28), (44, 286)], fill=OUTLINE, width=6)
    d.line([(76, 28), (66, 286)], fill=OUTLINE, width=6)
    d.arc((42, 274, 68, 298), start=0, end=180, fill=OUTLINE, width=6)
    return img


def make_ember() -> Image.Image:
    w, h = 160, 176
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Wire handle arching up
    d.arc((26, 14, 134, 110), start=180, end=360, fill=OUTLINE, width=7)
    d.arc((28, 16, 132, 108), start=180, end=360, fill=(180, 190, 200, 255), width=3)
    # Bucket body (blue plastic)
    body = [(24, 64), (136, 64), (120, 162), (40, 162)]
    d.polygon(body, fill=(44, 138, 220, 255))
    d.polygon([(38, 72), (62, 72), (56, 154), (44, 154)], fill=(96, 178, 245, 255))
    d.line(body + [body[0]], fill=OUTLINE, width=6, joint="curve")
    # Rim & water surface inside
    d.ellipse((20, 50, 140, 78), fill=(110, 215, 255, 255), outline=OUTLINE, width=6)
    d.ellipse((34, 57, 126, 72), fill=(170, 238, 255, 255))
    return img


def make_tali() -> Image.Image:
    w, h = 150, 120
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Coiled clothesline rope loops
    for y in (26, 48, 70):
        d.rounded_rectangle((16, y, 134, y + 20), radius=10, fill=(214, 178, 118, 255), outline=OUTLINE, width=5)
        d.line([(26, y + 7), (124, y + 7)], fill=(238, 210, 156, 255), width=3)
    return img


def main() -> None:
    COMMON_DIR.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    specs = {
        "prop_jam_pasir": (make_hourglass(glowing=True), [64, 96]),
        "prop_jam_pasir_off": (make_hourglass(glowing=False), [64, 96]),
        "prop_pentungan": (make_pentungan(), [55, 252]),
        "prop_ember": (make_ember(), [80, 22]),
        "prop_tali": (make_tali(), [75, 60]),
    }

    for key, (img, piv) in specs.items():
        fname = f"{key}.png"
        img.save(COMMON_DIR / fname)
        w, h = img.size
        manifest[key] = {
            "file": fname,
            "width": w,
            "height": h,
            "pivotPx": piv,
            "pivotNorm": [round(piv[0] / w, 4), round(piv[1] / h, 4)],
            "anchorInFullCanvas": [616, 1018],
        }
        print(f"Wrote {COMMON_DIR / fname} ({w}x{h})")

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Updated {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
