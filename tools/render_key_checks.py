"""Render 4 key-beat check frames per take across ep06_jam_pasir_cio and stitch contact sheets."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

KEY_BEATS = {
    "ep06_t01_pembuka": [
        (1,   "t01 f001: High-angle swoop kampung"),
        (120, "t01 f120: Anak bermain di gang"),
        (220, "t01 f220: Ibu-ibu mengobrol teras"),
        (345, "t01 f345: Cio jalan pegang jam pasir"),
    ],
    "ep06_t02_warga": [
        (45,  "t02 f045: Jam pasir berpendar biru"),
        (115, "t02 f115: Cio ('sepuluh detik!')"),
        (185, "t02 f185: Warga panik lari"),
        (260, "t02 f260: Warga masuk ke rumah"),
    ],
    "ep06_t03_konfrontasi": [
        (1,   "t03 f001: High-angle swoop Cio vs Dandi"),
        (166, "t03 f166: Slow push senyum sinis"),
        (205, "t03 f205: Evidence whip ke jam pasir"),
        (440, "t03 f440: Crash zoom ('paksa!')"),
    ],
    "ep06_t04a_ayun": [
        (28,  "t04a f028: Dandi ayun pentungan"),
        (95,  "t04a f095: Cio menghindar gerobak"),
    ],
    "ep06_t04b_jatuh": [
        (25,  "t04b f025: Pentungan hantam tembok"),
        (110, "t04b f110: Jam pasir jatuh di jalan"),
    ],
    "ep06_t05_gagal": [
        (45,  "t05 f045: Dandi pungut jam pasir"),
        (140, "t05 f140: Dandi tertawa puas"),
        (250, "t05 f250: Guncang jam padam"),
        (385, "t05 f385: Crash zoom ('Rusak?')"),
    ],
    "ep06_t06a_lira": [
        (65,  "t06a f065: Lira muncul bawa ember"),
        (160, "t06a f160: Lira ('hati yang tulus')"),
    ],
    "ep06_t06b_siram": [
        (60,  "t06b f060: Lira siram Dandi air"),
    ],
    "ep06_t06c_lempar": [
        (25,  "t06c f025: Crash zoom ('Cio, sekarang!')"),
    ],
    "ep06_t07_freeze": [
        (45,  "t07 f045: Time-Freeze Cio balik jam"),
        (145, "t07 f145: Tetesan air beku + Dandi"),
        (225, "t07 f225: Layang-layang diam di langit"),
        (320, "t07 f320: Kucing tertahan di pagar"),
        (415, "t07 f415: Cio ikat Dandi pakai tali"),
    ],
    "ep06_t08a_kepung": [
        (90,  "t08a f090: Dandi kaget terikat"),
        (245, "t08a f245: Warga keluar mengepung"),
        (355, "t08a f355: Dandi pasrah digiring"),
    ],
    "ep06_t08b_akhir": [
        (95,  "t08b f095: Cio & Lira tersenyum"),
        (245, "t08b f245: High-angle golden-hour akhir"),
    ],
}


def _blender_render_checks():
    import bpy
    out_dir = PROJECT_ROOT / "out" / "draft" / "t_checks"
    out_dir.mkdir(parents=True, exist_ok=True)
    for stem, beats in KEY_BEATS.items():
        blend_p = PROJECT_ROOT / "out" / "blend" / f"{stem}.blend"
        bpy.ops.wm.open_mainfile(filepath=str(blend_p))
        scene = bpy.context.scene
        scene.render.use_motion_blur = False
        for f, _lbl in beats:
            scene.frame_set(f)
            scene.render.filepath = str((out_dir / f"{stem}_f{f:03d}.png").resolve())
            bpy.ops.render.render(write_still=True)


def _load_font(size: int):
    from PIL import ImageFont
    for p in ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def _build_sheets():
    from PIL import Image, ImageDraw
    out_dir = PROJECT_ROOT / "out" / "draft" / "t_checks"
    items = [(stem, f, lbl) for stem, beats in KEY_BEATS.items() for f, lbl in beats]
    cols, rows = 4, 4
    per_sheet = cols * rows
    cw, ch, hh, pad = 360, 640, 54, 14
    font = _load_font(17)
    for s_idx in range(0, len(items), per_sheet):
        chunk = items[s_idx : s_idx + per_sheet]
        actual_rows = (len(chunk) + cols - 1) // cols
        W = pad + cols * (cw + pad)
        H = pad + actual_rows * (ch + hh + pad)
        canvas = Image.new("RGB", (W, H), (18, 20, 26))
        draw = ImageDraw.Draw(canvas)
        for i, (stem, f, lbl) in enumerate(chunk):
            r, c = i // cols, i % cols
            x = pad + c * (cw + pad)
            y = pad + r * (ch + hh + pad)
            im = Image.open(out_dir / f"{stem}_f{f:03d}.png").convert("RGB").resize((cw, ch), Image.Resampling.LANCZOS)
            canvas.paste(im, (x, y + hh))
            draw.rectangle((x, y, x + cw, y + hh), fill=(28, 32, 42))
            draw.text((x + 10, y + 16), lbl, fill=(255, 218, 86), font=font)
        page = (s_idx // per_sheet) + 1
        out_p = PROJECT_ROOT / "out" / "draft" / f"ep06_v3_keychecks_{page}.png"
        canvas.save(out_p)
        print(f"Saved {out_p}")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        _blender_render_checks()
    else:
        sys.path.insert(0, str(PROJECT_ROOT / "tools"))
        from render_shot import find_blender
        res = subprocess.run([find_blender(), "--background", "--factory-startup", "--python", str(Path(__file__).resolve())])
        if res.returncode != 0:
            raise SystemExit(res.returncode)
        _build_sheets()
