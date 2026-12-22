"""Generate 3 new chibi character skins:
- dandi: rock/metal band t-shirt (kaos band hitam) + red headband
- ibu_hijab: teal/sky hijab + modest emerald tunic
- ibu_daster: cheerful Indonesian floral daster (kuning-oranye motif bunga)
"""

from __future__ import annotations

import shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PARTS_DIR = PROJECT_ROOT / "assets" / "characters" / "chibi_pack" / "rig" / "parts"
OUTLINE = (20, 18, 22, 255)


def _load_font(size: int):
    for p in ("C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def _recolor_pixels(img: Image.Image, predicate, new_rgb: tuple[int, int, int]) -> Image.Image:
    out = img.copy().convert("RGBA")
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a > 20 and predicate(r, g, b):
                px[x, y] = (new_rgb[0], new_rgb[1], new_rgb[2], a)
    return out


def build_dandi():
    src = PARTS_DIR / "ujang"
    dst = PARTS_DIR / "dandi"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

    # 1. Recolor arm sleeves (red -> charcoal black kaos band sleeve)
    is_red = lambda r, g, b: r > 130 and g < 85 and b < 85
    for fname in ("arm_left.png", "arm_right.png"):
        im = Image.open(dst / fname).convert("RGBA")
        im = _recolor_pixels(im, is_red, (34, 36, 44))
        im.save(dst / fname)

    # 2. Rebuild torso.png & torso_back.png: charcoal black rock band t-shirt + dark denim shorts
    for fname, is_front in (("torso.png", True), ("torso_back.png", False)):
        orig = Image.open(dst / fname).convert("RGBA")
        w, h = orig.size
        px = orig.load()
        # Keep alpha & dark outline; paint upper 68% black band tee, lower 32% dark denim
        split_y = int(h * 0.67)
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a < 20:
                    continue
                # Preserve thick dark outline near outer silhouette or very dark pixels
                if r < 34 and g < 34 and b < 36:
                    continue
                if y < split_y:
                    px[x, y] = (34, 36, 44, a)
                else:
                    px[x, y] = (46, 62, 86, a)

        d = ImageDraw.Draw(orig)
        # Re-draw clean shirt hem & belt line
        d.line([(int(w * 0.12), split_y), (int(w * 0.88), split_y)], fill=OUTLINE, width=10)
        # Crew neck collar
        d.arc((int(w * 0.30), int(h * 0.02), int(w * 0.70), int(h * 0.16)), start=0, end=180, fill=(64, 68, 80, 255), width=8)
        d.arc((int(w * 0.30), int(h * 0.02), int(w * 0.70), int(h * 0.16)), start=0, end=180, fill=OUTLINE, width=4)

        if is_front:
            # Bold band tee graphic: red distressed circle + yellow lightning bolt + "ROCK" logo!
            cx, cy = w // 2, int(h * 0.37)
            rad = int(w * 0.27)
            d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(198, 34, 38, 255), outline=(245, 240, 232, 255), width=6)
            # Electric yellow lightning bolt across emblem
            bolt = [
                (cx + 8, cy - rad + 8),
                (cx - 24, cy + 4),
                (cx - 2, cy + 4),
                (cx - 14, cy + rad - 8),
                (cx + 28, cy - 6),
                (cx + 4, cy - 6),
            ]
            d.polygon(bolt, fill=(255, 218, 42, 255), outline=OUTLINE, width=4)
            # Band text above & below
            font_band = _load_font(int(w * 0.16))
            d.text((cx, int(h * 0.16)), "ROCK", fill=(248, 244, 236, 255), font=font_band, anchor="mm", stroke_width=3, stroke_fill=OUTLINE)
            font_sub = _load_font(int(w * 0.095))
            d.text((cx, int(h * 0.58)), "GANG METAL", fill=(255, 218, 42, 255), font=font_sub, anchor="mm", stroke_width=2, stroke_fill=OUTLINE)

        orig.save(dst / fname)

    # 3. Head: add a cool crimson rock headband across Dandi's forehead
    hb = Image.open(dst / "head_base.png").convert("RGBA")
    hw, hh = hb.size
    d = ImageDraw.Draw(hb)
    band_y1, band_y2 = int(hh * 0.34), int(hh * 0.43)
    d.rounded_rectangle((int(hw * 0.14), band_y1, int(hw * 0.86), band_y2), radius=14, fill=(204, 36, 40, 255), outline=OUTLINE, width=9)
    # Little metallic stud accent on headband
    d.ellipse((int(hw * 0.47), band_y1 + 10, int(hw * 0.53), band_y2 - 10), fill=(255, 218, 52, 255), outline=OUTLINE, width=4)
    hb.save(dst / "head_base.png")
    print(f"Created skin: {dst}")


def build_ibu_hijab():
    src = PARTS_DIR / "ibu"
    dst = PARTS_DIR / "ibu_hijab"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

    is_pink = lambda r, g, b: r > 170 and g < 155 and b > 100 and (r - g) > 40
    is_brown = lambda r, g, b: 60 < r < 150 and 40 < g < 115 and b < 85

    # 1. Sleeves -> teal modest tunic
    for fname in ("arm_left.png", "arm_right.png"):
        im = Image.open(dst / fname).convert("RGBA")
        im = _recolor_pixels(im, is_pink, (44, 152, 146))
        im.save(dst / fname)

    # 2. Torso -> teal tunic + cream dots + navy skirt
    for fname, is_front in (("torso.png", True), ("torso_back.png", False)):
        im = Image.open(dst / fname).convert("RGBA")
        im = _recolor_pixels(im, is_pink, (44, 152, 146))
        im = _recolor_pixels(im, is_brown, (38, 54, 86))
        if is_front:
            w, h = im.size
            d = ImageDraw.Draw(im)
            # Soft hijab drape over upper chest
            d.chord((int(w * 0.18), -int(h * 0.08), int(w * 0.82), int(h * 0.30)), start=0, end=180, fill=(76, 184, 198, 255), outline=OUTLINE, width=8)
            # Decorative cream brooch pin
            d.ellipse((w // 2 - 12, int(h * 0.16) - 12, w // 2 + 12, int(h * 0.16) + 12), fill=(252, 230, 152, 255), outline=OUTLINE, width=4)
        im.save(dst / fname)

    # 3. Head -> clean organic draped teal hijab framing the face smoothly (no stray lines)
    hb = Image.open(dst / "head_base.png").convert("RGBA")
    hw, hh = hb.size
    px = hb.load()
    # Recolor hair to soft teal hijab
    for y in range(hh):
        for x in range(hw):
            r, g, b, a = px[x, y]
            if a < 20:
                continue
            if 24 <= r <= 90 and 24 <= g <= 90 and 28 <= b <= 96:
                px[x, y] = (62, 168, 178, a)
    d = ImageDraw.Draw(hb)
    # Smooth curved hijab side drapes covering ears seamlessly along jaw
    d.polygon([
        (int(hw * 0.03), int(hh * 0.54)),
        (int(hw * 0.14), int(hh * 0.44)),
        (int(hw * 0.17), int(hh * 0.78)),
        (int(hw * 0.24), int(hh * 0.90)),
        (int(hw * 0.08), int(hh * 0.86)),
    ], fill=(62, 168, 178, 255), outline=OUTLINE, width=9)
    d.polygon([
        (int(hw * 0.97), int(hh * 0.54)),
        (int(hw * 0.86), int(hh * 0.44)),
        (int(hw * 0.83), int(hh * 0.78)),
        (int(hw * 0.76), int(hh * 0.90)),
        (int(hw * 0.92), int(hh * 0.86)),
    ], fill=(62, 168, 178, 255), outline=OUTLINE, width=9)
    # Soft hijab chin wrap under face
    d.arc((int(hw * 0.08), int(hh * 0.18), int(hw * 0.92), int(hh * 0.96)), start=35, end=145, fill=(62, 168, 178, 255), width=22)
    d.arc((int(hw * 0.08), int(hh * 0.18), int(hw * 0.92), int(hh * 0.96)), start=35, end=145, fill=OUTLINE, width=8)
    hb.save(dst / "head_base.png")

    hback = Image.open(dst / "head_back.png").convert("RGBA")
    hback = _recolor_pixels(hback, lambda r, g, b: 24 <= r <= 80 and 24 <= g <= 80 and 28 <= b <= 90, (76, 184, 198))
    hback.save(dst / "head_back.png")
    print(f"Created skin: {dst}")


def build_ibu_daster():
    src = PARTS_DIR / "ibu"
    dst = PARTS_DIR / "ibu_daster"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

    is_pink = lambda r, g, b: r > 170 and g < 155 and b > 100 and (r - g) > 40
    is_brown = lambda r, g, b: 60 < r < 150 and 40 < g < 115 and b < 85

    # 1. Sleeves -> cheerful warm mustard-yellow daster
    for fname in ("arm_left.png", "arm_right.png"):
        im = Image.open(dst / fname).convert("RGBA")
        im = _recolor_pixels(im, is_pink, (242, 186, 56))
        im.save(dst / fname)

    # 2. Torso -> full-length yellow-orange floral daster (classic ibu kampung!)
    for fname, is_front in (("torso.png", True), ("torso_back.png", False)):
        im = Image.open(dst / fname).convert("RGBA")
        im = _recolor_pixels(im, is_pink, (242, 186, 56))
        im = _recolor_pixels(im, is_brown, (224, 122, 46))
        w, h = im.size
        d = ImageDraw.Draw(im)
        # Cute red & white floral motif dots across daster
        flower_coords = [
            (0.32, 0.30), (0.66, 0.28), (0.48, 0.44),
            (0.28, 0.56), (0.70, 0.54), (0.42, 0.72), (0.64, 0.80),
        ]
        for fx, fy in flower_coords:
            cx, cy = int(w * fx), int(h * fy)
            for dx, dy in ((-9, 0), (9, 0), (0, -9), (0, 9)):
                d.ellipse((cx + dx - 7, cy + dy - 7, cx + dx + 7, cy + dy + 7), fill=(224, 68, 62, 255))
            d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(255, 246, 210, 255))
        im.save(dst / fname)

    # 3. Head -> add cute bright red hair-tie ribbon around her bun
    hb = Image.open(dst / "head_base.png").convert("RGBA")
    hw, hh = hb.size
    d = ImageDraw.Draw(hb)
    d.rounded_rectangle((int(hw * 0.34), int(hh * 0.11), int(hw * 0.66), int(hh * 0.17)), radius=12, fill=(224, 58, 58, 255), outline=OUTLINE, width=8)
    hb.save(dst / "head_base.png")
    print(f"Created skin: {dst}")


def build_ibu_ungu():
    src = PARTS_DIR / "ibu"
    dst = PARTS_DIR / "ibu_ungu"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)

    is_pink = lambda r, g, b: r > 170 and g < 155 and b > 100 and (r - g) > 40
    is_brown = lambda r, g, b: 60 < r < 150 and 40 < g < 115 and b < 85

    for fname in ("arm_left.png", "arm_right.png"):
        im = Image.open(dst / fname).convert("RGBA")
        im = _recolor_pixels(im, is_pink, (148, 96, 192))
        im.save(dst / fname)

    for fname in ("torso.png", "torso_back.png"):
        im = Image.open(dst / fname).convert("RGBA")
        im = _recolor_pixels(im, is_pink, (148, 96, 192))
        im = _recolor_pixels(im, is_brown, (64, 48, 86))
        im.save(dst / fname)

    # Gold hairpin on bun
    hb = Image.open(dst / "head_base.png").convert("RGBA")
    hw, hh = hb.size
    d = ImageDraw.Draw(hb)
    d.rounded_rectangle((int(hw * 0.36), int(hh * 0.11), int(hw * 0.64), int(hh * 0.16)), radius=10, fill=(248, 208, 72, 255), outline=OUTLINE, width=7)
    hb.save(dst / "head_base.png")
    print(f"Created skin: {dst}")


if __name__ == "__main__":
    build_dandi()
    build_ibu_hijab()
    build_ibu_daster()
    build_ibu_ungu()
